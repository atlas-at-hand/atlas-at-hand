// Shaders for areas and lines, which are drawn as triangles instead of per pixel.
// Their vertices use the same two projections as shaders.ts and view.ts.

import { GROUND, HEADER, PLACE, SATELLITE, SHADE, SURFACE } from './shaders';

export const PROJECT = `
uniform bool flatMap;
uniform vec2 viewport;
uniform float focal;
uniform float height;
uniform vec2 centre;
uniform mat3 axes;
uniform mat3 look;
// The flat map repeats past 180 degrees, so it is drawn twice, a whole turn apart.
uniform float turn;

/** The point on the unit sphere at a longitude and latitude in radians, as unit() in topology.ts. */
vec3 sphere(vec2 lonLat) {
  float across = cos(lonLat.y);
  return vec3(across * cos(lonLat.x), across * sin(lonLat.x), sin(lonLat.y));
}

/** From the camera: right and up, and how far in front. On the flat map everything is at the camera's height. */
vec3 seen(vec3 at, vec2 lonLat) {
  if (flatMap) return vec3(lonLat.x - centre.x + turn, lonLat.y - centre.y, height);
  vec3 from = (at * axes - vec3(0.0, 0.0, 1.0) - look[2] * height) * look;
  return vec3(from.xy, -from.z);
}

/** Above zero on the near side of the globe. */
float nearSide(vec3 at) { return flatMap ? 1.0 : dot(at, axes[2]) + dot(at * axes, look[2]) * height - 1.0; }
`;

/** Tables for the date, with one entry per shape in rows of 256. */
const TABLES = `
ivec2 entry(uint shape) { return ivec2(int(shape & 255u), int(shape >> 8u)); }
`;

export const AREA_VERTEX = `${HEADER}${PROJECT}${TABLES}
layout(location = 0) in vec2 lonLat;
layout(location = 1) in uint shape;
// Premultiplied colours: the rows before the change, then as many after it.
uniform sampler2D colours;
uniform float fade;
out vec4 tint;
out float near;
void main() {
  ivec2 from = entry(shape);
  ivec2 to = from + ivec2(0, textureSize(colours, 0).y / 2);
  tint = mix(texelFetch(colours, from, 0), texelFetch(colours, to, 0), fade);
  vec3 at = sphere(lonLat);
  near = nearSide(at);
  vec3 eye = seen(at, lonLat);
  gl_Position = tint.a == 0.0 ? vec4(2.0, 2.0, 2.0, 1.0) : vec4(eye.xy * focal / (viewport * 0.5), 0.0, eye.z);
}`;

export const AREA_FRAGMENT = `${HEADER}
in vec4 tint;
in float near;
uniform float strength;
out vec4 colour;
void main() {
  if (near < 0.0) discard;
  colour = tint * strength;
}`;

/** Lay the areas over the map. With terrain on they show its relief. */
export const AREA_OVERLAY_FRAGMENT = `${HEADER}${PLACE}${SURFACE}${SHADE}${GROUND}${SATELLITE}
uniform sampler2D drawn;
uniform bool shaded;
// Below this there is no state, only a trace of a mark or of a smoothed edge.
const float FAINT = 0.05;
// Over the landscape, states end at its own coast and leave its ice bare, which would look like land in their colours.
uniform bool natural;
uniform vec3 lakeInk;
// Lakes do not reach on to the land around them.
bool held(vec4 area) { return area.a >= FAINT && distance(area.rgb, lakeInk * area.a) > 0.02; }
// Land of today that no state holds (BARE in regions/tables.ts). Nothing shows there, and no state reaches past it.
bool bare(vec4 area) { return area.r > area.a + 0.002; }
out vec4 colour;
void main() {
  vec4 area = texelFetch(drawn, ivec2(gl_FragCoord.xy), 0);
  bool none = bare(area);
  Place p = place();
  // States are drawn within the coasts and lakes of today. Where the shores of the date have land beyond those, they reach on to it.
  bool within = natural && !none && shoreAt(p.uv, p.dx, p.dy).y > 0.5;
  ivec2 edge = textureSize(drawn, 0) - 1;
  if (within && area.a < FAINT) {
    float reach = 2.5 / max(length(p.dy) * 20015.0, 1e-6);
    int until = 144;
    for (int i = 0; i < until; i++) {
      int ring = i / 12 + 1;
      float angle = (float(i - (ring - 1) * 12) + 0.5 * float(ring - ring / 2 * 2)) * 0.5235988;
      vec2 way = vec2(cos(angle), sin(angle));
      vec4 found = texelFetch(drawn, clamp(ivec2(gl_FragCoord.xy + way * float(ring) * reach), ivec2(0), edge), 0);
      if (bare(found)) break;
      if (!held(found)) continue;
      // Past the smoothed edge.
      vec4 past = texelFetch(drawn, clamp(ivec2(gl_FragCoord.xy + way * (float(ring) * reach + 3.0)), ivec2(0), edge), 0);
      bool whole = held(past) && past.a >= found.a;
      if (whole) found = past;
      if (found.a > area.a) area = found;
      if (whole) break;
      // A corner or narrow land, whose smoothed edge is paler than the state. Two more rings may find more of it.
      until = min(until, i + 24);
    }
  } else if (within && held(area)) {
    // The smoothed edge itself would show as a line where the state goes on beyond it.
    vec4 most = area;
    bool border = false;
    for (int i = 0; i < 4; i++) {
      vec4 beside = texelFetch(drawn, clamp(ivec2(gl_FragCoord.xy) + ivec2(i / 2 * 4 - 2, i % 2 * 4 - 2), ivec2(0), edge), 0);
      border = border || bare(beside);
      if (held(beside) && beside.a > most.a) most = beside;
    }
    if (!border) area = most;
  }
  if (natural) {
    area *= max(landAt(groundHeight(p)), dryAt(satellite(p.uv, p.dx, p.dy)) * (1.0 - shoreAt(p.uv, p.dx, p.dy).y));
    float ice = textureGrad(shares, p.uv, p.dx, p.dy).r;
    area *= 1.0 - clamp((ice - 0.5) / max(fwidth(ice), 1e-3) + 0.5, 0.0, 1.0);
  }
  if (none || area.a * p.cover == 0.0) discard;
  colour = vec4(area.rgb * (shaded ? shade(p) : 1.0), area.a) * p.cover;
}`;

