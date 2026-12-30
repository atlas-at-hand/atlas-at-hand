// Shaders for a city close up. Places are metres east and north of the city's middle, and heights
// above the sea, so every corner lies where the globe under it puts the same longitude and latitude.

import { HEADER } from '../gl/shaders';
import { MATERIAL, PATTERN_STEPS } from './materials';
import { TREE } from './tiles';

const SEEN = `
// The camera, in the city's metres, and its axes: right, up, and out of the screen.
uniform vec3 eye;
uniform mat3 look;
// Pixels of the canvas per unit of a ray at distance one, over half the viewport.
uniform vec2 scale;
uniform vec2 nearFar;
// The flat map is wider than the ground, away from the equator.
uniform float wide;
uniform float year;
// While drawing shadows the sun looks on instead of the camera.
uniform bool fromSun;
uniform mat4 toSun;
// Buildings rise out of the ground as the camera comes down.
uniform float grow;
float sunk() { return (1.0 - grow) * 30.0; }

/** Where a place is from the camera. The Earth curves away from the plane the city's metres lie on. */
vec3 placed(vec3 at) { return vec3(at.x * wide, at.y, wide == 1.0 ? at.z - dot(at.xy, at.xy) / 12742017.6 : at.z) - eye; }
vec4 clip(vec3 from) {
  if (fromSun) return toSun * vec4(from + eye, 1.0);
  vec3 to = from * look;
  float ahead = -to.z;
  return vec4(to.xy * scale, (ahead * (nearFar.y + nearFar.x) - 2.0 * nearFar.x * nearFar.y) / (nearFar.y - nearFar.x), ahead);
}
/** Outside its years a thing is drawn nowhere. */
bool there(vec2 years) { return year >= years.x && year < years.y; }
const vec4 NOWHERE = vec4(2.0, 2.0, 2.0, 1.0);
`;

/** Heights of the ground: coarse everywhere, and finer in the middle, or around `innerAt` where a city has that. */
const GROUND = `
uniform highp sampler2D ground;
uniform sampler2D innerGround;
uniform vec2 halves;
uniform vec2 innerAt;
float groundAt(vec2 at) {
  vec2 inside = abs(at - innerAt) / halves.y;
  float all = textureLod(ground, at / halves.x * vec2(0.5, -0.5) + 0.5, 0.0).r;
  float near = max(inside.x, inside.y);
  if (near >= 1.0) return all;
  return mix(textureLod(innerGround, (at - innerAt) / halves.y * vec2(0.5, -0.5) + 0.5, 0.0).r, all, smoothstep(0.92, 1.0, near));
}
`;

const NOISE = `
float hash(vec2 p) {
  vec3 q = fract(vec3(p.xyx) * 0.1031);
  q += dot(q, q.yzx + 33.33);
  return fract((q.x + q.y) * q.z);
}
float noise(vec2 p) {
  vec2 cell = floor(p), part = fract(p);
  part = part * part * (3.0 - 2.0 * part);
  return mix(mix(hash(cell), hash(cell + vec2(1.0, 0.0)), part.x), mix(hash(cell + vec2(0.0, 1.0)), hash(cell + vec2(1.0)), part.x), part.y);
}
float clouds(vec2 p) { return noise(p) * 0.5 + noise(p * 2.03 + 17.0) * 0.3 + noise(p * 4.1 + 5.0) * 0.2; }
`;

const LIGHT = `
uniform vec3 sun;
uniform highp sampler2DShadow shade;
uniform mat4 toShade;
// Metres per cell of the shadows, and 0 where there are none.
uniform float shadeCell;
uniform vec3 hazeColour;
// One over the distance in which haze takes most of the colour.
uniform float haze;
// 1 on a winter's day of a story, when snow lies on the ground and ice on the water, and else 0.
uniform float frozen;

float lit(vec3 at, vec3 normal) {
  if (shadeCell == 0.0) return 1.0;
  vec4 spot = toShade * vec4(at + normal * shadeCell * 1.5, 1.0);
  vec3 p = spot.xyz * 0.5 + 0.5;
  if (any(lessThan(p, vec3(0.0))) || any(greaterThan(p, vec3(1.0)))) return 1.0;
  float cell = 1.0 / float(textureSize(shade, 0).x);
  float sum = texture(shade, p) * 0.4;
  for (int i = 0; i < 4; i++) sum += texture(shade, p + vec3(i < 2 ? (i == 0 ? 1.0 : -1.0) : 0.0, i < 2 ? 0.0 : (i == 2 ? 1.0 : -1.0), 0.0) * cell) * 0.15;
  float edge = max(abs(p.x - 0.5), abs(p.y - 0.5)) * 2.0;
  return mix(sum, 1.0, smoothstep(0.85, 1.0, edge));
}
/** Warm light from the sun and blue light from the sky. */
vec3 lighted(vec3 colour, vec3 normal, vec3 at) {
  // Snow stays on what is not steep.
  colour = mix(colour, vec3(0.97, 1.0, 1.04), frozen * 0.85 * smoothstep(0.45, 0.9, normal.z));
  float direct = max(dot(normal, sun), 0.0);
  if (direct > 0.0) direct *= lit(at, normal);
  vec3 sky = mix(vec3(0.42, 0.40, 0.40), vec3(0.50, 0.55, 0.64), normal.z * 0.5 + 0.5);
  vec3 bright = colour * (sky + vec3(0.92, 0.84, 0.70) * direct);
  // White stone in the sun keeps some of its shading.
  return bright / (1.0 + 0.26 * bright * bright);
}
vec3 hazed(vec3 colour, float away) { return mix(colour, hazeColour, 1.0 - exp(-away * haze)); }
`;

/** Metres into the water, negative on land. Half way up its channel lies the shore. */
const SHORE = `
// Today's shore or an earlier one, and which channel of the picture has it.
uniform sampler2D shore;
uniform vec3 shorePart;
// 1 where the water is the sea, 0 where it is a river.
uniform float sea;
// The height of a river that the tide reaches, or 0. Its old banks were lower than the embankments of today.
uniform float tide;
// Ground lower than this many metres lies at the tide's height while it is water. Fill can lie higher than 10 m.
uniform float tideBelow;
// Ground higher than this lies at its own height while it is water, as a loch above the sea does.
uniform float seaBelow;
// 1 where the watered land is an oasis around springs.
uniform float oasis;
// 1 where the landscape has sea on low ground that is land.
uniform float lowland;
float shoreAt(vec2 at) { return (dot(textureLod(shore, at / halves.x * vec2(0.5, -0.5) + 0.5, 0.0).rgb, shorePart) - 0.5019608) * 127.5; }
`;

/** One corner of a patch of ground: a grid from 0 to 1, with a skirt that hides the joints between patches. */
export const GROUND_VERTEX = `${HEADER}${SEEN}${GROUND}
layout(location = 0) in vec3 corner;
// The patch's south-west corner and its side.
layout(location = 1) in vec3 patchAt;
uniform float country;
${SHORE}out vec3 at;
out vec3 from;
void main() {
  vec2 spot = patchAt.xy + corner.xy * patchAt.z;
  at = vec3(spot, groundAt(spot));
  // Land that was won from the sea lies at the sea's height while it is water.
  if (sea > 0.0) at.z *= mix(smoothstep(0.0, -14.0, shoreAt(spot)), 1.0, smoothstep(seaBelow - 2.5, seaBelow, at.z));
  // Lakes on higher ground stay where they are.
  if (tide > 0.0) at.z = mix(at.z, min(at.z, tide), smoothstep(-14.0, 0.0, shoreAt(spot)) * (1.0 - smoothstep(tideBelow - 2.5, tideBelow, at.z)));
  // While the ground lets the atlas's landscape through, a skirt would show through it too, as a line. Near the edge
  // of the square, where the ground fades out, it does so from close by too.
  bool clear = country < 1.0 || max(abs(spot.x), abs(spot.y)) / halves.x > 0.78;
  from = placed(at - vec3(0.0, 0.0, clear ? 0.0 : corner.z * patchAt.z * 0.06));
  gl_Position = clip(from);
}`;

