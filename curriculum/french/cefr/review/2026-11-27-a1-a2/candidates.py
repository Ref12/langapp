"""Step 1: candidate headwords with frequency, from the existing French lexique projection and the FrequencyWords list.

Reads curriculum/french/source-data/selected-records.json (Lexique lemma frequency, films) and fr_50k.txt (OpenSubtitles 2018
counts, hermitdave/FrequencyWords). Writes candidates.json next to the work folder given as argv[1]. No glosses are read.
"""
import json, re, sys, unicodedata
from pathlib import Path

REPO = Path(__file__).resolve().parents[5]
POS = {"NOM": "noun", "ADJ": "adj", "VER": "verb", "AUX": "verb", "ADV": "adv", "PRE": "prep", "CON": "conj",
       "ONO": "intj", "ART:def": "det", "ART:ind": "det"}


def pos_of(cgram: str) -> str:
    if cgram in POS:
        return POS[cgram]
    if cgram.startswith("PRO"):
        return "pron"
    if cgram.startswith("ADJ"):
        return "det"
    return "other"


def main(work: Path) -> None:
    lex = json.loads((REPO / "curriculum/french/source-data/selected-records.json").read_text(encoding="utf8"))["lexique"]
    cands: dict[tuple, dict] = {}
    forms = set()
    for r in lex:
        forms.add(r["ortho"])
        key = (r["lemme"], pos_of(r["cgram"]))
        f = float(r["freqlemfilms2"] or 0)
        cur = cands.setdefault(key, {"lemma": r["lemme"], "pos": key[1], "freq": 0.0, "source": "lexique"})
        cur["freq"] = max(cur["freq"], f)
    counts = {}
    for line in (work / "fr50k.txt").read_text(encoding="utf8").splitlines():
        w, _, n = line.rpartition(" ")
        counts[w] = int(n)
    total = sum(counts.values())
    extra = 0
    for w, n in sorted(counts.items(), key=lambda x: -x[1])[:26000]:
        if w in forms or any(c.isdigit() for c in w) or w.endswith(("'", "-")) or len(w) < 2:
            continue
        if not re.fullmatch(r"[a-zà-ÿœæç'-]+", w):
            continue
        key = (w, "?")
        if key not in cands and not any((w, p) in cands for p in ("noun", "verb", "adj", "adv", "prep", "conj", "pron", "det", "intj")):
            cands[key] = {"lemma": w, "pos": "?", "freq": n * 1e6 / total, "source": "fr50k"}
            extra += 1
    out = sorted(cands.values(), key=lambda c: -c["freq"])
    (work / "candidates.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf8")
    print(len(out), "candidates;", extra, "from the frequency list only")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
