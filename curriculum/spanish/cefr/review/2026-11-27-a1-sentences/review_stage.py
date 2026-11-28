"""Reviewer, judge and assemble stages (see pipeline.py)."""
import json
import re

import llm
import pipeline as P
from sentence_tools import ROOT, check_sentence, repair

REVIEW_SYSTEM = """You review beginner Spanish (CEFR A1, Latin American Spanish, Mexico as reference) sentences written for a course for English speakers.
For each numbered sentence check: (1) the Spanish is grammatically correct; (2) it is natural, something a Mexican speaker would really say (not stilted, no Spain-only usage, no vosotros); (3) the English translation and the alternative translations are correct and natural; (4) it uses no verb form of a tense not taught yet: only the present tense, infinitives, 'ir a' + infinitive and 'estar' + gerund (when listed as known) are taught; no past, future, conditional, subjunctive or commands; (5) tú/usted agree with the context (friend vs. formal); (6) in exchanges (' / ' between two speakers) the second line answers the first sensibly.
Be strict but only report real problems, not style preferences. Return ONLY a JSON array with one element per sentence that has a problem:
{"i": <number>, "issue": "<at most 15 words>", "fix_es": "<corrected Spanish or null>", "fix_en": "<corrected English or null>", "fix_alt_en": [<corrected alternatives or null>], "drop": <true if it cannot be saved>}
Return [] if every sentence is fine. A fix may only use words already in the sentence or other very basic known words."""

JUDGE_SYSTEM = """You are the final judge of beginner Spanish (A1, Latin American Spanish, Mexico reference) sentences for a course. Two cheap reviewers disagreed about some sentences or proposed different fixes. For each, decide: keep the original as it is, or give a corrected version (Spanish, English, alternative English translations), or drop it. Be correct about Mexican Spanish grammar and naturalness and the English translation. Keep the corrected sentence short and inside the words of the original where possible; a fix may not introduce verb tenses other than present.
Return ONLY a JSON array: {"i": <number>, "decision": "keep"|"fix"|"drop", "es": "...", "en": "...", "alt_en": [...], "why": "<at most 12 words>"} (es/en/alt_en only for fix)."""


def listing(unit_id, sentences):
    c = P.COURSE
    new = [P.short(i) for i in c.new_items(unit_id)]
    lines = [f"Unit {unit_id}. New in this unit: {', '.join(new)}.", "Sentences:"]
    for k, s in enumerate(sentences, 1):
        lines.append(f"{k}. ES: {s['es']} | EN: {s['en']} | ALT: {s.get('alt_en') or []}")
    return "\n".join(lines)


def review_one(role):
    def run(unit_id):
        sents = P.load_json("drafts.json").get(unit_id, {}).get("sentences", [])
        if not sents:
            return {"flags": []}
        try:
            flags = llm.parse_json(llm.call(role, REVIEW_SYSTEM, listing(unit_id, sents)))
        except Exception as e:  # noqa: BLE001
            return {"flags": [], "error": str(e)[:100]}
        return {"flags": [f for f in flags if isinstance(f, dict) and isinstance(f.get("i"), int) and 1 <= f["i"] <= len(sents)]}
    return run


def same_fix(a, b):
    if a.get("drop") and b.get("drop"):
        return True
    fa, fb = a.get("fix_es"), b.get("fix_es")
    return bool(fa and fb and P.norm(fa) == P.norm(fb))


def judge_unit(unit_id):
    drafts = P.load_json("drafts.json")[unit_id]["sentences"]
    ra = {f["i"]: f for f in P.load_json("reviews-a.json").get(unit_id, {}).get("flags", [])}
    rb = {f["i"]: f for f in P.load_json("reviews-b.json").get(unit_id, {}).get("flags", [])}
    decisions = {}
    ask = []
    for i in sorted(set(ra) | set(rb)):
        a, b = ra.get(i), rb.get(i)
        if a and b and same_fix(a, b):
            decisions[i] = {"by": "agreed", "decision": "drop" if a.get("drop") else "fix", "es": a.get("fix_es"),
                            "en": a.get("fix_en") or b.get("fix_en"), "alt_en": a.get("fix_alt_en") or b.get("fix_alt_en"),
                            "why": a.get("issue")}
        else:
            ask.append(i)
    if ask:
        text = listing(unit_id, drafts) + "\n\nSentences in dispute (number: reviewer A / reviewer B):\n"
        for i in ask:
            text += f"{i}: A={json.dumps(ra.get(i, 'no problem'), ensure_ascii=False)} / B={json.dumps(rb.get(i, 'no problem'), ensure_ascii=False)}\n"
        try:
            out = llm.parse_json(llm.call("judge", JUDGE_SYSTEM, text))
        except Exception as e:  # noqa: BLE001
            out = []
            print(unit_id, "judge error", str(e)[:100], flush=True)
        got = {o.get("i"): o for o in out if isinstance(o, dict)}
        for i in ask:
            o = got.get(i, {"decision": "keep", "why": "judge gave no answer"})
            decisions[i] = {"by": "judge", "decision": o.get("decision", "keep"), "es": o.get("es"), "en": o.get("en"),
                            "alt_en": o.get("alt_en"), "why": o.get("why"),
                            "flagged_by": [n for n, r in (("a", ra), ("b", rb)) if i in r]}
    return {"decisions": {str(k): v for k, v in decisions.items()}, "asked": len(ask)}


