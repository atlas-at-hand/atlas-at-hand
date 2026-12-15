// For tests/probe.mjs: opens a probe page, prints its browser's process id and
// profile folder as a line of JSON, then ends as argv[2] says:
//   alone  waits for a signal, with no handler of its own
//   host   waits for SIGTERM, which its own handler takes: it closes the page,
//          then exits (as tools/compare.mjs does)
//   exit   exits at once with the page still open
// Without a browser it prints { "skip": … } and exits.
import { openPage } from '../../tools/probe.mjs';

const how = process.argv[2];
let page;
try { page = await openPage(); } catch (e) {
  if (!e.message.startsWith('no browser found')) throw e;
  console.log(JSON.stringify({ skip: e.message }));
  process.exit(0);
}
if (how === 'host') process.once('SIGTERM', async () => { await page.close(); console.log(JSON.stringify({ hostClosed: true })); process.exit(143); });
console.log(JSON.stringify({ pid: page.pid, profile: page.profile }));
if (how === 'exit') process.exit(0);
setInterval(() => {}, 1000);
