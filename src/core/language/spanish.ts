// The Spanish pack's identity pieces: what makes two sentences the same sentence, how a typed sentence and a typed word are marked, and the Dictionary's search (accent-blind, article-blind).
// Spanish is a Latin-script language with no reading line: its text is its own reading. Nothing here is a copy of the Chinese, Japanese or Korean code.
import type { Blanked, BlankInput, DistractorInput, SentenceForms, SentenceGrade, SentenceInput } from './sentence-forms'
import type { PhraseIdentity } from './phrase-identity'
import type { PackWordForms, WordForms } from './word-forms'
import type { ReadingInput } from './reading-input'
import type { DictGrammar, DictWord } from './dictionary-file'
import type { LookupSearch, PackDictionary, PackLookup, PackPhrases, PhraseSearch, PhraseSearchRow, UnitSearch } from './dictionary'
import { gradeSpanish, unaccent } from './spanish-grade'
import { ASKED_PERSONS, parseClass, spanish, splitLemma, type PersonCell } from '../forms/es'
import type { WordFormExercise, WordFormRequest } from './word-forms'
import { canonicalTimeOrder, zhTime } from './time-order'

const NOT_LETTER = /[^\p{L}\p{N}\p{M}]/gu
/** Letters and numbers only, capitals, accents' absence and punctuation do not count; ñ stays ñ. Two sentences with the same key are the same sentence. */
export const spanishKey = (text: string): string => unaccent(text.normalize('NFC').toLowerCase()).replace(NOT_LETTER, '')
const wordsOf = (text: string): string[] => text.normalize('NFC').split(/[\s]+/u).map(word => word.replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}]+$/gu, '')).filter(Boolean)

export const esIdentity: PhraseIdentity = {
  phraseKey: text => spanishKey(text) + (/[?\u00bf]/.test(text) ? '?' : ''),
  segment: text => wordsOf(text),
  canonicalTimeOrder: words => canonicalTimeOrder(words, { ...zhTime, words: new Set(), pattern: undefined, numeral: undefined, unit: undefined, bareUnit: false, timeParticles: [], subjectParticles: [], requireSubjectParticle: true }),
}

export const esReadingInput: ReadingInput = {
  grade: (answer, accepted) => ({ verdict: accepted.some(item => spanishKey(item) === spanishKey(answer)) ? 'correct' : 'wrong' }),
  nearNote: '', audioIsAnswer: false, takesLearningScript: true, marks: false,
}

/** A typed or built Spanish sentence against the accepted wordings: right, right with an accent note (the verdict stays correct), or shown to the learner. */
function gradeSentence(input: SentenceInput): SentenceGrade {
  const typed = input.placed ? input.placed.join(' ') : input.text
  const result = gradeSpanish(typed, input.accepted)
  if (result.verdict === 'wrong') return { verdict: 'diff', closest: result.closest, alternative: false, differences: [], ignored: [], messages: [] }
  const alternative = input.accepted.length > 0 && result.closest !== input.accepted[0]
  return { verdict: 'correct', closest: result.closest, alternative, differences: [], ignored: [], messages: result.note ? [result.note] : [], ...(result.note ? { note: result.note } : {}) }
}

function blank({ sentence, target, known, rng, shuffle }: BlankInput): Blanked | undefined {
  const form = target.pr
  const found = new RegExp('(^|[^\\p{L}])(' + form.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + ')(?![\\p{L}])', 'iu').exec(sentence)
  if (!found) return undefined
  const answer = found[2]
  const wrong = shuffle(known.filter(unit => unit.ref !== target.ref && unit.pr && unit.pr.toLowerCase() !== answer.toLowerCase() && !sentence.toLowerCase().includes(unit.pr.toLowerCase())), rng).map(unit => unit.pr).slice(0, 3)
  if (wrong.length < 2) return undefined
  return { gapped: sentence.slice(0, found.index + found[1].length) + '____' + sentence.slice(found.index + found[1].length + answer.length), answer, wrong }
}

export const esSentence: SentenceForms = {
  spell: () => undefined,
  meaningText: phrase => phrase.en,
  sameMeaningApartFromWho: () => false,
  gradeSentence,
  distractors: ({ tiles, known, rng, shuffle }: DistractorInput) => {
    const inside = new Set(tiles.map(tile => tile.toLowerCase()))
    return shuffle(known.map(unit => unit.shown).filter(form => form && !form.includes(' ') && !inside.has(form.toLowerCase())), rng).slice(0, tiles.length >= 4 ? 2 : 1)
  },
  blank,
}

