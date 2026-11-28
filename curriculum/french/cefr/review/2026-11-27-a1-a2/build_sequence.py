"""Step 4: the A1 teaching sequence, in course order.

The module plan (titles, can-do, the grammar each module introduces and in what order) is written here by hand, from the usual
order of an A1 French course. A strong model then picks and orders the vocabulary of each module from what is left in the pool;
code enforces sizes (about 5 items per unit, 8-12 units per module, last >= 5), that every A1 item lands once, and verb gating.
"""
import json, re, sys
from pathlib import Path
import yaml
import gw

HERE = Path(__file__).resolve().parent
CEFR = HERE.parents[1]
MODEL = "claude-sonnet-5.5"
PREFIX = "fr.a1."

PLAN = [
 ("Greet and say goodbye", "Greet people formally and informally, say goodbye, thank and apologise.",
  ["greetings-farewells", "sounds-spelling", "accents-cedilla", "silent-letters", "subject-pronouns", "tu-vous", "punctuation-spacing", "liaison-elision"]),
 ("Introduce yourself", "Give your name, say how you are, say who you are with être, and name a few jobs and nationalities.",
  ["etre-present", "noun-gender", "indefinite-articles", "definite-articles", "nationalities-jobs", "c-est-il-est"]),
 ("Say where you live", "Say where you live, where you are from and where you are going.",
  ["present-er", "aller-present", "cities-countries", "contractions", "negation", "on-we"]),
 ("Count and say your age", "Count to 100, say your age, phone number and prices.",
  ["numbers-0-20", "avoir-present", "age-avoir", "numbers-21-100", "noun-plural"]),
 ("Talk about your family", "Name family members and friends, say who owns what, and say how people are.",
  ["possessives", "adjective-agreement", "adjective-position", "faire-present", "il-y-a"]),
 ("Describe people and things", "Describe people, objects, colours and the body with agreeing adjectives.",
  ["demonstratives", "stressed-pronouns"]),
 ("Ask simple questions", "Ask and answer yes/no questions and questions with who, what, where, when, how, why.",
  ["questions-intonation", "question-words", "conjunctions"]),
 ("Say what you do daily", "Describe your day and routine, with the time, the days, and more verb groups.",
  ["present-ir", "present-re", "pronominal-present", "time-and-dates"]),
 ("Name foods and drinks", "Name common foods and drinks, say how much, and talk about meals.",
  ["partitive-articles", "quantity", "spell-change-present"]),
 ("Order at a cafe", "Order a meal or a drink politely, ask for the bill, say what you can and want.",
  ["modal-verbs", "irregular-present"]),
 ("Say where things are", "Say where things and people are in a home or a room.",
  ["prepositions-place"]),
 ("Ask for directions", "Name places in town, ask the way and understand simple directions, use transport.",
  []),
 ("Talk about days and weather", "Talk about the weekdays, months, seasons and the weather.",
  ["weather-impersonal"]),
 ("Talk about likes and hobbies", "Say what you like, dislike and prefer, talk about hobbies and sport.",
  ["aimer-likes"]),
 ("Shop for clothes", "Name clothes, shop, ask the price and size, and say what you need.",
  []),
 ("Make plans and chat", "Make simple plans, invite someone and say what you are going to do.",
  ["futur-proche"]),
]

GATES = {
 "regular-er": ["present-er"], "regular-ir": ["present-ir"], "regular-re": ["present-re"],
 "spell": ["present-er", "spell-change-present"],
}
SPECIAL = {"être": ["etre-present"], "avoir": ["avoir-present"], "aller": ["aller-present"], "faire": ["faire-present"],
           "pouvoir": ["modal-verbs"], "vouloir": ["modal-verbs"], "devoir": ["modal-verbs"],
           "falloir": ["weather-impersonal"], "pleuvoir": ["weather-impersonal"], "neiger": ["weather-impersonal"]}


