// Photo cut, scene 5 (48–69.5 s): DOLAB in every occasion. Over each photo floats the occasion bar; a tap on a chip,
// a flash, and the next occasion comes in on the word that names it. Then Rana's phone: her closet (a real screen)
// and the outfit it suggests for the occasion she names (soon).
import { handset, occasionScreen, real } from "../screens.js";
import { plate, shade, shot, vignette } from "../photo.js";
import { floatCard, occasionBar } from "../world.js";
import { flash } from "../story.js";
import { ease, step } from "../timeline.js";

// Word times inside the lines (seconds from the line's start, from the recorded voice).
const KHALED_CUTS = [3.4, 5.3, 7.5];
const KHALED_SHOTS = [["khaled-formal", 380, 640], ["khaled-traditional", 370, 640], ["khaled-festive", 380, 660]];
const RANA_CUTS = [1.3, 2.2, 3.35, 4.5];
const RANA_SHOTS = [["rana-formal", 380, 640], ["rana-traditional", 390, 640], ["rana-festive", 370, 660], ["rana-special", 380, 620]];
const BEFORE = { khaled: ["cafe-khaled", 330, 560], rana: ["cafe-rana", 350, 620] }; // at the café, before the first occasion

function montage(root, ctx, who, line, cuts, shots, items) {
  const { t, copy } = ctx;
  const into = t - ctx.voice(line).at;
  const i = cuts.filter((c) => into >= c).length - 1;
  const at = ctx.voice(line).at;
  if (i < 0) { const [name, cx, cy] = BEFORE[who]; shot(root, name, t, at - 0.5, at + cuts[0], { cx, cy, z0: 1.05, z1: 1.15, cls: "before" }); }
  else {
    const [name, cx, cy] = shots[i];
    const end = cuts[i + 1] ?? cuts[i] + 3;
    shot(root, name, t, at + cuts[i], at + end + 0.5, { cx, cy, z0: 1.0, z1: 1.1, cls: `occasion-${i}` });
  }
  shade(root, undefined, { top: 420, bottom: 600 });
  vignette(root);
  const next = cuts.findIndex((c) => into < c);
  const tapK = next >= 0 ? step(into, cuts[next] - 0.35, cuts[next]) : 0;
  occasionBar(root, { items, active: next >= 0 && tapK > 0 ? next : i, tap: tapK, title: copy.occasionTitle, k: ease.out(step(into, -0.3, 0.2)) });
  if (i >= 0) flash(root, into, cuts[i], 0.3, 0.85);
}

export function render(root, p, ctx) {
  const { t, copy, shots } = ctx;
  if (t < 56.75) return montage(root, ctx, "khaled", "khaled-life", KHALED_CUTS, KHALED_SHOTS, copy.occasionsKhaled);
  if (t < 63) return montage(root, ctx, "rana", "rana-life", RANA_CUTS, RANA_SHOTS, copy.occasionsRana);
  plate(root, "rana-special", { blur: 26, dim: 0.5 });
  if (t < 64.9) {
    handset(root, { name: "wardrobe-all", tilt: -2, k: ease.out(step(t, 63, 63.35)), draw: (s) => real(s, shots("wardrobe-all"), 260 * step(t, 63.2, 64.9)) });
    floatCard(root, { x: 60, y: 240, k: ease.out(step(t, 63.3, 63.6)), html: `<span style="font-size:40px">${copy.allMine}</span>` });
  } else {
    handset(root, { name: "occasion", tilt: -2, tap: { x: 300, y: 222, k: step(t, 65.4, 65.9) },
      draw: (s) => occasionScreen(s, "rana", step(t, 64.9, 67.2), copy) });
  }
}
