// Photo cut, scene 7 (76.5–83 s): the doorbell. The DOLAB courier hands over the box (delivery: soon); at the second
// bell the camera closes in on the box, Khaled's turn.
import { cam, plate, shade, track, vignette } from "../photo.js";
import { floatCard, soonBadge } from "../world.js";
import { ease, step } from "../timeline.js";

export function render(root, p, ctx) {
  const { t, copy } = ctx;
  const c = track(t, [[76.5, cam(540, 900, 1.0)], [77.6, cam(620, 820, 1.12)], [80.75, cam(520, 1160, 1.42)]], 1.2);
  plate(root, "delivery", { c });
  shade(root, undefined, { top: 360, bottom: 600 });
  vignette(root);
  floatCard(root, { x: 60, y: 240, k: ease.out(step(t, 76.7, 77.1)), cls: "soon-card",
    html: `<span style="font-size:40px;margin-left:16px">${copy.delivery}</span>${soonBadge(copy.soonBadge, 30)}` });
}
