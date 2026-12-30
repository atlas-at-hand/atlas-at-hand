// How wars look: the inks of their sides, the glyphs of markers, and the
// patterns of areas, as in World at War's site/lists.js and style.css.
// worldAtWar.test.ts checks that nothing in its lists is missing here.

import type { CSSProperties, ReactElement } from 'react';
import type { Way } from './wars';

/** Each ink on a light ground, as on the map, and on a dark one. */
export const INKS = {
  blue: ['#24579a', '#86b0e8'],
  red: ['#ad322c', '#f0857d'],
  purple: ['#4b3f63', '#c2b4e0'],
  orange: ['#d46d12', '#f59a4a'],
  green: ['#2f6e3b', '#7fc98d'],
  teal: ['#1d6f6c', '#6cc7c1'],
  brown: ['#7a4f2a', '#d1a479'],
  magenta: ['#9a2f6a', '#e58ac0'],
  gold: ['#a87b05', '#f2c94c'],
  slate: ['#4f5d6b', '#a9b6c3'],
  navy: ['#23346e', '#93a6e6'],
  olive: ['#5f6b1f', '#c3cf7a'],
  none: ['#7a8693', '#8d99a6'],
} as const;
export type Ink = keyof typeof INKS;

/** Sets `--ink` for an element and what is in it. Both the map and the panel follow the theme. */
export const inkStyle = (ink: Ink) => ({ '--ink': `light-dark(${INKS[ink][0]}, ${INKS[ink][1]})` }) as CSSProperties;

/**
 * The lines a leg of a journey is drawn with, the lowest first: solid with running dots by
 * land, dashed by water, dotted by air. World at War draws them the same way.
 */
export const journeyPaths = (way: Way) => ['casing', way, ...(way === 'land' ? ['flow'] : [])];

/** A marker's glyph around (0, 0). */
export const MARKERS = {
  battle: <><circle r="7" className="m-fill" /><path d="M-3.1,-3.1L3.1,3.1M3.1,-3.1L-3.1,3.1" className="m-line" /></>,
  naval: <><circle r="7" className="m-fill" /><path d="M-4.3,0.9H4.3L2.6,3.7H-2.6Z M-0.5,0.2V-4.6L3.5,0.2Z" className="m-shape" /></>,
  siege: <><rect x="-6.5" y="-6.5" width="13" height="13" rx="2" className="m-fill" /><path d="M-3.6,3.6V-1.4H-2.3V-3.3H-0.8V-1.4H0.8V-3.3H2.3V-1.4H3.6V3.6Z" className="m-shape" /></>,
  held: <><rect x="-6.3" y="-6.3" width="12.6" height="12.6" rx="2" className="m-hollow" /><path d="M-3.4,3.4V-1.3H-2.2V-3.1H-0.8V-1.3H0.8V-3.1H2.2V-1.3H3.4V3.4Z" className="m-ink" /></>,
  taken: <circle r="5" className="m-fill" />,
  event: <><circle r="6.2" className="m-hollow" /><circle r="2.4" className="m-ink" /></>,
  treaty: <rect x="-5.6" y="-5.6" width="11.2" height="11.2" transform="rotate(45)" className="m-gold" />,
  toll: <><circle r="7" className="m-gold" /><path d="M-3.6,-1.3q1.8,-1.6 3.6,0t3.6,0M-3.6,1.9q1.8,-1.6 3.6,0t3.6,0" className="m-waves" /></>,
  air: <><circle r="7" className="m-fill" /><path d="M0,-4.4L1,-0.8L4.4,0.6V1.6L1,0.9L0.7,3L1.8,3.9V4.6L0,4.1L-1.8,4.6V3.9L-0.7,3L-1,0.9L-4.4,1.6V0.6L-1,-0.8Z" className="m-shape" /></>,
  capital: <circle r="3.2" className="m-capital" />,
} satisfies Record<string, ReactElement>;
export type MarkerKind = keyof typeof MARKERS;

/** How ground is filled and edged. Lengths are CSS pixels, angles degrees. */
export interface Pattern {
  /** Stripes `width` wide every `gap`, crossed if so. A gap of 0 fills the ground, and no fill leaves it clear. */
  fill: { colour: string; opacity: number; angle: number; width: number; gap: number; crossed: boolean } | null;
  edge: { colour: string; width: number; /** A dash and the gap after it. */ dash: [number, number] | null };
}

const GOLD = '#a87b05';
const GOLD_FILL = '#efcd5f';
const DARK = '#1c232b';

const DARK_TWINS = new Map<string, string>([...Object.values(INKS), [GOLD, '#f2c94c'], [GOLD_FILL, '#8f7019'], [DARK, '#e6eaee']]);

/** The same pattern in dark mode. */
export function darkPattern({ fill, edge }: Pattern): Pattern {
  const twin = <Part extends { colour: string }>(part: Part): Part => ({ ...part, colour: DARK_TWINS.get(part.colour) ?? part.colour });
  return { fill: fill && twin(fill), edge: twin(edge) };
}

interface AreaLook {
  /** Null where the side's ink and angle decide. */
  pattern: Pattern | null;
  /** Drawn as lines without ground. */
  line?: true;
}

export const AREA_LOOKS = {
  occupied: { pattern: null },
  contested: { pattern: null },
  gained: {
    pattern: {
      fill: { colour: GOLD_FILL, opacity: 0.82, angle: 0, width: 0, gap: 0, crossed: false },
      edge: { colour: GOLD, width: 1.2, dash: null },
    },
  },
  pledged: {
    pattern: {
      fill: { colour: GOLD, opacity: 0.72, angle: 45, width: 2.6, gap: 7, crossed: false },
      edge: { colour: GOLD, width: 1.2, dash: null },
    },
  },
  lost: {
    pattern: {
      fill: { colour: DARK, opacity: 0.6, angle: 45, width: 1.6, gap: 8, crossed: true },
      edge: { colour: DARK, width: 1.2, dash: [4, 3] },
    },
  },
  outline: { pattern: { fill: null, edge: { colour: DARK, width: 2.2, dash: [7, 4] } } },
  front: { pattern: null, line: true },
} satisfies Record<string, AreaLook> as Record<'occupied' | 'contested' | 'gained' | 'pledged' | 'lost' | 'outline' | 'front', AreaLook>;
export type AreaStyle = keyof typeof AREA_LOOKS;

/** Neighbours with different angles can be told apart even in one ink. */
const ANGLES = [45, -45, 0, 90];

const hatched = (ink: Ink, turn: number, edge: number): Pattern => ({
  fill: { colour: INKS[ink][0], opacity: 0.52, angle: ANGLES[Math.max(0, turn) % ANGLES.length]!, width: 1.8, gap: 7, crossed: false },
  edge: { colour: INKS[ink][0], width: edge, dash: null },
});

/** The look of an area. `side` is the number of its side in the war. */
export function areaPattern(style: AreaStyle, ink: Ink, side: number): Pattern {
  const { pattern, line } = AREA_LOOKS[style];
  return pattern ?? hatched(ink, side, line ? 3 : 1.2);
}

/** Land that changed hands in a war, in the winner's ink with a firm edge. */
export const changePattern = (ink: Ink, number: number): Pattern => hatched(ink, number, 2);
