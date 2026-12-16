// How many people lived in a city: the range of the estimates, and one line where people were counted.

import { type PointerEvent, useState } from 'react';
import { formatYear } from '../chronology';
import { type Population, populationAt } from '../city/model';
import { eraLabels, locale, t } from '../i18n';
import { numberFormat } from '../numberFormat';

const [WIDTH, HEIGHT, LEFT, BOTTOM, TOP] = [268, 124, 26, 18, 8];
const TICKS = [-499, 1, 500, 1000, 1500, 2000];
/** Years between two points of the curve. */
const STEP = 10;

const year = (value: number) => formatYear(value, locale, eraLabels);
/** Estimates have no more than two digits that mean anything. */
export const rounded = (value: number) => numberFormat(locale).format(Number(value.toPrecision(2)));
export const exact = (value: number) => numberFormat(locale).format(value);

export const range = (low: number, high: number) => (rounded(low) === rounded(high) ? rounded(low) : t('cityRange', { low: rounded(low), high: rounded(high) }));

export function PopulationChart({ city, list, year: shown, last, onYear }: { city: string; list: readonly Population[]; year: number; last: number; onYear: (year: number) => void }) {
  const [pointed, setPointed] = useState<number | null>(null);
  const first = list[0]!.year;
  const most = Math.max(...list.map(({ high }) => high));
  const top = Math.ceil(most / 1_000_000) * 1_000_000;
  const x = (value: number) => LEFT + ((value - first) / (last - first)) * (WIDTH - LEFT - 4);
  const y = (value: number) => HEIGHT - BOTTOM - (value / top) * (HEIGHT - BOTTOM - TOP);
  const years = [...new Set([...Array.from({ length: Math.ceil((last - first) / STEP) }, (_, i) => first + i * STEP), ...list.map((entry) => entry.year), last])].sort((a, b) => a - b);
  const points = years.map((value) => ({ value, ...populationAt(list, value)! }));
  const path = (key: 'low' | 'high', from = points) => from.map((p, i) => `${i ? 'L' : 'M'}${x(p.value).toFixed(1)},${y(p[key]).toFixed(1)}`).join('');
  const at = (event: PointerEvent<SVGSVGElement>) => {
    const box = event.currentTarget.getBoundingClientRect();
    const part = (((event.clientX - box.left) / box.width) * WIDTH - LEFT) / (WIDTH - LEFT - 4);
    return Math.round(first + Math.min(1, Math.max(0, part)) * (last - first));
  };
  const marked = pointed ?? (shown >= first ? Math.min(shown, last) : null);
  const here = marked === null ? null : populationAt(list, marked);
  return (
    <figure className="population">
      <svg
        viewBox={`0 0 ${WIDTH} ${HEIGHT}`} role="img" aria-label={t('cityChart', { city })}
        onPointerMove={(event) => setPointed(at(event))} onPointerLeave={() => setPointed(null)} onClick={(event) => onYear(at(event as unknown as PointerEvent<SVGSVGElement>))}
      >
        {Array.from({ length: top / 1_000_000 + 1 }, (_, i) => (
          <g key={i}>
            <line className="grid" x1={LEFT} x2={WIDTH - 4} y1={y(i * 1_000_000)} y2={y(i * 1_000_000)} />
            <text x={LEFT - 5} y={y(i * 1_000_000) + 3} textAnchor="end">{i === 0 ? '0' : `${i}M`}</text>
          </g>
        ))}
        {TICKS.map((tick) => <text key={tick} x={x(tick)} y={HEIGHT - 4} textAnchor="middle">{tick < 1 ? year(tick) : tick === 1 ? year(1) : tick}</text>)}
        <path className="area" d={`${path('high')}${path('low', [...points].reverse()).replace('M', 'L')}Z`} />
        <path className="edge" d={path('high')} />
        <path className="edge" d={path('low')} />
        {marked !== null && here && (
          <g className="now">
            <line x1={x(marked)} x2={x(marked)} y1={TOP} y2={HEIGHT - BOTTOM} />
            <line className="span" x1={x(marked)} x2={x(marked)} y1={y(here.high)} y2={y(here.low)} />
            <circle cx={x(marked)} cy={y(here.high)} r="4" />
            {here.high !== here.low && <circle cx={x(marked)} cy={y(here.low)} r="4" />}
          </g>
        )}
      </svg>
      <figcaption aria-hidden="true">{marked !== null && here ? <><strong>{year(marked)}</strong> {range(here.low, here.high)}</> : ' '}</figcaption>
    </figure>
  );
}
