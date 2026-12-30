// Who took part in a happening, over the map: units as blocks or hulls to scale, crowds as figures, and people as a
// figure on the ground with a pin above it. All are drawn again for every frame of the map and every step of the clock.

import type { GlobeMap } from '../gl/map';
import { metresPerPixel, pixelRatio, type Place, projector, type View } from '../gl/view';
import { t } from '../i18n';
import { INKS } from '../wars/looks';
import type { Field } from './field/field';
import { drawFire, drawFlood, drawFloats, reachOf } from './fireAndFloats';
import { goesFar, guesses, lies, type Person, personAt, pointAt, type Standing, turnsOf, type Unit, unitAt, wayOf } from './happenings';
import type { Player } from './player';
import { drawWave } from './wave';
import { drawWork, worksAt } from './works';

type Spot = { x: number; y: number };
type Box = [left: number, top: number, right: number, bottom: number];

/** A unit on the screen. `right` and `ahead` are a metre on the ground to its right and to its front, in pixels. */
interface PlacedUnit {
  unit: Unit;
  standing: Standing;
  spot: Spot;
  right: Spot;
  ahead: Spot;
  /** Half its width and its depth in metres, with the least that can be seen. */
  half: [across: number, along: number];
  ink: string;
}

interface PlacedPerson {
  person: Person;
  spot: Spot;
  pin: Spot;
  ink: string;
  dead: boolean;
  indoors: boolean;
}

/** The least size of a block in pixels, across and along. */
const LEAST = { land: [16, 9], crowd: [12, 12], ship: [6, 18], air: [14, 14], rail: [6, 22], fire: [12, 12], floats: [20, 4], wave: [24, 6], flood: [12, 12] } as const;
const FIGURES = { most: 70, metres: 1.75, least: 9 };
/** A person's own figure is a little larger, to stand out in a crowd. */
const PERSON = 1.4;
const PIN = 11;
/** Where a pin may stand over its person, the best place first: to the side and up, in pixels. Below only where the player's bar or others cover all of these. */
const PINS: readonly (readonly [number, number])[] = [30, 54, 78, 102, -30, -54].flatMap((up) => [0, 25, -25, 50, -50, 75, -75].map((side) => [side, up] as const));
/** How long a unit's trail goes back: this part of the stretch between two moments. */
const TRAIL = 0.45;
/** How many minutes the trail of somebody on foot goes back at most. */
const STEPS = 12;
/** Below so many metres to a pixel, a story in the streets of a city shows only the ways just walked. */
const NEAR = 10;
/** Pixels of line and of gap where a route is only a guess. */
const DASHES = [7, 6];
const SOLID: number[] = [];
const TURN = Math.PI * (3 - Math.sqrt(5));

export class ActorLayer {
  private readonly context: CanvasRenderingContext2D;
  private readonly stops: (() => void)[];
  private readonly units: ReadonlyMap<string, Unit>;
  private readonly ways = new Map<string, ReturnType<typeof wayOf>>();
  private view: View | null = null;
  private people: PlacedPerson[] = [];
  private blocks: PlacedUnit[] = [];
  /** The place that each pin took last, which it keeps while that is free. */
  private readonly pins = new Map<string, number>();
  private frame = 0;
  /** What the player's bar and the camera's buttons cover. The buttons come and go with the city below. */
  private covered: Box[] = [];
  private readonly over: { bar: HTMLElement | null; buttons: HTMLElement | null } = { bar: null, buttons: null };
  private readonly sized: ResizeObserver;

  constructor(
    private readonly canvas: HTMLCanvasElement,
    private readonly map: GlobeMap,
    private readonly player: Player,
    private readonly dark: boolean,
    private chosen: string | null,
    /** The battle's own ground, once it has loaded, for the lines that a story takes from it. */
    private readonly field: Field | null = null,
  ) {
    this.context = canvas.getContext('2d')!;
    this.units = new Map(player.happening.units.map((unit) => [unit.id, unit]));
    this.over.bar = this.find('.player');
    this.sized = new ResizeObserver(() => {
      this.measure();
      this.draw();
    });
    // The bar's place changes with the map's size, and its height with its text.
    for (const element of [this.over.bar, canvas]) if (element) this.sized.observe(element);
    this.stops = [
      map.follow((view) => {
        this.view = view;
        this.draw();
      }),
      player.subscribe(() => {
        // Several changes of one moment are drawn once.
        this.frame ||= requestAnimationFrame(() => {
          this.frame = 0;
          this.follow();
          this.draw();
        });
      }),
    ];
  }

