// The headless browser of tools/probe.mjs (and so of tools/compare.mjs) is
// gone, with its profile folder, however the program that opened it ends.
// Needs a browser ($BROWSER, Brave or Chrome); skipped without one.
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { existsSync, readFileSync, rmSync } from 'node:fs';
import { join } from 'node:path';
import { ROOT } from '../tools/lib.mjs';

const CHILD = join(ROOT, 'tests', 'fixtures', 'probe-child.mjs');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
/** Whether any process of the group `pid` leads (the browser and its helpers) is still running. */
const groupAlive = (pid) => { try { process.kill(-pid, 0); return true; } catch (e) { return e.code === 'EPERM'; } };

/** Runs the child as `how`; once it has opened its page, sends SIGTERM unless it exits by itself. */
async function run(how) {
  const child = spawn(process.execPath, [CHILD, how], { stdio: ['ignore', 'pipe', 'inherit'] });
  const lines = [];
  const exited = new Promise((r) => child.once('exit', (code, signal) => r({ code, signal })));
  let buffer = '';
  child.stdout.on('data', (d) => {
    buffer += d;
    for (let i; (i = buffer.indexOf('\n')) >= 0; buffer = buffer.slice(i + 1)) {
      const line = JSON.parse(buffer.slice(0, i));
      lines.push(line);
      if (line.pid && how !== 'exit') child.kill('SIGTERM');
    }
  });
  const end = await exited;
  const opened = lines.find((l) => l.pid);
  // The browser is killed at once, and gone a moment later.
  if (opened) for (let i = 0; i < 30 && groupAlive(opened.pid); i++) await sleep(100);
  return { ...end, lines, opened };
}

for (const [how, said] of [
  ['alone', 'a signal ends a program with no handler of its own'],
  ['host', "a program's own signal handler closes the page"],
  ['exit', 'a program exits with the page still open'],
]) {
  // Longer than openPage's START_TIMEOUT, so that a slow start fails with its own message.
  test(`no browser is left when ${said}`, { timeout: 120e3 }, async (t) => {
    const r = await run(how);
    if (r.lines[0]?.skip) { t.skip(r.lines[0].skip); return; }
    // A failing case leaves the browser running: the test removes it, so that it does not leak too.
    t.after(() => {
      if (!r.opened) return;
      try { process.kill(-r.opened.pid, 'SIGKILL'); } catch {}
      rmSync(r.opened.profile, { recursive: true, force: true });
    });
    assert.ok(r.opened, `the page did not open (exit ${r.code ?? r.signal})`);
    if (how === 'host') assert.ok(r.lines.some((l) => l.hostClosed), "the program's own handler did not run");
    assert.equal(r.code, how === 'exit' ? 0 : 143);
    assert.ok(!groupAlive(r.opened.pid), `browser ${r.opened.pid} still running`);
    assert.ok(!existsSync(r.opened.profile), `profile ${r.opened.profile} left behind`);
  });
}

// The battle sites' probe shares openPage; where the template is checked out
// next to this repository (not in CI), the two must not drift apart.
test("openPage is the same as the battle template's", (t) => {
  const template = join(ROOT, '..', 'waw-battle-template', 'tools', 'probe.mjs');
  if (!existsSync(template)) { t.skip('no waw-battle-template next to this repository'); return; }
  const shared = (file) => {
    const s = readFileSync(file, 'utf8'), from = s.indexOf('const sleep = (ms)'), to = s.indexOf('// ── End of the shared part. ──');
    assert.ok(from >= 0 && to > from, `${file}: no shared part between its markers`);
    return s.slice(from, to);
  };
  assert.equal(shared(template), shared(join(ROOT, 'tools', 'probe.mjs')),
    'tools/probe.mjs and ~/projects/waw-battle-template/tools/probe.mjs differ in their shared part: change both alike');
});
