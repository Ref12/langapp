"""A1 sentence pipeline: draft -> mechanical check/repair -> two reviewers -> judge -> assemble.

  python pipeline.py draft [unit-prefix ...]     cheap drafter, batched per unit, mechanical repair + one fix round
  python pipeline.py review [unit-prefix ...]    two cheap reviewers (different families), per unit
  python pipeline.py judge  [unit-prefix ...]    Sonnet on the disagreements only, per unit
  python pipeline.py assemble                    write teaching/a1/sentences.yaml with ids s0001...
Intermediate results are kept in work/*.json next to this script (resumable: finished units are skipped).
"""
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import llm
from sentence_tools import ROOT, Course, check_sentence, repair

HERE = Path(__file__).resolve().parent
WORK = HERE / "work"
WORK.mkdir(exist_ok=True)
COURSE = Course()

RULES = """You write original sentences for a beginner Spanish course (CEFR A1) for English speakers.
Variety: Latin American Spanish, Mexico is the reference. "You all" is ustedes; never use vosotros forms or Spain-only words.
Everything is original; never quote textbooks or dictionaries.
Hard rules:
- Use ONLY the words, fixed phrases and grammar listed as KNOWN (they are given with ids), plus proper names (Ana, Luis, María, Carlos, Sofía, Pedro, Laura, Juan, Pablo, Lucía, Diego, Elena, José, Miguel, Carmen) and place names (México, Colombia, Perú, Chile, Argentina, Cuba, Canadá, Guadalajara, Monterrey, Puebla, Oaxaca), and numbers written as digits.
- Verbs: ONLY present tense, infinitives, and (only if estar + gerund is known) gerunds. No past, future, conditional, subjunctive or command forms. Use only the verb persons you are sure are correct.
- Do not use any word that is not in the KNOWN list, not even common ones (for example no 'en', 'con', 'mi', 'muy' unless listed). If a word is missing, rephrase.
- Every sentence must use at least one NEW item of this unit (new vocabulary, phrase or grammar), and together the sentences must use every new item at least once.
- Questions and exclamations carry both marks: ¿...? and ¡...!
- Natural Mexican Spanish a native speaker would say. Mix statements, questions, and short two-line exchanges (two speakers, lines separated by " / ", the English too). Use tú and usted both, clear from context (a friend vs. a señor/señora or a stranger).
- No duplicates. Short at first, a little longer later.
Return ONLY a JSON array. Each element: {"es": "...", "en": "main English translation", "alt_en": ["other correct translations a learner might type"], "words": ["ids of every vocabulary word and fixed phrase used, as given"], "grammar": ["ids of the grammar items it exercises"]}"""


def short(i):
    return i[3:] if i.startswith("es.") else i


def known_text(unit_id):
    c = COURSE
    taught = c.taught(unit_id)
    new = set(c.new_items(unit_id))
    by_pos = {}
    for i in sorted(taught - new, key=lambda x: c.rank[x]):
        if i in c.vocab:
            r = c.vocab[i]
            by_pos.setdefault("phrase" if r["pos"] == "phrase" else "word", []).append(short(i) + ("" if r["pos"] == "phrase" else ""))
    g = [f"{short(i)} ({c.grammar[i]['name']}: {', '.join(map(str, c.grammar[i]['forms'][:4]))})" for i in sorted(taught, key=lambda x: c.rank[x]) if i in c.grammar and i not in new]
    return by_pos, g


def new_text(unit_id):
    c = COURSE
    lines = []
    for i in c.new_items(unit_id):
        if i in c.vocab:
            r = c.vocab[i]
            lines.append(f"- {short(i)}: {r['lemma']} ({r['pos']}) = {r['gloss']}")
        else:
            r = c.grammar[i]
            lines.append(f"- {short(i)} [grammar: {r['name']}]: {r['explain']} Forms: {', '.join(map(str, r['forms']))}")
    return "\n".join(lines)


def draft_prompt(unit_id, n):
    by_pos, g = known_text(unit_id)
    return (f"UNIT {unit_id}. Write {n} sentences (at least 6, at most 10).\n\nNEW in this unit:\n{new_text(unit_id)}\n\n"
            f"KNOWN earlier words (ids, without the es. prefix): {' '.join(by_pos.get('word', [])) or '(none)'}\n\n"
            f"KNOWN earlier fixed phrases: {' '.join(by_pos.get('phrase', [])) or '(none)'}\n\n"
            f"KNOWN earlier grammar: {' | '.join(g) or '(none)'}\n\n"
            "Use ids WITH the es. prefix in words/grammar (e.g. es.hola.intj, es.phrase.buenos-dias, es.a1.ser-present). "
            "The NEW items and the KNOWN items together are everything you may use.")


