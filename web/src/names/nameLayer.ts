// The names over the map: states, peoples, regions, seas and capitals. They follow the map
// in every frame, and once it has come to rest they are chosen and placed again.

import { cityUnder } from '../city/cities';
import { eyeOver, toPlane } from '../city/eye';
import type { CityName } from '../city/names';
import type { GlobeMap } from '../gl/map';
import { basis, EARTH_RADIUS_M, focal, metresPerPixel, pixelRatio, type Place, projector, unproject, type View } from '../gl/view';
import type { Mark } from '../regions/peoples';
import { isEarly, unwrap } from '../regions/peoples';
import type { Regions } from '../regions/regions';
import { type Polity, polityName } from '../regions/timeline';
import type { Rooms } from '../regions/worker';
import { besides, type Box, boxAt, capitalBudget, Space } from './arrange';
import { CAPITAL_LOOK, IMAGE_MARGIN, labelLook, landmarkLook, linesOf, type Look, measureName, type NameImage, onDarkGround, paintName, peopleLook, stateLook, SYMBOL_EDGE } from './nameImage';
import { type Capital, type Label, zoomOf } from './names';

export interface NameScene {
  regions: Regions;
  polities: Polity[];
  /** Who holds each area, or null when the states are off and have no names. */
  owners: Int16Array | null;
  /** The date that decides what a state is called. */
  date: number;
  /** Polities whose capitals come first. */
  focus: ReadonlySet<number> | null;
  /** Null when that layer is off. */
  peoples: Mark[] | null;
  labels: Label[];
  capitals: Capital[];
  /** Over the landscape, which is dark, or in dark mode. */
  onDark: boolean;
}

interface Shown {
  text: string;
  at: Place;
  /** Towards the place from the middle of the Earth, for how near the horizon it is. */
  out: readonly [number, number, number];
  image: NameImage;
  /** From the place to the middle of the name. */
  x: number;
  y: number;
  /** Shown while the map covers at most this many metres a pixel. */
  furthest: number;
  capital?: boolean;
  /** A landmark of a city, by its id. */
  landmark?: string;
  /** In a city nothing lies behind the horizon that its place on the screen does not tell. */
  close?: boolean;
}

/** The map has come to rest after this many milliseconds without a move. */
const REST = 140;
/** Dates that follow each other faster than this, in milliseconds, belong to one run of the slider. */
const RUNNING = 250;
/** Pictures of names kept, since the same ones come back after a move or a step. The least recently shown go first. */
const KEPT = 250;
/** Measured names kept. They are small, but far out each placement measures thousands. */
const MEASURED = 5000;
/** How far in front of the horizon a name must lie, of the way to the middle of the globe. */
const HORIZON = 0.12;
/** Capitals this many pixels from a click take it. */
const REACH = 12;

/** In a city, one name for this many square pixels at most. */
const CITY_ROOM = 24_000;

/** How many times wider than its room the name of an early people may be. */
const OVER = 2.5;

const NOTHING: Rooms = { states: [], peoples: [] };

export class NameLayer {
  private readonly context: CanvasRenderingContext2D;
  private readonly stop: () => void;
  /** Names measured, by look and text. Only those shown have pictures. */
  private readonly images = new Map<string, NameImage>();
  /** The names with pictures, and when each was last shown. */
  private readonly painted = new Map<NameImage, number>();
  private puts = 0;
  private scene: NameScene | null = null;
  /** The names of the city under the camera, which take the place of the others. */
  private city: readonly CityName[] | null = null;
  private view: View | null = null;
  private shown: Shown[] = [];
  private dirty = true;
  private rest = 0;
  /** When the date last changed. */
  private changed = -Infinity;
  private asking = false;
  private again = false;
  private stopped = false;

  constructor(private readonly canvas: HTMLCanvasElement, map: GlobeMap) {
    this.context = canvas.getContext('2d')!;
    this.stop = map.follow((view) => this.follow(view));
  }

  destroy(): void {
    this.stopped = true;
    window.clearTimeout(this.rest);
    this.stop();
  }

  show(scene: NameScene | null): void {
    this.scene = scene;
    const now = performance.now();
    // While the date runs on, the old names would be wrong and new ones unreadable.
    if (now - this.changed < RUNNING) this.put([]);
    else void this.place();
    this.changed = now;
    // Also again, once a step of a war has put its own names in place.
    this.wait();
  }

  /** Show a city's names while the camera is close to it. Null shows the names of the world there too. */
  showCity(names: readonly CityName[] | null): void {
    this.city = names;
    if (this.view && cityUnder(this.view.camera)) this.show(this.scene);
  }

