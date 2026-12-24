// The search: coordinates, and the names of search/search.ts.

import { type FormEvent, type KeyboardEvent, useEffect, useMemo, useRef, useState } from 'react';
import { formatSpan, formatYear } from '../chronology';
import { formatCoordinates, type LatLon, parseCoordinates } from '../coordinates';
import { countryName, eraLabels, locale, t } from '../i18n';
import { entriesOf, type Entry, find, type FoundLandmark, type FoundState, type Index } from '../search/search';
import type { FoundPlace } from '../search/places';
import { type Polity, yearOf } from '../regions/timeline';
import type { Story } from '../state/mapState';
import { happeningDetail } from './HappeningPanel';
import { warYears, written } from './words';

interface Props {
  /** Null while it loads, and before the reader has come to the search. */
  index: Index | null;
  /** False if the release has nothing to find by name. */
  names: boolean;
  /** The reader came to the search, so the names are wanted. */
  onWanted: () => void;
  onOpen: (story: Story) => void;
  onPlace: (place: LatLon) => void;
  onFound: (place: FoundPlace) => void;
  onState: (state: FoundState) => void;
  onLandmark: (found: FoundLandmark) => void;
  polities: readonly Polity[];
}

/** What a place is, and when. */
function aboutPlace({ kind, period: [from, until], polities: states, role }: FoundPlace, polities: readonly Polity[]): string {
  const what = kind !== 'capital' ? t(`place.${kind}`)
    : t(states.length > 1 ? 'placeOfMore' : 'placeOf', { role: role ?? t('capital'), state: polities[states[0]!]!.name, count: states.length - 1 });
  const year = (date: number) => formatYear(yearOf(date), locale, eraLabels);
  if (from === null) return until === null ? what : `${what}, ${t('placeUntil', { date: year(until) })}`;
  if (until === null) return `${what}, ${t('placeFrom', { date: year(from) })}`;
  return `${what}, ${formatSpan(yearOf(from), yearOf(until), { locale, eraLabels, today: '', circa: String })}`;
}

function about({ group, to, war, written: date, commander, happening }: Entry, polities: readonly Polity[]): string | null {
  switch (group) {
    case 'places': return aboutPlace(to as FoundPlace, polities);
    case 'countries': return null;
    case 'happenings': return happeningDetail(happening!);
    case 'landmarks': {
      const { cityName, landmark } = to as FoundLandmark;
      return landmark ? `${cityName}, ${landmark.built}` : t('cityUpClose');
    }
    case 'states': {
      const { spans } = to as FoundState;
      return formatSpan(spans[0]![0], spans.at(-1)![1], { locale, eraLabels, today: t('warOngoing'), circa: String });
    }
    case 'commanders': return formatSpan(commander!.born, commander!.died, { locale, eraLabels, today: '', circa: String });
    case 'wars': return warYears(war!);
    case 'steps': return `${war!.name}, ${written(date!)}`;
  }
}

export function Search({ index, names, polities, onWanted, onOpen, onPlace, onFound, onState, onLandmark }: Props) {
  const [query, setQuery] = useState('');
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);
  const [invalid, setInvalid] = useState(false);
  const input = useRef<HTMLInputElement>(null);
  const list = useRef<HTMLDivElement>(null);
  const entries = useMemo(() => (index ? entriesOf(index, countryName) : []), [index]);
  const place = useMemo(() => parseCoordinates(query), [query]);
  const found = useMemo(() => (open && !place ? find(entries, query) : []), [entries, query, open, place]);
  const options = useMemo(() => found.flatMap((group) => group.entries), [found]);

  useEffect(() => setActive(-1), [options]);
  useEffect(() => {
    if (active >= 0) list.current?.querySelector(`#search-${active}`)?.scrollIntoView({ block: 'nearest' });
  }, [active]);

  const choose = (entry: Entry) => {
    if (entry.to.kind === 'state') onState(entry.to);
    else if (entry.to.kind === 'landmark') onLandmark(entry.to);
    else if ('at' in entry.to) onFound(entry.to);
    else onOpen(entry.to);
    setQuery('');
    setOpen(false);
    setInvalid(false);
    input.current?.blur();
  };
  const submit = (event: FormEvent) => {
    event.preventDefault();
    const entry = options[Math.max(0, active)];
    if (place) {
      onPlace(place);
      setOpen(false);
    } else if (entry && (active >= 0 || query.trim())) choose(entry);
    else setInvalid(query.trim() !== '' && (index !== null || !names));
  };
  const keys = (event: KeyboardEvent) => {
    if (event.key === 'Escape') setOpen(false);
    if ((event.key !== 'ArrowDown' && event.key !== 'ArrowUp') || options.length === 0) return;
    event.preventDefault();
    setOpen(true);
    const step = event.key === 'ArrowDown' ? 1 : -1;
    // Past either end lies the field itself.
    setActive((now) => ((now + 1 + step + options.length + 1) % (options.length + 1)) - 1);
  };

  let number = 0;
  const shown = open && names && !place;
  return (
    <form
      onSubmit={submit}
      role="search"
      className="search"
      onBlur={(event) => !event.currentTarget.contains(event.relatedTarget) && setOpen(false)}
    >
      <label htmlFor="search">{t('search')}</label>
      <input
        ref={input}
        id="search"
        role="combobox"
        autoComplete="off"
        value={query}
        placeholder={t('searchPlaceholder')}
        aria-expanded={shown}
        aria-controls="search-list"
        aria-autocomplete="list"
        aria-activedescendant={active >= 0 ? `search-${active}` : undefined}
        aria-invalid={invalid}
        aria-describedby={invalid ? 'search-error' : undefined}
        onFocus={() => { onWanted(); setOpen(true); }}
        onClick={() => setOpen(true)}
        onKeyDown={keys}
        onChange={(event) => { setQuery(event.target.value); setOpen(true); setInvalid(false); }}
      />
      {open && place && (
        <button type="submit" className="go">{t('searchPlace', { place: formatCoordinates(place, 2) })}</button>
      )}
      {shown && (
        // Pressing on the list leaves the field in focus, so that the list stays until the click.
        <div ref={list} id="search-list" role="listbox" aria-label={t('found')} className="found" onMouseDown={(event) => event.preventDefault()}>
          {index === null && <p className="hint">{t('searchLoading')}</p>}
          {index !== null && options.length === 0 && <p className="hint">{t('searchNothing')}</p>}
          {found.map(({ group, entries: listed, more }) => (
            <div key={group} role="group" aria-labelledby={`search-${group}`}>
              <h3 id={`search-${group}`}>{t(`found.${group}`)}</h3>
              {listed.map((entry) => {
                const i = number++;
                const note = about(entry, polities);
                return (
                  <div key={i} id={`search-${i}`} role="option" aria-selected={i === active} onClick={() => choose(entry)}>
                    {entry.name}
                    {note && <span className="meta">{note}</span>}
                  </div>
                );
              })}
              {more > 0 && <p className="hint">{t('searchMore', { count: more })}</p>}
            </div>
          ))}
        </div>
      )}
      {invalid && <p id="search-error" className="error">{t('searchInvalid')}</p>}
    </form>
  );
}
