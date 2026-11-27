import { createReadStream, existsSync, statSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import react from '@vitejs/plugin-react';
import type { Connect, Plugin } from 'vite';
import { viteStaticCopy } from 'vite-plugin-static-copy';
import { defineConfig } from 'vitest/config';
import { parseRange } from './src/data/httpRange.ts';

// Cesium loads workers and assets at runtime from CESIUM_BASE_URL, which
// index.html sets to /cesium/.
const cesiumBuild = 'node_modules/cesium/Build/Cesium';

const CONTENT_TYPES: Record<string, string> = {
  '.json': 'application/json',
  '.png': 'image/png',
  '.webp': 'image/webp',
  '.tif': 'image/tiff',
};


/**
 * Serve pipeline output from <data>/web at /data/ on the local dev and preview
 * servers. The build never copies it: it includes model data that may not be
 * published yet.
 */
function atlasData(): Plugin {
  const dataDir = process.env.ATLAS_DATA_DIR ?? fileURLToPath(new URL('../data', import.meta.url));
  const root = path.resolve(dataDir, 'web');
  const serve: Connect.NextHandleFunction = (req, res, next) => {
    if (!req.url?.startsWith('/data/')) return next();
    let relative: string;
    try {
      relative = decodeURIComponent(req.url.slice('/data/'.length).split('?')[0]!);
    } catch {
      // A malformed percent escape names no file.
      res.statusCode = 404;
      res.end();
      return;
    }
    const file = path.resolve(root, relative);
    if (!file.startsWith(root + path.sep) || !existsSync(file) || !statSync(file).isFile()) {
      res.statusCode = 404;
      res.end();
      return;
    }
    res.setHeader('Content-Type', CONTENT_TYPES[path.extname(file)] ?? 'application/octet-stream');
    res.setHeader('Cache-Control', 'no-cache');
    res.setHeader('Accept-Ranges', 'bytes');
    // GeoTIFF readers fetch single blocks of a Cloud Optimized GeoTIFF with range requests.
    const size = statSync(file).size;
    const range = parseRange(req.headers.range, size);
    if (range === 'invalid') {
      res.statusCode = 416;
      res.setHeader('Content-Range', `bytes */${size}`);
      res.end();
      return;
    }
    if (range) {
      res.statusCode = 206;
      res.setHeader('Content-Range', `bytes ${range.start}-${range.end}/${size}`);
      res.setHeader('Content-Length', String(range.end - range.start + 1));
      createReadStream(file, range).pipe(res);
      return;
    }
    res.setHeader('Content-Length', String(size));
    createReadStream(file).pipe(res);
  };
  return {
    name: 'atlas-data',
    configureServer: (server) => void server.middlewares.use(serve),
    configurePreviewServer: (server) => void server.middlewares.use(serve),
  };
}

export default defineConfig({
  plugins: [
    react(),
    atlasData(),
    viteStaticCopy({
      targets: ['Assets', 'ThirdParty', 'Widgets', 'Workers'].map((dir) => ({
        src: `${cesiumBuild}/${dir}`,
        dest: 'cesium',
        // Drop the node_modules/cesium/Build/Cesium prefix.
        rename: { stripBase: 4 },
      })),
    }),
  ],
  test: {
    include: ['src/**/*.test.ts'],
  },
});
