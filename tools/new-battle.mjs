// Gives a claimed battle its repository: run by the owner, with the owner's
// gh login, when a "Claim a battle" issue is accepted (CONTENT_GUIDE "Battles").
//
//   node tools/new-battle.mjs <issue> [id] [--dry-run]
//
// The id comes from the issue's "Battle id" field unless given; it must be on
// the battle list (tools/battle-list.mjs) and not claimed yet. Then, as
// matsakelarsson:
//   1. creates matsakelarsson/waw-battle-<id> from waw-battle-template, public,
//      with Pages built by GitHub Actions
//   2. applies the battle settings (the template's tools/repo-settings.mjs:
//      main takes changes by pull request with the build passing)
//   3. invites the issue's author as a collaborator with write access
//   4. clones it next to this repository, puts the battle's id, name, war and
//      step into its battle.yaml (the rest stays the template's sample), syncs
//      it from the template (its README, contributing guide and issue forms
//      name the battle), commits and pushes; `sync.mjs --all` then keeps it
//      up to date
//   5. adds it to content/battles.yaml with status: building (no button on the
//      map yet), and answers the issue with what to do next, labelled building
// It leaves content/battles.yaml for you to commit and push.
// --dry-run says what it would do and changes nothing.
import { execFileSync } from 'node:child_process';
import { appendFile, readFile, writeFile } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { dirname, join } from 'node:path';
import YAML from 'yaml';
import { CONTENT, ROOT, listFiles, readYAML } from './lib.mjs';
import { battleList } from './battle-list.mjs';

// The battles and their template are Mats's repositories; World at War itself is the organisation's.
const OWNER = 'matsakelarsson', SITE_OWNER = 'atlas-at-hand', SITE_REPO = 'world-at-war', TEMPLATE = 'waw-battle-template';
const PLUGIN = 'https://github.com/matsakelarsson/waw-claude-plugin';
const args = process.argv.slice(2);
const dry = args.includes('--dry-run');
const [issue, givenId] = args.filter((a) => !a.startsWith('--'));
if (!/^\d+$/.test(issue ?? '')) {
  console.error('usage: node tools/new-battle.mjs <issue number> [battle id] [--dry-run]');
  process.exit(2);
}

const token = execFileSync('gh', ['auth', 'token', '--user', OWNER], { encoding: 'utf8' }).trim();
const env = { ...process.env, GH_TOKEN: token };
const gh = (...a) => execFileSync('gh', a, { env, encoding: 'utf8', stdio: ['pipe', 'pipe', 'pipe'] }).trim();
const step = async (what, run) => { console.log(`${dry ? 'would ' : ''}${what}`); if (!dry) await run(); };
const fail = (message) => { console.error(message); process.exit(1); };

// The claim.
const claim = JSON.parse(gh('issue', 'view', issue, '--repo', `${SITE_OWNER}/${SITE_REPO}`, '--json', 'author,body,labels,state,url'));
if (claim.state !== 'OPEN') fail(`Issue ${issue} is closed.`);
if (!claim.labels.some((l) => l.name === 'battle-claim')) fail(`Issue ${issue} is not a battle claim (no battle-claim label).`);
const field = (label) => claim.body.match(new RegExp(`### ${label}\\s+([^\\n]+)`))?.[1].trim();
const id = givenId ?? field('Battle id');
const login = claim.author.login;
if (!id || id === '_No response_') fail(`Issue ${issue} gives no battle id: find it (CONTENT_GUIDE "Battles") and pass it after the issue number.`);

// The battle, from the list as the content gives it now.
const wars = [];
for (const f of await listFiles(join(CONTENT, 'wars'), '.yaml')) wars.push(await readYAML(join(CONTENT, 'wars', f)));
const battlesFile = join(CONTENT, 'battles.yaml');
const claimed = (await readYAML(battlesFile)) || [];
const battle = battleList(wars, claimed).find((b) => b.id === id);
if (!battle) fail(`${id} is not on the battle list: check the id, or the marker's name and date in its war.`);
if (battle.status !== 'open') fail(`${id} is ${battle.status} already.`);
const repo = `waw-battle-${id}`;
const war = wars.find((w) => w.id === battle.war);
console.log(`${battle.name} (${battle.date}), ${war.name} step ${battle.step}, for ${login}: ${OWNER}/${repo}`);

