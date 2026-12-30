import { useCallback, useMemo } from 'react';
import { formatCoordinates } from '../coordinates';
import { type ActiveLayer, alternatives, type Catalogue } from '../data/catalogue';
import { describeAnomaly, describeReading, formatSeaLevel, observationAge, shownDate, sourceDate } from '../data/describe';
import { NEARBY_KM, nearby, sourcesOf, type Observation } from '../data/observations';
import { type Reading, useReadings } from '../data/inspect';
import { type Holding, type Moment, peoplesHere, useHoldings } from '../data/vectors';
import { ROADS_KM, ROUTES_KM, useLegsHere, useNear, useRoadsHere } from '../data/roads';
import { holds, shoreAt, type Shores } from '../data/shores';
import { capitalsAround, type Names } from '../names/names';
import { away, type Leg, type Road, type RoadIndex, type Route, STILL, type WaterLine } from '../roads/roads';
import { formatYear } from '../chronology';
import { eraLabels, locale, t } from '../i18n';
import type { People, Peoples } from '../regions/peoples';
import { endOf, type Polity, polityName, type Timeline, yearOf } from '../regions/timeline';
import { store } from '../state/store';
import { goodsOf, routeYears } from './words';

interface Props {
  release: string;
  catalogue: Catalogue | null;
  point: { lat: number; lon: number } | null;
  year: number;
  /** What the map shows of states and peoples: the year, or a step of a war. */
  moment: Moment;
  compareYear: number | null;
  active: ActiveLayer[];
  /** Layers at the compare date, when comparing. */
  compare: ActiveLayer[] | null;
  /** The regions with shores and river arms through time. */
  shores: readonly Shores[];
  observations: Observation[];
  /** The reconstruction the observations are compared against. */
  reconstructionId: string | null;
  /** Who held what, when that layer is on. */
  timeline: Timeline | null;
  /** Peoples without a state, when that layer is on, and the year the source starts with them. */
  peoples: Peoples | null;
  peoplesFrom: number | null;
  /** When names are on the map. */
  names: Names | null;
  /** When roads are on the map. */
  roads: RoadIndex[];
  /** When trade routes are on the map, and what is told of each. */
  routeIndexes: RoadIndex[];
  routes: Route[] | null;
  onRoute: (route: Route) => void;
  polities: Polity[];
}

const MAX_NEARBY = 5;
const MAX_ROADS = 4;
/** The map says when it cannot load them. */
const quietly = () => {};
/** The class of atlas.derivations.sea_ice. */
const SEA_ICE = 1;

/**
 * Values at the inspected point: each layer's value for the shown date, how it
 * was made, the other reconstructions' values, and the compare date's value.
 */
