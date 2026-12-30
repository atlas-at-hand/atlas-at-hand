// Every layer is drawn as one triangle over the whole view. Each pixel works out
// which place it shows, so the globe is exactly round, the poles need no special
// case, and the flat map differs only in that one step. view.ts does the same on
// the CPU; keep the two in step.
//
// uv runs over the world: u from 180°W to 180°E, v from north to south.

// No shader uses `flat`. WebGL takes a triangle's flat values from its last corner, and Metal and Direct3D from their
// first, so ANGLE rewrites and keeps the indices of every such draw on Apple devices, and adds a geometry shader on
// Windows. Every triangle has the same values at all its corners instead, which interpolate to themselves.
export const HEADER = `#version 300 es
precision highp float;
precision highp int;
precision highp sampler2D;
precision highp sampler2DArray;
precision highp usampler2D;
const float PI = 3.141592653589793;
`;

/** One triangle that covers the viewport, from gl_VertexID. */
export const FULL_VERTEX = `${HEADER}
void main() {
  gl_Position = vec4(vec2((gl_VertexID << 1) & 2, gl_VertexID & 2) * 2.0 - 1.0, 0.0, 1.0);
}`;

/**
 * Turn the bytes of a stored image into heights once, so drawing can filter them.
 * `reduce` averages that many cells each way, for a tile's smaller mipmap levels.
 */
export const DECODE_FRAGMENT = `${HEADER}
uniform sampler2D stored;
uniform bool companded;
uniform int reduce;
out vec2 height;

// Inverse of atlas.grids.encode and compand.
vec2 cell(ivec2 at) {
  vec3 bytes = floor(texelFetch(stored, min(at, textureSize(stored, 0) - 1), 0).rgb * 255.0 + 0.5);
  float code = bytes.r * 256.0 + bytes.g - 32768.0;
  float size = abs(code);
  float metres = companded && size > 200.0 ? sign(code) * (200.0 + 200.0 * (exp((size - 200.0) / 200.0) - 1.0)) : code;
  return vec2(metres, bytes.b);
}

void main() {
  ivec2 corner = ivec2(gl_FragCoord.xy) * reduce;
  vec2 sum = vec2(0.0);
  for (int y = 0; y < reduce; y++) for (int x = 0; x < reduce; x++) sum += cell(corner + ivec2(x, y));
  height = sum / float(reduce * reduce);
}`;

/** The place a pixel shows. `cover` is the share of the pixel on the Earth. */
export const PLACE = `
uniform bool flatMap;
uniform vec2 viewport;
uniform float focal;
// How far the camera is from the place it looks at, in Earth radii, that place's longitude and latitude
// in radians, its axes to the east, the north and away from the Earth, and the camera's own axes along those.
uniform float height;
uniform vec2 centre;
uniform mat3 axes;
uniform mat3 look;

struct Place { vec2 uv; vec2 dx; vec2 dy; float cover; };

Place place() {
  Place p;
  vec2 at = (gl_FragCoord.xy - viewport * 0.5) / focal;
  if (flatMap) {
    float perPixel = height / focal;
    vec2 off = at * height;
    float lat = centre.y + off.y;
    p.uv = vec2(fract((centre.x + off.x) / (2.0 * PI) + 0.5), clamp(0.5 - lat / PI, 0.0, 1.0));
    p.dx = vec2(perPixel / (2.0 * PI), 0.0);
    p.dy = vec2(0.0, -perPixel / PI);
    p.cover = clamp(min(PI * 0.5 - abs(lat), PI - abs(off.x)) / perPixel + 0.5, 0.0, 1.0);
    return p;
  }
  vec3 ray = look * vec3(at, -1.0);
  vec3 eye = look[2] * height;
  // Along the ray to the near side. This form keeps its precision close to the ground.
  float a = dot(ray, ray);
  float b = dot(eye, ray) + ray.z;
  float far = dot(eye, eye) + 2.0 * eye.z;
  float inside = b * b - a * far;
  float t = far / (sqrt(max(inside, 0.0)) - b);
  vec3 hit = axes * (eye + ray * t + vec3(0.0, 0.0, 1.0));
  float r = max(length(hit.xy), 1e-5);
  p.uv = vec2(fract(atan(hit.y, hit.x) / (2.0 * PI) + 0.5), 0.5 - atan(hit.z, r) / PI);
  // Derivatives from the point on the sphere, which has no seam at 180 degrees.
  vec3 hx = dFdx(hit), hy = dFdy(hit);
  vec2 lonBy = vec2(-hit.y, hit.x) / (r * r * 2.0 * PI);
  vec3 latBy = vec3(hit.xy * hit.z / r, -r) / PI;
  p.dx = vec2(dot(lonBy, hx.xy), dot(latBy, hx));
  p.dy = vec2(dot(lonBy, hy.xy), dot(latBy, hy));
  // Straight down the Earth is a disc. Leaning back, its edge is where rays begin to miss it.
  p.cover = look[2].z == 1.0
    ? clamp(focal / sqrt(far) - length(at) * focal + 0.5, 0.0, 1.0)
    : b < 0.0 ? clamp(inside / max(length(vec2(dFdx(inside), dFdy(inside))), 1e-12) + 0.5, 0.0, 1.0) : 0.0;
  return p;
}
`;

