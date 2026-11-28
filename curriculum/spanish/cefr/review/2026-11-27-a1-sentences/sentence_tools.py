"""Mechanical tools for the A1 sentences: the course (ids in teaching order), a surface-form lexicon,
and check_sentence(), which accounts for every word of the Spanish text.

Present tense, infinitives, plurals and gender variants are generated from the inventory; any other
verb tense produces a token that no taught id explains, so it is reported (untaught form).
"""
from __future__ import annotations

import re
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TOKEN = re.compile(r"[a-záéíóúüñ]+|\d+", re.IGNORECASE)
NAMES = set("""ana luis maría carlos sofía pedro laura juan pablo lucía diego elena josé miguel carmen javier daniela
andrea paola fernando ricardo gabriela rafael teresa roberto patricia jorge méxico colombia perú chile argentina cuba
canadá madrid guadalajara monterrey puebla oaxaca tijuana cancún bogotá lima ciudad""".split())
NAMES.discard("ciudad")
# tokens that a grammar item licenses even when no vocabulary id carries them
GRAMMAR_FORMS = {
    "es.a1.definite-articles": "el la los las", "es.a1.indefinite-articles": "un una unos unas",
    "es.a1.contractions": "al del", "es.a1.weather-hacer": "hace",
    "es.a1.subject-pronouns": "yo tú él ella usted nosotros nosotras ellos ellas ustedes",
    "es.a1.cardinal-0-100": "veintidós veintitrés veinticuatro veinticinco veintiséis veintisiete veintiocho veintinueve",
}
IRREG = {  # present: yo tú él nosotros ellos
    "ser": "soy eres es somos son", "estar": "estoy estás está estamos están", "ir": "voy vas va vamos van",
    "tener": "tengo tienes tiene tenemos tienen", "haber": "he has ha hemos han", "dar": "doy das da damos dan",
    "venir": "vengo vienes viene venimos vienen", "decir": "digo dices dice decimos dicen",
    "saber": "sé sabes sabe sabemos saben", "ver": "veo ves ve vemos ven", "oír": "oigo oyes oye oímos oyen",
    "hacer": "hago haces hace hacemos hacen", "poner": "pongo pones pone ponemos ponen",
    "salir": "salgo sales sale salimos salen", "conocer": "conozco conoces conoce conocemos conocen",
    "nacer": "nazco naces nace nacemos nacen", "conducir": "conduzco conduces conduce conducimos conducen",
    "seguir": "sigo sigues sigue seguimos siguen", "poder": "puedo puedes puede podemos pueden",
    "querer": "quiero quieres quiere queremos quieren", "jugar": "juego juegas juega jugamos juegan",
}
GERUND_IRREG = {"ir": "yendo", "oír": "oyendo", "leer": "leyendo", "decir": "diciendo", "venir": "viniendo",
                "poder": "pudiendo", "dormir": "durmiendo", "sentir": "sintiendo", "seguir": "siguiendo",
                "pedir": "pidiendo", "vestir": "vistiendo", "divertir": "divirtiendo", "preferir": "prefiriendo"}


def load(path):
    return yaml.safe_load(Path(path).read_text(encoding="utf8"))


def norm_tokens(text):
    return [t.lower() for t in TOKEN.findall(text)]


def stem_change(stem, kind):
    idx = {"e-ie": stem.rfind("e"), "o-ue": stem.rfind("o"), "e-i": stem.rfind("e"), "u-ue": stem.rfind("u")}[kind]
    if idx < 0:
        return stem
    rep = {"e-ie": "ie", "o-ue": "ue", "e-i": "i", "u-ue": "ue"}[kind]
    if kind == "o-ue" and stem.startswith("o") and idx == 0:
        rep = "hue"
    return stem[:idx] + rep + stem[idx + 1:]


def verb_forms(lemma, classes):
    reflexive = lemma.endswith("se")
    base = lemma[:-2] if reflexive else lemma
    out = set()
    if base in IRREG:
        out.update(IRREG[base].split())
    else:
        stem, end = base[:-2], base[-2:]
        stem = {"ír": "ír"}.get(end, stem)
        kinds = [c[5:] for c in classes if c.startswith("stem-")]
        kind = "e-ie" if "e-ie" in kinds else ("o-ue" if "o-ue" in kinds else ("e-i" if "e-i" in kinds else ("u-ue" if "u-ue" in kinds else None)))
        sc = stem_change(stem, kind) if kind else stem
        endings = {"ar": ["o", "as", "a", "amos", "an"], "er": ["o", "es", "e", "emos", "en"],
                   "ir": ["o", "es", "e", "imos", "en"]}[end]
        persons = [sc, sc, sc, stem, sc]
        forms = [p + e for p, e in zip(persons, endings)]
        if "irregular-yo" in classes:
            pass
        out.update(forms)
        if base.endswith("ger") or base.endswith("gir"):
            out.add(stem[:-1] + "jo") if False else None
        if base.endswith("uir"):
            pass
    out.add(base)
    ger = GERUND_IRREG.get(base) or (base[:-2] + ("ando" if base.endswith("ar") else "iendo"))
    out.add(ger)
    if reflexive:
        out.update(base[:-1] + "" if False else base + c for c in ("me", "te", "se", "nos"))
        out.update(base[:-2] + {"ar": "á", "er": "é", "ir": "í"}[base[-2:]] + "ndo" + c for c in () )
    return out


