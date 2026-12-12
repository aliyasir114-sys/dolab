// Scene 7 (76.5–83 s): the doorbell. The DOLAB courier hands Rana her box, then Khaled his (delivery: soon).
import { person } from "../people.js";
import { doorway, floatCard, soonBadge, stageSvg, view } from "../world.js";
import { act } from "../story.js";
import { ease, step } from "../timeline.js";

export function render(root, p, ctx) {
  const { t, copy } = ctx;
  const khaledTurn = t >= 80.75, t0 = khaledTurn ? 80.75 : 76.5;
  const open = ease.inOut(step(t, t0 + 0.1, t0 + 0.6));
  const give = ease.inOut(step(t, t0 + (khaledTurn ? 1.0 : 2.6), t0 + (khaledTurn ? 1.5 : 3.1)));
  const who = khaledTurn ? "khaled" : "rana";
  const courier = person("courier", { look: "uniform", x: 470, y: 1450, s: 0.88, t, pose: give < 0.5 ? "box" : "wave", face: act(ctx, "courier", "happy") });
  const host = person(who, { look: "date", x: 840, y: 1620, s: 1.08, t, facing: -1, pose: give >= 0.5 ? "box" : khaledTurn ? "stand" : "open",
    face: act(ctx, who, give >= 0.5 ? "happy" : "excited", { look: [-1, 0] }) });
  stageSvg(root, view([0, 0, 1080, 1920], { x: 560, y: 980, z: 1.02 + 0.04 * step(t, t0, t0 + 4) }, doorway(open, khaledTurn ? 1 : 0) + (open > 0.4 ? courier : "") + host));
  floatCard(root, { x: 60, y: 240, k: ease.out(step(t, 76.7, 77.1)), cls: "soon-card",
    html: `<span style="font-size:40px;margin-left:16px">${copy.delivery}</span>${soonBadge(copy.soonBadge, 30)}` });
}
