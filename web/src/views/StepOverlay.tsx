// A step's arrows, their labels and the markers, as elements over the map, since they
// carry text and take clicks. The areas and fronts below them are drawn by the map
// itself (gl/groundLayer.ts).

import { useEffect, useRef } from 'react';
import type { GlobeMap } from '../gl/map';
import { projector, type View } from '../gl/view';
import { t } from '../i18n';
import { inkStyle, journeyPaths, MARKERS } from '../wars/looks';
import { type Arrow, byWater, inkOf, type Leg, type Marker, type Step, type War } from '../wars/wars';
import { written } from './words';

interface Props {
  map: GlobeMap;
  war: War;
  step: Step;
  /** The number of the marker whose text is open. */
  open: number | null;
  onOpen: (marker: number | null) => void;
}

type Spot = { x: number; y: number };

/** Timing of the arrows in milliseconds: arrows of one phase move together, others one after the other. */
const PHASE = 700;
const APART = 180;
const timing = ({ phase }: Arrow, i: number) =>
  phase === undefined ? { delay: i * APART, drawn: 1000 } : { delay: (phase - 1) * PHASE, drawn: 600 };

/** Where a name stands on each side of its marker, and the sides to try when that one is taken. */
const PLACES = {
  r: { x: 11, y: 4, textAnchor: 'start' },
  l: { x: -11, y: 4, textAnchor: 'end' },
  t: { x: 0, y: -12, textAnchor: 'middle' },
  b: { x: 0, y: 20, textAnchor: 'middle' },
} as const;
const OTHERS = { r: 'rltb', l: 'lrtb', t: 'tbrl', b: 'btrl' } as const;

export function StepOverlay({ map, war, step, open, onOpen }: Props) {
  const root = useRef<HTMLDivElement>(null);
  const card = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const frame = root.current!;
    const arrows = [...frame.querySelectorAll<SVGGElement>('.arrow')];
    const [labels, markers] = ['.arrow-name', '.marker'].map((name) => [...frame.querySelectorAll<HTMLElement>(name)]);
    const named = step.arrows.filter((arrow) => arrow.label && arrow.lab);
    const journey = step.journey ?? [];
    const paths = journey.map((_, i) => [...frame.querySelectorAll<SVGPathElement>(`.journey [data-leg="${i}"]`)]);
    const stops = [...frame.querySelectorAll<SVGCircleElement>('.journey circle')];
    const stopPlaces = stopsOn(journey);
    const placeNames = namePlacer(step.markers, markers!, labels!);
    return map.follow((view) => {
      const at = projector(view);
      const spot = ([lon, lat]: [number, number]) => at({ lon, lat });
      step.arrows.forEach((arrow, i) => drawArrow(arrows[i]!, view, arrow.line.map(spot)));
      journey.forEach(({ line }, i) => {
        const d = splitLine(view, line.map(spot)).map((piece) => curve(aside(piece))).join('');
        paths[i]!.forEach((path) => path.setAttribute('d', d));
      });
      stopPlaces.forEach((place, i) => putCircle(stops[i]!, spot(place)));
      const [names, places] = [named.map((arrow) => spot(arrow.lab!)), step.markers.map((marker) => spot(marker.ll))];
      names.forEach((at, i) => put(labels![i]!, at));
      places.forEach((at, i) => put(markers![i]!, at));
      placeNames(places, names, view.viewport);
      if (card.current && open !== null) putCard(card.current, view, spot(step.markers[open]!.ll));
    });
  }, [map, step, open]);

  // The wheel zooms the map also when the pointer is on a marker.
  useEffect(() => {
    const frame = root.current!;
    const pass = (event: WheelEvent) => {
      if (card.current?.contains(event.target as Node)) return;
      event.preventDefault();
      map.canvas.dispatchEvent(new WheelEvent('wheel', event));
    };
    frame.addEventListener('wheel', pass, { passive: false });
    return () => frame.removeEventListener('wheel', pass);
  }, [map]);

  useEffect(() => {
    if (open === null) return;
    const close = (event: KeyboardEvent) => event.key === 'Escape' && onOpen(null);
    window.addEventListener('keydown', close);
    return () => window.removeEventListener('keydown', close);
  }, [open, onOpen]);

  const shown = open === null ? undefined : step.markers[open];
  return (
    <div ref={root} className="step-overlay" data-testid="step-overlay">
      {step.journey && (
        <svg className="journey" aria-hidden="true">
          {/* The light edges of all legs lie under the lines. */}
          {step.journey.map((_, i) => <path key={i} data-leg={i} className="casing" />)}
          {step.journey.map((leg, i) => journeyPaths(byWater(leg)).slice(1).map((name) => <path key={`${i} ${name}`} data-leg={i} className={name} />))}
          {stopsOn(step.journey).map((_, i) => <circle key={i} r={2.8} />)}
        </svg>
      )}
      <svg className="arrows" aria-hidden="true">
        {step.arrows.map((arrow, i) => {
          const { delay, drawn } = timing(arrow, i);
          return (
            <g key={i} className="arrow" style={{ ...inkStyle(inkOf(war, arrow.side)), animationDelay: `${delay}ms` }}>
              {/* The line counts as 1 long, so drawing it in works at any size. */}
              {['casing', 'line'].map((name) => (
                <path key={name} className={name} pathLength={1} style={{ animationDelay: `${delay}ms`, animationDuration: `${drawn}ms` }} />
              ))}
              <path className="head" d="M0,0L-11,-5.5L-8.4,0L-11,5.5Z" style={{ animationDelay: `${delay + drawn * 0.85}ms` }} />
            </g>
          );
        })}
      </svg>
      {step.arrows.map((arrow, i) => arrow.label && arrow.lab && (
        <svg key={i} className="arrow-name" aria-hidden="true" style={inkStyle(inkOf(war, arrow.side))}>
          <text textAnchor="middle" y={4}>{arrow.label}</text>
        </svg>
      ))}
      {step.markers.map((marker, i) => (
        <button
          key={i}
          type="button"
          className="marker"
          style={inkStyle(inkOf(war, marker.side))}
          aria-label={marker.date ? `${marker.name}, ${written(marker.date)}` : marker.name}
          aria-expanded={open === i}
          onClick={() => onOpen(open === i ? null : i)}
        >
          <svg aria-hidden="true">
            <circle r="11.5" className="ring" />
            {MARKERS[marker.kind]}
            <text {...PLACES[marker.lp]}>{marker.name}</text>
          </svg>
        </button>
      ))}
      {shown && (
        <div ref={card} className="marker-card" role="status" data-testid="marker-card">
          <MarkerText marker={shown} />
          <button type="button" aria-label={t('warMarkerClose')} onClick={() => onOpen(null)}>×</button>
        </div>
      )}
    </div>
  );
}

