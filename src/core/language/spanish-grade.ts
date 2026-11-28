// Typing Spanish: how a typed answer is marked. A missing or wrong accent is accepted with a note, except where the accent makes another word (si / sí, tu / tú ...) or marks a question word
// in a question; n and ñ are different letters and never lenient (ano is not año). Plain functions, no imports: the Conjugate exercise, the typed sentence and the tests share them.

/** Pairs of words that differ only by an accent and mean different things: typing one for the other is wrong. Both spellings of each pair. */
export const ACCENT_PAIRS: readonly (readonly [string, string])[] = [['sí', 'si'], ['tú', 'tu'], ['él', 'el'], ['mí', 'mi'], ['sé', 'se'], ['té', 'te'], ['dé', 'de'], ['más', 'mas']]
/** Question words: the accent is the question; without it the word is another one when the sentence asks. */
export const QUESTION_WORDS: readonly (readonly [string, string])[] = [['qué', 'que'], ['cómo', 'como'], ['cuál', 'cual'], ['cuáles', 'cuales'], ['quién', 'quien'], ['quiénes', 'quienes'], ['dónde', 'donde'], ['cuándo', 'cuando'], ['cuánto', 'cuanto'], ['cuánta', 'cuanta'], ['cuántos', 'cuantos'], ['cuántas', 'cuantas']]

const MARKS = /[\u0300-\u036f]/g
/** A word without its accents, but with ñ kept: the comparison key of a lenient match. */
export function unaccent(text: string): string {
  return text.normalize('NFC').replace(/ñ/g, '\uE001').replace(/Ñ/g, '\uE002').normalize('NFD').replace(MARKS, '').replace(/\uE001/g, 'ñ').replace(/\uE002/g, 'Ñ').normalize('NFC')
}
const words = (text: string): string[] => text.normalize('NFC').toLowerCase().replace(/[^\p{L}\p{N}\s]/gu, ' ').split(/\s+/u).filter(Boolean)
const pairOf = (list: readonly (readonly [string, string])[], a: string, b: string) => list.some(([x, y]) => (x === a && y === b) || (x === b && y === a))

export interface SpanishGrade {
  /** right: as written; accent: right apart from accents that do not change the word (accepted, with a note); wrong. */
  verdict: 'right' | 'accent' | 'wrong'
  /** The accepted wording that matched or came closest. */
  closest: string
  /** For accent: "Watch the accent: está" (the words the learner wrote without or with a wrong accent, as they are written). */
  note?: string
}

/** Marks a typed answer against the accepted wordings. Capitals and the punctuation around the words do not count. */
export function gradeSpanish(given: string, accepted: readonly string[]): SpanishGrade {
  const typed = words(given)
  let closest = accepted[0] ?? ''
  if (!typed.length) return { verdict: 'wrong', closest }
  let best: SpanishGrade | undefined
  for (const candidate of accepted) {
    const meant = words(candidate)
    if (meant.length !== typed.length) continue
    const asks = /[?\u00bf]/.test(candidate)
    let exact = true, ok = true
    const slips: string[] = []
    meant.forEach((word, index) => {
      const got = typed[index]
      if (got === word) return
      exact = false
      if (unaccent(got) !== unaccent(word)) { ok = false; return }
      if (pairOf(ACCENT_PAIRS, got, word) || (asks && pairOf(QUESTION_WORDS, got, word)) || (!asks && false)) { ok = false; return }
      slips.push(word)
    })
    if (!ok) { if (!best) closest = candidate; continue }
    const grade: SpanishGrade = exact ? { verdict: 'right', closest: candidate } : { verdict: 'accent', closest: candidate, note: 'Watch the accent: ' + slips.join(', ') }
    if (!best || (grade.verdict === 'right' && best.verdict !== 'right')) best = grade
  }
  return best ?? { verdict: 'wrong', closest }
}

/** The keys of the accent row under a Spanish typing field. */
export const ACCENT_KEYS: readonly string[] = ['á', 'é', 'í', 'ó', 'ú', 'ü', 'ñ', '¿', '¡']