/** Regions with shores of their own that show at once. */
export const SHORES = 8;

/**
 * Height above the sea level of the date: modern terrain plus the change since
 * present, as in pipeline/src/atlas/terrain.py. Terrain comes from the finest tile
 * that has loaded, or from the overview of the whole globe.
 */
export const SURFACE = `
uniform sampler2D overview;
uniform sampler2DArray tiles;
// Per tile of the finest level: the layer holding its terrain plus one (0 for none), and that tile's level.
uniform usampler2D pages;
uniform float tileCells;
uniform float tileBorder;
uniform float tileRows;
uniform sampler2D grid;

uvec2 page(vec2 uv) {
  ivec2 size = textureSize(pages, 0);
  return texelFetch(pages, min(ivec2(uv * vec2(size)), size - 1), 0).rg;
}

float modern(vec2 uv, vec2 dx, vec2 dy) {
  uv = vec2(fract(uv.x), clamp(uv.y, 0.0, 0.9999999));
  uvec2 found = page(uv);
  if (found.x == 0u) return textureGrad(overview, uv, dx, dy).r;
  vec2 count = vec2(2.0, 1.0) * tileRows * float(1u << found.y);
  float stored = tileCells + 2.0 * tileBorder;
  vec2 inside = (fract(uv * count) * tileCells + tileBorder) / stored;
  vec2 scale = count * tileCells / stored;
  return textureGrad(tiles, vec3(inside, float(found.x - 1u)), dx * scale, dy * scale).r;
}

// Shores of regions through time (atlas.derivations.shores) in the years around the date: metres to the nearest one, above 0
// on land, and from 0 to 255 how far they count (shoreImages.ts). For each region its box, as the corner in the north-west and
// the size, the part of a layer that its images fill with the layers of the one before and the one after the date, and how far
// the date lies between them. The boxes do not overlap.
const int SHORES = ${SHORES};
uniform sampler2DArray shores;
uniform int shoreCount;
uniform vec4 shoreBox[SHORES];
uniform vec4 shorePart[SHORES];
uniform float shoreTurn[SHORES];

vec2 shoreAt(vec2 uv, vec2 dx, vec2 dy) {
  for (int i = 0; i < shoreCount; i++) {
    vec4 box = shoreBox[i], part = shorePart[i];
    vec2 at = (vec2(fract(uv.x), uv.y) - box.xy) / box.zw;
    if (at != clamp(at, 0.0, 1.0)) continue;
    vec2 scale = part.xy / box.zw;
    at *= part.xy;
    vec2 found = mix(textureGrad(shores, vec3(at, part.z), dx * scale, dy * scale).rg, textureGrad(shores, vec3(at, part.w), dx * scale, dy * scale).rg, shoreTurn[i]);
    return vec2(found.x, found.y / 255.0);
  }
  return vec2(0.0);
}

float raise(float z, vec2 shore, float bed) {
  if (shore.y == 0.0) return z;
  // Land keeps its relief and stays above the sea, and water its depth.
  float slope = shore.x * 0.004;
  return mix(z, slope > 0.0 ? max(z, min(slope, 2.0)) : bed, shore.y);
}

float elevation(vec2 uv, vec2 dx, vec2 dy) {
  float z = modern(uv, dx, dy) + textureGrad(grid, uv, dx, dy).r;
  vec2 shore = shoreAt(uv, dx, dy);
  return raise(z, shore, min(z, max(shore.x * 0.004, -4.0)));
}

// The same for shading. A lake far above the sea, such as Texcoco at 2,240 metres, keeps the height of its bed, or its shores would look
// like cliffs that fall to the sea.
float relief(vec2 uv, vec2 dx, vec2 dy) {
  float z = modern(uv, dx, dy) + textureGrad(grid, uv, dx, dy).r;
  vec2 shore = shoreAt(uv, dx, dy);
  float bed = min(z, max(shore.x * 0.004, -4.0));
  return raise(z, shore, mix(bed, z, smoothstep(5.0, 50.0, z)));
}

float cellHeight(vec2 uv) {
  uvec2 found = page(uv);
  return found.x == 0u ? 1.0 / float(textureSize(overview, 0).y) : 1.0 / (tileRows * float(1u << found.y) * tileCells);
}

`;

