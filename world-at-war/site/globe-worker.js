// World at War — the globe drawn off the main thread (site/globe-client.js).
//
// A module worker with a Globe (site/globe.js) on two OffscreenCanvases. The
// page sends it what to draw (the messages below, one per Globe call); after
// each drawing it sends both canvases back as ImageBitmaps, with the view
// they were drawn at:
//   → { t: 'frame', base, lines, view: {lon, lat, k}, w, h }
// It starts with { t: 'init', topo (the text of atoms.topo.json), colors,
// theme, w, h, dpr } and answers { t: 'ready' }.
import './vendor/topojson-client.min.js';
import { Globe, projector } from './globe.js';
import { joinTopology } from './topology.js';

const { merge, mergeArcs } = self.topojson;
const frame = globalThis.requestAnimationFrame?.bind(globalThis) ?? ((f) => setTimeout(() => f(performance.now()), 16));

/** A Globe that sends each drawing to the page. */
class WorkerGlobe extends Globe {
  draw(settled = false) {
    super.draw(settled);
    if (!this.pj) return;
    const base = this.base.transferToImageBitmap(), lines = this.lines.transferToImageBitmap();
    postMessage({ t: 'frame', base, lines, view: this.pj.view, w: this.pj.w, h: this.pj.h }, [base, lines]);
  }
}

let globe = null, topo = null, theme = null, viewFrame = 0;
/** Draw the latest view at the next frame, once however many views came in meanwhile. */
const drawSoon = () => { viewFrame ||= frame(() => { viewFrame = 0; globe.drawIfChanged(); }); };

const handlers = {
  init(m) {
    topo = JSON.parse(m.topo);
    theme = m.theme;
    globe = new WorkerGlobe(topo, {
      base: new OffscreenCanvas(1, 1), lines: new OffscreenCanvas(1, 1), colors: m.colors, theme: () => theme,
      createCanvas: () => new OffscreenCanvas(1, 1), merge, mergeArcs, requestFrame: frame,
    });
    globe.resize(m.w, m.h, m.dpr);
    postMessage({ t: 'ready' });
  },
  far(m) { joinTopology(topo, JSON.parse(m.far)); globe.setTopo(topo); globe.invalidate(); },
  theme(m) { theme = m.theme; globe.readTheme(); globe.draw(true); },
  resize(m) { globe.resize(m.w, m.h, m.dpr); },
  view(m) {
    globe.setProjector(projector(m.view, m.w, m.h));
    globe.showGraticule = m.showGraticule; globe.reliefAlpha = m.reliefAlpha; globe.waterZoom = m.waterZoom;
    drawSoon();
  },
  owners(m) { globe.setOwners(m.owners, m.focus, m.animate); },
  peoples(m) { globe.setPeoples(m.list); },
  treatyLines(m) { globe.setTreatyLines(m.list); },
  water(m) { globe.setWater(m.on); },
  marshes(m) { globe.setMarshes(m.list); },
  relief(m) { globe.setRelief(m.image, m.bounds); m.image.close(); },
  invalidate() { globe.invalidate(); },
};
self.onmessage = (e) => handlers[e.data.t](e.data);