def norm(s):
    return re.sub(r"[^a-záéíóúüñ0-9]+", " ", s.lower()).strip()


def process(unit_id, items):
    """repair + check; return (valid, problems)"""
    valid, problems, seen = [], [], set()
    for s in items:
        if not isinstance(s, dict) or not s.get("es"):
            continue
        s = repair(COURSE, unit_id, s)
        s["alt_en"] = [a for a in (s.get("alt_en") or []) if isinstance(a, str) and a.strip() and a.strip() != s.get("en")]
        errs = check_sentence(COURSE, unit_id, s)
        k = norm(s["es"])
        if k in seen:
            errs.append("duplicate")
        seen.add(k)
        (problems if errs else valid).append((s, errs) if errs else s)
    return valid, problems


def uncovered(unit_id, valid):
    used = {w for s in valid for w in s["words"]} | {g for s in valid for g in s["grammar"]}
    return [i for i in COURSE.new_items(unit_id) if i not in used]


def draft_unit(unit_id):
    n = 8
    items = []
    try:
        items = llm.parse_json(llm.call("draft", RULES, draft_prompt(unit_id, n)))
    except Exception as e:  # noqa: BLE001
        print(unit_id, "draft error", str(e)[:100], flush=True)
    valid, problems = process(unit_id, items)
    miss = uncovered(unit_id, valid)
    log = {"first": len(items), "first_valid": len(valid)}
    for rnd in range(2):
        if not (problems or len(valid) < 6 or miss):
            break
        fix = "These sentences from your first answer failed the mechanical check:\n"
        for s, errs in problems[:10]:
            fix += f"- {s['es']} -> {'; '.join(errs)}\n"
        if miss:
            fix += f"\nNEW items not yet used by any valid sentence: {', '.join(miss)}\n"
        fix += (f"\nValid sentences so far: {len(valid)}. Return a JSON array of NEW or corrected sentences only (same format), "
                f"enough that the unit reaches at least 6 valid sentences and every new item is used. Fix the listed problems by "
                f"rephrasing with known words only; do not repeat the valid ones.")
        try:
            more = llm.parse_json(llm.call("draft", RULES, draft_prompt(unit_id, n) + "\n\n" + fix))
        except Exception as e:  # noqa: BLE001
            print(unit_id, "fix error", str(e)[:100], flush=True)
            more = []
        v2, p2 = process(unit_id, more)
        existing = {norm(s["es"]) for s in valid}
        for s in v2:
            if norm(s["es"]) not in existing:
                valid.append(s)
                existing.add(norm(s["es"]))
        log["fix_valid"] = len(v2)
        problems, miss = p2, uncovered(unit_id, valid)
    log["final"] = len(valid)
    log["uncovered"] = uncovered(unit_id, valid)
    return {"sentences": valid[:10], "log": log}


def load_json(name):
    p = WORK / name
    return json.loads(p.read_text(encoding="utf8")) if p.exists() else {}


def save_json(name, data):
    (WORK / name).write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf8")


def pick_units(prefixes):
    ids = [u["id"] for u in COURSE.units]
    if not prefixes:
        return ids
    return [i for i in ids if any(i.startswith(p) for p in prefixes)]


def run_stage(fn, store, units, workers=8):
    data = load_json(store)
    todo = [u for u in units if u not in data]
    print(f"{store}: {len(todo)} units to do", flush=True)
    with ThreadPoolExecutor(workers) as ex:
        for u, res in zip(todo, ex.map(fn, todo)):
            data[u] = res
            save_json(store, data)
            print(u, res.get("log") if isinstance(res, dict) else "", flush=True)
    save_json("usage-" + store, llm.USAGE)
    return data


def main(argv):
    stage = argv[1]
    units = pick_units(argv[2:])
    if stage == "draft":
        run_stage(draft_unit, "drafts.json", units)
    elif stage in ("review", "judge", "assemble"):
        import review_stage
        review_stage.run(stage, units)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