function MarkerText({ marker: { kind, name, date, text } }: { marker: Marker }) {
  return (
    <>
      <p className="meta">{t(`marker.${kind}`)}</p>
      <strong>{name}</strong>
      {date && <p className="meta">{written(date)}</p>}
      {text && <p>{text}</p>}
    </>
  );
}

/**
 * Gives every name a free place, the first marker first: beside its marker where the source
 * wants it, else on another side, else none until the marker is pointed at. An arrow's name
 * has one place. The panel lists all of them.
 */
function namePlacer(markers: Marker[], elements: HTMLElement[], arrowNames: HTMLElement[]) {
  type Box = [left: number, top: number, right: number, bottom: number];
  const texts = elements.map((element) => element.querySelector('text')!);
  const lengths = texts.map((text) => text.getComputedTextLength());
  const arrowLengths = arrowNames.map((name) => name.querySelector('text')!.getComputedTextLength());
  const around = ({ x, y }: Spot, length: number, anchor: 'start' | 'middle' | 'end'): Box => {
    const left = x - (anchor === 'start' ? 0 : anchor === 'end' ? length : length / 2);
    return [left, y - 10, left + length, y + 3];
  };
  return (spots: (Spot | null)[], arrowSpots: (Spot | null)[], { width, height }: View['viewport']) => {
    const taken: (Box & { of?: number })[] = spots.flatMap((spot, of) =>
      spot ? [Object.assign([spot.x - 7, spot.y - 7, spot.x + 7, spot.y + 7] as Box, { of })] : []);
    const free = (box: Box, of?: number) => taken.every((other) =>
      (of !== undefined && other.of === of) || box[2] < other[0] || box[0] > other[2] || box[3] < other[1] || box[1] > other[3]);
    spots.forEach((spot, i) => {
      if (!spot) return;
      const box = (side: keyof typeof PLACES) => {
        const { x, y, textAnchor } = PLACES[side];
        return around({ x: spot.x + x, y: spot.y + y }, lengths[i]!, textAnchor);
      };
      const inside = ([left, top, right, bottom]: Box) => left >= 0 && top >= 0 && right <= width && bottom <= height;
      const sides = ([...OTHERS[markers[i]!.lp]] as (keyof typeof PLACES)[]).filter((side) => free(box(side), i));
      // A name cut off at the edge of the map is the last choice.
      const side = sides.find((side) => inside(box(side))) ?? sides[0];
      elements[i]!.classList.toggle('crowded', !side);
      const { x, y, textAnchor } = PLACES[side ?? markers[i]!.lp];
      texts[i]!.setAttribute('x', String(x));
      texts[i]!.setAttribute('y', String(y));
      texts[i]!.setAttribute('text-anchor', textAnchor);
      if (side) taken.push(box(side));
    });
    arrowSpots.forEach((spot, i) => {
      if (!spot) return;
      const box = around({ x: spot.x, y: spot.y + 4 }, arrowLengths[i]!, 'middle');
      if (free(box)) taken.push(box);
      else arrowNames[i]!.style.visibility = 'hidden';
    });
  };
}