/**
 * Shading as in pipeline/src/atlas/tiles.py: light from the north-west, 45 degrees up. `shadeOver` takes slopes
 * over at least `least` of the globe's height in uv, from terrain averaged as widely, as under thick ice.
 */
export const SHADE = `
float shadeOver(Place p, float least) {
  const float RADIUS = 6371008.8;
  float cosLat = max(sin(p.uv.y * PI), 0.01);
  // Steps of one pixel or one terrain cell, whichever is larger, equal in metres both ways.
  float fine = max(length(vec2(p.dx.y, p.dy.y)), cellHeight(p.uv));
  float stepV = max(fine, least);
  float stepU = min(0.5 * stepV / cosLat, 0.05);
  vec2 east = vec2(stepU, 0.0), south = vec2(0.0, stepV);
  // Terrain filtered over the step, so that nothing smaller shows.
  float wider = stepV / max(length(vec2(p.dx.y, p.dy.y)), 1e-9);
  vec2 dx = p.dx * max(wider, 1.0), dy = p.dy * max(wider, 1.0);
  float gx = (relief(p.uv + east, dx, dy) - relief(p.uv - east, dx, dy))
    / (2.0 * stepU * 2.0 * PI * RADIUS * cosLat);
  float gy = (relief(p.uv + south, dx, dy) - relief(p.uv - south, dx, dy)) / (2.0 * stepV * PI * RADIUS);
  // Exaggerate relief more at coarse scales, where slopes average out.
  float exaggeration = exp2(clamp(6.0 + log2(fine * 256.0), 0.0, 6.0));
  vec3 normal = normalize(vec3(-gx * exaggeration, gy * exaggeration, 1.0));
  return 0.55 + 0.45 * max(dot(normal, vec3(-0.5, 0.5, 0.70710678)), 0.0) / 0.70710678;
}
float shade(Place p) { return shadeOver(p, 0.0); }
`;

/** Classes are never blended, so read the cell itself. */
const CLASSES = `
const int GROUNDED = 2;
const int FLOATING = 3;
vec2 cellOf(sampler2D from, vec2 uv) {
  ivec2 size = textureSize(from, 0);
  return texelFetch(from, clamp(ivec2(uv * vec2(size)), ivec2(0), size - 1), 0).rg;
}
int surfaceClass(sampler2D from, vec2 uv) { return int(cellOf(from, uv).g + 0.5); }
`;

/** The plain globe under every layer, with lines every 30 degrees. It shows where a layer has no data. */
export const BASE_FRAGMENT = `${HEADER}${PLACE}
out vec4 colour;
void main() {
  Place p = place();
  if (p.cover == 0.0) discard;
  vec2 degrees = p.uv * vec2(360.0, 180.0);
  vec2 perPixel = vec2(length(vec2(p.dx.x, p.dy.x)) * 360.0, length(vec2(p.dx.y, p.dy.y)) * 180.0);
  vec2 off = abs(mod(degrees + 15.0, 30.0) - 15.0) / max(perPixel, 1e-6);
  float line = 1.0 - smoothstep(0.5, 1.5, min(off.x, off.y));
  colour = vec4(mix(vec3(0.114, 0.165, 0.212), vec3(0.541, 0.627, 0.706), line * 0.5), p.cover);
}`;

