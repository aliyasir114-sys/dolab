// Scene 2 (4–12 s): three fast cuts on a packed closet (Ali's photos 1 and 2): "same pieces every day",
// "the rest, forgotten" as the picture drains to grey, then the point, big, in the middle.
import { bg, cover, cut, el, shade } from "../kit.js";
import { ease, step } from "../timeline.js";

function line(root, text, k, { top, size = 84, color = "#F5F5F5", align = "start" }) {
  const d = el("div", { position: "absolute", left: "80px", right: "80px", top: `${top}px`, fontSize: `${size}px`, fontWeight: "700", lineHeight: "1.25",
    color, textAlign: align, opacity: String(k), transform: `translateY(${(1 - k) * 36}px)`, textShadow: "0 6px 30px rgba(0,0,0,0.6)" }, text);
  root.appendChild(d);
  return d;
}

export function render(root, p, { copy, asset, t, voice }) {
  bg(root, t);
  const c = cut(t, [4, 6.6, 9.0, 12]);
  const [a, b] = copy.problem.split(/(?<=\.) /);
  if (c.i === 0) {
    cover(root, asset("supplied/1.webp"), c.k, { from: 1.05, to: 1.2 });
    shade(root, "top", 760);
    line(root, a, ease.out(step(t, 4.3, 4.7)), { top: 260 });
  } else if (c.i === 1) {
    const grey = ease.inOut(step(t, 7.4, 8.4));
    cover(root, asset("supplied/2.webp"), c.k, { from: 1.25, to: 1.08, grey, dim: 0.45 * grey });
    shade(root, "top", 760);
    line(root, a, 1, { top: 260 });
    line(root, b, ease.out(step(t, 7.3, 7.7)), { top: 370, color: "#A8A8A8" });
  } else {
    cover(root, asset("supplied/2.webp"), c.k, { from: 1.5, to: 1.62, grey: 1, dim: 0.7, x: 30, y: 60 });
    const w = voice("problem-w");
    const [x, y] = copy.forgotten.split("|");
    line(root, x, ease.out(step(t, w.at, w.at + 0.35)), { top: 600, size: 92, align: "center" });
    const k2 = ease.out(step(w.k(t), 0.42, 0.52));
    const second = line(root, y, k2, { top: 880, size: 92, align: "center" });
    if (k2 >= 1) second.innerHTML = `<span style="background:#F5F5F5;color:#080808;padding:0 18px">${y}</span>`;
  }
}