  destroy(): void {
    cancelAnimationFrame(this.frame);
    this.sized.disconnect();
    this.stops.forEach((stop) => stop());
    this.context.clearRect(0, 0, this.canvas.width, this.canvas.height);
  }

  choose(id: string | null): void {
    this.chosen = id;
    this.draw();
  }

  private find(selector: string): HTMLElement | null {
    return this.canvas.parentElement?.querySelector<HTMLElement>(selector) ?? null;
  }

  private measure(): void {
    this.covered = Object.values(this.over).flatMap((one) => (one ? [[one.offsetLeft, one.offsetTop, one.offsetLeft + one.offsetWidth, one.offsetTop + one.offsetHeight]] : []));
  }

  /** The person or the unit at a place of the map that was clicked. */
  hit(place: Place): string | null {
    if (!this.view) return null;
    const at = projector(this.view)({ ...place, altitude: this.view.lift });
    if (!at) return null;
    const near = (spot: Spot, reach: number) => Math.hypot(spot.x - at.x, spot.y - at.y) <= reach;
    const person = this.people.find(({ pin, spot }) => near(pin, PIN + 4) || near(spot, 8));
    if (person) return person.person.id;
    return [...this.blocks].reverse().find(({ spot, right, ahead, half }) => {
      const [dx, dy] = [at.x - spot.x, at.y - spot.y];
      const size = right.x * ahead.y - right.y * ahead.x;
      if (Math.abs(size) < 1e-12) return false;
      const [across, along] = [(dx * ahead.y - dy * ahead.x) / size, (right.x * dy - right.y * dx) / size];
      return Math.abs(across) <= half[0] * 1.15 && Math.abs(along) <= half[1] * 1.15;
    })?.unit.id ?? null;
  }

  /** While the clock runs, whoever is chosen stays in the middle of the map. */
  private follow(): void {
    if (!this.player.playing || this.chosen === null || this.map.flying) return;
    const at = this.whereIs(this.chosen);
    if (at) this.map.setCamera({ ...this.map.view.camera, lon: at[0], lat: at[1] });
  }

  private whereIs(id: string): readonly [number, number] | null {
    const unit = this.units.get(id);
    if (unit) return unitAt(unit, this.player.minute)?.at ?? null;
    const person = this.player.happening.people.find((one) => one.id === id);
    return person ? (personAt(person, this.player.minute, this.units)?.at ?? null) : null;
  }

  private ink(side: string): string {
    const ink = this.player.happening.sides.find(({ id }) => id === side)?.ink ?? 'slate';
    return INKS[ink][this.dark ? 1 : 0];
  }

  private draw(): void {
    const { canvas, context, view } = this;
    if (!view) return;
    const { width, height } = view.viewport;
    const ratio = pixelRatio();
    if (canvas.width !== Math.round(width * ratio) || canvas.height !== Math.round(height * ratio)) {
      canvas.width = Math.round(width * ratio);
      canvas.height = Math.round(height * ratio);
    }
    context.setTransform(ratio, 0, 0, ratio, 0, 0);
    context.clearRect(0, 0, width, height);
    context.lineCap = 'round';
    context.lineJoin = 'round';
    const at = projector(view);
    const spotOf = ([lon, lat]: readonly [number, number]) => at({ lon, lat, altitude: this.map.groundAt({ lon, lat }) });
    const inside = ({ x, y }: Spot, [across, along] = [0, 0]) => x + across > -200 && y + along > -200 && x - across < width + 200 && y - along < height + 200;
    const { happening, minute } = this.player;

    this.blocks = [];
    for (const unit of happening.units) {
      const standing = unitAt(unit, minute);
      const spot = standing && spotOf(standing.at);
      if (!standing || !spot) continue;
      // Of a wide one the middle may lie off the screen while its flames or its men are on it.
      const block = this.placed(unit, standing, spot, at, metresPerPixel(view));
      if (inside(spot, reachOf(block))) this.blocks.push(block);
    }
    // A battle has too many units for their whole ways.
    // Close up between houses, a way through the whole country would hide the one just walked.
    const near = happening.streets === true && metresPerPixel(view) < NEAR;
    const far = new Set(near ? [] : happening.kind === 'voyage' ? happening.units : happening.kind === 'event' ? happening.units.filter((unit) => !lies(unit) && goesFar(unit.track)) : []);
    for (const block of this.blocks) if (happening.ways !== false && !far.has(block.unit) && !lies(block.unit)) this.trail(block, spotOf);
    const works = worksAt(happening, this.field, minute).map(({ work, lines }) => ({ work, lines: lines.map((line) => line.map(spotOf)) }));
    const paper = this.dark ? '#0f151c' : '#fdfdfb';
    for (const { work, lines } of works) drawWork(context, work.kind, lines, this.ink(work.side), paper);
    if (happening.ways !== false) this.voyage(far, spotOf, metresPerPixel(view));
    // What lies on the ground first, and then those further back.
    for (const block of [...this.blocks].sort((a, b) => Number(lies(b.unit)) - Number(lies(a.unit)) || a.spot.y - b.spot.y)) this.unit(block, metresPerPixel(view));
    this.placePeople(spotOf, inside, { width, height });
    this.steps(spotOf);
    // All pins lie over all figures, and whoever the story names first on top.
    for (const one of this.people) this.stand(one, metresPerPixel(view));
    for (const one of [...this.people].reverse()) this.pin(one);
    // From afar a town and its buildings lie on one spot, and the first of them in the list gives the name.
    const places: { name: string; spot: Spot }[] = [];
    for (const { name, at: place } of happening.places) {
      const spot = spotOf(place);
      if (spot && inside(spot) && !places.some((other) => Math.hypot(other.spot.x - spot.x, other.spot.y - spot.y) < 12)) places.push({ name, spot });
    }
    this.names({ width, height }, places, works.map(({ work, lines }) => ({ name: work.measured ? work.name : t('workEstimated', { name: work.name }), spots: lines.flat().filter((spot) => spot !== null) })));
  }

