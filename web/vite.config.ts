import react from '@vitejs/plugin-react';
import { viteStaticCopy } from 'vite-plugin-static-copy';
import { defineConfig } from 'vitest/config';

// Cesium loads workers and assets at runtime from CESIUM_BASE_URL, which
// index.html sets to /cesium/.
const cesiumBuild = 'node_modules/cesium/Build/Cesium';

export default defineConfig({
  plugins: [
    react(),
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
