// @vitest-environment jsdom
// The visible text of the Overview, the Lessons page, the Lessons list, lesson pages and Practice in a Spanish build, for a small seeded learner. Next to korean-screens.test.tsx; the same walk
// of the page text, pinned in __screens__/es-<name>.txt. None of the screens may speak of pinyin, tones, characters or HSK. To accept a deliberate
// change, review the diff and run with -u.
import { cleanup, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import App from '../App'
import { getPack } from '../core/language'
import { settledText } from './screen-settle'
import { db, initializeWorkspace } from '../core/database'
import { setBuildLanguageForTests } from '../core/storage-names'
import { loadCatalog, resetCatalogCache, type Catalog } from '../core/study/catalog'
import { resetBackupStateForTests } from '../core/backup/state'
import { initializeProfiles } from '../core/profiles/store'
import { T0 } from '../core/profiles/fixtures/learner'
import type { KnowledgeEntry, StudyCard } from '../core/study/contracts'

const DAY = 86_400_000

const FORBIDDEN = /pinyin|HSK|Hanzi|\btones?\b|handwriting|strokes?|Characters to write|Say the pinyin/i

const maskBuild = (text: string) => text.replace(/(· commit\n)[0-9a-f]{7,40}/, '$1<commit>')

async function screenText(route: string, ready: () => unknown): Promise<string> {
  window.location.hash = '#' + route
  render(<App />)
  await waitFor(ready, { timeout: 8000 })
  return maskBuild(await settledText())
}

let catalog: Catalog
const groupIds = () => catalog.orderedGroups.map(item => item.group.id)

beforeEach(async () => {
  setBuildLanguageForTests('es')
  resetCatalogCache()
  catalog = await loadCatalog()
  vi.useFakeTimers({ toFake: ['Date'] })
  vi.setSystemTime(T0)
  await resetBackupStateForTests()
  localStorage.clear()
  await initializeProfiles()
  await db.delete()
  await db.open()
  await initializeWorkspace()
  // a small learner: the first four lessons' items are known, the rest new
  const units = catalog.orderedGroups.slice(0, 4).flatMap(item => item.group.units.map(unit => catalog.units.get(`${unit.kind}:${unit.ref}`)).filter(Boolean))
  const knowledge: KnowledgeEntry[] = []
  const cards: StudyCard[] = []
  for (const [i, unit] of units.entries()) {
    if (!unit) continue
    const addedAt = T0 - (units.length - i) * (DAY / 3)
    knowledge.push({ ref: unit.ref, kind: unit.kind, lb: unit.record.lb, band: unit.band, addedAt, source: 'new' })
    cards.push({ id: unit.ref + ':reading', ref: unit.ref, domain: 'reading', due: T0 + (i % 5 - 2) * DAY, stability: 2 + (i % 4), difficulty: 5, reps: 2, lapses: 0, state: 'review', lastReview: T0 - DAY, updatedAt: T0 - DAY })
  }
  await db.knowledge.bulkPut(knowledge)
  await db.studyCards.bulkPut(cards)
})
afterEach(() => { cleanup(); vi.useRealTimers(); vi.restoreAllMocks(); setBuildLanguageForTests(undefined); resetCatalogCache() })

describe('screen text of the Spanish build for a small seeded learner', () => {
  const pin = async (name: string, text: string) => {
    expect(text.split('\n').filter(line => FORBIDDEN.test(line)).map(line => line.slice(0, 160))).toEqual([])
    await expect(text).toMatchFileSnapshot(`./__screens__/es-${name}.txt`)
  }
  it('Overview shows real counts', async () => {
    const text = await screenText('overview', () => expect(screen.getByLabelText('Your actual learning progress')).toBeInTheDocument())
    expect(text).toContain('163')
    await pin('overview', text)
  })
  it('Lessons shows the next group, with the band named A1', async () => {
    const text = await screenText('lessons', () => expect(screen.getByText(/of 163/)).toBeInTheDocument())
    expect(text).not.toMatch(/on their way/)
    await pin('lessons', text)
  })
  it('Lessons list shows the A1 modules', async () => {
    const text = await screenText('lessons/list', () => expect(screen.getByText('Greet and introduce yourself')).toBeInTheDocument())
    expect(text).toContain('Greet and introduce yourself')
    await pin('lessons-list', text)
  })
  it('every band label is the CEFR name, never a bare number', async () => {
    const list = await screenText('lessons/list', () => expect(screen.getByText('Greet and introduce yourself')).toBeInTheDocument())
    expect(list).toMatch(/\nA1\n/)
    expect(list).not.toMatch(/(^|\n)1\n/)
    cleanup()
    const lesson = await screenText(`lessons/group/${groupIds()[4]}`, () => expect(document.querySelector('.word-card')).toBeTruthy())
    expect(lesson).toMatch(/Vocabulary\n\/\nA1\n/)
    expect(lesson).not.toMatch(/(Vocabulary|Grammar)\n\/\n\d\n/)
    expect(lesson).toMatch(/A1 \/ LESSON 5|A1, lesson 5/i)
    expect(getPack().wording.bandNames).toEqual(['A1', 'A2', 'B1', 'B2', 'C1', 'C2'])
  })
  it('The app switch lists Espa\u00f1ol', async () => {
    await screenText('lessons', () => expect(screen.getByText(/of 163/)).toBeInTheDocument())
    expect(document.body.textContent).toContain('ES')
  })
  it('A lesson page has no reading line, toggle or character writing', async () => {
    const text = await screenText(`lessons/group/${groupIds()[4]}`, () => expect(document.querySelector('.word-card')).toBeTruthy())
    expect(text).not.toMatch(/Hide reading|Show reading|Hide pinyin|Show pinyin/)
    await pin('lesson', text)
  })
  it('Practice start, before anything is learned', async () => {
    await db.knowledge.clear(); await db.studyCards.clear()
    await pin('practice-start', await screenText('practice', () => expect(screen.getByText('Learning from')).toBeInTheDocument()))
  })
  it('Practice offers no character writing', async () => {
    const text = await screenText('practice', () => expect(screen.getByText('Learning from')).toBeInTheDocument())
    for (const absent of ['Characters to write', 'Mahjong', 'pinyin', 'strokes']) expect(text).not.toContain(absent)
  })
  it('a verb on the lesson page has its present table, closed until opened, with vosotros marked Spain', async () => {
    const verbLesson = catalog.orderedGroups.findIndex(item => item.group.units.some(unit => unit.ref === 'ser--verb'))
    expect(verbLesson).toBeGreaterThanOrEqual(0)
    await screenText(`lessons/group/${groupIds()[verbLesson]}`, () => expect(document.querySelector('.present-table')).toBeTruthy())
    const card = document.querySelector('[data-unit="vocabulary:ser--verb"]')!
    const table = card.querySelector('.present-table') as HTMLDetailsElement
    expect(table.open).toBe(false)
    expect(table.textContent).toMatch(/soy/)
    expect(table.textContent).toMatch(/vosotros/)
    expect(table.textContent).toMatch(/Spain/)
    expect(document.querySelectorAll('.present-table').length).toBeGreaterThan(0)
  })
})
