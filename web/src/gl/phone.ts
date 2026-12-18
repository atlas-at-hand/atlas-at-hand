// Phones and tablets give a page far less memory than a computer does. On an iPhone, the browser closes the page
// and loads it again once its graphics memory grows too large, so on a touch screen the map keeps smaller caches.
//
// iOS gives no warning before it closes a page, so the map leaves a note in the tab's session storage while a city
// is open and the page is on screen. Reloading, leaving the page and switching to another tab or app remove the
// note. If the page starts with the note still there, the browser closed it in a city, and for half an hour the map
// keeps less (`LIGHT`), so that the page does not load again and again.

const COARSE = typeof matchMedia === 'function' && matchMedia('(pointer: coarse)').matches;
/** Set while a city is open and the page is on screen. */
const OPEN = 'atlas-city-open';
/** When the browser last closed the page in a city, in milliseconds since 1970. */
const CLOSED = 'atlas-city-closed';
/** A page loaded this long after the last close keeps the usual amount again. */
const LIGHT_FOR = 30 * 60_000;

function storage(): Storage | null {
  try {
    return typeof sessionStorage === 'undefined' ? null : sessionStorage;
  } catch {
    // A browser may block storage.
    return null;
  }
}

function start(): { light: boolean; closed: boolean } {
  const store = storage();
  if (!store) return { light: false, closed: false };
  const now = Date.now();
  const closed = store.getItem(OPEN) !== null;
  if (closed) {
    store.removeItem(OPEN);
    store.setItem(CLOSED, String(now));
  }
  return { light: now - Number(store.getItem(CLOSED) ?? 0) < LIGHT_FOR, closed };
}

const started = start();

/** True when the browser closed this page in a city less than half an hour ago. The map then keeps even less. */
export const LIGHT = started.light;
/** True when this load followed such a close, so that the reader can be told. */
export const CLOSED_IN_CITY = started.closed;
/** Smaller caches: on a touch screen, and after the browser closed the page. */
export const PHONE = COARSE || LIGHT;

/** The maps that hold a city now. */
const holders = new Set<object>();

function mark(): void {
  const store = storage();
  if (!store) return;
  if (holders.size > 0 && document.visibilityState === 'visible') store.setItem(OPEN, '1');
  else store.removeItem(OPEN);
}

if (typeof addEventListener === 'function' && typeof document !== 'undefined') {
  // Reloading, the back button and closing the tab all hide the page first. The back-forward cache may show it again.
  addEventListener('pagehide', () => storage()?.removeItem(OPEN));
  addEventListener('pageshow', mark);
  // iOS often closes pages that are not on screen, which says nothing about their memory.
  document.addEventListener('visibilitychange', mark);
}

/** Say whether a map holds a city now, whose memory may make the browser close the page. */
export function holdCity(map: object, held: boolean): void {
  if (held) holders.add(map);
  else holders.delete(map);
  mark();
}