  private placed(unit: Unit, standing: Standing, spot: Spot, at: ReturnType<typeof projector>, perPixel: number): PlacedUnit {
    const [lon, lat] = standing.at;
    const altitude = this.map.groundAt({ lon, lat });
    // A step long enough to be exact on the screen, as metres of the ground.
    const step = Math.max(1, perPixel * 20);
    const towards = (bearing: number): Spot => {
      const [sin, cos] = [Math.sin((bearing * Math.PI) / 180), Math.cos((bearing * Math.PI) / 180)];
      const to = at({ lon: lon + (sin * step) / (111_195 * Math.max(0.05, Math.cos((lat * Math.PI) / 180))), lat: lat + (cos * step) / 111_195, altitude });
      return to ? { x: (to.x - spot.x) / step, y: (to.y - spot.y) / step } : { x: 1 / perPixel, y: 0 };
    };
    const [across, along] = LEAST[unit.looks];
    const half: [number, number] = [Math.max(across * perPixel, standing.width) / 2, Math.max(along * perPixel, standing.depth) / 2];
    return { unit, standing, spot, right: towards(standing.facing + 90), ahead: towards(standing.facing), half, ink: this.ink(standing.side) };
  }

  /** The whole way of each ship or coach: a line behind it, and dots ahead. Hypothetical voyages may be many: one still to come is not shown, and one that is over is pale. */
  private voyage(units: Iterable<Unit>, spotOf: (at: readonly [number, number]) => Spot | null, perPixel: number): void {
    const { context } = this;
    const { minute } = this.player;
    for (const unit of units) {
      if (!this.ways.has(unit.id)) this.ways.set(unit.id, wayOf(unit.track));
      const way = this.ways.get(unit.id)!;
      const now = unitAt(unit, minute);
      const pale = this.player.happening.hypothetical === true && now === null;
      if (pale && way[0]!.m > minute) continue;
      const here = now ? [spotOf(now.at)] : [];
      const behind = way.filter(({ m }) => m <= minute);
      const ahead = way.filter(({ m }) => m > minute).flatMap(({ at, gone }) => (gone ? [spotOf(at), null] : [spotOf(at)]));
      // Stretches that somebody told of, and dashed ones that nobody did.
      const passed: { spots: (Spot | null)[]; dash: number[] }[] = [];
      behind.forEach(({ at, sure, gone }) => {
        const dash = guesses(this.player.happening) && !sure ? DASHES : SOLID;
        const spot = spotOf(at);
        const last = passed.at(-1);
        last?.spots.push(spot);
        if (last?.dash !== dash) passed.push({ spots: [spot], dash });
        if (gone) passed.at(-1)!.spots.push(null);
      });
      passed.at(-1)?.spots.push(...here);
      const [ink, edge] = [this.ink(now?.side ?? unit.side), '#fff'];
      // A light edge, since the deep sea is as dark as the inks.
      for (const [spots, colour, alpha, wide, dash] of [
        [[...here, ...ahead], edge, 0.6, 1.6, [1, 5]] as const,
        ...passed.map(({ spots, dash }) => [spots, edge, 0.75, 4.6, dash] as const), ...passed.map(({ spots, dash }) => [spots, ink, 1, 2.4, dash] as const),
      ]) {
        context.strokeStyle = colour;
        context.globalAlpha = pale ? alpha * 0.4 : alpha;
        context.lineWidth = wide;
        context.setLineDash([...dash]);
        context.beginPath();
        // The line begins again behind the globe's edge, on the other side of the flat map, and where a unit comes back after it was gone.
        let last: Spot | null = null;
        for (const spot of spots) {
          if (spot && last && Math.abs(spot.x - last.x) * perPixel < 1e7) context.lineTo(spot.x, spot.y);
          else if (spot) context.moveTo(spot.x, spot.y);
          last = spot;
        }
        context.stroke();
      }
    }
    context.setLineDash([]);
    context.globalAlpha = 1;
  }

