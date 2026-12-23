import { createHash } from 'node:crypto';
import { describe, expect, it } from 'vitest';
import { BEACON, headers, inlineScriptHashes } from '../published';

describe('the headers of a published build', () => {
  const html = '<head><script>document.documentElement.dataset.theme = "dark";</script><script type="module" src="/app/a.js"></script></head>';
  const text = headers('https://data.example.org', html);

  it('lets the inline script run by its hash, and no other', () => {
    const hash = createHash('sha256').update('document.documentElement.dataset.theme = "dark";').digest('base64');
    expect(inlineScriptHashes(html)).toEqual([hash]);
    expect(text).toContain(`script-src 'self' 'sha256-${hash}';`);
    expect(text).not.toContain('unsafe-inline');
  });

  it('loads data only from the data address, and is never framed', () => {
    expect(text).toContain("connect-src 'self' https://data.example.org;");
    expect(text).toContain("frame-ancestors 'none'");
  });

  it('allows the visit counter only on a page that loads it', () => {
    expect(text).not.toContain('cloudflareinsights');
    const counted = headers('https://data.example.org', `${html}<script defer src="${BEACON}" data-cf-beacon="{}"></script>`);
    expect(counted).toContain(`script-src 'self' 'sha256-`);
    expect(counted).toMatch(/script-src [^;]* https:\/\/static\.cloudflareinsights\.com\/beacon\.min\.js;/);
    expect(counted).toContain("connect-src 'self' https://data.example.org https://cloudflareinsights.com;");
  });

  it('keeps the app’s files for a year, since their names change with them', () => {
    expect(text).toMatch(/\/app\/\*\n {2}Cache-Control: public, max-age=31536000, immutable\n {2}Cloudflare-CDN-Cache-Control: no-store/);
  });

  it('gives World at War its own policy, in place of the atlas’s', () => {
    expect(text).not.toContain('/world-at-war/');
    const both = headers('https://data.example.org', html, '<script>let theme = 1;</script><script src="app.js" type="module"></script>');
    const hash = createHash('sha256').update('let theme = 1;').digest('base64');
    const [, own] = both.split('/world-at-war/*\n');
    expect(own).toMatch(/^ {2}! Content-Security-Policy\n {2}Content-Security-Policy: default-src 'self'; script-src 'self' 'sha256-/);
    expect(own).toContain(`'sha256-${hash}'`);
    expect(own).toContain("style-src 'self' 'unsafe-inline';");
    expect(own).not.toContain('data.example.org');
  });
});
