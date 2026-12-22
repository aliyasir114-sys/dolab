// Photo cut, scene 2 (11–27.5 s): Rana calls Lamees. The call card sits where Gemini's was, pinned to the photo as the
// camera moves in; its bars follow whoever is speaking. When Lamees says "DOLAB" the app's icon pops up.
import { bars, cam, move, plate, shade, vignette } from "../photo.js";
import { floatCard } from "../world.js";
import { into } from "../story.js";
import { ease, step } from "../timeline.js";

export function render(root, p, ctx) {
  const { t, copy, asset } = ctx;
  const c = move(cam(540, 900, 1.0), cam(420, 720, 1.22), step(t, 11, 27.5));
  const map = plate(root, "rana-think", { c });
  shade(root, undefined, { top: 300, bottom: 620 });
  vignette(root);
  // Gemini's call card covered (110, 210)–(970, 460) of the photo: ours covers the same place, wherever it has moved.
  const [x0, y0] = map(110, 210), [x1, y1] = map(970, 460);
  const secs = Math.max(0, Math.floor(t - 11));
  const level = Math.max(ctx.mouth("lamees"), ctx.mouth("rana"));
  // Never above the safe zone's top (220 px): the band left above it stays under the dark top shade.
  const top = Math.max(240, Math.round(y0));
  const card = floatCard(root, { x: Math.round(x0), y: top, w: Math.round(x1 - x0) - 60, k: ease.out(step(t, 11, 11.4)), cls: "call-card",
    html: `<div style="text-align:center;font-size:46px">${copy.names.lamees}</div>` +
      `<div style="text-align:center;font-size:28px;color:#A8A8A8;margin:4px 0 10px">${copy.calling} · <bdi dir="ltr">00:${String(secs).padStart(2, "0")}</bdi></div>` +
      `<div style="text-align:center;height:56px">${bars(level)}</div>` });
  if (card) card.style.minHeight = `${Math.round(y1 - top) - 44}px`;
  const say = into(ctx, "lamees");
  floatCard(root, { x: 640, y: Math.round(y1) + 40, k: ease.out(step(say, 0.7, 1.1)) * (1 - step(say, 5.2, 5.6)), cls: "brand-card",
    html: `<div style="display:flex;align-items:center;gap:18px"><img src="${asset("icon.svg")}" style="width:84px;height:84px;border-radius:18px;box-shadow:0 0 0 2px #3A3A3A"><span style="font-size:48px">${copy.brand}</span></div>` });
}
