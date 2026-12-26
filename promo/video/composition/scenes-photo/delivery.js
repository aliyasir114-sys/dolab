// Photo cut, scene 7 (76.5–83 s): the doorbell. The DOLAB courier hands Rana her box, then Khaled his (delivery:
// soon).
import { shade, shot, vignette } from "../photo.js";
import { floatCard, soonBadge } from "../world.js";
import { flash } from "../story.js";
import { ease, step } from "../timeline.js";

export function render(root, p, ctx) {
  const { t, copy } = ctx;
  const second = 80.75;
  if (t < second) shot(root, "delivery-rana", t, 76.5, second, { cx: 380, cy: 720, z0: 1.0, z1: 1.14 });
  else shot(root, "delivery-khaled", t, second, 83, { cx: 380, cy: 740, z0: 1.0, z1: 1.1 });
  shade(root);
  vignette(root);
  flash(root, t, second, 0.25, 0.5);
  floatCard(root, { x: 60, y: 240, k: ease.out(step(t, 76.7, 77.1)), cls: "soon-card",
    html: `<span style="font-size:40px;margin-left:16px">${copy.delivery}</span>${soonBadge(copy.soonBadge, 30)}` });
}
