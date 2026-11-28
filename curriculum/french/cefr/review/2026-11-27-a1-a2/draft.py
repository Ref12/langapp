"""Step 2: a cheap model drafts one record per candidate, in batches (never one call per word).

Usage: python draft.py WORKDIR [max_extra_forms]
Reads candidates.json, writes drafts/NNNN.json per batch (resumable) and draft.json (all, merged).
"""
import json, sys
from pathlib import Path
import gw

MODEL = "DeepSeek-V4.1-Flash"
BATCH = 80
SYSTEM = """You are a French lexicographer writing an ORIGINAL learner inventory for English speakers: metropolitan (France) French.
Never copy or paraphrase dictionary, Wiktionary, Lexique or textbook wording; write your own short English glosses.
For each input item return one object. Items: {"i": number, "w": written form, "p": part of speech hint or "?"}.
The input may be an inflected form, a name or noise: then give the lemma, or {"i":n,"skip":true} for proper names, interjection noise,
fragments and non-words. If the form is an inflection of a lemma (a verb form, a plural, a feminine), return the lemma.
Fields (omit null/empty ones):
 "i": the input number; "lemma"; "pos": noun|verb|adj|adv|prep|conj|pron|det|intj|phrase;
 "gender": "m" or "f" or "mf" (nouns; "mf" only when the same form serves both, like élève);
 "fem": feminine form for nouns/adjectives that have one, ending-aware ("actrice", "belle"); for beau also "bel": write "belle", and put "bel" in "alt";
 "plural": only if irregular or not just +s (journaux, yeux, bals stays regular so omit);
 "gloss": short English meaning of the LEMMA (never mention the input form, its inflection or a context phrase), at most 38 characters, one sense mainly, up to two senses with a semicolon;
 "ipa": IPA of the France pronunciation, no slashes, no syllable dots, e.g. "mɑ̃ʒɔ̃"; for adjectives/nouns the masculine/lemma form;
 "level": CEFR level a1|a2|b1|b2|c1|c2 where a typical standard French course for adults first teaches it actively
   (a1: ~700 survival words, greetings, family, food, numbers, daily life; a2: everyday topics; b1: opinions, work, travel details, abstract basics;
    b2: argument, media, precise vocabulary; c1: nuanced, idiomatic, formal; c2: rare, literary, specialist);
 "h": true for h aspiré words only (héros, haricot, honte, hibou); "region": "Quebec: x" only when you are sure Quebec uses a different word or usage
   for this meaning (x is the Quebec word, e.g. voiture -> "Quebec: char"); "register": "informal"|"vulgar"|"formal"|"literary"|"dated" only where it matters;
 for verbs: "group": "er"|"ir"|"re"|"oir"; "vclass": array from [regular-er, regular-ir (finir type), regular-re (vendre type),
   spell-cer, spell-ger, spell-eler-double (appeler), spell-eter-double (jeter), spell-e-egrave (acheter), spell-e-acute-grave (préférer), spell-yer (payer, envoyer),
   irregular (other irregular present or stem), auxiliary (être, avoir only), pronominal (always reflexive/inherent pronominal: lemma starts with "se " or "s'"), irregular-participle];
   a regular verb carries exactly one regular-* class; "aux": "avoir"|"etre"|"both" (être verbs: aller, venir, partir, arriver, entrer, sortir, rester, tomber, naître, mourir, monter, descendre, retourner, devenir, and all pronominal verbs).
Use "phrase" only for fixed expressions, with the whole expression as lemma ("s'il vous plaît").
Do not invent a level to be generous: obscure words are c1/c2. Output a JSON array only, no commentary."""


def batch_user(items):
    return json.dumps([{"i": n, "w": c["lemma"], "p": c["pos"]} for n, c in items], ensure_ascii=False)


def run(work: Path, max_extra: int):
    cands = json.loads((work / "candidates.json").read_text(encoding="utf8"))
    lex = [c for c in cands if c["source"] == "lexique"]
    ext = [c for c in cands if c["source"] != "lexique"][:max_extra]
    pool = sorted(lex + ext, key=lambda c: -c["freq"])
    (work / "drafts").mkdir(exist_ok=True)
    jobs = [(k, [(i + k * BATCH, c) for i, c in enumerate(pool[k * BATCH:(k + 1) * BATCH])]) for k in range((len(pool) + BATCH - 1) // BATCH)]

    def one(job):
        k, items = job
        path = work / "drafts" / f"{k:04d}.json"
        if path.exists():
            return
        try:
            res = gw.ask_json(MODEL, SYSTEM, batch_user(items), "draft", 12000)
        except Exception as exc:  # one bad batch must not stop the others
            print("batch error", k, str(exc)[:80], flush=True)
            return
        if res is None:
            print("batch failed", k, flush=True)
            return
        path.write_text(json.dumps({"items": {str(n): c for n, c in items}, "result": res}, ensure_ascii=False), encoding="utf8")

    gw.pmap(one, jobs, 10)
    print(len(jobs), "batches over", len(pool), "candidates")


if __name__ == "__main__":
    run(Path(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 9000)