export function Inspector(props: Props) {
  const { release, catalogue, point, year, moment, active, compare, observations, reconstructionId, timeline, peoples, peoplesFrom, names } = props;
  const rows = useMemo(
    () =>
      active.map((entry) => ({
        entry,
        others: catalogue ? alternatives(catalogue, entry, year) : [],
        compared: compare?.find((c) => c.layer === entry.layer) ?? null,
      })),
    [active, catalogue, year, compare],
  );
  const entries = useMemo(
    () => rows.flatMap(({ entry, others, compared }) => [entry, ...others, ...(compared ? [compared] : [])]),
    [rows],
  );
  const { compareYear } = props;
  const shores = (point && props.shores.find(({ index }) => holds(index.box, point))) ?? null;
  const shoreOf = useCallback(
    async (entry: ActiveLayer) => (shores && point ? shoreAt(release, shores, compare?.includes(entry) && compareYear !== null ? compareYear : year, point) : null),
    [release, shores, point, compare, compareYear, year],
  );
  const readings = useReadings(release, entries, point, shoreOf);

  // The year compared with has its own row, like the other layers.
  const both: Moment[] = [moment, ...(props.compareYear === null ? [] : [{ date: endOf(props.compareYear) }])];
  const held = both.filter((m) => (m.change ?? timeline?.changeAt(m.date) ?? -1) >= 0);
  const holdings = useHoldings(release, timeline, point, timeline ? held : []);

  const close = useMemo(() => (point ? nearby(observations, point, year).slice(0, MAX_NEARBY) : []), [observations, point, year]);

  const living = peoples && peoplesFrom !== null && point ? peoplesHere(peoples, point, both.map((m) => m.date).filter((date) => date >= peoplesFrom)) : [];

  const seats = names && point ? both.map((m) => ({ date: m.date, here: capitalsAround(names.capitalsAt(m.date), point) })) : [];

  const roadsHere = useRoadsHere(release, props.roads, point, year, quietly)?.filter(once).slice(0, MAX_ROADS) ?? [];
  const legsHere = useLegsHere(release, props.routeIndexes, point, year, quietly)?.slice(0, MAX_ROADS) ?? [];

  const arms = useNear<WaterLine>(release, useMemo(() => (shores?.rivers ? [shores.rivers] : []), [shores]), point, ROADS_KM, quietly);
  const watered = shores !== null;
  const near = point && arms ? arms.flatMap(({ parts, rows }) => rows.filter(([, first, last, line]) => year >= first && year <= last && away(line, parts, point) <= ROADS_KM)) : [];

  if (!point) return <p className="hint">{t('inspectHint')}</p>;
  const readable = rows.filter(({ entry }) => entry.snapshot.values);
  return (
    <section className="inspector" data-testid="inspector" aria-live="polite">
      <header>
        <h2>{t('inspectTitle')}</h2>
        <button type="button" onClick={() => store.setInspect(null)}>
          {t('inspectClose')}
        </button>
      </header>
      {/* Two decimals, about 1 km: the finest grid shown is 2 arc-minutes (3.7 km). */}
      <p>{formatCoordinates(point, 2)}</p>
      {readable.length === 0 && !(timeline && held.length > 0) && living.length === 0 && roadsHere.length === 0 && legsHere.length === 0 && <p>{t('inspectNothing')}</p>}
      {readable.length > 0 && !readings && <p>{t('inspectLoading')}</p>}
      {readings &&
        readable.filter(({ entry }) => entry.layer !== 'sea_ice' || iced(readings.get(entry))).map(({ entry, others, compared }) => (
          <div key={entry.layer} className="reading" data-testid={`reading-${entry.layer}`}>
            <h3>{t(`layer.${entry.layer}`)}</h3>
            <ReadingLines reading={readings.get(entry)} />
            <p className="meta">
              {entry.product.reconstruction}, {sourceDate(entry)}
            </p>
            {others.map((other) => (
              <p key={other.product.id} className="alternative">
                {t('inspectAlternative', { reconstruction: other.product.reconstruction, date: sourceDate(other) })}:{' '}
                {readingText(readings.get(other))}
              </p>
            ))}
            {compared && (
              <p className="compared">
                {shownDate(compared)}: {readingText(readings.get(compared))}
              </p>
            )}
          </div>
        ))}
      {watered && (
        <div className="reading" data-testid="reading-shores">
          <h3>{shores.index.name}</h3>
          {near.filter(([, , , , name], i) => near.findIndex((other) => other[4] === name) === i).map(([, first, last, , name]) => (
            <p key={name} className="value">{name}, {routeYears(first, last)}</p>
          ))}
          <p className="meta">{shores.index.note} {shores.set.uncertainty.text}</p>
          <p className="meta">{t('source')}: {shores.index.sources.join('; ')}</p>
        </div>
      )}
      {timeline && held.length > 0 && (
        <div className="reading" data-testid="reading-states">
          <h3>{t('layer.states')}</h3>
          {holdings === null && <p>{t('inspectLoading')}</p>}
          {holdings === 'failed' && <p>{t('readingFailed')}</p>}
          {Array.isArray(holdings) && holdings.map((holding, i) => <HoldingLines key={i} holding={holding} />)}
        </div>
      )}
      {seats.some(({ here }) => here.length > 0) && (
        <div className="reading" data-testid="reading-names">
          <h3>{t('capital')}</h3>
          {seats.flatMap(({ date, here }) => here.map(({ name, polity, role }) => (
            <p key={`${date} ${polity}`} className="value">
              {formatYear(yearOf(date), locale, eraLabels)}:{' '}
              {t('capitalOf', { place: name, role: role ?? t('capital'), state: polityName(props.polities[polity]!, date) })}
            </p>
          )))}
        </div>
      )}
      {living.length > 0 && (
        <div className="reading" data-testid="reading-peoples">
          <h3>{t('layer.peoples')}</h3>
          {living.map((entry) => <PeopleLines key={entry.year} {...entry} />)}
        </div>
      )}
      {props.routes && legsHere.length > 0 && (
        <div className="reading" data-testid="reading-routes">
          <h3>{t('routesNearby', { km: ROUTES_KM })}</h3>
          {legsHere.map((leg) => <LegLines key={leg.route} leg={leg} route={props.routes![leg.route]!} onRoute={props.onRoute} />)}
        </div>
      )}
      {roadsHere.length > 0 && (
        <div className="reading" data-testid="reading-roads">
          <h3>{t('roadsNearby', { km: ROADS_KM })}</h3>
          {roadsHere.map((road, i) => <RoadLines key={i} road={road} />)}
        </div>
      )}
      {close.length > 0 && (
        <div className="reading" data-testid="reading-observations">
          <h3>{t('obsNearby', { km: NEARBY_KM })}</h3>
          {close.map((o) => (
            <p key={o.id} className="meta">
              {observationLine(o, reconstructionId)}
            </p>
          ))}
          <p className="meta">{t('source')}: {sourcesOf(close).join('; ')}</p>
        </div>
      )}
    </section>
  );
}