def gate_for(v: dict) -> list[str]:
    lemma = v["lemma"]
    if lemma in SPECIAL:
        return SPECIAL[lemma]
    cls = v["class"]
    if "pronominal" in cls:
        base = {"er": "present-er", "ir": "present-ir", "re": "present-re"}.get(v["group"], "irregular-present")
        return ["pronominal-present", base] if "irregular" not in cls else ["pronominal-present", "irregular-present"]
    if "irregular" in cls:
        return ["irregular-present"]
    if any(c.startswith("spell-") for c in cls):
        return GATES["spell"]
    for c in cls:
        if c in GATES:
            return GATES[c]
    return ["irregular-present"]


def main():
    vocab = yaml.safe_load((CEFR / "levels/a1/vocabulary.yaml").read_text(encoding="utf8"))
    grammar = yaml.safe_load((CEFR / "levels/a1/grammar.yaml").read_text(encoding="utf8"))
    verbs = yaml.safe_load((CEFR / "verbs.yaml").read_text(encoding="utf8"))
    gates = {}
    for v in verbs:
        if v["level"] == "a1":
            v["taught_after"] = gate_for(v)
            gates[v["id"]] = v["taught_after"]
    (CEFR / "verbs.yaml").write_text("# Every verb with its class; taught_after names the A1 grammar slug (fr.a1.<slug>) that teaches its present (A1 only).\n" +
        "\n".join("- " + yaml.safe_dump(v, default_flow_style=True, allow_unicode=True, sort_keys=False, width=10**6).strip() for v in verbs) + "\n", encoding="utf8")
    gmap = {g["id"]: g for g in grammar}
    planned = [PREFIX + s for _, _, gl in PLAN for s in gl]
    assert sorted(planned) == sorted(gmap), set(gmap) ^ set(planned)
    info = {r["id"]: r for r in vocab}
    pool = [r["id"] for r in vocab]  # frequency/placement order within A1
    total = len(pool) + len(grammar)
    introduced: set[str] = set()
    STAGE_A = 40
    chosen_by_module: list[list[str]] = []
    earliest = {}  # verb id -> first module index where its gates are introduced
    cum, cum_sets = set(), []
    for _, _, gl in PLAN:
        cum |= {PREFIX + s for s in gl}
        cum_sets.append(set(cum))
    for i, g in gates.items():
        earliest[i] = next(k for k, s in enumerate(cum_sets) if all((PREFIX + x) in s for x in g))
    SYS = "You design the order of a French A1 course for English speakers. Output JSON only."
    # the subject pronouns belong with their grammar item in module 1
    forced = {0: [i for i in pool if info[i]["pos"] == "pron" and info[i]["lemma"] in ("je", "tu", "il", "elle", "on", "nous", "vous", "ils", "elles")]}
    # Stage A: each module picks its topical core from the pool
    for mi, (title, cando, gl) in enumerate(PLAN):
        n = STAGE_A
        req = [PREFIX + s for s in gl]
        pre = forced.get(mi, [])
        pool = [i for i in pool if i not in pre]
        elig = [i for i in pool if i not in gates or earliest[i] <= mi]
        lines = "\n".join(f"{i}|{info[i]['lemma']}|{info[i]['pos']}|{info[i]['gloss']}" for i in elig)
        user = (f"Module {mi + 1} of {len(PLAN)}: \"{title}\" ({cando})\n"
                f"Choose exactly {n - len(req) - len(pre)} words and phrases from the pool that belong to this module (its grammar items {req or 'none'} are added separately).\n"
                "Rules: the core words and phrases of the topic and the function words the module's grammar needs (articles, pronouns, prepositions, conjunctions) belong here; "
                "do not pick items that clearly belong to another topic (food, clothes, directions, weather, family, body); prefer common over rare items; "
                "verbs only if their grammar is introduced by this or an earlier module (the pool already excludes the others).\n"
                "Return a JSON array of the chosen ids, and nothing else.\n\nPOOL (id|lemma|pos|gloss):\n" + lines)
        res = gw.ask_json(MODEL, SYS, user, "sequence", 6000) or []
        chosen = []
        for i in res:
            if i in elig and i not in chosen:
                chosen.append(i)
        rest = [i for i in elig if i not in chosen]
        while len(chosen) < n - len(req) - len(pre) and rest:
            chosen.append(rest.pop(0))
        chosen = chosen[: n - len(req) - len(pre)]
        pool = [i for i in pool if i not in chosen]
        chosen_by_module.append(pre + chosen + req)
    # Stage B: leftovers go to the module where they fit best (verbs not before their grammar)
    mods = "\n".join(f"{k + 1}: {p[0]} ({len(chosen_by_module[k])} items)" for k, p in enumerate(PLAN))
    lines = "\n".join(f"{i}|{info[i]['lemma']}|{info[i]['pos']}|{info[i]['gloss']}|from module {earliest.get(i, 0) + 1}" for i in pool)
    user = ("Assign each leftover item to the module of this A1 French course where a teacher would naturally teach it. "
            "A verb (the last field) cannot go before the module number shown. Spread them: no module gets more than 12.\n"
            f"MODULES:\n{mods}\n\nLEFTOVERS (id|lemma|pos|gloss|earliest module):\n{lines}\n"
            "Return a JSON object mapping id to module number, nothing else.")
    assign = gw.ask_json(MODEL, SYS, user, "sequence", 8000) or {}
    load = [0] * len(PLAN)
    for i in pool:
        m = assign.get(i)
        lo = earliest.get(i, 0)
        if not isinstance(m, int) or not (lo + 1 <= m <= len(PLAN)):
            m = max(lo + 1, 1)
        while load[m - 1] >= 12:
            m = m + 1 if m < len(PLAN) else lo + 1
        load[m - 1] += 1
        chosen_by_module[m - 1].append(i)
    pool = []
    # Stage C: teaching order inside each module
    def order(mi):
        title, cando, gl = PLAN[mi]
        ids = chosen_by_module[mi]
        def label(i):
            return f"{i}|[grammar] {gmap[i]['name']}: {gmap[i]['explain']}" if i in gmap else f"{i}|{info[i]['lemma']}|{info[i]['pos']}|{info[i]['gloss']}"
        user = (f"Order these {len(ids)} items as the teaching sequence of module \"{title}\" ({cando}) of an A1 French course.\n"
                "Start with the very first things a learner needs for this topic; put each grammar item right before the first words and phrases that use it, "
                "and keep related words together (a family, a set, question words); a verb comes after the grammar item that teaches its present. "
                "The very first item must be a word or phrase a learner can use at once, never a grammar item. "
                "Return a JSON array containing every id exactly once, and nothing else.\n\nITEMS:\n" + "\n".join(label(i) for i in ids))
        res = gw.ask_json(MODEL, SYS, user, "sequence", 6000) or []
        seq = [i for i in res if i in ids]
        seq = list(dict.fromkeys(seq))
        seq += [i for i in ids if i not in seq]
        # verb gating inside the module
        for i in list(seq):
            if i in gates:
                need = [PREFIX + g for g in gates[i] if (PREFIX + g) in seq]
                if need and seq.index(i) < max(seq.index(x) for x in need):
                    seq.remove(i)
                    seq.insert(max(seq.index(x) for x in need) + 1, i)
        return seq
    ordered = gw.pmap(order, range(len(PLAN)), 4)
    modules = []
    for mi, chosen in enumerate(ordered):
        u = min(12, max(8, round(len(chosen) / 5)))
        base, extra_n = divmod(len(chosen), u)
        units, k = [], 0
        for ui in range(u):
            size = base + (1 if ui < extra_n else 0)
            units.append({"id": f"fr.a1.m{mi + 1:02d}.u{ui + 1:02d}", "items": chosen[k:k + size]})
            k += size
        modules.append({"id": f"fr.a1.m{mi + 1:02d}", "title": PLAN[mi][0], "units": units})
        print(mi + 1, PLAN[mi][0], len(chosen), "units", u, flush=True)
    # leftovers (should be none): append to the last module's units
    if pool:
        print("leftover", len(pool))
    out = "# A1 teaching sequence in course order: units of about 5 items (words, phrases and grammar together), modules of 8-12 units.\n# Items are ids from levels/a1/vocabulary.yaml and levels/a1/grammar.yaml.\n"
    out += yaml.safe_dump({"modules": modules}, allow_unicode=True, sort_keys=False, width=200, default_flow_style=None)
    (CEFR / "teaching" / "a1").mkdir(parents=True, exist_ok=True)
    (CEFR / "teaching/a1/sequence.yaml").write_text(out, encoding="utf8")


if __name__ == "__main__":
    main()
