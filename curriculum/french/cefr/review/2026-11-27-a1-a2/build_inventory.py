"""Step 3: merge the batch drafts into levels/*/vocabulary.yaml and verbs.yaml.

Usage: python build_inventory.py WORKDIR
Placement: every draft carries the model's CEFR level (judgement); items are ordered by (claimed level, frequency) and cut at the
cumulative targets below, so sizes stay in range and an over-full level rolls its least frequent items down (basis: frequency).
"""
import json, re, sys, unicodedata
from collections import defaultdict
from pathlib import Path
import yaml
import verbclass

HERE = Path(__file__).resolve().parent
CEFR = HERE.parents[1]
LEVELS = ["a1", "a2", "b1", "b2", "c1", "c2"]
CUM = {"a1": 700, "a2": 1500, "b1": 2800, "b2": 4600, "c1": 7000, "c2": 10000}
POS = {"noun", "verb", "adj", "adv", "prep", "conj", "pron", "det", "intj", "phrase"}
IPA_OK = set("abdefhijklmnopstuvwyzɑɔəɛœøɥʁʃʒɲŋɡɔ̃ɑ̃ɛ̃œ̃ ̃χɪʏʊɐ ")


def slug(s: str) -> str:
    s = s.lower().replace("œ", "oe").replace("æ", "ae")
    s = "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")
    s = s.replace("'", "").replace("’", "")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def clean_ipa(s) -> str:
    if not isinstance(s, str):
        return ""
    s = re.split(r"[,;/]| ou ", s.strip("/[] "))[0] if not s.startswith("/") else s.strip("/").split("/")[0]
    s = s.translate(str.maketrans("еаоѕ", "eaos")).replace("(", "").replace(")", "")
    s = s.replace("‿", "").replace(".", "").replace("ˈ", "").replace("ˌ", "").replace("g", "ɡ").replace("ɚ", "əʁ").replace("r", "ʁ")
    return " ".join(s.split())


def load_drafts(work: Path):
    recs = []
    for p in sorted((work / "drafts").glob("*.json")):
        d = json.loads(p.read_text(encoding="utf8"))
        res = d["result"]
        if isinstance(res, dict):
            res = res.get("items") or list(res.values())
        for r in res:
            if not isinstance(r, dict) or r.get("skip") or not r.get("lemma"):
                continue
            c = d["items"].get(str(r.get("i")))
            r["freq"] = c["freq"] if c else 0.0
            r["src"] = c["source"] if c else "?"
            recs.append(r)
    return recs


def core_words() -> set:
    out = set()
    for line in (HERE / "core_a1.txt").read_text(encoding="utf8").splitlines():
        if not line.startswith("#"):
            out |= set(line.split())
    return out | {w.replace("-", " ") for w in out}


