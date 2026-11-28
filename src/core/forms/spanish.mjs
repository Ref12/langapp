// The Spanish rule conjugator: a verb (lemma + its class from curriculum/spanish/cefr/verbs.yaml) and coordinates (mood x tense x person x number) give the form.
// Plain JavaScript with no imports, so the pack generator (scripts/generate-pack-es.mjs) and the app (core/forms/index.ts) share one conjugator; createSpanish(data) takes the irregular data (src/data/forms/es.json).
// Today the A1 coordinates: indicative present, plus the non-finite infinitive and gerund. A later tense is one more entry of TENSES (its own rule over the same class flags).
// Irregular forms are data (src/data/forms/es.json); the rules below make everything else, and spanish.test.ts checks the two against each other.

/** The persons of a table, in order. 2p (vosotros) is Spain's: shown for recognition, never drilled. */
export const PERSONS = [
  { id: '1s', person: 1, number: 's', pronoun: 'yo', drilled: true },
  { id: '2s', person: 2, number: 's', pronoun: 'tú', drilled: true },
  { id: '3s', person: 3, number: 's', pronoun: 'él / ella / usted', drilled: true },
  { id: '1p', person: 1, number: 'p', pronoun: 'nosotros / nosotras', drilled: true },
  { id: '3p', person: 3, number: 'p', pronoun: 'ustedes / ellos / ellas', drilled: true },
  { id: '2p', person: 2, number: 'p', pronoun: 'vosotros / vosotras', drilled: false, region: 'Spain' },
]
/** The ways a learner is asked for a person: what the question shows, and the cell it means. ustedes is the plural of tú and usted and takes the ellos form. */
export const ASKED_PERSONS = [
  { id: 'yo', cell: '1s' }, { id: 'tú', cell: '2s' }, { id: 'usted', cell: '3s' }, { id: 'él', cell: '3s' }, { id: 'ella', cell: '3s' },
  { id: 'nosotros', cell: '1p' }, { id: 'ustedes', cell: '3p' }, { id: 'ellos', cell: '3p' }, { id: 'ellas', cell: '3p' },
]
const CLITIC = { '1s': 'me', '2s': 'te', '3s': 'se', '1p': 'nos', '2p': 'os', '3p': 'se' }
const ENDINGS = {
  ar: { '1s': 'o', '2s': 'as', '3s': 'a', '1p': 'amos', '2p': 'áis', '3p': 'an' },
  er: { '1s': 'o', '2s': 'es', '3s': 'e', '1p': 'emos', '2p': 'éis', '3p': 'en' },
  ir: { '1s': 'o', '2s': 'es', '3s': 'e', '1p': 'imos', '2p': 'ís', '3p': 'en' },
}
const STEM_CELLS = new Set(['1s', '2s', '3s', '3p'])
const CELL_ORDER = ['1s', '2s', '3s', '1p', '2p', '3p']
// the order of the data file's lists: yo, tú, él, nosotros, vosotros, ellos
const DATA_AT = { '1s': 0, '2s': 1, '3s': 2, '1p': 3, '2p': 4, '3p': 5 }

const isVowel = ch => 'aeiouáéíóú'.includes(ch)
const lastIndexOfVowel = (text, vowel) => text.lastIndexOf(vowel)
function replaceAt(text, at, from, to) { return text.slice(0, at) + to + text.slice(at + from.length) }

/** The lemma split into its base (without -se) and whether it is reflexive. */
export function splitLemma(lemma) {
  const reflexive = /(?:ar|er|ir|ír)se$/.test(lemma)
  return { base: reflexive ? lemma.slice(0, -2) : lemma, reflexive }
}
/** The group of a lemma: ar, er or ir (oír and reír end in -ír, group ir). */
export function groupOf(lemma) {
  const base = splitLemma(lemma).base
  const end = base.slice(-2)
  return end === 'ar' ? 'ar' : end === 'er' ? 'er' : 'ir'
}
const hasClass = (info, name) => info.classes.includes(name)
/** The info the rules read: the group and the class flags of verbs.yaml (a lemma with none is regular). */
export function verbInfo(lemma, classes = [], group) { return { lemma, group: group ?? groupOf(lemma), classes } }

const STEM_CHANGES = [['stem-e-ie', 'e', 'ie'], ['stem-o-ue', 'o', 'ue'], ['stem-u-ue', 'u', 'ue'], ['stem-e-i', 'e', 'i']]
function changeStem(stem, info) {
  for (const [name, from, to] of STEM_CHANGES) {
    if (!hasClass(info, name)) continue
    // stem-e-i together with stem-e-ie (sentir): the present has -ie-, the gerund and the preterite -i-
    if (name === 'stem-e-i' && hasClass(info, 'stem-e-ie')) continue
    const at = lastIndexOfVowel(stem, from)
    if (at < 0) continue
    return replaceAt(stem, at, from, to)
  }
  return stem
}

export const CONSTRUCTIONS = [{ id: 'ir-a', name: 'Going to (ir a + infinitive)' }, { id: 'estar-gerund', name: 'Happening now (estar + -ando / -iendo)' }]

