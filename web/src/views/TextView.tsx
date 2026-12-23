import { Fragment } from 'react';
import { formatYear } from '../chronology';
import { CITIES } from '../city/cities';
import { type CityIndex, nameIn, phaseAt, stageAt } from '../city/model';
import { formatCoordinates } from '../coordinates';
import type { ActiveLayer, VectorSet } from '../data/catalogue';
import { formatResolution, notMapped, shownDate, sourceDate } from '../data/describe';
import { covers } from '../data/roads';
import { EARLY_PEOPLES, type Moment, useHolders } from '../data/vectors';
import type { Names } from '../names/names';
import { eraLabels, locale, t } from '../i18n';
import { isEarly, type People, type Peoples } from '../regions/peoples';
import { peopleIn } from './CityPanel';
import { polityName, type Timeline, yearOf } from '../regions/timeline';
import type { MapState } from '../state/mapState';

interface Props {
  state: MapState;
  /** What is shown of states and peoples: the year, or a step of a war. */
  moment: Moment;
  active: ActiveLayer[];
  /** Layers at the compare date, when comparing. */
  compare: ActiveLayer[] | null;
  vectors: VectorSet[];
  timeline: Timeline | null;
  peoples: Peoples | null;
  names: Names | null;
  /** The city under the camera, and all that the release has. */
  city: VectorSet | null;
  cities: readonly VectorSet[];
  cityIndex: CityIndex | null;
}

export function TextView({ state, moment, active, compare, vectors, timeline, peoples, names, city, cities, cityIndex }: Props) {
  return (
    <article className="text-view" data-testid="text-view">
      <h2>{formatYear(state.year, locale, eraLabels)}</h2>
      <dl>
        <dt>{t('location')}</dt>
        <dd>{formatCoordinates(state.camera)}</dd>
        <dt>{t('release')}</dt>
        <dd>{state.release}</dd>
        {state.compareYear !== null && (
          <>
            <dt>{t('compareDate')}</dt>
            <dd>{formatYear(state.compareYear, locale, eraLabels)}</dd>
          </>
        )}
      </dl>
      {state.layers.length === 0 && <p>{t('noLayers')}</p>}
      {state.layers.map((layer) => {
        const entry = active.find((a) => a.layer === layer);
        const sets = vectors.filter((v) => v.layer === layer);
        return (
          <section key={layer}>
            <h3>{t(`layer.${layer}`)}</h3>
            {entry ? (
              <LayerDetails entry={entry} compared={compare?.find((c) => c.layer === layer)} />
            ) : sets.length > 0 ? (
              sets.map((set) => <VectorDetails key={set.id} set={set} moment={moment} timeline={timeline} peoples={peoples} names={names} />)
            ) : layer === 'cities' && city ? (
              <CityDetails set={city} index={cityIndex} year={state.year} />
            ) : layer === 'cities' && cities.length > 0 ? (
              CITIES.filter(({ id }) => cities.some((set) => set.id === id)).map(({ id }) => <p key={id}>{t(`cityEnterText.${id}`)}</p>)
            ) : (
              <p>{t('noData')}</p>
            )}
          </section>
        );
      })}
    </article>
  );
}

function CityDetails({ set, index, year }: { set: VectorSet; index: CityIndex | null; year: number }) {
  if (!index) return <p>{t('cityLoading')}</p>;
  const stage = index.stages[stageAt(index.stages, year)];
  const standing = index.landmarks.filter((mark) => phaseAt(mark, year)).map((mark) => nameIn(mark, year)).sort((a, b) => a.localeCompare(b));
  return (
    <>
      <p>{stage ? <><strong>{stage.title}.</strong> {stage.text}</> : t('cityBefore', { date: formatYear(index.first_year, locale, eraLabels) })}</p>
      <dl>
        <dt>{t('cityPeople')}</dt>
        <dd>{peopleIn(index, year) ?? t('uncertaintyUnknown')}</dd>
        {standing.length > 0 && <><dt>{t('cityStands', { date: formatYear(year, locale, eraLabels) })}</dt><dd>{standing.join('; ')}</dd></>}
        <dt>{t('method')}</dt>
        <dd>{index.method}</dd>
        <dt>{t('uncertainty')}</dt>
        <dd>{index.uncertainty}</dd>
        <dt>{t('source')}</dt>
        <dd>{set.citation}</dd>
      </dl>
    </>
  );
}

