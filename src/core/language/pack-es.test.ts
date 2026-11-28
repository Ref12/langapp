// @vitest-environment node
import { afterEach, describe, expect, it } from 'vitest'
import { setBuildLanguageForTests } from '../storage-names'
import { loadCatalog, resetCatalogCache } from '../study/catalog'
import { esMeta } from './meta'
import { esPack, packFor } from './packs'

afterEach(() => { setBuildLanguageForTests(undefined); resetCatalogCache() })

describe('the Spanish pack', () => {
  it('is published, standalone and named by CEFR level', () => {
    expect(esMeta).toMatchObject({ id: 'es', name: 'Spanish', glyph: 'ES', published: true, speechLocale: 'es-MX', noReading: true, accentKeys: true, countsCharacters: false })
    expect(esMeta.wording.bandNames).toEqual(['A1', 'A2', 'B1', 'B2', 'C1', 'C2'])
    expect(packFor('es')).toBe(esPack)
  })
  it('has the reading, character and handwriting features off', () => {
    const features = esMeta.features as Record<string, boolean>
    expect(features.dictionary).toBe(true)
    for (const [name, on] of Object.entries(features)) if (name !== 'dictionary') expect(on, name).toBe(false)
  })
  it('loads the A1 catalog: 17 modules, 163 units, 802 words and phrases, 47 grammar points', async () => {
    setBuildLanguageForTests('es')
    resetCatalogCache()
    const catalog = await loadCatalog()
    expect(catalog.orderedGroups).toHaveLength(163)
    const all = [...catalog.units.values()]
    expect(all.filter(unit => unit.kind === 'vocabulary')).toHaveLength(802)
    expect(all.filter(unit => unit.kind === 'grammar')).toHaveLength(47)
    const nouns = [...catalog.units.values()].filter(unit => unit.kind === 'vocabulary' && (unit.record as { ps?: string }).ps === 'noun')
    expect(nouns.length).toBeGreaterThan(300)
    for (const unit of nouns.slice(0, 80)) expect((unit.record as { ch: string }).ch, unit.ref).toMatch(/^(el|la|el\/la) /)
  })
  it('keeps every verb with a table: yo to vosotros, in order, vosotros last', async () => {
    setBuildLanguageForTests('es')
    resetCatalogCache()
    const catalog = await loadCatalog()
    const ser = catalog.units.get('vocabulary:ser--verb')!.record as { vt?: string[]; ge?: string }
    expect(ser.vt).toEqual(['soy', 'eres', 'es', 'somos', 'son', 'sois'])
    expect(ser.ge).toBe('siendo')
  })
})
