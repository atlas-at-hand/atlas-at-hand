import { expect, it, vi } from 'vitest';
import { around, busy, during, goesFar, type Happening, laterOf, latestNotes, type Person, personAt, routeAt, routes, snowAt, turnsOf, type Unit, unitAt, wayOf } from './happenings';
import { courseOf, minuteAt, Player, secondAt } from './player';
import { dateOf, formatDay, formatTime } from './time';

const unit: Unit = {
  id: 'guard', side: 'one', name: 'Guard', type: 'infantry', looks: 'land', size: [100, 40],
  track: [{ m: 10, at: [10, 50] }, { m: 20, at: [10.01, 50], width: 200, note: 'Halt.' }, { m: 30, at: [10.01, 50], side: 'two', facing: 10 }, { m: 40, at: [10.01, 50], state: 'gone' }],
};
const units = new Map([[unit.id, unit]]);
const person: Person = {
  id: 'ann', side: 'one', name: 'Ann',
  track: [{ m: 0, at: [10, 50] }, { m: 10, with: 'guard' }, { m: 25, with: 'guard' }, { m: 60, at: [10.02, 50] }],
  events: [{ m: 22, kind: 'wounded', text: 'Hurt.' }, { m: 70, kind: 'leaves', text: 'Goes.' }],
};
const view = { at: [10, 50] as [number, number], size: [2, 1] as [number, number] };
const happening = {
  id: 'x', name: 'X', kind: 'event', summary: '', years: [-43, -43], at: [10, 50], checked: false, day: 1705426, from: 0, until: 5000, clock: true, view,
  sides: [], units: [unit], people: [person], places: [], notes: [], sources: [],
  moments: [0, 60, 4000].map((m) => ({ m, title: '', view, body: [''] })),
} satisfies Happening;

it('moves a unit between the points of its track', () => {
  expect(unitAt(unit, 5)).toBeNull();
  const halfway = unitAt(unit, 15)!;
  expect(halfway.at[0]).toBeCloseTo(10.005);
  expect(halfway).toMatchObject({ width: 150, moving: true, side: 'one' });
  expect(halfway.facing).toBeCloseTo(90, 1);
  expect(unitAt(unit, 35)).toMatchObject({ facing: 10, side: 'two', note: 'Halt.', moving: false });
  expect(unitAt(unit, 40)).toBeNull();
});

it('crosses the date line the short way', () => {
  const ship = { ...unit, track: [{ m: 0, at: [179, 0] as [number, number] }, { m: 10, at: [-179, 0] as [number, number] }] };
  expect(Math.abs(unitAt(ship, 5)!.at[0])).toBeCloseTo(180);
});

it('leaves the dead where they fell or on their ship, and for a week', () => {
  const killed: Person = { ...person, track: [{ m: 10, with: 'guard' }], events: [{ m: 15, kind: 'killed', text: 'Falls.' }] };
  const aboard = new Map([[unit.id, { ...unit, looks: 'ship' as const }]]);
  expect(personAt(killed, 19, units)!.at[0]).toBeCloseTo(10.005);
  expect(personAt(killed, 19, aboard)!.at[0]).toBeCloseTo(10.009);
  expect(personAt(killed, 15 + 6 * 1440, units)).toMatchObject({ with: null, fate: { kind: 'killed' } });
  expect(personAt(killed, 16 + 7 * 1440, units)).toBeNull();
});

it('takes people along with their unit, and off the map when they leave', () => {
  expect(personAt(person, 0, units)).toMatchObject({ at: [10, 50], fate: null });
  expect(personAt(person, 15, units)).toMatchObject({ with: 'guard' });
  expect(personAt(person, 15, units)!.at[0]).toBeCloseTo(10.005);
  expect(personAt(person, 23, units)!.fate!.kind).toBe('wounded');
  expect(personAt(person, 65, units)!.at).toEqual([10.02, 50]);
  expect(personAt(person, 70, units)).toBeNull();
});

it('knows who is indoors, until they set out', () => {
  const inside: Unit = { ...unit, track: [{ m: 0, at: [10, 50], indoors: true }, { m: 10, at: [10, 50] }, { m: 20, at: [10.01, 50] }] };
  expect([5, 15].map((minute) => unitAt(inside, minute)!.indoors)).toEqual([true, false]);
  const bea: Person = { id: 'bea', side: 'one', name: 'Bea', events: [], track: [{ m: 0, at: [10, 50], indoors: true }, { m: 10, at: [10, 50] }, { m: 20, at: [10.01, 50] }] };
  expect([5, 15].map((minute) => personAt(bea, minute, units)!.indoors)).toEqual([true, false]);
});

