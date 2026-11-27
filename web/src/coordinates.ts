// Parse coordinates typed into search, latitude first:
// "59.33, 18.07", "59.33 18.07", "59.33N 18.07E", "33.9° S, 151.2° E".

export interface LatLon {
  lat: number;
  lon: number;
}

const NUMBER = String.raw`([+-]?\d+(?:\.\d+)?)\s*°?\s*`;
const PATTERN = new RegExp(String.raw`^\s*${NUMBER}([NS])?\s*[,\s]\s*${NUMBER}([EW])?\s*$`, 'i');

export function parseCoordinates(text: string): LatLon | null {
  const match = PATTERN.exec(text);
  if (!match) return null;
  const [, latText, ns, lonText, ew] = match;
  // A hemisphere letter and a minus sign together are ambiguous.
  if ((ns && latText!.startsWith('-')) || (ew && lonText!.startsWith('-'))) return null;
  // Either both values carry a hemisphere letter or neither does.
  if (Boolean(ns) !== Boolean(ew)) return null;
  const lat = Number(latText) * (ns?.toUpperCase() === 'S' ? -1 : 1);
  const lon = Number(lonText) * (ew?.toUpperCase() === 'W' ? -1 : 1);
  if (Math.abs(lat) > 90 || Math.abs(lon) > 180) return null;
  return { lat, lon };
}

/** Four decimals by default (about 10 m). Pass fewer to match a coarser grid. */
export function formatCoordinates({ lat, lon }: LatLon, digits = 4): string {
  const ns = lat < 0 ? 'S' : 'N';
  const ew = lon < 0 ? 'W' : 'E';
  return `${Math.abs(lat).toFixed(digits)}° ${ns}, ${Math.abs(lon).toFixed(digits)}° ${ew}`;
}
