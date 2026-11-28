import Dexie, { type EntityTable, type Table } from 'dexie'
import { omit } from './omit'
import { LANGUAGE, type Attempt, type LessonProgress, type PracticeSession, type Preferences, type ReadingProgress, type WordState, type Workspace } from './model'
import type { AIConnection, AIEndpoint, AssistantImage, AssistantMessage, AssistantRun, AssistantThread, PracticeHistoryEntry } from './assistant/contracts'
import type { SpeechConnection } from './assistant/speech-contracts'
import type { ExerciseAttempt, ExerciseSession, KnowledgeEntry, StudyCard } from './study/contracts'
import { getPack } from './language'
import { DEFAULT_PROFILE_ID, profileIdSchema } from './profiles/identity'
import { storageNames } from './storage-names'
import type { MahjongGame } from './games/mahjong'
import type { CharacterState } from './characters/contracts'
import type { LibraryBook } from './library/contracts'
import type { SudokuGame } from './games/sudoku-contracts'
import type { MemoryGame } from './games/memory'
import type { DefenderGame } from './games/defender'
import type { PotionsGame, PotionsProgress } from './games/potions'
import type { JournalEvent } from './backup/journal'
import type { MediaItem, SourceEntry } from './media/contracts'
import type { Collection, CollectionItem } from './collections/contracts'
import type { DrillSet } from './drills/contracts'
import type { Skill, SkillPractice } from './study/skill-map'
import type { PhraseHeard, UserPhrase } from './phrases/contracts'
import type { TrainerProgress } from './tone-trainer/engine'
import { handsfreeRunToSet } from './handsfree/migrate'
import { sourceTitle } from './drills/title'

/** Backup connection kept inside the profile database (a copy lives in localStorage too). */
export interface BackupConfigRecord {
  id: 'github'
  owner: string
  repo: string
  token: string
  branch: string
  lastBackupAt?: number
  lastError?: string
  lastCommit?: string
}

export class LearningDatabase extends Dexie {
  preferences!: EntityTable<Preferences, 'id'>
  words!: EntityTable<WordState, 'wordId'>
  readings!: EntityTable<ReadingProgress, 'storyId'>
  lessons!: EntityTable<LessonProgress, 'lessonId'>
  sessions!: EntityTable<PracticeSession, 'id'>
  attempts!: EntityTable<Attempt, 'id'>
  assistantThreads!: EntityTable<AssistantThread, 'id'>
  assistantMessages!: EntityTable<AssistantMessage, 'id'>
  assistantRuns!: EntityTable<AssistantRun, 'id'>
  assistantImages!: EntityTable<AssistantImage, 'id'>
  aiConnections!: EntityTable<AIConnection, 'id'>
  aiEndpoints!: EntityTable<AIEndpoint, 'id'>
  speechConnections!: EntityTable<SpeechConnection, 'id'>
  knowledge!: EntityTable<KnowledgeEntry, 'ref'>
  studyCards!: EntityTable<StudyCard, 'id'>
  exerciseSessions!: EntityTable<ExerciseSession, 'id'>
  exerciseAttempts!: EntityTable<ExerciseAttempt, 'id'>
  profileState!: EntityTable<{ id: 'local-settings' | 'foreign-cleanup'; imported?: true; /** foreign-cleanup: items removed, and whether the learner saw the notice. */ removed?: number; noticed?: boolean }, 'id'>
  mahjongGames!: EntityTable<MahjongGame, 'id'>
  characterStates!: EntityTable<CharacterState, 'character'>
  libraryBooks!: EntityTable<LibraryBook, 'id'>
  sudokuGames!: EntityTable<SudokuGame, 'id'>
  memoryGames!: EntityTable<MemoryGame, 'id'>
  defenderGames!: EntityTable<DefenderGame, 'id'>
  potionGames!: EntityTable<PotionsGame, 'id'>
  potionProgress!: EntityTable<PotionsProgress, 'id'>
  practiceHistory!: EntityTable<PracticeHistoryEntry, 'text'>
  journal!: EntityTable<JournalEvent & { seq?: number }, 'seq'>
  backupConfig!: EntityTable<BackupConfigRecord, 'id'>
  mediaItems!: EntityTable<MediaItem, 'id'>
  collections!: EntityTable<Collection, 'id'>
  collectionItems!: EntityTable<CollectionItem, 'id'>
  sourceEntries!: EntityTable<SourceEntry, 'id'>
  drillSets!: EntityTable<DrillSet, 'id'>
  skillPractice!: Table<SkillPractice, [string, Skill]>
  phraseHeard!: EntityTable<PhraseHeard, 'zh'>
  userPhrases!: EntityTable<UserPhrase, 'zh'>
  toneTrainer!: EntityTable<TrainerProgress, 'id'>

