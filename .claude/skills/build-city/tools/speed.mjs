// PORT=… node speed.mjs <width> <height> <pixel ratio> <year> <lat> <lon>
// Frames a second while the map turns half round the city in 2.5 seconds, with the time, triangles and calls of a frame.
import { launch, listen, open } from './atlas.mjs';

const [width, height, deviceScaleFactor, year, lat, lon] = process.argv.slice(2).map(Number);
const browser = await launch();
const page = await browser.newPage({ viewport: { width, height }, deviceScaleFactor });
listen(page);
await open(page, `lat=${lat}&lon=${lon}&h=2500&tilt=60&t=${year}`);
const result = await page.evaluate(([lat, lon]) => new Promise((resolve) => {
  const [map] = window.atlasMaps;
  const { gl, gpu: { city } } = map;
  const draw = Object.getPrototypeOf(city).draw;
  const count = { triangles: 0, calls: 0, frames: 0, ms: 0 };
  const counted = (name, triangles) => {
    const call = WebGL2RenderingContext.prototype[name];
    gl[name] = (...args) => { count.triangles += triangles(args); count.calls++; return call.apply(gl, args); };
  };
  counted('drawElements', (a) => a[1] / 3);
  counted('drawArrays', (a) => a[2] / 3);
  counted('drawArraysInstanced', (a) => (a[0] === gl.TRIANGLE_STRIP ? a[2] - 2 : a[2] / 3) * a[3]);
  counted('drawElementsInstanced', (a) => (a[1] / 3) * a[4]);
  city.draw = (...args) => {
    const start = performance.now();
    draw.apply(city, args);
    // Reading a pixel waits until the graphics card is done.
    gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4));
    count.ms += performance.now() - start;
    count.frames++;
  };
  let start = 0;
  const step = (now) => {
    start ||= now;
    const part = Math.min(1, (now - start) / 2500);
    map.setCamera({ lat, lon, height: 2500, tilt: 60, heading: part * 180 });
    if (part < 1) return requestAnimationFrame(step);
    resolve({
      fps: Math.round(count.frames / 2.5), msPerFrame: Number((count.ms / count.frames).toFixed(1)),
      millionTriangles: Number((count.triangles / count.frames / 1e6).toFixed(2)), calls: Math.round(count.calls / count.frames),
    });
  };
  requestAnimationFrame(step);
}), [lat, lon]);
console.log(JSON.stringify(result));
await browser.close();