def main(work: Path):
    core = core_words()
    recs = load_drafts(work)
    merged: dict[tuple, dict] = {}
    for r in recs:
        pos = r.get("pos")
        lemma = str(r["lemma"]).strip().lower() if pos != "phrase" else str(r["lemma"]).strip()
        if pos not in POS or not lemma or len(lemma) > 40 or any(ch.isdigit() for ch in lemma):
            continue
        if pos == "noun" and re.fullmatch(r"[A-ZÀ-Ý].*", str(r["lemma"]).strip()) and not str(r["lemma"]).islower():
            continue  # proper nouns
        gloss = str(r.get("gloss", "")).strip()
        if not gloss or len(gloss) > 40:
            gloss = gloss[:40].rstrip(" ;,") if gloss else ""
        if not gloss:
            continue
        key = (lemma, pos)
        if key in merged:
            merged[key]["freq"] += r["freq"]
            if clean_ipa(r.get("ipa")) and not merged[key].get("ipa"):
                merged[key]["ipa"] = clean_ipa(r["ipa"])
            lv = merged[key]["claim"]
            merged[key]["claim"] = min(lv, LEVELS.index(r["level"]) if r.get("level") in LEVELS else 5)
            continue
        merged[key] = {"lemma": lemma, "pos": pos, "gloss": gloss, "ipa": clean_ipa(r.get("ipa")), "freq": r["freq"],
                       "claim": LEVELS.index(r["level"]) if r.get("level") in LEVELS else 5, "raw": r, "hand": False}
    items = list(merged.values())
    for i in items:
        if i["pos"] != "phrase" and i["lemma"] in core:
            i["claim"], i["hand"] = 0, True
    # hand-written A1 phrases (original, authored in this session) and drafted phrases
    seen_phr = set()
    for line in (HERE / "phrases_a1.tsv").read_text(encoding="utf8").splitlines():
        lemma, gloss, ipa = line.split("\t")
        seen_phr.add(lemma)
        items = [i for i in items if not (i["pos"] == "phrase" and i["lemma"] == lemma)]
        items.append({"lemma": lemma, "pos": "phrase", "gloss": gloss, "ipa": clean_ipa(ipa), "freq": 1e5, "claim": 0, "raw": {}, "hand": True})
    for r in json.loads((work / "phrases_more.json").read_text(encoding="utf8")):
        if r["lemma"] in seen_phr or not r.get("gloss"):
            continue
        items.append({"lemma": r["lemma"], "pos": "phrase", "gloss": r["gloss"][:40], "ipa": clean_ipa(r.get("ipa")), "freq": 1.0,
                      "claim": max(1, LEVELS.index(r["level"]) if r.get("level") in LEVELS else 2), "raw": r, "hand": False})
    uniq = {}
    for i in items:
        k = (i["lemma"], i["pos"])
        if k not in uniq or (i["claim"], -i["freq"]) < (uniq[k]["claim"], -uniq[k]["freq"]):
            uniq[k] = i
    items = list(uniq.values())
    # drop a bare word that duplicates a hand phrase lemma (bonjour, salut, merci, pardon...)
    phrase_lemmas = {i["lemma"] for i in items if i["pos"] == "phrase"}
    items = [i for i in items if i["pos"] == "phrase" or i["lemma"] not in phrase_lemmas]
    items.sort(key=lambda i: (i["claim"], 0 if i["hand"] else 1, -i["freq"]))
    out = defaultdict(list)
    ids = set()
    n = 0
    for it in items:
        n += 1
        lv = next(l for l in LEVELS if n <= CUM[l]) if n <= CUM["c2"] else None
        if lv is None:
            break
        it["level"] = lv
        it["basis"] = "judgement" if (LEVELS.index(lv) == it["claim"] or it["hand"]) else "frequency"
        base = f"fr.phrase.{slug(it['lemma'])}" if it["pos"] == "phrase" else f"fr.{slug(it['lemma'])}.{it['pos']}"
        rid, k = base, 2
        while rid in ids:
            rid = f"{base}-{k}"
            k += 1
        ids.add(rid)
        it["id"] = rid
        out[lv].append(it)
    verbs = []
    for lv in LEVELS:
        rows = []
        for it in out[lv]:
            raw = it["raw"]
            rec = {"id": it["id"], "lemma": it["lemma"], "pos": it["pos"]}
            if it["pos"] == "noun":
                g = raw.get("gender")
                rec["gender"] = g if g in ("m", "f", "mf") else "m"
                if raw.get("fem") and raw["fem"] != it["lemma"]:
                    rec["fem"] = raw["fem"]
                if raw.get("plural"):
                    rec["plural"] = raw["plural"]
            elif it["pos"] in ("adj", "det") and raw.get("fem") and raw["fem"] != it["lemma"]:
                rec["fem"] = raw["fem"]
                if raw.get("alt"):
                    rec["alt"] = raw["alt"]
            rec["gloss"] = it["gloss"]
            rec["ipa"] = it["ipa"]
            if raw.get("h") is True and it["lemma"].startswith("h"):
                rec["h_aspire"] = True
            reg = raw.get("region")
            if isinstance(reg, str) and reg.strip():
                rec["region_note"] = reg.strip()
            rg = raw.get("register")
            if isinstance(rg, str) and rg in ("informal", "vulgar", "formal", "literary", "dated"):
                rec["register"] = rg
            if it["pos"] == "verb":
                f = verbclass.facts(it["lemma"], raw.get("vclass") or [], raw.get("group"), raw.get("aux"))
                rec["verb_class"] = f["class"]
                rec["aux"] = f["aux"]
                verbs.append({"lemma": it["lemma"], "id": it["id"], "level": lv, "group": f["group"], "class": f["class"], "aux": f["aux"],
                              "pronominal": f["pronominal"], "taught_after": []})
            rec["basis"] = it["basis"]
            rows.append(rec)
        d = CEFR / "levels" / lv
        d.mkdir(parents=True, exist_ok=True)
        head = ("# One record per teaching sense, cumulative levels: an item appears once, at its first level.\n"
                "# basis: reference = standard course progression consulted (unused: none retrieved), frequency = open frequency rank decided the level, judgement = author placement.\n")
        lines = [yaml.safe_dump([r], default_flow_style=True, allow_unicode=True, sort_keys=False, width=10**6).strip() for r in rows]
        (d / "vocabulary.yaml").write_text(head + "\n".join("- " + l[1:-1] for l in lines) + "\n", encoding="utf8")
    (CEFR / "verbs.yaml").write_text("# Every verb with its class; taught_after names the A1 grammar slug (fr.a1.<slug>) that teaches its present (A1 only).\n" +
        "\n".join("- " + yaml.safe_dump(v, default_flow_style=True, allow_unicode=True, sort_keys=False, width=10**6).strip() for v in verbs) + "\n", encoding="utf8")
    print({lv: len(out[lv]) for lv in LEVELS}, "verbs", len(verbs), "merged", len(items))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