/** Spanish "almost": the letters are right, an accent is off. */
export const ES_ALMOST = 'Almost: mind the accent.'

// ---- search ----
/** A search key: lower case, accents and the article folded (ñ kept). */
export const foldEs = (text: string): string => unaccent(text.normalize('NFKC').toLowerCase()).replace(/\s+/g, ' ').trim()
const stripArticle = (value: string) => value.replace(/^(?:el|la|los|las|un|una|to|a|an|the)\s+/, '').replace(/^el\/la\s+/, '')
interface EsKeys { text: string[]; ds: string; note: string }
const keysOfText = (text: string[], ds: string, note = ''): EsKeys => ({ text: text.map(foldEs), ds: ds.toLowerCase(), note: foldEs(note) })
export function spanishRanker(query: string): { empty: boolean; rank(keys: EsKeys): number | undefined } {
  const q = foldEs(query)
  if (!q) return { empty: true, rank: () => 0 }
  const bare = stripArticle(q)
  const english = query.trim().toLowerCase()
  return {
    empty: false,
    rank(keys) {
      let best: number | undefined
      const take = (value: number) => { if (best === undefined || value < best) best = value }
      for (const key of keys.text) {
        const plain = stripArticle(key)
        if (key === q || plain === bare) take(0); else if (plain.startsWith(bare)) take(1); else if (plain.includes(bare)) take(1.4)
      }
      if (keys.note && keys.note.includes(q)) take(1.8)
      const parts = keys.ds.split(/[;,/|]/).map(part => part.trim())
      if (parts.some(part => part === english || part.replace(/^(?:to|a|an|the)\s+/, '') === english.replace(/^(?:to|a|an|the)\s+/, ''))) take(2)
      else if (keys.ds.includes(english)) take(3)
      return best
    },
  }
}
type CatalogUnit = Parameters<UnitSearch['rank']>[0]
const unitKeys = new WeakMap<object, EsKeys>()
function keysOf(unit: CatalogUnit): EsKeys {
  const cached = unitKeys.get(unit.record)
  if (cached) return cached
  let value: EsKeys
  if (unit.kind === 'vocabulary') {
    const record = unit.record
    const forms = [record.ch, record.pr, ...(record.vt ?? [])]
    value = keysOfText(forms, record.ds, record.rn ?? '')
  } else value = keysOfText([unit.record.pt, ...(unit.record.forms ?? [])], unit.record.ds)
  unitKeys.set(unit.record, value)
  return value
}
export const spanishUnitSearch = (query: string): UnitSearch => { const ranker = spanishRanker(query); return { empty: ranker.empty, rank: unit => ranker.empty ? 0 : ranker.rank(keysOf(unit)) } }
const lookupKeys = new WeakMap<object, EsKeys>()
const wordKeys = (word: DictWord): EsKeys => { let keys = lookupKeys.get(word); if (!keys) { keys = keysOfText([word.form, ...(word.reading ? [word.reading] : [])], word.meaning, word.note ?? ''); lookupKeys.set(word, keys) } return keys }
const grammarKeys = (item: DictGrammar): EsKeys => { let keys = lookupKeys.get(item); if (!keys) { keys = keysOfText([item.pattern], item.english); lookupKeys.set(item, keys) } return keys }
export function spanishLookupSearch(query: string): LookupSearch {
  const ranker = spanishRanker(query)
  return { empty: ranker.empty, word: word => ranker.empty ? 0 : ranker.rank(wordKeys(word)), grammar: item => ranker.empty ? 0 : ranker.rank(grammarKeys(item)) }
}
const phraseKeys = new WeakMap<object, EsKeys>()
export function spanishPhraseSearch(query: string): PhraseSearch {
  const ranker = spanishRanker(query)
  return { empty: ranker.empty, rank: (row: PhraseSearchRow) => { let keys = phraseKeys.get(row); if (!keys) { keys = keysOfText([row.text], row.en); phraseKeys.set(row, keys) } return ranker.empty ? 0 : ranker.rank(keys) } }
}

