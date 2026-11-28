"""Tests for the CEFR French inventory check (scripts/check_french_cefr_curriculum.py)."""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import unittest

from check_french_cefr_curriculum import (
    DEFAULT_ROOT, LEVELS, check, check_data, counts, ipa_problem, load_all,
)


class FrenchCefrInventoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load_all(DEFAULT_ROOT)

    def mutated(self):
        return deepcopy(self.data)

    def test_real_inventory_passes(self):
        self.assertEqual(check(Path(DEFAULT_ROOT)), [])

    def test_every_level_is_populated_and_cumulative_sizes_grow(self):
        totals = counts(DEFAULT_ROOT)
        running = 0
        for level in LEVELS:
            self.assertGreater(totals[level]["vocabulary"], 0, level)
            self.assertGreater(totals[level]["grammar"], 0, level)
            self.assertGreater(totals[level]["functions"], 0, level)
            running += totals[level]["vocabulary"]
            if level == "a1":
                self.assertTrue(600 <= running <= 800)
        self.assertGreater(running, 8000)

    def test_a1_modules_are_in_range_and_titles_unique(self):
        modules = self.data["sequence"]["modules"]
        for module in modules[:-1]:
            self.assertTrue(8 <= len(module["units"]) <= 12, module["id"])
        self.assertTrue(5 <= len(modules[-1]["units"]) <= 12)
        titles = [m["title"].lower() for m in modules]
        self.assertEqual(len(titles), len(set(titles)))

    def test_a1_starts_with_a_greeting_not_grammar(self):
        first = self.data["sequence"]["modules"][0]["units"][0]["items"][0]
        self.assertTrue(first.startswith("fr.phrase."), first)

    def test_every_a1_and_a2_item_has_ipa(self):
        for level in ("a1", "a2"):
            for row in self.data["vocab"][level]:
                self.assertTrue(row.get("ipa"), row["id"])

    def test_item_in_two_levels_is_reported(self):
        data = self.mutated()
        data["vocab"]["b1"].append(dict(data["vocab"]["a1"][0]))
        self.assertTrue(any("duplicate item" in line for line in check_data(data)))

    def test_long_gloss_is_reported(self):
        data = self.mutated()
        data["vocab"]["a2"][0]["gloss"] = "x" * 41
        self.assertTrue(any("gloss longer" in line for line in check_data(data)))

    def test_missing_ipa_is_reported(self):
        data = self.mutated()
        del data["vocab"]["a2"][0]["ipa"]
        self.assertTrue(any("missing ipa" in line for line in check_data(data)))

    def test_ipa_problems(self):
        self.assertIsNone(ipa_problem({"lemma": "huit", "pos": "num", "ipa": "ɥit"}))
        self.assertIn("outside", ipa_problem({"lemma": "huit", "pos": "adj", "ipa": "/ɥit/"}))
        self.assertIn("no vowel", ipa_problem({"lemma": "huit", "pos": "adj", "ipa": "ʃ"}))

    def test_noun_without_gender_is_reported(self):
        data = self.mutated()
        row = next(r for r in data["vocab"]["a1"] if r["pos"] == "noun")
        del row["gender"]
        self.assertTrue(any("noun without gender" in line for line in check_data(data)))

    def test_verb_without_class_or_auxiliary_is_reported(self):
        data = self.mutated()
        data["verbs"][0]["class"] = []
        del data["verbs"][1]["aux"]
        lines = check_data(data)
        self.assertTrue(any("no class" in line for line in lines))
        self.assertTrue(any("no auxiliary" in line for line in lines))

    def test_a1_item_missing_from_sequence_is_reported(self):
        data = self.mutated()
        data["sequence"]["modules"][0]["units"][0]["items"].pop(0)
        self.assertTrue(any("is in no unit" in line for line in check_data(data)))

    def test_item_in_two_units_is_reported(self):
        data = self.mutated()
        item = data["sequence"]["modules"][0]["units"][0]["items"][0]
        data["sequence"]["modules"][0]["units"][1]["items"].append(item)
        self.assertTrue(any("more than one unit" in line for line in check_data(data)))

    def test_verb_before_its_grammar_is_reported(self):
        data = self.mutated()
        modules = data["sequence"]["modules"]
        verb = next(v for v in data["verbs"] if v["level"] == "a1" and v["lemma"] == "faire")
        for module in modules:
            for unit in module["units"]:
                if verb["id"] in unit["items"]:
                    unit["items"].remove(verb["id"])
        modules[0]["units"][0]["items"].append(verb["id"])
        self.assertTrue(any("comes before its grammar" in line for line in check_data(data)))

    def test_duplicate_module_title_is_reported(self):
        data = self.mutated()
        data["sequence"]["modules"][1]["title"] = data["sequence"]["modules"][0]["title"]
        self.assertTrue(any("repeats" in line for line in check_data(data)))


if __name__ == "__main__":
    unittest.main()
