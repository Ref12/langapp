import { describe, expect, it } from 'vitest'
import { esWordForms } from './spanish'
import type { FormWord } from '../forms/conjugate'
import type { WordFormRequest } from './word-forms'

const word = (lemma: string, cls: string, needs?: string[]): FormWord => ({ id: 'es.' + lemma + '.verb', lemma, cls, gloss: lemma, needs })
const rngOf = (seed: number) => () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647 }
const words = [word('hablar', 'ar:regular-ar', ['present']), word('tener', 'er:irregular-yo+stem-e-ie', ['present']), word('ser', 'er:fully-irregular', ['present']), word('ir', 'ir:fully-irregular', ['ir-a'])]
const request = (over: Partial<WordFormRequest> = {}): WordFormRequest => ({ stage: 'produce', count: 12, words, pool: words, taught: new Set(['es.a1.present']), inflected: [], rng: rngOf(7), ...over } as WordFormRequest)
const forms = esWordForms.wordForms
type Out = { form: string; formId?: string; name?: string; lemma: string; answer: string }
const ask = (req: WordFormRequest) => forms.exercises(req) as unknown as Out[]

describe('the Spanish Conjugate exercise', () => {
  it('is offered, asks a verb and a person, and expects a typed form', () => {
    expect(forms.offered).toBe(true)
    const out = ask(request())
    expect(out.length).toBeGreaterThan(0)
    for (const item of out) {
      expect(item.form).toBe('conjugate')
      expect((item as { typed?: boolean }).typed).toBe(true)
      expect(item.answer).toBeTruthy()
      expect((item as unknown as { accepted: string[] }).accepted).toContain(item.answer)
    }
  })
  it('asks only the Produce stage', () => {
    expect(ask(request({ stage: 'recognise' } as never))).toEqual([])
    expect(ask(request({ count: 0 }))).toEqual([])
  })
  it('never asks vosotros, and every answer is a real form of its verb', () => {
    const expected: Record<string, string[]> = { hablar: ['hablo', 'hablas', 'habla', 'hablamos', 'hablan'], tener: ['tengo', 'tienes', 'tiene', 'tenemos', 'tienen'], ser: ['soy', 'eres', 'es', 'somos', 'son'] }
    for (let seed = 1; seed < 30; seed++) for (const item of ask(request({ rng: rngOf(seed) }))) {
      expect(String(item.formId).endsWith('2p'), String(item.formId)).toBe(false)
      expect(String(item.name)).not.toMatch(/vosotros/)
      expect(expected[item.lemma], item.lemma).toContain(item.answer)
    }
  })
  it('asks a form only once its grammar is taught', () => {
    const none = ask(request({ taught: new Set() }))
    expect(none).toEqual([])
    const present = ask(request({ taught: new Set(['es.a1.present']) }))
    expect(present.some(item => item.lemma === 'ir')).toBe(false)
    const both = new Set<string>()
    for (let seed = 1; seed < 30; seed++) for (const item of ask(request({ taught: new Set(['es.a1.present', 'es.a1.ir-a']), rng: rngOf(seed) }))) both.add(item.lemma)
    expect(both.has('ir')).toBe(true)
  })
  it('is deterministic for one seed', () => {
    expect(ask(request({ rng: rngOf(3) }))).toEqual(ask(request({ rng: rngOf(3) })))
  })
  it('grades a typed form: right, almost for a missing accent, wrong otherwise', () => {
    const [item] = ask(request({ words: [word('estar', 'ar:fully-irregular', ['present'])], rng: rngOf(1), count: 1 }))
    const built = { ...item, surface: 'está' } as never
    expect(forms.grade('está', built)).toBe('right')
    expect(forms.grade('esta', built)).toBe('almost')
    expect(forms.grade('estan', built)).toBe('wrong')
    expect(forms.almost).toBe('Watch the accent:')
  })
})
