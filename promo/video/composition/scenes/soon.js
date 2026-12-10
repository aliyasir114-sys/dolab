// Scene 8 (75–83 s): what comes after the pilot, under a "coming soon" badge: the stylist,
// virtual try-on and world fashion heritage, shown with Ali's photos (never app screens: not in the pilot).
import { el } from "../kit.js";
import { caption } from "../phone.js";
import { ease, step } from "../timeline.js";

const CARDS = [
  { key: "stylist", src: "supplied/3.png", x: 80, y: 600, w: 440, h: 400, r: -4, at: 0.04 },
  { key: "tryOn", src: "supplied/5.png", x: 560, y: 580, w: 440, h: 400, r: 4, at: 0.1 },
  { key: "heritage", src: "supplied/4.png", x: 250, y: 1080, w: 580, h: 300, r: -2, at: 0.16 },
];

function card(root, { src, x, y, w, h, r }, label, k) {
  const c = el("div", { position: "absolute", left: `${x}px`, top: `${y + (1 - k) * 600}px`, width: `${w}px`, background: "#F5F5F5", padding: "14px 14px 0",
    transform: `rotate(${r}deg)`, boxShadow: "0 30px 70px rgba(8,8,8,0.35)", opacity: String(k) });
  const img = el("img", { display: "block", width: `${w - 28}px`, height: `${h - 28}px`, objectFit: "cover" });
  img.src = src;
  c.appendChild(img);
  c.appendChild(el("div", { padding: "14px 6px 16px", fontSize: "34px", fontWeight: "700", color: "#080808" }, label));
  root.appendChild(c);
}

export function render(root, p, { copy, asset, dir }) {
  root.style.background = "#F5F5F5";
  caption(root, copy.soon, ease.out(step(p, 0.02, 0.1)), 300);
  // Reading order: the first card sits on the reading side (right in Arabic).
  for (const c of CARDS) {
    const x = dir === "rtl" ? 1080 - c.x - c.w : c.x;
    card(root, { ...c, x, r: dir === "rtl" ? -c.r : c.r, src: asset(c.src) }, copy[c.key], ease.out(step(p, c.at, c.at + 0.2)));
  }
  const b = ease.out(step(p, 0.36, 0.48));
  root.appendChild(el("div", { position: "absolute", left: "0", right: "0", top: "1150px", textAlign: "center" },
    `<span style="display:inline-block;padding:24px 64px;background:#080808;color:#F5F5F5;font-size:96px;font-weight:700;transform:rotate(-6deg) scale(${0.6 + 0.4 * b});opacity:${b};box-shadow:0 20px 60px rgba(8,8,8,0.4)">${copy.soonBadge}</span>`));
}
