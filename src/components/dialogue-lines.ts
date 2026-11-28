import { buildLanguage } from '../core/storage-names'

/** The two lines of a Spanish dialogue sentence are stored as "A. / B."; the page shows them as two lines. The data keeps its " / ". */
export const DIALOGUE_SEPARATOR = ' / '
export const dialogueLines = (text: string): string[] => buildLanguage() === 'es' && text.includes(DIALOGUE_SEPARATOR) ? text.split(DIALOGUE_SEPARATOR) : [text]
export const isDialogue = (text: string): boolean => dialogueLines(text).length > 1