def noun_like_forms(lemma, gender=None, plural=None):
    forms = {lemma}
    if plural:
        forms.add(plural)
    cands = [lemma]
    if lemma.endswith("o"):
        cands.append(lemma[:-1] + "a")
    if lemma.endswith(("or", "és", "ol", "án", "ón", "ín", "in")):
        cands.append(lemma + "a" if not lemma.endswith(("és", "án", "ón")) else lemma[:-1].replace("é", "e").replace("á", "a").replace("ó", "o") + "a")
    if lemma.endswith("ista"):
        pass
    for c in cands:
        forms.add(c)
        if c.endswith(("a", "e", "o", "i", "u", "é", "á")) or c.endswith("í"):
            forms.add(c + "s")
        elif c.endswith("z"):
            forms.add(c[:-1] + "ces")
        elif c.endswith("ión"):
            forms.add(c[:-3] + "iones")
        elif c.endswith(("és", "ás")):
            forms.add(c[:-2] + {"é": "e", "á": "a"}[c[-2]] + "ses")
        elif c.endswith("s"):
            forms.add(c)
        else:
            forms.add(c + "es")
            forms.add(c.replace("á", "a").replace("é", "e").replace("í", "i").replace("ó", "o").replace("ú", "u") + "es")
    return forms


SPECIAL = {
    "el": "el los", "la": "la las", "un": "un unos", "una": "una unas", "lo": "lo la los las",
    "este": "este esta estos estas", "ese": "ese esa esos esas", "aquel": "aquel aquella aquellos aquellas",
    "mi": "mi mis", "tu": "tu tus", "su": "su sus", "nuestro": "nuestro nuestra nuestros nuestras",
    "quién": "quién quiénes", "cuál": "cuál cuáles", "cuánto": "cuánto cuánta cuántos cuántas",
    "nosotros": "nosotros nosotras", "usted": "usted ustedes", "él": "él ellos", "ella": "ella ellas",
    "uno": "uno un una", "veintiuno": "veintiuno veintiún veintiuna", "ciento": "ciento cientos",
    "ninguno": "ninguno ningún ninguna", "mucho": "mucho mucha muchos muchas", "todo": "todo toda todos todas",
    "otro": "otro otra otros otras", "mismo": "mismo misma mismos mismas", "poco": "poco poca pocos pocas",
    "primero": "primero primer primera primeros primeras", "tercero": "tercero tercer tercera",
    "bueno": "bueno buen buena buenos buenas", "malo": "malo mal mala malos malas", "grande": "grande gran grandes",
    "me": "me", "te": "te", "se": "se", "le": "le les", "les": "les", "nos": "nos", "mal": "mal",
    "ustedes": "ustedes", "senhor": "señor señora señores señoras", "senhora": "señora señoras",
    "padre": "padre padres", "hijo": "hijo hija hijos hijas", "hermano": "hermano hermana hermanos hermanas",
}


def forms_of(rec, verbs):
    lemma = rec["lemma"].lower()
    pos = rec["pos"]
    if pos == "phrase":
        return set()
    if pos == "verb":
        return verb_forms(lemma, verbs.get(rec["id"], {}).get("class", []))
    if lemma in SPECIAL:
        return set(SPECIAL[lemma].split()) | {lemma}
    if pos in ("noun", "adj", "det", "num", "pron"):
        base = noun_like_forms(lemma, rec.get("gender"), rec.get("plural"))
        if pos == "num":
            base = {lemma}
        if pos == "pron" and not lemma.endswith(("o", "a")):
            base = {lemma}
        return base
    return {lemma}


class Course:
    def __init__(self, root=ROOT):
        self.root = Path(root)
        seq = load(self.root / "teaching/a1/sequence.yaml")
        self.units = []
        self.rank = {}
        self.item_unit = {}
        for m in seq["modules"]:
            for u in m["units"]:
                self.units.append(u)
                for i in u["items"]:
                    self.rank[i] = len(self.units) - 1
                    self.item_unit[i] = u["id"]
        self.unit_rank = {u["id"]: k for k, u in enumerate(self.units)}
        self.vocab = {r["id"]: r for r in load(self.root / "levels/a1/vocabulary.yaml")}
        self.grammar = {r["id"]: r for r in load(self.root / "levels/a1/grammar.yaml")}
        self.verbs = {r["id"]: r for r in load(self.root / "verbs.yaml")}
        self.forms = {i: forms_of(r, self.verbs) for i, r in self.vocab.items()}
        self.phrase_tokens = {i: norm_tokens(r["lemma"]) for i, r in self.vocab.items() if r["pos"] == "phrase"}

    def taught(self, unit_id):
        k = self.unit_rank[unit_id]
        return {i for i, r in self.rank.items() if r <= k}

    def new_items(self, unit_id):
        return list(self.units[self.unit_rank[unit_id]]["items"])


