// Scene 7 (62–75 s): the dashboard, scrolled from the top down.
import { caption, phone } from "../phone.js";
import { ease, step } from "../timeline.js";

// Scroll to the end of the dashboard's content, at most 900 CSS px.
export const dashScroll = (taps) => Math.max(0, Math.min(900, (taps.dashboardHeight ?? 1744) - 844));

export function render(root, p, { copy, shots, taps }) {
  caption(root, copy.insight, ease.out(step(p, 0.02, 0.08)));
  phone(root, {
    rise: ease.out(step(p, 0, 0.08)),
    layers: [{ name: "dashboard", src: shots("dashboard"), opacity: 1 }],
    scroll: dashScroll(taps) * ease.inOut(step(p, 0.18, 0.88)),
  });
}
