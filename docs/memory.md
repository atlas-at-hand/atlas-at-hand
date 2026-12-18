# Memory on phones

Written 2026-12-18. On an iPhone the atlas reloaded itself again and again, most often in a city. iOS closes a page whose memory grows too large, and the browser then loads it again. Every browser on an iPhone uses Safari's engine, WebKit, so Brave and Chrome do the same.

This file says where the memory goes, what has been done, and what to do next, largest saving first. Measure again after each change and update the numbers here.

## How to measure

`web/scripts/measure-memory.mjs` lists everything the map holds on the GPU on a phone-sized screen: each texture, buffer and renderbuffer, by the size its format needs and by the functions that made it, in five views (the world after six dates, the world in 1943 with a war, Rome close up, Paris from 12 km, Constantinople). Its first lines say how to run it. It cannot see copies that the browser keeps of its own (see [What Safari does](#what-safari-does)), and nothing here runs on a real iPhone: the last check is always the preview of a pull request on a phone.

The page's own JavaScript is small: a heap snapshot in Constantinople holds 35 MB, 11 MB of it in typed arrays, and the two workers about 10 MB together. Almost all the memory is on the GPU.

## Where it goes

On a phone, with the caches of pull request #80, in MB:

| | The world after six dates | Constantinople in 1600 |
|---|---:|---:|
| Terrain heights, 48 tiles (R16F) | 27 | 27 |
| Satellite picture, 24 tiles (RGBA8) | 27 | 27 |
| Date grids, 2160 × 1080 with mipmaps (RG16F) | 43 | 37 |
| Landscape overview and its colour grids (RGBA8) | 18 | 18 |
| Shares of ice (RG16F) | 6 | 6 |
| Peoples' marks, 4 × 1440 × 720 (RGBA8) | 14 | 14 |
| States: meshes | 11 | 33 |
| States: render targets and their 4 × multisampled buffer | 15 | 15 |
| City: pictures of codes, 2048 × 2048 (RGBA8) | | 67 |
| City: heights of the ground (R16F) | | 6 |
| City: houses (vertices and 32-bit indices) | | 98 |
| City: landmarks and streets | | 55 |
| City: render target, 4 × multisampled colour and depth, shadow map | | 27 |
| **Total** | **160** | **434** |

## Done

Pull request #80, on touch screens only unless said otherwise:

- 48 terrain and 24 satellite tiles instead of 96 and 48; 6 date grids instead of 15; a shadow map of 1024 instead of 2048 cells.
- Houses stay within their room on every device, nearest first; phones have 96 MB.
- The city's pictures are decoded and sent to the GPU one at a time.

The total fell from 263 to 183 MB on the world view and from 585 to 465 MB at most in a city.

## To do

Largest saving first, by what the measuring script sees; item 4 is about peaks it cannot see. "All" means every device, "phones" touch screens only. Aim for about 300 MB in a city and 150 MB on the world view on a phone, to leave room for WebKit's own copies and for older iPhones.

1. **Landmarks of the shown age only (all).** Only 16 to 41% of the landmark corners on the GPU stand in the year shown: 37% of Constantinople's 47 MB in 1600, 41% of Paris's 15 MB in 2000, 16% of Rome's 14 MB in 120. Sort the solids by age in the worker, as the houses already are (`AGES` in `src/city/tiles.ts`), and upload only the groups of the shown date and its neighbours, dropping the others. Saves about 30 MB in Constantinople. A date slider running fast must not upload and drop the same group again and again.
2. **The earlier shores only when shown (all).** Each `shores-N.webp` holds three earlier waters, one per colour, and is 17 MB on the GPU. Paris in 2000 shows none of its two, and Constantinople in 1600 one of its two. Upload a shores picture when the date falls in its ages. Saves 17 to 34 MB.
3. **The city's pictures of codes at half size on phones.** `cover`, `land` and the shores at 1024 instead of 2048 cells: 67 MB become 17 in Paris and Constantinople. Banks, parks and the years of building then have cells of 26 m instead of 13. `cover` holds codes and must be shrunk by picking, not averaging, cells. Look at the cities on a phone afterwards.
4. **Loading without peaks (all).** iOS kills on the memory of the moment, and loading a city makes several full-size copies of each picture (see below). Make the city's textures with `texStorage2D` and fill them with `texSubImage2D`, so that ANGLE does not create each one twice; send the heights as half floats (`Uint16Array`, `HALF_FLOAT`) instead of `Float32Array`; and spread the uploads of pictures and house tiles over frames. The saving does not show in the measuring script, only on a phone.
5. **A guard against the reload loop (all).** Nothing warns the page before iOS kills it. Write a flag to `sessionStorage` on entering a city and clear it on `pagehide`; if the page loads with the flag still set, it was killed, so start with smaller rooms for houses and tiles, and say so. This does not save memory, but it stops a phone from reloading again and again.
6. **The states' meshes of one detail only (all).** `RegionLayer` keeps every detail level it has loaded (`meshes`), so a city view holds both the world's and the city's: 33 MB instead of 11. Keep the level in use and drop the others once it has loaded. A vertex is 5 floats, the point on the sphere and its longitude and latitude; the shader can work out one from the other, which makes it 2 or 3 floats. Its shape number (`vertexAttribIPointer(2, 1, UNSIGNED_SHORT, 0, 0)` in `regionLayer.ts`) is 2 bytes, which ANGLE copies into 4 bytes per vertex: pad it or merge it into another attribute.
7. **Fewer multisampled buffers on phones.** The states and the city each draw into their own target with 4 samples, fully allocated: 30 MB together. Two samples on phones, or one target that both share, save 10 to 15 MB. The edges get a little rougher.
8. **Compressed tiles (all).** The satellite tiles are a picture and could be ETC2 or ASTC, which every iPhone has: 27 MB become 7 on a phone and 53 become 13 on a computer. Their opacity holds the years of dams, which would first move to a texture of their own. The terrain tiles' heights could be EAC R11, a quarter of R16F, if its error near the coasts is small enough; check with `atlas.gl_check`. Both need the pipeline to write the new files and a new release.
9. **The peoples' marks at half size on phones.** Four pictures of 1440 × 720 (14 MB) hold soft, blurred marks, which look the same at 720 × 360. Saves 10 MB.
10. **The landscape's overview at half size on phones.** It is drawn only when the map is zoomed out, where 1080 × 540 cells cover a phone's screen as well as 2160 × 1080. Saves 9 MB.
11. **16-bit indices (all).** Houses, streets and states use 32-bit indices. On Apple's GPUs those are native, so only the indices themselves would shrink: 18 MB to 9 in Constantinople. 20 of 180 house groups in Paris, Constantinople, Rome, Tokyo and London have more than 65,535 corners (the most 269,080), and the streets 366,309, so those must first be cut into parts.
12. **Fewer terrain tiles on phones, if a view needs fewer.** First count the most tiles a phone view asks for, tilted over a city too; if 32 do, that saves 9 MB, and as much for the satellite picture at 16.
13. **The date grids at half size on phones.** They are ICE-7G_NA's 1-degree grid interpolated to 10 arc-minutes, with ice edges shaped by the relief. At 20 arc-minutes they save about 28 MB, but the ice edges get coarser. Check with `atlas.gl_check` and pictures before deciding.
14. **The names' canvas at the map's pixel ratio.** `nameLayer.ts` draws at the screen's full ratio, 3 on an iPhone, where the map stops at 2 (`MAX_PIXEL_RATIO`): 5.6 MB instead of 2.5, and WebKit keeps spare copies of a canvas for the screen.
15. **Simpler distant houses (all).** Far houses drawn as blocks instead of each house would let the room for houses shrink without leaving holes, as Paris from 12 km now shows. The largest piece of work here.

## Not worth doing

- **Compressing the city's pictures.** They hold codes and distances, which a lossy format would change.
- **Rewriting in WebAssembly or WebGPU.** The memory is GPU data, which takes the same room in any language or API, and the JavaScript is already small.

## What Safari does

From WebKit's source (main, 2026-12-17) and Apple's engineers; iOS may lag the source.

- **One limit for everything.** WebGL runs in Safari's GPU process since iOS 16, but ANGLE marks every texture and buffer as the page's own, so GPU memory, JavaScript, workers, decoded pictures and canvases count together against the page's limit. An Apple engineer gives 2 to 3 GB "depending on the device model" ([webgl-dev-list](https://groups.google.com/g/webgl-dev-list/c/gJ8qeoiiTuc)); WebKit's `MemoryFootprintMonitor.cpp` says 1.5 GB soft and 2 GB hard on iOS, lower on iPhones with less memory ([bug 277848](https://bugs.webkit.org/show_bug.cgi?id=277848)). iPhones 11, 13 and SE were killed near 1.98 GB ([bug 291677](https://bugs.webkit.org/show_bug.cgi?id=291677)). There is no table by model.
- **No warning.** Over the limit, iOS ends the page's process and the browser loads the page again; `webglcontextlost` does not fire first ([bug 300782](https://bugs.webkit.org/show_bug.cgi?id=300782)). Safari has no `deviceMemory`, `performance.memory` or memory pressure event, and reports "Apple GPU" and 4 cores on every iPhone, so a page cannot tell one iPhone from another.
- **Copies the measuring script does not see.** A texture made with `texImage2D` is first created level by level and then copied into its final storage, so it briefly takes twice its size; `texStorage2D` does not. An `ImageBitmap` holds 4 bytes per pixel until `close()`, and `texImage2D` from it goes through a copy on the CPU and the IPC channel. A `Float32Array` for an R16F texture crosses as 4 bytes per texel. Vertex attributes of 1 or 2 bytes at an offset or stride not a multiple of 4 get a widened copy. 32-bit indices are native, and Apple GPUs keep no shadow copies of buffers.
- **Formats.** R16F and RG16F take 2 and 4 bytes as they should; RGB8 becomes RGBA8. Multisampled renderbuffers are allocated in full. ASTC and ETC2/EAC are on practically every iPhone ([web3dsurvey](https://web3dsurvey.com/webgl/extensions/WEBGL_compressed_texture_astc)).
- **Canvases.** The old total limit on canvases is gone since Safari 17; they count against the page's limit like everything else.
- **Others.** Mapbox added `maxTileCacheSize` after crashes on iOS ([mapbox-gl-js #4052](https://github.com/mapbox/mapbox-gl-js/issues/4052)), and three.js users fixed reloads by taking a shadow map from 4096 to 2048 cells. MapLibre sees its memory grow by 120 to 250 MB with each reload on iOS 18.4 ([maplibre-gl-js #7667](https://github.com/maplibre/maplibre-gl-js/issues/7667)).

The atlas's steady state on a phone, about 450 MB on the GPU and 50 to 100 MB of JavaScript in a city, is well under 1.5 GB. So either the peaks of loading and WebKit's copies make up the difference, or an older iPhone has a lower limit. A `JetsamEvent` report from the phone (Settings, Privacy & Security, Analytics & Improvements, Analytics Data) would say how large the page was when it was killed.