def sentence_initial(text, start):
    j = start - 1
    while j >= 0 and text[j] in " ¿¡\"'«—-/(":
        if text[j] in "/—":
            return True
        j -= 1
    return j < 0 or text[j] in ".!?:\n"


def check_sentence(course, unit_id, s, taught=None):
    """Return (errors, derived_words). s: dict with es, en, words, grammar."""
    taught = taught if taught is not None else course.taught(unit_id)
    errs = []
    es = s.get("es", "")
    words = list(s.get("words") or [])
    for w in words:
        if w not in course.vocab:
            errs.append(f"unknown word id {w}")
        elif w not in taught:
            errs.append(f"word {w} not taught by {unit_id}")
    for g in s.get("grammar") or []:
        if g not in course.grammar:
            errs.append(f"unknown grammar id {g}")
        elif g not in taught:
            errs.append(f"grammar {g} not taught by {unit_id}")
    if not s.get("en"):
        errs.append("no English")
    toks = [(m.group(0).lower(), m.group(0), m.start()) for m in TOKEN.finditer(es)]
    used = set()
    covered = [False] * len(toks)
    low = [t[0] for t in toks]
    for w in words:  # phrases first
        pt = course.phrase_tokens.get(w)
        if not pt:
            continue
        n = len(pt)
        for a in range(len(low) - n + 1):
            if low[a:a + n] == pt:
                for b in range(a, a + n):
                    covered[b] = True
                used.add(w)
    lic = set()
    for g, forms in GRAMMAR_FORMS.items():
        if g in taught:
            lic.update(forms.split())
    for k, (t, orig, pos) in enumerate(toks):
        if covered[k]:
            continue
        if t.isdigit():
            covered[k] = True
            continue
        hit = [w for w in words if course.vocab.get(w, {}).get("pos") != "phrase" and t in course.forms.get(w, ())]
        if hit:
            covered[k] = True
            used.update(hit)
            continue
        if t in lic or t in NAMES:
            covered[k] = True
            continue
        if orig[0].isupper() and not sentence_initial(es, pos):
            covered[k] = True
            continue
        cand = sorted(i for i in taught if i in course.forms and t in course.forms[i] and course.vocab[i]["pos"] != "phrase")
        errs.append(f"'{orig}' not accounted for" + (f" (taught candidates: {', '.join(cand)})" if cand else " (no taught word has this form)"))
    for w in words:
        if w in course.vocab and w not in used and course.vocab[w]["pos"] != "phrase":
            errs.append(f"word {w} listed but not in the text")
        if w in course.phrase_tokens and w not in used:
            errs.append(f"phrase {w} listed but not in the text")
    if len(toks) > 16:
        errs.append("too long (more than 16 words)")
    if es.count(" / ") > 1:
        errs.append("more than two lines in an exchange")
    if re.search(r"\?", es) and "¿" not in es:
        errs.append("question without ¿")
    if "¿" in es and "?" not in es:
        errs.append("¿ without ?")
    if re.search(r"!", es) and "¡" not in es:
        errs.append("exclamation without ¡")
    return errs


def repair(course, unit_id, s):
    """Fix what is certain: add the one taught candidate for an unlisted word, drop unused ids,
    add es.a1.punctuation when the text has ¿ or ¡. Returns the repaired copy."""
    taught = course.taught(unit_id)
    s = dict(s)
    words = [w for w in (s.get("words") or []) if w in course.vocab and w in taught]
    for _ in range(3):
        errs = check_sentence(course, unit_id, dict(s, words=words), taught)
        changed = False
        for e in errs:
            m = re.match(r"'(.+)' not accounted for \(taught candidates: (.+)\)", e)
            if m:
                cands = [c.strip() for c in m.group(2).split(",")]
                if len(cands) == 1 and cands[0] not in words:
                    words.append(cands[0]); changed = True
            m = re.match(r"(?:word|phrase) (\S+) listed but not in the text", e)
            if m and m.group(1) in words:
                words.remove(m.group(1)); changed = True
        if not changed:
            break
    s["words"] = words
    g = [x for x in (s.get("grammar") or []) if x in course.grammar and x in taught]
    if ("¿" in s.get("es", "") or "¡" in s.get("es", "")) and "es.a1.punctuation" not in g:
        g.append("es.a1.punctuation")
    s["grammar"] = g
    return s
