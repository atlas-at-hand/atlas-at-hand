# Atlas at hand

**https://atlasathand.com**

A free atlas of 20,000 years of the Earth and its inhabitants. Drag the date from the last ice age to today and watch coasts, ice sheets, deserts and forests change. From 3000 BCE the map adds states, peoples and wars, and 31 historic cities can be visited street by street, from their first huts to today.

It has no accounts or adverts. Every layer names its source and how certain it is, and anyone can correct the atlas or add to it.

## Help with it

- **Something is wrong?** Use **Suggest a correction** under **About the atlas** on the site, or open a [correction](https://github.com/atlas-at-hand/atlas-at-hand/issues/new?template=correction.yml). Bring a source.
- **Know a good open data set**, such as old city plans, sea-level records or pollen? [Suggest it](https://github.com/atlas-at-hand/atlas-at-hand/issues/new?template=source.yml).
- **Want to change the code or the content?** [CONTRIBUTING.md](CONTRIBUTING.md) says how.

States, borders, peoples and wars come from World at War, in `world-at-war/`, which is also a site of its own at [atlasathand.com/world-at-war](https://atlasathand.com/world-at-war/).

## What is in this repository

- `pipeline/` turns the sources into the files the map draws (Python).
- `web/` is the site, with its own WebGL renderer (TypeScript and React).
- `sources/` holds one reviewed record per data source, with its licence.
- `content/` holds what is written by hand, one folder per city.
- `world-at-war/` is World at War, with its history and its own site.
- `docs/spec.md` is the specification.

The data are built from the sources and published separately, so they are not in the repository.

## Licence

The code is GPL-3.0 or later, with the attribution terms in [NOTICE.md](NOTICE.md). The atlas's own content is CC BY-SA 4.0. Data from others keep their sources' licences, which [NOTICE.md](NOTICE.md) and each source record list.
