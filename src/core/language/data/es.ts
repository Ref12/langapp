import index from '../../../data/packs/es/index.generated.json'
import modules from '../../../data/packs/es/modules.generated.json'
import type { PackData } from '../pack-data'

/** The Spanish pack's data (src/data/packs/es, written by scripts/generate-pack-es.mjs from curriculum/spanish/cefr): the A1 band, its modules and the phrase bank (empty until teaching/a1/sentences.yaml exists). No practice dataset, no forms table (the conjugator builds the forms). */
export const esData: PackData = {
  catalog: { index, modules, bands: { '1': () => import('../../../data/packs/es/band-1.generated.json') }, readingJoiner: ' ' },
  phrases: { bands: { '1': () => import('../../../data/packs/es/phrases-band-1.json') }, index: () => import('../../../data/packs/es/phrases-index.json') },
}
