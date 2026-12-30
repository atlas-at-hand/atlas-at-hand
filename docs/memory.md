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

The reload guard and the globe's own layers, measured with `measure-memory.mjs` (iPhone 13 and a 1400 × 900 window in Chromium):

- **A guard against the reload loop (all).** `src/gl/phone.ts` writes a flag to `sessionStorage` while a map holds a city and the page is on screen. Reloading, the back button and closing the tab fire `pagehide`, which clears it, and `pageshow` sets it again when the back-forward cache brings the page back. Switching to another tab or app clears it too, since iOS often closes pages that are not on screen. If the page starts with the flag set, the browser closed it in a city, and for 30 minutes after that the map counts as a phone (`LIGHT`) and keeps less: 48 MB of houses instead of 96, 32 terrain tiles instead of 48 and 16 satellite tiles instead of 24 (18 MB), and 4 date grids instead of 6. A note on the map says so for 12 seconds.
- **The states' meshes of one detail only (all).** `RegionLayer` drops the other levels once the one in use has loaded. A vertex is its longitude and latitude, and the shaders work out the point on the globe; the shape numbers go up as 4 bytes, which ANGLE would make of 2 anyway. 6.6 MB instead of 10.8 on the world view and 14.5 instead of 32.8 in a city, on every device. Computers draw the same pixels as before.
- **Fewer multisampled buffers on phones.** The states and the city draw with 2 samples per pixel instead of 4: 15 MB instead of 30 in a city.
- **The peoples' marks at half size on phones.** They are blurred at 720 × 360, as coarse as they are painted: 4.1 MB instead of 13.5.
- **The landscape's overview at half size on phones.** Phones load only the 1080 × 540 overview of the satellite picture, and where the finer one showed, its tiles load in the room they have anyway: 3.1 MB instead of 12.4. A flat map held sideways from about 16,000 km asks for up to 45 such tiles, so there the furthest 21 show the coarse overview.
- **The names' canvas at the map's pixel ratio.** `pixelRatio()` in `src/gl/view.ts` caps both at 2: on an iPhone 780 × 796 pixels instead of 1170 × 1194, 2.5 MB instead of 5.6. The measuring script does not see canvases. The letters stay sharp.

On the phone the total fell from 160 to 132 MB on the world view, from 144 to 116 MB in 1943, from 305 to 260 MB in Rome, from 408 to 357 MB in Paris and from 434 to 382 MB in Constantinople. On the computer the states' meshes take 4 MB less on the world view and 18 MB less in a city.

The city's houses and streets, measured the same way:

- **16-bit indices (all).** `readTile` in `src/city/tiles.ts` starts another group of the same age before a group's roofs pass 65,536 corners, and `strips` in `src/city/shapes.ts` cuts the streets into parts of at most 65,536 corners, each drawn from its own vertex array over one shared buffer. Houses and streets index with `UNSIGNED_SHORT`. In Constantinople the indices of the streets take 1.3 MB instead of 2.5, and those of a house 2 bytes a corner instead of 4.
- **Simpler distant houses (all).** A tile further than 4 metres per pixel of the canvas (4.3 km on an iPhone 13, 4.9 km in a 1400 × 900 window, 9.9 km on a screen with twice as many pixels, and never nearer than trees are drawn) shows its houses as blocks. The worker makes them from the same tile file (`readBlocks`): the rectangle around each outline, turned along the side of its hull that makes it smallest, as `lots.box_around` does, shrunk to the outline's area, with the house's walls, roof slopes, colours and years, in 32 bytes per house. `BLOCK_VERTEX` builds each from one shared block of 28 corners, with only the two walls that face the camera; flat roofs need 18 triangle corners and sloping ones 42. A house whose rectangle would leave more than 400 m² empty, such as a block around large yards or a stadium, keeps its shape (2% of the houses of the middle of Paris). A tile changes back to its houses only 25% nearer, so that a small move of the camera does not change it back and forth, and each tile shows its blocks until its houses have come. Shadows use the blocks too. The house room now holds the whole city: Paris from 12 km shows houses everywhere, in 27 MB instead of 100 MB for part of it. Near the camera the pictures are the same as before, pixel for pixel in Rome and Constantinople.

