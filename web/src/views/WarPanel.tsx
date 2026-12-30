// The wars of a year, and one story told step by step: a war, or the steps of a country or a commander.

import { type CSSProperties, type ReactNode, useEffect, useMemo } from 'react';
import { formatSpan } from '../chronology';
import { showsPage, type Told } from '../data/wars';
import { countryName, eraLabels, locale, t } from '../i18n';
import type { HappeningEntry } from '../happenings/happenings';
import type { CommanderEntry, Polity } from '../regions/timeline';
import type { Story } from '../state/mapState';
import { useTheme } from '../state/theme';
import { darkPattern, inkStyle, journeyPaths, MARKERS, type Pattern } from '../wars/looks';
import type { Chapter } from '../wars/stories';
import { inkOf, type LegendLine, legendOf, type LegendWords, type Step, type StepLink, type War, type WarEntry } from '../wars/wars';
import { HappeningLinks } from './HappeningPanel';
import { Picker, type PickerGroup, type PickerOption } from './Picker';
import { stepCount, warYears, written } from './words';

type OnOpen = (story: Story) => void;

const warDetail = (war: WarEntry, steps: number) => `${warYears(war)}, ${stepCount(steps)}`;

interface StoryProps {
  story: Story;
  told: Told;
  commanders: readonly CommanderEntry[];
  /** The battles, events and voyages of the release. */
  happenings: readonly HappeningEntry[];
  polities: readonly Polity[];
  /** Who holds each area on the map. */
  owners: Int16Array | null;
  /** The number of the marker whose text is open. */
  marker: number | null;
  onMarker: (marker: number | null) => void;
  onOpen: OnOpen;
  onClose: () => void;
}

const JOURNEY = { land: 'journeyLand', water: 'journeyWater', air: 'journeyAir' } as const;

const WORDS: LegendWords = {
  area: (style, side) => t(`area.${style}`, { side }),
  moves: (side) => (side === null ? t('moves') : t('sideMoves', { side })),
  success: (side) => (side === null ? t('neutral') : t('sideSuccess', { side })),
  change: (from, to) => t('landChange', { from, to }),
  journey: (way) => t(JOURNEY[way]),
};

/** The panel of a story: its step, or the page of a country or a commander. */
export function StoryPanel(props: StoryProps) {
  const { story, told, commanders, onOpen, onClose } = props;
  const { lens, war, step, at, total, inWar } = told;
  const name = story.kind === 'country' ? countryName(story.id)
    : story.kind === 'commander' ? (commanders.find(({ id }) => id === story.id)?.name ?? '') : null;
  const page = showsPage(story, told);

  useEffect(() => {
    if (page || total === 0) return;
    const turn = (event: KeyboardEvent) => {
      // Fields and the map use these keys themselves.
      const inside = event.target instanceof Element && event.target.closest('input, select, textarea, canvas');
      if (inside || event.ctrlKey || event.metaKey || event.altKey) return;
      const next = event.key === 'ArrowRight' ? at + 1 : event.key === 'ArrowLeft' ? at - 1 : -1;
      if (next < 0 || next >= total) return;
      event.preventDefault();
      onOpen({ ...story, step: next });
    };
    window.addEventListener('keydown', turn);
    return () => window.removeEventListener('keydown', turn);
  }, [story, page, at, total, onOpen]);

  // A commander's trips lie between the wars, under the commander's name.
  const trip = step?.journey !== undefined;
  // Every step of the story, under its war where the story crosses several.
  const stepGroups = useMemo((): PickerGroup[] => {
    const option = (key: number, title: string, date: string): PickerOption => ({ key: String(key), text: `${key + 1}. ${title}`, detail: written(date) });
    if (!lens) return [{ options: (war?.steps ?? []).map(({ title, date }, i) => option(i, title, date)) }];
    const groups: { label: string; options: PickerOption[] }[] = [];
    lens.names.forEach(({ group, title, date }, i) => {
      if (groups.at(-1)?.label !== group) groups.push({ label: group, options: [] });
      groups.at(-1)!.options.push(option(i, title, date));
    });
    return groups;
  }, [lens, war]);
  return (
    <section className="war" data-testid="war-story">
      {page || name === null
        ? <button type="button" className="back" onClick={onClose}>‹ {t('warBack')}</button>
        : <button type="button" className="back" onClick={() => onOpen({ ...story, step: null })}>‹ {name}</button>}
      {page && <LensPage {...props} name={name ?? ''} />}
      {!page && !war && <p className="hint">{t('warLoading')}</p>}
      {!page && war && (
        <>
          {/* The way back above names the commander. */}
          <h2>{trip ? t('trip') : war.name}</h2>
          {!trip && <p className="meta">{warYears(war)}</p>}
          {step && (
            <>
              <nav className="steps">
                <button type="button" disabled={at === 0} onClick={() => onOpen({ ...story, step: at - 1 })}>{t('stepPrevious')}</button>
                <span>{t('stepPosition', { number: at + 1, total })}</span>
                <button type="button" disabled={at === total - 1} onClick={() => onOpen({ ...story, step: at + 1 })}>{t('stepNext')}</button>
              </nav>
              <Picker
                label={t('stepJump')}
                placeholder={t('stepJump')}
                quiet
                testId="step-picker"
                groups={stepGroups}
                value={String(at)}
                onPick={({ key }) => onOpen({ ...story, step: Number(key) })}
              />
              <StepText {...props} war={war} step={step} />
            </>
          )}
          {!step && <p className="hint">{t('warNoStory')}</p>}
          {name !== null && !trip && (
            <p>
              <button type="button" className="link" onClick={() => onOpen({ kind: 'war', id: war.id, step: inWar })}>
                {t('warFollowOnly', { war: war.name })}
              </button>
            </p>
          )}
          {!trip && (
            <details open={!step}>
              <summary>{t('warAbout')}</summary>
              <p>{war.summary}</p>
              <Background notes={war.notes} sources={war.sources} />
              <Links title={t('warCommanders')} links={(war.commanders ?? []).map((id) => [commanders.find((c) => c.id === id)?.name ?? id, { kind: 'commander', id, step: null }])} onOpen={onOpen} />
              <Links title={t('warCountries')} links={war.countries.map((id) => [countryName(id), { kind: 'country', id, step: null }])} onOpen={onOpen} />
            </details>
          )}
        </>
      )}
    </section>
  );
}