/** Put an element on a spot, or hide it on the far side of the globe. */
function put(element: HTMLElement, spot: Spot | null): void {
  element.style.visibility = spot ? '' : 'hidden';
  if (spot) element.style.transform = `translate(${spot.x.toFixed(1)}px, ${spot.y.toFixed(1)}px)`;
}

/** Put a marker's text above or below it, inside the map. */
function putCard(card: HTMLElement, { viewport }: View, spot: Spot | null): void {
  if (!spot) return put(card, null);
  const [width, height, margin, away] = [card.offsetWidth, card.offsetHeight, 8, 16];
  const x = Math.min(viewport.width - width - margin, Math.max(margin, spot.x - width / 2));
  const above = spot.y - away - height;
  const y = above >= margin ? above : spot.y + away;
  put(card, { x, y: Math.min(viewport.height - height - margin, Math.max(margin, y)) });
}

/** Where a journey starts, ends, and changes between land and water. */
function stopsOn(journey: readonly Leg[]): [number, number][] {
  const ends = journey.flatMap((leg, i) => (i === 0 || byWater(leg) !== byWater(journey[i - 1]!) ? [leg.line[0]!] : []));
  const last = journey.at(-1)?.line.at(-1);
  return last ? [...ends, last] : [];
}

function putCircle(circle: SVGCircleElement, spot: Spot | null): void {
  circle.style.visibility = spot ? '' : 'hidden';
  if (spot) circle.setAttribute('transform', `translate(${spot.x.toFixed(1)},${spot.y.toFixed(1)})`);
}

/** A line moved a little to the right of the way it runs, so that a way back lies beside the way out. */
const ASIDE = 2.2;
function aside(piece: Spot[]): Spot[] {
  let [nx, ny] = [0, 0];
  return piece.map(({ x, y }, i) => {
    const [a, b] = [piece[Math.max(0, i - 1)]!, piece[Math.min(piece.length - 1, i + 1)]!];
    const length = Math.hypot(b.x - a.x, b.y - a.y);
    // Where the line turns back on itself, it keeps the last way it ran.
    if (length > 1e-6) [nx, ny] = [(a.y - b.y) / length, (b.x - a.x) / length];
    return { x: x + nx * ASIDE, y: y + ny * ASIDE };
  });
}

/** A path curved through its points (Catmull-Rom), so that it shows no corners close up. */
function curve(p: Spot[]): string {
  const write = (x: number, y: number) => `${x.toFixed(1)},${y.toFixed(1)}`;
  let d = `M${write(p[0]!.x, p[0]!.y)}`;
  for (let i = 0; i < p.length - 1; i++) {
    const [b, c] = [p[i]!, p[i + 1]!];
    const [a, e] = [p[i - 1] ?? b, p[i + 2] ?? c];
    d += `C${write(b.x + (c.x - a.x) / 6, b.y + (c.y - a.y) / 6)} ${write(c.x - (e.x - b.x) / 6, c.y - (e.y - b.y) / 6)} ${write(c.x, c.y)}`;
  }
  return d;
}

/** The parts of a line on screen. */
function splitLine({ viewport, projection }: View, line: (Spot | null)[]): Spot[][] {
  const pieces: Spot[][] = [];
  let last: Spot | null = null;
  for (const spot of line) {
    // Broken at the horizon, and where the flat map ends at one side and starts at the other.
    const jumps = projection === 'flat' && spot && last && Math.abs(spot.x - last.x) > viewport.width;
    if (spot && last && !jumps) pieces.at(-1)!.push(spot);
    else if (spot) pieces.push([spot]);
    last = spot;
  }
  return pieces;
}

function drawArrow(group: SVGGElement, view: View, line: (Spot | null)[]): void {
  const pieces = splitLine(view, line);
  const [casing, path, head] = group.children as unknown as [SVGPathElement, SVGPathElement, SVGPathElement];
  const d = pieces.map((piece) => `M${piece.map(({ x, y }) => `${x.toFixed(1)},${y.toFixed(1)}`).join('L')}`).join('');
  casing.setAttribute('d', d);
  path.setAttribute('d', d);
  const end = pieces.at(-1);
  // The head points along the last few pixels of the line.
  const tip = line.at(-1);
  const from = tip && [...(end ?? [])].reverse().find(({ x, y }) => Math.hypot(tip.x - x, tip.y - y) >= 4);
  head.style.visibility = from ? '' : 'hidden';
  if (!tip || !from) return;
  const angle = Math.atan2(tip.y - from.y, tip.x - from.x);
  const [x, y] = [tip.x + Math.cos(angle) * 6, tip.y + Math.sin(angle) * 6];
  head.setAttribute('transform', `translate(${x.toFixed(1)},${y.toFixed(1)}) rotate(${((angle * 180) / Math.PI).toFixed(1)})`);
}