it('tells what the tracks said lately, in its order', () => {
  expect(latestNotes(happening, 25, 0).map(({ who, text }) => `${who}: ${text}`)).toEqual(['Guard: Halt.', 'Ann: Hurt.']);
  const silent: Person = { ...person, events: [{ m: 22, kind: 'leaves' }] };
  expect(latestNotes({ units: [], people: [silent] }, 25, 0)).toEqual([]);
});

it('keeps what became of a person until the story has told the last of them', () => {
  const ann: Person = { ...person, later: 'She lives to be old.' };
  expect([laterOf(ann, 69), laterOf(ann, 70), laterOf(person, 70)]).toEqual([null, 'She lives to be old.', null]);
});

it('gives every stretch between two moments time, however long it lasts', () => {
  const course = courseOf(happening);
  const ends = [0, 60, 4000, 5000].map((minute) => secondAt(course, minute));
  const long = ends.slice(1).map((second, i) => second - ends[i]!);
  expect(Math.min(...long)).toBeGreaterThan(11.99);
  expect(Math.max(...long)).toBeLessThan(26.01);
  for (const minute of [0, 30, 60, 2000, 5000]) expect(minuteAt(course, secondAt(course, minute))).toBeCloseTo(minute);
});

it('hurries through the hours in which nobody moves', () => {
  // The guard goes from minute 10 to 20, and the other fifty of the hour are still.
  expect(busy(happening)).toEqual([[10, 20]]);
  const course = courseOf(happening);
  const [start, end, hour] = [10, 20, 60].map((minute) => secondAt(course, minute));
  expect((end! - start!) / hour!).toBeCloseTo(0.8);
  // Whoever has left the map does not move, and a fight counts though nobody goes anywhere.
  const gone: Person = { ...person, track: [{ m: 0, at: [10, 50] }, { m: 50, at: [10.02, 50] }], events: [{ m: 0, kind: 'leaves' }] };
  const fight: Unit = { ...unit, track: [{ m: 30, at: [10, 50], state: 'engaged' }, { m: 40, at: [10, 50] }] };
  expect(busy({ units: [fight], people: [gone] })).toEqual([[30, 40]]);
});

it('gives an event time to read its notes', () => {
  const told = { ...happening, people: [{ ...person, events: Array.from({ length: 10 }, (_, i) => ({ m: 30 + i, kind: 'action' as const, text: 'So.' })) }] };
  expect(secondAt(courseOf(told), 60)).toBeCloseTo(22);
  expect(secondAt(courseOf({ ...told, kind: 'battle' }), 60)).toBeCloseTo(12);
});

it('knows who is on the map during a moment', () => {
  const visitor: Person = { ...person, track: [{ m: 10, at: [10, 50] }, { m: 20, at: [10, 50] }, { m: 60, at: [10, 50] }], events: [{ m: 20, kind: 'leaves' }] };
  expect(around(visitor, units, 0, 10)).toBe(false);
  expect(around(visitor, units, 0, 15)).toBe(true);
  expect(around(visitor, units, 25, 60)).toBe(false);
  expect(around(visitor, units, 25, 61)).toBe(true);
});

it('tells the routes that somebody told of from those that are guessed', () => {
  const track = [{ m: 0, at: [10, 50] as [number, number] }, { m: 10, at: [10.01, 50] as [number, number], sure: true as const }, { m: 20, at: [10.02, 50] as [number, number] }, { m: 30, at: [10.02, 50] as [number, number] }];
  const walker: Person = { ...person, track, events: [] };
  expect([5, 15, 25].map((minute) => routeAt(walker, minute))).toEqual([false, true, null]);
  expect(routes({ units: [], people: [walker] }, 0, 10)).toEqual({ guessed: [walker.name], told: [] });
  expect(routes({ units: [], people: [walker] }, 5, 25)).toEqual({ guessed: [walker.name], told: [walker.name] });
  expect(routes({ units: [], people: [{ ...walker, events: [{ m: 0, kind: 'leaves' }] }] }, 0, 10)).toEqual({ guessed: [], told: [] });
  // A fire and a flood spread, but take no route.
  expect(routes({ units: [unit, { ...unit, name: 'Fire', looks: 'fire' }, { ...unit, name: 'Flood', looks: 'flood' }], people: [] }, 0, 20).guessed).toEqual([unit.name]);
});