/** The page of a country or a commander, with the way into their story. */
function LensPage({ story, told: { lens }, commanders, happenings, onOpen, name }: StoryProps & { name: string }) {
  const commander = story.kind === 'commander' ? commanders.find(({ id }) => id === story.id) : undefined;
  const open = (chapter: Chapter) =>
    // A war told only in short, or with no step about this country, opens as itself.
    onOpen(chapter.at === null && 'war' in chapter ? { kind: 'war', id: chapter.war.id, step: 0 } : { ...story, step: chapter.at });
  return (
    <>
      <h2>{name}</h2>
      {commander && <p className="meta">{formatSpan(commander.born, commander.died, { locale, eraLabels, today: '', circa: String })}</p>}
      {!lens && <p className="hint">{t('storyLoading')}</p>}
      {lens && (
        <>
          {lens.commander && <p>{lens.commander.summary}</p>}
          {story.kind === 'country' && <p className="hint">{t('countryWars', { country: name })}</p>}
          {lens.stops.length > 0 && (
            <button type="button" className="follow" onClick={() => onOpen({ ...story, step: 0 })}>
              {t('follow', { steps: stepCount(lens.stops.length) })}
            </button>
          )}
          {commander && happenings.some((entry) => entry.commanders?.includes(story.id)) && (
            <HappeningLinks entries={happenings.filter((entry) => entry.commanders?.includes(story.id))} onOpen={onOpen} />
          )}
          <div className="wars">
            <Picker
              label={t(lens.chapters.some((chapter) => !('war' in chapter)) ? 'storyChapters' : 'storyWars')}
              placeholder={t('storyPickPlaceholder')}
              testId="story-picker"
              groups={[{ options: lens.chapters.map((chapter, i): PickerOption => ('war' in chapter
                ? { key: String(i), text: chapter.war.name, detail: warDetail(chapter.war, chapter.steps) }
                : { key: String(i), text: chapter.trip.title, detail: `${written(chapter.trip.date)}, ${t('trip').toLowerCase()}` })) }]}
              onPick={({ key }) => open(lens.chapters[Number(key)]!)}
            />
          </div>
          {lens.commander && (
            <details>
              <summary>{t('commanderAbout')}</summary>
              <Background notes={lens.commander.notes} sources={lens.commander.sources} />
            </details>
          )}
        </>
      )}
    </>
  );
}

