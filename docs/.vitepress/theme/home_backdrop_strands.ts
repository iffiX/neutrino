/**
 * Backdrop shader: strands of light that fall down a far wall, bend onto a
 * glossy floor and run toward the viewer. With IS_LIGHT defined, the strands
 * are coloured lines on white.
 */
export const STRANDS = `
precision highp float;

#ifdef IS_LIGHT
const float CORE_WHITE = 0.0;
#else
const float CORE_WHITE = 0.55;
#endif

uniform vec2 u_size;
uniform float u_time;

// The camera stands one unit above the floor and looks at the wall.
const float FOCAL = 1.2;
const float WALL = 4.0;
// Radius of the bend between the wall and the floor.
const float BEND = 0.42;
// Width of the lane each strand sits in.
const float LANE = 0.16;
const float THICKNESS = 0.0075;

const vec3 DEEP = vec3(0.03, 0.26, 1.0);
const vec3 CYAN = vec3(0.031, 0.678, 0.996);
const vec3 VIOLET = vec3(0.553, 0.38, 0.965);
const vec3 MAGENTA = vec3(0.937, 0.18, 0.714);

float hash(float p) {
  p = fract(p * 0.1031);
  p *= p + 33.33;
  p *= p + p;
  return fract(p);
}

vec3 tint(float pick) {
  vec3 colour = mix(DEEP, CYAN, smoothstep(0.0, 0.5, pick));
  colour = mix(colour, VIOLET, step(0.6, pick));
  colour = mix(colour, MAGENTA, step(0.84, pick));
  return colour;
}

// Light of the strands at a point of the surface: x across it, s along the
// fall. No strand sits nearer the middle than gap.
vec3 strands(float x, float s, float blur, float gap) {
  vec3 light = vec3(0.0);
  float lane = floor(x / LANE);
  float width = max(THICKNESS, blur);
  for (int k = -2; k <= 2; k++) {
    float id = lane + float(k);
    float centre = (id + 0.5 + (hash(id) - 0.5) * 0.8) * LANE;
    float group = smoothstep(0.3, 0.55, hash(floor(id / 4.0) + 91.0));
    float level = step(gap, abs(centre)) * step(0.38, hash(id + 7.0));
    level *= mix(0.12, 1.0, group) * mix(0.3, 1.0, hash(id + 13.0));
    float d = x - centre;
    float core = exp(-d * d / (width * width)) * THICKNESS / width;
    float halo = 0.22 * exp(-d * d / (0.0022 + blur * blur))
      + 0.05 * exp(-d * d / 0.02);
    float speed = mix(0.2, 0.36, hash(id + 43.0));
    float span = mix(3.0, 5.5, hash(id + 57.0));
    float q = fract((s - u_time * speed) / span + hash(id + 31.0));
    float pulse = 0.5 + 1.7 * pow(q, 5.0) * (1.0 - smoothstep(0.94, 1.0, q));
    vec3 colour = tint(hash(id + 19.0));
    light += level * pulse * (colour * (core + halo) + CORE_WHITE * core);
  }
  return light;
}

void main() {
  float isWide = step(u_size.y, u_size.x);
  float unit = min(u_size.y, u_size.x * 0.62);
  float gap = mix(2.45, 1.45, isWide);
  vec2 eye = vec2(
    mix(0.5, 0.31, isWide) * u_size.x,
    (mix(0.36, 0.27, isWide) + FOCAL / WALL) * unit
  );
  vec2 p = (gl_FragCoord.xy - eye) / unit;

  float bendTop = FOCAL * (BEND - 1.0) / WALL;
  float floorEnd = WALL - BEND;
  float depth = WALL;
  float s = -p.y * WALL / FOCAL;
  float gloss = 0.0;
  if (p.y < bendTop) {
    depth = -FOCAL / p.y;
    s = 1.0 - BEND + BEND * 1.5708 + floorEnd - depth;
    gloss = 1.0;
    if (depth > floorEnd) {
      vec2 ray = normalize(vec2(FOCAL, p.y));
      vec2 centre = vec2(floorEnd, BEND - 1.0);
      float along = dot(ray, centre);
      float reach = along * along - dot(centre, centre) + BEND * BEND;
      vec2 hit = ray * (along + sqrt(max(reach, 0.0)));
      float turn = atan(centre.y - hit.y, hit.x - centre.x);
      depth = hit.x;
      s = 1.0 - BEND + BEND * turn;
      gloss = smoothstep(0.5, 1.5708, turn);
    }
  }

  float blur = 0.75 * depth / (FOCAL * unit);
  vec3 light = strands(p.x * depth / FOCAL, s, blur, gap);

  // The wall's strands mirrored in the floor.
  float back = WALL - depth;
  float tilt = -p.y / length(vec3(p, FOCAL));
  float mirror = gloss * (0.25 + 1.5 * pow(1.0 - tilt, 3.0));
  if (mirror > 0.0) {
    light += mirror * strands(
      p.x * WALL / FOCAL,
      1.0 + p.y * back / FOCAL,
      blur + 0.01 + 0.035 * back,
      gap
    );
  }

#ifdef IS_LIGHT
  vec3 ink = light * mix(0.7, 1.0, isWide);
  float strength = max(ink.r, max(ink.g, ink.b));
  vec3 hue = ink / max(strength, 0.0001);
  vec3 colour = mix(vec3(1.0), hue, 1.0 - exp(-strength * 1.5));
#else
  vec3 colour = vec3(0.008, 0.01, 0.018) + light * mix(0.7, 1.0, isWide);
  colour = 1.0 - exp(-colour * 1.5);
#endif
  float grain = hash(gl_FragCoord.x + hash(gl_FragCoord.y) * 913.0);
  gl_FragColor = vec4(colour + (grain - 0.5) / 255.0, 1.0);
}
`;

/** The strands shader for the light theme. */
export const STRANDS_LIGHT = `#define IS_LIGHT\n${STRANDS}`;
