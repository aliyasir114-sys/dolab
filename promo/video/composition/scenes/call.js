// Scene 2 (11–27.5 s): Rana calls Lamees. Split screen, a call card between them; when Lamees says "DOLAB" the
// app's icon pops up beside her. The listener dims a little.
import { person } from "../people.js";
import { floatCard, lameesRoom, ranaRoom, stageSvg, view } from "../world.js";
import { act, dim, divider, into } from "../story.js";
import { ease, step } from "../timeline.js";

const TOP = [0, 0, 1080, 955], BOTTOM = [0, 965, 1080, 955];

export function render(root, p, ctx) {
  const { t, copy, asset } = ctx;
  const lamees = ctx.voice("lamees"), thanks = ctx.voice("rana-thanks");
  const ranaMood = t >= thanks.at ? "happy" : t >= lamees.at ? "neutral" : "worried";
  const rana = person("rana", { look: "clash", x: 470, y: 1500, t, pose: "ear", tilt: t >= lamees.at && t < thanks.at ? 6 : 0,
    face: act(ctx, "rana", ranaMood, { browUp: t >= lamees.at && t < thanks.at ? 0.6 : undefined }) });
  const lm = person("lamees", { look: "casual", x: 560, y: 1640, t, pose: "ear", facing: -1, tilt: -4,
    face: act(ctx, "lamees", t >= lamees.at && t < lamees.end + 0.3 ? "excited" : "happy") });
  const z = 1.02 + 0.08 * ease.inOut(p);
  stageSvg(root, view(TOP, { x: 520, y: 720, z }, ranaRoom() + rana) + view(BOTTOM, { x: 560, y: 900, z }, lameesRoom() + lm));
  const lk = step(t, lamees.at - 0.3, lamees.at) * (1 - step(t, lamees.end, lamees.end + 0.3));
  dim(root, TOP, 0.3 * lk);
  dim(root, BOTTOM, 0.3 * (1 - lk));
  divider(root, 960);
  const secs = Math.max(0, Math.floor(t - 11));
  floatCard(root, { x: 300, y: 880, w: 480, k: ease.out(step(t, 11, 11.4)), cls: "call-card",
    html: `<div style="text-align:center;font-size:40px">${copy.names.lamees}</div><div style="text-align:center;font-size:28px;color:#A8A8A8">${copy.calling} · <bdi dir="ltr">00:${String(secs).padStart(2, "0")}</bdi></div>` });
  const say = into(ctx, "lamees");
  floatCard(root, { x: 90, y: 1080, k: ease.out(step(say, 0.7, 1.1)) * (1 - step(say, 5.2, 5.6)), cls: "brand-card",
    html: `<div style="display:flex;align-items:center;gap:18px"><img src="${asset("icon.svg")}" style="width:84px;height:84px;border-radius:18px;box-shadow:0 0 0 2px #3A3A3A"><span style="font-size:48px">${copy.brand}</span></div>` });
}
