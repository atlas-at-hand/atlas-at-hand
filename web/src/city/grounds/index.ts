// Every city's ground, from the file named by its id beside this one. It is not in ages.ts, which those files import.

import type { Ground } from '../ages';
import type { CityId } from '../cities';

const files = import.meta.glob<Ground>(['./*.ts', '!./index.ts'], { eager: true, import: 'default' });

export const GROUNDS = Object.fromEntries(Object.entries(files).map(([path, ground]) => [path.replace(/^.*\/|\.ts$/g, ''), ground])) as Record<CityId, Ground>;
