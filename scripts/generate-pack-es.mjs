// Writes the Spanish language pack's data (src/data/packs/es) and the Spanish look-up dictionary (src/data/dictionary/es.json) from the CEFR inventory under curriculum/spanish/cefr:
//   teaching/a1/sequence.yaml (modules and units, in its order), levels/a1|a2/vocabulary.yaml + grammar.yaml, verbs.yaml (classes, taught_after),
//   teaching/a1/sentences.yaml (optional: the other session's A1 sentences; without it no unit has a sentence and the sentence exercises are not offered).
// Nothing is read from the older practical program (curriculum/spanish outside cefr/) or from the Chinese lesson list. Deterministic: the same inputs give the same bytes.
// (No npm script: package.json is hashed into a generated characters zip.) Usage: node scripts/generate-pack-es.mjs [--check] [--root DIR]
import { existsSync, readFileSync } from 'node:fs'
import { join, relative, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import YAML from 'yaml'
import { createSpanish, splitLemma } from '../src/core/forms/spanish.mjs'
import { root as defaultRoot, writeAtomic } from './parallel-lessons-files.mjs'

export const PACK_DIR = 'src/data/packs/es'
export const DICTIONARY_FILE = 'src/data/dictionary/es.json'
export const CEFR_DIR = 'curriculum/spanish/cefr'
export const LEVEL = 'a1'
/** The band key of the catalog (1..6) of each CEFR level, and its name. */
export const BANDS = ['A1', 'A2', 'B1', 'B2', 'C1', 'C2']
const POS_NAMES = { noun: 'noun', verb: 'verb', adj: 'adjective', adv: 'adverb', pron: 'pronoun', det: 'determiner', conj: 'conjunction', prep: 'preposition', intj: 'interjection', num: 'numeral', phrase: 'phrase' }
/** Feminine nouns that take el in the singular (stressed a-). */
const EL_FEMININE = new Set(['agua', 'hambre', 'águila', 'alma', 'arma', 'área', 'aula', 'hacha'])

const readYaml = file => YAML.parse(readFileSync(file, 'utf8'))
const json = value => JSON.stringify(value, null, 1) + '\n'
const slug = text => text.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '')

/** The id of a vocabulary record without the language and the CEFR level: es.hablar.verb -> hablar--verb; a grammar id es.a1.present-ar -> present-ar. These are the labels (lb) the app keys knowledge on. */
export function labelOf(id) {
  const parts = id.split('.')
  if (parts[0] !== 'es') throw new Error('Not a Spanish id: ' + id)
  if (/^[a-c][12]$/.test(parts[1])) return parts.slice(2).join('.')
  return slug(parts[1]) + (parts.length > 2 ? '--' + parts.slice(2).join('-') : '')
}

/** The headword a learner sees: a noun with its article (el libro, la mano, el/la estudiante, el amigo / la amiga). */
export function headword(record) {
  if (record.pos !== 'noun' || !record.gender) return record.lemma
  const lemma = record.lemma
  switch (record.gender) {
    case 'm': return 'el ' + lemma
    case 'f': return (EL_FEMININE.has(lemma) ? 'el ' : 'la ') + lemma
    case 'mf': return 'el/la ' + lemma
    case 'm/f': return 'el ' + lemma + ' / la ' + (lemma.endsWith('o') ? lemma.slice(0, -1) + 'a' : lemma.endsWith('or') || lemma.endsWith('n') || lemma.endsWith('s') ? lemma + 'a' : lemma)
    default: throw new Error('Unknown gender ' + record.gender + ' of ' + record.id)
  }
}

