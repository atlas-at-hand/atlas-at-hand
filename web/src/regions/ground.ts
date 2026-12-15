// Cuts the ground that a war's step marks out of the regions' mesh: the triangles
// inside, and the line around them.

import { type Mesh, VERTEX_FLOATS } from './mesh';

/** The indices of the mesh's triangles that belong to these atoms. */
export function trianglesOf({ fill }: Pick<Mesh, 'fill'>, atoms: ReadonlySet<number>): number[] {
  const out: number[] = [];
  const [start, count] = fill.atoms;
  for (let i = start; i < start + count; i += 3) {
    // Atoms are numbered from 0, and a triangle lies in one of them.
    if (atoms.has(fill.shapes[fill.indices[i]!]!)) out.push(fill.indices[i]!, fill.indices[i + 1]!, fill.indices[i + 2]!);
  }
  return out;
}

/** The line around these atoms without the borders between them, in radians, joined up as far as it goes. */
export function outlineOf({ lines }: Pick<Mesh, 'lines'>, atoms: ReadonlySet<number>): [lon: number, lat: number][][] {
  const pieces: [number, number][][] = [];
  const point = (i: number): [number, number] => [lines.vertices[i * VERTEX_FLOATS + 3]!, lines.vertices[i * VERTEX_FLOATS + 4]!];
  for (const group of ['borders', 'coasts'] as const) {
    const [start, count] = lines.groups[group];
    let piece: [number, number][] | null = null;
    for (let i = start; i < start + count; i++) {
      // At the end of a line both sides are the same number, so a piece never runs on into the next line.
      if (atoms.has(lines.sides[i * 2]!) === atoms.has(lines.sides[i * 2 + 1]!)) {
        piece = null;
        continue;
      }
      if (!piece) pieces.push((piece = [point(i)]));
      piece.push(point(i + 1));
    }
  }
  return joined(pieces);
}

/** Join pieces that meet end to end, whichever way they run. */
function joined(pieces: [number, number][][]): [number, number][][] {
  const key = ([lon, lat]: [number, number]) => `${lon},${lat}`;
  const ends = new Map<string, Set<number>>();
  const note = (i: number) => [pieces[i]![0]!, pieces[i]!.at(-1)!].forEach((end) => {
    const there = ends.get(key(end));
    if (there) there.add(i);
    else ends.set(key(end), new Set([i]));
  });
  pieces.forEach((_, i) => note(i));
  const used = new Set<number>();
  return pieces.flatMap((first, i) => {
    if (used.has(i)) return [];
    used.add(i);
    let line = first;
    // Grow at the end, then turn around and grow at what was the start.
    for (const _ of [0, 1]) {
      for (;;) {
        const next = [...(ends.get(key(line.at(-1)!)) ?? [])].find((n) => !used.has(n));
        if (next === undefined) break;
        used.add(next);
        const piece = pieces[next]!;
        const onwards = key(piece[0]!) === key(line.at(-1)!) ? piece : [...piece].reverse();
        line = [...line, ...onwards.slice(1)];
      }
      line = [...line].reverse();
    }
    return [line];
  });
}
