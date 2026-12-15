// The places the search knows: the capitals of all times, and the names of regions and waters on the map.

import type { Capital, Label, NameFile } from '../names/names';
import type { Period } from '../regions/timeline';

/** Well-known names of places that the map calls something else. */
export const OTHER_PLACE_NAMES: Record<string, string> = {
  Ankara: 'Angora', Astana: 'Nur-Sultan', Beijing: 'Peking', Bishkek: 'Frunze', Bratislava: 'Pressburg Pozsony',
  Calcutta: 'Kolkata', 'Chang’an': 'Xi’an', Cirta: 'Constantine', Constantinople: 'Istanbul Byzantium', Cusco: 'Cuzco',
  Dhaka: 'Dacca', Dubrovnik: 'Ragusa', Dushanbe: 'Stalinabad', Ecbatana: 'Hamadan', Edessa: 'Urfa', Edirne: 'Adrianople',
  Halab: 'Aleppo', Isfahan: 'Esfahan', Kyiv: 'Kiev', Ljubljana: 'Laibach', Nanjing: 'Nanking', Nicaea: 'Iznik',
  Nimrud: 'Kalhu Calah', Pataliputra: 'Patna', Podgorica: 'Titograd', Rajgir: 'Rajagriha', Rangoon: 'Yangon',
  'Saint Petersburg': 'St Leningrad', Tallinn: 'Reval', Tokyo: 'Edo',
};

export interface FoundPlace {
  kind: 'capital' | Label['kind'] | 'pass' | 'ford';
  name: string;
  at: [lon: number, lat: number];
  /** When the map shows the name. Open for a capital, whose times the panel tells at each date. */
  period: Period;
  /** For a capital, the numbers of the states it was the capital of, the latest first. */
  polities: number[];
  /** What it was to the latest of them, where "capital" would be wrong. */
  role?: string;
  /** How far in the map has to be to show the name (names/names.ts). */
  zoom: number;
}

/** Degrees within which capitals of one name are one place: sources differ in where a town's middle is. */
const ONE_PLACE = 0.3;

export function placesOf({ capitals, changes, labels }: NameFile): FoundPlace[] {
  const held = new Map<number, Period>();
  for (const { date, added, removed } of changes) {
    for (const i of removed) held.get(i)![1] = date;
    // Back after a time without: the period goes on.
    for (const i of added) held.set(i, [held.get(i)?.[0] ?? date, null]);
  }
  const seats = [...held].map(([i, period]) => ({ ...capitals[i]!, period }));
  const last = ({ period }: { period: Period }) => period[1] ?? Infinity;
  // The latest first, so that it decides the place and the role.
  seats.sort((a, b) => last(b) - last(a) || b.period[0]! - a.period[0]!);
  const byName = new Map<string, FoundPlace[]>();
  const close = ([lon, lat]: Capital['at'], { at }: FoundPlace) => Math.abs(at[0] - lon) < ONE_PLACE && Math.abs(at[1] - lat) < ONE_PLACE;
  for (const { name, at, polity, role } of seats) {
    const same = byName.get(name) ?? [];
    byName.set(name, same);
    const known = same.find((place) => close(at, place));
    if (known) {
      if (!known.polities.includes(polity)) known.polities.push(polity);
    } else same.push({ kind: 'capital', name, at, period: [null, null], polities: [polity], role, zoom: CAPITAL_ZOOM });
  }
  // An ocean has its name in several places, and the first is the one for the whole globe.
  const named = new Map<string, FoundPlace>();
  for (const { text, at, kind, symbol, period, zoom } of labels) {
    if (!named.has(text)) named.set(text, { kind: symbol ?? kind, name: text, at, period, polities: [], zoom });
  }
  return [...[...byName.values()].flat(), ...named.values()].sort((a, b) => a.name.localeCompare(b.name));
}

/** Close enough for a town among its neighbours. */
const CAPITAL_ZOOM = 1.6;
