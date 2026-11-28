import type { RefObject } from 'react'
import { ACCENT_KEYS } from '../core/language/spanish-grade'

/** The accent row under a Spanish typing field: á é í ó ú ü ñ ¿ ¡. A key inserts its letter at the cursor of the field. */
export function AccentKeys({ value, onChange, input, disabled }: { value: string; onChange: (value: string) => void; input?: RefObject<HTMLInputElement | null>; disabled?: boolean }) {
  const insert = (key: string) => {
    const field = input?.current
    const from = field?.selectionStart ?? value.length, to = field?.selectionEnd ?? value.length
    onChange(value.slice(0, from) + key + value.slice(to))
    requestAnimationFrame(() => { field?.focus(); field?.setSelectionRange(from + key.length, from + key.length) })
  }
  return <div className="accent-keys" role="group" aria-label="Accent keys">{ACCENT_KEYS.map(key => <button key={key} type="button" className="button secondary small accent-key" disabled={disabled} onMouseDown={event => event.preventDefault()} onClick={() => insert(key)}>{key}</button>)}</div>
}
