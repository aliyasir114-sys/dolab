// Scene 6 (69.5–76.5 s): Khaled's phone. The world fashion stylist suggests tonight's look, the brands market, the
// order on its way. None of it is built yet: every screen carries «قريباً».
import { bg } from "../kit.js";
import { CAST, LOOKS } from "../people.js";
import { handset, marketScreen, orderScreen, stylistScreen } from "../screens.js";
import { ease, step } from "../timeline.js";

export function render(root, p, ctx) {
  const { t, copy } = ctx;
  bg(root, t);
  const hand = { skin: CAST.khaled.skin, sleeve: LOOKS.khaled.date.top.color, side: -1 };
  const at = ctx.voice("khaled-world").at;
  const market = at + 2.8, order = at + 4.75;
  if (t < market) handset(root, { name: "stylist", hand, tilt: 2, k: ease.out(step(t, 69.5, 69.85)), draw: (s) => stylistScreen(s, step(t, 69.7, market - 0.3), copy) });
  else if (t < order) handset(root, { name: "market", hand, tilt: 2, tap: { x: 105, y: 270, k: step(t, market + 0.6, market + 1) },
    draw: (s) => marketScreen(s, step(t, market, order - 0.2), copy) });
  else handset(root, { name: "order", hand, tilt: 2, draw: (s) => orderScreen(s, step(t, order, order + 1.6), copy) });
}
