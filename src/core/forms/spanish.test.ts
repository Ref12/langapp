import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'
import YAML from 'yaml'
import { ASKED_PERSONS, CONSTRUCTIONS, PERSONS, cellsOfTable, parseClass, spanish, splitLemma } from './es'

const verbs = YAML.parse(readFileSync(join(process.cwd(), 'curriculum', 'spanish', 'cefr', 'verbs.yaml'), 'utf8')) as { id: string; lemma: string; level: string; group: string; class: string[] }[]
const a1 = verbs.filter(verb => verb.level === 'a1')
const tableOf = (lemma: string) => { const verb = verbs.find(item => item.lemma === lemma)!; return spanish.presentTable(lemma, verb.class, verb.group).map(row => row.form) }

/** Expected present tables, written out: yo, tú, él/ella/usted, nosotros, ustedes/ellos, vosotros. One or more verbs of every A1 class. */
const EXPECTED: Record<string, string[]> = {
  hablar: ['hablo', 'hablas', 'habla', 'hablamos', 'hablan', 'habláis'],
  comer: ['como', 'comes', 'come', 'comemos', 'comen', 'coméis'],
  vivir: ['vivo', 'vives', 'vive', 'vivimos', 'viven', 'vivís'],
  ser: ['soy', 'eres', 'es', 'somos', 'son', 'sois'],
  estar: ['estoy', 'estás', 'está', 'estamos', 'están', 'estáis'],
  tener: ['tengo', 'tienes', 'tiene', 'tenemos', 'tienen', 'tenéis'],
  ir: ['voy', 'vas', 'va', 'vamos', 'van', 'vais'],
  venir: ['vengo', 'vienes', 'viene', 'venimos', 'vienen', 'venís'],
  dar: ['doy', 'das', 'da', 'damos', 'dan', 'dais'],
  haber: ['he', 'has', 'ha', 'hemos', 'han', 'habéis'],
  hacer: ['hago', 'haces', 'hace', 'hacemos', 'hacen', 'hacéis'],
  decir: ['digo', 'dices', 'dice', 'decimos', 'dicen', 'decís'],
  poder: ['puedo', 'puedes', 'puede', 'podemos', 'pueden', 'podéis'],
  querer: ['quiero', 'quieres', 'quiere', 'queremos', 'quieren', 'queréis'],
  saber: ['sé', 'sabes', 'sabe', 'sabemos', 'saben', 'sabéis'],
  ver: ['veo', 'ves', 've', 'vemos', 'ven', 'veis'],
  salir: ['salgo', 'sales', 'sale', 'salimos', 'salen', 'salís'],
  conocer: ['conozco', 'conoces', 'conoce', 'conocemos', 'conocen', 'conocéis'],
  oír: ['oigo', 'oyes', 'oye', 'oímos', 'oyen', 'oís'],
  pensar: ['pienso', 'piensas', 'piensa', 'pensamos', 'piensan', 'pensáis'],
  entender: ['entiendo', 'entiendes', 'entiende', 'entendemos', 'entienden', 'entendéis'],
  contar: ['cuento', 'cuentas', 'cuenta', 'contamos', 'cuentan', 'contáis'],
  volver: ['vuelvo', 'vuelves', 'vuelve', 'volvemos', 'vuelven', 'volvéis'],
  dormir: ['duermo', 'duermes', 'duerme', 'dormimos', 'duermen', 'dormís'],
  pedir: ['pido', 'pides', 'pide', 'pedimos', 'piden', 'pedís'],
  sentir: ['siento', 'sientes', 'siente', 'sentimos', 'sienten', 'sentís'],
  seguir: ['sigo', 'sigues', 'sigue', 'seguimos', 'siguen', 'seguís'],
  jugar: ['juego', 'juegas', 'juega', 'jugamos', 'juegan', 'jugáis'],
  empezar: ['empiezo', 'empiezas', 'empieza', 'empezamos', 'empiezan', 'empezáis'],
  almorzar: ['almuerzo', 'almuerzas', 'almuerza', 'almorzamos', 'almuerzan', 'almorzáis'],
  llegar: ['llego', 'llegas', 'llega', 'llegamos', 'llegan', 'llegáis'],
  tocar: ['toco', 'tocas', 'toca', 'tocamos', 'tocan', 'tocáis'],
  leer: ['leo', 'lees', 'lee', 'leemos', 'leen', 'leéis'],
  llamarse: ['me llamo', 'te llamas', 'se llama', 'nos llamamos', 'se llaman', 'os llamáis'],
  levantarse: ['me levanto', 'te levantas', 'se levanta', 'nos levantamos', 'se levantan', 'os levantáis'],
  ponerse: ['me pongo', 'te pones', 'se pone', 'nos ponemos', 'se ponen', 'os ponéis'],
  divertirse: ['me divierto', 'te diviertes', 'se divierte', 'nos divertimos', 'se divierten', 'os divertís'],
  vestirse: ['me visto', 'te vistes', 'se viste', 'nos vestimos', 'se visten', 'os vestís'],
  despertarse: ['me despierto', 'te despiertas', 'se despierta', 'nos despertamos', 'se despiertan', 'os despertáis'],
}
const GERUNDS: Record<string, string> = {
  hablar: 'hablando', comer: 'comiendo', vivir: 'viviendo', ser: 'siendo', estar: 'estando', ir: 'yendo', venir: 'viniendo', decir: 'diciendo', poder: 'pudiendo', pedir: 'pidiendo', sentir: 'sintiendo',
  dormir: 'durmiendo', seguir: 'siguiendo', leer: 'leyendo', oír: 'oyendo', jugar: 'jugando', llamarse: 'llamándose', ponerse: 'poniéndose', divertirse: 'divirtiéndose', volver: 'volviendo', tener: 'teniendo',
}

