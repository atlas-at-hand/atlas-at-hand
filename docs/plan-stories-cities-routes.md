# Plan: cities, routes, battles and events, open to everyone

Written 2026-12-20, after `docs/plan-webgl-and-world-at-war.md` was done. The owner chose the four priorities and the way of working.

## Goal

A very detailed map of the places of history, which anyone can correct and add to: **like Wikipedia, but an atlas**.

**The end goal**, long after everything else in this plan: an editor who wants to change something argues the case with a language model, which asks for reasons and sources before the change goes in. Nothing is built for it yet.

## The way of working

Fill the atlas fast and show what it can be. Readers who find something wrong then correct it, and a correction brings a source.

- **Drafts are welcome, and say so.** A text, date or place that nobody has checked against its sources is marked as a draft where readers see it, with a link to correct it. Once someone has checked it, the mark goes.
- **A draft never invents a source.** It may have none, and then it says that. A made-up citation looks checked, so nobody would correct it.
- **Roads are estimated rather than left out.** This holds for roads between places and for streets in cities, at every date. Where no source gives a course or a date, the atlas estimates it and says so, because a network with patches missing misleads more than an estimate does. The cities built before 2026-12-20 have not been gone through for this yet.
- **A road shows for as long as it was used.** It goes when it was grown over, when people stopped using it, or when a larger road took its place, and not when the state that built it fell. Where no source gives that date, it is estimated like the rest. For Roman roads, `content/roads/end_of_use.yaml` holds the years of each region, and anyone with a source can correct them.
- **A change needs a source** that a reader can open. The history of every change is kept, so a bad one can be taken back.
- **Data sets still need a licence** that lets the atlas publish what it makes from them (the skill `source-import`). That is about rights, not quality, so it has no draft stage.

## Priorities

1. **The 500 most iconic cities.** 70 exist. A list is drafted from population through time, capitals and balance between regions, and the owner approves it. Each city gets its history first (stages, names, population, outlines) and then its 3D ground, starting with those where a battle or an event takes place.
2. **Trade routes and roads.** Roman roads come first, from Itiner-e (CC BY 4.0 on itiner-e.org; its copy on Zenodo names no licence): 299,171 km, of which 2.7% is certain, 89.8% conjectured and 7.4% hypothetical. Most have no date, so they show from when Rome took their ground until the estimated end of their use, which the panel says. Viabundus has the roads of northern Europe from 1350 to 1650. The roads of today come from GRIP4, which has no dates, so the atlas estimates when each was built: from dated roads of OpenHistoricalMap, from the end of the older road under it, or from when its region built its roads (`content/roads/built.yaml`). Other routes, such as the Silk Road and those of the Indian Ocean and the Sahara, have no open data set that we know of and are drawn by hand.
3. **Battles, sieges and sea battles.** World at War lists 5,617, and 15 have a site of their own. Each gets what its sources can carry: minute by minute, or three to six phases, or a text at its marker.
4. **Events**, a new category played out like a battle: the Ides of March, the Peasants' Revolt, the flight to Varennes, Jack the Ripper, Pompeii. Where accounts disagree, the story says so.

Battles and events are both **stories**: places, people and units that move through timed moments, with sources. One player in the atlas shows both, on the atlas's own ground and cities. Each story is a folder of data in this repository, not a repository with its own copy of the code.

## Everything is written once

Cities, battles, events, explorations, people and routes meet all the time. Caesar's murder belongs to Rome, to Caesar's life and to the events. Magellan's death at Mactan is a battle and a moment of a voyage. So nothing is written twice:

- **Things** are places, people, states, ships and routes. Each has one record and one lasting id, in one folder.
- **Happenings** are what took place: a battle, a murder, a landing, an eruption. Each has one record with its time, place, text and sources. It names the things that took part by their ids.
- **Stories** are only an order of happenings, plus what is the story's own, such as the journeys between them. A war, a voyage, a life and the history of a city are all stories, and one happening can be in many.
- **Kinds are labels, not folders with formats of their own.** Battle, event and exploration say how to find and filter a happening. They share one format, one player, one search and one form for corrections, so a correction shows everywhere at once.
- **Pages collect by themselves.** A city lists what happened there, and a person lists what they took part in, because the happenings name them.
- **The ground is shared.** A happening in Rome plays on the city that exists, and a voyage follows a route that other stories can use.
- **A check in CI** fails when an id does not exist, and warns when two happenings of the same kind lie close in place and time.

World at War already does this for commanders: a commander's story takes the steps of every war that names them and adds only the trips between (`web/src/wars/stories.ts`). The story player makes that rule hold for all of it, and the 5,617 battles keep their ids. This comes before any event or exploration is written, because moving them later costs more.

## Order of work

What is left to do, with priorities, is in `docs/backlog.md`. The steps below are how the first parts build on each other.

1. **Releases share unchanged files**, so that the free storage lasts.
2. **Roman roads** on the map.
3. **One format for things, happenings and stories, and the story player**, with the Ides of March in 3D Rome as the first event.
4. **The 15 battles** move into it, starting with Lützen.
5. **Open to everyone:** the draft mark, one form for adding and correcting from the map, previews for pull requests from forks, a guide to running the site on the published data, and reviewers for regions. Then the call for contributors.
6. **Cities, battles and events** side by side. The map of all towns grows from the list of cities, with Pleiades (ancient places, CC BY 3.0) and Buringh (European towns from 700 to 2000, CC0) as first sources to review.

## Storage

Cloudflare R2 is free up to 10 GB, and then costs $0.015 per GB a month (checked 2026-12-20). A city takes 18 MB on average and everything else 0.9 GB, so 500 cities come to about 9.8 GB in one release. Zenodo and GitHub Releases can hold source files and old releases for free. Cloudflare's Project Alexandria gives credits to open-source projects and is worth applying to.

## Open questions

- **Changing the atlas without a GitHub account.** Today every correction needs one, which most readers do not have. A form on the site would need a small server function and protection against spam, and the atlas has no server so far.
- **Who may approve a change**, and how someone becomes a reviewer.
- **Which 500 cities.**
