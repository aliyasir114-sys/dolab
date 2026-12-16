// Scene 3 (27.5–35.5 s): both open DOLAB. Rana types dolab.app and sees her closet (a real screen); Khaled meets the
// ad while searching how to match colours; both try outfits in the virtual try-on (soon); a flash, and both are
// dressed in the suggested outfits: "Wow… this is it!"
import { bg } from "../kit.js";
import { CAST, LOOKS, person } from "../people.js";
import { browser, handset, real, search, tryOn } from "../screens.js";
import { floatCard, khaledRoom, ranaRoom, stageSvg, view } from "../world.js";
import { act, divider, flash } from "../story.js";
import { ease, step } from "../timeline.js";

const RANA_HAND = { skin: CAST.rana.skin, sleeve: LOOKS.rana.clash.top.color, side: 1 };
const KHALED_HAND = { skin: CAST.khaled.skin, sleeve: LOOKS.khaled.clash.top.color, side: -1 };

export function render(root, p, ctx) {
  const { t, copy, shots } = ctx;
  if (t < 33) bg(root, t);
  if (t < 29.3) {
    handset(root, { name: "browser", hand: RANA_HAND, k: ease.out(step(t, 27.5, 27.9)), tilt: -3,
      draw: (s) => browser(s, step(t, 27.7, 28.4), step(t, 28.5, 29.2)) });
  } else if (t < 30.4) {
    handset(root, { name: "wardrobe-all", hand: RANA_HAND, tilt: -3, draw: (s) => real(s, shots("wardrobe-all"), 120 * step(t, 29.3, 30.4)) });
    floatCard(root, { x: 60, y: 240, k: ease.out(step(t, 29.4, 29.7)), html: `<span style="font-size:40px">${copy.allMine}</span>` });
  } else if (t < 31.8) {
    handset(root, { name: "ad", hand: KHALED_HAND, tilt: 3, tap: { x: 195, y: 600, k: step(t, 31.35, 31.75) },
      draw: (s) => search(s, copy.searchQuery, step(t, 30.4, 30.9), ease.out(step(t, 30.9, 31.25)), copy) });
  } else if (t < 33) {
    const k = step(t, 31.9, 32.8);
    handset(root, { name: "try-on", cx: 290, top: 470, w: 420, hand: RANA_HAND, draw: (s) => tryOn(s, "rana", k, copy) });
    handset(root, { name: "try-on", cx: 790, top: 470, w: 420, hand: KHALED_HAND, draw: (s) => tryOn(s, "khaled", k, copy) });
  } else {
    const rana = person("rana", { look: "date", x: 520, y: 1500, t, pose: t > 33.6 ? "open" : "stand", face: act(ctx, "rana", "excited") });
    const khaled = person("khaled", { look: "date", x: 520, y: 1500, t, pose: "hips", face: act(ctx, "khaled", "happy") });
    stageSvg(root, view([0, 0, 1080, 955], { x: 540, y: 740, z: 1.05 }, ranaRoom() + rana) + view([0, 965, 1080, 955], { x: 540, y: 860, z: 1.05 }, khaledRoom() + khaled));
    divider(root, 960);
    floatCard(root, { x: 60, y: 240, k: ease.out(step(t, 33.3, 33.7)), html: `<span style="font-size:40px">✓ ${copy.suggested}</span>` });
    flash(root, t, 33, 0.45, 1);
  }
}