  /** The minute at which the trails begin. */
  private get since(): number {
    const { minute, happening, moment } = this.player;
    const stretch = (happening.moments[moment + 1]?.m ?? happening.until) - happening.moments[moment]!.m;
    return minute - Math.max(stretch * TRAIL, 1);
  }

  /** The way a unit came lately, fading behind it. */
  private trail({ unit, ink }: PlacedUnit, spotOf: (at: readonly [number, number]) => Spot | null): void {
    this.fading(unit.track, Math.max(this.since, unit.track[0]!.m), (minute) => unitAt(unit, minute)?.at, ink, 3.5, unit.track.some(({ way }) => way) ? (this.dark ? '#0f151c' : '#fdfdfb') : null, spotOf);
  }

  /** The way that people came lately where they keep to streets, so that the reader sees which. */
  private steps(spotOf: (at: readonly [number, number]) => Spot | null): void {
    for (const { person, ink, dead } of this.people) {
      if (dead || !person.track.some(({ way }) => way)) continue;
      let since = Math.max(this.since, this.player.minute - STEPS, person.track[0]!.m);
      // While somebody goes with a unit, the unit's trail shows the way. Their own begins where they leave it.
      for (let m = this.player.minute; m > since; m--) if (personAt(person, m, this.units)?.with) since = m;
      this.fading(person.track, since, (minute) => personAt(person, minute, this.units)?.at, ink, 3, this.dark ? '#0f151c' : '#fdfdfb', spotOf);
    }
  }

  private fading(
    track: readonly (Parameters<typeof turnsOf>[0][number] & { sure?: true })[], from: number, placeAt: (minute: number) => readonly [number, number] | undefined, ink: string, wide: number, edge: string | null,
    spotOf: (at: readonly [number, number]) => Spot | null,
  ): void {
    const { minute } = this.player;
    const { context } = this;
    const spots = [from, ...turnsOf(track).filter((m) => m > from && m < minute), minute].map((m) => {
      const place = placeAt(m);
      return place ? spotOf(place) : null;
    });
    // A route that nobody told of is dashed.
    const guessed = [from, ...turnsOf(track).filter((m) => m > from && m < minute)].map((m) => guesses(this.player.happening) && track[pointAt(track, m)]?.sure !== true);
    // Between houses a line needs a light edge to be seen.
    for (const [colour, more, strong] of [...(edge === null ? [] : [[edge, 2.4, 0.75] as const]), [ink, 0, edge === null ? 0.5 : 1] as const]) {
      context.strokeStyle = colour;
      let gone = 0;
      for (let i = 1; i < spots.length; i++) {
        const [a, b] = [spots[i - 1], spots[i]];
        if (!a || !b || Math.hypot(a.x - b.x, a.y - b.y) < 1) continue;
        const part = i / (spots.length - 1);
        context.setLineDash(guessed[i - 1] ? DASHES : []);
        context.lineDashOffset = gone;
        gone += Math.hypot(a.x - b.x, a.y - b.y);
        context.globalAlpha = strong * (0.2 + 0.8 * part);
        context.lineWidth = 1 + (wide - 1) * part + more;
        context.beginPath();
        context.moveTo(a.x, a.y);
        context.lineTo(b.x, b.y);
        context.stroke();
      }
    }
    context.setLineDash([]);
    context.globalAlpha = 1;
  }

