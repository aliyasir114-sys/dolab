// The video's clock: nine story scenes on a 90-second, 30 fps timeline (spec §13).
export const DURATION = 90;
export const FPS = 30;
export const BEAT = 0.5; // seconds; cuts land on half-second beats (the music is 120 BPM)

// Ali's story, paced as in Gemini's proposal (Ali, 2026-12-10): drawn characters, 90 seconds.
export const SCENES = [
  { id: "chaos", start: 0, end: 11 }, // split screen: Rana and Khaled, full closets, nothing goes together
  { id: "call", start: 11, end: 27.5 }, // Rana calls Lamees, who tells her about DOLAB
  { id: "app", start: 27.5, end: 35.5 }, // both open dolab.app (Khaled from an ad): closet, try-on (soon), the outfit
  { id: "date", start: 35.5, end: 48 }, // the café: their outfits match; the joke, the blush, the laughter
  { id: "life", start: 48, end: 69.5 }, // the occasion bar: a tap, a new outfit, for each of them
  { id: "world", start: 69.5, end: 76.5 }, // the stylist and the brands market (soon)
  { id: "delivery", start: 76.5, end: 83 }, // the DOLAB courier at both doors (soon)
  { id: "thanks", start: 83, end: 85 }, // "thank you, DOLAB!"
  { id: "cta", start: 85, end: 90 }, // the logo as it is, dolab.app, coming on Android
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
  back: (x) => { x = clamp(x); const c = 1.6; return 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); },
};