/** The ends of a segment in pixels from the middle of the view, cut where the globe turns away. */
export const SEGMENT = `
bool segment(vec2 aLonLat, vec2 bLonLat, out vec2 from, out vec2 to, out vec2 parts) {
  vec3 a = sphere(aLonLat), b = sphere(bLonLat);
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
layout(location = 0) in vec2 aLonLat;
layout(location = 1) in vec2 bLonLat;
layout(location = 2) in uvec2 sides;
uniform highp isampler2D holders;
uniform float lineWidth;
out vec4 ends;
void main() {
  gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
  if (texelFetch(holders, entry(sides.x), 0).r == texelFetch(holders, entry(sides.y), 0).r) return;
  vec2 from, to, parts;
  if (!segment(aLonLat, bLonLat, from, to, parts)) return;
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
in vec4 ends;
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
layout(location = 0) in vec2 aLonLat;
layout(location = 1) in vec2 bLonLat;
// Radians from the start of the line to both ends.
layout(location = 2) in vec2 distances;
layout(location = 3) in vec3 firstInk;
layout(location = 4) in vec3 secondInk;
uniform float lineWidth;
out vec3 one;
out vec3 two;
// Pixels per radian here, which shrink towards the edge of the globe.
out float perRadian;
out float along;
out float across;
void main() {
  gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
  one = firstInk;
  two = secondInk;
  perRadian = 1.0;
  vec2 from, to, parts;
  if (!segment(aLonLat, bLonLat, from, to, parts)) return;
  bool first = (gl_VertexID & 1) == 0;
  float side = (gl_VertexID & 2) == 0 ? -1.0 : 1.0;
  vec2 direction = to - from;
  if (dot(direction, direction) < 1e-8) return;
  perRadian = length(direction) / max((distances.y - distances.x) * (parts.y - parts.x), 1e-8);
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
in vec3 one;
in vec3 two;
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

/**
 * One way of a Gaussian blur on a picture of the world. Cells narrow towards the
 * poles, so the blur across widens there to stay the same on the ground.
 */
export const BLUR_FRAGMENT = `${HEADER}
uniform sampler2D marks;
// Cells of the picture drawn, and the standard deviation in those cells at the equator.
uniform vec2 size;
uniform float spread;
uniform bool across;
out vec4 colour;
void main() {
  vec2 uv = gl_FragCoord.xy / size;
  float cells = across ? min(spread / max(sin(uv.y * PI), 0.02), size.x / 12.0) : spread;
  // Wide blurs take longer steps, three to a standard deviation.
  float stride = max(1.0, cells / 3.0);
  vec2 along = (across ? vec2(stride, 0.0) : vec2(0.0, stride)) / size;
  int reach = int(ceil(3.0 * cells / stride));
  vec4 sum = vec4(0.0);
  float total = 0.0;
  for (int i = -reach; i <= reach; i++) {
    float at = float(i) * stride / cells;
    float weight = exp(-0.5 * at * at);
    sum += weight * textureLod(marks, uv + float(i) * along, 0.0);
    total += weight;
  }
  colour = sum / total;
}`;

/**
 * Look the blurred marks up. With terrain on they stay on the date's land, since the
 * source's outlines run across bays and lakes. The overlay of the areas cuts them at
 * the edge of the Earth.
 */
export const MARK_FRAGMENT = `${HEADER}${PLACE}${SURFACE}
uniform sampler2D marks;
uniform sampler2D marksBefore;
uniform float fade;
uniform float opacity;
uniform bool landOnly;
out vec4 colour;
void main() {
  Place p = place();
  vec2 uv = p.uv;
  colour = mix(textureLod(marksBefore, uv, 0.0), textureLod(marks, uv, 0.0), fade) * opacity;
  if (landOnly) {
    float z = elevation(uv, p.dx, p.dy);
    colour *= clamp(z / max(fwidth(z), 1e-3) + 0.5, 0.0, 1.0);
  }
  if (colour.a == 0.0) discard;
}`;

/** Marshes and deltas are areas with a pattern in screen pixels, which hangs on a spot on the ground. */
export const MARSH_VERTEX = AREA_VERTEX
  .replace('uniform float fade;', 'uniform float fade;\nuniform vec3 anchorAt;\nuniform vec2 anchorLonLat;\nout vec2 origin;')
  .replace('near = nearSide(at);', 'near = nearSide(at);\n  vec3 anchor = seen(anchorAt, anchorLonLat);\n  origin = floor(anchor.xy * focal / anchor.z + viewport * 0.5);');

/** Tufts of reeds for a marsh, fine dots for a delta, as in World at War's marshTile. */
export const MARSH_FRAGMENT = `${HEADER}
in vec4 tint;
in vec2 origin;
in float near;
uniform float pixelRatio;
uniform bool delta;
out vec4 colour;

