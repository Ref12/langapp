"""Step 5: review pass over A1 and A2 (glosses, gender, feminine forms, IPA, region notes, placement).

  python review.py reviewers   two cheap reviewers from different model families, batches of 50 records (never one call per word)
  python review.py mech        mechanical flags (gender vs ending, feminine forms, IPA vs spelling)
  python review.py judge       a strong model judges each flagged lemma group whole (all senses and levels together)
  python review.py apply       applies the judge's decisions with collision checks and writes applied.json
"""
import json, re, sys, unicodedata
from collections import defaultdict
from pathlib import Path
import yaml
import gw

HERE = Path(__file__).resolve().parent
CEFR = HERE.parents[1]
REVIEWERS = {"luna": "gpt-6-luna", "glm": "glm-5.3-flash"}
JUDGE = "claude-sonnet-5.5"
BATCH = 50
REV_SYSTEM = """You review a French learner inventory for English speakers (metropolitan France, CEFR A1-A2). Each line is
id|lemma|pos|gender|feminine|irregular plural|English gloss|IPA|region note|level|(flags). Find REAL errors only; most lines are fine and must be left out.
Check: (1) gloss: wrong, misleading, too narrow for a learner, wrong part of speech, mentions an inflected form or a context phrase; at most 40 characters;
(2) gender of nouns (mf only when one form serves both) and the feminine form of nouns/adjectives (beau/belle/bel, acteur/actrice);
(3) IPA: must be the France pronunciation, no slashes or dots, correct for the spelling (silent letters, nasal vowels, liaison not included);
(4) region note: add "Quebec: x" only where Quebec uses a different word or usage for the SAME meaning and you are sure; (5) placement: a word clearly not A1/A2
(rare, specialist, vulgar) or an everyday beginner word placed too late; (6) junk: proper name, inflected form, non-word, duplicate sense that should not be a record.
Never copy dictionary wording; propose short original fixes. Output a JSON array only: [{"id": "...", "problems": [{"field": "gloss|gender|fem|plural|ipa|region_note|level|drop", "why": "short reason", "fix": "proposed value or null"}]}]. Output [] if nothing is wrong."""


def levels():
    out = []
    for lv in ("a1", "a2"):
        for r in yaml.safe_load((CEFR / f"levels/{lv}/vocabulary.yaml").read_text(encoding="utf8")):
            r["_level"] = lv
            out.append(r)
    return out


def line(r, flags=None):
    return "|".join(str(x) for x in (r["id"], r["lemma"], r["pos"], r.get("gender", ""), r.get("fem", ""), r.get("plural", ""), r["gloss"], r.get("ipa", ""),
                                     r.get("region_note", ""), r["_level"])) + (f"|FLAGS {flags}" if flags else "")


def reviewers():
    rows = levels()
    batches = [rows[i:i + BATCH] for i in range(0, len(rows), BATCH)]
    for tag, model in REVIEWERS.items():
        def one(b):
            try:
                res = gw.ask_json(model, REV_SYSTEM, "\n".join(line(r) for r in b), "review-" + tag, 9000)
            except Exception as exc:
                print("batch error", tag, str(exc)[:80], flush=True)
                return None
            return res if isinstance(res, list) else None
        out = gw.pmap(one, batches, 6)
        flat = [x for part in out if part for x in part if isinstance(x, dict) and x.get("id")]
        failed = sum(1 for part in out if part is None)
        (HERE / f"reviewer-{tag}.json").write_text(json.dumps({"model": model, "batches": len(batches), "failed_batches": failed, "flags": flat}, ensure_ascii=False, indent=1), encoding="utf8")
        print(tag, model, len(flat), "flagged records;", failed, "failed batches")


FEM_ENDINGS = ("tion", "sion", "xion", "té", "ure", "ance", "ence", "ée", "ette", "esse", "ie")
MASC_ENDINGS = ("ment", "age", "eau", "isme", "ier", "ège")
MASC_EXCEPT = {"cage", "image", "page", "plage", "nage", "rage", "sauvage", "plage", "cuisine"}
FEM_EXCEPT = {"musée", "lycée", "comité", "côté", "été", "traité", "pâté", "bébé", "café", "thé", "degré", "bouquet", "parti", "génie", "incendie", "silence", "pétrole"}


