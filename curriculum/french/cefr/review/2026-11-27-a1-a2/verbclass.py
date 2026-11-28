"""Deterministic verb facts: class, group, auxiliary. These override the drafting model, which is noisy on irregular verbs."""
import re

SPELL_DOUBLE_L = {"appeler", "rappeler", "épeler", "renouveler", "ensorceler", "interpeller"}
SPELL_DOUBLE_T = {"jeter", "projeter", "rejeter", "feuilleter", "étiqueter", "hoqueter", "cacheter"}
SPELL_E_EGRAVE_EXTRA = {"acheter", "geler", "peler", "modeler", "harceler", "marteler", "démanteler", "congeler", "surgeler", "racheter", "décongeler", "celer", "déceler", "receler"}
ETRE_AUX = {"aller", "venir", "devenir", "revenir", "parvenir", "intervenir", "convenir", "arriver", "partir", "repartir", "entrer", "rentrer",
            "rester", "tomber", "retomber", "naître", "mourir", "décéder", "retourner", "apparaître", "demeurer", "échoir", "survenir"}
BOTH_AUX = {"sortir", "monter", "descendre", "passer", "retourner", "rentrer", "ressortir", "remonter", "redescendre", "paraître"}
IRREGULAR_SUFFIXES = ("tenir", "venir", "prendre", "mettre", "faire", "dire", "voir", "cevoir", "devoir", "vouloir", "pouvoir", "savoir", "boire",
                      "croire", "aître", "oître", "lire", "écrire", "crire", "vivre", "suivre", "ouvrir", "frir", "couvrir", "partir", "sortir",
                      "dormir", "sentir", "servir", "mentir", "courir", "mourir", "rire", "plaire", "taire", "indre", "duire", "uire", "soudre",
                      "battre", "vaincre", "cueillir", "quérir", "fuir", "bouillir", "pleuvoir", "falloir", "valoir", "asseoir", "mouvoir",
                      "vêtir", "oudre", "clure", "aller", "être", "avoir", "envoyer", "traire", "pourvoir", "voir")
# families whose participle is irregular (not just -é, -i, -u from the stem)
PARTICIPLE_SUFFIXES = ("avoir", "être", "faire", "dire", "crire", "mettre", "prendre", "voir", "pouvoir", "vouloir", "devoir", "savoir", "boire",
                       "croire", "lire", "vivre", "ouvrir", "frir", "couvrir", "naître", "mourir", "aître", "plaire", "rire", "indre", "duire",
                       "uire", "cevoir", "tenir", "venir", "clure", "soudre", "suivre", "vaincre", "taire", "valoir", "pleuvoir", "falloir", "vêtir")
REGULAR_IR_VETO = {"venir", "partir", "sortir"}


def facts(lemma: str, model_classes: list[str], model_group: str | None, model_aux: str | None):
    pron = lemma.startswith(("se ", "s'"))
    base = re.sub(r"^(se |s')", "", lemma)
    base = re.sub(r"^en ", "", base)
    classes = []
    group = "oir" if base.endswith("oir") else base[-2:] if base[-2:] in ("er", "ir", "re") else (model_group or "er")
    if base.endswith("ir") or base.endswith("re") or base.endswith("oir"):
        pass
    irregular = base in ("être", "avoir", "aller") or any(base.endswith(s) for s in IRREGULAR_SUFFIXES) or base.endswith("oir")
    if base.endswith("er") and base not in ("aller", "envoyer", "renvoyer"):
        irregular = False
    if base in ("envoyer", "renvoyer"):
        irregular = True
    if base.endswith("er") and not irregular:
        if base in SPELL_DOUBLE_L:
            classes.append("spell-eler-double")
        elif base in SPELL_DOUBLE_T:
            classes.append("spell-eter-double")
        elif base.endswith("cer"):
            classes.append("spell-cer")
        elif base.endswith("ger"):
            classes.append("spell-ger")
        elif re.search(r"(ay|oy|uy)er$", base):
            classes.append("spell-yer")
        elif re.search(r"é[^aeiouyéèêàâîôûœ]er$", base) or re.search(r"é[^aeiouyéèêàâîôûœ]{2}er$", base) and base.endswith(("ébrer", "édrer", "égrer")):
            classes.append("spell-e-acute-grave")
        elif base in SPELL_E_EGRAVE_EXTRA or re.search(r"[^aeiouyéèêàâîôûœ]e[bcdfhklmnprstvz]er$", base) and not re.search(r"(ster|rter|nter|ller|rler|rver)$", base) and base not in ("regarder",):
            classes.append("spell-e-egrave")
        else:
            classes.append("regular-er")
    elif base.endswith("ir") and not irregular:
        classes.append("regular-ir")
    elif base.endswith("re") and not irregular:
        classes.append("regular-re")
    else:
        if base in ("être", "avoir"):
            classes.append("auxiliary")
        classes.append("irregular")
        if base.endswith("yer"):
            classes.insert(0, "spell-yer")
    if any(base.endswith(s) for s in PARTICIPLE_SUFFIXES):
        classes.append("irregular-participle")
    if pron:
        classes.append("pronominal")
    # model disagreement on regular/irregular is recorded by the caller
    if pron:
        aux = "etre"
    elif base in ETRE_AUX:
        aux = "etre"
    elif base in BOTH_AUX:
        aux = "both"
    else:
        aux = "avoir"
    if base in ("être", "avoir"):
        aux = "avoir"
    return {"group": group, "class": classes, "aux": aux, "pronominal": pron}