def yq(text):
    return "'" + str(text).replace("'", "''") + "'"


def rebuild_words(uid, s):
    """Words list for a fixed sentence: every taught id whose form matches a token (latest-taught match per token)."""
    c = P.COURSE
    taught = c.taught(uid)
    toks = [t.lower() for t in re.findall(r"[A-Za-záéíóúüñ]+", s["es"])]
    words = set(w for w in s["words"] if w in taught)
    for t in toks:
        if any(t in c.forms.get(w, ()) for w in words):
            continue
        cands = sorted((i for i in taught if i in c.forms and t in c.forms[i] and c.vocab[i]["pos"] != "phrase"), key=lambda i: c.rank[i])
        if cands:
            words.add(cands[-1])
    s2 = repair(c, uid, dict(s, words=sorted(words)))
    return None if check_sentence(c, uid, s2) else s2


def dialogue(text):
    """Two-line exchanges are written 'line one / line two' with no leading dashes."""
    t = text.strip()
    if "—" in t:
        parts = [p.strip() for p in re.split(r"\s*—\s*", t) if p.strip()]
        t = " / ".join(parts) if len(parts) > 1 else parts[0] if parts else t
    return re.sub(r"\s*/\s*", " / ", t) if " / " in t or "/" in t else t


def final_sentences():
    drafts = P.load_json("drafts.json")
    judged = P.load_json("judge.json")
    out = []
    seen = set()
    for u in P.COURSE.units:
        uid = u["id"]
        sents = drafts.get(uid, {}).get("sentences", [])
        dec = judged.get(uid, {}).get("decisions", {})
        for k, s in enumerate(sents, 1):
            d = dec.get(str(k))
            s = dict(s)
            if d:
                if d["decision"] == "drop":
                    continue
                if d["decision"] == "fix" and d.get("es") and d.get("en"):
                    s = {"es": d["es"], "en": d["en"], "alt_en": d.get("alt_en") or [], "words": s["words"], "grammar": s["grammar"]}
            for f in ("es", "en"):
                s[f] = dialogue(s[f])
            s["alt_en"] = [dialogue(a) for a in (s.get("alt_en") or []) if isinstance(a, str)]
            s = repair(P.COURSE, uid, s)
            s["alt_en"] = [a for a in (s.get("alt_en") or []) if isinstance(a, str) and a.strip() and a.strip() != s["en"]]
            if check_sentence(P.COURSE, uid, s):
                s = rebuild_words(uid, s)
                if s is None:
                    continue
            key = P.norm(s["es"])
            if key in seen:
                continue
            seen.add(key)
            out.append((uid, s))
    return out


def run(stage, units):
    if stage == "review":
        P.run_stage(review_one("review-a"), "reviews-a.json", units)
        P.run_stage(review_one("review-b"), "reviews-b.json", units)
    elif stage == "judge":
        P.run_stage(judge_unit, "judge.json", units)
    else:
        rows = final_sentences()
        lines = ["# A1 sentences (generated and reviewed; see review/2026-11-27-a1-sentences/README.md)."]
        n = 0
        for uid, s in rows:
            n += 1
            lines.append("- {id: es.a1.s%04d, unit: %s, es: %s, en: %s, alt_en: [%s], words: [%s], grammar: [%s]}" % (
                n, uid, yq(s["es"]), yq(s["en"]), ", ".join(yq(a) for a in s["alt_en"]), ", ".join(s["words"]), ", ".join(s["grammar"])))
        (ROOT / "teaching/a1/sentences.yaml").write_text("\n".join(lines) + "\n", encoding="utf8")
        print("sentences:", n)