export const RELIEF_FRAGMENT = `${HEADER}${PLACE}${SURFACE}${SHADE}${CLASSES}
uniform sampler2D ramp;
// Under floating ice the ground is sea floor, even where the anomaly method lifts it above sea level.
uniform bool floatingIsSea;
out vec4 colour;
void main() {
  Place p = place();
  if (p.cover == 0.0) discard;
  float z = elevation(p.uv, p.dx, p.dy);
  if (floatingIsSea && surfaceClass(grid, vec2(fract(p.uv.x), p.uv.y)) == FLOATING) z = min(z, -1.0);
  // Sea colours fill the left half of the ramp and land the right half.
  float reach = sqrt(min(abs(z), 8000.0) / 8000.0) * 0.498;
  vec3 sea = texture(ramp, vec2(0.499 - reach, 0.5)).rgb;
  vec3 land = texture(ramp, vec2(0.501 + reach, 0.5)).rgb;
  // Blend over one pixel at the coast, and nowhere else.
  vec3 ground = mix(sea, land, clamp(z / max(fwidth(z), 1e-3) + 0.5, 0.0, 1.0));
  colour = vec4(ground * shade(p), p.cover);
}`;

/** The satellite picture of today's land, where its finest tile has loaded. Half opaque marks dry land below sea level. */
export const SATELLITE = `
uniform sampler2D pictureOverview;
uniform sampler2DArray pictureTiles;
// The opacity of compressed tiles, which keep it apart from their colours (pipeline/src/atlas/compressed.py).
uniform sampler2DArray pictureOpacity;
uniform bool pictureApart;
uniform usampler2D picturePages;
uniform float pictureCells;
uniform float pictureBorder;
uniform float pictureRows;

vec4 satellite(vec2 uv, vec2 dx, vec2 dy) {
  uv = vec2(fract(uv.x), clamp(uv.y, 0.0, 0.9999999));
  ivec2 size = textureSize(picturePages, 0);
  uvec2 found = texelFetch(picturePages, min(ivec2(uv * vec2(size)), size - 1), 0).rg;
  if (found.x == 0u) return textureGrad(pictureOverview, uv, dx, dy);
  vec2 count = vec2(2.0, 1.0) * pictureRows * float(1u << found.y);
  float stored = pictureCells + 2.0 * pictureBorder;
  vec2 inside = (fract(uv * count) * pictureCells + pictureBorder) / stored;
  vec2 scale = count * pictureCells / stored;
  vec3 at = vec3(inside, float(found.x - 1u));
  vec4 seen = textureGrad(pictureTiles, at, dx * scale, dy * scale);
  if (pictureApart) seen.a = textureGrad(pictureOpacity, at, dx * scale, dy * scale).r;
  return seen;
}
float dryAt(vec4 seen) { return smoothstep(0.35, 0.65, (1.0 - seen.a) * 2.0); }
`;

/**
 * Around each cell, the share of ice (red) and the mean change in height of the ground that has
 * none (green). An ice edge drawn at a share of one half is round: the models' ice comes in
 * cells of one degree, whose corners are no evidence. Two passes: along the rows of a grid,
 * then down the columns of the first pass's result.
 */
export const ICE_SHARE_FRAGMENT = `${HEADER}
uniform sampler2D stored;
uniform bool down;
uniform float spread;
// Cells of the grid per cell of the result, in the first pass.
uniform int reduce;
out vec4 sums;
void main() {
  ivec2 size = textureSize(stored, 0);
  ivec2 at = ivec2(gl_FragCoord.xy);
  int reach = int(ceil(spread * 2.5));
  vec4 sum = vec4(0.0);
  for (int i = -reach; i <= reach; i++) {
    float weight = exp(-0.5 * float(i * i) / (spread * spread));
    if (down) {
      sum += texelFetch(stored, ivec2(at.x, clamp(at.y + i, 0, size.y - 1)), 0) * weight;
    } else {
      vec2 cell = texelFetch(stored, ivec2(((at.x + i) * reduce + size.x) % size.x, at.y * reduce), 0).rg;
      float ice = step(1.5, cell.g);
      sum += vec4(ice, cell.r * (1.0 - ice), 1.0 - ice, 1.0) * weight;
    }
  }
  sums = down ? vec4(sum.r / sum.a, sum.g / max(sum.b, 1e-4), 0.0, 1.0) : sum / sum.a;
}`;

