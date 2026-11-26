// Interface strings. Every visible string goes through t(), so adding a
// language means adding a catalogue, not editing components.

import type { EvidenceClass } from './data/catalogue';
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
  catalogueMissing: 'No data has been built for release {release}.',
  catalogueError: 'The data catalogue could not be loaded.',
  location: 'Location',
  release: 'Release',
  shown: 'Shown',
  originalDate: 'Source date',
  epochAssumed: '{date} {unit}, counting present as {epoch} (assumed)',
  epochStated: '{date} {unit}, counting present as {epoch}',
  evidence: 'Evidence',
  method: 'Method',
  resolution: 'Resolution',
  resolutionUnknown: 'Not stated by the source',
  uncertainty: 'Uncertainty',
  uncertaintyUnknown: 'Unknown. The source reports none.',
  source: 'Source',
  internalOnly: 'Internal only. The licence does not yet allow publishing this layer.',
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
  'evidence.observation': 'Observation',
  'evidence.reconstruction': 'Published reconstruction',
  'evidence.derived_estimate': 'Atlas-derived estimate',
} satisfies Record<string, string> &
  Record<`layer.${LayerId}` | `mode.${ViewMode}` | `evidence.${EvidenceClass}`, string>;

export type MessageKey = keyof typeof en;

const catalogues: Record<string, Record<MessageKey, string>> = { en };

export const locale = 'en';

/** Look up a string and fill {placeholders} from vars. */
export function t(key: MessageKey, vars: Record<string, string | number> = {}): string {
  const template = catalogues[locale]?.[key] ?? en[key];
  return template.replace(/\{(\w+)\}/g, (match, name: string) =>
    name in vars ? String(vars[name]) : match,
  );
}

export const eraLabels = { BCE: t('eraBCE'), CE: t('eraCE') };
