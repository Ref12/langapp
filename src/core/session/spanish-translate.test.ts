// @vitest-environment node
import { afterAll, beforeAll, describe, expect, it } from 'vitest'
import { getPack } from '../language'
import { setBuildLanguageForTests } from '../storage-names'
import { loadCatalog, resetCatalogCache, type Catalog } from '../study/catalog'
import { shippedPhrases } from '../phrases/bank'
import type { BankPhrase } from '../phrases/contracts'
import { buildTranslate, type FormContext } from './bank-forms'
import { gradeSentenceMeaning } from './grade'
import type { TextItem } from './types'

let catalog: Catalog
let bank: BankPhrase[]
const slot = { id: 's', stage: 'produce' as const, refs: [], round: 0 }
const find = (es: string) => bank.find(phrase => phrase.zh === es)!
const context = (): FormContext => ({ catalog, forms: new Set(), knownUnits: [], bank, seed: 3 })
const fromEnglish = (es: string) => buildTranslate(slot, 'translate-en-zh', find(es), context()) as TextItem
const toEnglish = (es: string) => buildTranslate(slot, 'translate-zh-en', find(es), context()) as TextItem
/** A Spanish sentence typed from its English, as the question screen grades it. */
const typed = (item: TextItem, text: string) => getPack().gradeSentence({ text, accepted: item.accepted, spelled: item.spelled, forms: new Set(), optional: item.optional, english: item.prompt })
/** An English translation typed from the Spanish. */
const english = (item: TextItem, text: string) => gradeSentenceMeaning(text, item.accepted, false)

beforeAll(async () => {
  setBuildLanguageForTests('es'); resetCatalogCache()
  catalog = await loadCatalog()
  const all = new Map<string, BankPhrase>()
  for (const band of Object.keys(getPack().phrases.bands)) for (const list of Object.values(await shippedPhrases(band))) for (const phrase of list) all.set(String(phrase.id), phrase)
  bank = [...all.values()]
}, 60000)
afterAll(() => { setBuildLanguageForTests(undefined); resetCatalogCache() })

describe('Spanish translation, on the course sentences', () => {
  it('has the sentences of the course with their alternatives', () => {
    expect(bank.length).toBe(1435)
    expect(find('Hola, ¿cómo está usted?').alt).toEqual(['Hi, how are you?', 'Hello, how are you doing?'])
  })
  it('to English: the model answer and every alt_en are right', () => {
    const item = toEnglish('Hola, ¿cómo está usted?')
    expect(item.accepted).toEqual(expect.arrayContaining(['Hello, how are you?', 'Hi, how are you?', 'Hello, how are you doing?']))
    for (const answer of ['Hello, how are you?', 'hi how are you', 'Hello, how are you doing?']) expect(english(item, answer).verdict, answer).toBe('correct')
    expect(english(item, 'Goodbye, how are you?').verdict).not.toBe('correct')
  })
  it('to English: the alternatives of a sentence with "sir" are accepted', () => {
    const item = toEnglish('Yo soy Ana. ¿Y usted?')
    for (const answer of ['I am Ana. And you?', "I'm Ana. And you, sir?", "I am Ana. And you, ma'am?"]) expect(english(item, answer).verdict, answer).toBe('correct')
  })
  it('from English: tú and usted are both right where "you" does not decide', () => {
    const tu = fromEnglish('Tú eres Carlos. / Sí, yo soy Carlos.')
    expect(item(tu)).toContain('Usted es Carlos. / Sí, yo soy Carlos.')
    expect(typed(tu, 'Tú eres Carlos. / Sí, yo soy Carlos.').verdict).toBe('correct')
    expect(typed(tu, 'Usted es Carlos. / Sí, yo soy Carlos.').verdict).toBe('correct')
    const usted = fromEnglish('Hola, ¿cómo está usted?')
    expect(typed(usted, 'Hola, ¿cómo estás tú?').verdict).toBe('correct')
    expect(typed(usted, 'Hola, ¿cómo estás?').verdict).toBe('diff')
  })
  it('from English: a sentence whose English names the person (sir, you all) accepts only its own register', () => {
    const sir = fromEnglish('Yo soy Ana. ¿Y usted?')
    expect(sir.accepted).toEqual(['Yo soy Ana. ¿Y usted?'])
    const all = fromEnglish('¿Ustedes son Carmen y Pablo? / Sí, nosotros somos Carmen y Pablo.')
    expect(all.accepted).toHaveLength(1)
  })
  it('from English: a missing accent is right with a note, a different word is not', () => {
    const item = fromEnglish('Hola, ¿cómo está usted?')
    const result = typed(item, 'Hola, como esta usted?')
    expect(result.verdict).toBe('diff')
    expect(typed(fromEnglish('Buenos días.'), 'buenos dias').verdict).toBe('correct')
  })
  it('gives tú and usted for the sentences of the course that carry a variant, never for ustedes or vosotros', () => {
    const withVariant = bank.filter(phrase => phrase.accepts?.length)
    expect(withVariant.length).toBeGreaterThan(200)
    for (const phrase of withVariant) {
      expect(phrase.en, phrase.zh).toMatch(/\byou(r|rs|rself)?\b/i)
      expect(phrase.accepts![0], phrase.zh).not.toBe(phrase.zh)
      expect(phrase.zh + phrase.accepts![0], phrase.zh).not.toMatch(/\b(vosotros|ustedes)\b/i)
    }
  })
})
const item = (it: TextItem) => it.accepted
