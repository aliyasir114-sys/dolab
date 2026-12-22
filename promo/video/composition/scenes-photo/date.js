// Photo cut, scene 4 (35.5–48 s): the café. Their outfits match by chance. The camera finds Khaled for his joke, Rana
// for her answer, then pulls back as they laugh.
import { cam, plate, shade, track, vignette } from "../photo.js";
import { floatCard } from "../world.js";
import { ease, step } from "../timeline.js";

export function render(root, p, ctx) {
  const { t, copy } = ctx;
  const joke = ctx.voice("khaled-joke"), blush = ctx.voice("rana-blush"), laugh = ctx.voice("laugh");
  const c = track(t, [
    [35.5, cam(540, 1000, 1.0)],
    [joke.at - 0.2, cam(690, 960, 1.32)],
    [blush.at - 0.3, cam(410, 1010, 1.36)],
    [laugh.at - 0.2, cam(550, 1010, 1.08)],
  ], 0.9);
  plate(root, "cafe", { c: { ...c, z: c.z + 0.02 * Math.sin((t - 35.5) * 0.6) } });
  shade(root, undefined, { top: 320, bottom: 600 });
  vignette(root);
  floatCard(root, { x: 60, y: 240, k: ease.out(step(t, 36.0, 36.4)) * (1 - step(t, blush.at - 0.4, blush.at)), cls: "match-card",
    html: `<span style="font-size:40px">✓ ${copy.match}</span>` });
}
