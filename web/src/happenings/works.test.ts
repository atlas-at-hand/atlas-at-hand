import { expect, it } from 'vitest';
import type { Field } from './field/field';
import type { Work } from './happenings';
import { cornersOf, worksAt } from './works';

const wall: Work = { id: 'wall', side: 'one', name: 'Wall', kind: 'wall', basis: '', from: 100, at: [[10, 50], [10.002, 50]] };
const ditch: Work = { id: 'ditch', side: 'one', name: 'Ditch', kind: 'trench', basis: '', ground: ['Ditch'] };
const field = {
  center: [10, 50], features: [
    { kind: 'earthwork', name: 'Ditch', until: 50, lines: [[0, 0, 100, 0]] },
    { kind: 'earthwork', name: 'Ditch', from: 50, lines: [[0, 0, 0, 100], [0, 0, 0, -100]] },
    { kind: 'earthwork', name: 'Other', lines: [[0, 0, 100, 100]] },
  ],
} as unknown as Field;

it('gives a long line corners that are close enough to follow the ground', () => {
  // 0.002 degrees of longitude at 50 N are 143 m.
  const corners = cornersOf([[10, 50], [10.002, 50]]);
  expect(corners).toHaveLength(5);
  expect([corners[0], corners.at(-1)]).toEqual([[10, 50], [10.002, 50]]);
  expect(cornersOf([[10, 50], [20, 50]]).length).toBeLessThan(310);
});

it('shows a line from the time at which it stands', () => {
  expect(worksAt({ lines: [wall] }, null, 99)).toEqual([]);
  expect(worksAt({ lines: [wall] }, null, 100)[0]!.lines[0]).toHaveLength(5);
  expect(worksAt({}, null, 100)).toEqual([]);
});

it("takes a line from the battle's own ground, with what stands of it at the time", () => {
  expect(worksAt({ lines: [ditch] }, null, 10)).toEqual([]);
  expect(worksAt({ lines: [ditch] }, field, 10)[0]!.lines).toHaveLength(1);
  const [there] = worksAt({ lines: [ditch] }, field, 60);
  expect(there!.lines).toHaveLength(2);
  expect(there!.lines[0]!.at(-1)![1]).toBeCloseTo(50 + 100 / 111_195, 4);
});