  constructor(name = storageNames().db.learning(DEFAULT_PROFILE_ID)) {
    super(name)
    this.version(1).stores({
      preferences: '&id',
      words: '&wordId, dueAt',
      readings: '&storyId, updatedAt',
      lessons: '&lessonId',
      sessions: '&id, status, createdAt',
      attempts: '&id, sessionId, wordId, createdAt',
    })
    this.version(2).stores({
      assistantThreads: '&id, updatedAt',
      assistantMessages: '&id, threadId, &[threadId+sequence], runId',
      assistantRuns: '&id, threadId, status, expiresAt, [threadId+status]',
      aiConnections: '&id',
    })
    this.version(3).stores({
      speechConnections: '&id',
    })
    this.version(4).stores({
      knowledge: '&ref, kind, band, addedAt',
      studyCards: '&id, ref, domain, due, [domain+due]',
      exerciseSessions: '&id, status, mode, createdAt',
      exerciseAttempts: '&id, sessionId, createdAt',
    })
    this.version(5).stores({ profileState: '&id' })
    this.version(6).stores({ mahjongGames: '&id' })
    this.version(7).stores({ characterStates: '&character' })
    this.version(8).stores({ libraryBooks: '&id, updatedAt' })
    this.version(9).stores({ sudokuGames: '&id' })
    this.version(10).stores({ memoryGames: '&id' })
    this.version(11).stores({ defenderGames: '&id' })
    this.version(12).stores({ potionGames: '&id', potionProgress: '&id' })
    this.version(13).stores({ practiceHistory: '&text, lastOpenedAt' })
    this.version(14).stores({ aiEndpoints: '&id, order' }).upgrade(async transaction => {
      // The single saved connection becomes the first (and active) endpoint.
      const current = await transaction.table('aiConnections').get('assistant')
      if (!current) return
      await transaction.table('aiEndpoints').put({ ...omit(current, 'id', 'endpointId', 'name'), id: 'default', name: 'Default', order: 0 })
      await transaction.table('aiConnections').put({ ...current, endpointId: 'default', name: 'Default' })
    })
    this.version(15).stores({ journal: '++seq', backupConfig: '&id' })
    this.version(16).stores({ assistantImages: '&id, threadId, messageId' })
    this.version(17).stores({ mediaItems: '&id, savedAt' })
    this.version(18).stores({ collections: '&id, mediaId, updatedAt', collectionItems: '&id, collectionId, ref' })
    this.version(19).stores({ sourceEntries: '&id, word' })
    // Drill sets are new data: no existing table is read or rewritten, so everything saved before stays as it was.
    this.version(20).stores({ drillSets: '&id, status, createdAt' })
    // Hands-free runs are new data too.
    this.version(21).stores({ handsfreeRuns: '&id, status, createdAt' })
    // Per-skill practice counts are new data too: nothing is backfilled, every item starts at zero.
    this.version(22).stores({ skillPractice: '[ref+skill], skill' })
    // Hands-free runs become practice sets whose Hands-free activity keeps the run's position and settings (same id, so old routes still resolve).
    this.version(23).stores({ handsfreeRuns: null }).upgrade(async transaction => {
      const runs = await transaction.table('handsfreeRuns').toArray()
      const sets = runs.flatMap(run => { const set = handsfreeRunToSet(run); return set ? [set] : [] })
      if (sets.length) await transaction.table('drillSets').bulkPut(sets)
    })
    // Sets made by the Hands-free shortcut were titled after the practice type; they take their source's title.
    this.version(24).stores({}).upgrade(async transaction => {
      await transaction.table('drillSets').toCollection().modify((set: { title: string; source?: string; emphasis?: unknown }) => { set.title = sourceTitle(set).title })
    })
    // Which phrases Hands-free played (the phrase bank's only per-device state), so later runs prefer others.
    this.version(25).stores({ phraseHeard: '&zh' })
    // Phrases the learner added to the bank from an Assistant phrase block, keyed by their text.
    this.version(26).stores({ userPhrases: '&zh' })
    // The tone trainer's progress (one row: the latest answers, the confusion tally, the voices' results).
    this.version(27).stores({ toneTrainer: '&id' })
  }
}

