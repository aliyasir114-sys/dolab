// Photo cut, scene 5 (48–69.5 s): DOLAB in every occasion. Over each photo floats the occasion bar; a tap on a chip,
// a flash, and the next occasion comes in on the word that names it. Then Rana's phone: her closet (a real screen)
// and the outfit it suggests for the occasion she names (soon).
import { handset, occasionScreen, real } from "../screens.js";
import { cam, move, plate, shade, vignette } from "../photo.js";
import { floatCard, occasionBar } from "../world.js";
import { flash } from "../story.js";
import { ease, step } from "../timeline.js";

// Word times inside the lines (seconds from the line's start, from the recorded voice).
const KHALED_CUTS = [3.4, 5.3, 7.5];
const KHALED_SHOTS = [
  ["khaled-formal", cam(560, 700, 1.0), cam(560, 620, 1.12)],
  ["khaled-traditional", cam(540, 760, 1.0), cam(540, 640, 1.12)],
  ["khaled-festive", cam(540, 800, 1.0), cam(540, 700, 1.1)],
];
const RANA_CUTS = [1.3, 2.2, 3.35, 4.5];
// One photo of Rana for all four: the framing changes with each occasion.
const RANA_SHOTS = [
  ["rana-traditional", cam(540, 960, 1.0), cam(540, 900, 1.05)],
  ["rana-traditional", cam(530, 720, 1.25), cam(530, 680, 1.32)],
  ["rana-traditional", cam(560, 1100, 1.12), cam(560, 1040, 1.18)],
  ["rana-traditional", cam(520, 620, 1.45), cam(520, 600, 1.55)],
];
const BEFORE = { khaled: cam(700, 960, 1.5), rana: cam(400, 1010, 1.5) }; // at the café, before the first occasion

function montage(root, ctx, who, line, cuts, shots, items) {
  const { t, copy } = ctx;
  const into = t - ctx.voice(line).at;
  const i = cuts.filter((c) => into >= c).length - 1;
  if (i < 0) plate(root, "cafe", { c: move(BEFORE[who], { ...BEFORE[who], z: BEFORE[who].z + 0.1 }, step(into, -0.5, cuts[0])), cls: "before" });
  else {
    const [name, a, b] = shots[i];
    const end = cuts[i + 1] ?? cuts[i] + 3;
    plate(root, name, { c: move(a, b, step(into, cuts[i], end + 0.5)), cls: `occasion-${i}` });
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
  plate(root, "rana-traditional", { blur: 26, dim: 0.5 });
  if (t < 64.9) {
    handset(root, { name: "wardrobe-all", tilt: -2, k: ease.out(step(t, 63, 63.35)), draw: (s) => real(s, shots("wardrobe-all"), 260 * step(t, 63.2, 64.9)) });
    floatCard(root, { x: 60, y: 240, k: ease.out(step(t, 63.3, 63.6)), html: `<span style="font-size:40px">${copy.allMine}</span>` });
  } else {
    handset(root, { name: "occasion", tilt: -2, tap: { x: 300, y: 222, k: step(t, 65.4, 65.9) },
      draw: (s) => occasionScreen(s, "rana", step(t, 64.9, 67.2), copy) });
  }
}
