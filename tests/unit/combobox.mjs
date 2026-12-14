// No build needed: node --test tests/unit/combobox.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import { foldText, matchGroups } from '../../site/combobox.js';

const groups = [
  { label: 'Europe', options: [{ value: 'se', text: 'Sweden' }, { value: 'is', text: 'Iceland' }, { value: 'ax', text: 'Åland Islands' }] },
  { label: 'Africa', options: [{ value: 'ci', text: 'Côte d’Ivoire' }, { value: 'sz', text: 'Eswatini' }] },
];
const values = (g) => g.flatMap((x) => x.options.map((o) => o.value));

test('filtering ignores case and accents', () => {
  assert.equal(foldText('Côte ÅLAND', 'en'), 'cote aland');
  assert.deepEqual(values(matchGroups(groups, 'cote', 'en')), ['ci']);
  assert.deepEqual(values(matchGroups(groups, 'aland', 'en')), ['ax']);
});

test('an option matches anywhere in its name; groups left empty are dropped', () => {
  assert.deepEqual(values(matchGroups(groups, 'sw', 'en')), ['se', 'sz']);
  assert.deepEqual(matchGroups(groups, 'land', 'en').map((g) => g.label), ['Europe']);
  assert.deepEqual(matchGroups(groups, 'xyz', 'en'), []);
});

test('a region name keeps its whole group; an empty query keeps everything', () => {
  assert.deepEqual(values(matchGroups(groups, ' africa ', 'en')), ['ci', 'sz']);
  assert.equal(matchGroups(groups, '  ', 'en'), groups);
});
