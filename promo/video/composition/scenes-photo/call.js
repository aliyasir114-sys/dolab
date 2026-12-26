// Photo cut, scene 2 (11–27.5 s): Rana calls Lamees. Split screen, the call card on the line between them, its bars
// following whoever speaks; the listener dims. When Lamees says "DOLAB" the app's icon pops up. Then Rana alone,
// relieved, phone in hand.
import { bars, shade, shot, vignette } from "../photo.js";
import { floatCard } from "../world.js";
import { dim, divider, into } from "../story.js";
import { ease, step } from "../timeline.js";

const TOP = [0, 0, 1080, 955], BOTTOM = [0, 965, 1080, 955];

/** On the split screen Rana's subtitle sits in her (top) half. */
export const subtitleBottom = (who) => (who === "rana" ? 1920 - TOP[3] + 50 : undefined);

export function render(root, p, ctx) {
  const { t, copy, asset } = ctx;
  const lamees = ctx.voice("lamees"), thanks = ctx.voice("rana-thanks");
  if (t >= thanks.at - 0.2) {
    shot(root, "rana-relief", t, thanks.at - 0.2, 27.5, { cx: 380, cy: 560, z0: 1.05, z1: 1.18 });
    shade(root);
    vignette(root);
    return;
  }
  shot(root, "rana-call", t, 11, thanks.at, { rect: TOP, cx: 380, cy: 600, z0: 1.05, z1: 1.2 });
  shot(root, "lamees-call", t, 11, thanks.at, { rect: BOTTOM, cx: 400, cy: 560, z0: 1.05, z1: 1.2 });
  shade(root, TOP, { top: 300, bottom: 260 });
  shade(root, BOTTOM, { top: 0, bottom: 420 });
  vignette(root, 0.3);
  const lk = step(t, lamees.at - 0.3, lamees.at) * (1 - step(t, lamees.end, lamees.end + 0.3));
  dim(root, TOP, 0.35 * lk);
  dim(root, BOTTOM, 0.35 * (1 - lk));
  divider(root, 960);
  const secs = Math.max(0, Math.floor(t - 11));
  const level = Math.max(ctx.mouth("lamees"), ctx.mouth("rana"));
  floatCard(root, { x: 290, y: 1000, w: 500, k: ease.out(step(t, 11, 11.4)), cls: "call-card",
    html: `<div style="text-align:center;font-size:40px">${copy.names.lamees}</div>` +
      `<div style="text-align:center;font-size:26px;color:#A8A8A8;margin:2px 0 6px">${copy.calling} · <bdi dir="ltr">00:${String(secs).padStart(2, "0")}</bdi></div>` +
      `<div style="text-align:center;height:52px">${bars(level)}</div>` });
  const say = into(ctx, "lamees");
  floatCard(root, { x: 640, y: 1220, k: ease.out(step(say, 0.7, 1.1)) * (1 - step(say, 5.2, 5.6)), cls: "brand-card",
    html: `<div style="display:flex;align-items:center;gap:18px"><img src="${asset("icon.svg")}" style="width:84px;height:84px;border-radius:18px;box-shadow:0 0 0 2px #3A3A3A"><span style="font-size:48px">${copy.brand}</span></div>` });
}