await step(`create ${OWNER}/${repo} from ${TEMPLATE}`, () => {
  gh('repo', 'create', `${OWNER}/${repo}`, '--public', '--template', `${OWNER}/${TEMPLATE}`,
    '--description', `The ${battle.name.replace(/^the /i, '')}, ${battle.date}, minute by minute: part of World at War`);
  // A repository made from a template gets its files a moment later.
  for (let i = 0; ; i++) {
    try { gh('api', `repos/${OWNER}/${repo}/branches/main`); break; } catch { if (i === 30) fail('Its main branch did not appear.'); }
    execFileSync('sleep', ['2']);
  }
  gh('api', '-X', 'POST', `repos/${OWNER}/${repo}/pages`, '-f', 'build_type=workflow');
});
const template = join(dirname(ROOT), TEMPLATE);
await step('apply the battle settings', () => execFileSync('node', [join(template, 'tools/repo-settings.mjs'), repo], { env, stdio: 'inherit' }));
await step(`invite ${login} with write access`, () => gh('api', '-X', 'PUT', `repos/${OWNER}/${repo}/collaborators/${login}`, '-f', 'permission=push'));
const clone = join(dirname(ROOT), repo);
await step(`clone it to ${clone}, name the battle in it, sync it from the template, commit and push`, async () => {
  if (!existsSync(clone)) execFileSync('git', ['clone', '-q', `git@github.com:${OWNER}/${repo}.git`, clone], { stdio: 'inherit' });
  await startBattle(clone, battle);
  execFileSync('node', [join(template, 'tools/sync.mjs'), clone], { cwd: template, stdio: 'inherit' });
  const run = (cmd, ...a) => execFileSync(cmd, a, { cwd: clone, stdio: 'inherit' });
  run('npm', 'ci', '--silent');
  run('git', 'add', '-A');
  run('git', 'commit', '-q', '-m', `Start the ${battle.name.replace(/^the /i, '')}: its id, name and war step\n\nThe rest of battle.yaml is still the template's sample.`);
  run('git', 'push', '-q');
});
await step('add it to content/battles.yaml as building', async () => {
  const text = await readFile(battlesFile, 'utf8');
  await appendFile(battlesFile, (text.endsWith('\n') ? '' : '\n') + YAML.stringify([{ id, name: battle.name, war: battle.war, step: battle.step, status: 'building' }]));
});
/** Puts the battle's id, name, war and step into a new battle's battle.yaml (the template's sample). */
async function startBattle(dir, { id, name, war, step: at }) {
  const file = join(dir, 'battle.yaml');
  let text = await readFile(file, 'utf8');
  for (const [key, value] of [['id', id], ['name', JSON.stringify(name)], ['war', war], ['step', at]]) {
    const line = new RegExp(`^${key}:.*$`, 'm');
    if (!line.test(text)) throw new Error(`${file}: no ${key} line`);
    text = text.replace(line, `${key}: ${value}`);
  }
  await writeFile(file, text);
}

const site = `https://github.com/${OWNER}/${repo}`;
await step(`answer issue ${issue} and label it building`, () => {
  gh('issue', 'comment', issue, '--repo', `${SITE_OWNER}/${SITE_REPO}`, '--body', `Thank you, ${battle.name} is yours to build: ${site}

1. Accept the invitation to the repository: ${site}/invitations
2. Its README.md and BATTLES.md say how a battle is made, and CONTENT_GUIDE.md in World at War how it is written. With Claude Code, the World at War plugin guides you through it: ${PLUGIN}
3. Work on a branch and open pull requests. Each is built, checked and reviewed before it goes live at https://${OWNER}.github.io/${repo}/ (until then it shows the template's sample battle).

When the battle is done, it gets a "Watch the battle" button on [its step of the map](https://${SITE_OWNER}.github.io/${SITE_REPO}/#/war/${battle.war}/${battle.step}), and this issue is closed.`);
  gh('issue', 'edit', issue, '--repo', `${SITE_OWNER}/${SITE_REPO}`, '--add-label', 'building');
});
console.log(dry ? 'Nothing changed.' : 'Done. Commit and push content/battles.yaml; the issue stays open until the battle is live.');
