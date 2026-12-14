// World at War — the globe, drawn in a worker where the browser can
// (site/globe-worker.js), so that turning and zooming it never waits for a
// drawing, and the page stays free for touches, labels and the dial.
//
// createGlobe returns an object with the Globe calls the site makes. Where
// the browser has no OffscreenCanvas, or the worker fails to start, it is a
// Globe (site/globe.js) drawing on the page's own canvases, as before; so
// it is with ?globe=main in the address, for comparing the two.
//
// Between the worker's drawings the last one is moved, scaled and turned
// with a CSS transform to where the current view puts it (placeLast), so the
// map follows a finger at once; each new drawing replaces it, transform and
// all, in the same task, so it never lags behind the labels on the map.
import { Globe, mergeOwnerShapes, projector } from './globe.js';

/** Whether the browser can draw the globe in a worker. */
function workerDrawing() {
  try {
    if (typeof Worker !== 'function' || typeof OffscreenCanvas !== 'function' || !('transferToImageBitmap' in OffscreenCanvas.prototype)) return false;
    if (!new OffscreenCanvas(1, 1).getContext('2d')) return false;
    return !!document.createElement('canvas').getContext('bitmaprenderer');
  } catch { return false; }
}

/**
 * The globe for the page. topoText: the text of the topology `topo` was
 * parsed from (the worker parses its own copy). Options as for Globe; base
 * and lines are the page's two canvases.
 */
export function createGlobe(topo, topoText, opts) {
  if (new URLSearchParams(location.search).get('globe') !== 'main' && workerDrawing()) {
    try { return new GlobeClient(topo, topoText, opts); } catch { /* Drawn on the page below. */ }
  }
  return new Globe(topo, opts);
}

class GlobeClient {
  constructor(topo, topoText, opts) {
    this.topo = topo; this.opts = opts;
    this.base = opts.base; this.lines = opts.lines;
    this.showGraticule = false; this.reliefAlpha = 0; this.waterZoom = Infinity;
    this.pj = null; this.size = null; this.sent = null; this.drawn = null; this.owners = null;
    this.shapes = new WeakMap();
    // The latest of each call, to replay into a Globe on the page if the worker fails.
    this.last = {};
    this.local = null;
    this.worker = new Worker(new URL('./globe-worker.js', import.meta.url), { type: 'module' });
    this.worker.onmessage = (e) => this.receive(e.data);
    this.worker.onerror = (e) => { e.preventDefault?.(); this.fail(); };
    this.post({ t: 'init', topo: topoText, colors: opts.colors, theme: opts.theme(), w: 1, h: 1, dpr: 1 });
  }
  post(m, transfer) { this.worker?.postMessage(m, transfer || []); }

  receive(m) {
    if (m.t !== 'frame' || this.local) return;
    // A drawing for a size the map no longer has is dropped: a new one follows.
    if (!this.size || m.w !== this.size[0] || m.h !== this.size[1]) { m.base.close(); m.lines.close(); return; }
    for (const [c, bitmap] of [[this.base, m.base], [this.lines, m.lines]]) {
      if (c.width !== bitmap.width || c.height !== bitmap.height) { c.width = bitmap.width; c.height = bitmap.height; }
      c.getContext('bitmaprenderer').transferFromImageBitmap(bitmap);
    }
    this.drawn = { view: m.view, pj: projector(m.view, m.w, m.h) };
    this.placeLast();
  }

  /**
   * Move the last drawing to the current view: the point at its centre goes
   * where the current view puts it, scaled by the change of radius and turned
   * as north turns there. Exact for zooming, close for a turn of the globe.
   */
  placeLast() {
    const d = this.drawn, pj = this.pj;
    let transform = '';
    if (d && pj && (d.view.lon !== pj.view.lon || d.view.lat !== pj.view.lat || d.view.k !== pj.view.k)) {
      const { lon, lat } = d.view, step = lat > 80 ? -0.5 : 0.5;
      const [ax, ay, az] = pj.point(lon, lat), [bx, by, bz] = pj.point(lon, lat + step);
      const [dx, dy] = d.pj.point(lon, lat + step);
      if (az > 0.05 && bz > 0) {
        const s = pj.k / d.pj.k;
        const turn = Math.atan2(by - ay, bx - ax) - Math.atan2(dy - d.pj.cy, dx - d.pj.cx);
        const c = s * Math.cos(turn), sn = s * Math.sin(turn);
        // x' = a + s·R(turn)·(x - centre)
        const e = ax - (c * d.pj.cx - sn * d.pj.cy), f = ay - (sn * d.pj.cx + c * d.pj.cy);
        transform = `matrix(${c},${sn},${-sn},${c},${e},${f})`;
      }
    }
    // style.css sets their transform-origin to the top left.
    for (const c of [this.base, this.lines]) if (c.style.transform !== transform) c.style.transform = transform;
  }

