import { Fragment } from 'react'
import { dialogueLines } from './dialogue-lines'

/** A sentence's text, a dialogue on one line per speaker (spoken and graded text are untouched). */
export function Dialogue({ text }: { text: string }) {
  const lines = dialogueLines(text)
  return <>{lines.map((line, index) => <Fragment key={index}>{index > 0 && <br />}{line}</Fragment>)}</>
}
