// Phones and tablets give a page far less memory than a computer does. On an iPhone, the browser closes the page
// and loads it again once its graphics memory grows too large, so on a touch screen the map keeps smaller caches.
export const PHONE = typeof matchMedia === 'function' && matchMedia('(pointer: coarse)').matches;
