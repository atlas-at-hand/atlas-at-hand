// Every fight the map marks, each with the id its battle site would have (waw-battle-<id>): the list a
// contributor picks a battle from (CONTENT_GUIDE "Battles"). The build
// publishes it as data/battle-list.json.
//
// An id is the marker's name without "Battle of", and its year:
// "Battle of Lützen", 16 November 1632 -> lutzen-1632; a siege marked
// "Malmö" or "Siege of Malmö", June 1677 -> siege-of-malmo-1677; 490 BCE ->
// 490bce. The same fight marked in several wars, or under a short and a long
// name, is one entry. Ids follow the markers, so one can change with a
// marker's name or date until the battle is claimed: then content/battles.yaml
// holds it.
import { slug } from './lib.mjs';

export const FIGHT_KINDS = ['battle', 'naval', 'siege'];

/**
 * Whether a marker is a fight: of kind battle, naval or siege, or of another
 * kind but named one ("Siege of Malmö", kind held: the town held out).
 */
export const isFight = (m) => !!m?.name && (FIGHT_KINDS.includes(m.kind) || /\b(battle|siege|sack)\b/i.test(m.name));

// Letters that do not decompose into a base letter and an accent.
// Okina and turned commas are part of a word, not a break.
const LETTERS = { ø: 'o', Ø: 'O', æ: 'ae', Æ: 'Ae', œ: 'oe', ß: 'ss', đ: 'd', Đ: 'D', ł: 'l', Ł: 'L', ı: 'i', þ: 'th', ð: 'd', 'ʻ': '', '‘': '' };

/**
 * The year part of an id from a date as written ("28 June 1675", "spring 42",
 * "480–479 BCE", "winter 1709–1710"): the year it began, with "bce" before
 * year 1; null without a year.
 */
export function idYear(date) {
  const text = String(date ?? '');
  const bce = /\b(BCE|BC)\b/.test(text);
  const range = text.match(/(\d+)\s*[–-]\s*\d+\s*(?:BCE|BC|CE|AD)?\s*$/);
  const all = [...text.matchAll(/\d+/g)];
  const year = range ? range[1] : all.length ? all[all.length - 1][0] : null;
  if (year === null) return null;
  return bce ? `${Number(year)}bce` : `${Number(year)}`;
}

/** The id of a fight's battle site, from its marker's name and kind, and the year (idYear). */
export function battleId(name, kind, year) {
  if (kind === 'siege' && !/\b(siege|sack)\b/i.test(name)) name = `Siege of ${name}`;
  const plain = String(name).replace(/[øØæÆœßđĐłŁıþðʻ‘]/g, (c) => LETTERS[c])
    .replace(/^(the )?(naval )?battle (of|on|at) (the )?/i, '')
    .replace(/^(first|second|third|fourth|fifth) (naval )?battle (of|on|at) (the )?/i, '$1-');
  return `${slug(plain)}-${year}`;
}

/**
 * The list, from the wars as written (content/wars/*.yaml, parsed) and the
 * claimed battles (content/battles.yaml, parsed): one entry per id, in
 * the order of the wars and steps given,
 *   { id, name, kind, date, war, step, lonlat, status }
 * where war and step (counted from 1) are where it is first marked, and
 * status is "live", "building" or "open". A claimed battle no marker gives
 * (normandy-1944, a campaign) is listed under its own id too.
 */
export function battleList(wars, claimed = []) {
  const byId = new Map();
  const status = new Map(claimed.map((b) => [b.id, b.status ?? 'live']));
  for (const war of wars) {
    (war.steps || []).forEach((step, i) => {
      for (const m of step.markers || []) {
        if (!isFight(m)) continue;
        const year = idYear(m.date) ?? idYear(step.when) ?? idYear(step.date);
        if (!year) continue;
        const kind = FIGHT_KINDS.includes(m.kind) ? m.kind : /\b(siege|sack)\b/i.test(m.name) ? 'siege' : 'battle';
        const id = battleId(m.name, kind, year);
        const known = byId.get(id);
        // The longer name is the fuller one ("Battle of Ankara" over "Ankara").
        if (known) { if (m.name.length > known.name.length) known.name = m.name; continue; }
        byId.set(id, { id, name: m.name, kind, date: m.date ?? step.date, war: war.id, step: i + 1, lonlat: m.lonlat, status: status.get(id) ?? 'open' });
      }
    });
  }
  for (const b of claimed) {
    if (!byId.has(b.id)) byId.set(b.id, { id: b.id, name: b.name, kind: 'battle', war: b.war, step: b.step, status: b.status ?? 'live' });
  }
  return [...byId.values()];
}
