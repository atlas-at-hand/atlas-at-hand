// Interface strings. Every visible string goes through t(), so adding a
// language means adding a catalogue, not editing components.

import type { EvidenceClass } from './data/catalogue';
import type { ObservationType } from './data/observations';
import type { LayerId, Variant, ViewMode } from './state/mapState';
import type { AreaStyle, MarkerKind } from './wars/looks';

const en = {
  appTitle: 'Atlas at hand',
  toDarkTheme: 'Switch to dark mode',
  toLightTheme: 'Switch to light mode',
  search: 'Search',
  searchPlaceholder: 'State, place, commander or war',
  searchInvalid: 'Nothing found. Search for a country, a state of the past, a place, a commander or a war, or enter coordinates such as 59.33N 18.07E.',
  searchLoading: 'Loading the names.',
  searchNothing: 'Nothing found. The search knows today’s countries, states and capitals of all times, regions, waters, commanders, wars and coordinates such as 59.33N 18.07E.',
  searchMore: 'and {count} more',
  searchPlace: 'Go to {place}',
  found: 'Found',
  'found.commanders': 'Commanders',
  'found.countries': 'Countries',
  'found.states': 'States',
  'found.places': 'Places',
  placeOf: '{role} of {state}',
  placeOfMore: '{role} of {state} and {count} more',
  placeFrom: 'from {date}',
  placeUntil: 'until {date}',
  'place.region': 'Region',
  'place.minor': 'Region',
  'place.sea': 'Water',
  'place.pass': 'Mountain pass',
  'place.ford': 'Ford',
  'found.wars': 'Wars',
  'found.steps': 'Steps of wars',
  date: 'Date',
  dial: '{label} dial',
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
  epochNone: '{date} {unit}',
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
  namesLegend: 'A ring marks a capital. Click it to see whose it is. More names show closer in.',
  capital: 'Capital',
  capitalOf: '{place} · {role} of {state}',
  capitalsTitle: 'Capitals',
  heldByNone: 'No polity in the source. That does not mean nobody lived here.',
  heldNoArea: 'No land area in the source here',
  peopleNone: 'No people shown here in the source. That does not mean nobody lived here.',
  peopleSources: 'Sources: {sources}',
  peoplesTitle: 'Peoples without a state of their own',
  migrationsTitle: 'Migrations under way',
  peoplesLegend: 'Soft marks show about where peoples without a state of their own lived.',
  movesLegend: 'Chevrons point the way of migrations under way: {names}.',
  heldSince: 'Latest change here, {date}: {note}',
  warsInYear: 'Wars in {year}',
  warsNone: 'The source has no wars in this year. That does not mean there was peace.',
  warsLoading: 'Loading the wars.',
  warSteps: '{count} steps',
  warOneStep: '1 step',
  warNoSteps: 'summary only',
  warBack: 'All wars',
  warLoading: 'Loading the war.',
  warOngoing: 'today',
  warCirca: 'c. {date}',
  warAbout: 'About this war',
  warCountries: 'Countries of today it concerned',
  warCommanders: 'Commanders to follow',
  warFollowOnly: 'Follow only this war: {war}',
  countryWars: 'Wars that concerned the land or the people of today’s {country}, in order of time.',
  commanderAbout: 'Notes and sources',
  storyLoading: 'Loading the story.',
  follow: 'Follow the story, {steps}',
  trip: 'Journey between wars',
  journeyLand: 'The way by land',
  journeyWater: 'The way by sea or river',
  credits: 'Sources of the map',
  warSources: 'Sources',
  warNoStory: 'The source tells this war only in short.',
  warBattle: 'Watch the battle: {name}',
  warMarkers: 'On the map',
  warLegend: 'What the map shows',
  warMarkerClose: 'Close',
  stepPrevious: 'Previous',
  stepNext: 'Next',
  stepPosition: 'Step {number} of {total}',
  stepOutcome: 'Outcome',
  moves: 'Moves',
  sideMoves: '{side}: moves',
  sideSuccess: '{side}: success',
  neutral: 'Indecisive or neutral',
  landChange: '{from} → {to}',
  'area.occupied': 'Occupied by {side}',
  'area.gained': 'Gained in this peace',
  'area.pledged': 'Held on a pledge',
  'area.lost': 'Lost in this peace',
  'area.outline': 'Union',
  'area.contested': 'Contested',
  'area.front': 'Front line',
  'marker.battle': 'Battle',
  'marker.naval': 'Naval battle',
  'marker.siege': 'Siege or capture',
  'marker.held': 'Held out',
  'marker.taken': 'Taken',
  'marker.event': 'Event',
  'marker.treaty': 'Treaty',
  'marker.toll': 'Toll station',
  'marker.air': 'Air attack',
  'marker.capital': 'Capital',
  obsLine: '{type}, {age}: observed {observed} ({low} to {high}), model {model}',
  obsAge: '{age} ± {uncertainty} years BP',
  obsAgeAssumed: '{age} ± {uncertainty} years BP ({method}, counting present as {epoch}, assumed)',
  obsMethodUnknown: 'dating method unknown',
  obsNearby: 'Sea-level observations within {km} km',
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
  measuring: 'Heights and coastlines',
  'layer.terrain': 'Terrain and seafloor',
  'layer.sea_ice': 'Sea ice',
  'layer.coastline': 'Coastlines and sea level',
  'layer.ice': 'Ice and glaciers',
  'layer.inland_water': 'Rivers and inland water',
  'layer.biome': 'Landscape',
  'layer.landscape_change': 'Landscape change',
  'layer.states': 'States and borders',
  'layer.peoples': 'Peoples and migrations',
  'layer.wars': 'Wars',
  'layer.names': 'Names and capitals',
  'evidence.observation': 'Observation',
  'evidence.reconstruction': 'Published reconstruction',
  'evidence.derived_estimate': 'Atlas-derived estimate',
} satisfies Record<string, string> &
  Record<
    | `layer.${LayerId}`
    | `mode.${ViewMode}`
    | `evidence.${EvidenceClass}`
    | `variant.${Variant}`
    | `area.${AreaStyle}`
    | `marker.${MarkerKind}`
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

const regions = new Intl.DisplayNames([locale], { type: 'region' });

/** The name of one of today's countries from its ISO code. */
export function countryName(code: string): string {
  try {
    return regions.of(code.toUpperCase()) ?? code.toUpperCase();
  } catch {
    // Not the form of a code, as a link may have it.
    return code;
  }
}

export const eraLabels = { BCE: t('eraBCE'), CE: t('eraCE') };
