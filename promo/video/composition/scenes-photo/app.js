// Photo cut, scene 3 (27.5–35.5 s): both open DOLAB, the phones floating over their own rooms, blurred. Rana types
// dolab.app and sees her closet (a real screen); Khaled meets the ad; both try outfits (soon). A flash, and there they
// are at the café in the outfits it suggested, the same warm beige: "Wow… this is it!"
import { browser, handset, real, search, tryOn } from "../screens.js";
import { cam, plate, shade, vignette } from "../photo.js";
import { floatCard } from "../world.js";
import { divider, flash } from "../story.js";
import { ease, step } from "../timeline.js";

const TOP = [0, 0, 1080, 955], BOTTOM = [0, 965, 1080, 955];

export function render(root, p, ctx) {
  const { t, copy, shots } = ctx;
  if (t < 33) {
    const room = t < 30.4 ? "rana-think" : t < 31.8 ? "khaled-room" : "cafe";
    plate(root, room, { blur: 28, dim: 0.5 });
  }
  if (t < 29.3) {
    handset(root, { name: "browser", k: ease.out(step(t, 27.5, 27.9)), tilt: -3, draw: (s) => browser(s, step(t, 27.7, 28.4), step(t, 28.5, 29.2)) });
  } else if (t < 30.4) {
    handset(root, { name: "wardrobe-all", tilt: -3, draw: (s) => real(s, shots("wardrobe-all"), 120 * step(t, 29.3, 30.4)) });
    floatCard(root, { x: 60, y: 240, k: ease.out(step(t, 29.4, 29.7)), html: `<span style="font-size:40px">${copy.allMine}</span>` });
  } else if (t < 31.8) {
    handset(root, { name: "ad", tilt: 3, tap: { x: 195, y: 600, k: step(t, 31.35, 31.75) },
      draw: (s) => search(s, copy.searchQuery, step(t, 30.4, 30.9), ease.out(step(t, 30.9, 31.25)), copy) });
  } else if (t < 33) {
    const k = step(t, 31.9, 32.8);
    handset(root, { name: "try-on", cx: 290, top: 470, w: 420, draw: (s) => tryOn(s, "rana", k, copy) });
    handset(root, { name: "try-on", cx: 790, top: 470, w: 420, draw: (s) => tryOn(s, "khaled", k, copy) });
  } else {
    const k = ease.inOut(step(t, 33, 35.5));
    plate(root, "cafe", { rect: TOP, c: cam(400, 1020, 1.55 + 0.1 * k), cls: "dressed" });
    plate(root, "cafe", { rect: BOTTOM, c: cam(700, 960, 1.55 + 0.1 * k), cls: "dressed" });
    shade(root, TOP, { top: 260, bottom: 0 });
    shade(root, BOTTOM, { top: 0, bottom: 520 });
    vignette(root);
    divider(root, 960);
    floatCard(root, { x: 60, y: 240, k: ease.out(step(t, 33.3, 33.7)), html: `<span style="font-size:40px">✓ ${copy.suggested}</span>` });
    flash(root, t, 33, 0.45, 1);
  }
}