On the phone the total fell from 260 to 255 MB in Rome, from 357 to 281 MB in Paris and from 382 to 355 MB in Constantinople. In the 1400 × 900 window it fell from 423 to 418 MB in Rome, from 586 to 445 MB in Paris, where houses took 169 MB and now 29, and from 552 to 524 MB in Constantinople. Vertices per frame, a measure of what a phone's GPU has to do, went from 7.2 to 10.4 million in Paris from 12 km, which now has houses everywhere, from 9.8 to 10.1 million at 3 km and from 5.4 to 5.7 million in Constantinople; in the 1400 × 900 window from 12.9 to 11.6, 13.1 to 12.5 and 7.1 to 6.5 million. Draw calls went from 187 to 532 in Paris from 12 km. Every view still drew 60 frames a second in Chromium, also with the CPU slowed six times.

Compressed satellite tiles (item 8), measured the same way, on touch screens whose GPU reads ASTC and EAC:

- **The colours as ASTC 6 × 6.** The pipeline writes each satellite tile a second time as `.astc.gz`: its three mipmap levels as ASTC, then their opacity as EAC R11, gzipped (`atlas/compressed.py`). ARM's astcenc (Apache-2.0) encodes the colours, through astc-encoder-py (MIT). The GPU keeps them at 0.94 bytes a pixel instead of 4, so the 24 tiles take 6.3 MB instead of 26.6. `Device.compressed` decides: a touch screen (`PHONE`) with both `WEBGL_compressed_texture_astc` and `WEBGL_compressed_texture_etc`. Computers have the memory, and a compressed tile is 58 KB to download against 8 KB in WebP, so they keep the WebP tiles. So does a phone with an older release, which has no `compressed_tiles` in its `picture.json`.
- **The opacity as EAC R11, kept exact.** It still holds dry land below the sea and the years of dams. Their codes are now 0, 83, 128, 158 and 255, all within half a step of levels of one EAC block, so a block holds any of them side by side (`SHORT` in `derivations/reservoirs.py`, `OPACITIES` in `derivations/landscape.py`). The finest level comes back exactly; the smaller levels are means, as before, and come back within a few codes.
- **What the colours lose.** On 200 of the finest tiles, ASTC of the WebP tile keeps 47.8 dB; 4 × 4 would keep 57.1 dB at 1 byte a pixel and 111 KB a tile, ETC2 39.5 dB at 0.5 bytes. At the phone's own size the pictures match the computer's within 8 codes on 99.2 to 100% of pixels, except in the Alps from 150 km (97.7%). There ASTC keeps small lakes that WebP blurs, since WebP halves the colour resolution, and the shader's test for water then counts them as lakes.
- **Release and time.** The release grows by 88 MB and 1,512 files, to 1.56 GB and 22,956 files. Encoding takes 0.6 s of one core per tile, 15 minutes of CPU, in processes beside the WebP tiles; with 128 cores `atlas derive late-quaternary-environment-4` took 7.5 minutes.

On the phone the total fell from 132 to 112 MB on the world view, from 116 to 96 MB in 1943, from 255 to 235 MB in Rome, from 281 to 261 MB in Paris and from 355 to 334 MB in Constantinople. The computer's numbers are unchanged. The saving needs a new release published, since `2026-12-17` has no compressed tiles.

The city's landmarks and pictures, measured the same way on a release that has no compressed tiles, so the world views stay at 132 and 116 MB on the phone:

- **Landmarks of the shown age only (all).** The worker sorts each landmark's parts into groups by age (`CitySolids` in `src/city/shapes.ts`). An age ends at a year where at least 1% of the corners begin or end (`AGE_SHARE`), which gives 38 to 105 groups a city. `CityLayer` uploads only the groups that stand in the shown year. When the date moves, the worker makes the groups it needs again from their parts, the same bytes as the first time. A group the date has left stays 5 seconds (`LINGER`), and longer while all such groups together take less than 6 MB on a phone or 24 MB on a computer (`SPARE_SOLIDS`). In Constantinople in 1600 the landmarks take 18 MB instead of 47, in Paris in 2000 6 MB instead of 15, and in Rome in 120 2 MB instead of 14. Running the date from 300 to 2000 and back three times, a date every 30 ms, uploaded each group about once per run, held 6.6 MB of groups not shown at the end, and 0.5 MB 8 seconds later.
- **The earlier shores only when shown (all).** `CityLayer` keeps each `shores-N.webp` file as it came and uploads it only when the date falls in its ages, keeping at most one other shores picture on the GPU. Paris in 2000 holds none of its two and Constantinople in 1600 one.
- **The city's pictures at half size on phones.** The pipeline writes copies of `cover`, `land` and each shores picture at 1024 cells (`write_half` in `derivations/city/ground.py`), named in the city's index as `cover_half`, `land_half` and `half` in each entry of `shores`. Codes are picked: each cell of the copy takes the code most of its four cells hold. Distances into the water are averaged, but stay at most 8 half metres below the deepest of the four cells (`KEEP_NARROW`), so canals one or two cells wide stay whole instead of breaking into dashes. A phone with an older release, which has no copies, loads the full pictures. The city's pictures take 13 MB instead of 67 in Constantinople and 8 MB instead of 67 in Paris. On a phone banks and canals look a little softer: in nine views of six cities 0.8 to 1.4% of pixels differ from before by more than 8 codes, in Amsterdam 2.5%.
- **Loading without peaks (all).** The city's textures are made with `texStorage2D` and filled with `texSubImage2D`, the heights go up as half floats (`halfFloats` in `src/gl/half.ts`), and `CityLayer.inFrame` sends at most one picture, landmark group, street mesh or house tile to the GPU each frame. The measuring script cannot see these copies.