function VectorDetails({ set, moment, timeline, peoples, names }: { set: VectorSet; moment: Moment } & Pick<Props, 'timeline' | 'peoples' | 'names'>) {
  const holders = useHolders(set.layer === 'states' ? timeline : null, moment);
  const here = set.layer === 'peoples' ? peoples?.at(moment.date) : undefined;
  const ours = <Of extends { people: People }>(all: Of[] | undefined) => (all ?? []).filter(({ people }) => isEarly(people) === (set.id === EARLY_PEOPLES));
  const namesOf = (all: { people: People }[]) => [...new Set(all.map(({ people }) => people.name))].sort((a, b) => a.localeCompare(b));
  const lists = [
    ['holdersTitle', holders],
    ['peoplesTitle', namesOf(ours(here?.marks))],
    ['capitalsTitle', set.layer === 'names' && timeline && names ? capitals(timeline, names, moment.date) : []],
    ['migrationsTitle', namesOf(ours(here?.moves))],
  ] as const;
  if (!covers(set, yearOf(moment.date))) return <p>{notMapped(set, moment.date)}</p>;
  return (
    <>
      {!set.publishable && <p className="notice">{t('internalOnly')}</p>}
      <dl>
        {lists.map(([title, items]) => items.length > 0 && (
          <Fragment key={title}>
            <dt>{t(title)}</dt>
            <dd>{items.join('; ')}</dd>
          </Fragment>
        ))}
        <dt>{t('evidence')}</dt>
        <dd>
          {t(`evidence.${set.evidence_class}`)}: {set.title}
        </dd>
        <dt>{t('uncertainty')}</dt>
        <dd>{set.uncertainty.state === 'unknown' ? t('uncertaintyUnknown') : (set.uncertainty.text ?? set.uncertainty.state)}</dd>
        <dt>{t('method')}</dt>
        <dd>{set.method}</dd>
        <dt>{t('source')}</dt>
        <dd>{set.citation}</dd>
      </dl>
    </>
  );
}

/** Each capital with its state. */
function capitals(timeline: Timeline, names: Names, date: number): string[] {
  return names.capitalsAt(date)
    .map(({ name, polity }) => `${name} (${polityName(timeline.index.polities[polity]!, date)})`)
    .sort((a, b) => a.localeCompare(b));
}

function LayerDetails({ entry, compared }: { entry: ActiveLayer; compared: ActiveLayer | undefined }) {
  const { product } = entry;
  return (
    <>
      {!product.publishable && <p className="notice">{t('internalOnly')}</p>}
      <dl>
        <dt>{t('shown')}</dt>
        <dd>{shownDate(entry)}</dd>
        <dt>{t('originalDate')}</dt>
        <dd>{sourceDate(entry)}</dd>
        {compared && (
          <>
            <dt>{t('compareDate')}</dt>
            <dd>
              {shownDate(compared)}, {sourceDate(compared)}
            </dd>
          </>
        )}
        <dt>{t('evidence')}</dt>
        <dd>
          {t(`evidence.${product.evidence_class}`)}: {product.reconstruction}
        </dd>
        <dt>{t('resolution')}</dt>
        <dd>{formatResolution(product.spatial_resolution_m)}</dd>
        <dt>{t('uncertainty')}</dt>
        <dd>
          {product.uncertainty.state === 'unknown'
            ? t('uncertaintyUnknown')
            : (product.uncertainty.text ?? product.uncertainty.state)}
        </dd>
        <dt>{t('method')}</dt>
        <dd>{product.method}</dd>
        <dt>{t('source')}</dt>
        <dd>{product.citation}</dd>
      </dl>
    </>
  );
}
