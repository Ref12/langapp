# A1 course order and sentences (2026-11-27)

Scripts and decisions for `teaching/a1/sequence.yaml` (new order) and `teaching/a1/sentences.yaml`.

## Course order
- `build_sequence.py` rebuilds the sequence from `sequence-before.yaml` (the 2026-11-18 frequency order): hand-placed head units per module, the rest of each module chunked in the old order. It also writes the `es.phrase.*` records (65) and moves six ordinals (quinto..décimo) to A2; the A2 records `de nada` and `con permiso` became A1 `es.phrase.*` records.
- Module order kept (it already matches the standard path); titles: m01 renamed "Greet and introduce yourself", m02 "Say your name and origin".
- Inside modules: grammar first and function words where a sentence first needs them (ser before the pronouns, `en` with vivir, `a`+contractions with ir, colors after a first noun), adj-agreement/negation/yes-no questions moved to m02, ir-a-infinitive to m17, tener-present to m03.

## Sentences
Roles (hexad gateway, ids from /v1/models): draft = DeepSeek-V4.1-Flash; reviewer A = gpt-6-luna (OpenAI family); reviewer B = claude-haiku-4.5 (Anthropic family); judge = claude-sonnet-5.5 (only the disputed sentences, per unit).
Stages (`pipeline.py`): draft per unit -> mechanical check/repair (`sentence_tools.py`: forms lexicon, every token accounted for by `words`, ids taught by the unit, no untaught tense form, ¿¡ present, no duplicates) with up to two fix rounds -> two reviewers per unit -> judge -> assemble. Raw results are in `work/`.
