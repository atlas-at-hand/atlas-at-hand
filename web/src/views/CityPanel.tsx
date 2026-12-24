// The panel of a city while the map is close to it: the stage of its history, its people, and its landmarks.

import { formatYear } from '../chronology';
import { type CityIndex, cityNameIn, type Landmark, nameIn, phaseAt, populationAt, type Stage, stageAt } from '../city/model';
import { eraLabels, locale, t } from '../i18n';
import type { HappeningEntry } from '../happenings/happenings';
import type { Story } from '../state/mapState';
import { HappeningLinks } from './HappeningPanel';
import { Picker, type PickerOption } from './Picker';
import { exact, PopulationChart, range, rounded } from './PopulationChart';

const dated = (year: number) => formatYear(year, locale, eraLabels);

/** How many people lived there, in words. */
export function peopleIn({ population }: Pick<CityIndex, 'population'>, year: number): string | null {
  const people = populationAt(population, year);
  if (!people) return null;
  const { low, high, given } = people;
  if (given?.kind === 'count') return low === high ? t('cityCount', { low: exact(low), date: dated(given.year) }) : t('cityEstimate', { low: rounded(low), high: rounded(high) });
  if (rounded(low) === rounded(high)) return t('cityAbout', { low: rounded(low) });
  return t(given ? 'cityEstimate' : 'cityBetween', { low: rounded(low), high: rounded(high) });
}

const site = (url: string) => {
  const { hostname, pathname } = new URL(url);
  const page = decodeURIComponent(pathname.split('/').at(-1)!).replaceAll('_', ' ');
  return hostname.endsWith('wikipedia.org') ? `Wikipedia, ${page}` : hostname;
};

export function Sources({ urls }: { urls: readonly string[] }) {
  return (
    <p className="meta">
      {t('source')}: {urls.map((url, i) => <span key={url}>{i > 0 && '; '}<a href={url} target="_blank" rel="noreferrer">{site(url)}</a></span>)}
    </p>
  );
}

interface Props {
  index: CityIndex;
  year: number;
  /** The last year the map shows. */
  last: number;
  landmark: Landmark | null;
  /** The battles and events that took place here. */
  happenings: readonly HappeningEntry[];
  onOpen: (story: Story) => void;
  onYear: (year: number) => void;
  /** Go to a stage's year and place. */
  onStage: (stage: Stage) => void;
  onWhole: () => void;
  onLandmark: (landmark: Landmark | null) => void;
}

export function CityPanel({ index, year, last, landmark, happenings, onOpen, onYear, onStage, onWhole, onLandmark }: Props) {
  const { stages, population } = index;
  const at = stageAt(stages, year);
  const stage = stages[at];
  const people = peopleIn(index, year);
  const standing = index.landmarks.filter((mark) => phaseAt(mark, year)).sort((a, b) => a.rank - b.rank || a.name.localeCompare(b.name));
  return (
    <section className="war city" data-testid="city-panel">
      {landmark && <LandmarkCard landmark={landmark} year={year} onClose={() => onLandmark(null)} />}
      <h2>{cityNameIn(index, year)}</h2>
      <nav className="steps">
        <button type="button" disabled={at <= 0} onClick={() => onStage(stages[at - 1]!)}>{t('cityEarlier')}</button>
        <span>{at < 0 ? '' : t('cityStageAt', { number: at + 1, total: stages.length })}</span>
        <button type="button" disabled={at === stages.length - 1} onClick={() => onStage(stages[at + 1]!)}>{t('cityLater')}</button>
      </nav>
      {stage ? (
        <>
          <p className="meta">{dated(stage.year)}</p>
          <h3>{stage.title}</h3>
          <p>{stage.text}</p>
          <Sources urls={stage.sources} />
          <ul className="chips">
            <li><button type="button" onClick={() => onStage({ ...stage, year })}>{t('cityLook')}</button></li>
            <li><button type="button" onClick={onWhole}>{t('cityWhole')}</button></li>
          </ul>
        </>
      ) : <p>{t('cityBefore', { date: dated(index.first_year) })}</p>}
      {happenings.length > 0 && (
        <>
          <h4>{t('cityHappenings')}</h4>
          <HappeningLinks entries={happenings} onOpen={onOpen} />
        </>
      )}
      <h4>{t('cityPeople')}</h4>
      {people && <p>{people}</p>}
      <PopulationChart city={index.name} list={population} year={year} last={last} onYear={onYear} />
      <details>
        <summary>{t('cityFigures')}</summary>
        <table>
          <tbody>
            {population.map((entry) => (
              <tr key={entry.year}>
                <th scope="row">{dated(entry.year)}</th>
                <td>{entry.kind === 'count' && entry.low === entry.high ? exact(entry.low) : range(entry.low, entry.high)}</td>
                <td>{entry.source ? <a href={entry.source} target="_blank" rel="noreferrer">{t(entry.kind === 'count' ? 'cityCounted' : 'cityEstimated')}</a> : entry.note}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
      <Picker
        label={t('cityStages')}
        placeholder={t('cityStagePlaceholder')}
        testId="stage-picker"
        groups={[{ options: stages.map((entry, i): PickerOption => ({ key: String(i), text: entry.title, detail: dated(entry.year) })) }]}
        value={at < 0 ? null : String(at)}
        onPick={({ key }) => onStage(stages[Number(key)]!)}
      />
      {standing.length > 0 && (
        <Picker
          label={t('cityStands', { date: dated(year) })}
          placeholder={t('cityLandmarkPlaceholder')}
          testId="landmark-picker"
          groups={[{ options: standing.map((mark): PickerOption => ({ key: mark.id, text: nameIn(mark, year) })) }]}
          value={landmark?.id ?? null}
          onClear={() => onLandmark(null)}
          onPick={({ key }) => onLandmark(standing.find(({ id }) => id === key)!)}
        />
      )}
      <details>
        <summary>{t('cityHow')}</summary>
        <p>{index.method}</p>
        <p>{index.uncertainty}</p>
        <ul>
          {index.sources.map(({ name, licence, url }) => <li key={url}><a href={url} target="_blank" rel="noreferrer">{name}</a> ({licence})</li>)}
        </ul>
      </details>
    </section>
  );
}

function LandmarkCard({ landmark, year, onClose }: { landmark: Landmark; year: number; onClose: () => void }) {
  const phase = phaseAt(landmark, year);
  return (
    <section className="landmark" data-testid="landmark">
      <header>
        <h3>{nameIn(landmark, year)}</h3>
        <button type="button" aria-label={t('cityClose')} onClick={onClose}>×</button>
      </header>
      <p className="meta">{t('cityBuilt')}: {landmark.built}</p>
      <p>{landmark.text}</p>
      {(!phase || phase.look === 'ruin') && <p>{t(phase ? 'cityRuin' : 'cityGone', { date: dated(year) })}</p>}
      <p className="meta">{t(`cityEvidence.${landmark.evidence}`)}</p>
      <Sources urls={landmark.sources} />
    </section>
  );
}
