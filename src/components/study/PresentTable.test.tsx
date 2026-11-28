// @vitest-environment jsdom
import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'
import { PresentTable } from './PresentTable'

afterEach(cleanup)

describe('the Spanish present table', () => {
  it('shows every person with vosotros marked Spain and for recognition only', () => {
    const { container } = render(<PresentTable lemma="ser" forms={['soy', 'eres', 'es', 'somos', 'son', 'sois']} cl="er:fully-irregular" gerund="siendo" open />)
    expect(screen.getByText('Present tense')).toBeInTheDocument()
    const rows = [...container.querySelectorAll('tbody tr')].map(row => row.textContent)
    expect(rows).toHaveLength(6)
    expect(rows[0]).toMatch(/^yosoy/)
    expect(rows[4]).toMatch(/ustedes.*son/)
    expect(rows[5]).toMatch(/vosotros/)
    expect(rows[5]).toMatch(/Spain/)
    expect(rows[5]).toMatch(/recognition only/)
    expect(container.querySelectorAll('.forms-later')).toHaveLength(1)
    expect(container.querySelector('.forms-note')!.textContent).toContain('Gerund: siendo')
  })
  it('shows the two A1 constructions for a regular verb', () => {
    const { container } = render(<PresentTable lemma="hablar" forms={['hablo', 'hablas', 'habla', 'hablamos', 'hablan', 'habláis']} cl="ar:regular-ar" gerund="hablando" open />)
    expect(container.querySelector('.forms-note')!.textContent).toContain('Going to: voy a hablar')
    expect(container.querySelector('.forms-note')!.textContent).toContain('Happening now: estoy hablando')
  })
  it('gives a third-person-only verb only its cells', () => {
    const { container } = render(<PresentTable lemma="llover" forms={['llueve']} open />)
    expect(container.querySelectorAll('tbody tr')).toHaveLength(1)
    expect(container.textContent).not.toMatch(/vosotros/)
  })
})
