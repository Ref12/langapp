"""Consistency check for the CEFR French curriculum inventory (curriculum/french/cefr).

Run from anywhere: python scripts/check_french_cefr_curriculum.py [root]
Exits 1 and prints one line per problem.
"""

from __future__ import annotations

from pathlib import Path
import re
import sys
import unicodedata

from curriculum_yaml import load_yaml

REPO = Path(__file__).resolve().parents[1]
DEFAULT_ROOT = REPO / "curriculum" / "french" / "cefr"
LEVELS = ["a1", "a2", "b1", "b2", "c1", "c2"]
IPA_LEVELS = ["a1", "a2"]
MAX_GLOSS = 40
MODULE_UNITS = (8, 12)
LAST_MODULE_MIN = 5
POS = {"noun", "verb", "adj", "adv", "prep", "conj", "pron", "det", "intj", "phrase"}
BASES = {"reference", "frequency", "judgement"}
GENDERS = {"m", "f", "mf"}
AUX = {"avoir", "etre", "both"}
VERB_CLASSES = {
    "regular-er", "regular-ir", "regular-re",
    "spell-cer", "spell-ger", "spell-eler-double", "spell-eter-double", "spell-e-egrave", "spell-e-acute-grave", "spell-yer",
    "irregular", "auxiliary", "pronominal", "irregular-participle",
}
# letters of metropolitan French IPA, nasal vowels with the combining tilde (checked after NFD), and the space between words
IPA_CHARS = set("abdefhijklmnopstuvwyzɑɔəɛœøɥʁʃʒɲŋɡ\u0303 ")
SPELLING_VOWEL_LETTERS = set("aeiouyàâäéèêëîïôöùûüœ")


def words(text: str) -> list[str]:
    return [part for part in re.split(r"\s+", text.strip()) if part]


def load_all(root: Path) -> dict:
    data = {"vocab": {}, "grammar": {}, "functions": {}}
    for level in LEVELS:
        base = root / "levels" / level
        data["vocab"][level] = load_yaml(base / "vocabulary.yaml") or []
        data["grammar"][level] = load_yaml(base / "grammar.yaml") or []
        data["functions"][level] = load_yaml(base / "functions.yaml") or []
    data["verbs"] = load_yaml(root / "verbs.yaml") or []
    data["tenses"] = load_yaml(root / "tenses.yaml") or {}
    data["sequence"] = load_yaml(root / "teaching" / "a1" / "sequence.yaml") or {}
    return data


def ipa_problem(row: dict) -> str | None:
    ipa = row.get("ipa")
    if not isinstance(ipa, str) or not ipa.strip():
        return "missing ipa"
    text = unicodedata.normalize("NFD", ipa)
    bad = sorted({c for c in text if c not in IPA_CHARS})
    if bad:
        return f"ipa has characters outside French IPA: {''.join(bad)}"
    lemma = str(row.get("lemma", ""))
    if row.get("pos") != "phrase" and " " in ipa.strip() and " " not in lemma and "-" not in lemma:
        return "ipa has a space but the lemma is one word"
    spelled = unicodedata.normalize("NFC", lemma).lower()
    has_vowel_letter = any(c in SPELLING_VOWEL_LETTERS for c in spelled)
    has_vowel_sound = any(c in "aeiouyɑɔəɛœøɥ" for c in text)
    if has_vowel_letter and not has_vowel_sound and not re.search(r"(pst|chut|hm|brr)", spelled):
        return "ipa has no vowel but the spelling does"
    return None