/** Of the ways that are only estimated, the nearest says all there is to say. */
const once = (road: Road, i: number, roads: readonly Road[]) => !road.guessed || roads.findIndex(({ guessed }) => guessed) === i;

/** The sources of sea ice do not cover the whole Earth, so only where they have ice is there something to say. */
const iced = (reading: Reading | undefined) => reading === undefined || reading.failed || reading.value === SEA_ICE;

function HoldingLines({ holding: { year, area, polity, since } }: { holding: Holding }) {
  const date = (y: number) => formatYear(y, locale, eraLabels);
  return (
    <>
      <p className="value">
        {date(year)}: {polity ? t('heldBy', { name: polity.name }) : area ? t('heldByNone') : t('heldNoArea')}
      </p>
      {since && <p className="meta">{t('heldSince', { date: date(since.year), note: since.change.note })}</p>}
    </>
  );
}

function PeopleLines({ year, here }: { year: number; here: People[] }) {
  return (
    <>
      <p className="value">
        {formatYear(year, locale, eraLabels)}: {here.length > 0 ? here.map((p) => p.name).join(', ') : t('peopleNone')}
      </p>
      {here.map(({ name, note, sources, known_from }) => (
        <p key={name} className="meta">
          {note} {known_from && t('peopleKnownFrom', { list: known_from.map((from) => t(`knownFrom.${from}`)).join(', ') })} {sources.length > 0 && t('peopleSources', { sources: sources.join('; ') })}
        </p>
      ))}
    </>
  );
}

function LegLines({ leg: { name, way, certainty, first, last }, route, onRoute }: { leg: Leg; route: Route; onRoute: (route: Route) => void }) {
  return (
    <>
      <p className="value"><button type="button" className="link" onClick={() => onRoute(route)}>{route.name}</button></p>
      <p className="meta">{name && `${name}. `}{t(`way.${way}`)}, {t(`way.${certainty}`)}. {routeYears(first, last)}. {goodsOf(route)}</p>
    </>
  );
}

function RoadLines({ road: { name, main, certainty, road, start, end, works, first, last, replaced, guessed, modern } }: { road: Road }) {
  const date = (year: number | null) => (year === null ? t('roadUndated') : formatYear(year, locale, eraLabels));
  // Nobody knows an estimate to the year.
  const about = (year: number) => date(year > 0 ? Math.round(year / 10) * 10 || 1 : 1 - (Math.round((1 - year) / 10) * 10 || 1));
  const dates = { start: modern?.dated === 'known' || start !== null ? date(first) : about(first), end: about(last) };
  if (guessed) {
    return (
      <>
        <p className="value">{t('oldWay')}</p>
        <p className="meta">{t('oldWayEstimate', dates)}</p>
      </>
    );
  }
  if (modern) {
    return (
      <>
        <p className="value">{t(`modernRoad.${modern.kind}`)}</p>
        <p className="meta">{t(`modernRoad.${modern.dated}`, dates)}</p>
      </>
    );
  }
  return (
    <>
      <p className="value">{name || t('roadNameless')}</p>
      <p className="meta">
        {t(main ? 'roadMain' : 'roadSecondary')}, {t(`road.${certainty}`)}. {road && `${road}. `}
        {start !== null || end !== null ? `${t('roadDates', { start: date(start), end: date(end) })} ` : ''}
        {end === null && (replaced === last ? t('roadEnded', dates) : replaced ? t('roadReplaced', { start: dates.start, year: about(replaced) }) : t(last >= STILL ? 'roadStill' : 'roadGivenUp', dates))}
        {works && ` ${t('source')}: ${works}`}
      </p>
    </>
  );
}

function observationLine(o: Observation, reconstructionId: string | null): string {
  const model = reconstructionId ? o.models[reconstructionId]?.rsl : null;
  return t('obsLine', {
    type: t(`obsType.${o.type}`),
    age: observationAge(o),
    observed: formatSeaLevel(o.rsl),
    low: formatSeaLevel(o.rsl - o.rsl_lower),
    high: formatSeaLevel(o.rsl + o.rsl_upper),
    model: model === null || model === undefined ? t('notAvailable') : formatSeaLevel(model, 0),
  });
}

function readingText(reading: Reading | undefined): string {
  return reading ? describeReading(reading) : t('readingNone');
}

function ReadingLines({ reading }: { reading: Reading | undefined }) {
  const anomaly = reading && describeAnomaly(reading);
  return (
    <>
      <p className="value">{readingText(reading)}</p>
      {anomaly && <p className="meta">{anomaly}</p>}
    </>
  );
}
