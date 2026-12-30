import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { parse } from 'yaml';
import { addLandmark } from './landmarks';
import type { Look, Shape } from './model';
import { SOLID_STRIDE, Solids } from './solids';

type Recipe = { id: string; turn?: number; shape: Shape; phases: [from: number | string, to: number | string, look: Look, own?: Shape][] };

const built = (shape: Shape, look: Look, { turn = 0, own = false } = {}) => {
  const out = new Solids();
  addLandmark(out, { at: [0, 0, 0], turn, outline: [[[[0, 0], [20, 0], [20, 12], [0, 12]]]], shape, phases: [{ from: 0, to: 1, look, ...(own ? { shape } : {}) }] });
  return out;
};
const same = (a: Solids, b: Solids) => Buffer.compare(a.gathered, b.gathered) === 0;

/** The corners of what was built, and which way each looks up. */
const corners = (out: Solids) => {
  const view = new DataView(out.done());
  return Array.from({ length: out.count }, (_, i) => ({ z: view.getFloat32(i * SOLID_STRIDE + 8, true), up: view.getInt8(i * SOLID_STRIDE + 22) / 127 }));
};
const top = (out: Solids) => Math.max(...corners(out).map(({ z }) => z));

/** The pipeline writes paths, traces and the towers of castles in metres. The recipes have them as latitudes and longitudes. */
function placed(shape: Shape): Shape {
  if (!['ark', 'arg', 'bazaar', 'fort', 'sphinxes'].includes(shape.kind)) return shape;
  return JSON.parse(JSON.stringify(shape), (key, value) => {
    if (!['path', 'trace', 'towers'].includes(key)) return value;
    const [[lat0, lon0]] = value;
    return value.map(([lat, lon, ...size]: number[]) => [(lon! - lon0) * 100_000, (lat! - lat0) * 111_000, ...size]);
  }) as Shape;
}

/** The landmarks of every city, read once for all tests. */
const CONTENT = new URL('../../../content/', import.meta.url);
const CITIES = readdirSync(CONTENT)
  .map((city) => [city, new URL(`${city}/landmarks.yaml`, CONTENT)] as const)
  .filter(([, file]) => existsSync(file))
  .map(([city, file]) => [city, parse(readFileSync(file, 'utf8'), { merge: true }) as Recipe[]] as const);

describe('ruins', () => {
  it('of an outline stand in stone where its walls were of stone, and in brick otherwise', () => {
    const left = (wall: 'travertine' | 'brick') => built({ kind: 'outline', height: 12, wall, roof: 'flat' }, 'ruin');
    expect(left('travertine').count).toBe(left('brick').count);
    expect(same(left('travertine'), left('brick'))).toBe(false);
  });

  it('of every city’s landmarks do not look like the whole building, but for a few that stand', () => {
    const whole = new Set<string>();
    const empty: string[] = [];
    for (const [city, recipes] of CITIES) {
      for (const { id, turn, shape: usual, phases } of recipes) {
        for (const [, , look, own] of phases) {
          if (look !== 'ruin' && look !== 'floor') continue;
          const shape = placed(own ?? usual);
          // The pipeline makes this fort's trace from its outline.
          if (shape.kind === 'bastions') continue;
          const left = built(shape, look, { turn, own: own !== undefined });
          if (!left.count) empty.push(`${city} ${id}`);
          // A base or a stump that a recipe gives for the ruin is low enough to tell.
          if (own && top(left) < top(built(placed(usual), 'whole', { turn })) * 0.75) continue;
          if (same(left, built(shape, 'whole', { turn }))) whole.add(['arch', 'block', 'column'].includes(shape.kind) ? `${city} ${id}` : shape.kind);
        }
      }
    }
    // Earth covered the two courts of Knossos, and the two tombs of Timbuktu were pulled down to the ground in 2012.
    expect(empty.sort()).toEqual(['knossos palace-court', 'knossos west-court', 'timbuktu attouaty', 'timbuktu el-micky']);
    // Mounds, tombs cut into the rock, fountains and gates of the Inca, a core of rubble, platforms of bare stone, a low bridge, steps for foundations, the vaulted tanks of Carthage, and the open courts, burial grounds and steps of Knossos.
    expect([...whole].sort()).toEqual([
      'hypogeum', 'jerusalem ecce-homo', 'kaifeng zhou-bridge', 'minar', 'minoan', 'palmyrene', 'platform', 'rock', 'sheds', 'steps', 'theatral', 'wasi',
    ]);
  }, 180_000);

  it('and every other look of every city’s landmarks can be drawn', () => {
    // One recipe that fails, such as a colour that its shape does not have, leaves its whole city undrawn.
    const failed: string[] = [];
    for (const [city, recipes] of CITIES) {
      for (const { id, turn, shape: usual, phases } of recipes) {
        for (const [, , look, own] of phases) {
          const shape = placed(own ?? usual);
          // The pipeline makes the trace of such a fort, and the fields of Yayoi.
          if (shape.kind === 'bastions' || shape.kind === 'tanbo') continue;
          try {
            const out = built(shape, look, { turn, own: own !== undefined });
            // The app leaves out a building with a corner that is no number. The pipeline lays the rays of Siena's square in metres.
            if (shape.kind !== 'conca' && ![...out.bounds(0), ...out.heights(0)].every((edge) => !Number.isNaN(edge))) failed.push(`${city} ${id}, ${look}: a corner is no number`);
          } catch (error) {
            failed.push(`${city} ${id}, ${look}: ${String(error)}`);
          }
        }
      }
    }
    expect(failed).toEqual([]);
  }, 180_000);

  it('are walls without a roof, broken at different heights, and floors are foundations', () => {
    const church: Shape = { kind: 'church', width: 26, depth: 70, height: 24, tower: { x: 18, y: 30, side: 8, height: 40 } };
    const ruin = corners(built(church, 'ruin'));
    // The aisles' walls, the nave's and the tower's, and nothing that slopes.
    expect(ruin.every(({ up }) => Math.abs(up) < 0.01 || Math.abs(up) > 0.99)).toBe(true);
    expect(new Set(ruin.map(({ z }) => Math.round(z))).size).toBeGreaterThan(8);
    expect(top(built(church, 'ruin'))).toBeGreaterThan(20);
    expect(top(built(church, 'ruin'))).toBeLessThan(35);
    expect(top(built(church, 'floor'))).toBeLessThanOrEqual(1);
  });

  it('stay as a recipe gives them where the shape is what was left', () => {
    const arch: Shape = { kind: 'arch', width: 14, depth: 4, height: 16, openings: 1 };
    expect(same(built(arch, 'ruin', { own: true }), built(arch, 'whole'))).toBe(true);
    expect(top(built(arch, 'ruin'))).toBeLessThan(12);
  });
});
