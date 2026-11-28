// @vitest-environment jsdom
import { afterEach, describe, expect, it } from 'vitest'
import { cleanup, render } from '@testing-library/react'
import { Dialogue } from './Dialogue'
import { dialogueLines, isDialogue } from './dialogue-lines'
import { setBuildLanguageForTests } from '../core/storage-names'

afterEach(() => { cleanup(); setBuildLanguageForTests(undefined) })

describe('a two-line dialogue sentence', () => {
  it('in a Spanish build shows one line per speaker, in Spanish and in English, and the data keeps its " / "', () => {
    setBuildLanguageForTests('es')
    expect(dialogueLines('¿Eres Pablo? / No, soy Diego.')).toEqual(['¿Eres Pablo?', 'No, soy Diego.'])
    expect(isDialogue('Are you Pablo? / No, I am Diego.')).toBe(true)
    const { container } = render(<p><Dialogue text="Are you Pablo? / No, I am Diego." /></p>)
    expect(container.querySelectorAll('br')).toHaveLength(1)
    expect(container.textContent).toBe('Are you Pablo?No, I am Diego.')
    expect(container.textContent).not.toContain('/')
  })
  it('a sentence without it, and every other build, is left alone', () => {
    setBuildLanguageForTests('es')
    expect(isDialogue('Hola.')).toBe(false)
    setBuildLanguageForTests('zh')
    expect(dialogueLines('a / b')).toEqual(['a / b'])
  })
})
