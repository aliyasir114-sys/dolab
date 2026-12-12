// Scene 4 (35.5–48 s): the café at night. Khaled waits; Rana arrives and sits; their outfits answer each other
// (dusty rose and cream with navy, beige and a dusty-rose pocket square). His joke, her blush, their laughter.
import { person } from "../people.js";
import { cafe, cafeTable, floatCard, stageSvg, view } from "../world.js";
import { act } from "../story.js";
import { ease, step } from "../timeline.js";

export function render(root, p, ctx) {
  const { t, copy } = ctx;
  const joke = ctx.voice("khaled-joke"), blush = ctx.voice("rana-blush"), laugh = ctx.voice("laugh");
  const laughing = t >= laugh.at && t < laugh.end + 0.4;
  // Rana walks in from the left and sits.
  const walk = ease.inOut(step(t, 35.5, 36.4)), sit = ease.inOut(step(t, 36.3, 36.7));
  const rx = -260 + (320 + 260) * walk, ry = 1560 + 150 * sit;
  const ranaMood = laughing ? "laugh" : t >= blush.at - 0.3 ? "shy" : t < 37 ? "surprised" : "happy";
  const rana = person("rana", { look: "date", x: rx, y: ry, s: 0.86, t, facing: 1,
    pose: laughing ? "laugh" : t >= blush.at - 0.3 ? "shy" : "stand",
    face: act(ctx, "rana", ranaMood, { blush: ease.out(step(t, blush.at - 0.4, blush.at + 0.4)), look: [1, t >= blush.at && !laughing ? 0.6 : 0] }) });
  const khMood = laughing ? "laugh" : t < 36.6 ? "surprised" : "happy";
  const khaled = person("khaled", { look: "date", x: 770, y: 1700, s: 0.92, t, facing: -1,
    pose: laughing ? "laugh" : t >= joke.at && t < joke.end ? "point" : "stand", tilt: laughing ? -6 : 0,
    face: act(ctx, "khaled", khMood, { look: [-1, 0] }) });
  const z = 1 + 0.12 * ease.inOut(step(t, 37, 46)) - 0.1 * ease.inOut(step(t, 47, 48));
  stageSvg(root, view([0, 0, 1080, 1920], { x: 540, y: 980, z }, cafe(t) + khaled + rana + cafeTable()));
  // The match: a dashed line from his pocket square to her dress, and the card.
  const m = ease.out(step(t, 36.7, 37.2)) * (1 - step(t, 39.5, 40));
  if (m > 0) {
    floatCard(root, { x: 330, y: 250, k: m, cls: "match-card", html: `<span style="font-size:44px">✓ ${copy.match}</span>` });
    const host = document.createElement("div");
    host.style.cssText = "position:absolute;inset:0";
    host.innerHTML = `<svg width="1080" height="1920" style="position:absolute;left:0;top:0"><path d="M800,1080 Q560,${940 - 80 * m} 340,1100" stroke="#F5F5F5" stroke-width="6" stroke-dasharray="14 12" fill="none" opacity="${m}"/></svg>`;
    root.appendChild(host);
  }
}
