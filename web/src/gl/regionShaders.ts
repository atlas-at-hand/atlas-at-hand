// Shaders for areas and lines, which are drawn as triangles instead of per pixel.
// Their vertices use the same two projections as shaders.ts and view.ts.

import { HEADER, PLACE, SHADE, SURFACE } from './shaders';

const PROJECT = `
uniform bool flatMap;
uniform vec2 viewport;
uniform float focal;
uniform float height;
uniform vec2 centre;
uniform mat3 axes;
// The flat map repeats past 180 degrees, so it is drawn twice, a whole turn apart.
uniform float turn;

/** From the camera: right and up, and how far in front. On the flat map everything is at the camera's height. */
vec3 seen(vec3 at, vec2 lonLat) {
  if (flatMap) return vec3(lonLat.x - centre.x + turn, lonLat.y - centre.y, height);
  vec3 local = at * axes;
  return vec3(local.xy, 1.0 + height - local.z);
}

/** Above zero on the near side of the globe. */
float nearSide(vec3 at) { return flatMap ? 1.0 : dot(at, axes[2]) * (1.0 + height) - 1.0; }
`;

/** Tables for the date, with one entry per shape in rows of 256. */
const TABLES = `
ivec2 entry(uint shape) { return ivec2(int(shape & 255u), int(shape >> 8u)); }
`;

export const AREA_VERTEX = `${HEADER}${PROJECT}${TABLES}
layout(location = 0) in vec3 at;
layout(location = 1) in vec2 lonLat;
layout(location = 2) in uint shape;
// Premultiplied colours: the rows before the change, then as many after it.
uniform sampler2D colours;
uniform float fade;
flat out vec4 tint;
out float near;
void main() {
  ivec2 from = entry(shape);
  ivec2 to = from + ivec2(0, textureSize(colours, 0).y / 2);
  tint = mix(texelFetch(colours, from, 0), texelFetch(colours, to, 0), fade);
  near = nearSide(at);
  vec3 eye = seen(at, lonLat);
  gl_Position = tint.a == 0.0 ? vec4(2.0, 2.0, 2.0, 1.0) : vec4(eye.xy * focal / (viewport * 0.5), 0.0, eye.z);
}`;

export const AREA_FRAGMENT = `${HEADER}
flat in vec4 tint;
in float near;
out vec4 colour;
void main() {
  if (near < 0.0) discard;
  colour = tint;
}`;

/** Lay the areas over the map. With terrain on they show its relief. */
export const AREA_OVERLAY_FRAGMENT = `${HEADER}${PLACE}${SURFACE}${SHADE}
uniform sampler2D drawn;
uniform bool shaded;
out vec4 colour;
void main() {
  vec4 area = texelFetch(drawn, ivec2(gl_FragCoord.xy), 0);
  Place p = place();
  if (area.a * p.cover == 0.0) discard;
  colour = vec4(area.rgb * (shaded ? shade(p) : 1.0), area.a) * p.cover;
}`;

/** The ends of a segment in pixels from the middle of the view, cut where the globe turns away. */
const SEGMENT = `
bool segment(vec3 a, vec2 aLonLat, vec3 b, vec2 bLonLat, out vec2 from, out vec2 to, out vec2 parts) {
  float aNear = nearSide(a), bNear = nearSide(b);
  parts = vec2(0.0, 1.0);
  if (aNear < 0.0 && bNear < 0.0) return false;
  if (aNear < 0.0) parts.x = aNear / (aNear - bNear);
  if (bNear < 0.0) parts.y = aNear / (aNear - bNear);
  vec3 one = seen(mix(a, b, parts.x), mix(aLonLat, bLonLat, parts.x));
  vec3 two = seen(mix(a, b, parts.y), mix(aLonLat, bLonLat, parts.y));
  from = one.xy * focal / one.z;
  to = two.xy * focal / two.z;
  return true;
}
`;

/**
 * One segment per instance. It shows when the date's table gives the two sides
 * different values: two owners, an owner and none, or a river that is there.
 */
