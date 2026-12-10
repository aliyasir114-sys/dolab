// Scene 1 (0–11 s): split screen. Rana (top) and Khaled (bottom), each in front of a full closet, holding up pieces
// that do not go together. Question marks drift over the clothes; the panel that is not speaking dims.
import { person } from "../people.js";
import { floatCard, khaledRoom, ranaRoom, stageSvg, view } from "../world.js";
import { act, dim, divider, marks } from "../story.js";
import { ease, step } from "../timeline.js";

const TOP = [0, 0, 1080, 955], BOTTOM = [0, 965, 1080, 955];

/** Each subtitle sits in its speaker's half: Rana's in the top one. */
export const subtitleBottom = (who) => (who === "rana" ? 1920 - TOP[3] + 50 : undefined);
const RANA_TRIES = [["dress", "#7A3FA0"], ["shirt", "#B5D334"], ["skirt", "#E8457C"], ["dress", "#2E8FD8"]];
const KHALED_TRIES = [["shirt", "#F2C230"], ["jacket", "#7A3FA0"], ["shirt", "#1FB5A8"], ["jacket", "#F07F23"]];

export function render(root, p, ctx) {
  const { t, copy } = ctx;
  const ri = Math.floor(t / 1.3) % RANA_TRIES.length, ki = Math.floor((t + 0.6) / 1.3) % KHALED_TRIES.length;
  const rana = person("rana", { look: "clash", x: 440, y: 1500, t, pose: "hold", facing: 1, tilt: Math.sin(t * 1.4) * 3,
    hanger: { kind: RANA_TRIES[ri][0], color: RANA_TRIES[ri][1] }, face: act(ctx, "rana", "worried", { look: [1, 0] }) });
  const khaled = person("khaled", { look: "clash", x: 420, y: 1500, t, pose: "hold", tilt: -Math.sin(t * 1.2) * 3,
    hanger: { kind: KHALED_TRIES[ki][0], color: KHALED_TRIES[ki][1] }, face: act(ctx, "khaled", t > 5.6 ? "frustrated" : "worried", { look: [1, -0.3] }) });
  const z = 1 + 0.04 * p;
  stageSvg(root, view(TOP, { x: 560, y: 730, z }, ranaRoom() + rana) + view(BOTTOM, { x: 540, y: 860, z }, khaledRoom() + khaled));
  const kh = ctx.voice("khaled-sigh");
  const speakingK = step(t, kh.at - 0.4, kh.at);
  dim(root, TOP, 0.35 * speakingK);
  dim(root, BOTTOM, 0.35 * (1 - speakingK) * step(t, 0, 0.01));
  divider(root, 960);
  marks(root, t, [[760, 330, 90], [880, 560, 70], [650, 700, 60]], ease.out(step(t, 0.3, 1)));
  marks(root, t, [[760, 1180, 80], [900, 1360, 64]], ease.out(step(t, 4.5, 5.5)));
  floatCard(root, { x: 60, y: 240, k: ease.out(step(t, 0.4, 0.9)), html: `<span style="font-size:40px">${copy.whatToWear}</span>` });
  floatCard(root, { x: 60, y: 1000, k: ease.out(step(t, kh.at - 0.3, kh.at + 0.2)), html: `<span style="font-size:40px">${copy.colourMatch}</span>` });
}
