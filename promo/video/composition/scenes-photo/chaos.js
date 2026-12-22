// Photo cut, scene 1 (0–11 s): split screen, Rana (top) and Khaled (bottom) in front of their full closets. The one
// who is not speaking dims a little; each question floats in its own half.
import { cam, plate, shade, vignette } from "../photo.js";
import { floatCard } from "../world.js";
import { dim, divider } from "../story.js";
import { ease, step } from "../timeline.js";

const TOP = [0, 0, 1080, 955], BOTTOM = [0, 965, 1080, 955];

/** Each subtitle sits in its speaker's half: Rana's in the top one. */
export const subtitleBottom = (who) => (who === "rana" ? 1920 - TOP[3] + 50 : undefined);

export function render(root, p, ctx) {
  const { t, copy } = ctx;
  const k = ease.inOut(p);
  plate(root, "rana-room", { rect: TOP, c: cam(470 - 40 * k, 470, 1.0 + 0.12 * k) });
  shade(root, TOP, { top: 300, bottom: 330 });
  plate(root, "khaled-room", { rect: BOTTOM, c: cam(560 + 30 * k, 460, 1.04 + 0.12 * k) });
  shade(root, BOTTOM, { top: 160, bottom: 300 });
  vignette(root, 0.3);
  const kh = ctx.voice("khaled-sigh");
  const khaledTurn = step(t, kh.at - 0.4, kh.at);
  dim(root, TOP, 0.35 * khaledTurn);
  dim(root, BOTTOM, 0.35 * (1 - khaledTurn));
  divider(root, 960);
  floatCard(root, { x: 620, y: 240, k: ease.out(step(t, 0.3, 0.7)), cls: "question", html: `<span style="font-size:40px">${copy.whatToWear}</span>` });
  floatCard(root, { x: 60, y: 1010, k: ease.out(step(t, kh.at + 0.3, kh.at + 0.7)), cls: "question", html: `<span style="font-size:40px">${copy.colourMatch}</span>` });
}