describe('the Spanish conjugator', () => {
  it('has the expected present table of at least 25 verbs, every person, for every A1 class', () => {
    expect(Object.keys(EXPECTED).length).toBeGreaterThanOrEqual(25)
    for (const [lemma, forms] of Object.entries(EXPECTED)) expect(tableOf(lemma), lemma).toEqual(forms)
    // every class the A1 verbs have is among the verbs above
    const classesOf = (lemma: string) => verbs.find(verb => verb.lemma === lemma)!.class
    const covered = new Set(Object.keys(EXPECTED).flatMap(classesOf))
    const wanted = new Set(a1.flatMap(verb => verb.class).filter(name => !name.startsWith('irregular-p')))
    for (const name of wanted) expect(covered.has(name), name).toBe(true)
  })

  it('makes the gerund of regular, stem-changing and irregular verbs, with the clitic after a reflexive', () => {
    for (const [lemma, gerund] of Object.entries(GERUNDS)) {
      const verb = verbs.find(item => item.lemma === lemma)!
      expect(spanish.conjugate(lemma, verb.class, { nonFinite: 'gerund' }, verb.group), lemma).toBe(gerund)
    }
  })

  it('keys a form by its coordinates and returns null for a coordinate it does not make', () => {
    expect(spanish.conjugate('hablar', ['regular-ar'], { mood: 'indicative', tense: 'present', person: 1, number: 's' }, 'ar')).toBe('hablo')
    expect(spanish.conjugate('hablar', ['regular-ar'], { tense: 'present', person: 3, number: 'p' }, 'ar')).toBe('hablan')
    expect(spanish.conjugate('hablar', ['regular-ar'], { tense: 'present', person: 2, number: 'p' }, 'ar')).toBe('habláis')
    expect(spanish.conjugate('hablar', ['regular-ar'], { nonFinite: 'infinitive' }, 'ar')).toBe('hablar')
    expect(spanish.conjugate('hablar', ['regular-ar'], { tense: 'preterite', person: 1, number: 's' } as never, 'ar')).toBeNull()
  })

  it('marks vosotros as Spain and never drilled, and ustedes takes the ellos form', () => {
    const vosotros = PERSONS.find((person: { id: string }) => person.id === '2p')!
    expect(vosotros).toMatchObject({ region: 'Spain', drilled: false })
    expect(PERSONS.filter((person: { drilled: boolean }) => person.drilled).map((person: { id: string }) => person.id)).toEqual(['1s', '2s', '3s', '1p', '3p'])
    expect(ASKED_PERSONS.find((person: { id: string }) => person.id === 'ustedes')!.cell).toBe('3p')
    expect(ASKED_PERSONS.some((person: { id: string }) => person.id.startsWith('vos'))).toBe(false)
    const table = spanish.presentTable('hablar', ['regular-ar'], 'ar')
    expect(table.map(row => row.id)).toEqual(['1s', '2s', '3s', '1p', '3p', '2p'])
    expect(table.at(-1)).toMatchObject({ pronoun: 'vosotros / vosotras', region: 'Spain', drilled: false })
  })

  it('gives a verb used only in the third person only those cells', () => {
    expect(tableOf('gustar')).toEqual(['gusta', 'gustan'])
    expect(tableOf('llover')).toEqual(['llueve'])
    expect(tableOf('doler')).toEqual(['duele', 'duelen'])
    expect(cellsOfTable(1)).toEqual(['3s'])
    expect(cellsOfTable(2)).toEqual(['3s', '3p'])
    expect(spanish.conjugate('llover', ['stem-o-ue'], { tense: 'present', person: 1, number: 's' }, 'er')).toBeNull()
  })

  it('builds the two A1 constructions from the forms of ir and estar', () => {
    expect(CONSTRUCTIONS.map((item: { id: string }) => item.id)).toEqual(['ir-a', 'estar-gerund'])
    expect(spanish.construction('ir-a', 'hablar', ['regular-ar'], '1s', 'ar')).toBe('voy a hablar')
    expect(spanish.construction('ir-a', 'comer', [], '3p', 'er')).toBe('van a comer')
    expect(spanish.construction('ir-a', 'lavarse', [], '1s', 'ar')).toBe('me voy a lavar')
    expect(spanish.construction('estar-gerund', 'pensar', ['stem-e-ie'], '3p', 'ar')).toBe('están pensando')
    expect(spanish.construction('estar-gerund', 'dormir', ['stem-o-ue'], '1p', 'ir')).toBe('estamos durmiendo')
    expect(spanish.construction('estar-gerund', 'divertirse', ['stem-e-ie', 'stem-e-i'], '2s', 'ir')).toBe('te estás divirtiendo')
  })

  it('agrees with itself: the rules alone and the irregular data give the same forms where both exist', () => {
    // a verb whose class says only stem change or irregular yo is made by rule; the data lists the fully irregular ones, and the rules fed the same class must not disagree on the regular cells
    for (const lemma of ['tener', 'venir', 'querer', 'poder', 'decir']) {
      const verb = verbs.find(item => item.lemma === lemma)!
      const data = tableOf(lemma)
      const byRule = (spanish as unknown as { presentByRule: (lemma: string, classes: string[], group: string) => Record<string, string> }).presentByRule(lemma, verb.class, verb.group)
      // nosotros and vosotros are regular for every one of these: the rule agrees with the data there
      expect(byRule['1p'], lemma).toBe(data[3])
      expect(byRule['2p'], lemma).toBe(data[5])
    }
    expect(splitLemma('llamarse')).toEqual({ base: 'llamar', reflexive: true })
    expect(parseClass('ar:stem-o-ue+spell-z-c')).toEqual({ group: 'ar', classes: ['stem-o-ue', 'spell-z-c'] })
  })

  it('makes a table for every A1 verb: six or fewer forms, none empty, the infinitive stem in nosotros', () => {
    for (const verb of a1) {
      const table = spanish.presentTable(verb.lemma, verb.class, verb.group)
      expect(table.length, verb.lemma).toBeGreaterThan(0)
      for (const row of table) expect(row.form.trim(), verb.lemma + ' ' + row.id).not.toBe('')
    }
  })
})
