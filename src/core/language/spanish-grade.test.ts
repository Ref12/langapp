import { describe, expect, it } from 'vitest'
import { ACCENT_KEYS, ACCENT_PAIRS, QUESTION_WORDS, gradeSpanish, unaccent } from './spanish-grade'

describe('Spanish accent grading', () => {
  it('accepts a right answer, ignoring capitals and punctuation', () => {
    expect(gradeSpanish('Ella está en casa.', ['ella está en casa'])).toMatchObject({ verdict: 'right' })
  })
  it('accepts a missing or wrong accent with a note', () => {
    expect(gradeSpanish('ella esta en casa', ['Ella está en casa'])).toEqual({ verdict: 'accent', closest: 'Ella está en casa', note: 'Watch the accent: está' })
    expect(gradeSpanish('ella estâ en casa', ['Ella está en casa']).verdict).toBe('accent')
    expect(gradeSpanish('Tambien come', ['También come']).note).toBe('Watch the accent: también')
  })
  for (const [a, b] of ["sí|si","tú|tu","él|el","mí|mi","sé|se","té|te","dé|de","más|mas"].map((p: string) => p.split('|'))) {
    it('does not accept ' + b + ' for ' + a + ' or the reverse', () => {
      expect(gradeSpanish(b, [a]).verdict).toBe('wrong')
      expect(gradeSpanish(a, [b]).verdict).toBe('wrong')
    })
  }
  it('lists those pairs', () => {
    const flat = ACCENT_PAIRS.map(pair => pair.join('|'))
    for (const p of ["sí|si","tú|tu","él|el","mí|mi","sé|se","té|te","dé|de","más|mas"]) expect(flat.includes(p) || flat.includes(p.split('|').reverse().join('|')), p).toBe(true)
  })
  it('is strict about question words in a question and lenient elsewhere', () => {
    expect(QUESTION_WORDS.length).toBeGreaterThan(5)
    expect(gradeSpanish('¿Que quieres?', ['¿Qué quieres?']).verdict).toBe('wrong')
    expect(gradeSpanish('¿Como estas?', ['¿Cómo estás?']).verdict).toBe('wrong')
    expect(gradeSpanish('¿Cómo estás?', ['¿Cómo estás?']).verdict).toBe('right')
  })
  it('never treats ñ and n as the same letter', () => {
    expect(gradeSpanish('ano', ['año']).verdict).toBe('wrong')
    expect(gradeSpanish('año', ['ano']).verdict).toBe('wrong')
    expect(unaccent('Señor él')).toBe('Señor el')
  })
  it('accepts either of several wordings, such as tú and usted', () => {
    const accepted = ['¿Cómo estás?', '¿Cómo está?']
    expect(gradeSpanish('como esta', accepted).verdict).toBe('wrong')
    expect(gradeSpanish('¿Cómo está?', accepted).verdict).toBe('right')
    expect(gradeSpanish('¿Cómo estás?', accepted).verdict).toBe('right')
  })
  it('marks a different word wrong and an empty answer wrong', () => {
    expect(gradeSpanish('casa', ['perro']).verdict).toBe('wrong')
    expect(gradeSpanish('  ', ['perro']).verdict).toBe('wrong')
  })
  it('has the accent key row', () => {
    expect(ACCENT_KEYS).toEqual(['á', 'é', 'í', 'ó', 'ú', 'ü', 'ñ', '¿', '¡'])
  })
})