export const GROUND_FRAGMENT = `${HEADER}${GROUND}${NOISE}${LIGHT}
// Metres from the middle of the town between which the ice of a hard winter breaks up. An estimate.
const vec2 ICE_ENDS = vec2(3200.0, 5200.0);
in vec3 at;
in vec3 from;
${SHORE}// Since when the ground is built on, until when, and since when again, as codes of years.
uniform sampler2D cover;
// Today's parks and woods (green) and fields (blue).
uniform sampler2D land;
uniform vec2 yearCode;
// The lake in Nero's garden: its middle and its half sides. Nothing on other dates.
uniform vec4 lake;
// The park around it, where nothing is paved.
uniform vec4 park;
// How the city's land looked in the year, from ages.ts.
uniform float tilled;
uniform float wildness;
uniform float modern;
uniform float marsh;
// Marsh lies below the first height, thins out up to the second, and fades between two distances from the middle.
uniform vec4 wetland;
uniform float stoned;
uniform float asphalted;
uniform float quays;
uniform float fresh;
uniform float thin;
uniform float yards;
// The middle with fewest yards, and between which distances from it they come.
uniform vec4 yardsAround;
uniform float green;
// 1 where only the land that the river waters is green, and desert lies around it.
uniform float dry;
// How far that land has gone back to bare ground, except where fields and woods are today.
uniform float withered;
// 1 where fields climb slopes.
uniform float slopes;
// Between which heights the mountains go over into bare grey limestone. 0 leaves it out.
uniform vec2 crags;
// The two colours of the bare rock in the desert, where the city's own differs, and between which places east of the middle
// (west, east, and how softly it ends) it lies. A width of 0 leaves it out.
uniform vec3 rockPale;
uniform vec3 rockDark;
uniform vec3 rockBelt;
// How much sand lies at the banks of the water.
uniform float banks;
// How far from the middle quays take the sand from the banks.
uniform float quaysWithin;
uniform vec2 denseAround;
// 1 where narrow water is as dark as deep water and mirrors less.
uniform float canals;
// 1 where the fields are wet rice, in small level beds between banks of earth.
uniform float paddies;
// 1 where the land picture's alpha holds a silty river, not strips of polders.
uniform float siltAlpha;
// Wet rice in squares of strips: the grid's middle, its side in metres, and its turn from north in degrees. Inside the box
// the squares are paddyGridInside metres across instead, as in an old city's plan. A side of 0 leaves them out.
uniform vec4 paddyGrid;
uniform vec4 paddyBox;
uniform float paddyGridInside;
// How much more of the yards is grass.
uniform float lawns;
uniform float closedWoods;
// What roofs look like from far away, in old times and today.
uniform vec3 oldRoofs;
uniform vec3 newRoofs;
uniform vec4 keeps;
// How much of the country beside the city shows: from high up the atlas's own landscape takes over.
uniform float country;
// Where houses are too far away to be drawn, their roofs colour the ground.
uniform float roofs;
// The fields of each age, where the city has its own (atlas/derivations/city/fields.py): the first and the last year
// of each cell as codes of 12 bits. ownFields is 1 where they place the fields and woods, and fieldCode is the year's code.
uniform sampler2D fields;
uniform float ownFields;
uniform float fieldCode;
// The share of those fields still in the strips of open fields, before they were enclosed in blocks.
uniform float strips;
uniform float year;
out vec4 colour;

vec4 read(sampler2D from, vec2 at) { return texture(from, at / halves.x * vec2(0.5, -0.5) + 0.5); }

/** The share of the ground around a place that is built on. Codes may not be blended, so the cells are looked at one by one. */
float built(vec2 at) {
  ivec2 size = textureSize(cover, 0);
  vec2 spot = (at / halves.x * vec2(0.5, -0.5) + 0.5) * vec2(size) - 0.5;
  vec2 part = fract(spot);
  ivec2 cell = ivec2(floor(spot));
  float sum = 0.0;
  for (int i = 0; i < 4; i++) {
    ivec2 next = ivec2(i & 1, i >> 1);
    vec3 codes = floor(texelFetch(cover, clamp(cell + next, ivec2(0), size - 1), 0).rgb * 255.0 + 0.5);
    bool on = (codes.r > 0.0 && yearCode.x >= codes.r && yearCode.x < codes.g) || (codes.b > 0.0 && yearCode.y >= codes.b);
    vec2 weight = mix(1.0 - part, part, vec2(next));
    sum += on ? weight.x * weight.y : 0.0;
  }
  return sum;
}

/** 1 where a cell of the fields of each age is farmed in the year. */
float farmedCell(ivec2 cell) {
  ivec3 c = ivec3(texelFetch(fields, clamp(cell, ivec2(0), textureSize(fields, 0) - 1), 0).rgb * 255.0 + 0.5);
  int first = c.r * 16 + c.g / 16, last = (c.g % 16) * 256 + c.b, now = int(fieldCode);
  return first > 0 && now >= first && now < last ? 1.0 : 0.0;
}

/** The share of the ground around a place that is farmed in the year, blended between cells as built() does. */
float farmed(vec2 at) {
  vec2 spot = (at / halves.x * vec2(0.5, -0.5) + 0.5) * vec2(textureSize(fields, 0)) - 0.5;
  vec2 part = fract(spot);
  ivec2 cell = ivec2(floor(spot));
  return mix(mix(farmedCell(cell), farmedCell(cell + ivec2(1, 0)), part.x), mix(farmedCell(cell + ivec2(0, 1)), farmedCell(cell + ivec2(1, 1)), part.x), part.y);
}

/** How much of the ground some 150 m around a place is farmed, for the meadows and pasture that kept the woods back. */
float farmedAround(vec2 at) {
  ivec2 size = textureSize(fields, 0);
  ivec2 cell = ivec2((at / halves.x * vec2(0.5, -0.5) + 0.5) * vec2(size));
  int reach = max(1, int(150.0 / (2.0 * halves.x / float(size.x))));
  return (farmedCell(cell + ivec2(reach, 0)) + farmedCell(cell - ivec2(reach, 0)) + farmedCell(cell + ivec2(0, reach)) + farmedCell(cell - ivec2(0, reach))) / 4.0;
}

/** One crop in the late summer that the map shows: 0 winter grain, ripe or cut; 1 spring grain, turning yellow; 2 fallow, grazed; 3 green fodder or roots; 4 hay. */
vec3 crop(float kind) {
  return kind < 0.5 ? vec3(0.68, 0.59, 0.37) : kind < 1.5 ? vec3(0.57, 0.56, 0.32) : kind < 2.5 ? vec3(0.50, 0.45, 0.32) : kind < 3.5 ? vec3(0.36, 0.46, 0.23) : vec3(0.45, 0.50, 0.29);
}

void main() {
  float away = length(from);
  float edge = max(abs(at.x), abs(at.y)) / halves.x;
  if (edge > 1.0) discard;
  float beside = max(halves.x / 650.0, away * 0.002);
  vec3 normal = normalize(vec3(groundAt(at.xy - vec2(beside, 0.0)) - groundAt(at.xy + vec2(beside, 0.0)),
    groundAt(at.xy - vec2(0.0, beside)) - groundAt(at.xy + vec2(0.0, beside)), 2.0 * beside));
  vec4 landAt = read(land, at.xy);
  vec3 ground = landAt.rgb;
  // A river heavy with silt, where the city says so and the picture's alpha is below 1.
  float silt = siltAlpha * (1.0 - landAt.a);
  float pixel = max(length(fwidth(at.xy)), 0.01);
  // Patterns smaller than a pixel would flicker, so they fade into their mean.
  float fine = 1.0 - smoothstep(0.4, 2.5, pixel), middle = 1.0 - smoothstep(3.0, 20.0, pixel);

  // Dry grass, earth and scrub, as in a Mediterranean summer, greener where it rains more.
  float patches = clouds(at.xy / 190.0), blades = mix(0.5, noise(at.xy / 1.7), fine), tufts = mix(0.5, clouds(at.xy / 14.0), middle);
  vec3 grass = mix(vec3(0.51, 0.49, 0.31), vec3(0.38, 0.42, 0.25), smoothstep(0.35, 0.65, patches));
  grass = mix(grass, mix(vec3(0.42, 0.47, 0.26), vec3(0.29, 0.38, 0.19), smoothstep(0.35, 0.65, patches)), green);
  grass *= 0.86 + 0.16 * blades + 0.14 * tufts;
  // Fields and vineyards, each with its own colour and rows.
  vec2 turned = mat2(0.94, 0.34, -0.34, 0.94) * at.xy + 260.0 * vec2(noise(at.xy / 610.0), noise(at.yx / 540.0 + 3.0));
  vec2 plot = floor(turned / mix(vec2(95.0, 62.0), vec2(52.0, 30.0), slopes));
  // Where fields climb slopes they lie in strips along the lines of equal height.
  if (slopes > 0.0 && normal.z < 0.985) plot = vec2(floor(turned.x / 45.0), floor(at.z / 5.0) + 4000.0);
  float kind = hash(plot);
  vec3 field = kind < 0.35 ? vec3(0.58, 0.53, 0.31) : kind < 0.6 ? vec3(0.42, 0.46, 0.25) : kind < 0.8 ? vec3(0.49, 0.40, 0.27) : vec3(0.35, 0.42, 0.21);
  // Seen from the air the plots differ less than their crops do close by.
  field = mix(field, grass, 0.45);
  float rows = kind > 0.55 ? mix(0.5, smoothstep(0.3, 0.7, abs(fract(turned.y / 3.2) - 0.5) * 2.0), fine) : 0.5;
  field *= 0.88 + 0.24 * rows * 0.6 + 0.08 * tufts;
  float sown = step(0.35, hash(plot + 7.0)) * 0.9 * smoothstep(0.38, 0.56, clouds(at.xy / 900.0 + 4.0) + 0.2 * dry);
  if (paddyGrid.z > 0.0) {
    // Rice in squares of ten strips, half of them from north to south and half from west to east, with low banks of
    // earth between the strips and wider ones between the squares.
    float a = radians(paddyGrid.w);
    vec2 p = mat2(cos(a), -sin(a), sin(a), cos(a)) * (at.xy - paddyGrid.xy);
    bool inside = all(greaterThan(at.xy, paddyBox.xy)) && all(lessThan(at.xy, paddyBox.zw));
    float side = inside && paddyGridInside > 0.0 ? paddyGridInside : paddyGrid.z;
    vec2 square = floor(p / side), part = p / side - square;
    bool across = hash(square + 3.0) < 0.5;
    float strip = floor((across ? part.y : part.x) * 10.0);
    float rice = hash(square * 10.0 + strip);
    field = rice < 0.4 ? vec3(0.33, 0.45, 0.20) : rice < 0.7 ? vec3(0.38, 0.49, 0.23) : rice < 0.9 ? vec3(0.30, 0.41, 0.24) : vec3(0.34, 0.42, 0.30);
    field = mix(field, grass, 0.25) * (0.92 + 0.08 * tufts);
    float levee = abs(fract((across ? part.y : part.x) * 10.0 + 0.5) - 0.5) * side / 10.0;
    float paths = min(min(part.x, 1.0 - part.x), min(part.y, 1.0 - part.y)) * side;
    field = mix(field, grass * 1.08, (1.0 - smoothstep(0.25, 0.6, levee)) * fine * 0.6);
    field = mix(field, grass * 1.1, (1.0 - smoothstep(0.6, 1.4, paths)) * middle * 0.8);
    sown = step(0.07, hash(square + 7.0)) * 0.9 * smoothstep(0.38, 0.56, clouds(at.xy / 900.0 + 4.0) + 0.2 * dry + 0.3);
  }
  if (paddies > 0.0) {
    // Wet rice in beds of a few hundred square metres between low banks of earth. Each is flooded, green with young
    // rice, grown, or ripe, as its owner planted it, and the beds of a village's land keep pace in patches.
    // The beds are of one size: a size that changes from place to place would bend their rows into rings far from the
    // middle. A gentle shift of their lines makes them uneven instead.
    vec2 size = vec2(34.0, 22.0);
    vec2 bed = (turned + 24.0 * vec2(noise(at.xy / 470.0), noise(at.yx / 390.0 + 5.0))) / size;
    // A family's beds lie in a strip of a few along the row, so the rows break into lengths of different shades.
    float row = floor(bed.x), lengths = 2.0 + floor(4.0 * hash(vec2(row, 17.0)));
    float own = hash(vec2(row, floor((bed.y + 7.0 * hash(vec2(row, 3.0))) / lengths)) + 31.0);
    // From far away a bed is smaller than a pixel: its own shade and its banks then give way to their average, or they
    // would shimmer in rings. Close by, a strip is a little ahead of or behind its neighbours.
    float near = 1.0 - smoothstep(1.2, 5.0, pixel);
    float season = clouds(at.xy / 650.0 + 2.0) + 0.14 * (own - 0.5) * (1.0 - smoothstep(4.0, 12.0, pixel)) + 0.3 * (clouds(at.xy / 110.0 + 8.0) - 0.5);
    vec3 rice = mix(vec3(0.36, 0.43, 0.38), vec3(0.47, 0.57, 0.25), smoothstep(0.28, 0.44, season));
    rice = mix(rice, vec3(0.31, 0.45, 0.18), smoothstep(0.44, 0.64, season));
    rice = mix(rice, vec3(0.56, 0.53, 0.28), smoothstep(0.64, 0.80, season));
    // Standing water shows the sky.
    rice = mix(rice, hazeColour, 0.18 * (1.0 - smoothstep(0.28, 0.42, season)));
    rice *= 0.9 + 0.12 * mix(0.5, own, near) + 0.06 * tufts;
    vec2 inside = (0.5 - abs(fract(bed) - 0.5)) * size;
    float bank = (1.0 - smoothstep(0.5, 1.3, min(inside.x, inside.y))) * near;
    rice = mix(rice, vec3(0.47, 0.45, 0.31), bank * 0.75 + (1.0 - near) * 0.06);
    field = mix(field, rice, paddies);
    sown = mix(sown, 0.95, paddies);
  }
  float flat_ = smoothstep(mix(0.93, 0.74, slopes), mix(0.99, 0.86, slopes), normal.z);
  // In the desert the picture says where the valley is, and where its fields are today.
  float valley = mix(1.0, smoothstep(0.12, 0.38, ground.b), dry);
  float fieldsNow = mix(ground.b, smoothstep(0.6, 0.9, ground.b), dry);
  // Around an oasis blue is how near to its springs the ground lies, and the water reaches as far as the age led it.
  valley = mix(valley, smoothstep(withered - 0.06, withered + 0.06, ground.b + 0.16 * (clouds(at.xy / 190.0 + 17.0) - 0.5) + 0.05 * (tufts - 0.5)) * step(0.02, ground.b), oasis);
  fieldsNow = mix(fieldsNow, sown, oasis);
  float tilledHere = tilled * flat_ * mix(sown, fieldsNow, modern);
  // Where the forest can close over the whole land, wildness is the share that it covers.
  float wildHere = mix(smoothstep(0.50, 0.60, patches) * wildness, smoothstep(0.70 - 0.5 * wildness, 0.80 - 0.5 * wildness, patches), closedWoods);
  // Over the atlas's landscape from high up, the fields stay.
  float fieldsKept = 0.0;
  if (ownFields > 0.0) {
    // The city's own fields of the year, and today's as our time comes. Their edges wander a little, as hedges and ditches do.
    float share = mix(farmed(at.xy), fieldsNow, modern);
    float farmedHere = smoothstep(0.25, 0.75, share + (tufts - 0.5) * 0.3) * smoothstep(0.86, 0.93, normal.z);
    // Open fields lie in furlongs of about 240 m, each cut into ten strips that run one way or the other, and its
    // strips share the furlong's crop in the rotation of three years: winter grain, spring grain, fallow. Enclosed
    // fields are blocks of about 190 by 120 m, each with its own crop. Meadows for hay lie among both.
    vec2 furlong = floor(turned / 240.0), inFurlong = turned / 240.0 - furlong;
    bool across = hash(furlong + 41.0) < 0.5;
    float along = across ? inFurlong.y : inFurlong.x;
    float strip = floor(along * 10.0);
    vec2 block = floor((turned + vec2(70.0, 40.0)) / vec2(190.0, 120.0)), inBlock = (turned + vec2(70.0, 40.0)) / vec2(190.0, 120.0) - block;
    bool inStrips = hash(furlong + 5.0) < strips;
    vec2 parcel = inStrips ? furlong : block + 900.0;
    float cropped = mix(tilled, 1.0, modern);
    float kind = hash(parcel + 9.0) < cropped ? mod(floor(hash(parcel + 13.0) * 3.0) + year, 3.0) : 4.0;
    // In our time a quarter of the land under crops grows green fodder or roots.
    if (kind < 4.0 && hash(parcel + vec2(year, 17.0)) < 0.25 * modern) kind = 3.0;
    vec3 crops = crop(kind);
    // Each strip a little ahead of or behind its neighbours, which from far away fades into the furlong's mean.
    float own = inStrips ? hash(furlong * 10.0 + strip + 3.0) : 0.5;
    crops *= 0.93 + 0.14 * mix(0.5, own, middle) + 0.06 * tufts;
    vec2 edge = inStrips ? (0.5 - abs(fract(inFurlong) - 0.5)) * 240.0 : (0.5 - abs(fract(inBlock) - 0.5)) * vec2(190.0, 120.0);
    // Furrows between the strips, and grass along the edges of furlongs and blocks.
    float furrow = inStrips ? (1.0 - smoothstep(0.3, 0.9, abs(fract(along * 10.0 + 0.5) - 0.5) * 24.0)) * fine : 0.0;
    crops *= 1.0 - 0.18 * furrow;
    crops = mix(crops, grass * 1.05, (1.0 - smoothstep(1.5, 4.0, min(edge.x, edge.y))) * middle * 0.7);
    // Fields of wet rice keep their beds.
    field = mix(field, crops, ownFields * (1.0 - paddies));
    tilledHere = mix(tilledHere, farmedHere, ownFields);
    // Woods keep off the fields and the meadows and pasture around them, and cover the rest as far as wildness says,
    // in today's woods first.
    float cleared = max(farmedHere, 0.7 * farmedAround(at.xy));
    float wild = max(ground.g * smoothstep(0.1, 0.5, wildness), smoothstep(0.62 - 0.4 * wildness, 0.72 - 0.4 * wildness, patches));
    wildHere = mix(wildHere, wild * (1.0 - cleared), ownFields);
    fieldsKept = ownFields * farmedHere * 0.9;
  }
  vec3 soil = mix(grass, field, tilledHere);
  vec3 wood = mix(vec3(0.25, 0.32, 0.17), vec3(0.32, 0.38, 0.20), tufts) * (0.85 + 0.3 * blades);
  float wooded = mix(wildHere, ground.g, modern);
  soil = mix(soil, wood, wooded * 0.85);
  if (crags.y > 0.0) {
    // Grey limestone with grass in its folds above the trees, and cliffs below them.
    float high = smoothstep(crags.x, crags.y, at.z + 420.0 * (patches - 0.5) + 260.0 * (noise(at.xy / 95.0) - 0.5));
    float cliff = smoothstep(0.80, 0.68, normal.z + 0.12 * (noise(at.xy / 60.0) - 0.5)) * smoothstep(0.12 * crags.x, 0.4 * crags.x, at.z);
    vec3 limestone = mix(vec3(0.62, 0.61, 0.57), vec3(0.47, 0.47, 0.43), smoothstep(0.25, 0.75, 0.35 * noise(vec2(at.z / 26.0, length(at.xy) / 90.0)) + 0.65 * noise(at.xy / 41.0))) * (0.9 + 0.12 * tufts + 0.06 * blades);
    soil = mix(soil, limestone, max(high * 0.88, cliff * 0.65));
  }
  if (dry > 0.0) {
    // Reeds and pools in the low parts of the valley, sand and gravel beside it, and bare rock on the slopes.
    soil = mix(soil, mix(vec3(0.30, 0.38, 0.19), vec3(0.25, 0.34, 0.22), smoothstep(0.5, 0.72, clouds(at.xy / 60.0))), marsh * 0.8 * smoothstep(0.58, 0.72, clouds(at.xy / 520.0 + 9.0)));
    vec3 sand = mix(vec3(0.75, 0.65, 0.48), vec3(0.67, 0.57, 0.42), smoothstep(0.3, 0.7, clouds(at.xy / 420.0)));
    sand *= 0.92 + 0.10 * tufts + 0.06 * blades;
    vec3 rock = mix(vec3(0.72, 0.64, 0.50), vec3(0.60, 0.52, 0.40), smoothstep(0.35, 0.65, noise(vec2(at.z / 4.0, length(at.xy) / 300.0))));
    if (rockBelt.y > rockBelt.x) {
      // Layers of the city's own rock, and sand of the same colour, thinner, between them.
      float own = smoothstep(rockBelt.x - rockBelt.z, rockBelt.x + rockBelt.z, at.x + 500.0 * (patches - 0.5)) * smoothstep(rockBelt.y + rockBelt.z, rockBelt.y - rockBelt.z, at.x + 500.0 * (patches - 0.5));
      vec3 layers = mix(rockPale, rockDark, smoothstep(0.3, 0.7, noise(vec2(at.z / 7.0, length(at.xy) / 260.0)))) * (0.92 + 0.1 * tufts + 0.06 * blades);
      rock = mix(rock, layers, own);
      sand = mix(sand, mix(sand, rockPale, 0.55), own);
    }
    sand = mix(sand, rock, smoothstep(0.985, 0.93, normal.z));
    soil = mix(sand, soil, max(valley * (1.0 - withered * (1.0 - fieldsNow) * (1.0 - oasis)), wooded * modern));
  }
  // The low ground by the river was marsh until it was drained.
  float low = marsh * (1.0 - dry) * (1.0 - smoothstep(wetland.x, wetland.y, at.z)) * (1.0 - smoothstep(wetland.z, wetland.w, length(at.xy)));
  vec3 wet = mix(vec3(0.30, 0.36, 0.20), vec3(0.22, 0.31, 0.29), smoothstep(0.45, 0.6, clouds(at.xy / 34.0)));
  soil = mix(soil, wet, low * 0.9);
  // Polders cut into long strips by ditches, where the land picture has an alpha (Amsterdam's): each strip a shade of
  // its own, and the ditches dark with water once the land was drained. Far away they fade into their mean.
  float drained = (1.0 - marsh) * (1.0 - dry);
  if (siltAlpha == 0.0 && landAt.a < 0.995 && drained > 0.0) {
    float ditch = mix(0.12, 1.0 - smoothstep(0.12, 0.38, landAt.a), middle);
    float shade = mix(0.5, smoothstep(0.4, 0.98, landAt.a), middle);
    soil *= mix(1.0, 0.86 + 0.24 * shade, drained * (1.0 - ditch));
    soil = mix(soil, vec3(0.17, 0.23, 0.21), ditch * drained * 0.8);
  }

  // From high up low ground stays where the landscape has sea, in the landscape's duller green, or in its own colours in the desert.
  float lowGround = lowland * (1.0 - smoothstep(mix(9.0, 120.0, dry), mix(15.0, 220.0, dry), at.z));
  soil = mix(soil, mix(vec3(dot(soil, vec3(0.3, 0.5, 0.2))), vec3(0.42), 0.4) * vec3(1.06, 1.04, 0.66), lowGround * (1.0 - country) * (1.0 - dry) * 0.9);

  // Streets and yards between the buildings: earth at first, basalt and travertine, and asphalt in our time.
  float town = built(at.xy);
  if (park.z > 0.0) town *= smoothstep(0.92, 1.04, length((at.xy - park.xy) / park.zw));
  // Where fewer people lived, grass and gardens grew between the houses.
  town *= mix(1.0, smoothstep(0.42, 0.58, clouds(at.xy / 70.0 + 11.0)), thin);
  vec3 earth = mix(vec3(0.62, 0.53, 0.39), vec3(0.54, 0.46, 0.34), tufts);
  vec3 stone = mix(vec3(0.57, 0.53, 0.46), vec3(0.50, 0.47, 0.42), tufts) * (0.94 + 0.1 * blades);
  vec3 asphalt = mix(vec3(0.46, 0.46, 0.46), vec3(0.52, 0.51, 0.49), tufts);
  vec3 paved = mix(earth, stone, stoned);
  paved = mix(paved, asphalt, asphalted * smoothstep(keeps.z, keeps.w, length(at.xy - keeps.xy)));
  // Gardens inside the blocks of today.
  paved = mix(paved, grass * 0.9, modern * (0.75 - 0.62 * dry) * smoothstep(1300.0, 2400.0, length(at.xy - denseAround)) * smoothstep(0.56, 0.68, clouds(at.xy / 38.0)));
  paved = mix(paved, mix(grass, wood, 0.4), modern * smoothstep(0.35, 0.65, ground.g) * 0.95);
  // Kitchen gardens and orchards behind the houses before our time, fewer in the crowded middle.
  paved = mix(paved, grass * 0.92, yards * smoothstep(yardsAround.z, yardsAround.w, length(at.xy - yardsAround.xy)) * smoothstep(0.42 - 0.3 * lawns, 0.6 - 0.3 * lawns, clouds(at.xy / 30.0 + 5.0)));
  vec3 tiles = mix(oldRoofs, newRoofs, fresh);
  paved = mix(paved, tiles * (0.86 + 0.28 * noise(at.xy / 37.0)), roofs * 0.8);
  float streets = smoothstep(0.15, 0.75, town + (tufts - 0.5) * 0.35);
  vec3 surface = mix(soil, paved, streets);

  vec3 result = lighted(surface, normal, at);
  // The river, green-brown and darker in the middle, with sand at its banks until the embankments.
  float water = 0.0;
  float depth = shoreAt(at.xy);
  bool held = lake.z > 0.0 && length((at.xy - lake.xy) / lake.zw) < 1.0;
  if (held) depth = 24.0;
  // Seen from far away the banks are thinner than a pixel and narrow water takes the colour of deep water, so a canal
  // stays water and does not become a pale line.
  float far = smoothstep(4.0, 12.0, pixel);
  float bank = (1.0 - smoothstep(0.0, 9.0, -depth)) * (1.0 - quays * step(length(at.xy), quaysWithin)) * (1.0 - far) * banks;
  result = mix(result, lighted(vec3(0.66, 0.58, 0.42), normal, at), bank * 0.7);
  water = smoothstep(-0.5 * pixel, 0.5 * pixel + 0.2, depth);
  if (water > 0.0) {
    vec3 deep = sea > 0.0 ? mix(vec3(0.27, 0.42, 0.42), vec3(0.11, 0.25, 0.33), smoothstep(0.0, 55.0, depth))
      : mix(vec3(0.40, 0.44, 0.30), vec3(0.25, 0.33, 0.27), smoothstep(0.0, 22.0, depth + max(far, canals) * 18.0));
    deep = mix(deep, mix(vec3(0.58, 0.45, 0.32), vec3(0.50, 0.37, 0.26), smoothstep(0.0, 60.0, depth + far * 40.0)), silt);
    // From high up all water takes the landscape's colour for water (LAKE in gl/shaders.ts), so the square's edge does not show.
    deep = mix(deep, vec3(34.0, 66.0, 88.0) / 255.0, smoothstep(10.0, 40.0, pixel));
    vec2 ripple = vec2(noise(at.xy / 3.1) - 0.5, noise(at.yx / 2.7 + 9.0) - 0.5) * 0.12 * fine;
    vec3 up = normalize(vec3(ripple, 1.0));
    vec3 toEye = -from / away;
    float mirror = (0.05 + 0.7 * pow(1.0 - max(dot(toEye, up), 0.0), 4.0)) * (1.0 - 0.6 * canals);
    float glint = pow(max(dot(reflect(-sun, up), toEye), 0.0), 90.0) * 0.5;
    vec3 flow = mix(deep * (0.55 + 0.6 * lit(at, vec3(0.0, 0.0, 1.0))), hazeColour, mirror) + glint;
    if (frozen > 0.0) {
      // Grey ice with snow blown over it, which breaks up some kilometres off the town, where the open water begins.
      float drift = smoothstep(0.35, 0.65, clouds(at.xy / 90.0));
      vec3 ice = mix(vec3(0.62, 0.69, 0.73), vec3(0.76, 0.80, 0.83), drift) * (0.97 + 0.06 * noise(at.xy / 4.0));
      float floes = smoothstep(0.42, 0.5, clouds(at.xy / 260.0 + 3.0) + 0.6 * smoothstep(ICE_ENDS.y, ICE_ENDS.x, length(at.xy)) - 0.3 * smoothstep(ICE_ENDS.x, ICE_ENDS.y, length(at.xy)));
      flow = mix(flow, ice * (0.55 + 0.6 * lit(at, vec3(0.0, 0.0, 1.0))), frozen * floes);
    }
    result = mix(result, flow, water);
  }
  // The last kilometres blend into the atlas's landscape.
  // Not on low ground by the sea or near it: the landscape's coast is coarser, and has water where land was won since.
  float coast = 0.0;
  if (sea > 0.0 && country < 1.0) {
    for (int i = 0; i < 24; i++) {
      float turn = float(i) * 0.7854 + float(i / 8) * 0.26;
      coast += smoothstep(-60.0, 0.0, shoreAt(at.xy + float(i / 8 + 1) * 220.0 * vec2(cos(turn), sin(turn))));
    }
    coast = max(min(coast / 4.0, 1.0), 1.0 - smoothstep(4.0, 9.0, at.z));
  }
  float shown = mix(country, 1.0, max(max(max(streets, water), max(coast, lowGround)), fieldsKept * (1.0 - water)));
  colour = vec4(hazed(result, away), (1.0 - smoothstep(mix(0.35, 0.80, max(country, lowGround)), 0.98, edge)) * shown);
  colour.rgb *= colour.a;
}`;