  private unit(block: PlacedUnit, perPixel: number): void {
    const { unit, standing: { state }, spot, right, ahead, half, ink } = block;
    if (block.standing.indoors) {
      if (unit.id === this.chosen) this.ring(spot, 14);
      return;
    }
    if (unit.looks === 'crowd') return this.crowd(block, perPixel);
    const { context } = this;
    const [paper, dark] = this.dark ? ['#0f151c', '#e6eaee'] : ['#fdfdfb', '#1c232b'];
    if (unit.looks === 'fire') drawFire(context, block, state !== 'destroyed', perPixel);
    if (unit.looks === 'flood') drawFlood(context, block, state !== 'routed');
    if (unit.looks === 'floats') drawFloats(context, block, state !== 'destroyed', perPixel, ink, paper);
    if (unit.looks === 'wave') drawWave(context, block, state === 'formed' || state === 'moving' ? 1 : 0.45);
    if (lies(unit)) {
      if (unit.id === this.chosen) this.ring(spot, Math.hypot(right.x, right.y) * half[0] + 7);
      return;
    }
    context.save();
    // From here on x runs to the unit's right and y to its back, in units of half its size.
    context.transform(right.x * half[0], right.y * half[0], -ahead.x * half[1], -ahead.y * half[1], spot.x, spot.y);
    const shape = new Path2D(HULLS[unit.looks === 'land' ? 'block' : unit.type === 'balloon' ? 'balloon' : unit.looks === 'air' ? 'plane' : unit.looks === 'rail' ? 'train' : unit.type === 'carrier' ? 'deck' : 'hull']);
    context.globalAlpha = { formed: 1, moving: 1, engaged: 1, routed: 0.55, disabled: 0.55, destroyed: 0.4, captured: 0.45, gone: 0 }[state];
    context.fillStyle = ink;
    if (state === 'routed' && unit.looks === 'land') {
      for (const [x, y, size] of [[-0.6, 0.2, 0.36], [0.1, -0.3, 0.32], [0.66, 0.4, 0.28]] as const) context.fillRect(x - size, y - size, size * 2, size * 2);
    } else if (state !== 'destroyed') context.fill(shape);
    if (unit.looks === 'land' && !['routed', 'destroyed'].includes(state)) {
      const glyph = GLYPHS[unit.type];
      if (glyph) this.line(new Path2D(glyph), paper, 1.2);
    }
    this.line(shape, state === 'destroyed' ? ink : paper, 1, ['destroyed', 'disabled'].includes(state) ? [2, 2] : []);
    if (unit.looks === 'land' && state !== 'routed') this.line(new Path2D('M-1,-1H1'), state === 'destroyed' ? ink : dark, 2);
    if (state === 'captured') this.line(new Path2D('M-1,-1L1,1M1,-1L-1,1'), dark, 1.5);
    context.restore();
    if (state === 'engaged') this.flashes(block);
    if (unit.id === this.chosen) this.ring(spot, Math.max(Math.hypot(right.x, right.y) * half[0], Math.hypot(ahead.x, ahead.y) * half[1]) + 7);
  }

  /** Stroke a path in lines of an even width, whatever the unit's size makes of the shape. */
  private line(path: Path2D, colour: string, width: number, dash: number[] = []): void {
    const { context } = this;
    const turned = new Path2D();
    turned.addPath(path, context.getTransform());
    context.save();
    context.setTransform(1, 0, 0, 1, 0, 0);
    const ratio = pixelRatio();
    context.strokeStyle = colour;
    context.lineWidth = width * ratio;
    context.setLineDash(dash.map((part) => part * ratio));
    context.stroke(turned);
    context.restore();
  }

  /** Flashes that come and go along the front of a unit in a fight, and along both sides of a ship. */
  private flashes({ unit, spot, right, ahead, half }: PlacedUnit): void {
    const { context } = this;
    const tick = Math.floor(performance.now() / 140);
    context.fillStyle = this.dark ? '#ffd27a' : '#e2671b';
    const ship = unit.looks === 'ship';
    const long = ship ? Math.hypot(ahead.x, ahead.y) * half[1] * 2 : Math.hypot(right.x, right.y) * half[0] * 2;
    const many = Math.max(3, Math.min(40, Math.round(long / 6)));
    for (const side of ship ? [-1, 1] : [0]) {
      for (let i = 0; i < many; i++) {
        const lit = ((i * 7919 + tick * 104_729 + (side > 0 ? 31 : 0)) % 13) / 13;
        if (lit > 0.5) continue;
        const [along, out] = [((i + 0.5) / many) * 2 - 1, 1.12];
        const [across, front] = ship ? [side * out * half[0], along * half[1]] : [along * half[0], out * half[1]];
        context.globalAlpha = 0.6 + lit * 0.7;
        context.beginPath();
        context.arc(spot.x + right.x * across + ahead.x * front, spot.y + right.y * across + ahead.y * front, 1.6, 0, Math.PI * 2);
        context.fill();
      }
    }
    context.globalAlpha = 1;
  }

