# Contributing to World at War

Thank you for helping. The map covers 5,000 years of disputed history, so the
main rule is simple: **bring a source.**

## Reporting an error

**New to GitHub?** You don't need to know it to send a correction:

1. On the map, go to the war step or the year that is wrong.
2. Click **Suggest a correction**, under the step's text or at the foot of
   the page. A form opens in a new tab, with the place on the map filled in.
3. The first time, GitHub asks you to sign in or create a free account: an
   email address, a password and a user name are enough.
4. Fill in what is wrong, what it should be and your source, then click
   **Create**. You get an email when someone replies, and when the map has
   been corrected.

- **Wrong border, date, name or fact:** open a
  [correction](https://github.com/atlas-at-hand/atlas-at-hand/issues/new?template=war-correction.yml).
  Include a link to the spot on the map (the address bar holds the year or the
  war step), what is wrong, what it should be, and a source a reader can open.
- **Something on the site is broken:** open a
  [bug report](https://github.com/atlas-at-hand/atlas-at-hand/issues/new?template=bug.yml).
- **A missing war, a question or an idea:** start a
  [discussion](https://github.com/atlas-at-hand/atlas-at-hand/discussions).

Border corrections are judged against [What the map shows](README.md#what-the-map-shows).
An issue asking for a disputed territory to be shown against those rules will
be closed with a link to them. To argue for changing a rule itself, start a
discussion.

## Changing the content yourself

Wars are YAML files in `content/wars/`, and border changes are in
`content/borders/`. [CONTENT_GUIDE.md](CONTENT_GUIDE.md) describes the formats,
the tone and the sourcing rules, and has a checklist for each war.

1. Fork the repository and make a branch for your change.
2. Install Node 22 or newer, then run `npm install`. It also sets up a git
   hook (`.githooks/pre-push`) that builds and runs the tests before each
   push. It tests the files you have checked out, so it asks you to commit
   or stash changes first, and to push the branch you have checked out.
3. Make your change, then run `npm run build`. It must finish without errors
   or warnings. `npm run dev` shows the result at http://127.0.0.1:8080/.
4. Open a pull request. Keep it to one war, one region's borders or one fix,
   and say which sources you used; the template asks for both.

Write in your own words. Don't copy text from books, websites or Wikipedia;
summarise and cite them instead.

## What happens to a pull request

- The **Check** workflow builds the site with `--strict` (any warning fails),
  runs the tests, and rebuilds the atom geometry from Natural Earth to see it matches the
  committed files. A pull request can only be merged once Check passes.
- The maintainer labels it by the parts it changes (wars, borders, site, tools…).
- The maintainer reviews it: the sources first, then the wording against
  CONTENT_GUIDE.md. Expect questions about sources; that is the review, not
  a judgement of you.
- It is merged as a single commit, titled with the pull request's title, and
  goes live on the site within a few minutes.

## Battle sites

Each battle site is its own repository, `waw-battle-<id>`, with its own issues
and contributing guide; the code they share is in
[waw-battle-template](https://github.com/matsakelarsson/waw-battle-template).
Here you only change which war step opens a battle (`content/battles.yaml`).

Every battle, sea battle and siege on the map can get a site. To build one,
[claim it](https://github.com/atlas-at-hand/atlas-at-hand/issues/new?template=claim-battle.yml):
once the claim is accepted, the battle gets its repository and you get write
access to it. With Claude Code, the
[World at War plugin](https://github.com/matsakelarsson/waw-claude-plugin)
helps you find a battle, claim it and build it.

## Conduct

Argue with sources, not nationality. The [code of conduct](CODE_OF_CONDUCT.md)
says what is not accepted, what happens, and how to report it.

## Security

If you find a way to make the site run code or show content it shouldn't,
please [report it privately](https://github.com/atlas-at-hand/atlas-at-hand/security/advisories/new)
instead of opening an issue. [SECURITY.md](SECURITY.md) says what to report.

## Licence

World at War is licensed under the GNU GPL v3.0 or later, with the
attribution terms in [NOTICE.md](NOTICE.md). By submitting a contribution you
agree that it is licensed under the same terms.
