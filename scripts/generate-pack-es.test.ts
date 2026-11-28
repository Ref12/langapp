// @vitest-environment node
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'
import YAML from 'yaml'
import { buildEsPack, main } from './generate-pack-es.mjs'

const root = process.cwd()
const read = (path: string) => readFileSync(join(root, path), 'utf8')
const sequence = YAML.parse(read('curriculum/spanish/cefr/teaching/a1/sequence.yaml')) as { modules: { id: string; units: { id: string }[] }[] }

const dashed = (id: string) => id.replace(/\./g, '-')

describe('the Spanish pack generator', () => {
  const built = buildEsPack(root)
  it('produces the files committed in the repository', () => {
    for (const [path, text] of built.files) expect(read(path), path).toBe(text)
  })
  it('passes its own --check and is deterministic', () => {
    expect(() => main(['--check'])).not.toThrow()
    expect(buildEsPack(root).files).toEqual(built.files)
  })
  it('lists modules and units in the order of sequence.yaml', () => {
    const modules = JSON.parse(built.files.get('src/data/packs/es/modules.generated.json')!).bands[0].modules as { id: string; from: number; to: number }[]
    expect(modules.map(module => module.id)).toEqual(sequence.modules.map(module => dashed(module.id)))
    const band = JSON.parse(built.files.get('src/data/packs/es/band-1.generated.json')!)
    expect(band.groups.map((group: { id: string }) => group.id)).toEqual(sequence.modules.flatMap(module => module.units.map(unit => dashed(unit.id))))
    let next = 1
    for (const [index, module] of modules.entries()) { expect(module.from).toBe(next); next = module.to + 1; expect(module.to - module.from + 1).toBe(sequence.modules[index].units.length) }
  })
  it('reports the counts, with the 1,435 sentences of sentences.yaml', () => {
    expect(built.report).toMatchObject({ vocabulary: 802, grammar: 47, modules: 17, units: 163, sentences: 1435 })
  })
  it('uses no HSK or reading-aid wording (the word chino, Chinese, is ordinary vocabulary) in the es pack', () => {
    for (const [path, text] of built.files) expect(text, path).not.toMatch(/HSK|pinyin|hanzi|stroke|\btones?\b|"(?:rd|reading)"/i)
  })
})