  /** The landmark whose name is at a place of the map. */
  landmarkAt(place: Place): string | null {
    if (!this.view) return null;
    const at = projector(this.view);
    const spot = at({ ...place, altitude: this.view.lift });
    const on = ({ at: there, image, y, landmark }: Shown) => {
      const middle = landmark && at(there);
      return middle && spot && Math.abs(middle.x - spot.x) < image.width / 2 + 4 && Math.abs(middle.y + y - spot.y) < image.height / 2 + 4;
    };
    return this.shown.find(on)?.landmark ?? null;
  }

  /** The place of the capital that a click is meant for, or the click's own. */
  snap(place: Place): Place {
    if (!this.view) return place;
    const at = projector(this.view);
    const spot = at(place);
    const away = ({ at: there }: Shown) => {
      const ring = at(there);
      return ring && spot ? Math.hypot(ring.x - spot.x, ring.y - spot.y) : Infinity;
    };
    const near = this.shown.filter((name) => name.capital && away(name) <= REACH).sort((a, b) => away(a) - away(b));
    return near[0]?.at ?? place;
  }

  private follow(view: View): void {
    if (!sameView(view, this.view)) {
      this.view = view;
      this.dirty = true;
      this.wait();
    }
    if (this.dirty) this.draw();
  }

  private wait(): void {
    window.clearTimeout(this.rest);
    this.rest = window.setTimeout(() => void this.place(), REST);
  }

  /** Find room for every name in the view. One question at a time: the last one wins. */
  private async place(): Promise<void> {
    const { scene, view } = this;
    if (this.asking) {
      this.again = true;
      return;
    }
    if (!view || this.stopped) return;
    if (this.city && cityUnder(view.camera)) return this.put(this.chooseInCity(this.city, view));
    if (!scene) return this.put([]);
    this.asking = true;
    try {
      const rooms = scene.owners || scene.peoples?.length
        ? await scene.regions.rooms({
            view, owners: scene.owners,
            hints: scene.polities.flatMap(({ hints }, of) => (hints ? [[of, hints] as [number, [number, number][]]] : [])),
            peoples: (scene.peoples ?? []).map(({ range }) => range.rings.map(unwrap)),
          })
        : NOTHING;
      // A run of the slider that began meanwhile shows none.
      if (this.scene && !this.stopped && (this.scene === scene || performance.now() - this.changed > RUNNING)) this.put(this.choose(scene, rooms, view));
    } catch (error) {
      // The map itself says when the areas do not load.
      console.warn(error);
    } finally {
      this.asking = false;
      if (this.again) {
        this.again = false;
        void this.place();
      }
    }
  }

  private put(shown: Shown[]): void {
    this.shown = shown;
    const now = ++this.puts;
    for (const { image } of shown) {
      image.picture ??= paintName(image);
      this.painted.set(image, now);
    }
    if (this.painted.size > KEPT) {
      const oldest = [...this.painted].filter(([, last]) => last < now).sort((a, b) => a[1] - b[1]);
      for (const [image] of oldest.slice(0, this.painted.size - KEPT)) {
        // A canvas holds its memory until it is collected, unless it is made empty.
        image.picture!.width = image.picture!.height = 0;
        image.picture = null;
        this.painted.delete(image);
      }
    }
    if (this.images.size > MEASURED) {
      for (const [key, image] of this.images) if (!image.picture) this.images.delete(key);
    }
    // For the browser tests.
    this.canvas.dataset.names = JSON.stringify(shown.map(({ text }) => text));
    this.draw();
  }