  /** The worker failed: draw on the page from now on, with the latest of everything sent. */
  fail() {
    if (this.local) return;
    this.worker?.terminate(); this.worker = null;
    // The canvases have a bitmap renderer; a Globe needs fresh ones.
    for (const key of ['base', 'lines']) {
      const old = this[key], c = old.cloneNode(false);
      c.style.transform = '';
      old.replaceWith(c);
      this[key] = c;
    }
    const g = this.local = new Globe(this.topo, { ...this.opts, base: this.base, lines: this.lines });
    const l = this.last;
    if (this.size) g.resize(...this.size, l.dpr);
    if (l.owners) g.setOwners(l.owners, l.focus, false);
    if (l.peoples) g.setPeoples(l.peoples);
    if (l.treatyLines) g.setTreatyLines(l.treatyLines);
    if (l.water) g.setWater(l.water);
    if (l.marshes) g.setMarshes(l.marshes);
    if (l.relief) g.setRelief(...l.relief);
    this.drawIfChanged();
  }

  // ---- The Globe calls the site makes: to the worker, or to the Globe on the page.
  setTopo(topo, far) { this.topo = topo; if (this.local) { this.local.setTopo(topo); } else this.post({ t: 'far', far }); }
  invalidate() { if (this.local) this.local.invalidate(); else this.post({ t: 'invalidate' }); }
  readTheme() { if (this.local) this.local.readTheme(); else this.post({ t: 'theme', theme: this.opts.theme() }); }
  /** The worker draws after readTheme by itself. */
  draw(settled) { this.local?.draw(settled); }
  resize(w, h, dpr) {
    this.size = [w, h]; this.last.dpr = dpr;
    if (this.local) return this.local.resize(w, h, dpr);
    for (const c of [this.base, this.lines]) { c.style.width = w + 'px'; c.style.height = h + 'px'; }
    this.post({ t: 'resize', w, h, dpr });
  }
  setProjector(pj) { this.pj = pj; }
  drawIfChanged() {
    const pj = this.pj, g = this.local;
    if (!pj) return;
    if (g) {
      g.showGraticule = this.showGraticule; g.reliefAlpha = this.reliefAlpha; g.waterZoom = this.waterZoom;
      g.setProjector(pj);
      return g.drawIfChanged();
    }
    const m = { t: 'view', view: pj.view, w: pj.w, h: pj.h, showGraticule: this.showGraticule, reliefAlpha: this.reliefAlpha, waterZoom: this.waterZoom };
    const s = this.sent;
    if (!s || s.view !== m.view || s.w !== m.w || s.h !== m.h || s.showGraticule !== m.showGraticule || s.reliefAlpha !== m.reliefAlpha || s.waterZoom !== m.waterZoom) {
      this.sent = m;
      this.post(m);
    }
    this.placeLast();
  }
  setOwners(owners, focus, animate) {
    this.owners = owners; Object.assign(this.last, { owners, focus });
    if (this.local) this.local.setOwners(owners, focus, animate); else this.post({ t: 'owners', owners, focus, animate });
  }
  ownerShapes() {
    if (this.local) return this.local.ownerShapes();
    const owners = this.owners;
    if (!owners) return [];
    if (!this.shapes.has(owners)) this.shapes.set(owners, mergeOwnerShapes(this.topo, owners, this.opts.merge));
    return this.shapes.get(owners);
  }
  setPeoples(list) { this.last.peoples = list; if (this.local) this.local.setPeoples(list); else this.post({ t: 'peoples', list }); }
  setTreatyLines(list) { this.last.treatyLines = list; if (this.local) this.local.setTreatyLines(list); else this.post({ t: 'treatyLines', list }); }
  setWater(on) { this.last.water = on; if (this.local) this.local.setWater(on); else this.post({ t: 'water', on }); }
  setMarshes(list) { this.last.marshes = list; if (this.local) this.local.setMarshes(list); else this.post({ t: 'marshes', list }); }
  setRelief(img, bounds) {
    this.last.relief = [img, bounds];
    if (this.local) return this.local.setRelief(img, bounds);
    createImageBitmap(img).then((image) => this.post({ t: 'relief', image, bounds }, [image]), () => {});
  }
}
