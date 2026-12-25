import { PROJECT, SEGMENT } from './regionShaders';
import { LOOKS } from '../roads/roads';
import { HEADER } from './shaders';

/** One piece of a road per instance, if it shows in the year. */
export const ROAD_VERTEX = `${HEADER}${PROJECT}${SEGMENT}
layout(location = 0) in vec2 aLonLat;
layout(location = 1) in vec2 bLonLat;
// Radians from the start of the road to both ends.
layout(location = 2) in vec2 distances;
// Its look, and the first and last year it shows (roads/roads.ts).
layout(location = 3) in vec3 facts;
uniform float year;
// Of main and of secondary roads: their width in pixels and how strongly they show.
uniform vec2 widths;
uniform vec2 strengths;
// How strongly main roads show that are not of the first rank.
uniform float lesser;
// The trade route that matters, counted from 1, or -1 where none matters more than the others.
uniform float focus;
// The width of the edge around a road, in pixels.
uniform float edge;
out vec4 ends;
out float along;
out float width;
out float strength;
out float dashed;
void main() {
  gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
  float route = floor(facts.x / ${LOOKS}.0);
  float look = facts.x - route * ${LOOKS}.0;
  bool secondary = mod(look, 2.0) > 0.5;
  strength = (secondary ? strengths.y : look > 1.5 ? strengths.x * lesser : strengths.x) * (focus < 0.0 || route == focus ? 1.0 : 0.3);
  if (year < facts.y || year > facts.z || strength <= 0.0) return;
  // Certain roads are wider than conjectured ones, and hypothetical ones are dashed.
  width = (secondary ? widths.y : widths.x) * (look < 1.5 ? 1.35 : 1.0);
  dashed = look > 3.5 ? 1.0 : 0.0;
  vec2 from, to, parts;
  if (!segment(aLonLat, bLonLat, from, to, parts)) return;
  ends = vec4(from, to);
  vec2 way = to - from;
  float len = length(way);
  way = len > 1e-4 ? way / len : vec2(1.0, 0.0);
  bool first = (gl_VertexID & 1) == 0;
  // Half the line, its edge, and a pixel for smoothing.
  float reach = width * 0.5 + edge + 1.0;
  vec2 corner = first ? from - way * reach : to + way * reach;
  corner += vec2(-way.y, way.x) * ((gl_VertexID & 2) == 0 ? -reach : reach);
  along = first ? mix(distances.x, distances.y, parts.x) : mix(distances.x, distances.y, parts.y);
  gl_Position = vec4(corner / (viewport * 0.5), 0.0, 1.0);
}`;

/** How much of the pixel the road covers in red, and the road with its edge in green. The largest share wins where pieces meet. */
export const ROAD_FRAGMENT = `${HEADER}
uniform vec2 viewport;
uniform float edge;
// Pixels per radian, and the length of a dash and of the gap after it in pixels.
uniform float scale;
uniform vec2 pattern;
in vec4 ends;
in float along;
in float width;
in float strength;
in float dashed;
out vec4 share;
void main() {
  vec2 at = gl_FragCoord.xy - viewport * 0.5 - ends.xy;
  vec2 way = ends.zw - ends.xy;
  float part = clamp(dot(at, way) / max(dot(way, way), 1e-8), 0.0, 1.0);
  float away = length(at - way * part);
  // A line thinner than a pixel is as faint as it is thin.
  float thin = min(width, 1.0);
  float inside = clamp(max(width, 1.0) * 0.5 + 0.5 - away, 0.0, 1.0) * thin;
  float around = clamp(max(width, 1.0) * 0.5 + edge + 0.5 - away, 0.0, 1.0) * thin;
  float drawn = strength;
  if (dashed > 0.5) {
    float into = mod(along * scale, pattern.x + pattern.y);
    drawn *= clamp(min(into, pattern.x - into) + 0.5, 0.0, 1.0);
  }
  if (around * drawn == 0.0) discard;
  share = vec4(inside, around, 0.0, 1.0) * drawn;
}`;

export const ROAD_OVERLAY_FRAGMENT = `${HEADER}
uniform sampler2D drawn;
uniform vec4 ink;
uniform vec4 edgeInk;
out vec4 colour;
void main() {
  vec2 share = texelFetch(drawn, ivec2(gl_FragCoord.xy), 0).rg;
  if (share.g == 0.0) discard;
  vec2 alpha = share * vec2(ink.a, edgeInk.a);
  colour = vec4(edgeInk.rgb * alpha.y, alpha.y) * (1.0 - alpha.x) + vec4(ink.rgb * alpha.x, alpha.x);
}`;
