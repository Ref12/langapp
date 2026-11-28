# French CEFR inventory, findings (2026-11-27)

Data only, in `curriculum/french/cefr/`. No app code, Spanish curriculum or existing French files were changed.

## What exists
- `levels/{a1..c2}/{vocabulary,grammar,functions}.yaml`, `verbs.yaml`, `tenses.yaml`, `teaching/a1/sequence.yaml`, `sources.yaml`.
- `scripts/check_french_cefr_curriculum.py` and `scripts/test_french_cefr_curriculum.py` (15 tests, path-based).
- Review artifacts: `review/2026-11-27-a1-a2/`.

## Counts (per level, not cumulative)
| Level | Vocabulary (words/phrases) | Grammar | Functions | Verbs |
|---|---|---|---|---|
| A1 | 676 (611/65) | 48 | 17 | 87 |
| A2 | 799 (789/10) | 31 | 14 | 175 |
| B1 | 1,300 (1,177/123) | 30 | 10 | 161 |
| B2 | 1,800 (1,788/12) | 25 | 8 | 402 |
| C1 | 2,400 (2,339/61) | 15 | 6 | 385 |
| C2 | 3,000 (2,994/6) | 10 | 4 | 415 |

Cumulative vocabulary: 676, 1,475, 2,775, 4,575, 6,975, 9,975. A1 is 24 short of the 700 target.

A1 sequence: 16 modules, 8-10 units each, about 5 items per unit, starting with greetings.

## Placement honesty
No CEFR reference publication was retrieved. 1,502 records have basis `judgement`, 8,473 `frequency`, none `reference`. Levels are model judgement bounded by frequency cut-offs (700/1,500/2,800/4,600/7,000/10,000). C1-C2 is frequency/model-filled and unreviewed.

## A1-A2 review (1,500 records)
Two reviewers flagged 123 (gpt-6-luna) and 92 (glm-5.3-flash) records. claude-sonnet-5.5 judged 147 lemma groups (3 failed). Applied: 82 gloss, 9 IPA, 11 plural, 5 gender, 4 feminine changes, 9 Quebec notes; 5 feminine fields removed; 25 records dropped; 8 moved A1 to A2.

Gateway usage (calls, input/output tokens): drafts DeepSeek-V4.1-Flash 207 calls, ~507k/676k; sequence Sonnet 86, 498k/46k; Luna 30, 48k/64k (3.79e9 nano-AIU, no USD); GLM 30, 47k/49k; judge Sonnet 170, 101k/35k. USD cost not reported by the gateway.

## Sources
Lexique via the existing Practical French projection (headwords and frequency only), FrequencyWords fr 2018 (CC BY-SA 4.0, to confirm, SHA256 f81f7c57...), author text. See `sources.yaml`. Licensing decided later.

## App-feature notes (data only)
Grammar concept entries exist for liaison/elision (`fr.a1.liaison-elision`), être auxiliary and agreement (`fr.a2.passe-compose-etre`, `fr.b1.accord-participe`), adjective agreement (`fr.a1.adjective-agreement`). 28 records carry `h_aspire`; verbs carry `aux` and class (`irregular-participle`, `pronominal`, spelling-change classes). Adjectives carry `fem`/`alt`, nouns `plural`.

## Remaining / needs a human
- Native review of A1-A2 glosses, IPA, verb classes, auxiliaries.
- Quebec notes (voiture/char, déjeuner/dîner, patate, chandail, chum, blonde, pouce...) need editorial review.
- Fuller expert pass for C1-C2; obtain a real CEFR reference to set `basis: reference`.
- Possibly add ~24 A1 items.

## Owner questions
1. Which CEFR reference/course progression should placements follow?
2. Prioritise native review of A1-A2 and Quebec notes?
3. How to treat uncertain regional variants?
4. Is a full C1-C2 expert pass wanted?