float toLine(vec2 at, vec2 a, vec2 b) {
  return length(at - a - (b - a) * clamp(dot(at - a, b - a) / dot(b - a, b - a), 0.0, 1.0));
}

/** A foot and three blades, around the middle of the foot. */
float tuft(vec2 at) {
  return min(min(toLine(at, vec2(-4.0, 0.0), vec2(4.0, 0.0)), toLine(at, vec2(-2.4, 0.5), vec2(-3.0, 3.0))),
    min(toLine(at, vec2(0.0, 0.5), vec2(0.0, 4.0)), toLine(at, vec2(2.4, 0.5), vec2(3.0, 3.0))));
}

void main() {
  if (near < 0.0) discard;
  vec2 size = delta ? vec2(8.0) : vec2(22.0, 16.0);
  // From the middle of one mark, with the other half a tile away both ways.
  vec2 at = mod((gl_FragCoord.xy - origin) / pixelRatio, size) - size * 0.5;
  vec2 other = mod(at, size) - size * 0.5;
  float away = delta ? min(length(at), length(other)) - 0.8 : min(tuft(at), tuft(other)) - 0.5;
  colour = tint * clamp(0.5 - away * pixelRatio, 0.0, 1.0);
  if (colour.a == 0.0) discard;
}`;

/** Chevrons to the right of a migration's way, so that a move back along the same way runs beside it. */
export const MOVE_FRAGMENT = `${HEADER}
// Steps between chevrons per radian, which follow the zoom in powers of two, and pixels per radian.
uniform float steps;
uniform float pixelRatio;
uniform vec3 edgeInk;
in float perRadian;
in vec3 one;
// Above a half in its first number for a migration that nobody wrote down, whose chevrons are hollow.
in vec3 two;
in float along;
in float across;
out vec4 colour;
void main() {
  float ahead = (fract(along * steps) - 0.5) / steps * perRadian / pixelRatio;
  // The tip lies at 1.8 ahead, the ends of the arms 1.2 behind and 3 to each side.
  vec2 at = vec2(ahead, abs(across / pixelRatio + 3.5));
  vec2 arm = vec2(-3.0, 3.0);
  at.x -= 1.8;
  float away = length(at - arm * clamp(dot(at, arm) / dot(arm, arm), 0.0, 1.0)) - 0.9;
  float share = 0.85 * clamp(0.5 - away * pixelRatio, 0.0, 1.0);
  // An edge, so that dark inks show on deep sea and light ones on sand.
  float edge = 0.6 * clamp(0.5 - (away - 0.9) * pixelRatio, 0.0, 1.0);
  if (edge == 0.0) discard;
  bool hollow = two.x > 0.5;
  if (hollow) edge *= 1.4;
  colour = vec4(hollow ? edgeInk : one, 1.0) * share + vec4(hollow ? one : edgeInk, 1.0) * edge * (1.0 - share);
}`;

/** Ground a war's step marks, drawn into one channel each. */
export const GROUND_VERTEX = `${HEADER}${PROJECT}
layout(location = 0) in vec2 lonLat;
out float near;
void main() {
  vec3 at = sphere(lonLat);
  near = nearSide(at);
  vec3 eye = seen(at, lonLat);
  gl_Position = vec4(eye.xy * focal / (viewport * 0.5), 0.0, eye.z);
}`;

export const GROUND_FRAGMENT = `${HEADER}
in float near;
out vec4 share;
void main() {
  if (near < 0.0) discard;
  share = vec4(1.0);
}`;

/** Fill the ground in the four channels with their patterns, the first at the bottom. */
export const PATTERN_FRAGMENT = `${HEADER}${PLACE}
uniform sampler2D drawn;
uniform vec4 inks[4];
// The way across the stripes, their width and their gap in pixels. A gap of 0 fills the ground.
uniform vec4 stripes[4];
uniform bool crossed[4];
uniform float pixelRatio;
// The patterns hang on a place on the ground, so they move with the map.
uniform vec2 origin;
uniform float appear;
out vec4 colour;