def mechanical():
    flags = defaultdict(list)
    for r in levels():
        lemma, pos, g = r["lemma"], r["pos"], r.get("gender")
        if pos == "noun" and g in ("m", "f"):
            if g == "m" and lemma.endswith(FEM_ENDINGS) and lemma not in FEM_EXCEPT:
                flags[r["id"]].append(f"noun ending -{[e for e in FEM_ENDINGS if lemma.endswith(e)][0]} is usually feminine but gender is m")
            if g == "f" and lemma.endswith(MASC_ENDINGS) and lemma not in MASC_EXCEPT:
                flags[r["id"]].append("noun ending is usually masculine but gender is f")
        if pos == "adj" and not r.get("fem") and re.search(r"(eux|if|eur|er|ien|on|al|el|et|ot|ier)$", lemma) and lemma not in ("meilleur", "supérieur", "inférieur", "extérieur", "intérieur", "majeur", "mineur", "antérieur", "postérieur"):
            flags[r["id"]].append("adjective ending usually has a different feminine form but none is recorded")
        if pos in ("adj", "noun") and r.get("fem") and r["fem"] == lemma:
            flags[r["id"]].append("feminine equals lemma")
        ipa = r.get("ipa", "")
        if lemma.endswith("ment") and pos in ("adv", "noun") and not ipa.endswith("mɑ̃"):
            flags[r["id"]].append("-ment should end in mɑ̃")
        if lemma.endswith("tion") and not ipa.endswith(("sjɔ̃", "tjɔ̃")):
            flags[r["id"]].append("-tion should end in sjɔ̃")
        if lemma.endswith("eau") and pos == "noun" and not ipa.endswith("o"):
            flags[r["id"]].append("-eau should end in o")
        if pos == "verb" and lemma.endswith("er") and not lemma.startswith(("se ", "s'")) and not ipa.endswith("e") and not lemma.endswith(("aller",)):
            flags[r["id"]].append("-er verb IPA should end in e")
        if "ch" in lemma and pos != "phrase" and "ʃ" not in ipa and "k" not in ipa:
            flags[r["id"]].append("ch spelling without ʃ or k in IPA")
        if re.search(r"(an|am|en|em)(?![aeiouyhmnéèê])", lemma) and "ɑ̃" not in ipa and "ɛ̃" not in ipa and pos != "phrase" and len(lemma) > 3 and "n" not in ipa and "m" not in ipa:
            flags[r["id"]].append("nasal spelling but no nasal vowel in IPA")
        if r.get("region_note") and not str(r["region_note"]).startswith("Quebec:"):
            flags[r["id"]].append("region note must start with Quebec:")
    (HERE / "mechanical.json").write_text(json.dumps(flags, ensure_ascii=False, indent=1), encoding="utf8")
    print(len(flags), "records with mechanical flags")


JUDGE_SYSTEM = """You are the final judge of a French learner inventory for English speakers (metropolitan France; CEFR A1-A2). You see ONE lemma group:
all records with this lemma (every part of speech and level) and the flags raised by two reviewers and by mechanical checks. Decide for each record.
Keep what is correct; fix what is wrong. Glosses are original, at most 40 characters, one main sense (up to two with a semicolon), never copied from a dictionary.
IPA: France pronunciation, no slashes/dots, spaces only between words. Gender m, f or mf. Quebec notes only when sure ("Quebec: <word>").
You may set level only to a1 or a2 (move) or "drop" a record that should not exist (proper name, inflected form, non-word, duplicate sense).
Return JSON: {"records": [{"id": "...", "action": "keep|fix|drop", "set": {"gloss":..., "gender":..., "fem":..., "plural":..., "ipa":..., "region_note":..., "level": "a1|a2"}}]}.
Include only fields you change in "set". Do not change ids or lemmas or part of speech."""


