// Interface strings. Every visible string goes through t(), so adding a
// language means adding a catalogue, not editing components.

import type { EvidenceClass } from './data/catalogue';
import type { Agreement, ObservationType } from './data/observations';
import type { LayerId, Variant, ViewMode } from './state/mapState';

const en = {
  appTitle: 'Atlas at hand',
  search: 'Search',
  searchPlaceholder: 'Coordinates, such as 59.33N 18.07E',
  searchInvalid: 'Enter latitude and longitude. Feature name search is not available yet.',
  date: 'Date',
  dateInvalid: 'Enter a year with BCE or CE, such as 12000 BCE.',
  layers: 'Layers',
  view: 'View',
  mapLabel: 'Map. Drag or use the arrow keys to move, and plus and minus to zoom. Click to inspect a point.',
  mapError: 'Part of the map could not be drawn: {reason}',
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
  reconstruction: 'Reconstruction',
  compare: 'Compare with another date',
  compareDate: 'Second date',
  inspectHint: 'Click the map to inspect a point.',
  inspectTitle: 'Inspected point',
  inspectClose: 'Close',
  inspectNothing: 'Turn on a layer with data to inspect it.',
  inspectLoading: 'Reading values.',
  inspectAlternative: '{reconstruction}, {date}',
  readingElevation: '{value} relative to the sea level of the shown date',
  readingBedrock: 'Bedrock at {value} relative to the sea level of the shown date',
  readingAnomaly: 'Modern GEBCO value {base}, change since present {change}',
  readingLand: 'Land',
  readingSea: 'Sea',
  readingThickness: '{value} of ice',
  readingNoIce: 'No ice',
  readingNone: 'No value here',
  readingFailed: 'The value could not be read.',
  notAvailable: 'not available',
  notMappedBefore: 'Not mapped before {date}. The source starts then.',
  latestChange: 'Latest border change: {date}',
  treatyLines: 'Limit named in a colonial treaty (dashed, in the colours of the two sides)',
  holdersTitle: 'Polities holding land',
  heldBy: 'Held by {name}',
  heldByNone: 'No polity in the source. That does not mean nobody lived here.',
  heldNoArea: 'No land area in the source here',
  peopleNone: 'No people shown here in the source. That does not mean nobody lived here.',
  peopleSources: 'Sources: {sources}',
  peoplesTitle: 'Peoples without a state of their own',
  migrationsTitle: 'Migrations under way',
  peoplesLegend: 'Soft marks show about where peoples without a state of their own lived.',
  movesLegend: 'Chevrons point the way of migrations under way: {names}.',
  heldSince: 'Latest change here, {date}: {note}',
  obsTitle: 'Sea-level observations',
  obsShown: '{count} within {years} years of the selected date',
  obsSummaryIndex: 'Against {reconstruction}, the median misfit at {count} index points is {median}, and {within} fall inside the observed range.',
  obsSummaryLimiting: 'The model agrees with {share} of {count} limiting points.',
  obsSummaryNearIce: '{count} records lie next to model ice and are not compared.',
  obsLine: '{type}, {age}: observed {observed} ({low} to {high}), model {model}',
  obsAge: '{age} ± {uncertainty} years BP',
  obsAgeAssumed: '{age} ± {uncertainty} years BP ({method}, counting present as {epoch}, assumed)',
  obsMethodUnknown: 'dating method unknown',
  obsNearby: 'Sea-level observations within {km} km',
  'agreement.within': 'Model inside the observed range',
  'agreement.too_high': 'Model sea level too high',
  'agreement.too_low': 'Model sea level too low',
  'agreement.near_ice': 'Next to model ice, not compared',
  'agreement.no_model': 'No model value',
  'obsType.index': 'Index point',
  'obsType.marine_limiting': 'Marine limiting point',
  'obsType.terrestrial_limiting': 'Terrestrial limiting point',
  'variant.surface': 'Top surface',
  'variant.bedrock': 'Bedrock beneath the ice',
  'variant.extent': 'Extent',
  'variant.thickness': 'Thickness',
  'mode.globe': 'Globe',
  'mode.flat': 'Flat map',
  'mode.text': 'Text',
  'layer.terrain': 'Terrain and seafloor',
  'layer.coastline': 'Coastlines and sea level',
  'layer.ice': 'Ice and glaciers',
  'layer.inland_water': 'Rivers and inland water',
  'layer.biome': 'Biomes and land cover',
  'layer.landscape_change': 'Landscape change',
  'layer.states': 'States and borders',
  'layer.peoples': 'Peoples and migrations',
  'evidence.observation': 'Observation',
  'evidence.reconstruction': 'Published reconstruction',
  'evidence.derived_estimate': 'Atlas-derived estimate',
} satisfies Record<string, string> &
  Record<
    | `layer.${LayerId}`
    | `mode.${ViewMode}`
    | `evidence.${EvidenceClass}`
    | `variant.${Variant}`
    | `agreement.${Agreement}`
    | `obsType.${ObservationType}`,
    string
  >;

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