On the phone the total fell from 255 to 218 MB in Rome, from 281 to 214 MB in Paris and from 355 to 271 MB in Constantinople. With compressed satellite tiles it would be about 20 MB less in each. In the 1400 × 900 window it fell from 418 to 406 MB in Rome, from 445 to 402 MB in Paris and from 525 to 479 MB in Constantinople. There the pictures are the same as before: in the same nine views no pixel differs by more than 1 code.

Memory outside the GPU, which the measuring script does not count, all devices:

- **The city worker kept every landmark corner.** The functions that `CitySolids` keeps to make a part again were made inside its constructor, so they kept the constructor's scope alive, and with it the buffer of all corners. They are now made by `phaseAdders` and `lineAdder` outside it. The worker held 17 MB in Paris and Rome and 67 MB in Constantinople; it now holds 0.4 MB.
- **No doubling buffer while a city loads.** `CitySolids` makes each part in a scratch buffer and copies it out at its own size. Constantinople's landmarks took one buffer of 64 MB, and 96 MB while it grew; they now take their 45 MB.
- **City heights as stored.** `CityLayer` keeps each cell's 16-bit code instead of a 32-bit float, and makes the floats only for the upload. That is 5.5 MB less in Paris. Heights read on the CPU are the same, and the GPU gets the same half floats.

In Chromium as an iPhone 13 the page's process held 312 MB in Constantinople instead of 366. The pictures are the same pixel for pixel.

The images of `content/shores/` (`web/src/gl/shoreImages.ts`) came after these measurements. All regions share one array whose layers are as large as the largest region. With the Nile delta and Mesopotamia that is 1525 × 950 cells in RG16F, so on a phone 31 MB for the 4 layers near the ground and 15 MB for the 8 half-size layers further up. With the Nile alone it was 24 MB near the ground. The coast of Jiangsu at the old mouths of the Yellow River is the largest region since, and takes a layer to 2112 × 1024 cells: 46 MB near the ground and 29 MB for 10 layers further up. A phone shows the two nearest regions close by and the five nearest from further up (`nearest`), and other devices eight. The Aral Sea and the Caspian (`inland` in their index) show from any height, so a globe that shows one of them holds the same 29 MB on a phone and twice that elsewhere, where the other regions still load only below 12,000 km. The Caspian's images have 64 cells to a degree instead of 250, or a layer would grow to 3,584 × 4,032 cells and the array near the ground on a phone from 46 to about 310 MB. These are calculated from the sizes, not measured.

## To do

The aim was about 300 MB in a city and 150 MB on the world view on a phone, to leave room for WebKit's own copies and for older iPhones. The measuring script now shows at most 271 MB in a city and 132 on the world view, or about 20 MB less in each with compressed tiles. The next check is a real iPhone: the preview of a pull request in a city, moving the date, and a `JetsamEvent` report if it still reloads.

## Not worth doing

