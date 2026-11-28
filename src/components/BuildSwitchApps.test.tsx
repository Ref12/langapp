import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { BuildSwitch } from './BuildSwitch'
import { appHref, labApps, stableHref } from '../core/language/apps'
import { LANGUAGE_IDS, type LanguageId } from '../core/language/ids'

beforeEach(() => { Object.defineProperty(window, 'innerWidth', { configurable: true, value: 390 }); window.dispatchEvent(new Event('resize')) })
afterEach(() => { cleanup(); vi.unstubAllGlobals() })

// The sidebar's workspace menu, fed the way App.tsx feeds it: labApps() and appHref().
const open = async (language: LanguageId) => {
  vi.stubGlobal('__BUILD_CHANNEL__', 'lab'); vi.stubGlobal('__BUILD_LANGUAGE__', language)
  const apps = labApps().map(app => ({ label: app.name, glyph: app.glyph, lang: app.id, href: appHref(app.id, language), current: app.id === language }))
  render(<div style={{ width: 390 }}><BuildSwitch settingsHref="#settings" oldVersionHref={stableHref(language)} apps={apps}>Workspace</BuildSwitch></div>)
  await userEvent.setup().click(screen.getByRole('button', { name: /Workspace/ }))
  return within(screen.getByRole('menu'))
}

describe('the workspace menu lists Español in every app', () => {
  const HREF: Record<string, Record<string, string>> = {
    zh: { zh: './', ja: './ja/', ko: './ko/', es: './es/' },
    ja: { zh: '../', ja: './', ko: '../ko/', es: '../es/' },
    ko: { zh: '../', ja: '../ja/', ko: './', es: '../es/' },
    es: { zh: '../', ja: '../ja/', ko: '../ko/', es: './' },
  }
  it('is published and listed after the other three', () => {
    expect(LANGUAGE_IDS).toContain('es')
    expect(labApps().map(app => app.id)).toEqual(['zh', 'ja', 'ko', 'es'])
  })
  for (const language of ['zh', 'ja', 'ko', 'es'] as const) {
    it(`in the ${language} app: four apps, relative links, ${language} ticked`, async () => {
      const menu = await open(language)
      const items = menu.getAllByRole('menuitemradio')
      expect(items).toHaveLength(4)
      const spanish = menu.getByRole('menuitemradio', { name: /Spanish/ })
      expect(spanish).toHaveAttribute('aria-checked', String(language === 'es'))
      for (const [id, name] of [['zh', 'Chinese'], ['ja', 'Japanese'], ['ko', 'Korean'], ['es', 'Spanish']]) {
        const item = menu.getByRole('menuitemradio', { name: new RegExp(name) })
        if (id === language) expect(item.getAttribute('href') ?? './').toBe('./')
        else { expect(item).toHaveAttribute('href', HREF[language][id]); expect(item.getAttribute('href')).toMatch(/^\.\.?\//) }
        expect(item).toHaveAttribute('aria-checked', String(id === language))
      }
      expect(spanish).toHaveTextContent('ES')
    })
  }
})