  /** People as small figures, spread over their ground. */
  private crowd({ unit, standing: { state, moving, width, depth }, spot, right, ahead, half, ink }: PlacedUnit, perPixel: number): void {
    const many = Math.min(FIGURES.most, unit.strength ?? FIGURES.most, Math.max(12, Math.round((width * depth) / 9)));
    const tall = Math.max(FIGURES.least, FIGURES.metres / perPixel);
    const [spread, stir] = state === 'routed' ? [1.35, 0.13] : state === 'engaged' ? [0.92, 0.09] : moving ? [1, 0.05] : [1, 0.015];
    const now = performance.now() / 1000;
    const figures = Array.from({ length: many }, (_, i) => {
      // Seeds of a sunflower lie evenly, and a shift of each keeps them from looking planted.
      const [out, turn] = [Math.sqrt((i + 0.5) / many) * spread, i * TURN];
      const pace = this.player.playing ? now * (state === 'engaged' ? 5 : 2.2) : 0;
      const across = (Math.cos(turn) * out + Math.sin(i * 12.99 + pace) * stir + Math.sin(i * 78.2) * 0.05) * half[0];
      const along = (Math.sin(turn) * out + Math.cos(i * 4.14 + pace) * stir + Math.cos(i * 37.7) * 0.05) * half[1];
      return { x: spot.x + right.x * across + ahead.x * along, y: spot.y + right.y * across + ahead.y * along };
    }).sort((a, b) => a.y - b.y);
    this.context.globalAlpha = state === 'routed' ? 0.75 : 1;
    for (const at of figures) this.figure(at, tall, ink);
    this.context.globalAlpha = 1;
    if (unit.id === this.chosen) this.ring(spot, Math.hypot(right.x, right.y) * half[0] + 8);
  }

  /** A person seen from the side, with the feet on a spot. */
  private figure({ x, y }: Spot, tall: number, ink: string, lying = false): void {
    const { context } = this;
    context.fillStyle = ink;
    context.strokeStyle = this.dark ? 'rgb(10 14 19 / 85%)' : 'rgb(255 255 255 / 90%)';
    context.lineWidth = Math.max(0.8, tall * 0.09);
    context.save();
    context.translate(x, y);
    if (lying) context.rotate(Math.PI / 2);
    context.beginPath();
    context.moveTo(-tall * 0.2, 0);
    context.quadraticCurveTo(-tall * 0.24, -tall * 0.72, 0, -tall * 0.74);
    context.quadraticCurveTo(tall * 0.24, -tall * 0.72, tall * 0.2, 0);
    context.closePath();
    context.stroke();
    context.fill();
    context.beginPath();
    context.arc(0, -tall * 0.87, tall * 0.15, 0, Math.PI * 2);
    context.stroke();
    context.fill();
    context.restore();
  }

  private ring({ x, y }: Spot, radius: number): void {
    const { context } = this;
    context.strokeStyle = this.dark ? '#ffd27a' : '#1f6feb';
    context.lineWidth = 2.5;
    context.beginPath();
    context.arc(x, y, radius, 0, Math.PI * 2);
    context.stroke();
  }

  private placePeople(spotOf: (at: readonly [number, number]) => Spot | null, inside: (spot: Spot) => boolean, { width, height }: View['viewport']): void {
    const { happening, minute } = this.player;
    const riding = new Map<string, number>();
    const found: Omit<PlacedPerson, 'pin'>[] = [];
    for (const person of happening.people) {
      const standing = personAt(person, minute, this.units);
      if (!standing) continue;
      let spot = spotOf(standing.at);
      if (!spot || !inside(spot)) continue;
      const block = standing.with === null ? undefined : this.blocks.find(({ unit }) => unit.id === standing.with);
      if (block) {
        // Those with one unit stand side by side in its middle.
        const place = riding.get(block.unit.id) ?? 0;
        riding.set(block.unit.id, place + 1);
        const [across, along] = [Math.cos(place * TURN) * Math.sqrt(place / 9) * 0.8 * block.half[0], Math.sin(place * TURN) * Math.sqrt(place / 9) * 0.8 * block.half[1]];
        spot = { x: spot.x + block.right.x * across + block.ahead.x * along, y: spot.y + block.right.y * across + block.ahead.y * along };
      }
      found.push({ person, spot, ink: this.ink(person.side), dead: standing.fate?.kind === 'killed', indoors: standing.indoors });
    }
    const taken: Spot[] = [];
    const buttons = this.find('.camera-buttons');
    if (buttons !== this.over.buttons) {
      this.over.buttons = buttons;
      this.measure();
    }
    const clear = ({ x, y }: Spot) => this.covered.every(([left, top, right, bottom]) => x < left - PIN || x > right + PIN || y < top - PIN || y > bottom + PIN);
    const free = (pin: Spot) => clear(pin) && taken.every((other) => Math.hypot(other.x - pin.x, other.y - pin.y) > PIN * 2 + 2) && pin.x > PIN && pin.x < width - PIN && pin.y > PIN && pin.y < height - PIN;
    this.people = found.map((one) => {
      const pinAt = (i: number): Spot => ({ x: one.spot.x + PINS[i]![0], y: one.spot.y - PINS[i]![1] });
      const kept = this.pins.get(one.person.id) ?? 0;
      const first = PINS.findIndex((_, i) => free(pinAt(i)));
      // A pin moves only when its place is taken, or when the best one has come free.
      const place = first === 0 || !free(pinAt(kept)) ? Math.max(0, first) : kept;
      this.pins.set(one.person.id, place);
      const pin = pinAt(place);
      taken.push(pin);
      return { ...one, pin };
    });
  }

