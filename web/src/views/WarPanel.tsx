// The wars of a year, and one war told step by step.

import { type CSSProperties, useEffect, useMemo } from 'react';
import { formatSpan, formatWritten, formatYear } from '../chronology';
import { eraLabels, locale, t } from '../i18n';
import type { Polity } from '../regions/timeline';
import { inkStyle, MARKERS, type Pattern } from '../wars/looks';
import { inkOf, type LegendLine, legendOf, type LegendWords, type StepLink, type War, type WarEntry, warsIn } from '../wars/wars';

const circa = (date: string) => t('warCirca', { date });
/** A date of the source's text, for the page. */
export const written = (date: string) => formatWritten(date, { locale, eraLabels, circa });

const years = ({ start, end, circa: about }: Pick<WarEntry, 'start' | 'end' | 'circa'>) =>
  formatSpan(start, end, {
    locale, eraLabels, today: t('warOngoing'),
    circa, approximate: [about?.includes('s') ?? false, about?.includes('e') ?? false],
  });

export function WarList({ wars, year, onOpen }: { wars: readonly WarEntry[] | null; year: number; onOpen: (id: string, step: number) => void }) {
  const now = useMemo(() => (wars ? warsIn(wars, year) : []), [wars, year]);
  return (
    <section className="wars" data-testid="war-list">
      <h2>{t('warsInYear', { year: formatYear(year, locale, eraLabels) })}</h2>
      {wars === null && <p className="hint">{t('warsLoading')}</p>}
      {wars !== null && now.length === 0 && <p className="hint">{t('warsNone')}</p>}
      {now.length > 0 && (
        <ul>
          {now.map((war) => (
            <li key={war.id}>
              <button type="button" onClick={() => onOpen(war.id, 0)}>
                {war.name}
                <span className="meta">
                  {years(war)}, {war.steps === 0 ? t('warNoSteps') : war.steps === 1 ? t('warOneStep') : t('warSteps', { count: war.steps })}
                </span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

interface StoryProps {
  /** Null while it loads. */
  war: War | null;
  /** The number of its step. */
  at: number;
  polities: readonly Polity[];
  /** Who holds each area on the map. */
  owners: Int16Array | null;
  /** The number of the marker whose text is open. */
  marker: number | null;
  onMarker: (marker: number | null) => void;
  onOpen: (id: string, step: number) => void;
  onClose: () => void;
}

const WORDS: LegendWords = {
  area: (style, side) => t(`area.${style}`, { side }),
  moves: (side) => (side === null ? t('moves') : t('sideMoves', { side })),
  success: (side) => (side === null ? t('neutral') : t('sideSuccess', { side })),
  change: (from, to) => t('landChange', { from, to }),
};

export function WarStory({ war, at, polities, owners, marker, onMarker, onOpen, onClose }: StoryProps) {
  const step = war?.steps[at];
  const last = (war?.steps.length ?? 0) - 1;
  useEffect(() => {
    if (!war) return;
    const turn = (event: KeyboardEvent) => {
      // Fields and the map use these keys themselves.
      const inside = event.target instanceof Element && event.target.closest('input, select, textarea, canvas');
      if (inside || event.ctrlKey || event.metaKey || event.altKey) return;
      const next = event.key === 'ArrowRight' ? at + 1 : event.key === 'ArrowLeft' ? at - 1 : -1;
      if (next < 0 || next > last) return;
      event.preventDefault();
      onOpen(war.id, next);
    };
    window.addEventListener('keydown', turn);
    return () => window.removeEventListener('keydown', turn);
  }, [war, at, last, onOpen]);
  const legend = useMemo(
    () => (war && step ? legendOf(war, step, polities, owners, WORDS) : []),
    [war, step, polities, owners],
  );
  return (
    <section className="war" data-testid="war-story">
      <button type="button" className="back" onClick={onClose}>‹ {t('warBack')}</button>
      {!war && <p className="hint">{t('warLoading')}</p>}
      {war && (
        <>
          <h2>{war.name}</h2>
          <p className="meta">{years(war)}</p>
          {step && (
            <>
              <nav className="steps">
                <button type="button" disabled={at === 0} onClick={() => onOpen(war.id, at - 1)}>{t('stepPrevious')}</button>
                <span>{t('stepPosition', { number: at + 1, total: last + 1 })}</span>
                <button type="button" disabled={at === last} onClick={() => onOpen(war.id, at + 1)}>{t('stepNext')}</button>
              </nav>
              <div aria-live="polite">
                <h3>{step.title}</h3>
                <p className="meta">{written(step.date)}{step.outcome && `, ${t('stepOutcome').toLowerCase()}`}</p>
              </div>
              {step.body.map((paragraph, i) => <p key={i}>{paragraph}</p>)}
              {step.link && <p><Link link={step.link} onOpen={onOpen} /></p>}
              {step.battle && <p><WebLink url={step.battle.url}>{t('warBattle', { name: step.battle.name })}</WebLink></p>}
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
          )}
          {!step && <p className="hint">{t('warNoStory')}</p>}
          <details open={!step}>
            <summary>{t('warAbout')}</summary>
            <p>{war.summary}</p>
            {war.notes.map((note, i) => <p key={i}>{note}</p>)}
            {war.sources.length > 0 && (
              <>
                <h4>{t('warSources')}</h4>
                <ul>
                  {war.sources.map(({ title, url }, i) => <li key={i}>{url ? <WebLink url={url}>{title}</WebLink> : title}</li>)}
                </ul>
              </>
            )}
          </details>
        </>
      )}
    </section>
  );
}

function WebLink({ url, children }: { url: string; children: string }) {
  return <a href={url} target="_blank" rel="noreferrer">{children}</a>;
}

function Link({ link, onOpen }: { link: StepLink; onOpen: StoryProps['onOpen'] }) {
  if ('url' in link) return <WebLink url={link.url}>{link.text}</WebLink>;
  return <button type="button" className="link" onClick={() => onOpen(link.war, link.step)}>{link.text}</button>;
}

/** The sign of a legend line. Those of the map keep the map's light ground behind them. */
function Sign({ line }: { line: LegendLine }) {
  switch (line.kind) {
    case 'fill':
      return <span className="swatch" style={{ background: line.colour }} />;
    case 'ground':
      return <span className={line.line ? 'swatch front' : 'swatch ground'} style={groundStyle(line.pattern, line.line)} />;
    case 'arrow':
      return (
        <svg width="22" height="12" aria-hidden="true" className="arrow" style={inkStyle(line.ink)}>
          <path d="M1,6H15" />
          <path className="head" d="M21,6L14,2.5L15.6,6L14,9.5Z" />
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