/** The conjugator over the irregular data. */
export function createSpanish(data) {
/** The yo form when the class says it is irregular and the data does not list it: -zco after a vowel, -ngo, -lgo, -go by the shape of the stem. */
function irregularYo(base, stem) {
  if (data.irregularYo[base]) return data.irregularYo[base]
  if (/[aeiou]c$/.test(stem)) return stem.slice(0, -1) + 'zc' + 'o'
  if (/n$/.test(stem)) return stem + 'go'
  if (/l$/.test(stem)) return stem + 'go'
  return stem + 'go'
}

/** The present indicative, the six cells, made by rule only (no irregular table): the stem change in yo, tú, él and ellos; the irregular yo; g to j before -o. */
function presentByRule(lemma, classes = [], group) {
  const info = verbInfo(lemma, classes, group)
  const { base } = splitLemma(lemma)
  const stem = base.slice(0, -2), endings = ENDINGS[info.group]
  const out = {}
  for (const cell of CELL_ORDER) {
    const changed = STEM_CELLS.has(cell) ? changeStem(stem, info) : stem
    out[cell] = changed + endings[cell]
  }
  if (hasClass(info, 'irregular-yo')) out['1s'] = irregularYo(base, stem)
  else if (hasClass(info, 'spell-g-j')) out['1s'] = (STEM_CELLS.has('1s') ? changeStem(stem, info) : stem).replace(/g$/, 'j') + 'o'
  return out
}

/** The present of the lemma's base: the irregular table when the data has one, else the rules. */
function presentBase(base, info) {
  const table = data.presentIrregular[base]
  if (table) return Object.fromEntries(CELL_ORDER.map(cell => [cell, table[DATA_AT[cell]]]))
  return presentByRule(base, info.classes, info.group)
}

/** The gerund (without a clitic): the data's, -yendo after a vowel, the stem vowel of an -ir verb that changes it (-iendo), else -ando / -iendo. */
function gerundBase(base, info) {
  if (data.gerund[base]) return data.gerund[base]
  const stem = base.slice(0, -2)
  if (info.group === 'ar') return stem + 'ando'
  if (/[aeo]$/.test(stem) && !stem.endsWith('qu') && !stem.endsWith('gu')) return stem + 'yendo'
  if (info.group === 'ir') {
    if (hasClass(info, 'stem-e-ie') || hasClass(info, 'stem-e-i')) { const at = lastIndexOfVowel(stem, 'e'); if (at >= 0) return replaceAt(stem, at, 'e', 'i') + 'iendo' }
    if (hasClass(info, 'stem-o-ue')) { const at = lastIndexOfVowel(stem, 'o'); if (at >= 0) return replaceAt(stem, at, 'o', 'u') + 'iendo' }
  }
  return stem + 'iendo'
}
const accentGerund = gerund => gerund.replace(/ando$/, 'ándo').replace(/iendo$/, 'iéndo').replace(/yendo$/, 'yéndo')

/** The cells a verb is used in (a few verbs only have the third person: gustar, llover). */
function cellsOf(lemma) { return data.onlyThird[splitLemma(lemma).base] ?? CELL_ORDER }

/** Every form of the lemma in a tense, keyed by cell. The tenses (mood.tense) the conjugator knows; later levels add theirs here. */
const TENSES = {
  'indicative.present': (lemma, info) => {
    const { reflexive, base } = splitLemma(lemma)
    const bare = presentBase(base, info)
    return Object.fromEntries(CELL_ORDER.map(cell => [cell, reflexive ? CLITIC[cell] + ' ' + bare[cell] : bare[cell]]))
  },
}

/** The form at coordinates: { mood, tense, person: 1|2|3, number: 's'|'p' } for a finite form, { nonFinite: 'infinitive' | 'gerund' } for the others. Null when the coordinates are not one the conjugator makes. */
function conjugate(lemma, classes, coords, group) {
  const info = verbInfo(lemma, classes, group)
  if (coords.nonFinite === 'infinitive') return lemma
  if (coords.nonFinite === 'gerund') {
    const { base, reflexive } = splitLemma(lemma)
    const bare = gerundBase(base, info)
    return reflexive ? accentGerund(bare) + 'se' : bare
  }
  const rule = TENSES[(coords.mood ?? 'indicative') + '.' + coords.tense]
  if (!rule) return null
  const cell = coords.person + coords.number
  if (!CELL_ORDER.includes(cell) || !cellsOf(lemma).includes(cell) && cell !== '2p') return null
  return rule(lemma, info)[cell] ?? null
}

/** The present table of a lemma: [{ id, pronoun, form, region?, drilled }] for the cells the verb is used in. */
function presentTable(lemma, classes, group) {
  const forms = TENSES['indicative.present'](lemma, verbInfo(lemma, classes, group))
  const cells = cellsOf(lemma)
  return PERSONS.filter(person => cells.includes(person.id) || (person.id === '2p' && cells === CELL_ORDER)).map(person => ({ id: person.id, pronoun: person.pronoun, form: forms[person.id], ...(person.region ? { region: person.region } : {}), drilled: person.drilled }))
}

/** The constructions of A1: ir a + infinitive and estar + gerund, made from the person's forms of ir and estar. */
function construction(kind, lemma, classes, cell, group) {
  const { base, reflexive } = splitLemma(lemma)
  const clitic = reflexive ? CLITIC[cell] + ' ' : ''
  if (kind === 'ir-a') return clitic + presentBase('ir', verbInfo('ir', [], 'ir'))[cell] + ' a ' + base
  if (kind === 'estar-gerund') return clitic + presentBase('estar', verbInfo('estar', [], 'ar'))[cell] + ' ' + gerundBase(base, verbInfo(base, classes, group ?? groupOf(base)))
  return null
}

return { presentByRule, gerundBase, cellsOf, TENSES, conjugate, presentTable, construction, irregularVerbs: Object.keys(data.presentIrregular) }
}
