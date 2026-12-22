// Photo cut, scene 8 (83–85 s): back at the café, both laughing: "Thank you, DOLAB!"
import { stamp } from "../kit.js";
import { cam, plate, shade, vignette } from "../photo.js";
import { ease, step } from "../timeline.js";

export function render(root, p, ctx) {
  const { t, copy } = ctx;
  plate(root, "cafe", { c: cam(550, 1000, 1.12 - 0.08 * ease.out(p)) });
  shade(root, undefined, { top: 520, bottom: 560, a: 0.85 });
  vignette(root);
  stamp(root, copy.thanks, ease.out(step(t, 83.3, 83.6)), { top: 250, size: 110 });
}
