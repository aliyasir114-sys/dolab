// Scene 5 (48–69.5 s): DOLAB in every occasion. An occasion bar floats above each of them; a tap on a chip, a flash,
// and the outfit and the place change on the word that names them. Then Rana's phone: her closet (a real screen)
// and the outfit it suggests for the occasion she names (soon).
import { bg } from "../kit.js";
import { CAST, LOOKS, person } from "../people.js";
import { handset, occasionScreen, real } from "../screens.js";
import { occasion, occasionBar, floatCard, stageSvg, view } from "../world.js";
import { act, flash } from "../story.js";
import { ease, step } from "../timeline.js";

// Word times inside the lines (seconds from the line's start, from the recorded voice).
const KHALED_CUTS = [3.4, 5.3, 7.5];
const KHALED_LOOKS = [["formal", "formal", "stand"], ["traditional", "traditional", "open"], ["festive", "festive", "hips"]];
const RANA_CUTS = [1.3, 2.2, 3.35, 4.5];
const RANA_LOOKS = [["formal", "formal", "stand"], ["traditional", "traditional", "stand"], ["festive", "festive", "open"], ["special", "special", "stand"]];

function montage(root, ctx, who, line, cuts, looks, items) {
  const { t, copy } = ctx;
  const into = t - ctx.voice(line).at;
  const i = cuts.filter((c) => into >= c).length - 1;
  const [look, place, pose] = i >= 0 ? looks[i] : ["date", null, "stand"];
  const set = place ? occasion(place, t) : "";
  const body = person(who, { look, x: 540, y: 1500, s: 0.98, t, pose, face: act(ctx, who, "happy") });
  if (!place) bg(root, t);
  stageSvg(root, view([0, 0, 1080, 1920], { x: 540, y: 960, z: 1 + 0.03 * Math.max(0, into - (cuts[i] ?? 0)) }, set + body));
  const next = cuts.findIndex((c) => into < c);
  const tapK = next >= 0 ? step(into, cuts[next] - 0.35, cuts[next]) : 0;
  occasionBar(root, { items, active: next >= 0 && tapK > 0 ? next : i, tap: tapK, title: copy.occasionTitle, k: ease.out(step(into, -0.3, 0.2)) });
  if (i >= 0) flash(root, into, cuts[i], 0.3, 0.85);
}

export function render(root, p, ctx) {
  const { t, copy, shots } = ctx;
  if (t < 56.75) return montage(root, ctx, "khaled", "khaled-life", KHALED_CUTS, KHALED_LOOKS, copy.occasionsKhaled);
  if (t < 63) return montage(root, ctx, "rana", "rana-life", RANA_CUTS, RANA_LOOKS, copy.occasionsRana);
  bg(root, t);
  const hand = { skin: CAST.rana.skin, sleeve: LOOKS.rana.special.top.color, side: 1 };
  if (t < 64.9) {
    handset(root, { name: "wardrobe-all", hand, tilt: -2, k: ease.out(step(t, 63, 63.35)), draw: (s) => real(s, shots("wardrobe-all"), 260 * step(t, 63.2, 64.9)) });
    floatCard(root, { x: 60, y: 240, k: ease.out(step(t, 63.3, 63.6)), html: `<span style="font-size:40px">${copy.allMine}</span>` });
  } else {
    handset(root, { name: "occasion", hand, tilt: -2, tap: { x: 300, y: 222, k: step(t, 65.4, 65.9) },
      draw: (s) => occasionScreen(s, "rana", step(t, 64.9, 67.2), copy) });
  }
}
