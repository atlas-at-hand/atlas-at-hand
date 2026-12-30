// The panel of a battle, an event or a voyage: its moments one by one, who took part, and what it rests on. The clock
// that plays it lies over the map (PlayerBar).

import { useEffect, useMemo, useSyncExternalStore } from 'react';
import type { Field } from '../happenings/field/field';
import { around, during, type Happening, type HappeningEntry, KINDS, laterOf, latestNotes, type Note, routeAt, routes } from '../happenings/happenings';
import type { Player } from '../happenings/player';
import { dayAt, formatDate, formatDay, formatHour, formatTime } from '../happenings/time';
import { t } from '../i18n';
import type { Story } from '../state/mapState';
import { inkStyle } from '../wars/looks';
import { Picker, type PickerGroup, type PickerOption } from './Picker';
import { happeningYears } from './words';

/** The years, the kind and, in a list, what it is about. */
export const happeningDetail = (entry: Pick<HappeningEntry, 'kind' | 'years'>) => `${t(`happeningKind.${entry.kind}`)}, ${happeningYears(entry.years)}`;

/** All happenings as a list to choose from, by their kind. */
export const happeningGroups = (entries: readonly HappeningEntry[]): PickerGroup[] =>
  KINDS.map((kind): PickerGroup => ({
    label: t(`happeningKinds.${kind}`),
    options: entries.filter((entry) => entry.kind === kind).map((entry): PickerOption => ({ key: entry.id, text: entry.name, detail: happeningYears(entry.years) })),
  })).filter(({ options }) => options.length > 0);

/** Ways into happenings, such as those of a city. */
export function HappeningLinks({ entries, onOpen }: { entries: readonly HappeningEntry[]; onOpen: (story: Story) => void }) {
  return (
    <ul className="chips happenings">
      {entries.map((entry) => (
        <li key={entry.id}>
          <button type="button" onClick={() => onOpen({ kind: 'happening', id: entry.id, step: 0 })}>
            <span aria-hidden="true">▶ </span>{entry.name} <span className="meta">{happeningDetail(entry)}</span>
          </button>
        </li>
      ))}
    </ul>
  );
}

interface Props {
  happening: Happening;
  player: Player;
  /** The ground of a battle, where it has one. */
  ground: Pick<Field, 'relief' | 'about' | 'sources'> | null;
  /** The person or the unit that is chosen on the map. */
  actor: string | null;
  onActor: (id: string | null) => void;
  /** Go to a moment and to its place on the map. */
  onMoment: (moment: number) => void;
  onOpen: (story: Story) => void;
  onClose: () => void;
}