/** A strip along a street. It follows the ground, and lies a little nearer to the camera than it. */
export const WAY_VERTEX = `${HEADER}${SEEN}${GROUND}
layout(location = 0) in vec2 spot;
layout(location = 1) in vec2 across;
layout(location = 2) in vec2 years;
layout(location = 3) in vec2 kindAndWidth;
out vec3 at;
out vec3 from;
out vec2 side;
out float wayKind;
void main() {
  at = vec3(spot, groundAt(spot) + 0.25);
  from = placed(at);
  gl_Position = there(years) ? clip(from * 0.9985) : NOWHERE;
  side = vec2(across.x, across.y);
  wayKind = kindAndWidth.x;
}`;

export const WAY_FRAGMENT = `${HEADER}${GROUND}${NOISE}${LIGHT}
in vec3 at;
in vec3 from;
in vec2 side;
in float wayKind;
// How far the city's streets were of stone rather than earth, and its roads of asphalt with lines painted on them.
uniform float stoned;
uniform float asphalted;
uniform float lined;
out vec4 colour;
void main() {
  int kind = int(round(wayKind));
  float away = length(from);
  float pixel = max(length(fwidth(at.xy)), 0.01);
  float fine = 1.0 - smoothstep(0.3, 2.0, pixel);
  float grain = mix(0.5, noise(at.xy * 1.3), fine);
  vec3 surface = kind == 0 ? vec3(0.46, 0.44, 0.41) : kind == 1 ? vec3(0.64, 0.55, 0.41) : kind == 2 ? vec3(0.40, 0.40, 0.41) : kind == 4 ? vec3(0.27, 0.40, 0.38) : kind == 5 ? vec3(0.33, 0.41, 0.21) : kind == 6 ? vec3(0.285, 0.38, 0.315) : vec3(0.45, 0.40, 0.36);
  // Today's larger roads are older than their asphalt.
  if (kind == 2) surface = mix(mix(vec3(0.58, 0.51, 0.40), vec3(0.46, 0.44, 0.41), stoned), surface, asphalted);
  surface *= 0.92 + 0.16 * grain;
  if (kind == 2) surface = mix(surface, vec3(0.85), lined * fine * step(0.97, 1.0 - abs(side.x)) * step(0.5, fract(side.y / 9.0)) * 0.7);
  if (kind == 3) surface = mix(surface, vec3(0.30), fine * step(0.75, fract(side.y / 0.8)) * 0.6);
  float edge = 1.0 - smoothstep(0.86, 1.0, abs(side.x));
  colour = vec4(hazed(lighted(surface, vec3(0.0, 0.0, 1.0), at), away), 1.0) * edge;
}`;

