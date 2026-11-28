// The Spanish look-up source: the reviewed A2 words beside the lessons' A1 words (src/data/dictionary/es.json). Loaded on demand (dictionary.ts imports it dynamically).
import { loadDictionary } from './dictionary-file'
import { spanishLookupSearch } from './spanish'
import type { LookupSource } from './dictionary'

export async function loadSpanishLookup(inCatalog: (id: string) => boolean): Promise<LookupSource> {
  const dictionary = await loadDictionary('es')
  return { words: dictionary.words.filter(word => !inCatalog(word.id)), grammar: dictionary.grammar.filter(item => !inCatalog(item.id)), search: spanishLookupSearch }
}
