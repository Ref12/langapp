// The Spanish conjugator over the irregular data (src/data/forms/es.json): the one instance the pack and the screens use. The rules are in spanish.mjs, shared with the pack generator.
import esData from '../../data/forms/es.json'
import { ASKED_PERSONS, CONSTRUCTIONS, PERSONS, createSpanish, splitLemma } from './spanish.mjs'

export { ASKED_PERSONS, CONSTRUCTIONS, PERSONS, splitLemma }
/** A person cell of a table: 1s yo, 2s tú, 3s él/ella/usted, 1p nosotros, 3p ustedes/ellos, 2p vosotros (Spain, never drilled). */
export type PersonCell = '1s' | '2s' | '3s' | '1p' | '2p' | '3p'
/** The coordinates of a form: a finite form (mood, tense, person, number) or a non-finite one. */
export type FormCoordinates = { mood?: 'indicative'; tense: 'present'; person: 1 | 2 | 3; number: 's' | 'p' } | { nonFinite: 'infinitive' | 'gerund' }
export interface TableRow { id: PersonCell; pronoun: string; form: string; region?: string; drilled: boolean }
export interface SpanishEngine {
  conjugate(lemma: string, classes: readonly string[], coords: FormCoordinates, group?: string): string | null
  presentTable(lemma: string, classes: readonly string[], group?: string): TableRow[]
  construction(kind: string, lemma: string, classes: readonly string[], cell: PersonCell, group?: string): string | null
  cellsOf(lemma: string): PersonCell[]
  irregularVerbs: string[]
}
export const spanish = createSpanish(esData) as unknown as SpanishEngine

/** The class string of a pack record ("ar:stem-o-ue+irregular-yo": the group, then the verbs.yaml class flags) as the conjugator takes it. */
export function parseClass(cl: string): { group: string; classes: string[] } {
  const [group, rest = ''] = cl.split(':')
  return { group, classes: rest ? rest.split('+') : [] }
}
/** The cells of a stored present table (record.vt): six forms are all the persons in table order, two are the third persons, one is the third person singular. */
export function cellsOfTable(length: number): PersonCell[] {
  return length === 1 ? ['3s'] : length === 2 ? ['3s', '3p'] : ['1s', '2s', '3s', '1p', '3p', '2p']
}