/**
 * The material of a surface, its pattern and its place, shared by walls, roofs and landmarks. The material and seed are
 * whole numbers, passed as floats because no shader here uses `flat` (see HEADER).
 */
const SURFACE_OUT = `
out vec3 at;
out vec3 from;
out vec2 pattern;
out vec3 facing;
out vec3 tint;
out vec4 madeAs;
`;

/**
 * One wall of a building: an instance per wall, from one corner of the house to the next. A gable is a second wall
 * along the same side, from the eaves up to a point over its middle, whose last byte is how much higher that lies.
 */
export const WALL_VERTEX = `${HEADER}${SEEN}${SURFACE_OUT}
// The middle of the tile, in metres, and the height that the tile's heights count from.
uniform vec2 tile;
uniform float datum;
layout(location = 0) in vec4 ends;
layout(location = 1) in vec2 heights;
layout(location = 2) in vec2 years;
layout(location = 3) in vec4 colourAndMaterial;
layout(location = 4) in vec4 patternAndSeed;
void main() {
  if (!there(years)) { gl_Position = NOWHERE; return; }
  float along = float(gl_VertexID & 1), up = float(gl_VertexID >> 1);
  vec2 a = ends.xy * 0.1, b = ends.zw * 0.1;
  float gable = patternAndSeed.w * 25.5;
  vec2 range = gable > 0.0 ? vec2(heights.y * 0.1, heights.y * 0.1 + gable) : heights * 0.1;
  if (gable > 0.0 && up > 0.5) along = 0.5;
  at = vec3(tile + mix(a, b, along), mix(range.x, range.y, up) + datum - sunk());
  from = placed(at);
  gl_Position = clip(from);
  float length_ = length(b - a);
  facing = vec3((b.y - a.y) / length_, -(b.x - a.x) / length_, 0.0);
  // Floors count from the lowest ground at the house, which lies 1.5 metres above the foot of its walls.
  pattern = vec2((along - 0.5) * length_, at.z + sunk() - heights.x * 0.1 - datum - 1.5);
  tint = colourAndMaterial.rgb;
  madeAs = vec4(ivec4(int(colourAndMaterial.a * 255.0 + 0.5), ivec3(patternAndSeed.xyz * 255.0 + 0.5)));
}`;

