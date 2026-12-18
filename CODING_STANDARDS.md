# Coding standards

Rules for reviewing a change that need judgement. Rules a machine can check live in `pnpm lint` (`web/.oxlintrc.json`), the tests and CI instead.

## Every browser and device

The map runs on iPhones (WebKit, every browser there), Android (Chrome on Vulkan or OpenGL ES), Windows (Chrome, Edge and Firefox through ANGLE on Direct3D 11) and Macs (Safari and Chrome through ANGLE on Metal, Firefox on OpenGL).

- A change aimed at one browser or backend says in its pull request what it does on the others. ANGLE's source for each backend is the place to check GPU behaviour that the app cannot measure, as `docs/memory-zoom-out.md` did for flat values.
- A browser extension or newer API is only an addition: without it the map works and looks the same, and the pull request says how much the browsers without it miss.
- A change to touch, pointer or keyboard input keeps working when an event never arrives: a touch whose end is lost, a pointer capture taken away, a key released outside the page.

## Changes that should draw the same

A change to shaders, buffers, meshes or the order of drawing that should not change the picture says so in its pull request, with the table of `node web/scripts/compare-builds.mjs` against main. A difference of a step or two in 255 is rounding; anything more is explained or fixed.