/** The ground beside the ice. Where rounding takes ice away, its surface must not stay behind as land. */
export const GROUND = `
uniform sampler2D shares;
uniform bool rounded;
float groundHeight(Place p) {
  float z = elevation(p.uv, p.dx, p.dy);
  if (!rounded) return z;
  vec2 around = textureGrad(shares, p.uv, p.dx, p.dy).rg;
  return mix(z, modern(p.uv, p.dx, p.dy) + around.g, smoothstep(0.02, 0.2, around.r));
}
float landAt(float z) { return clamp(z / max(length(vec2(dFdx(z), dFdy(z))), 1e-3) + 0.5, 0.0, 1.0); }
`;

/**
 * What the land looked like: the satellite picture plus the change in colour since
 * the date (atlas.derivations.landscape), the sea by its depth, and the ice of the date.
 */
export const LANDSCAPE_FRAGMENT = `${HEADER}${PLACE}${SURFACE}${SHADE}${GROUND}${SATELLITE}
uniform sampler2D change;
// What grew where the picture shows later farmland, and how much of the picture it replaces.
uniform sampler2D wild;
// How far the picture's opacity falls short of full where reservoirs of the date begin, and where they are whole.
uniform vec2 dams;
// The same shares for today in the same reconstruction.
uniform sampler2D present;
uniform bool iced;
// How far the picture of today's ice takes the place of the ice colour, from 0 in the ice age to 1 once the ice
// sheets are about today's (TODAYS_ICE in data/catalogue.ts).
uniform float todays;
// Snow that a story tells of: the longitude and latitude of its middle in radians, and how far it reaches in Earth radii. Zero for none.
uniform vec3 snowfall;
out vec4 colour;

const vec3 SHALLOW = vec3(0.16, 0.36, 0.46);
const vec3 DEEP = vec3(0.035, 0.09, 0.2);
const vec3 ICE = vec3(0.93, 0.955, 0.975);
// Thick ice smooths the relief below it: slopes shorter than about 30 km do not show on its surface.
const float UNDER_ICE = 30000.0 / (PI * 6371008.8);
// Lakes in the picture (LAKE in atlas.derivations.landscape).
const vec3 LAKE = vec3(34.0, 66.0, 88.0) / 255.0;

// Metres per step of a lake's level in the opacity of the change (atlas.derivations.landscape). Only releases until 2026-12-30 have one.
const float LEVEL_STEP = 2.5;

float edge(float value, float middle) { return clamp((value - middle) / max(fwidth(value), 1e-3) + 0.5, 0.0, 1.0); }

void main() {
  Place p = place();
  float z = groundHeight(p);
  float land = landAt(z);
  float now = iced ? edge(textureGrad(shares, p.uv, p.dx, p.dy).r, 0.5) : 0.0;
  if (p.cover == 0.0) discard;
  // Where the date has much more ice than today, as along Greenland's coast in the ice age, today's cliffs
  // and fjords lie under it and the surface is smooth.
  float raised = textureGrad(grid, p.uv, p.dx, p.dy).r;
  float buried = now * smoothstep(100.0, 400.0, raised);
  float light = buried > 0.0 ? mix(shade(p), shadeOver(p, UNDER_ICE), buried) : shade(p);
  vec4 picture = satellite(p.uv, p.dx, p.dy);
  vec3 seen = picture.rgb;
  // Ice shelves count as sea in some terrain, but the picture shows them white.
  float white = smoothstep(0.45, 0.65, min(seen.r, min(seen.g, seen.b)));
  // Where the ice of the date still lies today, the picture shows it as it is, with the real coast where the
  // model's 1-degree cells reach past it, as along East Antarctica. In the ice age the picture's ice and rock
  // would draw today's coasts on the larger sheets, so all of the date's ice takes one colour.
  float still = iced ? edge(textureGrad(present, p.uv, p.dx, p.dy).r, 0.5) * todays : 0.0;
  land = max(land, dryAt(picture) * (1.0 - shoreAt(p.uv, p.dx, p.dy).y));
  vec4 stored = textureGrad(change, p.uv, p.dx, p.dy);
  vec3 since = stored.rgb - 128.0 / 255.0;
  // A lake of the date covers the ground below its level.
  float level = (1.0 - stored.a) * 255.0 * LEVEL_STEP;
  float lake = level > 1.0 ? landAt(level - z) : 0.0;
  // Where the ice of the date still lies today, the picture shows it as it is. Lakes have no vegetation to change.
  float water = smoothstep(0.03, 0.12, seen.b - seen.r);
  vec3 ground = clamp(seen + since * (1.0 - now * still) * (1.0 - water), 0.0, 1.0);
  // Snow on the hills above the fields stays.
  vec4 before = textureGrad(wild, p.uv, p.dx, p.dy);
  float snow = smoothstep(0.35, 0.55, min(seen.r, min(seen.g, seen.b)));
  ground = mix(ground, before.rgb, before.a * (1.0 - now * still) * (1.0 - water) * (1.0 - snow));
  // Below the sea the same opacity marks dry land.
  float held = dams.y > 0.0 ? smoothstep(dams.x, dams.y, 1.0 - picture.a) * smoothstep(1.0, 6.0, z) : 0.0;
  ground = mix(ground, LAKE, held);
  // The picture is dark, as the Earth is from space.
  ground = pow(ground, vec3(0.8)) * light;
  if (snowfall.z > 0.0) {
    vec2 at = vec2(p.uv.x * 2.0 * PI - PI, PI * 0.5 - p.uv.y * PI);
    vec2 off = sin((at - snowfall.xy) * 0.5);
    float away = 2.0 * asin(min(1.0, sqrt(off.y * off.y + cos(at.y) * cos(snowfall.y) * off.x * off.x)));
    // Woods and rough ground show through it, and its edge is soft.
    float lies = (1.0 - smoothstep(0.7, 1.0, away / snowfall.z)) * (1.0 - water) * (1.0 - held);
    ground = mix(ground, ICE * mix(1.0, light, 0.7), lies * mix(0.62, 0.9, smoothstep(0.1, 0.35, dot(ground, vec3(1.0 / 3.0)))));
  }
  vec3 sea = mix(SHALLOW, DEEP, sqrt(clamp(-z / 6000.0, 0.0, 1.0))) * mix(1.0, light, 0.3);
  vec3 surface = mix(sea, ground, max(land, now * still * white));
  surface = mix(surface, mix(SHALLOW, DEEP, sqrt(clamp((level - z) / 600.0, 0.0, 1.0))) * mix(1.0, light, 0.3), lake);
  colour = vec4(mix(surface, ICE * mix(1.0, light, 0.7), now * (1.0 - still)), p.cover);
}`;