def judge():
    rows = levels()
    flags = defaultdict(list)
    for tag in REVIEWERS:
        p = HERE / f"reviewer-{tag}.json"
        if p.exists():
            for f in json.loads(p.read_text(encoding="utf8"))["flags"]:
                flags[f["id"]].append({"by": tag, "problems": f.get("problems")})
    for rid, items in json.loads((HERE / "mechanical.json").read_text(encoding="utf8")).items():
        flags[rid].append({"by": "mechanical", "problems": items})
    groups = defaultdict(list)
    for r in rows:
        groups[r["lemma"]].append(r)
    todo = {lem: rs for lem, rs in groups.items() if any(r["id"] in flags for r in rs)}
    # a lemma group also includes the other records for the same lemma (all senses together)
    def one(item):
        lem, rs = item
        user = "RECORDS (id|lemma|pos|gender|feminine|plural|gloss|IPA|region|level):\n" + "\n".join(line(r) for r in rs) + "\nFLAGS:\n" + json.dumps(
            {r["id"]: flags[r["id"]] for r in rs if r["id"] in flags}, ensure_ascii=False)
        try:
            return lem, gw.ask_json(JUDGE, JUDGE_SYSTEM, user, "judge", 3000)
        except Exception as exc:
            return lem, {"error": str(exc)[:100]}
    # several lemma groups per call would blur groups, so one call per group; flagged groups only (never one call per word of the inventory)
    out = dict(gw.pmap(one, list(todo.items()), 8))
    (HERE / "judge.json").write_text(json.dumps({"model": JUDGE, "groups": len(todo), "decisions": out}, ensure_ascii=False, indent=1), encoding="utf8")
    print(len(todo), "flagged lemma groups judged;", len(rows), "records reviewed")


def apply():
    judged = json.loads((HERE / "judge.json").read_text(encoding="utf8"))["decisions"]
    stats = defaultdict(int)
    examples = []
    files = {lv: yaml.safe_load((CEFR / f"levels/{lv}/vocabulary.yaml").read_text(encoding="utf8")) for lv in ("a1", "a2", "b1")}
    where = {r["id"]: lv for lv, rows in files.items() for r in rows}
    byid = {r["id"]: r for rows in files.values() for r in rows}
    moves, drops = [], []
    for lem, res in judged.items():
        if not isinstance(res, dict) or "records" not in res:
            stats["judge_failed_group"] += 1
            continue
        for d in res["records"]:
            r = byid.get(d.get("id"))
            if r is None:
                stats["unknown_id"] += 1
                continue
            act = d.get("action")
            if act == "drop":
                drops.append(r["id"])
                continue
            for k, v in (d.get("set") or {}).items():
                if k == "level":
                    if v == "a2" and where[r["id"]] == "a1":  # only A1 -> A2 (a move into A1 would need a place in the sequence)
                        moves.append((r["id"], v))
                    continue
                if k not in ("gloss", "gender", "fem", "plural", "ipa", "region_note"):
                    stats["ignored_field_" + k] += 1
                    continue
                if v in (None, "", "null"):
                    if k in r and k not in ("gloss", "ipa"):
                        examples.append((r["id"], k, r.get(k), None))
                        del r[k]
                        stats["removed_" + k] += 1
                    continue
                if k == "gloss" and (not isinstance(v, str) or len(v) > 40):
                    stats["rejected_long_gloss"] += 1
                    continue
                if k == "gender" and (v not in ("m", "f", "mf") or r["pos"] != "noun"):
                    stats["rejected_gender"] += 1
                    continue
                if k == "ipa":
                    v = re.sub(r"[/.\[\]ˈˌ‿()]", "", str(v)).replace("g", "ɡ").replace("r", "ʁ").strip()
                if k == "region_note" and not str(v).startswith("Quebec:"):
                    stats["rejected_region"] += 1
                    continue
                if k == "fem" and v == r["lemma"]:
                    stats["rejected_fem_equals_lemma"] += 1
                    continue
                if r.get(k) != v:
                    if len(examples) < 400:
                        examples.append((r["id"], k, r.get(k), v))
                    r[k] = v
                    stats["changed_" + k] += 1
    # moves between a1/a2 and drops keep the sequence and verbs.yaml consistent
    seq = yaml.safe_load((CEFR / "teaching/a1/sequence.yaml").read_text(encoding="utf8"))
    for rid in drops:
        lv = where[rid]
        files[lv] = [x for x in files[lv] if x["id"] != rid]
        for m in seq["modules"]:
            for u in m["units"]:
                if rid in u["items"]:
                    u["items"].remove(rid)
        stats["dropped"] += 1
    for rid, lv in moves:
        src = where[rid]
        rec = byid[rid]
        if rid in drops:
            continue
        files[src] = [x for x in files[src] if x["id"] != rid]
        files[lv].append(rec)
        if src == "a1":
            for m in seq["modules"]:
                for u in m["units"]:
                    if rid in u["items"]:
                        u["items"].remove(rid)
        stats["moved_" + src + "_to_" + lv] += 1
    return files, seq, stats, examples, drops, moves


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "reviewers":
        reviewers()
    elif cmd == "mech":
        mechanical()
    elif cmd == "judge":
        judge()
    elif cmd == "apply":
        raise SystemExit("use review_apply.py")
