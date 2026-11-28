"""Small client for the hexad model gateway (OpenAI-compatible). Logs tokens per role to usage.jsonl."""
from __future__ import annotations
import json, os, re, threading, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
_lock = threading.Lock()


def call(model: str, system: str, user: str, role: str, max_tokens: int = 8000, retries: int = 3) -> str:
    url = os.environ["HEXAD_GATEWAY_URL"].rstrip("/") + "/v1/chat/completions"
    if model.startswith("gpt-"):
        return _responses(model, system, user, role, max_tokens, retries)
    body = {"model": model, "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
    body["max_tokens"] = max_tokens
    body["temperature"] = 0.2
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, json.dumps(body).encode(), {
                "Authorization": "Bearer " + os.environ["HEXAD_GATEWAY_KEY"], "Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=300) as resp:
                data = json.load(resp)
            usage = data.get("usage") or {}
            with _lock, open(HERE / "usage.jsonl", "a", encoding="utf8") as fh:
                fh.write(json.dumps({"role": role, "model": model, "in": usage.get("prompt_tokens"),
                                     "out": usage.get("completion_tokens"), "cost": usage.get("cost")}) + "\n")
            return data["choices"][0]["message"]["content"] or ""
        except Exception as exc:  # network or gateway hiccup: retry
            last = exc
            time.sleep(2 + attempt * 3)
    raise RuntimeError(f"{model}: {last}")


def _responses(model, system, user, role, max_tokens, retries):
    url = os.environ["HEXAD_GATEWAY_URL"].rstrip("/") + "/v1/responses"
    body = {"model": model, "instructions": system, "input": user, "max_output_tokens": max_tokens}
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, json.dumps(body).encode(), {
                "Authorization": "Bearer " + os.environ["HEXAD_GATEWAY_KEY"], "Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=300) as resp:
                data = json.load(resp)
            usage = data.get("usage") or {}
            nano = (data.get("copilot_usage") or {}).get("total_nano_aiu")
            with _lock, open(HERE / "usage.jsonl", "a", encoding="utf8") as fh:
                fh.write(json.dumps({"role": role, "model": model, "in": usage.get("input_tokens"),
                                     "out": usage.get("output_tokens"), "nano_aiu": nano}) + "\n")
            return data.get("output_text") or "".join(
                c.get("text", "") for o in data.get("output", []) for c in o.get("content", []) or [])
        except Exception as exc:
            last = exc
            time.sleep(2 + attempt * 3)
    raise RuntimeError(f"{model}: {last}")


def parse_json(text: str):
    text = text.strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if m:
        text = m.group(1)
    start = min([i for i in (text.find("["), text.find("{")) if i >= 0] or [0])
    return json.loads(text[start:])


def ask_json(model, system, user, role, max_tokens=8000):
    for _ in range(2):
        out = call(model, system, user, role, max_tokens)
        try:
            return parse_json(out)
        except Exception:
            user += "\n\nReturn valid JSON only."
    return None


def pmap(fn, items, workers=8):
    with ThreadPoolExecutor(workers) as ex:
        return list(ex.map(fn, items))