/** A line where the height crosses sea level. */
export const COAST_FRAGMENT = `${HEADER}${PLACE}${SURFACE}${CLASSES}
uniform bool floatingIsSea;
uniform vec3 ink;
uniform float lineWidth;
out vec4 colour;

float seaward(Place p, vec2 uv) {
  float z = elevation(uv, p.dx, p.dy);
  return floatingIsSea && surfaceClass(grid, vec2(fract(uv.x), uv.y)) == FLOATING ? -abs(z) : z;
}

void main() {
  Place p = place();
  float z = seaward(p, p.uv);
  float pixels = abs(z) / max(length(vec2(dFdx(z), dFdy(z))), 1e-3);
  float reach = lineWidth * 0.5 + 0.5;
  float line = clamp(reach - pixels, 0.0, 1.0);
  if (p.cover * line == 0.0) discard;
  // Low ground on a slope can look close to the coast, so also find the other side of it.
  bool land = z > 0.0;
  bool crossed = false;
  for (int i = 0; i < 8; i++) {
    float turn = float(i) * PI / 4.0;
    vec2 step = (p.dx * cos(turn) + p.dy * sin(turn)) * reach;
    crossed = crossed || (seaward(p, p.uv + step) > 0.0) != land;
  }
  if (!crossed) discard;
  colour = vec4(ink, p.cover * line);
}`;

/** Ice extent. With terrain on, the ice shows the relief of its own surface. */
export const EXTENT_FRAGMENT = `${HEADER}${PLACE}${SURFACE}${SHADE}${CLASSES}
uniform sampler2D ice;
uniform bool shaded;
uniform vec3 groundedIce;
uniform vec3 floatingIce;
out vec4 colour;
void main() {
  Place p = place();
  float light = shaded ? mix(1.0, shade(p), 0.6) : 1.0;
  int kind = surfaceClass(ice, p.uv);
  if (p.cover == 0.0 || kind < GROUNDED) discard;
  colour = kind == GROUNDED ? vec4(groundedIce * light, 0.92 * p.cover) : vec4(floatingIce, 0.86 * p.cover);
}`;

/**
 * Sea ice where the share of it is above the one that counts (atlas.derivations.sea_ice),
 * on what lies below the sea at the date. Without terrain the source's own sea decides.
 */
