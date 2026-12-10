// The video's clock: eleven story scenes on a 115-second, 30 fps timeline (spec §13).
export const DURATION = 115;
export const FPS = 30;
export const BEAT = 0.5; // seconds; cuts land on half-second beats (the music is 120 BPM)

export const SCENES = [
  { id: "room", start: 0, end: 9 }, // Rana's room: a full closet, nothing goes together
  { id: "call", start: 9, end: 27 }, // she calls Lamees, who tells her about DOLAB
  { id: "rana-app", start: 27, end: 39 }, // dolab.app, her closet, the outfit it suggests (soon)
  { id: "khaled", start: 39, end: 52 }, // Khaled's room, the same problem, the ad, the same steps
  { id: "date", start: 52, end: 67 }, // the café: their outfits match
  { id: "khaled-life", start: 67, end: 76.5 }, // since then: interview, traditional celebration, party
  { id: "rana-life", start: 76.5, end: 90 }, // formal, traditional, festive, special occasions
  { id: "world", start: 90, end: 98 }, // the stylist and the market (soon)
  { id: "delivery", start: 98, end: 105 }, // the DOLAB courier at both doors (soon)
  { id: "thanks", start: 105, end: 108 }, // "thank you, DOLAB!"
  { id: "cta", start: 108, end: 115 }, // the logo, dolab.app, what is here now and what is coming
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
