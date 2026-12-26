// Photo cut, scene 4 (35.5–48 s): the café. Their outfits match by chance. Wide on both, then Khaled for his joke,
// Rana for her answer, and wide again as they laugh.
import { shade, shot, vignette } from "../photo.js";
import { floatCard } from "../world.js";
import { flash } from "../story.js";
import { ease, step } from "../timeline.js";

export function render(root, p, ctx) {
  const { t, copy } = ctx;
  const joke = ctx.voice("khaled-joke"), blush = ctx.voice("rana-blush"), laugh = ctx.voice("laugh");
  const c1 = joke.at - 0.2, c2 = blush.at - 0.3, c3 = laugh.at - 0.2;
  if (t < c1) shot(root, "cafe-wide", t, 35.5, c1, { cx: 390, cy: 760, z0: 1.12, z1: 1.18, cls: "both" });
  else if (t < c2) shot(root, "cafe-khaled", t, c1, c2, { cx: 330, cy: 560, z0: 1.0, z1: 1.12 });
  else if (t < c3) shot(root, "cafe-rana", t, c2, c3, { cx: 360, cy: 640, z0: 1.0, z1: 1.14 });
  else shot(root, "cafe-wide", t, c3, 48, { cx: 390, cy: 700, z0: 1.0, z1: 1.06, cls: "both" });
  shade(root);
  vignette(root);
  for (const c of [c1, c2, c3]) flash(root, t, c, 0.2, 0.25);
  floatCard(root, { x: 60, y: 240, k: ease.out(step(t, 36.0, 36.4)) * (1 - step(t, c2 - 0.4, c2)), cls: "match-card",
    html: `<span style="font-size:40px">✓ ${copy.match}</span>` });
}
