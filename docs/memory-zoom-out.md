# Spec: memory that grows when the map zooms out

Written 2026-12-18. Both parts are built. Part 2 has a likely cause and a change, not yet measured in WebKit. It adds to `memory.md`, which says where the memory goes and what has been done.

## The problem

On an iPhone 15 Pro the page still reloads, after pull requests #80 to #86. The reader has had it when zooming or moving between cities, and does not recall one from only scrolling dates inside a city.

- The phone's log shows iOS closing a page at about 2,055 MB, over its limit of 2,048 MB. The phone had about 1.5 GB free, so it was that limit and not a full phone. The log does not name the site.
- A Web Inspector recording of 52 seconds (Rome, its dates, then "Go to London") ends while London loads. Safari counts at most 477 MB for the page in it. That count leaves out the GPU, so most of the rest is probably graphics memory.
- `measure-memory.mjs` shows at most 271 MB in a city. It counts only what the app asks WebGL for, so it sees neither cause below.

## Measured

WebKit 27.2 from Playwright on a Mac, as an iPhone 15 Pro, on the live site with release `2026-12-18`. London from 2.3 km in 2026, zoomed out to 510 km and back, twice. "App data" is what the app asked WebGL for. The rest is WebKit's GPU process, from `footprint`. All in MB.

| Layers | App data, before → after | GPU process, before → after | Name pictures made | IOSurfaces after |
|---|---:|---:|---:|---:|
| Ground and city | 208 → 236 | 327 → 407 | 2 | 100 |
| The same with rivers | 212 → 263 | 349 → 656 | 3 | 39 |
| All | 217 → 264 | 341 → 857 | 4,504 | 4,413 |

On the way from Rome to London, the GPU process and the page together held about 1,500 MB. The reload itself has not been reproduced on a Mac.

## 1. Names: stop making the same pictures again and again

**Cause.** In `web/src/names/nameLayer.ts`, `choose` makes the picture of a name before it knows whether the name has room. `put` then drops every picture that is not shown once there are more than `KEPT` (250). Far out there seem to be more names than that (inferred from the code, not counted), so each placement makes them again. Each picture is an `OffscreenCanvas` with a surface of its own on the GPU, which WebKit keeps until JavaScript's garbage collector runs. It sees only small objects, so it has no reason to hurry.

**Size.** About 130 MB after some 20 seconds of zooming, and still growing. Inside a city this does not happen: Rome made 11 pictures in all.

**Change.**

- Measure a name's width and height without making a picture, and keep the sizes.
- Make a picture only for a name that has found room.
- When a picture is dropped, set its canvas to 0 × 0 so that its memory goes at once. Never do so to one that is still shown.
- Drop the least recently used pictures first, instead of all that are not shown.

**Done when**

- the run above makes a few hundred pictures at most, and a second round makes almost none;
- the number of IOSurfaces stays level from round to round;
- the same names stand in the same places as before, and look the same.

**Built.** `measureName` in `nameImage.ts` measures a name, and `paintName` draws its picture only when `put` shows it. `NameLayer` keeps at most 250 pictures (`KEPT`), drops the least recently shown first and sets a dropped canvas to 0 × 0. Measured names without pictures are kept up to 5,000 (`MEASURED`). In Chromium as an iPhone 13, zooming London from 2.3 km to 690 km and back twice made 172,751 canvases before, holding up to 101 MB until garbage collection, and 30 after, holding 1.8 MB. The second round made none. The same names stood in the same places, and London at both heights, Europe in 1500 and 1200, the world in 1900 and Rome were the same pixel for pixel. Not yet measured in WebKit with `footprint`.

## 2. Rivers, borders and states: find the extra memory

**What is known.** `web/src/gl/regionLayer.ts` draws all three. Over a city it starts above 24 km, where `quiet` in `map.ts` rises from 0. From then on the GPU process holds about 245 MB more than without the layer, also after zooming back in. The app's own data explains about 30 MB of it. Turning off only the states does not help, since rivers use the same code.

**Cause.** Not known. Find it before changing anything, by leaving out one part at a time: the areas (`drawAreas`), the lines (`drawLines`), and the buffer with several samples per pixel. Two guesses to test:

- `pointLines` points the same buffers at a new offset for each group of lines, and the sides are 16-bit numbers. ANGLE may keep a converted copy for each offset.
- ANGLE may rewrite the index buffer of the areas and keep both.

**Done when** the cause is written down here, and the layer takes less than 80 MB in the GPU process, or this file says why that cannot be reached. The map's pixels stay the same.

**Likely cause, from ANGLE's source.** WebGL takes a triangle's `flat` values from its last corner, and Metal from its first. When a program has any `flat` varying, ANGLE's Metal backend rewrites the indices of every draw to make up the difference (`requiresIndexRewrite` in `ContextMtl.mm`).
- For `drawElements` it keeps the rewritten copy on the index buffer, one for each `(mode, type, first, count)` that was drawn (`getProvokingVertexConversionBuffer` in `VertexArrayMtl.mm`). It frees them only when the buffer goes.
- The areas draw several ranges of an 8 MB index buffer of 32-bit numbers. Houses draw many ranges, which change as the view moves.
- For `drawArrays`, which the instanced lines use, it builds an index buffer every frame from a pool. That fits the memory that comes while the map moves and goes at rest.
- The app's own count never sees any of these copies.

Both of the note's guesses are ruled out by the same source: ANGLE converts neither our vertex attributes at these offsets nor 16- and 32-bit indices.

**Built.** No shader has a `flat` value any more, so ANGLE has nothing to rewrite, whatever the browser offers. Each triangle has the same values at all its corners, and a value that is the same at all three interpolates to itself. Whole numbers, such as a street's kind or a surface's material and seed, pass as floats and are rounded back. This holds because:
- areas, lakes and marshes give each polygon its own corners with one shape number;
- lines, dashes, strokes, moves and walls take these values from per-instance data;
- roofs, blocks and landmarks give each face its own corners with one normal, colour and material;
- each street has one kind.

Tests in `regions.test.ts` and `city.test.ts` check this for areas, roofs and blocks, and `shaders.test.ts` fails if a shader uses `flat` again.

A first version asked for `WEBGL_provoking_vertex` instead. That helps only where the browser offers it. ANGLE's source shows the same cost elsewhere: on Windows, where Chrome, Edge and Firefox draw through Direct3D, a program with `flat` values gets a geometry shader on every draw (`usesGeometryShader` in `ProgramExecutableD3D.cpp`). Chrome on a Mac uses Metal as Safari does. Android's Vulkan has the last-vertex convention itself and costs nothing either way.

The size of the saving has not been measured. It needs `footprint` on a Mac, before and after.

## Not now: memory while the map moves

Scrolling dates or zooming adds 200 to 300 MB in the GPU process, which goes away within seconds at rest. It does not grow from round to round. Come back to it if the phone still reloads after 1 and 2.

## How to measure again

- Install Playwright's WebKit (`playwright install webkit`) and open the site as an `iPhone 15 Pro`. Chromium shows other numbers.
- Run `/usr/bin/footprint -p <pid>` on the processes `WebKit.GPU` and `WebKit.WebContent`. The lines `IOAccelerator` and `IOSurface` matter most, and so does the number of regions.
- Zoom with `wheel` events sent to the map. WebKit refuses more than 100 `history.replaceState` calls in 10 seconds, so a script cannot move the map quickly through the address.
- Count new `OffscreenCanvas` objects in an init script to see the name pictures.
- Compare runs with the layers on and off (`layers=` in the address), before and after the change.

The last check is the preview of a pull request on a real iPhone: open a city, zoom out, go to another city, and do so several times.
