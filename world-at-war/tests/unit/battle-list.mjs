import { test } from 'node:test';
import assert from 'node:assert/strict';
import { battleId, battleList, idYear } from '../../tools/battle-list.mjs';

test('a battle site id is the place and the year the fight began', () => {
  assert.equal(battleId('Battle of Lützen', 'battle', idYear('16 November 1632')), 'lutzen-1632');
  assert.equal(battleId('Battle of Marathon', 'battle', idYear('September 490 BCE')), 'marathon-490bce');
  assert.equal(battleId('Battle of Køge Bay', 'naval', idYear('1–2 July 1677')), 'koge-bay-1677');
  assert.equal(battleId('Malmö', 'siege', idYear('June 1677')), 'siege-of-malmo-1677');
  assert.equal(battleId('Siege of Malmö', 'siege', idYear('1677')), 'siege-of-malmo-1677');
  assert.equal(battleId('First Battle of Bull Run', 'battle', idYear('21 July 1861')), 'first-bull-run-1861');
  assert.equal(battleId('Red Cliffs', 'battle', idYear('winter 208–209')), 'red-cliffs-208');
  assert.equal(battleId('Battle of Adamclisi', 'battle', idYear('winter 101–102 CE')), 'adamclisi-101');
  assert.equal(idYear('date unknown'), null);
});

test('the list keeps one entry per fight, with its claim', () => {
  const wars = [
    { id: 'a', steps: [{ date: '1066', markers: [{ kind: 'battle', name: 'Hastings', date: '14 October 1066' }, { kind: 'treaty', name: 'Peace' }] }] },
    { id: 'b', steps: [{}, { when: '1066-10', markers: [{ kind: 'battle', name: 'Battle of Hastings' }, { kind: 'siege', name: 'Dover', date: 'date unknown' }, { kind: 'held', name: 'Siege of Rochester' }, { kind: 'taken', name: 'Canterbury' }] }] },
  ];
  const list = battleList(wars, [{ id: 'hastings-1066', name: 'Battle of Hastings', war: 'a', step: 1 }, { id: 'normandy-1944', name: 'Normandy', war: 'c', step: 3, status: 'building' }]);
  assert.deepEqual(list.map((b) => [b.id, b.name, b.war, b.step, b.status]), [
    ['hastings-1066', 'Battle of Hastings', 'a', 1, 'live'],
    ['siege-of-dover-1066', 'Dover', 'b', 2, 'open'],
    ['siege-of-rochester-1066', 'Siege of Rochester', 'b', 2, 'open'],
    ['normandy-1944', 'Normandy', 'c', 3, 'building'],
  ]);
});