  private stand({ spot, pin, ink, dead, indoors }: PlacedPerson, perPixel: number): void {
    const { context } = this;
    const paper = this.dark ? '#0f151c' : '#fdfdfb';
    const tall = Math.max(FIGURES.least * PERSON, (FIGURES.metres * PERSON) / perPixel);
    for (const [colour, width] of [[paper, 3.5], [ink, 1.5]] as const) {
      context.strokeStyle = colour;
      context.lineWidth = width;
      context.beginPath();
      context.moveTo(spot.x, spot.y - tall * (dead ? 0.1 : 0.9));
      context.lineTo(pin.x, pin.y + (pin.y < spot.y ? PIN : -PIN));
      context.stroke();
    }
    // On the roof of the house a figure would seem to stand outside.
    if (!indoors) this.figure(spot, tall, ink, dead);
  }

  private pin({ person, pin, ink, dead }: PlacedPerson): void {
    const { context } = this;
    const paper = this.dark ? '#0f151c' : '#fdfdfb';
    context.fillStyle = dead ? paper : ink;
    context.strokeStyle = dead ? ink : paper;
    context.lineWidth = 2;
    context.beginPath();
    context.arc(pin.x, pin.y, PIN, 0, Math.PI * 2);
    context.fill();
    context.stroke();
    context.fillStyle = dead ? ink : paper;
    context.font = '700 10px system-ui, sans-serif';
    context.textAlign = 'center';
    context.textBaseline = 'middle';
    context.fillText(initials(person.name), pin.x, pin.y + 0.5);
    if (dead) {
      context.beginPath();
      context.moveTo(pin.x - PIN * 0.7, pin.y + PIN * 0.7);
      context.lineTo(pin.x + PIN * 0.7, pin.y - PIN * 0.7);
      context.strokeStyle = ink;
      context.lineWidth = 1.5;
      context.stroke();
    }
    if (person.id === this.chosen) this.ring(pin, PIN + 4);
  }

  /** Names beside the pins and the units, and of the story's own places, where there is room: the chosen one first. */
  private names({ width, height }: View['viewport'], places: readonly { name: string; spot: Spot }[], works: readonly { name: string; spots: Spot[] }[]): void {
    const { context } = this;
    const taken: Box[] = [...this.covered, ...this.people.map(({ pin }): Box => [pin.x - PIN, pin.y - PIN, pin.x + PIN, pin.y + PIN])];
    context.textBaseline = 'middle';
    context.textAlign = 'left';
    const [paper, ink] = this.dark ? ['rgb(15 21 28 / 88%)', '#e6eaee'] : ['rgb(255 255 255 / 90%)', '#1c232b'];
    const put = (text: string, font: string, placesOf: (long: number) => readonly Spot[]) => {
      context.font = font;
      const long = context.measureText(text).width;
      for (const { x: left, y } of placesOf(long)) {
        const box: Box = [left - 4, y - 9, left + long + 4, y + 9];
        if (box[0] < 0 || box[2] > width || box[1] < 0 || box[3] > height) continue;
        if (taken.some((other) => box[2] > other[0] && box[0] < other[2] && box[3] > other[1] && box[1] < other[3])) continue;
        taken.push(box);
        // On a plate of its own a name can be read over the names of the city.
        context.fillStyle = paper;
        context.beginPath();
        context.roundRect(box[0], box[1], long + 8, 18, 4);
        context.fill();
        context.fillStyle = ink;
        context.fillText(text, left, y + 0.5);
        return;
      }
    };
    const first = [...this.people].sort((a, b) => Number(b.person.id === this.chosen) - Number(a.person.id === this.chosen));
    for (const { person, pin, indoors } of first) {
      put(named(person.name, indoors), '600 12px system-ui, sans-serif', (long) => [
        { x: pin.x + PIN + 6, y: pin.y }, { x: pin.x - PIN - 6 - long, y: pin.y }, { x: pin.x - long / 2, y: pin.y - PIN - 11 }, { x: pin.x - long / 2, y: pin.y + PIN + 11 },
      ]);
    }
    for (const { unit, standing, spot, right, ahead, half } of this.blocks) {
      if (unit.named === false || standing.state === 'destroyed') continue;
      const reach = Math.max(Math.abs(right.x) * half[0], Math.abs(ahead.x) * half[1]) + 6;
      const under = Math.max(Math.abs(right.y) * half[0], Math.abs(ahead.y) * half[1]) + 12;
      const text = named(unit.short !== undefined && this.blocks.length > 12 ? unit.short : unit.name, standing.indoors);
      put(text, '500 11px system-ui, sans-serif', (long) => [{ x: spot.x + reach, y: spot.y }, { x: spot.x - reach - long, y: spot.y }, { x: spot.x - long / 2, y: spot.y + under }]);
    }
    for (const { name, spots } of works) {
      const seen = spots.filter(({ x, y }) => x > 0 && y > 0 && x < width && y < height);
      put(name, '600 11px system-ui, sans-serif', (long) => [0.5, 0.25, 0.75, 0.1, 0.9].map((part) => seen[Math.floor(seen.length * part)]).filter((spot) => spot !== undefined)
        .flatMap(({ x, y }) => [{ x: x + 12, y }, { x: x - 12 - long, y }, { x: x - long / 2, y: y - 18 }, { x: x - long / 2, y: y + 18 }]));
    }
    for (const { name, spot } of places) put(name, 'italic 500 11px system-ui, sans-serif', (long) => [{ x: spot.x - long / 2, y: spot.y + 12 }, { x: spot.x - long / 2, y: spot.y - 12 }]);
  }
}

