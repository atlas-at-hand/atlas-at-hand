// What a published build adds for Cloudflare Pages: the headers of every page, and hints that let the browser reach the
// data sooner. Only a build with VITE_DATA_URL is published (.github/workflows/deploy.yml); the dev server needs none.
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import type { Plugin } from 'vite';

/** The content security policy: scripts only from the site, data only from the data address, no frames. */
export function policy(dataOrigin: string, scriptHashes: string[]): string {
  return [
    "default-src 'self'",
    `script-src 'self' ${scriptHashes.map((hash) => `'sha256-${hash}'`).join(' ')}`,
    "style-src 'self'",
    `img-src 'self' data: blob: ${dataOrigin}`,
    `connect-src 'self' ${dataOrigin}`,
    "worker-src 'self' blob:",
    "font-src 'self'",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'none'",
    "frame-ancestors 'none'",
    'upgrade-insecure-requests',
  ].join('; ');
}

/** The SHA-256 of each inline script, as a content security policy names them. */
export function inlineScriptHashes(html: string): string[] {
  return [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(([, body]) => createHash('sha256').update(body!).digest('base64'));
}

/** Cloudflare Pages' _headers file. */
export function headers(dataOrigin: string, html: string): string {
  return `/*
  Content-Security-Policy: ${policy(dataOrigin, inlineScriptHashes(html))}
  Strict-Transport-Security: max-age=31536000; includeSubDomains
  Cross-Origin-Opener-Policy: same-origin
  Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=(), usb=(), serial=(), bluetooth=()
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin

# Their names change with their contents, so a file never changes under its name.
/assets/*
  Cache-Control: public, max-age=31536000, immutable
`;
}

export function published(): Plugin {
  const data = process.env.VITE_DATA_URL;
  const release = process.env.VITE_RELEASE;
  let outDir = 'dist';
  return {
    name: 'atlas-published',
    apply: 'build',
    configResolved: (config) => void (outDir = path.resolve(config.root, config.build.outDir)),
    transformIndexHtml: {
      order: 'post',
      handler: () => {
        if (!data || !release) return [];
        // Open the connection to the data while the script loads, and fetch the catalogue, which everything waits for.
        return [
          { tag: 'link', attrs: { rel: 'preconnect', href: new URL(data).origin, crossorigin: '' }, injectTo: 'head' },
          { tag: 'link', attrs: { rel: 'preload', href: `${data.replace(/\/$/, '')}/${release}/catalogue.json`, as: 'fetch', crossorigin: '' }, injectTo: 'head' },
        ];
      },
    },
    // After the page is written, so that the policy names its inline scripts as they were finally written.
    closeBundle() {
      if (!data) return;
      const html = readFileSync(path.join(outDir, 'index.html'), 'utf8');
      writeFileSync(path.join(outDir, '_headers'), headers(new URL(data).origin, html));
    },
  };
}