function StepText({ war, step, happenings, polities, owners, marker, onMarker, onOpen }: StoryProps & { war: War; step: Step }) {
  const told = happenings.filter((entry) => entry.war === war.id && entry.step === war.steps.indexOf(step));
  const legend = useMemo(() => legendOf(war, step, polities, owners, WORDS), [war, step, polities, owners]);
  return (
    <>
      <div aria-live="polite">
        <h3>{step.title}</h3>
        <p className="meta">{written(step.date)}{step.outcome && `, ${t('stepOutcome').toLowerCase()}`}</p>
      </div>
      {step.body.map((paragraph, i) => <p key={i}>{paragraph}</p>)}
      {step.link && <p><Link link={step.link} onOpen={onOpen} /></p>}
      {told.length > 0 && <HappeningLinks entries={told} onOpen={onOpen} />}
      {step.battle && told.length === 0 && <p><WebLink url={step.battle.url}>{t('warBattle', { name: step.battle.name })}</WebLink></p>}
      {step.facts.length > 0 && (
        <dl>
          {step.facts.map(([label, value], i) => <div key={i}><dt>{label}</dt><dd>{value}</dd></div>)}
        </dl>
      )}
      {step.markers.length > 0 && (
        <>
          <h4>{t('warMarkers')}</h4>
          <ul className="chips">
            {step.markers.map(({ kind, side, name }, i) => (
              <li key={i}>
                <button type="button" aria-pressed={marker === i} style={inkStyle(inkOf(war, side))} onClick={() => onMarker(marker === i ? null : i)}>
                  <svg viewBox="-9 -9 18 18" width="18" height="18" aria-hidden="true">{MARKERS[kind]}</svg>
                  {name}
                </button>
              </li>
            ))}
          </ul>
        </>
      )}
      {legend.length > 0 && (
        <>
          <h4>{t('warLegend')}</h4>
          <ul className="war-legend" data-testid="war-legend">
            {legend.map((line, i) => <li key={i}><Sign line={line} />{line.text}</li>)}
          </ul>
        </>
      )}
    </>
  );
}

function Background({ notes, sources }: Pick<War, 'notes' | 'sources'>) {
  return (
    <>
      {notes.map((note, i) => <p key={i}>{note}</p>)}
      {sources.length > 0 && (
        <>
          <h4>{t('warSources')}</h4>
          <ul>
            {sources.map(({ title, url }, i) => <li key={i}>{url ? <WebLink url={url}>{title}</WebLink> : title}</li>)}
          </ul>
        </>
      )}
    </>
  );
}

/** Ways on to the stories of others. */
function Links({ title, links, onOpen }: { title: string; links: [name: string, story: Story][]; onOpen: OnOpen }) {
  if (links.length === 0) return null;
  return (
    <>
      <h4>{title}</h4>
      <ul className="chips">
        {links.map(([name, story]) => <li key={story.id}><button type="button" onClick={() => onOpen(story)}>{name}</button></li>)}
      </ul>
    </>
  );
}

function WebLink({ url, children }: { url: string; children: ReactNode }) {
  return <a href={url} target="_blank" rel="noreferrer">{children}</a>;
}

function Link({ link, onOpen }: { link: StepLink; onOpen: OnOpen }) {
  if ('url' in link) return <WebLink url={link.url}>{link.text}</WebLink>;
  return <button type="button" className="link" onClick={() => onOpen({ kind: 'war', id: link.war, step: link.step })}>{link.text}</button>;
}

/** The sign of a legend line. */
function Sign({ line }: { line: LegendLine }) {
  const dark = useTheme() === 'dark';
  switch (line.kind) {
    case 'fill':
      return <span className="swatch" style={{ background: line.colour }} />;
    case 'ground':
      return <span className={line.line ? 'swatch front' : 'swatch ground'} style={groundStyle(dark ? darkPattern(line.pattern) : line.pattern, line.line)} />;
    case 'arrow':
      return (
        <svg width="22" height="12" aria-hidden="true" className="arrow" style={inkStyle(line.ink)}>
          <path d="M1,6H15" />
          <path className="head" d="M21,6L14,2.5L15.6,6L14,9.5Z" />
        </svg>
      );
    case 'journey':
      return (
        <svg width="22" height="12" aria-hidden="true" className="journey">
          {journeyPaths(line.way).map((name) => <path key={name} className={name} d="M2,6H20" />)}
        </svg>
      );
    case 'marker':
      return <svg viewBox="-9 -9 18 18" width="18" height="18" aria-hidden="true" style={inkStyle(line.ink)}>{MARKERS.taken}</svg>;
  }
}

function groundStyle({ fill, edge }: Pattern, line: boolean): CSSProperties {
  if (line) return { background: edge.colour };
  const stripes = fill && fill.gap > 0
    ? (fill.crossed ? [fill.angle, fill.angle + 90] : [fill.angle]).map((angle) =>
        // CSS turns the way across the stripes from upright, the pattern the stripes themselves.
        `repeating-linear-gradient(${angle + 90}deg, ${fill.colour} 0 ${fill.width * 0.8}px, transparent ${fill.width * 0.8}px ${fill.gap * 0.7}px)`)
    : fill ? [`linear-gradient(${fill.colour} 0 0)`] : [];
  return { backgroundImage: stripes.join(', ') || undefined, border: `1px ${edge.dash ? 'dashed' : 'solid'} ${edge.colour}` };
}
