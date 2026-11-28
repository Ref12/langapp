"""Applies the judge's decisions (review.py apply logic) and writes the files, applied.json and a short log."""
import json
import yaml
import review

HEAD = ("# One record per teaching sense, cumulative levels: an item appears once, at its first level.\n"
        "# basis: reference = standard course progression consulted (unused: none retrieved), frequency = open frequency rank decided the level, judgement = author placement.\n")


def clean(r):
    return {k: v for k, v in r.items() if not k.startswith("_")}


def main():
    files, seq, stats, examples, drops, moves = review.apply()
    for lv, rows in files.items():
        lines = [yaml.safe_dump([clean(r)], default_flow_style=True, allow_unicode=True, sort_keys=False, width=10**6).strip() for r in rows]
        (review.CEFR / f"levels/{lv}/vocabulary.yaml").write_text(HEAD + "\n".join("- " + l[1:-1] for l in lines) + "\n", encoding="utf8")
    verbs = yaml.safe_load((review.CEFR / "verbs.yaml").read_text(encoding="utf8"))
    level_of = {r["id"]: lv for lv, rows in files.items() for r in rows}
    verbs = [v for v in verbs if v["id"] in level_of or v["level"] not in ("a1", "a2")]
    for v in verbs:
        if v["id"] in level_of and level_of[v["id"]] != v["level"]:
            v["level"] = level_of[v["id"]]
            if v["level"] != "a1":
                v["taught_after"] = []
    (review.CEFR / "verbs.yaml").write_text("# Every verb with its class; taught_after names the A1 grammar slug (fr.a1.<slug>) that teaches its present (A1 only).\n" +
        "\n".join("- " + yaml.safe_dump(x, default_flow_style=True, allow_unicode=True, sort_keys=False, width=10**6).strip() for x in verbs) + "\n", encoding="utf8")
    # re-chunk the sequence after removals so units stay about 5 items
    for mi, m in enumerate(seq["modules"]):
        flat = [i for u in m["units"] for i in u["items"]]
        n = min(12, max(8, round(len(flat) / 5)))
        base, extra = divmod(len(flat), n)
        units, k = [], 0
        for ui in range(n):
            size = base + (1 if ui < extra else 0)
            units.append({"id": f"{m['id']}.u{ui + 1:02d}", "items": flat[k:k + size]})
            k += size
        m["units"] = units
    out = "# A1 teaching sequence in course order: units of about 5 items (words, phrases and grammar together), modules of 8-12 units.\n# Items are ids from levels/a1/vocabulary.yaml and levels/a1/grammar.yaml.\n"
    out += yaml.safe_dump(seq, allow_unicode=True, sort_keys=False, width=200, default_flow_style=None)
    (review.CEFR / "teaching/a1/sequence.yaml").write_text(out, encoding="utf8")
    (review.HERE / "applied.json").write_text(json.dumps({"stats": stats, "dropped": drops, "moved": moves, "changes": examples}, ensure_ascii=False, indent=1), encoding="utf8")
    print(dict(stats))


if __name__ == "__main__":
    main()