export const LINE_VERTEX = `${HEADER}${PROJECT}${TABLES}${SEGMENT}
layout(location = 0) in vec3 a;
layout(location = 1) in vec2 aLonLat;
layout(location = 2) in vec3 b;
layout(location = 3) in vec2 bLonLat;
layout(location = 4) in uvec2 sides;
uniform highp isampler2D holders;
uniform float lineWidth;
flat out vec4 ends;
void main() {
  gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
  if (texelFetch(holders, entry(sides.x), 0).r == texelFetch(holders, entry(sides.y), 0).r) return;
  vec2 from, to, parts;
  if (!segment(a, aLonLat, b, bLonLat, from, to, parts)) return;
  ends = vec4(from, to);
  vec2 along = to - from;
  float len = length(along);
  along = len > 1e-4 ? along / len : vec2(1.0, 0.0);
  float reach = lineWidth * 0.5 + 1.0;
  bool first = (gl_VertexID & 1) == 0;
  vec2 corner = first ? from - along * reach : to + along * reach;
  corner += vec2(-along.y, along.x) * ((gl_VertexID & 2) == 0 ? -reach : reach);
  gl_Position = vec4(corner / (viewport * 0.5), 0.0, 1.0);
}`;

/**
 * The share of the pixel within the line, with round ends. The largest share wins
 * where segments meet, so joins are round and no darker than the line.
 */
export const LINE_FRAGMENT = `${HEADER}
uniform vec2 viewport;
uniform float lineWidth;
flat in vec4 ends;
out vec4 share;
void main() {
  vec2 at = gl_FragCoord.xy - viewport * 0.5 - ends.xy;
  vec2 along = ends.zw - ends.xy;
  float part = clamp(dot(at, along) / max(dot(along, along), 1e-8), 0.0, 1.0);
  share = vec4(clamp(lineWidth * 0.5 + 0.5 - length(at - along * part), 0.0, 1.0));
}`;

/** Colour the groups of lines, one per channel, the first at the bottom. */
export const LINE_OVERLAY_FRAGMENT = `${HEADER}${PLACE}
uniform sampler2D drawn;
uniform vec4 inks[4];
out vec4 colour;
void main() {
  vec4 share = texelFetch(drawn, ivec2(gl_FragCoord.xy), 0);
  if (share == vec4(0.0)) discard;
  colour = vec4(0.0);
  for (int i = 0; i < 4; i++) {
    float alpha = share[i] * inks[i].a;
    colour = vec4(inks[i].rgb * alpha, alpha) + colour * (1.0 - alpha);
  }
  colour *= place().cover;
}`;

/** Dashes that change between the inks of the two sides, so they read as something other than a border. */
export const DASH_VERTEX = `${HEADER}${PROJECT}${SEGMENT}
layout(location = 0) in vec3 a;
layout(location = 1) in vec2 aLonLat;
layout(location = 2) in vec3 b;
layout(location = 3) in vec2 bLonLat;
// Radians from the start of the line to both ends.
layout(location = 4) in vec2 distances;
layout(location = 5) in vec3 firstInk;
layout(location = 6) in vec3 secondInk;
uniform float lineWidth;
flat out vec3 one;
flat out vec3 two;
out float along;
out float across;
void main() {
  gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
  one = firstInk;
  two = secondInk;
  vec2 from, to, parts;
  if (!segment(a, aLonLat, b, bLonLat, from, to, parts)) return;
  bool first = (gl_VertexID & 1) == 0;
  float side = (gl_VertexID & 2) == 0 ? -1.0 : 1.0;
  vec2 direction = to - from;
  if (dot(direction, direction) < 1e-8) return;
  direction = normalize(direction);
  across = side * (lineWidth * 0.5 + 1.0);
  along = mix(distances.x, distances.y, first ? parts.x : parts.y);
  gl_Position = vec4(((first ? from : to) + vec2(-direction.y, direction.x) * across) / (viewport * 0.5), 0.0, 1.0);
}`;

export const DASH_FRAGMENT = `${HEADER}
uniform float lineWidth;
// Pixels per radian, and the length of a dash and of a gap in pixels.
uniform float scale;
uniform vec2 pattern;
flat in vec3 one;
flat in vec3 two;
in float along;
in float across;
out vec4 colour;
void main() {
  float period = pattern.x + pattern.y;
  float at = mod(along * scale, 2.0 * period);
  bool second = at >= period;
  float into = second ? at - period : at;
  float dash = clamp(min(into, pattern.x - into) + 0.5, 0.0, 1.0);
  float share = dash * clamp(lineWidth * 0.5 + 0.5 - abs(across), 0.0, 1.0);
  if (share == 0.0) discard;
  colour = vec4(second ? two : one, 1.0) * share;
}`;