export const ROOF_VERTEX = `${HEADER}${SEEN}${SURFACE_OUT}
uniform vec2 tile;
uniform float datum;
layout(location = 0) in vec4 spot;
layout(location = 2) in vec2 years;
layout(location = 3) in vec4 colourAndMaterial;
layout(location = 4) in vec4 normalAndSeed;
void main() {
  if (!there(years)) { gl_Position = NOWHERE; return; }
  at = vec3(tile + spot.xy * 0.1, spot.z * 0.1 + datum - sunk());
  from = placed(at);
  gl_Position = clip(from);
  facing = normalize(normalAndSeed.xyz);
  // Rows of tiles run along the slope.
  vec2 down = length(facing.xy) > 0.05 ? normalize(facing.xy) : vec2(0.0, 1.0);
  // On zinc it is the height above the eaves instead, in metres.
  int made_ = int(colourAndMaterial.a * 255.0 + 0.5);
  pattern = vec2(dot(at.xy, vec2(-down.y, down.x)), made_ == ${MATERIAL.zinc} ? normalAndSeed.w * 12.7 : dot(at.xy, down));
  tint = colourAndMaterial.rgb;
  madeAs = vec4(ivec4(made_, 0, 0, int(spot.w)));
}`;

/**
 * A house far away as a block: an instance per house, from the corners of blockShape() in tiles.ts, turned and
 * stretched to the house's rectangle, with walls and a roof in the house's own materials and colours.
 */
export const BLOCK_VERTEX = `${HEADER}${SEEN}${SURFACE_OUT}
uniform vec2 tile;
uniform float datum;
layout(location = 0) in vec4 corner;
layout(location = 1) in vec4 middleAndHalves;
layout(location = 2) in vec4 heights;
layout(location = 3) in vec2 years;
layout(location = 4) in vec4 wallColour;
layout(location = 5) in vec4 patternAndTurn;
layout(location = 6) in vec4 roofColour;
void main() {
  if (!there(years)) { gl_Position = NOWHERE; return; }
  float turn = patternAndTurn.w * (255.0 / 256.0) * PI * 0.5;
  vec2 along = vec2(cos(turn), sin(turn)), across = vec2(-along.y, along.x);
  vec2 halves = middleAndHalves.zw * 0.1;
  float foot = heights.x * 0.1, eaves = heights.y * 0.1, rise = heights.z * 0.1, slope = abs(heights.w) * 0.1;
  // Slopes deeper than the narrower half meet in a ridge, at the height the slope reaches there.
  float inset = min(slope, min(halves.x, halves.y));
  // A negative slope is a gable, whose ridge runs along the longer half to walls at both ends.
  bool gable = heights.w < 0.0, ridgeAlong = halves.x >= halves.y;
  vec2 insets = !gable ? vec2(inset) : ridgeAlong ? vec2(0.0, inset) : vec2(inset, 0.0);
  float z = corner.z < 0.5 ? foot : corner.z < 1.5 ? eaves : eaves + (slope > 0.0 ? rise * inset / slope : 0.0);
  vec2 middle = tile + middleAndHalves.xy * 0.1;
  int face = int(corner.w + 0.5);
  vec2 spot = corner.xy;
  // Each of the two walls is the one of its pair that faces the camera, or the sun while drawing shadows.
  if (face < 2 && dot(eye.xy / vec2(wide, 1.0) - middle, face == 0 ? along : across) < 0.0) {
    face += 2;
    spot = -spot;
  }
  vec2 flat_ = spot * (halves - (corner.z > 1.5 ? insets : vec2(0.0)));
  at = vec3(middle + along * flat_.x + across * flat_.y, z + datum - sunk());
  from = placed(at);
  gl_Position = clip(from);
  vec2 out_ = face % 4 == 0 ? along : face % 4 == 1 ? across : face % 4 == 2 ? -along : -across;
  bool end = gable && face >= 4 && face < 8 && (face % 2 == 0) == ridgeAlong;
  if (face < 4 || end) {
    facing = vec3(out_, 0.0);
    // As in WALL_VERTEX: along the wall, and up from 1.5 metres above its foot.
    pattern = vec2(face % 2 == 0 ? flat_.y : flat_.x, z - foot - 1.5);
    tint = wallColour.rgb;
    madeAs = vec4(ivec4(int(wallColour.a * 255.0 + 0.5), ivec3(patternAndTurn.xyz * 255.0 + 0.5)));
    return;
  }
  float steep = length(vec2(rise, slope));
  facing = face == 8 || steep == 0.0 ? vec3(0.0, 0.0, 1.0) : vec3(out_ * rise / steep, slope / steep);
  // As in ROOF_VERTEX.
  vec2 down = length(facing.xy) > 0.05 ? normalize(facing.xy) : vec2(0.0, 1.0);
  int made_ = int(roofColour.a * 255.0 + 0.5);
  pattern = vec2(dot(at.xy, vec2(-down.y, down.x)), made_ == ${MATERIAL.zinc} ? z - eaves : dot(at.xy, down));
  tint = roofColour.rgb;
  madeAs = vec4(ivec4(made_, 0, 0, int(patternAndTurn.z * 255.0 + 0.5)));
}`;

export const SOLID_VERTEX = `${HEADER}${SEEN}${SURFACE_OUT}
layout(location = 0) in vec3 spot;
layout(location = 1) in vec2 uv;
layout(location = 2) in vec4 normal;
layout(location = 3) in vec4 fill;
layout(location = 4) in vec4 patternBytes;
layout(location = 5) in vec2 years;
void main() {
  if (!there(years)) { gl_Position = NOWHERE; return; }
  at = spot - vec3(0.0, 0.0, sunk());
  from = placed(at);
  gl_Position = clip(from);
  facing = normalize(normal.xyz);
  pattern = uv;
  tint = fill.rgb;
  madeAs = vec4(ivec4(patternBytes * 255.0 + 0.5));
}`;

