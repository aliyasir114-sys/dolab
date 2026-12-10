// Scene 8 (75–83 s): what comes after the pilot, under "coming soon": the stylist, virtual try-on and world
// fashion heritage, each one big as it is named, shown with Ali's photos (never app screens: not in the pilot).
import { bg, el, stamp } from "../kit.js";
import { ease, step } from "../timeline.js";

const CARDS = [{ key: "stylist", src: "supplied/3.png", line: "soon-m" }, { key: "tryOn", src: "supplied/5.png", line: "soon-w" }, { key: "heritage", src: "supplied/4.png", line: "soon-m2" }];

export function render(root, p, { copy, asset, dir, t, voice }) {
  bg(root, t);
  stamp(root, copy.soonBadge, ease.out(step(t, 75.0, 75.4)), { top: 250, size: 104, invert: true });
  const sgn = dir === "rtl" ? 1 : -1; // cards come in from the reading side and leave on the other
  CARDS.forEach((c, i) => {
    const v = voice(c.line), next = CARDS[i + 1] ? voice(CARDS[i + 1].line) : null;
    const inK = ease.out(step(t, v.at - 0.3, v.at + 0.25)), outK = next ? ease.inOut(step(t, next.at - 0.3, next.at + 0.2)) : 0;
    // Big in the middle while named; then it shrinks into a row of three below.
    const big = { x: 540, y: 800, w: 720, h: 680, r: sgn * -2 }, small = { x: 540 + sgn * (1 - i) * 290, y: 1340, w: 250, h: 150, r: sgn * (i - 1) * 4 };
    const from = { ...big, x: 540 + sgn * 1100 };
    const g = (a, b, k) => a + (b - a) * k;
    const pos = outK > 0 ? Object.fromEntries(Object.keys(big).map((k2) => [k2, g(big[k2], small[k2], outK)])) : Object.fromEntries(Object.keys(big).map((k2) => [k2, g(from[k2], big[k2], inK)]));
    const card = el("div", { position: "absolute", left: `${pos.x - pos.w / 2}px`, top: `${pos.y - pos.h / 2}px`, width: `${pos.w}px`, background: "#F5F5F5",
      padding: `${pos.w / 40}px ${pos.w / 40}px 0`, transform: `rotate(${pos.r}deg)`, boxShadow: "0 40px 90px rgba(0,0,0,0.55)", opacity: String(inK > 0 ? 1 : 0) });
    const img = el("img", { display: "block", width: "100%", height: `${pos.h}px`, objectFit: "cover" });
    img.src = asset(c.src);
    card.appendChild(img);
    card.appendChild(el("div", { padding: `${pos.w / 40}px 4px ${pos.w / 30}px`, fontSize: `${Math.max(22, pos.w / 13)}px`, fontWeight: "700", color: "#080808", whiteSpace: "nowrap" }, copy[c.key]));
    root.appendChild(card);
  });
}