export let db = new LearningDatabase()
let configuredProfileId: string | undefined

export function profileDatabaseName(id: string): string {
  const safeId = profileIdSchema.parse(id)
  return storageNames().db.learning(safeId)
}

export function configureDatabaseForProfile(id: string): void {
  const safeId = profileIdSchema.parse(id)
  if (configuredProfileId !== undefined && configuredProfileId !== safeId) {
    throw new Error('Reload the page to switch profiles.')
  }
  const name = profileDatabaseName(safeId)
  if (db.name !== name) {
    if (db.isOpen()) throw new Error('Profiles must be initialized before opening the workspace.')
    db.close()
    db = new LearningDatabase(name)
  }
  configuredProfileId = safeId
}

export function resetDatabaseForTests(): void {
  if (import.meta.env?.MODE !== 'test') throw new Error('Database reset is only available in tests.')
  db.close()
  db = new LearningDatabase()
  configuredProfileId = undefined
}

export async function initializeWorkspace(): Promise<void> {
  await db.transaction('rw', db.preferences, async () => {
    if (!await db.preferences.get('workspace')) {
      await db.preferences.add({
        id: 'workspace', language: LANGUAGE, name: 'Your workspace',
        theme: 'dark', pinyin: !getPack().noReading, readingMode: 'weave', sidebarCollapsed: false,
      })
    }
  })
}

async function knowledgeCardsOf() {
  const known = new Set((await db.knowledge.toArray()).map(entry => entry.ref))
  return (await db.studyCards.toArray()).filter(card => known.has(card.ref))
}

export async function loadWorkspace(): Promise<Workspace> {
  return db.transaction('r', [db.preferences, db.words, db.readings, db.lessons, db.sessions, db.attempts,
    db.knowledge, db.studyCards, db.exerciseSessions, db.exerciseAttempts, db.characterStates], async () => {
    const preferences = await db.preferences.get('workspace')
    if (!preferences) throw new Error('Your workspace has not been initialized. Reload to try again.')
    return {
      preferences,
      words: await db.words.toArray(),
      readings: await db.readings.toArray(),
      lessons: await db.lessons.toArray(),
      sessions: await db.sessions.toArray(),
      attempts: await db.attempts.toArray(),
      // Only this build's own language's rows (pack.ownsRef): the ja:/ko: rows an older Chinese Lab kept, and the rows of another language that came in with an imported profile, are never counted or listed.
      knowledge: (await db.knowledge.toArray()).filter(entry => getPack().ownsRef(entry.ref)),
      // Cards of collection-only items stay out of the workspace view: only the knowledge set is studied daily.
      studyCards: (await knowledgeCardsOf()).filter(card => getPack().ownsRef(card.ref)),
      exerciseSessions: await db.exerciseSessions.toArray(),
      exerciseAttempts: await db.exerciseAttempts.toArray(),
      characterStates: await db.characterStates.toArray(),
    }
  })
}
