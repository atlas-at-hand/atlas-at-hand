// What the picture scripts share: a browser that draws with the graphics card, and waiting until the map has come to rest.
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const repo = fileURLToPath(new URL('../../../../', import.meta.url));
export const DATA = process.env.ATLAS_DATA_DIR ?? `${repo}data`;
const { chromium, devices } = createRequire(`${repo}web/`)('@playwright/test');
export { devices };

// Without a flag, Chromium on Linux draws with SwiftShader on the processor, which is slow and says nothing about speed.
const graphics = { darwin: ['--use-angle=metal'], linux: ['--use-angle=gl-egl'] }[process.platform] ?? [];
export const launch = () => chromium.launch({ channel: 'chromium', args: [...graphics, '--ignore-gpu-blocklist'] });

/** Opens the map of the app on PORT (5173 if not set), in the release RELEASE (dev if not set), and waits until it has drawn everything. */
export async function open(page, query) {
  await page.goto(`http://localhost:${process.env.PORT ?? 5173}/?r=${process.env.RELEASE ?? 'dev'}&${query}`);
  await page.waitForFunction(() => {
    const maps = [...(window.atlasMaps ?? [])];
    return maps.length > 0 && maps.every((map) => map.canvas.dataset.idle === 'true');
  }, null, { timeout: 45_000 }).catch(() => console.log('not at rest after 45 s:', query));
  await page.waitForTimeout(600);
}

export function listen(page) {
  page.on('pageerror', (error) => console.log('page error:', error.message));
  page.on('console', (m) => ['error', 'warning'].includes(m.type()) && console.log('console:', m.text().slice(0, 500)));
}