export function HappeningPanel({ happening, player, ground, actor, onActor, onMoment, onOpen, onClose }: Props) {
  const at = useSyncExternalStore(player.subscribe, () => player.moment);
  // The notes change when the clock passes one, so that their number tells when to write them again.
  const { moments } = happening;
  const moment = moments[at]!;
  const said = useSyncExternalStore(player.subscribe, () => latestNotes(happening, player.minute, moment.m - 1).length);
  const notes = useMemo(() => latestNotes(happening, player.minute, moment.m - 1).slice(-4), [happening, player, moment, said]);
  const last = moments.length - 1;
  // An hour is enough on the day that the moment above names. Any other day is named too.
  const when = (m: number) => {
    if (!happening.clock) return formatDate(happening, m);
    const day = dayAt(happening.day, m);
    return formatDay(day) === formatDay(dayAt(happening.day, moment.m)) ? formatHour(m) : t('happeningTime', { date: formatDay(day, false), hour: formatHour(m) });
  };

  useEffect(() => {
    const turn = (event: KeyboardEvent) => {
      // Fields and the map use these keys themselves.
      const inside = event.target instanceof Element && event.target.closest('input, select, textarea, canvas');
      if (inside || event.ctrlKey || event.metaKey || event.altKey) return;
      const next = event.key === 'ArrowRight' ? at + 1 : event.key === 'ArrowLeft' ? at - 1 : -1;
      if (next < 0 || next > last) return;
      event.preventDefault();
      onMoment(next);
    };
    window.addEventListener('keydown', turn);
    return () => window.removeEventListener('keydown', turn);
  }, [at, last, onMoment]);

  const person = happening.people.find(({ id }) => id === actor);
  const unit = happening.units.find(({ id }) => id === actor);
  const chosen = person ?? unit;
  const later = useSyncExternalStore(player.subscribe, () => (chosen ? laterOf(chosen, player.minute) : null));
  // A long story has dozens of people. Those of this moment come first, and the others are folded away.
  const [here, others] = useMemo(() => {
    const units = new Map(happening.units.map((one) => [one.id, one]));
    const now = new Set(happening.people.filter((one) => around(one, units, moment.m, moments[at + 1]?.m ?? happening.until)));
    return [[...now], happening.people.filter((one) => !now.has(one))];
  }, [happening, moments, moment, at]);
  const until = moments[at + 1]?.m ?? happening.until;
  const works = (happening.lines ?? []).filter((one) => during(one, moment.m, until));
  const snow = (happening.snow ?? []).find((one) => during(one, moment.m, until));
  const chips = (people: Happening['people']) => (
    <ul className="chips people">
      {people.map(({ id, name, side: of }) => (
        <li key={id}>
          <button type="button" aria-pressed={id === actor} style={inkStyle(happening.sides.find((one) => one.id === of)!.ink)} onClick={() => onActor(id === actor ? null : id)}>
            <span className="dot" aria-hidden="true" />{name}
          </button>
        </li>
      ))}
    </ul>
  );
  // How each time is known: in the words of a witness, or as an estimate.
  const howKnown = ({ m, told, moved }: Note) => {
    // Who said it stands behind the words, in brackets.
    const words = told?.replace(/^(.*?)( \([^)]*\))?$/, '“$1”$2');
    if (moved !== undefined) return t('happeningMoved', { when: when(m), told: words!, moved });
    if (words !== undefined) return t('happeningTold', { told: words });
    return happening.reported ? t('happeningEstimated') : null;
  };
  const ways = useMemo(() => (happening.streets ? routes(happening, moment.m, moments[at + 1]?.m ?? happening.until) : null), [happening, moments, moment, at]);
  const route = useSyncExternalStore(player.subscribe, () => (chosen && happening.streets ? routeAt(chosen, player.minute) : null));
  const side = happening.sides.find(({ id }) => id === chosen?.side);
  const groups = useMemo((): PickerGroup[] => {
    const days = new Map<string, PickerOption[]>();
    moments.forEach(({ m, title }, i) => {
      const day = formatDate(happening, m);
      if (!days.has(day)) days.set(day, []);
      days.get(day)!.push({ key: String(i), text: `${i + 1}. ${title}`, detail: formatTime(happening, m) });
    });
    return days.size > 6 ? [{ options: [...days.values()].flat() }] : [...days].map(([label, options]) => ({ label, options }));
  }, [happening, moments]);
  return (
    <section className="war happening" data-testid="happening">
      <button type="button" className="back" onClick={onClose}>‹ {t('happeningBack')}</button>
      <h2>{happening.name}</h2>
      <p className="meta">{happeningDetail(happening)}</p>
      {at === 0 && <p>{happening.summary}</p>}
      <nav className="steps">
        <button type="button" disabled={at === 0} onClick={() => onMoment(at - 1)}>{t('stepPrevious')}</button>
        <span>{t('momentPosition', { number: at + 1, total: moments.length })}</span>
        <button type="button" disabled={at === last} onClick={() => onMoment(at + 1)}>{t('stepNext')}</button>
      </nav>
      <Picker label={t('momentJump')} placeholder={t('momentJump')} quiet testId="moment-picker" groups={groups} value={String(at)} onPick={({ key }) => onMoment(Number(key))} />
      {chosen && (
        <section className="landmark" data-testid="actor" style={inkStyle(side?.ink ?? 'slate')}>
          <header>
            <h3>{chosen.name}</h3>
            <button type="button" aria-label={t('actorClose')} onClick={() => onActor(null)}>×</button>
          </header>
          <p className="meta">{side?.name}</p>
          {person?.role && <p>{person.role}.</p>}
          {unit?.strength !== undefined && <p>{t('actorStrength', { count: unit.strength.toLocaleString() })}</p>}
          {route !== null && <p className="doubt">{t(route ? 'routeTold' : 'routeGuessed')}</p>}
          {later !== null && <p><strong>{t('actorLater')}</strong> {later}</p>}
          <p className="hint">{t('actorFollow')}</p>
          {person?.commander && (
            <p><button type="button" className="link" onClick={() => onOpen({ kind: 'commander', id: person.commander!, step: null })}>{t('actorWars', { name: person.name })}</button></p>
          )}
        </section>
      )}
      <div aria-live="polite">
        <h3>{moment.title}</h3>
        <p className="meta">{formatTime(happening, moment.m)}</p>
      </div>
      {moment.body.map((paragraph, i) => <p key={i}>{paragraph}</p>)}
      {moment.doubt && <p className="doubt"><strong>{t('happeningDoubt')}</strong> {moment.doubt}</p>}
      {moment.facts && (
        <dl>
          {moment.facts.map(([label, value], i) => <div key={i}><dt>{label}</dt><dd>{value}</dd></div>)}
        </dl>
      )}
      {notes.length > 0 && (
        <>
          <h4>{t('happeningNow')}</h4>
          <ul className="notes">
            {notes.map((note) => <li key={`${note.m} ${note.who} ${note.text}`}><strong>{note.who}</strong>{` (${when(note.m)})`}: {note.text}{howKnown(note) !== null && <span className="known">{howKnown(note)}</span>}</li>)}
          </ul>
        </>
      )}
      {ways && ways.guessed.length > 0 && <p className="doubt"><strong>{t('routesGuessed')}</strong> {ways.guessed.join(', ')}. {t('routesGuessedWhy')}</p>}
      {ways && ways.told.length > 0 && <p className="doubt"><strong>{t('routesTold')}</strong> {ways.told.join(', ')}.</p>}
      {happening.hypothetical && <p className="doubt"><strong>{t('waysGuessed')}</strong> {t('waysGuessedWhy')}</p>}
      {works.length > 0 && (
        <>
          <h4>{t('worksNow')}</h4>
          <ul className="notes">
            {works.map(({ id, name, side: of, measured, basis }) => (
              <li key={id}><span className="dot" aria-hidden="true" style={inkStyle(happening.sides.find((one) => one.id === of)!.ink)} /><strong>{name}</strong>. {t(measured ? 'worksMeasured' : 'worksEstimated')} {basis}.</li>
            ))}
          </ul>
        </>
      )}
      {snow && <p className="doubt"><strong>{t('happeningSnow')}</strong> {snow.basis}.</p>}
      {here.length > 0 && (
        <>
          <h4>{t('happeningPeople')}</h4>
          {chips(here)}
        </>
      )}
      {others.length > 0 && (
        <details>
          <summary>{t('happeningOthers', { count: others.length })}</summary>
          {chips(others)}
        </details>
      )}
      <h4>{t('happeningSides')}</h4>
      <ul className="war-legend">
        {happening.sides.map(({ id, name, ink }) => <li key={id}><span className="dot" style={inkStyle(ink)} />{name}</li>)}
      </ul>
      {happening.war !== undefined && (
        <p><button type="button" className="link" onClick={() => onOpen({ kind: 'war', id: happening.war!, step: happening.step! })}>{t('happeningWar')}</button></p>
      )}
      <details>
        <summary>{t('happeningAbout')}</summary>
        {happening.notes.map((note, i) => <p key={i}>{note}</p>)}
        {ground?.about ? (
          <>
            <h4>{t('happeningGround')}</h4>
            {ground.about.map((text, i) => <p key={i}>{text}</p>)}
          </>
        ) : ground && <p>{t('happeningRelief', { source: ground.relief })}</p>}
        {!happening.checked && <p>{t('happeningDraft')}</p>}
        <h4>{t('warSources')}</h4>
        <ul>
          {[...happening.sources, ...(ground?.sources ?? [])].map(({ title, url }, i) => <li key={i}>{url ? <a href={url} target="_blank" rel="noreferrer">{title}</a> : title}</li>)}
        </ul>
      </details>
    </section>
  );
}