float stripe(vec2 at, vec2 way, float width, float gap) {
  float away = abs(mod(dot(at, way), gap) - gap * 0.5) - width * 0.5;
  return clamp(0.5 - away * pixelRatio, 0.0, 1.0);
}

void main() {
  vec4 share = texelFetch(drawn, ivec2(gl_FragCoord.xy), 0);
  if (share == vec4(0.0)) discard;
  vec2 at = (gl_FragCoord.xy - origin) / pixelRatio;
  colour = vec4(0.0);
  for (int i = 0; i < 4; i++) {
    vec4 s = stripes[i];
    float part = 1.0;
    if (s.w > 0.0) {
      part = stripe(at, s.xy, s.z, s.w);
      if (crossed[i]) part = max(part, stripe(at, vec2(-s.y, s.x), s.z, s.w));
    }
    float alpha = share[i] * inks[i].a * part * appear;
    colour = vec4(inks[i].rgb * alpha, alpha) + colour * (1.0 - alpha);
  }
  colour *= place().cover;
}`;

/** Lines with a width and dashes of their own, with round ends, so that corners are round. */
export const STROKE_VERTEX = `${HEADER}${PROJECT}${SEGMENT}
layout(location = 0) in vec2 aLonLat;
layout(location = 1) in vec2 bLonLat;
// Radians from the start of the line to both ends.
layout(location = 2) in vec2 distances;
layout(location = 3) in vec3 ink;
// Its width, and the length of a dash and of the gap after it, in CSS pixels. No gap makes a solid line.
layout(location = 4) in vec3 stroke;
uniform float pixelRatio;
out vec3 tint;
out vec3 drawnAs;
out vec4 ends;
// Radians from the start of the line.
out float along;
void main() {
  gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
  tint = ink;
  drawnAs = stroke * pixelRatio;
  vec2 from, to, parts;
  if (!segment(aLonLat, bLonLat, from, to, parts)) return;
  ends = vec4(from, to);
  vec2 way = to - from;
  float len = length(way);
  if (len < 1e-4) return;
  way /= len;
  bool first = (gl_VertexID & 1) == 0;
  float reach = drawnAs.x * 0.5 + 1.0;
  vec2 corner = first ? from - way * reach : to + way * reach;
  corner += vec2(-way.y, way.x) * ((gl_VertexID & 2) == 0 ? -reach : reach);
  vec2 covered = mix(vec2(distances.x), vec2(distances.y), parts);
  float perPixel = (covered.y - covered.x) / len;
  along = first ? covered.x - reach * perPixel : covered.y + reach * perPixel;
  gl_Position = vec4(corner / (viewport * 0.5), 0.0, 1.0);
}`;

export const STROKE_FRAGMENT = `${HEADER}
uniform vec2 viewport;
uniform float scale;
uniform float appear;
in vec3 tint;
in vec3 drawnAs;
in vec4 ends;
in float along;
out vec4 colour;
void main() {
  vec2 at = gl_FragCoord.xy - viewport * 0.5 - ends.xy;
  vec2 way = ends.zw - ends.xy;
  float part = clamp(dot(at, way) / max(dot(way, way), 1e-8), 0.0, 1.0);
  float share = clamp(drawnAs.x * 0.5 + 0.5 - length(at - way * part), 0.0, 1.0);
  if (drawnAs.z > 0.0) {
    float into = mod(along * scale, drawnAs.y + drawnAs.z);
    share *= clamp(min(into, drawnAs.y - into) + 0.5, 0.0, 1.0);
  }
  share *= appear;
  if (share == 0.0) discard;
  colour = vec4(tint, 1.0) * share;
}`;