export const SEA_ICE_FRAGMENT = `${HEADER}${PLACE}${SURFACE}${GROUND}${CLASSES}
uniform sampler2D ice;
uniform bool onTerrain;
uniform vec3 ink;
out vec4 colour;
// Blends over one pixel where the value crosses zero.
float above(float value) { return clamp(value / max(length(vec2(dFdx(value), dFdy(value))), 1e-3) + 0.5, 0.0, 1.0); }
void main() {
  Place p = place();
  float share = above(textureGrad(ice, p.uv, p.dx, p.dy).r);
  float depth = onTerrain ? -groundHeight(p) : 0.0;
  float sea = onTerrain ? above(depth) : cellOf(ice, p.uv).g;
  // Ice shelves float too, but they are no sea ice.
  float shelf = rounded ? above(textureGrad(shares, p.uv, p.dx, p.dy).r - 0.5) : 0.0;
  float cover = p.cover * share * sea * (1.0 - shelf);
  if (cover == 0.0) discard;
  colour = vec4(ink, 0.88 * cover);
}`;

export const THICKNESS_FRAGMENT = `${HEADER}${PLACE}${CLASSES}
uniform sampler2D ice;
uniform sampler2D ramp;
uniform float rampEnd;
out vec4 colour;
void main() {
  Place p = place();
  vec2 cell = cellOf(ice, p.uv);
  if (p.cover == 0.0 || int(cell.g + 0.5) < GROUNDED) discard;
  colour = vec4(texture(ramp, vec2(cell.r / rampEnd, 0.5)).rgb, 0.88 * p.cover);
}`;

/** Land (red) and surface class (green) at the cell centres of one window, for checking against the pipeline. */
export const MASK_FRAGMENT = `${HEADER}${SURFACE}${CLASSES}
uniform bool floatingIsSea;
uniform vec2 origin;
uniform vec2 perCell;
out vec4 colour;
void main() {
  vec2 uv = origin + gl_FragCoord.xy * perCell;
  int kind = surfaceClass(grid, uv);
  bool land = elevation(uv, vec2(0.0), vec2(0.0)) > 0.0 && !(floatingIsSea && kind == FLOATING);
  colour = vec4(land ? 1.0 : 0.0, float(kind) / 255.0, 0.0, 1.0);
}`;

export const POINT_VERTEX = `${HEADER}
// Longitude and latitude in radians, colour, and diameter in pixels.
layout(location = 0) in vec2 at;
layout(location = 1) in vec3 fill;
layout(location = 2) in float size;
layout(location = 3) in vec3 edge;
uniform bool flatMap;
uniform vec2 viewport;
uniform float focal;
uniform float height;
uniform vec2 centre;
uniform mat3 axes;
uniform mat3 look;
uniform float pixelRatio;
out vec3 fillColour;
out vec3 edgeColour;
out float diameter;
void main() {
  fillColour = fill;
  edgeColour = edge;
  diameter = size * pixelRatio;
  gl_PointSize = diameter + 2.0;
  vec2 screen;
  if (flatMap) {
    screen = vec2(mod(at.x - centre.x + PI, 2.0 * PI) - PI, at.y - centre.y) / height;
  } else {
    vec3 local = vec3(cos(at.y) * cos(at.x), cos(at.y) * sin(at.x), sin(at.y)) * axes;
    vec3 from = (local - vec3(0.0, 0.0, 1.0) - look[2] * height) * look;
    if (dot(local, look[2]) * height + local.z < 1.0 || from.z >= 0.0) {
      gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
      return;
    }
    screen = from.xy / -from.z;
  }
  gl_Position = vec4(screen * focal / (viewport * 0.5), 0.0, 1.0);
}`;

export const POINT_FRAGMENT = `${HEADER}
in vec3 fillColour;
in vec3 edgeColour;
in float diameter;
out vec4 colour;
void main() {
  float from = length(gl_PointCoord - 0.5) * (diameter + 2.0);
  float edge = max(1.0, diameter * 0.15);
  float cover = clamp(diameter * 0.5 - from + 0.5, 0.0, 1.0);
  if (cover == 0.0) discard;
  colour = vec4(mix(fillColour, edgeColour, clamp(from - (diameter * 0.5 - edge) + 0.5, 0.0, 1.0)), cover);
}`;
