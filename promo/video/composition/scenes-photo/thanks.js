// Photo cut, scene 8 (83–85 s): Rana and Khaled together, their boxes open: "Thank you, DOLAB!"
import { stamp } from "../kit.js";
import { shade, shot, vignette } from "../photo.js";
import { ease, step } from "../timeline.js";

export function render(root, p, ctx) {
  const { t, copy } = ctx;
  shot(root, "thanks", t, 83, 85, { cx: 380, cy: 720, z0: 1.12, z1: 1.04 });
  shade(root, undefined, { top: 520, bottom: 480, a: 0.75 });
  vignette(root);
  stamp(root, copy.thanks, ease.out(step(t, 83.3, 83.6)), { top: 250, size: 110 });
}