it('follows the corners of a way at an even pace', () => {
  // North for a hundredth of a degree and then east: at this latitude twice as far north as east.
  const track = [{ m: 0, at: [10, 60] as [number, number], way: [[10, 60.01]] as [number, number][] }, { m: 30, at: [10.01, 60.01] as [number, number] }];
  const walker: Person = { ...person, track, events: [] };
  expect(turnsOf(track).map(Math.round)).toEqual([0, 20, 30]);
  expect(personAt(walker, 10, units)!.at[0]).toBe(10);
  expect(personAt(walker, 10, units)!.at[1]).toBeCloseTo(60.005, 4);
  expect(personAt(walker, 25, units)!.at[0]).toBeCloseTo(10.005, 4);
  expect(personAt(walker, 25, units)!.at[1]).toBeCloseTo(60.01);
  expect(personAt(walker, 30, units)!.at).toEqual([10.01, 60.01]);
  const crowd = { ...unit, track };
  expect(unitAt(crowd, 10)!.facing).toBeCloseTo(0);
  expect(unitAt(crowd, 25)!.facing).toBeCloseTo(90, 1);
});

it('plays to the end, and begins anew from there', () => {
  let frame: FrameRequestCallback = () => {};
  vi.stubGlobal('requestAnimationFrame', (callback: FrameRequestCallback) => ((frame = callback), 1));
  vi.stubGlobal('cancelAnimationFrame', () => {});
  const player = new Player(happening, 1);
  expect([player.minute, player.moment]).toEqual([60, 1]);
  const now = performance.now();
  player.play();
  frame(now + 100);
  expect(player.minute).toBeGreaterThan(60);
  player.seek(player.length - 0.01);
  frame(now + 300);
  expect([player.playing, player.minute, player.moment]).toEqual([false, 5000, 2]);
  player.play();
  expect([player.playing, player.moment]).toEqual([true, 0]);
  player.pause();
  vi.unstubAllGlobals();
});

it('writes days as the calendar of their time had them', () => {
  expect([2110701, 2299160, 2299161, 1705426, 2451545].map((day) => Object.values(dateOf(day)))).toEqual([[1066, 10, 14], [1582, 10, 4], [1582, 10, 15], [-43, 3, 15], [2000, 1, 1]]);
  expect(formatDay({ year: -43, month: 3, day: 15 })).toBe('15 March 44 BCE');
  expect(formatDay({ year: 1066, month: 10, day: 14 })).toBe('14 October 1066');
  expect(formatTime(happening, 700)).toBe('15 March 44 BCE, 11:40');
  expect(formatTime({ ...happening, clock: false }, 1500)).toBe('16 March 44 BCE');
  expect(formatTime({ ...happening, clock: false, days: false }, 1500)).toBe('c. 44 BCE');
});

it('draws a voyage in short steps, also over the date line', () => {
  const way = wayOf([{ m: 0, at: [178, 0] }, { m: 100, at: [-178, 0] }]);
  expect(way.map(({ m, at }) => [m, at[0]])).toEqual([[0, 178], [50, -180], [100, -178]]);
});

it('draws a journey round the corners of its ways, and knows who told of them', () => {
  const way = wayOf([{ m: 0, at: [0, 0], way: [[0, 0.01]], sure: true }, { m: 20, at: [0.01, 0.01] }, { m: 30, at: [0.02, 0.01] }]);
  expect(way.map(({ m, at, sure }) => [Math.round(m), at.map((part) => Number(part.toFixed(6))), sure])).toEqual([[0, [0, 0], true], [10, [0, 0.01], true], [20, [0.01, 0.01], undefined], [30, [0.02, 0.01], undefined]]);
});

it('draws no way to where a unit comes back after it was gone', () => {
  const way = wayOf([{ m: 0, at: [0, 0] }, { m: 10, at: [1, 0], state: 'gone' }, { m: 90, at: [30, 0] }, { m: 100, at: [31, 0] }]);
  expect(way.map(({ m, gone }) => [m, gone])).toEqual([[0, undefined], [10, true], [90, undefined], [100, undefined]]);
});

it('tells a journey from a walk through a town', () => {
  expect(goesFar([{ at: [2.33, 48.86] }, { at: [5.03, 49.23] }, { at: [2.33, 48.86] }])).toBe(true);
  expect(goesFar([{ at: [-0.09, 51.5] }, { at: [-0.12, 51.52] }])).toBe(false);
});

it('lets snow lie for a span of time', () => {
  const [first, second] = [{ at: [10, 50], radius: 20, basis: '', until: 100 }, { at: [10, 50], radius: 20, basis: '', from: 300, until: 400 }] as const;
  const snow = [first, second].map((one) => ({ ...one, at: [10, 50] as [number, number] }));
  expect([0, 200, 350, 500].map((minute) => snowAt({ snow }, minute))).toEqual([snow[0], null, snow[1], null]);
  expect(snowAt({}, 0)).toBeNull();
  expect([during(second, 0, 300), during(second, 0, 301), during(first, 100, 200)]).toEqual([false, true, false]);
});
