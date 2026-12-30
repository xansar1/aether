/**
 * The page is one shot that the visitor scrolls through. `s` says where we are: 0 is the first
 * section, 1 the second, and 2.5 is half way between the third and the fourth.
 * Everything in the scene is worked out from `s`, so scrolling back plays the film backwards.
 */
export const clamp = (v: number, a = 0, b = 1) => Math.min(b, Math.max(a, v));
export const ease = (t: number) => t * t * (3 - 2 * t);
/** 0 before `a`, 1 after `b`, soft in between */
export const ramp = (s: number, a: number, b: number) => ease(clamp((s - a) / (b - a)));

export const SECTIONS = ["top", "air", "skin", "parts", "power", "cockpit", "lights", "run", "finish"] as const;
export const LAST = SECTIONS.length - 1;

type Shot = { at: number; pos: [number, number, number]; look: [number, number, number]; fov: number; /** moves the picture, in parts of the screen */ x: number; y: number };
const shot = (at: number, pos: Shot["pos"], look: Shot["look"], fov: number, x = 0, y = 0): Shot => ({ at, pos, look, fov, x, y });

/** Front of the car is +X, up is +Y, its left side is -Z. */
const WIDE: Shot[] = [
  shot(0, [5.6, 1.25, 4.4], [0.15, 0.42, 0], 29, 0, -0.09),
  shot(1, [0.3, 0.95, 9.6], [0, 0.55, 0], 32, 0, -0.06),
  shot(2, [-4.6, 3.0, 5.6], [-0.1, 0.72, 0], 34, 0.13, -0.02),
  shot(3, [6.0, 4.0, 7.6], [0.1, 1.2, 0], 38, 0.03, 0.02),
  shot(4, [-0.7, 2.3, 4.1], [-1.05, 1.5, 0], 31, 0.1, 0.03),
  shot(4.3, [2.0, 2.45, 2.0], [0.15, 1.98, 0], 34, 0.06, 0), // a look at the driver before he sinks into the car
  shot(4.66, [-1.7, 2.6, 1.3], [0.2, 1.0, 0], 46, 0, 0),
  shot(5, [0.075, 0.80, 0], [1.1, 0.42, 0], 62, 0, 0),
  shot(5.6, [0.075, 0.81, 0], [6, 0.95, 0], 58, 0, 0),
  shot(6.42, [0.075, 0.81, 0], [6, 1.05, 0], 46, 0, 0),
  // Up through the halo, then out to the side while the car pulls away.
  shot(6.53, [-0.1, 1.75, 0.1], [5, 0.5, 0], 52, 0, 0),
  shot(6.65, [0.9, 1.8, 3.4], [0.9, 0.5, 0], 50, 0.16, -0.13),
  shot(7, [4.9, 0.5, 2.4], [0.2, 0.55, 0], 50, 0.1, -0.13),
  shot(7.3, [1.6, 0.6, 4.7], [0.1, 0.5, 0], 50, 0.04, -0.17),
  shot(7.5, [-1.6, 0.75, 4.9], [-0.1, 0.5, 0], 50, 0, -0.17),
  shot(7.7, [-5.6, 1.35, 1.5], [0.6, 0.62, 0], 50, 0, 0),
  shot(7.85, [-1.4, 2.5, -5.0], [0.3, 0.5, 0], 44, 0, -0.04),
  shot(8, [5.4, 0.75, -4.4], [0.1, 0.5, 0], 30, 0, -0.10),
];
/** An upright screen: the car sits higher and the text has the lower half. */
const TALL: Shot[] = WIDE.map((k) => {
  if (k.at >= 4.9 && k.at < 6.6) return { ...k, fov: k.fov + 16, x: 0, y: k.at === 5 ? 0.15 : 0.06 };
  // The open car is eight metres long: seen more from the front, it fits a narrow screen and stays large.
  if (k.at === 3) return { ...k, pos: [13.4, 9.2, 9.0], x: -0.09, y: 0.15 };
  // On the track the camera has to stay on the asphalt, so it opens its lens instead of going back.
  if (k.at > 6.6) return { ...k, pos: k.pos.map((v, i) => k.look[i] + (v - k.look[i]) * 1.12) as Shot["pos"], fov: k.at === 8 ? 52 : k.fov + 17, x: k.at === 8 ? 0.02 : k.at < 7.6 ? -0.035 : 0, y: k.at === 8 ? 0.02 : 0.15 };
  const far = k.at === 1 ? 2.35 : k.at === 4 ? 1.35 : k.at === 0 ? 2 : k.at > 4 ? 1.25 : 1.9;
  return { ...k, pos: k.pos.map((v, i) => k.look[i] + (v - k.look[i]) * far) as Shot["pos"], x: k.at === 0 ? -0.05 : 0, y: k.at === 0 ? -0.02 : 0.15 };
});

