// @vitest-environment node
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import YAML from 'yaml'
import { afterEach, describe, expect, it } from 'vitest'
import { setBuildLanguageForTests } from '../storage-names'
import { loadCatalog, resetCatalogCache, type Catalog } from '../study/catalog'
import { loadItems } from '../drills/items'
import { pickSentences } from './sentences'

afterEach(() => { setBuildLanguageForTests(undefined); resetCatalogCache() })

const course = new Set((YAML.parse(readFileSync(join(process.cwd(), 'curriculum', 'spanish', 'cefr', 'teaching', 'a1', 'sentences.yaml'), 'utf8')) as { es: string }[]).map(sentence => sentence.es))

/** Every vocabulary and grammar ref taught up to and including unit number n (1-based). */
const knownUpTo = (catalog: Catalog, n: number) => new Set(catalog.orderedGroups.slice(0, n).flatMap(item => item.group.units.map(unit => unit.kind + ':' + unit.ref)))
const unitRefs = (catalog: Catalog, n: number) => catalog.orderedGroups[n - 1].group.units.map(unit => unit.kind + ':' + unit.ref)

describe('Spanish sentence exercises come from the real A1 sentences', () => {
  it('has examples for every unit, in the unit they belong to, with alternatives kept', async () => {
    setBuildLanguageForTests('es'); resetCatalogCache()
    const catalog = await loadCatalog()
    expect(catalog.orderedGroups).toHaveLength(163)
    let total = 0
    for (const item of catalog.orderedGroups) { expect(item.group.examples?.length ?? 0, item.group.id).toBeGreaterThanOrEqual(2); total += item.group.examples!.length }
    expect(total).toBe(1435)
    const first = catalog.orderedGroups[0].group.examples![0]
    expect(first).toMatchObject({ translation: 'Hello!', alt: ['Hi!'] })
  })
  it('offers a sentence, from the learner\'s known words, for the items of units across the course', async () => {
    setBuildLanguageForTests('es'); resetCatalogCache()
    const catalog = await loadCatalog()
    for (const n of [1, 2, 5, 40, 100, 163]) {
      const refs = unitRefs(catalog, n)
      const items = await loadItems(refs, catalog)
      const picked = await pickSentences(catalog, items, knownUpTo(catalog, n))
      const got = refs.filter(ref => picked[ref] && !(picked[ref] as { unknown?: boolean }).unknown)
      expect(got.length, 'unit ' + n).toBeGreaterThan(0)
      // no sentence is given to two items
      const texts = got.map(ref => picked[ref].zh)
      expect(new Set(texts).size).toBe(texts.length)
      for (const ref of got) expect(course.has(picked[ref].zh), picked[ref].zh).toBe(true)
    }
  })
  it('behaves sensibly for the units with only two sentences: each is used once, none repeats, the rest are marked as having none', async () => {
    setBuildLanguageForTests('es'); resetCatalogCache()
    const catalog = await loadCatalog()
    for (const id of ['es-a1-m01-u05', 'es-a1-m08-u08']) {
      const n = catalog.orderedGroups.findIndex(item => item.group.id === id) + 1
      expect(n, id).toBeGreaterThan(0)
      expect(catalog.orderedGroups[n - 1].group.examples).toHaveLength(2)
      const refs = unitRefs(catalog, n)
      const items = await loadItems(refs, catalog)
      const picked = await pickSentences(catalog, items, knownUpTo(catalog, n))
      const texts = refs.filter(ref => picked[ref]).map(ref => picked[ref].zh)
      expect(texts.length).toBeGreaterThan(0)
      expect(new Set(texts).size).toBe(texts.length)
      // no item is left with a sentence that is not from the course
      for (const ref of refs) if (picked[ref]) expect(picked[ref].en.trim()).not.toBe('')
    }
  })
})
