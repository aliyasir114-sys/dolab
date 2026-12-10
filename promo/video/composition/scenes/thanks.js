// Scene 8 (83–85 s): Rana and Khaled together, their boxes at their feet: "Thank you, DOLAB!"
import { bg, stamp } from "../kit.js";
import { box, person } from "../people.js";
import { stageSvg } from "../world.js";
import { act } from "../story.js";
import { ease, step } from "../timeline.js";

export function render(root, p, ctx) {
  const { t, copy } = ctx;
  bg(root, t);
  const jump = Math.max(0, Math.sin((t - 83.3) * 7)) * 18 * step(t, 83.3, 83.5) * (1 - step(t, 84.6, 85));
  stageSvg(root, box(250, 1460, 0.7) + box(830, 1460, 0.7) +
    person("khaled", { look: "date", x: 700, y: 1500 - jump, s: 0.95, t, pose: "cheer", face: act(ctx, "khaled", "excited") }) +
    person("rana", { look: "date", x: 380, y: 1500 - jump, s: 0.92, t, pose: "cheer", face: act(ctx, "rana", "excited") }));
  stamp(root, copy.thanks, ease.out(step(t, 83.3, 83.6)), { top: 250, size: 110 });
}