const steps = PATTERN_STEPS.toFixed(1);
export const SURFACE_FRAGMENT = `${HEADER}${GROUND}${NOISE}${LIGHT}
in vec3 at;
in vec3 from;
in vec2 pattern;
in vec3 facing;
in vec3 tint;
in vec4 madeAs;
// The landmark under the pointer stands out.
uniform float glow;
out vec4 colour;

/** 1 inside an arch or a door of a row, 0 on the piers. Blurred over \`soft\` of a step. */
float opening(vec2 cell, float wide, float high, bool round_, float soft) {
  float x = abs(cell.x - 0.5) * 2.0 / wide;
  float top = round_ ? high + (x < 1.0 ? sqrt(1.0 - x * x) : 0.0) * wide * 0.5 : high;
  return (1.0 - smoothstep(1.0 - soft, 1.0 + soft, x)) * (1.0 - smoothstep(top - soft, top + soft, cell.y));
}

void main() {
  float away = length(from);
  vec3 toEye = -from / away;
  // Banks and arches are single sheets that show from both sides.
  ivec4 made = ivec4(round(madeAs));
  vec3 normal = dot(facing, toEye) < 0.0 ? -facing : facing;
  vec3 surface = tint;
  float pixel = max(length(fwidth(pattern)), 0.005);
  float seed = float(made.w);
  vec2 unit = max(vec2(made.yz) / ${steps}, vec2(0.25));
  float shine = 0.0;
  float dark = 0.0;
  if (made.x == ${MATERIAL.tiles}) {
    float row = mix(0.5, smoothstep(0.15, 0.5, abs(fract(pattern.x / 0.55) - 0.5)), 1.0 - smoothstep(0.15, 0.5, pixel));
    float patch_ = noise(at.xy / 2.3) * 0.5 + noise(at.xy / 0.7) * 0.5;
    surface *= 0.80 + 0.22 * row + 0.20 * mix(0.5, patch_, 1.0 - smoothstep(0.5, 3.0, pixel));
  } else if (made.x == ${MATERIAL.thatch}) {
    surface *= 0.8 + 0.4 * mix(0.5, noise(vec2(pattern.x * 5.0, pattern.y * 0.8)), 1.0 - smoothstep(0.1, 0.5, pixel));
  } else if (made.x == ${MATERIAL.windows} || made.x == ${MATERIAL.flats}) {
    vec2 count = pattern / unit;
    vec2 cell = fract(count);
    vec2 id = floor(count);
    bool modern = made.x == ${MATERIAL.flats};
    float sharp = 1.0 - smoothstep(0.12, 0.45, pixel / min(unit.x, unit.y));
    float soft = clamp(pixel / unit.x, 0.02, 0.4);
    vec2 size = modern ? vec2(0.52, 0.46) : vec2(0.30, 0.42);
    float window = smoothstep(size.x * 0.5 + soft, size.x * 0.5 - soft, abs(cell.x - 0.5)) * smoothstep(size.y * 0.5 + soft, size.y * 0.5 - soft, abs(cell.y - 0.52));
    // Doors and shops on the ground floor of old houses. Some windows are walled up or were never there.
    if (!modern && id.y == 0.0) window = opening(cell, 0.5, 0.72, false, soft);
    else if (!modern && hash(id + seed) < 0.2) window = 0.0;
    if (count.y < 0.0) window = 0.0;
    float mean = size.x * size.y * 0.8;
    dark = mix(mean, window, sharp) * 0.62;
    if (modern) {
      float slab = smoothstep(0.1, 0.06, cell.y) * step(0.0, count.y);
      surface = mix(surface, surface * 1.12, slab * sharp);
      if (hash(vec2(id.x, seed)) < 0.4) surface = mix(surface, surface * 0.86, sharp * step(cell.y, 0.32) * step(0.5, id.y));
    }
    surface *= 0.94 + 0.1 * noise(at.xy / 9.0 + at.z / 7.0);
  } else if (made.x == ${MATERIAL.arcade} || made.x == ${MATERIAL.openArcade}) {
    vec2 count = pattern / unit;
    vec2 cell = fract(count);
    float soft = clamp(pixel / unit.x, 0.01, 0.4);
    float sharp = 1.0 - smoothstep(0.2, 0.6, pixel / unit.x);
    // In metres an arch is as high as half its width.
    vec2 metres = vec2(cell.x * unit.x, cell.y * unit.y);
    float wide = unit.x * 0.36;
    float off = abs(metres.x - unit.x * 0.5);
    float spring = max(unit.y * 0.80 - wide, unit.y * 0.1);
    float top = spring + (off < wide ? sqrt(max(wide * wide - off * off, 0.0)) : 0.0);
    float hole = (1.0 - smoothstep(wide - soft * unit.x, wide + soft * unit.x, off)) * (1.0 - smoothstep(top - pixel, top + pixel, metres.y));
    if (made.x == ${MATERIAL.openArcade}) {
      // A bridge or an aqueduct is one storey, and below the springing only its piers go on down.
      float y = pattern.y;
      float narrow = min(wide, unit.y * 0.62);
      float rise = unit.y * 0.84;
      bool open_ = off < unit.x * 0.42 && y < rise - narrow + sqrt(max(1.0 - pow(off / (unit.x * 0.42), 2.0), 0.0)) * narrow;
      if (open_) discard;
    } else {
      if (count.y < 0.0 || count.y > floor(count.y + 0.001) + 1.0) hole = 0.0;
      dark = mix(0.42, hole, sharp) * 0.78;
      surface *= mix(1.0, 1.08, sharp * step(0.93, cell.y));
    }
    surface *= 0.92 + 0.14 * noise(at.xy / 3.0 + at.z);
  } else if (made.x == ${MATERIAL.colonnade}) {
    vec2 count = pattern / unit;
    float across = abs(fract(count.x) - 0.5) * 2.0;
    float sharp = 1.0 - smoothstep(0.15, 0.5, pixel / unit.x);
    float soft = clamp(2.0 * pixel / unit.x, 0.02, 0.5);
    float between = smoothstep(0.36 - soft, 0.36 + soft, across);
    float in_ = step(0.0, count.y) * step(count.y, 0.96);
    // The round of a column is lighter in its middle.
    surface *= 1.0 - 0.25 * sharp * in_ * smoothstep(0.1, 0.36, across) * (1.0 - between);
    dark = mix(0.6, between, sharp) * in_ * 0.72;
  } else if (made.x == ${MATERIAL.blocks}) {
    vec2 size = vec2(1.6, 0.75);
    float row = floor(pattern.y / size.y);
    vec2 cell = vec2(fract(pattern.x / size.x + row * 0.5), fract(pattern.y / size.y));
    float joint = max(step(cell.x, 0.04), step(cell.y, 0.08)) * (1.0 - smoothstep(0.08, 0.3, pixel));
    surface *= (0.9 + 0.16 * noise(at.xy / 2.0 + at.z * 1.3)) * (1.0 - 0.25 * joint);
  } else if (made.x == ${MATERIAL.grass}) {
    surface *= 0.8 + 0.35 * clouds(at.xy / 6.0);
  } else if (made.x == ${MATERIAL.foliage}) {
    surface *= 0.7 + 0.6 * clouds(at.xy / 2.5 + at.z);
  } else if (made.x == ${MATERIAL.terrace}) {
    surface *= 0.9 + 0.16 * noise(at.xy / 3.5 + seed) + 0.05 * noise(at.xy);
  } else if (made.x == ${MATERIAL.glass}) {
    vec2 cell = fract(pattern / unit);
    float frame = max(step(cell.x, 0.07), step(cell.y, 0.07)) * (1.0 - smoothstep(0.1, 0.5, pixel));
    surface = mix(surface, vec3(0.8), frame * 0.5);
    shine = 0.35;
  } else if (made.x == ${MATERIAL.bands}) {
    float course = fract(pattern.y / 2.7);
    float brick = smoothstep(0.66, 0.70, course) * (1.0 - smoothstep(0.96, 1.0, course));
    float near = 1.0 - smoothstep(0.5, 2.0, pixel);
    surface = mix(surface, vec3(0.66, 0.42, 0.31), mix(0.3, brick, near) * 0.85);
    surface *= 0.86 + 0.24 * mix(0.5, noise(vec2(pattern.x / 0.9, pattern.y / 0.6)), 1.0 - smoothstep(0.2, 0.8, pixel));
    if (made.y > 0) {
      vec2 cell = fract(pattern / unit);
      float soft = clamp(pixel / unit.x, 0.02, 0.4);
      dark = mix(0.12, opening(cell - vec2(0.0, 0.28), 0.34, 0.34, true, soft) * step(0.28, cell.y) * step(0.0, pattern.y), 1.0 - smoothstep(0.15, 0.5, pixel / unit.x)) * 0.7;
    }
  } else if (made.x == ${MATERIAL.facade}) {
    vec2 count = pattern / unit;
    vec2 cell = fract(count);
    float floor_ = floor(count.y);
    float sharp = 1.0 - smoothstep(0.12, 0.45, pixel / unit.x);
    float soft = clamp(pixel / unit.x, 0.02, 0.4);
    // Tall windows, and shops under an awning at the street.
    vec2 size = floor_ == 0.0 ? vec2(0.74, 0.78) : vec2(0.40, 0.68);
    float window = smoothstep(size.x * 0.5 + soft, size.x * 0.5 - soft, abs(cell.x - 0.5)) * smoothstep(size.y * 0.5 + soft, size.y * 0.5 - soft, abs(cell.y - size.y * 0.5 - 0.06));
    if (count.y < 0.0) window = 0.0;
    dark = mix(0.24, window, sharp) * 0.6;
    float line = (1.0 - smoothstep(0.10, 0.16, cell.y)) * step(0.0, count.y);
    bool balcony = floor_ == 2.0 || floor_ == 5.0;
    surface = mix(surface, balcony ? vec3(0.28, 0.28, 0.29) : surface * 1.1, line * sharp * (balcony ? 0.75 : 1.0));
    surface *= 0.94 + 0.1 * noise(at.xy / 11.0 + at.z / 8.0);
  } else if (made.x == ${MATERIAL.balconies}) {
    vec2 count = pattern / unit;
    vec2 cell = fract(count);
    vec2 id = floor(count);
    float sharp = 1.0 - smoothstep(0.15, 0.5, pixel / unit.y);
    float soft = clamp(pixel / unit.y, 0.02, 0.4);
    float above = step(0.0, count.y);
    // A light parapet, the shade behind it, and the slab of the next floor. Shops stand open at the street.
    float shadow = smoothstep(0.34 - soft, 0.34 + soft, cell.y) * (1.0 - smoothstep(0.90 - soft, 0.90 + soft, cell.y));
    float pane = smoothstep(0.06, 0.10, cell.x) * (1.0 - smoothstep(0.90, 0.94, cell.x));
    // Some stretches of a wall have no balcony but windows.
    bool plain_ = hash(vec2(floor(id.x / 2.0), seed)) < 0.28;
    float window = plain_ ? (1.0 - smoothstep(0.24, 0.24 + soft, abs(cell.x - 0.5))) * smoothstep(0.30, 0.30 + soft, cell.y) * (1.0 - smoothstep(0.78, 0.78 + soft, cell.y)) : shadow * mix(0.62, 1.0, pane);
    if (id.y == 0.0) window = (1.0 - smoothstep(0.80, 0.84, cell.y)) * pane;
    dark = mix(0.36, window, sharp) * above * 0.6;
    if (!plain_ && id.y > 0.5) {
      surface *= mix(1.0, 1.06, sharp * step(cell.y, 0.34));
      if (hash(id + seed * 0.37) < 0.16) {
        // An awning, let down halfway.
        float cloth = step(0.52, cell.y) * step(cell.y, 0.90) * sharp;
        surface = mix(surface, hash(id.yx + seed) < 0.5 ? vec3(0.80, 0.70, 0.52) : hash(id.yx + seed) < 0.75 ? vec3(0.42, 0.52, 0.44) : vec3(0.72, 0.46, 0.34), cloth);
        dark = mix(dark, 0.05, cloth);
      }
    }
    surface *= 0.94 + 0.1 * noise(at.xy / 9.0 + at.z / 7.0);
  } else if (made.x == ${MATERIAL.zinc}) {
    float seam = step(abs(fract(pattern.x / 0.65) - 0.5), 0.07) * (1.0 - smoothstep(0.08, 0.3, pixel));
    surface *= (0.92 + 0.14 * noise(at.xy / 4.0 + seed)) * (1.0 - 0.22 * seam);
    if (facing.z < 0.85 && pattern.y > 0.4 && pattern.y < 2.7) {
      // Dormers: a light frame around a dark pane.
      float x = abs(fract(pattern.x / 2.8 + seed * 0.13) - 0.5) * 2.8;
      float near = 1.0 - smoothstep(0.3, 1.1, pixel);
      float soft = max(pixel, 0.03);
      surface = mix(surface, vec3(0.82, 0.79, 0.72), (1.0 - smoothstep(0.75, 0.75 + soft, x)) * near);
      dark = mix(0.12, (1.0 - smoothstep(0.48, 0.48 + soft, x)) * step(0.65, pattern.y) * step(pattern.y, 2.35), near) * 0.62;
    }
  } else if (made.x == ${MATERIAL.timber}) {
    vec2 count = pattern / unit;
    vec2 cell = fract(count), id = floor(count);
    vec2 metres = cell * unit;
    float near = 1.0 - smoothstep(0.12, 0.5, pixel);
    float soft = clamp(pixel, 0.02, 0.3);
    float post = min(min(metres.x, unit.x - metres.x), abs(metres.x - unit.x * 0.5) + (hash(id + seed) < 0.75 ? 9.0 : 0.0));
    float beam = min(post, min(metres.y, unit.y - metres.y));
    // A slanting brace in some fields.
    if (hash(id + seed * 1.7) < 0.4) beam = min(beam, abs(metres.x - metres.y * unit.x / unit.y) * 0.8);
    float wood = mix(0.22, 1.0 - smoothstep(0.1, 0.1 + soft, beam), near) * step(0.0, count.y);
    float window = opening(cell - vec2(0.0, 0.2), 0.36, 0.5, false, clamp(pixel / unit.x, 0.02, 0.4)) * step(0.2, cell.y) * step(0.3, hash(id + seed + 5.0)) * step(0.0, count.y);
    surface = mix(surface, vec3(0.36, 0.27, 0.19), wood * 0.8);
    dark = mix(0.10, window, 1.0 - smoothstep(0.15, 0.6, pixel / unit.x)) * 0.62;
    surface *= 0.9 + 0.14 * noise(at.xy / 3.0 + at.z / 2.0);
  } else if (made.x == ${MATERIAL.lattice}) {
    vec2 cell = fract(pattern / unit);
    float bar = min(min(abs(cell.x - cell.y), abs(cell.x + cell.y - 1.0)) * 0.71, min(min(cell.x, 1.0 - cell.x), min(cell.y, 1.0 - cell.y)));
    // Seen from far away the bars are thinner than a pixel, and it is drawn whole.
    if (bar > 0.085 && pixel < unit.x * 0.3) discard;
    surface *= 0.9 + 0.14 * noise(at.xy / 3.0 + at.z / 4.0);
  } else if (made.x == ${MATERIAL.bays}) {
    vec2 count = pattern / unit;
    vec2 cell = fract(count), id = floor(count);
    float sharp = 1.0 - smoothstep(0.15, 0.55, pixel / unit.x);
    float soft = clamp(pixel / unit.x, 0.02, 0.4);
    float up = step(1.0, count.y);
    // Screens of turned wood in some bays of the upper floors, and small windows high in the others.
    bool screen = hash(id + seed) < 0.5;
    vec2 half_ = screen ? vec2(0.34, 0.33) : vec2(0.13, 0.15);
    float box = smoothstep(half_.x + soft, half_.x - soft, abs(cell.x - 0.5)) * smoothstep(half_.y + soft, half_.y - soft, abs(cell.y - 0.55)) * up;
    float grid = mix(0.5, step(0.5, fract(pattern.x / 0.16)) * 0.5 + step(0.5, fract(pattern.y / 0.16)) * 0.5, 1.0 - smoothstep(0.03, 0.09, pixel));
    float door = opening(cell, 0.42, 0.62, true, soft) * step(0.0, count.y) * (1.0 - up) * step(hash(id + seed + 3.0), 0.4);
    surface *= 0.9 + 0.16 * noise(at.xy / 5.0 + at.z / 4.0);
    // The ground floor is of stone, paler than the plaster over it.
    surface = mix(surface, surface * vec3(1.06, 1.05, 1.02), 1.0 - up);
    if (screen) surface = mix(surface, vec3(0.36, 0.25, 0.16) * (0.8 + 0.4 * grid), mix(0.45 * up, box, sharp));
    dark = mix(0.05, max(screen ? 0.0 : box, door), sharp) * 0.6;
  } else if (made.x == ${MATERIAL.striped}) {
    float near = 1.0 - smoothstep(0.2, 0.8, pixel);
    float course = step(0.5, fract(pattern.y / 1.5));
    surface = mix(surface, vec3(0.70, 0.46, 0.35), mix(0.5, course, near) * 0.62);
    surface *= 0.92 + 0.12 * noise(at.xy / 2.4 + at.z);
    vec2 cell = fract(pattern / unit);
    dark = mix(0.1, opening(cell - vec2(0.0, 0.3), 0.26, 0.36, true, clamp(pixel / unit.x, 0.02, 0.4)) * step(0.3, cell.y) * step(0.0, pattern.y), 1.0 - smoothstep(0.15, 0.5, pixel / unit.x)) * 0.66;
  } else if (made.x == ${MATERIAL.infill}) {
    vec2 count = pattern / unit;
    vec2 cell = fract(count), id = floor(count);
    float sharp = 1.0 - smoothstep(0.12, 0.45, pixel / min(unit.x, unit.y));
    float soft = clamp(pixel / unit.x, 0.02, 0.3);
    float frame = max(smoothstep(0.055 + soft, 0.055, min(cell.x, 1.0 - cell.x)), smoothstep(0.08 + soft, 0.08, min(cell.y, 1.0 - cell.y))) * step(0.0, count.y);
    surface *= 0.86 + 0.24 * mix(0.5, noise(vec2(pattern.x / 0.5, pattern.y / 0.22)), 1.0 - smoothstep(0.1, 0.5, pixel));
    surface = mix(surface, vec3(0.62, 0.59, 0.54), mix(0.22, frame, sharp) * 0.85);
    float window = smoothstep(0.17 + soft, 0.17 - soft, abs(cell.x - 0.5)) * smoothstep(0.2 + soft, 0.2 - soft, abs(cell.y - 0.54)) * step(hash(id + seed), 0.62) * step(0.0, count.y);
    dark = mix(0.09, window, sharp) * 0.66;
  } else if (made.x == ${MATERIAL.carved}) {
    float zig = abs(fract(pattern.x / unit.x) - 0.5) * unit.x;
    float line = abs(fract((pattern.y + zig * 1.4) / unit.x) - 0.5) * 2.0;
    float near = 1.0 - smoothstep(0.15, 0.6, pixel);
    surface *= (0.90 + 0.14 * noise(at.xy / 2.7 + at.z / 2.1)) * (1.0 - 0.28 * mix(0.35, smoothstep(0.62, 0.8, line), near));
  } else if (made.x == ${MATERIAL.recessed}) {
    vec2 count = pattern / unit;
    vec2 cell = fract(count);
    float soft = clamp(pixel / unit.x, 0.02, 0.4);
    float sharp = 1.0 - smoothstep(0.15, 0.5, pixel / unit.x);
    float row = floor(pattern.y / 0.75);
    vec2 block = vec2(fract(pattern.x / 1.6 + row * 0.5), fract(pattern.y / 0.75));
    float joint = max(step(block.x, 0.04), step(block.y, 0.08)) * (1.0 - smoothstep(0.08, 0.3, pixel));
    surface *= (0.9 + 0.16 * noise(at.xy / 2.0 + at.z * 1.3)) * (1.0 - 0.2 * joint);
    float niche = smoothstep(0.27 + soft, 0.27, abs(cell.x - 0.5)) * step(0.12, cell.y) * step(cell.y, 0.93) * step(0.0, count.y) * step(count.y, 1.0);
    surface *= 1.0 - 0.13 * niche * sharp;
    float lower = smoothstep(0.15 + soft, 0.15, abs(cell.x - 0.5)) * step(0.18, cell.y) * step(cell.y, 0.42);
    float upper = opening(cell - vec2(0.0, 0.58), 0.22, 0.18, true, soft) * step(0.58, cell.y);
    dark = mix(0.07, max(lower, upper) * step(0.0, count.y) * step(count.y, 1.0), sharp) * 0.62;
  } else if (made.x == ${MATERIAL.seats}) {
    float row = smoothstep(0.25, 0.45, abs(fract(at.z / 0.9) - 0.5));
    surface *= 0.82 + 0.22 * mix(0.5, row, 1.0 - smoothstep(0.3, 1.2, pixel)) + 0.10 * (noise(at.xy / 4.0) - 0.5) - 0.10 * smoothstep(0.72, 0.78, fract(at.z / 11.0));
  } else if (made.x == ${MATERIAL.sand}) {
    surface *= 0.92 + 0.14 * clouds(at.xy / 5.0);
  } else if (made.x == ${MATERIAL.water}) {
    shine = 0.5;
  } else {
    surface *= 0.93 + 0.12 * noise(at.xy / 2.7 + at.z / 2.1);
  }
  vec3 result = lighted(surface, normal, at);
  result = mix(result, vec3(0.13, 0.11, 0.10), dark);
  if (shine > 0.0) result = mix(result, hazeColour, shine * (0.25 + 0.75 * pow(1.0 - max(dot(toEye, normal), 0.0), 3.0)));
  result = mix(result, vec3(1.0, 0.82, 0.45), glow * 0.35);
  colour = vec4(hazed(result, away), 1.0);
}`;

