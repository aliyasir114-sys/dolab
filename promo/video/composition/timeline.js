// The video's clock: nine scenes on a 90-second, 30 fps timeline (spec §5).
export const DURATION = 90;
export const FPS = 30;
export const BEAT = 0.5; // seconds; cuts land on half-second beats

export const SCENES = [
  { id: "hook", start: 0, end: 4 },
  { id: "problem", start: 4, end: 12 },
  { id: "logo", start: 12, end: 18 },
  { id: "snap", start: 18, end: 35 },
  { id: "sorted", start: 35, end: 50 },
  { id: "story", start: 50, end: 62 },
  { id: "insight", start: 62, end: 75 },
  { id: "soon", start: 75, end: 83 },
  { id: "cta", start: 83, end: 90 },
];

/** The scene at time t (seconds) and the progress p in [0, 1) inside it. */
export function sceneAt(t) {
  const c = Math.min(Math.max(t, 0), DURATION - 1e-6);
  const scene = SCENES.find((s) => c >= s.start && c < s.end);
  return { scene, p: (c - scene.start) / (scene.end - scene.start) };
}

const clamp = (x) => Math.min(Math.max(x, 0), 1);
/** 0 before a, 1 after b, linear between. */
export const step = (p, a, b) => clamp((p - a) / (b - a));
export const ease = {
  out: (x) => 1 - Math.pow(1 - clamp(x), 3),
  in: (x) => Math.pow(clamp(x), 3),
  inOut: (x) => { x = clamp(x); return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; },
};