def check_data(data: dict) -> list[str]:
    errors: list[str] = []
    seen: dict[str, str] = {}
    senses: dict[tuple, str] = {}
    for level in LEVELS:
        for row in data["vocab"][level]:
            rid = row.get("id")
            if not rid:
                errors.append(f"{level}: vocabulary record without id: {row.get('lemma')}")
                continue
            if rid in seen:
                errors.append(f"duplicate item {rid} in {seen[rid]} and {level}")
            seen[rid] = level
            pos = row.get("pos")
            if pos not in POS:
                errors.append(f"{rid}: bad pos {pos!r}")
            if pos == "phrase":
                if not str(rid).startswith("fr.phrase."):
                    errors.append(f"{rid}: phrase id must start with fr.phrase.")
            elif pos in POS and not re.match(rf"^fr\.[a-z0-9-]+\.{pos}(-\d+)?$", str(rid)):
                errors.append(f"{rid}: id is not fr.<slug>.{pos}")
            key = (row.get("lemma"), pos, row.get("sense", 1))
            if key in senses:
                errors.append(f"duplicate sense {key} in {senses[key]} and {level}")
            senses[key] = level
            gloss = row.get("gloss")
            if not isinstance(gloss, str) or not gloss.strip():
                errors.append(f"{rid}: missing gloss")
            elif len(gloss) > MAX_GLOSS:
                errors.append(f"{rid}: gloss longer than {MAX_GLOSS} characters ({len(gloss)})")
            if row.get("basis") not in BASES:
                errors.append(f"{rid}: bad basis {row.get('basis')!r}")
            if pos == "noun" and row.get("gender") not in GENDERS:
                errors.append(f"{rid}: noun without gender")
            if pos != "noun" and row.get("gender"):
                errors.append(f"{rid}: gender on a {pos}")
            if "fem" in row and (not isinstance(row.get("fem"), str) or row.get("fem") == row.get("lemma")):
                errors.append(f"{rid}: bad feminine form {row.get('fem')!r}")
            if "h_aspire" in row and row["h_aspire"] is not True:
                errors.append(f"{rid}: h_aspire must be true when present")
            if "h_aspire" in row and not str(row.get("lemma", "")).lower().startswith("h"):
                errors.append(f"{rid}: h_aspire on a word that does not start with h")
            if "region_note" in row and not str(row["region_note"]).startswith("Quebec:"):
                errors.append(f"{rid}: region_note must start with 'Quebec:'")
            if level in IPA_LEVELS:
                problem = ipa_problem(row)
                if problem:
                    errors.append(f"{rid}: {problem}")
            elif row.get("ipa") and any(c not in IPA_CHARS for c in unicodedata.normalize("NFD", str(row["ipa"]))):
                errors.append(f"{rid}: ipa has characters outside French IPA")
        for row in data["grammar"][level]:
            rid = row.get("id")
            if rid in seen:
                errors.append(f"duplicate item {rid} in {seen[rid]} and {level}")
            seen[rid] = level
            if not str(rid).startswith(f"fr.{level}."):
                errors.append(f"{rid}: grammar id must start with fr.{level}.")
            for field in ("name", "explain", "forms"):
                if not row.get(field):
                    errors.append(f"{rid}: missing {field}")
            if row.get("concept") is True and not row.get("concept_reason"):
                errors.append(f"{rid}: concept item without concept_reason")
        if not data["functions"][level]:
            errors.append(f"{level}: no functions")
    # verbs
    verb_by_id = {}
    a1_grammar = {row.get("id") for row in data["grammar"]["a1"]}
    for row in data["verbs"]:
        if row.get("id") in verb_by_id:
            errors.append(f"verb {row.get('lemma')}: listed twice")
        verb_by_id[row.get("id")] = row
        classes = row.get("class") or []
        if not classes:
            errors.append(f"verb {row.get('lemma')}: no class")
        for cls in classes:
            if cls not in VERB_CLASSES:
                errors.append(f"verb {row.get('lemma')}: unknown class {cls}")
        if row.get("aux") not in AUX:
            errors.append(f"verb {row.get('lemma')}: no auxiliary (avoir, etre or both)")
        lemma = str(row.get("lemma"))
        base = re.sub(r"^(se |s')", "", lemma)
        ending = "oir" if base.endswith("oir") else base[-2:]
        if ending in ("er", "ir", "re", "oir") and row.get("group") != ending:
            errors.append(f"verb {lemma}: group {row.get('group')} does not match ending")
        pron = lemma.startswith(("se ", "s'"))
        if pron != ("pronominal" in classes) or pron != bool(row.get("pronominal")):
            errors.append(f"verb {lemma}: pronominal flag and class disagree with the lemma")
        if pron and row.get("aux") != "etre":
            errors.append(f"verb {lemma}: pronominal verb must take être")
        reg = [c for c in classes if c.startswith("regular-")]
        core = [c for c in classes if c not in ("pronominal", "irregular-participle")]
        if reg and (len(core) != 1 or reg[0] != f"regular-{row.get('group')}"):
            errors.append(f"verb {lemma}: regular class mixed or mismatched: {classes}")
        for gate in row.get("taught_after") or []:
            if f"fr.a1.{gate}" not in a1_grammar:
                errors.append(f"verb {lemma}: taught_after {gate} is not an A1 grammar item")
        if row.get("level") == "a1" and not row.get("taught_after"):
            errors.append(f"verb {lemma}: A1 verb without taught_after")
    for level in LEVELS:
        for row in data["vocab"][level]:
            if row.get("pos") == "verb" and row.get("id") not in verb_by_id:
                errors.append(f"verb {row.get('lemma')}: not in verbs.yaml")
            if row.get("pos") == "verb" and not row.get("verb_class"):
                errors.append(f"verb {row.get('lemma')}: vocabulary record without verb_class")
    for row in data["verbs"]:
        if seen.get(row.get("id")) != row.get("level"):
            errors.append(f"verb {row.get('lemma')}: level mismatch with vocabulary")
    # tenses
    tenses = data["tenses"]
    persons = [p.get("id") for p in tenses.get("persons", [])]
    for need in ("je", "tu", "il/elle/on", "nous", "vous", "ils/elles"):
        if need not in persons:
            errors.append(f"tenses.yaml: person {need} missing")
    seen_tenses = set()
    for tense in tenses.get("tenses", []):
        if tense.get("level") not in LEVELS:
            errors.append(f"tense {tense.get('id')}: bad level")
        if not tense.get("learner_name"):
            errors.append(f"tense {tense.get('id')}: no learner_name")
        if tense.get("id") in seen_tenses:
            errors.append(f"tense {tense.get('id')}: listed twice")
        seen_tenses.add(tense.get("id"))
    for need in ("present-indicative", "passe-compose", "imparfait", "futur-proche", "futur-simple", "conditionnel-present",
                 "plus-que-parfait", "imperatif", "subjonctif-present", "passe-simple"):
        if need not in seen_tenses:
            errors.append(f"tenses.yaml: tense {need} missing")
    # A1 sequence
    a1_items = [row["id"] for row in data["vocab"]["a1"] if row.get("id")]
    a1_items += [row["id"] for row in data["grammar"]["a1"] if row.get("id")]
    modules = (data["sequence"] or {}).get("modules") or []
    placed: dict[str, tuple] = {}
    unit_ids: list[str] = []
    titles: dict[str, str] = {}
    for mi, module in enumerate(modules):
        units = module.get("units") or []
        count = len(units)
        low, high = MODULE_UNITS
        last = mi == len(modules) - 1
        if count > high or (count < low and not (last and count >= LAST_MODULE_MIN)):
            errors.append(f"module {module.get('id')}: {count} units, expected {low}-{high} (last at least {LAST_MODULE_MIN})")
        title = str(module.get("title", ""))
        n = len(words(title))
        if not 2 <= n <= 5:
            errors.append(f"module {module.get('id')}: title {title!r} has {n} words, expected 2-5")
        if re.search(r"\d|\bmixed\b|\bmodule\b|\bunit\b", title, re.IGNORECASE):
            errors.append(f"module {module.get('id')}: title {title!r} is numbered or generic")
        key = title.strip().lower()
        if key in titles:
            errors.append(f"module {module.get('id')}: title {title!r} repeats {titles[key]}")
        titles[key] = str(module.get("id"))
        for unit in units:
            unit_ids.append(unit.get("id"))
            if not unit.get("items"):
                errors.append(f"unit {unit.get('id')}: empty")
            elif not 3 <= len(unit["items"]) <= 8:
                errors.append(f"unit {unit.get('id')}: {len(unit['items'])} items, expected about 5")
            for pi, item in enumerate(unit.get("items") or []):
                if item in placed:
                    errors.append(f"item {item} is in more than one unit ({placed[item][2]} and {unit.get('id')})")
                placed[item] = (len(unit_ids), pi, unit.get("id"))
    if len(set(unit_ids)) != len(unit_ids):
        errors.append("unit ids are not unique")
    expected = [f"{m.get('id')}.u{i + 1:02d}" for m in modules for i in range(len(m.get('units') or []))]
    if unit_ids != expected:
        errors.append("unit ids do not run in order inside modules")
    for item in a1_items:
        if item not in placed:
            errors.append(f"A1 item {item} is in no unit")
    a1_set = set(a1_items)
    for item in placed:
        if item not in a1_set:
            errors.append(f"unit item {item} is not an A1 item")
    # a verb's forms come after the grammar that teaches its present
    for row in data["verbs"]:
        if row.get("level") != "a1":
            continue
        where = placed.get(row["id"])
        for gate in row.get("taught_after") or []:
            at = placed.get(f"fr.a1.{gate}")
            if where is None or at is None:
                errors.append(f"verb {row['lemma']}: gate {gate} or verb not in the sequence")
            elif at[:2] >= where[:2]:
                errors.append(f"verb {row['lemma']} comes before its grammar {gate}")
    return errors


def check(root: Path = DEFAULT_ROOT) -> list[str]:
    return check_data(load_all(Path(root)))


def counts(root: Path = DEFAULT_ROOT) -> dict:
    data = load_all(Path(root))
    out = {}
    for level in LEVELS:
        rows = data["vocab"][level]
        out[level] = {
            "vocabulary": len(rows),
            "words": sum(1 for r in rows if r.get("pos") != "phrase"),
            "phrases": sum(1 for r in rows if r.get("pos") == "phrase"),
            "grammar": len(data["grammar"][level]),
            "functions": len(data["functions"][level]),
            "verbs": sum(1 for r in rows if r.get("pos") == "verb"),
        }
    return out


def main(argv: list[str]) -> int:
    root = Path(argv[1]) if len(argv) > 1 else DEFAULT_ROOT
    errors = check(root)
    for line in errors[:200]:
        print(line)
    if errors:
        print(f"{len(errors)} problem(s)")
        return 1
    totals = counts(root)
    print("ok", {level: values["vocabulary"] for level, values in totals.items()})
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