/**
 * A tree: a trunk and a crown, round, flat as of the stone pine, tall as of the cypress, a cone as of the spruce, high
 * and ragged on a bare trunk as of the Scots pine, or light on a white trunk as of the birch. The tiles store a boulder
 * of granite as a tree too. Kinds are the numbers of TREE_KINDS.
 */
const TREE_SHAPE = `
out vec3 at;
out vec3 from;
out vec3 facing;
out vec3 tint;
/** The corner of a tree \`size\` metres high at \`middle\`. \`seed\` turns and shades it, and \`wider\` widens its crown. */
void tree(int kind, vec2 middle, float size, vec2 seed, vec4 corner, float wider) {
  bool crown = corner.w > 0.5;
  // Width and height of the crown, and where its middle is, per metre of the tree.
  vec3 shape = kind == ${TREE.palm} ? vec3(0.23, 0.12, 0.88) : kind == ${TREE.pine} ? vec3(0.42, 0.14, 0.84) : kind == ${TREE.cypress} ? vec3(0.10, 0.46, 0.52) : kind == ${TREE.olive} ? vec3(0.45, 0.36, 0.5)
    : kind == ${TREE.spruce} ? vec3(0.30, 0.43, 0.30) : kind == ${TREE.scots} ? vec3(0.19, 0.17, 0.78) : kind == ${TREE.birch} ? vec3(0.19, 0.27, 0.62) : kind == ${TREE.boulder} ? vec3(0.62, 0.44, 0.34) : vec3(0.34, 0.34, 0.64);
  shape.x *= wider;
  float trunk = kind == ${TREE.birch} ? 0.016 : kind == ${TREE.scots} ? 0.022 : 0.025;
  vec3 off = crown ? vec3(corner.xy * shape.x, shape.z + corner.z * shape.y) : vec3(corner.xy * trunk, (corner.z * 0.5 + 0.5) * shape.z);
  // The ball's corners lie on rings at -1, -0.5, 0.5 and 1 of its height. A spruce's are a cone from a wide foot low on
  // the trunk to its tip, a little hollow between.
  float ring = length(corner.xy);
  vec2 toward = ring > 0.01 ? corner.xy / ring : vec2(0.0);
  if (crown && kind == ${TREE.spruce}) {
    off = vec3(toward * shape.x * (corner.z < -0.75 ? 0.0 : corner.z < 0.0 ? 1.0 : corner.z < 0.75 ? 0.45 : 0.0),
      corner.z < -0.75 ? 0.10 : corner.z < 0.0 ? 0.14 : corner.z < 0.75 ? 0.55 : 1.0);
  }
  // The crowns of pines and birches are uneven: each corner lies nearer or further out by chance.
  if (crown && (kind == ${TREE.scots} || kind == ${TREE.birch})) {
    float bump = hash(fract(seed * 0.0137) * 97.0 + floor(corner.xy * 3.0 + 0.5) + vec2(floor(corner.z * 2.0 + 0.25) * 7.31, 0.0));
    off.xy *= kind == ${TREE.scots} ? 0.7 + 0.6 * bump : 0.82 + 0.36 * bump;
    off.z += (bump - 0.5) * shape.y * 0.5;
    if (kind == ${TREE.scots}) off.xy += (vec2(hash(seed), hash(seed + 3.0)) - 0.5) * 0.08 * wider;
  }
  // A boulder is an uneven ball, longer one way than the other, with its foot in the ground.
  if (crown && kind == ${TREE.boulder}) {
    float bump = hash(fract(seed * 0.0137) * 97.0 + floor(corner.xy * 3.0 + 0.5) + vec2(floor(corner.z * 2.0 + 0.25) * 7.31, 0.0));
    off.xy *= vec2(1.2, 0.8) * (0.66 + 0.6 * bump);
    off.z += (bump - 0.5) * 0.3;
  }
  float turn = fract(seed.x * 0.137 + seed.y * 0.071) * 6.283;
  off.xy = mat2(cos(turn), sin(turn), -sin(turn), cos(turn)) * off.xy;
  at = vec3(middle, groundAt(middle) - 0.3) + off * size;
  from = placed(at);
  gl_Position = clip(from);
  facing = crown ? normalize(vec3(off.xy / shape.x, corner.z / shape.y * 0.35 + 0.25)) : vec3(0.0, 0.0, 1.0);
  if (crown && kind == ${TREE.spruce}) facing = normalize(vec3(mat2(cos(turn), sin(turn), -sin(turn), cos(turn)) * toward, 0.6));
  float tone = fract(seed.x * 0.31 + seed.y * 0.17);
  vec3 leaf = kind == ${TREE.palm} ? vec3(0.34, 0.42, 0.20) : kind == ${TREE.pine} ? vec3(0.27, 0.37, 0.18) : kind == ${TREE.cypress} ? vec3(0.18, 0.27, 0.15) : kind == ${TREE.olive} ? vec3(0.45, 0.50, 0.36)
    : kind == ${TREE.spruce} ? vec3(0.12, 0.21, 0.14) : kind == ${TREE.scots} ? vec3(0.23, 0.33, 0.19) : kind == ${TREE.birch} ? vec3(0.40, 0.50, 0.22) : kind == ${TREE.boulder} ? vec3(0.56, 0.51, 0.45) : vec3(0.29, 0.38, 0.17);
  // Bark: brown, white on a birch, and orange high on a Scots pine.
  vec3 bark = kind == ${TREE.birch} ? vec3(0.80, 0.79, 0.74) : kind == ${TREE.scots} ? mix(vec3(0.36, 0.28, 0.21), vec3(0.62, 0.40, 0.24), corner.z * 0.5 + 0.5) : kind == ${TREE.boulder} ? vec3(0.52, 0.45, 0.38) : vec3(0.36, 0.28, 0.21);
  tint = crown ? leaf * (0.85 + 0.35 * tone) * (0.82 + 0.25 * corner.z) : bark;
}
`;