const named = (name: string, indoors: boolean) => (indoors ? t('actorIndoors', { name }) : name);

/** The first and the last capital of a name, as those of d'Erlon and of Horatio, Viscount Nelson. */
const initials = (name: string) => name.split(/\s+/).map((word) => word.match(/\p{Lu}/u)?.[0]).filter((letter) => letter !== undefined).filter((_, i, all) => i === 0 || i === all.length - 1).join('');

/** Shapes in a box from -1 to 1, with the front at the top. */
const HULLS = {
  block: 'M-1,-1H1V1H-1Z',
  hull: 'M0,-1Q1,-0.3 1,1H-1Q-1,-0.3 0,-1Z',
  deck: 'M-1,1V-0.75L-0.5,-1H0.5L1,-0.75V1Z',
  /** From above, with the lines of its net. */
  balloon: 'M0,-1A1,1 0 0 1 0,1A1,1 0 0 1 0,-1ZM0,-1Q0.8,0 0,1M0,-1Q-0.8,0 0,1M-1,0H1',
  plane: 'M0,-1L0.15,-0.2L1,0.1L0.15,0.15L0.12,0.7L0.4,1H-0.4L-0.12,0.7L-0.15,0.15L-1,0.1L-0.15,-0.2Z',
  /** An engine and its carriages. */
  train: 'M-1,1V-0.75Q-1,-1 0,-1Q1,-1 1,-0.75V1ZM-1,-0.4H1M-1,0.07H1M-1,0.53H1',
} as const;

/** The mark on a block for its type, as on military maps. */
const GLYPHS: Record<string, string> = {
  infantry: 'M-0.8,-0.75L0.8,0.75M0.8,-0.75L-0.8,0.75',
  pike: 'M-0.8,-0.75L0.8,0.75M0.8,-0.75L-0.8,0.75',
  musketeers: 'M-0.8,-0.75L0.8,0.75M0.8,-0.75L-0.8,0.75',
  airborne: 'M-0.8,-0.75L0.8,0.75M0.8,-0.75L-0.8,0.75M-0.4,0.75Q-0.2,0.4 0,0.75Q0.2,0.4 0.4,0.75',
  cavalry: 'M-0.8,0.75L0.8,-0.75',
  dragoons: 'M-0.8,-0.75L0.8,0.75M0.8,-0.75L-0.8,0.75M0,-0.75V0.75',
  artillery: 'M-0.12,0A0.12,0.25 0 1 0 0.12,0A0.12,0.25 0 1 0 -0.12,0',
  baggage: 'M-0.8,0H0.8',
  engineers: 'M-0.7,0.7V-0.6H0.7V0.7M0,-0.6V0.7',
  armour: 'M-0.6,0A0.6,0.55 0 1 0 0.6,0A0.6,0.55 0 1 0 -0.6,0',
  headquarters: 'M-0.8,-0.75V0.75',
};