/** On a screen narrower than 0.64 the lens opens, so that the car keeps its place between the edges. */
export function lens(fov: number, aspect: number, s: number) {
  const inside = clamp((s - 4.7) / 0.3) * (1 - clamp((s - 6.55) / 0.2)), need = Math.max(1, 0.64 / aspect);
  return (360 / Math.PI) * Math.atan(Math.tan((fov * Math.PI) / 360) * (need + (1 - need) * inside));
}

export function camera(s: number, tall: boolean) {
  const keys = tall ? TALL : WIDE;
  let i = 0;
  while (i < keys.length - 2 && s > keys[i + 1].at) i++;
  const a = keys[i], b = keys[i + 1], t = ease(clamp((s - a.at) / (b.at - a.at)));
  const mix = (p: number, q: number) => p + (q - p) * t;
  return { pos: a.pos.map((v, n) => mix(v, b.pos[n])), look: a.look.map((v, n) => mix(v, b.look[n])), fov: mix(a.fov, b.fov), x: mix(a.x, b.x), y: mix(a.y, b.y) };
}

/** Where every part goes when the car is taken apart, and when it starts to move. */
export const PARTS: Record<string, { to: [number, number, number]; from: number }> = {
  EngineCover: { to: [-0.25, 1.15, 0], from: 1.5 },
  SidepodL: { to: [0, 0.1, -1.15], from: 1.62 },
  SidepodR: { to: [0, 0.1, 1.15], from: 1.62 },
  Halo: { to: [0.1, 1.2, 0], from: 1.78 },
  Mirrors: { to: [0.35, 0.8, 0], from: 1.74 },
  Nose: { to: [0.85, 0.05, 0], from: 2.05 },
  FrontWing: { to: [1.35, -0.1, 0], from: 2.0 },
  RearWing: { to: [-1.15, 0.3, 0], from: 2.05 },
  Floor: { to: [0, -0.72, 0], from: 2.2 },
  WheelFL: { to: [0.3, 0, -1.0], from: 2.12 }, WheelFR: { to: [0.3, 0, 1.0], from: 2.12 },
  WheelRL: { to: [-0.4, 0, -1.0], from: 2.2 }, WheelRR: { to: [-0.4, 0, 1.0], from: 2.2 },
  FrontSuspension: { to: [0.3, 0, 0], from: 2.3 },
  RearSuspension: { to: [-0.62, 0, 0], from: 2.3 },
  Gearbox: { to: [-0.5, 0, 0], from: 2.3 },
  PowerUnit: { to: [-0.15, 0.42, 0], from: 2.25 },
  Radiators: { to: [0.1, 0.35, 0], from: 2.25 },
  Battery: { to: [0, -0.32, 0], from: 2.35 },
  Driver: { to: [0.05, 0.62, 0], from: 2.15 },
  SteeringWheel: { to: [0.05, 0.62, 0], from: 2.15 } /* stays in his hands */,
  Cockpit: { to: [0, 0.2, 0], from: 2.25 },
};
/** How far a part is out of its place, 0 to 1 */
export function apart(s: number, from: number) {
  const back = 4.22 + (2.4 - from) * 0.42; // the last part off is the first one on
  return s < 3.6 ? ramp(s, from, from + 0.62) : 1 - ramp(s, back, back + 0.36);
}
/** The whole car floats up while it is open, so that the floor has room below it. */
export const lift = (s: number) => 0.86 * ramp(s, 2.05, 2.75) * (1 - ramp(s, 4.25, 4.85));

export const night = (s: number) => ramp(s, 5.25, 5.95);
export const LIGHTS_OUT = 6.5;
/** How many of the five start lights are on */
export const startLights = (s: number) => (s >= LIGHTS_OUT ? 0 : Math.floor(clamp((s - 5.72) / 0.6) * 5.001));
/** km/h. The car starts when the lights go out and stops at the end. */
export const speed = (s: number) => 330 * ramp(s, LIGHTS_OUT, 7.35) * (1 - ramp(s, 7.55, 7.98));

/** Written by the page's scroll, read by the scene in every frame. A ref would need a parent for both. */
export const live = { target: 0, s: 0, calm: false, /** true until the circuit has been drawn once */ warm: true };