  /** `asked` is the view the rooms were found in, and the map may have moved since. */
  private choose(scene: NameScene, rooms: Rooms, asked: View): Shown[] {
    const view = this.view!;
    const { width, height } = view.viewport;
    const [at, perPixel] = [projector(view), metresPerPixel(view)];
    const visible = horizonTest(view);
    const zoom = zoomOf(perPixel);
    const space = new Space(width, height);
    this.obstacles().forEach((box) => space.block(box));
    const out: Shown[] = [];
    // A name may not run out over the edge of the globe.
    const onMap = ([left, top, right, bottom]: Box) =>
      [[left, top], [right, top], [left, bottom], [right, bottom]].every(([x, y]) => unproject(view, x!, y!) !== null);

    const add = (text: string, [lon, lat]: [number, number], image: NameImage, furthest: number, x = 0) => {
      const place = { lat, lon };
      const spot = at(place);
      const toward = basis(place)[2];
      if (!spot || !visible(toward) || perPixel > furthest) return;
      const box = boxAt(spot, image, x);
      if (!onMap(box) || !space.take(box)) return;
      out.push({ text, at: place, out: toward, image, x, y: 0, furthest });
    };
    const roomy = ({ width, height }: { width: number; height: number }, image: NameImage) =>
      metresPerPixel(asked) * Math.min(width / image.width, height / image.height);

    for (const room of rooms.states) {
      const name = polityName(scene.polities[room.of]!, scene.date);
      const image = this.image(linesOf(name), stateLook(room.area));
      add(name, room.at, image, roomy(room, image));
    }
    for (const room of [...rooms.peoples].sort((a, b) => b.area - a.area)) {
      const { people } = scene.peoples![room.of]!;
      // The marks of early peoples have no edge that is known, so their names may run out over them.
      const early = isEarly(people);
      const image = this.image(early ? linesOf(people.name) : [people.name], peopleLook(room.area, people.ink));
      add(people.name, room.at, image, roomy(room, image) * (early ? OVER : 1));
    }
    for (const label of scene.labels) {
      // A region with the name of its state needs it only once.
      if (zoom < label.zoom || out.some(({ text }) => text === label.text)) continue;
      const image = this.image([label.text], labelLook(label), label.symbol);
      const side = label.symbol ? image.width / 2 - SYMBOL_EDGE : label.anchor ? (label.anchor === 'start' ? 0.5 : -0.5) * image.width : 0;
      add(label.text, label.at, image, label.zoom > 0 ? zoomOf(label.zoom) : Infinity, side);
    }

    const rank = new Map(rooms.states.map(({ of }, i) => [of, i]));
    const cities = new Map<string, { capital: Capital; focused: boolean; rank: number }>();
    for (const capital of scene.capitals) {
      const key = capital.at.join();
      const known = cities.get(key);
      const focused = scene.focus?.has(capital.polity) ?? false;
      const order = rank.get(capital.polity) ?? Infinity;
      if (known) Object.assign(known, { focused: focused || known.focused, rank: Math.min(order, known.rank) });
      else cities.set(key, { capital, focused, rank: order });
    }
    let left = capitalBudget(width, height, zoom);
    const apart = Math.max(3, 20 / Math.max(0.4, zoom));
    const sorted = [...cities.values()].sort((a, b) => Number(b.focused) - Number(a.focused) || (a.rank === b.rank ? 0 : a.rank - b.rank));
    for (const { capital } of sorted) {
      if (left === 0) break;
      const place = { lon: capital.at[0], lat: capital.at[1] };
      const spot = at(place);
      const toward = basis(place)[2];
      if (!spot || !visible(toward)) continue;
      const ring: Box = [spot.x - 4, spot.y - 4, spot.x + 4, spot.y + 4];
      if (!space.free(ring)) continue;
      const image = this.image([capital.name], CAPITAL_LOOK);
      const side = besides(image).find(([x, y]) => space.take(boxAt(spot, image, x, y), apart));
      if (!side) continue;
      space.block(ring);
      left--;
      // Zooming far out would crowd them before the map comes to rest.
      out.push({ text: capital.name, at: place, out: toward, image, x: side[0], y: side[1], furthest: perPixel * 1.6, capital: true });
    }
    return out;
  }

  private chooseInCity(names: readonly CityName[], view: View): Shown[] {
    const { viewport, camera } = view;
    const city = cityUnder(camera)!;
    const [at, eye, f] = [projector(view), eyeOver(city, view), focal(viewport)];
    const space = new Space(viewport.width, viewport.height);
    this.obstacles().forEach((box) => space.block(box));
    const out: Shown[] = [];
    let room = Math.round((viewport.width * viewport.height) / CITY_ROOM);
    for (const { id, text, lat, lon, altitude, kind, furthest, nearest } of names) {
      if (room === 0) break;
      const place = { lat, lon, altitude };
      const [x, y] = toPlane(city, lat, lon);
      const perPixel = Math.hypot(x * eye.wide - eye.at[0], y - eye.at[1], altitude - eye.at[2]) / f;
      const spot = at(place);
      if (!spot || perPixel > furthest || perPixel < nearest) continue;
      const image = this.image(kind === 'landmark' ? linesOf(text) : [text],
        kind === 'landmark' ? landmarkLook(furthest) : kind === 'hill' ? stateLook(20_000) : labelLook({ kind: kind === 'water' ? 'sea' : 'region', small: false }), undefined, true);
      // A landmark's name stands above its roof.
      const up = kind === 'landmark' ? -image.height / 2 - 2 : 0;
      if (!space.take(boxAt(spot, image, 0, up), 3)) continue;
      room--;
      out.push({ text, at: place, out: basis(place)[2], image, x: 0, y: up, furthest: Infinity, close: true, landmark: id ?? undefined });
    }
    return out;
  }

  private image(lines: string[], plain: Look, symbol?: Label['symbol'], dark = this.scene?.onDark): NameImage {
    const look = dark ? onDarkGround(plain) : plain;
    const ratio = pixelRatio();
    const key = [ratio, look.font, look.ink, symbol, ...lines].join('|');
    let image = this.images.get(key);
    if (!image) this.images.set(key, (image = measureName(lines, look, ratio, symbol)));
    return image;
  }

