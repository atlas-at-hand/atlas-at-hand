// What a published build adds for Cloudflare Pages: the headers of every page, hints that let the browser reach the
// data sooner, and on atlasathand.com Cloudflare's visit counter. Only a build with VITE_DATA_URL is published
// (.github/workflows/deploy.yml); the dev server needs none.
import { createHash } from 'node:crypto';
import { cpSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import type { Plugin } from 'vite';

/** The folder of the scripts and styles in the built site. */
export const CODE_DIR = 'app';

/** Cloudflare Web Analytics, which counts visits without cookies. It reports to cloudflareinsights.com. */
export const BEACON = 'https://static.cloudflareinsights.com/beacon.min.js';

/** The content security policy: scripts only from the site, data only from the data address, no frames. */
export function policy(dataOrigin: string, scriptHashes: string[], counted = false): string {
  return [
    "default-src 'self'",
    ["script-src 'self'", ...scriptHashes.map((hash) => `'sha256-${hash}'`), ...(counted ? [BEACON] : [])].join(' '),
    "style-src 'self'",
    `img-src 'self' data: blob: ${dataOrigin}`,
    ["connect-src 'self'", dataOrigin, ...(counted ? ['https://cloudflareinsights.com'] : [])].join(' '),
    "worker-src 'self' blob:",
    "font-src 'self'",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'none'",
    "frame-ancestors 'none'",
    'upgrade-insecure-requests',
  ].join('; ');
}

/**
 * World at War's own site, served at /world-at-war/. It writes inline styles into the HTML it builds, so it needs a
 * policy of its own. It reads only its own files.
 */
export function worldAtWarPolicy(scriptHashes: string[]): string {
  return [
    "default-src 'self'",
    ["script-src 'self'", ...scriptHashes.map((hash) => `'sha256-${hash}'`)].join(' '),
    "style-src 'self' 'unsafe-inline'",
    "img-src 'self' data: blob:",
    "font-src 'self'",
    "object-src 'none'",
    "base-uri 'self'",
    "frame-ancestors 'none'",
    'upgrade-insecure-requests',
  ].join('; ');
}

/** The SHA-256 of each inline script, as a content security policy names them. */
export function inlineScriptHashes(html: string): string[] {
  return [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(([, body]) => createHash('sha256').update(body!).digest('base64'));
}

/**
 * Cloudflare Pages' _headers file. The policy allows the counter only on a page that loads it. With World at War's page,
 * its folder drops the atlas's policy (the "!" line) and takes its own.
 */
export function headers(dataOrigin: string, html: string, worldAtWarHtml?: string): string {
  const worldAtWar = worldAtWarHtml
    ? `
/world-at-war/*
  ! Content-Security-Policy
  Content-Security-Policy: ${worldAtWarPolicy(inlineScriptHashes(worldAtWarHtml))}
`
    : '';
  return `/*
  Content-Security-Policy: ${policy(dataOrigin, inlineScriptHashes(html), html.includes(BEACON))}
  Strict-Transport-Security: max-age=31536000; includeSubDomains
  Cross-Origin-Opener-Policy: same-origin
  Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=(), usb=(), serial=(), bluetooth=()
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin

# Their names change with their contents, so a file never changes under its name. Browsers keep them, but Cloudflare's
# cache does not: just after a deployment it could store the answer of a server that did not have the new file yet.
/${CODE_DIR}/*
  Cache-Control: public, max-age=31536000, immutable
  Cloudflare-CDN-Cache-Control: no-store
${worldAtWar}`;
}

export function published(): Plugin {
  const data = process.env.VITE_DATA_URL;
  const release = process.env.VITE_RELEASE;
  // The site's token in Web Analytics, given only when building for atlasathand.com.
  const analytics = process.env.ATLAS_ANALYTICS;
  // World at War's built site (its dist/), which goes into /world-at-war/ of a published build.
  const worldAtWar = process.env.ATLAS_WORLD_AT_WAR;
  let outDir = 'dist';
  return {
    name: 'atlas-published',
    apply: 'build',
    configResolved: (config) => void (outDir = path.resolve(config.root, config.build.outDir)),
    transformIndexHtml: {
      order: 'post',
      handler: () => {
        if (!data || !release) return [];
        // Open the connection to the data while the script loads, and fetch the two files that everything waits for.
        return [
          { tag: 'link', attrs: { rel: 'preconnect', href: new URL(data).origin, crossorigin: '' }, injectTo: 'head' },
          ...['catalogue.json', 'shared.json'].map((file) => (
            { tag: 'link', attrs: { rel: 'preload', href: `${data.replace(/\/$/, '')}/${release}/${file}`, as: 'fetch', crossorigin: '' }, injectTo: 'head' as const })),
          ...(analytics
            ? [{ tag: 'script', attrs: { defer: true, src: BEACON, 'data-cf-beacon': JSON.stringify({ token: analytics }) }, injectTo: 'body' as const }]
            : []),
        ];
      },
    },
    // After the page is written, so that the policy names its inline scripts as they were finally written.
    closeBundle() {
      if (!data) return;
      const html = readFileSync(path.join(outDir, 'index.html'), 'utf8');
      if (worldAtWar) cpSync(worldAtWar, path.join(outDir, 'world-at-war'), { recursive: true });
      const worldAtWarHtml = worldAtWar ? readFileSync(path.join(worldAtWar, 'index.html'), 'utf8') : undefined;
      writeFileSync(path.join(outDir, '_headers'), headers(new URL(data).origin, html, worldAtWarHtml));
    },
  };
}