/** A tree that a tile stores on its own. */
export const TREE_VERTEX = `${HEADER}${SEEN}${GROUND}${NOISE}${TREE_SHAPE}
uniform vec2 tile;
layout(location = 0) in vec4 corner;
layout(location = 1) in vec4 spot;
layout(location = 2) in vec2 years;
void main() {
  if (!there(years)) { gl_Position = NOWHERE; return; }
  tree(int(spot.w + 0.5), tile + spot.xy * 0.1, spot.z * 0.1, spot.xy, corner, 1.0);
}`;

/**
 * A tree of a stand of 16 in a closed wood (atlas/derivations/city/trees.py, Woods). Each stand is drawn 16 times the
 * corners of a tree, once for each tree. Beyond \`thin.x\` metres from the camera only the first four of them stand,
 * beyond \`thin.y\` only the first, and their crowns grow wider so that the wood stays as dark.
 */
export const STAND_VERTEX = `${HEADER}${SEEN}${GROUND}${NOISE}${TREE_SHAPE}
uniform vec2 tile;
// The camera, in the city's metres, also while the sun's depths are drawn.
uniform vec3 viewer;
uniform vec2 thin;
// The height of the tile's lowest ground, which stands in for the ground of each stand in its distance.
uniform float low;
// Corners of one tree.
uniform int corners;
layout(location = 0) in vec4 corner;
// Middle, height and kinds.
layout(location = 1) in vec4 spot;
// Which trees stand, side, and years.
layout(location = 2) in vec4 stand;
void main() {
  int i = gl_VertexID / corners;
  if (!there(stand.zw) || ((int(stand.x) & 0xFFFF) >> i & 1) == 0) { gl_Position = NOWHERE; return; }
  vec2 centre = tile + spot.xy * 0.1;
  float away = distance(vec3(centre, low), viewer);
  float fewer = smoothstep(thin.x * 0.7, thin.x, away);
  float fewest = smoothstep(thin.y * 0.7, thin.y, away);
  float shown = i >= 4 ? 1.0 - fewer : i >= 1 ? 1.0 - fewest : 1.0;
  if (shown <= 0.0) { gl_Position = NOWHERE; return; }
  // Its place in a grid of four by four, moved by up to a third of the space between trees. trees.py has the same order.
  vec2 grid = vec2(float(((i & 1) << 1) | ((i >> 2) & 1)), float((((i >> 1) & 1) << 1) | ((i >> 3) & 1))) - 1.5;
  vec2 seed = spot.xy + vec2(float(i) * 7.0, float(i) * 3.0);
  vec2 middle = centre + (grid + (vec2(hash(seed), hash(seed + 11.0)) - 0.5) * 0.66) * stand.y * 0.025;
  int kinds = int(spot.w + 0.5);
  int kind = hash(seed + 5.0) < float(kinds >> 6) / 8.0 ? (kinds >> 3) & 7 : kinds & 7;
  float size = spot.z * 0.1 * (0.68 + 0.32 * hash(seed + 9.0)) * mix(0.3, 1.0, shown) * (1.0 + 0.1 * fewer + 0.15 * fewest);
  tree(kind, middle, size, seed, corner, (1.0 + 0.8 * fewer) * (1.0 + 0.9 * fewest));
}`;

export const TREE_FRAGMENT = `${HEADER}${GROUND}${LIGHT}
in vec3 at;
in vec3 from;
in vec3 facing;
in vec3 tint;
out vec4 colour;
void main() {
  // Without their leaves.
  vec3 bare = mix(tint, vec3(0.36, 0.32, 0.27), frozen * 0.75);
  colour = vec4(hazed(lighted(bare, normalize(facing), at), length(from)), 1.0);
}`;

/** For the shadows only the depth counts. */
export const DEPTH_FRAGMENT = `${HEADER}
out vec4 colour;
void main() { colour = vec4(1.0); }`;

/** The finished picture of the city over the map, faded in while the camera comes down. */
export const OVER_FRAGMENT = `${HEADER}
uniform sampler2D picture;
// The canvas, which can have more pixels than the picture.
uniform vec2 viewport;
uniform float strength;
out vec4 colour;
void main() { colour = texture(picture, gl_FragCoord.xy / viewport) * strength; }`;

/** The air: haze over the map under the city, and the sky above the horizon. */
export const AIR_FRAGMENT = `${HEADER}
uniform mat3 look;
uniform vec2 scale;
uniform vec2 viewport;
uniform vec3 hazeColour;
uniform float haze;
// The height of the eye over the ground in metres.
uniform float eyeHeight;
uniform float strength;
out vec4 colour;
void main() {
  vec3 ray = normalize(look * vec3((gl_FragCoord.xy / viewport * 2.0 - 1.0) / scale, -1.0));
  // The distance to a round Earth, or none where the ray passes over it.
  const float R = 6371008.8;
  float b = ray.z * (R + eyeHeight);
  float inside = b * b - eyeHeight * (2.0 * R + eyeHeight);
  bool sky = inside < 0.0 || b > 0.0;
  if (sky) {
    vec3 high = mix(hazeColour, vec3(0.36, 0.56, 0.80), smoothstep(0.0, 0.5, ray.z));
    colour = vec4(high * strength, strength);
    return;
  }
  float away = -b - sqrt(inside);
  float cover = (1.0 - exp(-away * haze)) * strength;
  colour = vec4(hazeColour * cover, cover);
}`;