/** The text of a sentence cut into tokens: words and punctuation; a word is linked to the listed vocabulary words it spells (the lemma, its plural, or a form of the verb), nothing is guessed. */
export function tokenize(text, wordsOfSentence, formsOf) {
  const out = []
  const pieces = text.match(/[\p{L}\p{N}'’-]+|[^\p{L}\p{N}\s]|\s+/gu) ?? []
  for (const piece of pieces) {
    if (/^\s+$/u.test(piece)) { out.push({ punctuation: ' ' }); continue }
    if (!/[\p{L}\p{N}]/u.test(piece)) { out.push({ punctuation: piece }); continue }
    const key = piece.toLowerCase()
    const hits = wordsOfSentence.filter(word => formsOf(word).has(key))
    out.push(hits.length === 1 ? { word: hits[0].lb, text: piece } : { text: piece })
  }
  return out
}

/**
 * The other register of a sentence whose English "you" does not decide tú or usted: tú <-> usted, the verb's second-person form <-> its third-person form (a reflexive's clitic with it: te llamas <-> se llama), tu <-> su.
 * It works on each clause of a dialogue alone (a . ! ? or / ends one) and only where the clause names tú or usted, or has a second-person verb form. Undefined when the English says who (sir, ma'am, you all),
 * when no clause changes, or when a form it cannot swap safely is left (ti, contigo, ustedes, a loose te or se).
 */
export function youVariant(text, english, conjTables) {
  if (!/\byou(r|rs|rself)?\b/i.test(english.split(' | ')[0]) || /\b(sir|ma'am|madam|miss|you all|y'all|folks)\b/i.test(english)) return undefined
  const toThird = new Map(), toSecond = new Map()
  for (const table of conjTables) {
    const cell = id => table.find(row => row.id === id)?.form
    const two = cell('2s'), three = cell('3s')
    if (two && three && two !== three) { toThird.set(two.toLowerCase(), three); toSecond.set(three.toLowerCase(), two) }
  }
  const escape = value => value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
  const alternation = map => new RegExp('(?<![\\p{L}])(' + [...map.keys()].sort((x, y) => y.length - x.length).map(escape).join('|') + ')(?![\\p{L}])', 'giu')
  const secondForms = alternation(toThird), thirdForms = alternation(toSecond)
  const caseOf = (from, to) => from[0] !== from[0].toLowerCase() ? to[0].toUpperCase() + to.slice(1) : to
  let changed = false
  const out = text.replace(/[^.!?/]+/gu, clause => {
    const hasTu = /(?<![\p{L}])(tú|tu|tus)(?![\p{L}])/iu.test(clause)
    const hasUsted = /(?<![\p{L}])(usted|su|sus)(?![\p{L}])/iu.test(clause) && /(?<![\p{L}])usted(?![\p{L}])/iu.test(clause)
    secondForms.lastIndex = 0
    const hasSecondVerb = secondForms.test(clause)
    if (hasTu && hasUsted) return clause
    if (/(?<![\p{L}])(ti|contigo|ustedes|vosotros)(?![\p{L}])/iu.test(clause)) throw new Error('unsafe')
    const toUsted = hasTu || (!hasUsted && hasSecondVerb)
    if (!toUsted && !hasUsted) return clause
    const pronoun = toUsted ? { 'tú': 'usted', tu: 'su', tus: 'sus' } : { usted: 'tú', su: 'tu', sus: 'tus' }
    let next = clause.replace(toUsted ? secondForms : thirdForms, form => caseOf(form, (toUsted ? toThird : toSecond).get(form.toLowerCase())))
    next = next.replace(/(?<![\p{L}])[\p{L}]+(?![\p{L}])/gu, word => pronoun[word.toLowerCase()] ? caseOf(word, pronoun[word.toLowerCase()]) : word)
    if (next !== clause) changed = true
    return next
  })
  return changed ? out : undefined
}

/** The spellings a word may take in a sentence, lower case. */
function spellings(record, conj) {
  const set = new Set([record.lemma.toLowerCase()])
  for (const part of record.lemma.toLowerCase().split(/\s*[/,]\s*/)) set.add(part)
  if (record.pos === 'noun' || record.pos === 'adj') {
    const lemma = record.lemma.toLowerCase()
    const plural = record.plural ?? (/[aeiouáéíóú]$/.test(lemma) ? lemma + 's' : lemma.endsWith('z') ? lemma.slice(0, -1) + 'ces' : lemma + 'es')
    set.add(plural.toLowerCase())
    if (record.pos === 'adj' || record.gender === 'm/f') { if (lemma.endsWith('o')) for (const ending of ['a', 'os', 'as']) set.add(lemma.slice(0, -1) + ending); else if (record.gender === 'm/f') set.add(lemma + 'a'), set.add(lemma + 'as') }
  }
  if (record.pos === 'verb') {
    const { base } = splitLemma(record.lemma)
    for (const cell of conj.table) set.add(cell.form.toLowerCase().replace(/^(?:me|te|se|nos|os) /, ''))
    set.add(base); set.add(conj.gerund.toLowerCase().replace(/se$/, '').replace(/ándo$/, 'ando').replace(/iéndo$/, 'iendo'))
  }
  return set
}

/** The whole pack in memory: { files: Map(path -> text), report }. */
export function buildEsPack(base = defaultRoot) {
  const dir = join(base, CEFR_DIR)
  const es = createSpanish(JSON.parse(readFileSync(join(base, 'src/data/forms/es.json'), 'utf8')))
  const sequence = readYaml(join(dir, 'teaching', LEVEL, 'sequence.yaml'))
  const vocabulary = readYaml(join(dir, 'levels', LEVEL, 'vocabulary.yaml'))
  const grammar = readYaml(join(dir, 'levels', LEVEL, 'grammar.yaml'))
  const verbs = readYaml(join(dir, 'verbs.yaml'))
  const verbById = new Map(verbs.map(verb => [verb.id, verb]))
  const sentencesFile = join(dir, 'teaching', LEVEL, 'sentences.yaml')
  const sentences = existsSync(sentencesFile) ? readYaml(sentencesFile) ?? [] : []

  // ---- vocabulary ----
  const labels = new Map()
  const conjOf = new Map()
  const vocabRecords = vocabulary.map(record => {
    const lb = labelOf(record.id)
    if (labels.has(lb)) throw new Error('Two records share the label ' + lb + ': ' + labels.get(lb) + ' and ' + record.id)
    labels.set(lb, record.id)
    const out = { id: record.id, ch: headword(record), pr: record.lemma, ds: record.gloss, lb, ps: POS_NAMES[record.pos] ?? record.pos }
    if (!POS_NAMES[record.pos]) throw new Error('Unknown part of speech ' + record.pos + ' of ' + record.id)
    if (record.gender) out.gn = record.gender
    if (record.region_note) out.rn = record.region_note
    if (record.register) out.rg = record.register
    if (record.plural) out.pl = record.plural
    if (record.pos === 'verb') {
      const verb = verbById.get(record.id)
      if (!verb) throw new Error('verbs.yaml has no entry for ' + record.id)
      const table = es.presentTable(record.lemma, verb.class, verb.group)
      const gerund = es.conjugate(record.lemma, verb.class, { nonFinite: 'gerund' }, verb.group)
      conjOf.set(record.id, { table, gerund })
      out.cl = verb.group + ':' + verb.class.join('+')
      out.vt = table.map(cell => cell.form)
      out.ge = gerund
      out.ta = (verb.taught_after ?? []).map(id => labelOf('es.' + LEVEL + '.' + id))
    }
    return out
  })
  const grammarLabels = new Map()
  const grammarRecords = grammar.map(item => {
    const lb = labelOf(item.id)
    if (labels.has(lb) || grammarLabels.has(lb)) throw new Error('Two records share the label ' + lb)
    grammarLabels.set(lb, item.id)
    const out = { id: item.id, pt: item.name, pr: item.name, ds: item.explain, st: item.name, lb }
    if (item.forms?.length) out.forms = item.forms.map(String)
    if (item.concept === true) out.concept = true
    return out
  })
  const byId = new Map([...vocabRecords.map(record => [record.id, { record, kind: 'vocabulary' }]), ...grammarRecords.map(record => [record.id, { record, kind: 'grammar' }])])
  for (const record of vocabRecords) for (const label of record.ta ?? []) if (!grammarLabels.has(label)) throw new Error(record.id + ' is taught after the unknown grammar ' + label)

  // ---- units, in the order of sequence.yaml ----
  const groups = []
  const modules = []
  const unitOf = new Map()
  const seen = new Set()
  for (const module of sequence.modules) {
    const from = groups.length + 1
    for (const unit of module.units) {
      const number = groups.length + 1
      const items = unit.items.map(id => {
        const found = byId.get(id)
        if (!found) throw new Error('sequence.yaml unit ' + unit.id + ' names an unknown item ' + id)
        if (seen.has(id)) throw new Error('sequence.yaml names ' + id + ' twice')
        seen.add(id)
        unitOf.set(id, number)
        return { kind: found.kind, ref: found.record.lb }
      })
      groups.push({ id: unit.id.replace(/\./g, '-'), units: items, examples: [], source: unit.id })
    }
    modules.push({ id: module.id.replace(/\./g, '-'), title: module.title, from, to: groups.length })
  }
  for (const record of [...vocabRecords, ...grammarRecords]) if (!seen.has(record.id)) throw new Error(record.id + ' is in the inventory but in no unit of sequence.yaml')

  // ---- sentences (the other session's file) ----
  const recordOf = id => byId.get(id)?.record
  const phrases = []
  const wordSets = new Map()
  const formsOf = word => { let set = wordSets.get(word.id); if (!set) { set = spellings(word.raw, conjOf.get(word.id) ?? { table: [], gerund: '' }); wordSets.set(word.id, set) } return set }
  const rawById = new Map(vocabulary.map(record => [record.id, record]))
  const problems = []
  const unitNumberOfName = new Map(groups.map((group, index) => [group.source, index + 1]))
  for (const sentence of sentences) {
    const where = 'sentence ' + sentence.id
    const number = unitNumberOfName.get(sentence.unit)
    if (!number) throw new Error(where + ' names an unknown unit ' + sentence.unit)
    for (const id of [...(sentence.words ?? []), ...(sentence.grammar ?? [])]) {
      if (!recordOf(id)) throw new Error(where + ' uses an unknown item ' + id)
      if (unitOf.get(id) > number) problems.push(where + ' (unit ' + sentence.unit + ') uses ' + id + ', taught in a later unit')
    }
    if (!sentence.es || !sentence.en) throw new Error(where + ' has no es or en')
  }
  if (problems.length) throw new Error('The sentences use words or grammar before they are taught:\n  ' + problems.join('\n  '))
  let phraseId = 0
  for (const sentence of sentences) {
    const number = unitNumberOfName.get(sentence.unit)
    const words = (sentence.words ?? []).map(id => ({ ...recordOf(id), raw: rawById.get(id) }))
    const tokens = tokenize(sentence.es, words, formsOf)
    const grammarLabelsOf = (sentence.grammar ?? []).map(id => recordOf(id).lb)
    const group = groups[number - 1]
    let youAlt
    try { youAlt = youVariant(sentence.es, [sentence.en, ...(sentence.alt_en ?? [])].join(' | '), [...conjOf.values()].map(entry => entry.table)) } catch { youAlt = undefined }
    group.examples.push({ id: 'es-' + sentence.id, segments: tokens, translation: sentence.en, grammar: grammarLabelsOf, ...(sentence.alt_en?.length ? { alt: sentence.alt_en } : {}), ...(youAlt ? { accepts: [youAlt] } : {}) })
    phraseId++
    phrases.push({ id: phraseId, zh: sentence.es, py: sentence.es, en: sentence.en, words: words.map(word => word.lb), ...(grammarLabelsOf.length ? { grammar: grammarLabelsOf } : {}), source: 'catalog', checked: true, readyAt: number, tokens, ...(sentence.alt_en?.length ? { alt: sentence.alt_en } : {}), ...(youAlt ? { accepts: [youAlt] } : {}), sid: sentence.id })
  }
  // sentences' ids the knowledge keys on: nothing here; phrase ids are numbered in the file's order

  const wordsIndex = {}
  for (const phrase of phrases) for (const label of phrase.words) wordsIndex[label] = (wordsIndex[label] ?? 0) + 1
  const band = {
    schemaVersion: 1, band: '1', alignment: LEVEL,
    vocabulary: vocabRecords, grammar: grammarRecords,
    groups: groups.map(({ source, ...group }) => group),
  }
  const index = { schemaVersion: 1, bands: [{ band: '1', alignment: LEVEL, vocabulary: vocabRecords.length, grammar: grammarRecords.length, groups: groups.length }] }
  const moduleFile = { schemaVersion: 1, bands: [{ band: LEVEL, modules }] }
  const phraseBand = { schemaVersion: 2, band: '1', phrases: phrases.map(({ sid, ...phrase }) => phrase) }
  const phraseIndex = { schemaVersion: 1, bands: { '1': { count: phrases.length, words: wordsIndex } } }
  const files = new Map([
    [PACK_DIR + '/band-1.generated.json', json(band)],
    [PACK_DIR + '/index.generated.json', json(index)],
    [PACK_DIR + '/modules.generated.json', json(moduleFile)],
    [PACK_DIR + '/phrases-band-1.json', json(phraseBand)],
    [PACK_DIR + '/phrases-index.json', json(phraseIndex)],
    [DICTIONARY_FILE, json(buildDictionary(base, es, dir, verbs))],
  ])
  return { files, report: { vocabulary: vocabRecords.length, grammar: grammarRecords.length, modules: modules.length, units: groups.length, sentences: phrases.length } }
}

/** The look-up dictionary: the reviewed A2 words (the A1 words are the lessons' own vocabulary). Rows: id, form (with article), reading (always empty), meaning, part of speech, level index, region note, gender, present table. B1 and later are not shipped: their glosses are not reviewed yet. */
function buildDictionary(base, es, dir, verbs) {
  const pos = Object.values(POS_NAMES)
  const levels = ['A1', 'A2']
  const verbById = new Map(verbs.map(verb => [verb.id, verb]))
  const words = []
  const a1 = new Set(readYaml(join(dir, 'levels', LEVEL, 'vocabulary.yaml')).map(record => record.id))
  const a2 = readYaml(join(dir, 'levels', 'a2', 'vocabulary.yaml'))
  for (const record of a2) {
    if (a1.has(record.id)) continue
    if (!POS_NAMES[record.pos]) throw new Error('Unknown part of speech ' + record.pos + ' of ' + record.id)
    let table = ''
    if (record.pos === 'verb') {
      const verb = verbById.get(record.id)
      if (verb) table = es.presentTable(record.lemma, verb.class, verb.group).map(cell => cell.form).join('|')
    }
    words.push([record.id, headword(record), '', record.gloss, pos.indexOf(POS_NAMES[record.pos]), 1, record.region_note ?? '', record.gender ?? '', table])
  }
  return { v: 1, lang: 'es', levels, pos, words, grammar: [] }
}

export function main(argv = process.argv.slice(2)) {
  const args = [...argv]
  const check = args.includes('--check')
  const rootAt = args.indexOf('--root')
  const base = rootAt >= 0 ? resolve(args[rootAt + 1]) : defaultRoot
  const { files, report } = buildEsPack(base)
  const stale = []
  for (const [path, text] of files) {
    const file = join(base, path)
    if (existsSync(file) && readFileSync(file, 'utf8') === text) continue
    stale.push(path)
    if (!check) writeAtomic(file, text)
  }
  console.log('Spanish pack data ' + (check ? 'checked' : 'generated') + ': ' + JSON.stringify(report))
  if (check && stale.length) { for (const path of stale) console.error('Stale Spanish pack data: ' + relative(base, join(base, path))); throw new Error('Run "node scripts/generate-pack-es.mjs" to regenerate the Spanish pack data.') }
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try { main() } catch (error) { console.error(error.message); process.exitCode = 1 }
}
