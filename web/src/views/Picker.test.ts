import { expect, test } from 'vitest';
import { matching } from './Picker';

const options = [
  { key: 'rome', text: 'Rome', detail: 'From the first huts to today' },
  { key: 'constantinople', text: 'Istanbul', detail: 'Byzantium becomes Constantinople and Istanbul' },
  { key: 'mexico', text: 'Ciudad de México' },
];

test('everything matches nothing typed', () => {
  expect(matching(options, '  ')).toEqual(options);
});

test('typing finds names and details, whatever the case and accents', () => {
  expect(matching(options, 'ROM').map(({ key }) => key)).toEqual(['rome']);
  expect(matching(options, 'byzant').map(({ key }) => key)).toEqual(['constantinople']);
  expect(matching(options, 'mexico').map(({ key }) => key)).toEqual(['mexico']);
  expect(matching(options, 'atlantis')).toEqual([]);
});