export const esLookup: PackLookup = { load: inCatalog => import('./lookup-es').then(module => module.loadSpanishLookup(inCatalog)), levelName: level => level }
export const esPhrases: PackPhrases = {
  intro: 'Every sentence of the lessons, with the words and grammar it uses. A sentence is ready when you know all its words and grammar.',
  placeholder: 'Spanish or English',
  columns: { text: 'Spanish', reading: '' },
  lang: 'es',
  reading: () => undefined,
  search: spanishPhraseSearch,
}
export const esDictionary: PackDictionary = {
  sections: { characters: false, phrases: true, draw: false, media: false },
  phrases: esPhrases,
  intro: 'Every word and grammar point in your lessons, and the reviewed A2 words beside them, separate from your knowledge set. Adding an item makes it eligible for review; it does not claim you know it.',
  placeholder: { vocabulary: 'Spanish word (accents optional) or English', grammar: 'Pattern or English' },
  footnote: 'Meanings are our own. Latin American (Mexican) Spanish is the reference; where Spain says it differently the entry says so. Review timing for each item in your knowledge set follows FSRS spaced repetition.',
  searchUnits: spanishUnitSearch,
  lookup: esLookup,
}

// ---- Conjugate: a verb and a person, type the present form ----
const STEMS: Record<string, string> = { 'stem-e-ie': 'e \u2192 ie', 'stem-o-ue': 'o \u2192 ue', 'stem-u-ue': 'u \u2192 ue', 'stem-e-i': 'e \u2192 i' }
/** One line of why: the ending, then what is irregular about the verb. */
function ruleLine(group: string, classes: readonly string[]): string {
  const base = '-' + group + ' verb: stem + the -' + group + ' endings'
  if (classes.includes('fully-irregular')) return 'Irregular: learn each form'
  const notes = classes.filter(name => STEMS[name] && !(name === 'stem-e-i' && classes.includes('stem-e-ie'))).map(name => 'the stem vowel changes (' + STEMS[name] + ') except in nosotros')
  if (classes.includes('irregular-yo')) notes.push('yo is irregular')
  if (classes.includes('spell-g-gu')) notes.push('g stays g')
  return notes.length ? base + '; ' + notes.join('; ') : base
}
const shuffled = <T,>(list: readonly T[], rng: () => number): T[] => { const out = [...list]; for (let i = out.length - 1; i > 0; i--) { const j = Math.floor(rng() * (i + 1)); [out[i], out[j]] = [out[j], out[i]] } return out }
const TENSE_NAME = 'Present'
/** Spanish: only Conjugate (Which form is this? needs inflected tokens in sentences, which the A1 sentence file may add later). Only the drilled persons are asked, never vosotros. */
export const esWordForms: PackWordForms = { wordForms: {
  offered: true,
  exercises(request: WordFormRequest): WordFormExercise[] {
    if (request.stage !== 'produce' || request.count <= 0) return []
    const taught = (word: { needs?: string[] }) => (word.needs ?? []).every(label => request.taught.has('es.a1.' + label))
    const candidates = shuffled(request.words.filter(word => word.cls.includes(':') && taught(word)), request.rng)
    const out: WordFormExercise[] = []
    for (let pass = 0; out.length < request.count && pass < 3; pass++) for (const word of candidates) {
      if (out.length >= request.count) break
      const { group, classes } = parseClass(word.cls)
      const lemma = word.lemma
      const cells = (spanish.cellsOf(lemma) as PersonCell[]).filter(cell => cell !== '2p')
      const asked = shuffled(ASKED_PERSONS.filter((person: { id: string; cell: string }) => (cells as string[]).includes(person.cell)), request.rng)[0]
      if (!asked) continue
      const answer = spanish.conjugate(lemma, classes, { tense: 'present', person: Number(asked.cell[0]) as 1 | 2 | 3, number: asked.cell[1] as 's' | 'p' }, group)
      if (!answer) continue
      out.push({
        form: 'conjugate', refs: [word.id], lemma, cls: word.cls, formId: 'present.' + asked.cell, name: TENSE_NAME + ', ' + asked.id, label: TENSE_NAME + ' (' + asked.id + ')', gloss: word.gloss,
        tiles: [], tileReadings: [], distractors: [], shuffled: [], typed: true, accepted: [answer], answer, rule: ruleLine(group, classes),
        irregular: classes.some(name => name === 'fully-irregular' || name === 'irregular-yo'), explanation: asked.id + ' + ' + lemma + ' in the present is ' + answer + '.',
      })
    }
    return out
  },
  grade: (given, answer) => { const result = gradeSpanish(given, [answer.surface]); return result.verdict === 'right' ? 'right' : result.verdict === 'accent' ? 'almost' : 'wrong' },
  almost: 'Watch the accent:',
} }
export { splitLemma }
export type { WordForms, PackWordForms }
