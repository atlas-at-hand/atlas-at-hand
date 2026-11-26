// Interface strings. Every visible string goes through t(), so adding a
// language means adding a catalogue, not editing components.

import type { LayerId, ViewMode } from './state/mapState';

const en = {
  appTitle: 'Geographic History Atlas',
  search: 'Search',
  searchPlaceholder: 'Coordinates, such as 59.33N 18.07E',
  searchInvalid: 'Enter latitude and longitude. Feature name search is not available yet.',
  date: 'Date',
  dateInvalid: 'Enter a year with BCE or CE, such as 12000 BCE.',
  layers: 'Layers',
  view: 'View',
  noData: 'No data loaded for this layer yet.',
  noLayers: 'No layers selected.',
  location: 'Location',
  release: 'Release',
  eraBCE: 'BCE',
  eraCE: 'CE',
  'mode.globe': 'Globe',
  'mode.flat': 'Flat map',
  'mode.text': 'Text',
  'layer.terrain': 'Terrain and seafloor',
  'layer.coastline': 'Coastlines and sea level',
  'layer.ice': 'Ice and glaciers',
  'layer.inland_water': 'Rivers and inland water',
  'layer.biome': 'Biomes and land cover',
  'layer.landscape_change': 'Landscape change',
} satisfies Record<string, string> & Record<`layer.${LayerId}` | `mode.${ViewMode}`, string>;

export type MessageKey = keyof typeof en;

const catalogues: Record<string, Record<MessageKey, string>> = { en };

export const locale = 'en';

export function t(key: MessageKey): string {
  return catalogues[locale]?.[key] ?? en[key];
}

export const eraLabels = { BCE: t('eraBCE'), CE: t('eraCE') };
