"""Drafts glosses, IPA and levels for the fixed expressions in phrases_more.txt (one batched call per 60 phrases)."""
import json, sys
from pathlib import Path
import gw

SYSTEM = """You write an ORIGINAL learner inventory of French fixed expressions for English speakers (metropolitan France). Never copy dictionary or textbook wording.
Input: a JSON array of French expressions. Output a JSON array, same order, objects:
{"lemma": the expression as given (fix spelling/spaces before ? ! only if wrong), "gloss": short English meaning, at most 38 characters,
 "ipa": France pronunciation, no slashes, no syllable dots, spaces between words,
 "level": a1|a2|b1|b2|c1|c2 (CEFR level a typical standard French course first teaches it actively; most everyday set phrases are a2 or b1; never a1 unless a first-lesson survival phrase),
 "register": "informal"|"formal"|"vulgar" only where it matters (omit otherwise), "region": "Quebec: ..." only if you are sure Quebec differs}
Output the JSON array only."""


def main(work: Path, here: Path):
    phrases = [p.strip() for p in (here / "phrases_more.txt").read_text(encoding="utf8").splitlines() if p.strip()]
    chunks = [phrases[i:i + 60] for i in range(0, len(phrases), 60)]

    def one(chunk):
        res = gw.ask_json("DeepSeek-V4.1-Flash", SYSTEM, json.dumps(chunk, ensure_ascii=False), "draft-phrases", 8000)
        return res or []

    out = [r for part in gw.pmap(one, chunks, 4) for r in part]
    (work / "phrases_more.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf8")
    print(len(phrases), "phrases;", len(out), "drafted")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(__file__).resolve().parent)
