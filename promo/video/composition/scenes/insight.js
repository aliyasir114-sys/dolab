// Scene 7 (62–75 s): the dashboard, read up close: how much of the closet is worn, the statuses, the colours.
import { bg, cut } from "../kit.js";
import { phone, shot } from "../phone.js";
import { ease, step } from "../timeline.js";

// Scroll to the end of the dashboard's content, at most 900 CSS px.
export const dashScroll = (taps) => Math.max(0, Math.min(900, (taps.dashboardHeight ?? 1744) - 844));

export function render(root, p, { shots, taps, t }) {
  bg(root, t);
  const max = dashScroll(taps);
  const c = cut(t, [62, 66, 70, 75]);
  // Scroll and camera move together, so the part being talked about stays in the middle.
  const usage = { x: 195, y: 392, z: 1.85 }, statuses = { x: 195, y: 770, z: 1.55, scroll: Math.min(350, max) }, colours = { x: 195, y: 1180, z: 1.6, scroll: max };
  let scroll, cam;
  if (c.i === 0) { scroll = 0; cam = shot({ z: 1 }, usage, ease.inOut(step(t, 62.2, 63.2))); }
  else if (c.i === 1) { const k = ease.inOut(step(t, 66, 67)); scroll = statuses.scroll * k; cam = shot({ ...usage, scroll: 0 }, statuses, k); }
  else { const k = ease.inOut(step(t, 70, 71)); scroll = statuses.scroll + (max - statuses.scroll) * k; cam = t < 73 ? shot(statuses, colours, k) : shot(colours, { z: 1 }, ease.inOut(step(t, 73, 74.6))); }
  phone(root, { rise: ease.out(step(t, 62, 62.5)), layers: [{ name: "dashboard", src: shots("dashboard"), opacity: 1 }], scroll, cam });
}
