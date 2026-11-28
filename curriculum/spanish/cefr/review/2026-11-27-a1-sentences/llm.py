"""Gateway calls for the sentence pipeline (hexad model gateway, OpenAI-compatible)."""
import json
import os
import threading
import time
import urllib.request

# role -> (api, model id as listed by GET /v1/models)
MODELS = {
    "draft": ("chat", "DeepSeek-V4.1-Flash"),       # cheap drafter (DeepSeek family)
    "review-a": ("responses", "gpt-6-luna"),         # cheap reviewer, OpenAI family
    "review-b": ("chat", "claude-haiku-4.5"),        # cheap reviewer, Anthropic family
    "judge": ("chat", "claude-sonnet-5.5"),          # judgement on disagreements only
}
USAGE = {}
_lock = threading.Lock()


def _base():
    base = os.environ.get("HEXAD_GATEWAY_URL", "http://localhost:5210").rstrip("/")
    return base if base.endswith("/v1") else base + "/v1"


def call(role, system, user, retries=3):
    api, name = MODELS[role]
    headers = {"Content-Type": "application/json"}
    if os.environ.get("HEXAD_GATEWAY_KEY"):
        headers["Authorization"] = "Bearer " + os.environ["HEXAD_GATEWAY_KEY"]
    if api == "chat":
        body = {"model": name, "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        url = _base() + "/chat/completions"
    else:
        body = {"model": name, "instructions": system, "input": user}
        url = _base() + "/responses"
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=headers)
            with urllib.request.urlopen(req, timeout=600) as r:
                data = json.load(r)
            break
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(3 * (attempt + 1))
    else:
        raise RuntimeError(f"{role}: {last}")
    u = data.get("usage", {}) or {}
    inp = u.get("prompt_tokens", u.get("input_tokens", 0)) or 0
    out = u.get("completion_tokens", u.get("output_tokens", 0)) or 0
    with _lock:
        t = USAGE.setdefault(role, {"model": name, "calls": 0, "input": 0, "output": 0})
        t["calls"] += 1
        t["input"] += inp
        t["output"] += out
    if api == "chat":
        return data["choices"][0]["message"]["content"]
    text = data.get("output_text")
    if not text:
        parts = []
        for item in data.get("output", []):
            for c in item.get("content", []) or []:
                if c.get("type") in ("output_text", "text"):
                    parts.append(c.get("text", ""))
        text = "".join(parts)
    return text


def parse_json(text):
    import re
    m = re.search(r"(\[.*\]|\{.*\})", text, re.S)
    if not m:
        raise ValueError("no JSON: " + text[:200])
    return json.loads(m.group(1))