- **Terrain heights as EAC R11.** A block of 4 × 4 heights gets 8 levels, which lie 8 codes apart unless the block spans less than about 30 codes. Measured on the 2 arc-minute tiles of ICE-7G_NA's terrain, trying every table and multiplier (`encode` in `atlas/compressed.py`): within 10 m of sea level heights move by 1.6 m on average, 7 m at the 95th percentile and up to 98 m. At 21, 12, 5 and 0 ka, 9,753 to 19,720 cells of the land mask (0.03 to 0.07% of the globe) change by more than rounding explains, where `atlas.gl_check` allows none. On a shelf that falls 1 m per km, 7 m moves the coast by 7 km. The terrain tiles stay R16F.
- **Compressing the city's pictures.** They hold codes and distances, which a lossy format would change.
- **Fewer terrain tiles on phones.** `tilesInView` asks for up to 19 terrain tiles on the 390 × 398 map of an iPhone 13 with its panel open, 32 on a 390 × 844 screen and 44 on a 430 × 932 one, away from the poles; near a pole 31 to 96, and a tablet, which counts as a phone, up to 83. The 48 terrain and 24 satellite layers already lie at or below that, so fewer would leave more of a phone's screen coarse. Only the guard against the reload loop takes fewer.
- **The date grids at half size on phones.** Averaged on the GPU from 2160 × 1080 to 1080 × 540, the grids of ICE-7G_NA and PaleoMIST would take 3.1 MB each instead of 12.4, about 19 MB less on the world view. But `atlas.gl_check` then fails: for each date 17,000 to 50,000 land cells differ beyond rounding, up to 2,550 m from sea level at steep ice margins, and 260,000 to 550,000 cells change class, where the full grids differ only within rounding. In pictures of the landscape on a phone the ice sheets look the same, but the ice caps of Beringia change shape, and the coastline layer and the relief would no longer agree with the pipeline.
- **Rewriting in WebAssembly or WebGPU.** The memory is GPU data, which takes the same room in any language or API, and the JavaScript is already small.

## What Safari does

From WebKit's source (main, 2026-12-17) and Apple's engineers; iOS may lag the source.

- **One limit for everything.** WebGL runs in Safari's GPU process since iOS 16, but ANGLE marks every texture and buffer as the page's own, so GPU memory, JavaScript, workers, decoded pictures and canvases count together against the page's limit. An Apple engineer gives 2 to 3 GB "depending on the device model" ([webgl-dev-list](https://groups.google.com/g/webgl-dev-list/c/gJ8qeoiiTuc)); WebKit's `MemoryFootprintMonitor.cpp` says 1.5 GB soft and 2 GB hard on iOS, lower on iPhones with less memory ([bug 277848](https://bugs.webkit.org/show_bug.cgi?id=277848)). iPhones 11, 13 and SE were killed near 1.98 GB ([bug 291677](https://bugs.webkit.org/show_bug.cgi?id=291677)). There is no table by model.
- **No warning.** Over the limit, iOS ends the page's process and the browser loads the page again; `webglcontextlost` does not fire first ([bug 300782](https://bugs.webkit.org/show_bug.cgi?id=300782)). Safari has no `deviceMemory`, `performance.memory` or memory pressure event, and reports "Apple GPU" and 4 cores on every iPhone, so a page cannot tell one iPhone from another.
- **Copies the measuring script does not see.** A texture made with `texImage2D` is first created level by level and then copied into its final storage, so it briefly takes twice its size; `texStorage2D` does not. An `ImageBitmap` holds 4 bytes per pixel until `close()`, and `texImage2D` from it goes through a copy on the CPU and the IPC channel. A `Float32Array` for an R16F texture crosses as 4 bytes per texel. Vertex attributes of 1 or 2 bytes at an offset or stride not a multiple of 4 get a widened copy. 32-bit indices are native, and Apple GPUs keep no shadow copies of buffers.
- **Formats.** R16F and RG16F take 2 and 4 bytes as they should; RGB8 becomes RGBA8. Multisampled renderbuffers are allocated in full. ASTC and ETC2/EAC are on practically every iPhone ([web3dsurvey](https://web3dsurvey.com/webgl/extensions/WEBGL_compressed_texture_astc)).
- **Canvases.** The old total limit on canvases is gone since Safari 17; they count against the page's limit like everything else.
- **Others.** Mapbox added `maxTileCacheSize` after crashes on iOS ([mapbox-gl-js #4052](https://github.com/mapbox/mapbox-gl-js/issues/4052)), and three.js users fixed reloads by taking a shadow map from 4096 to 2048 cells. MapLibre sees its memory grow by 120 to 250 MB with each reload on iOS 18.4 ([maplibre-gl-js #7667](https://github.com/maplibre/maplibre-gl-js/issues/7667)).

The atlas's steady state on a phone with the caches of pull request #80, about 450 MB on the GPU and 50 to 100 MB of JavaScript in a city, is well under 1.5 GB. So either the peaks of loading and WebKit's copies make up the difference, or an older iPhone has a lower limit. A `JetsamEvent` report from the phone (Settings, Privacy & Security, Analytics & Improvements, Analytics Data) would say how large the page was when it was killed.