  /** What a step of a war, the credits, the date and the player's bar already cover. */
  private obstacles(): Box[] {
    const view = this.view;
    if (!view) return [];
    const frame = this.canvas.parentElement!;
    const { left, top } = frame.getBoundingClientRect();
    const boxes = [...frame.querySelectorAll('.ring, .marker text, .arrow-name text, .credits, .view-label, .marker-card, .camera-buttons, .player')]
      .filter((element) => getComputedStyle(element).visibility !== 'hidden')
      .map((element) => element.getBoundingClientRect())
      .map((box): Box => [box.left - left, box.top - top, box.right - left, box.bottom - top]);
    const ways = [...frame.querySelectorAll<SVGPathElement>('.journey .casing')].flatMap((path) => along(path, view.viewport));
    return [...boxes, ...ways];
  }

  private draw(): void {
    const { canvas, context, view } = this;
    if (!view) return;
    this.dirty = false;
    const ratio = pixelRatio();
    const [width, height] = [Math.round(view.viewport.width * ratio), Math.round(view.viewport.height * ratio)];
    if (canvas.width !== width || canvas.height !== height) [canvas.width, canvas.height] = [width, height];
    else context.clearRect(0, 0, width, height);
    const [at, visible, perPixel] = [projector(view), horizonTest(view), metresPerPixel(view)];
    for (const name of this.shown) {
      const spot = perPixel <= name.furthest && (name.close || visible(name.out)) ? at(name.at) : null;
      if (!spot) continue;
      const { picture, width, height } = name.image;
      if (!picture) continue;
      // Whole pixels of the screen keep the letters sharp.
      const left = Math.round((spot.x + name.x - width / 2 - IMAGE_MARGIN) * ratio);
      const top = Math.round((spot.y + name.y - height / 2 - IMAGE_MARGIN) * ratio);
      context.drawImage(picture, left, top);
      if (!name.capital) continue;
      context.beginPath();
      context.arc(spot.x * ratio, spot.y * ratio, 2.8 * ratio, 0, Math.PI * 2);
      context.fillStyle = '#ffffff';
      context.fill();
      context.lineWidth = 1.4 * ratio;
      context.strokeStyle = '#1c232b';
      context.stroke();
    }
  }
}

/** Whether a place is clear of the horizon. The flat map has none. */
function horizonTest({ camera, projection }: View): (out: readonly [number, number, number]) => boolean {
  if (projection === 'flat') return () => true;
  const [x, y, z] = basis(camera)[2];
  const horizon = 1 / (1 + camera.height / EARTH_RADIUS_M);
  const least = horizon + (1 - horizon) * HORIZON;
  return (out) => x * out[0] + y * out[1] + z * out[2] > least;
}

function sameView(a: View, b: View | null): boolean {
  return b !== null && a.projection === b.projection && a.camera.lon === b.camera.lon && a.camera.lat === b.camera.lat
    && a.camera.height === b.camera.height && a.camera.tilt === b.camera.tilt && a.camera.heading === b.camera.heading && a.lift === b.lift && a.viewport.width === b.viewport.width && a.viewport.height === b.viewport.height;
}

/** Small boxes along the part of a line that is on the map. Its points lie closer than a name is wide. */
function along(path: SVGPathElement, { width, height }: { width: number; height: number }): Box[] {
  const boxes: Box[] = [];
  // The path is curves through its points, and close together they are as good as straight.
  const points = [...(path.getAttribute('d') ?? '').matchAll(/([MC ])(-?[\d.]+),(-?[\d.]+)(?=[MC]|$)/g)];
  let last: [number, number] | null = null;
  for (const [, command, a, b] of points) {
    const to: [number, number] = [Number(a), Number(b)];
    const from: [number, number] = command === 'M' || !last ? to : last;
    last = to;
    const beside = [width, height].some((end, k) => Math.max(from[k]!, to[k]!) < 0 || Math.min(from[k]!, to[k]!) > end);
    if (beside) continue;
    const parts = Math.max(1, Math.ceil(Math.hypot(to[0] - from[0], to[1] - from[1]) / LINE_STEP));
    for (let i = 1; i <= parts; i++) {
      const [x, y] = [from[0] + ((to[0] - from[0]) * i) / parts, from[1] + ((to[1] - from[1]) * i) / parts];
      if (x >= 0 && y >= 0 && x <= width && y <= height) boxes.push([x - LINE_HALF, y - LINE_HALF, x + LINE_HALF, y + LINE_HALF]);
    }
  }
  return boxes;
}

/** Pixels between two boxes along a line, and half the size of each. */
const [LINE_STEP, LINE_HALF] = [8, 4];
