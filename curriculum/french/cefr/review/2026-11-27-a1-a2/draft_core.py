"""Drafts the few A1 core-set words (core_a1.txt) that the frequency candidates did not contain."""
import json, sys
from pathlib import Path
import draft, gw

WORDS = [("pâtes", "noun"), ("parents", "noun"), ("pomme de terre", "noun"), ("salle de bain", "noun"), ("grand-père", "noun"), ("grand-mère", "noun"), ("après-midi", "noun")]


def main(work: Path):
    items = [(i, {"lemma": w, "pos": p, "freq": 50.0, "source": "core"}) for i, (w, p) in enumerate(WORDS)]
    res = gw.ask_json(draft.MODEL, draft.SYSTEM, draft.batch_user(items), "draft-core", 4000)
    (work / "drafts" / "x0000.json").write_text(json.dumps({"items": {str(n): c for n, c in items}, "result": res}, ensure_ascii=False), encoding="utf8")
    print(len(res))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
