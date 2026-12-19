import { expect, test } from 'vitest';
import { matching, type PickerGroup } from './Picker';

const cities: PickerGroup = {
  options: [
    { key: 'rome', text: 'Rome', detail: 'From the first huts to today' },
    { key: 'constantinople', text: 'Istanbul', detail: 'Byzantium becomes Constantinople and Istanbul' },
    { key: 'mexico', text: 'Ciudad de México' },
  ],
};
const keys = (groups: PickerGroup[]) => groups.flatMap(({ options }) => options.map(({ key }) => key));

test('everything matches nothing typed', () => {
  expect(matching([cities], '  ')).toEqual([cities]);
});

test('typing finds names and details, whatever the case and accents', () => {
  expect(keys(matching([cities], 'ROM'))).toEqual(['rome']);
  expect(keys(matching([cities], 'byzant'))).toEqual(['constantinople']);
  expect(keys(matching([cities], 'mexico'))).toEqual(['mexico']);
  expect(matching([cities], 'atlantis')).toEqual([]);
});

test('a group shows once something is typed if it asks to, and typing its label finds all of it', () => {
  const year: PickerGroup = { label: 'In 1648', options: [{ key: 'thirty', text: 'Thirty Years’ War' }] };
  const others: PickerGroup = { label: 'Other wars', options: [{ key: 'punic', text: 'First Punic War' }], onlyFound: true };
  expect(keys(matching([year, others], ''))).toEqual(['thirty']);
  expect(keys(matching([year, others], 'war'))).toEqual(['thirty', 'punic']);
  expect(keys(matching([year, others], 'other wars'))).toEqual(['punic']);
});
