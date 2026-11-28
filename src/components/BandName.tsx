import { getPack } from '../core/language'

/** A band's name as the page shows it ("HSK 1", "Level 1", or the pack's own names such as Spanish's CEFR "A1"): the pack's band names when it has them, else its template with the number put in, as separate text nodes. */
export function BandName({ n }: { n: string | number }) {
  const { band, bandNames } = getPack().wording
  const named = bandNames?.[Number(n) - 1]
  if (named) return <>{named}</>
  const [before, after = ''] = band.split('{n}')
  return <>{before}{n}{after}</>
}
