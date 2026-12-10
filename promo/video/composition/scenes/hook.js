// Scene 1 (0–4 s): clothes rain down into a pile while "your closet is full…" lands word by word;
// on "…and nothing to wear?" the pile drains to grey and the question takes the screen.
import { bg, card, el, words } from "../kit.js";
import { ease, step } from "../timeline.js";

// Where each piece lands: spread over the middle of the frame, rotated (fixed, so every frame is the same).
const SPOTS = [[540, 900, -8], [330, 760, 12], [760, 720, -14], [420, 1120, 6], [700, 1080, 16], [250, 1000, -18],
  [830, 960, 9], [560, 640, 4], [380, 520, -10], [720, 470, 14], [520, 1260, -5], [800, 1260, 11]];

export function render(root, p, { copy, manifest, photo, t }) {
  bg(root, t);
  const [first, second] = copy.hook.split(/(?<=…) /);
  const q = ease.inOut(step(t, 2.1, 2.5)); // the question lands
  manifest.slice(0, 12).forEach((m, i) => {
    const [x, y, r] = SPOTS[i], at = 0.12 + i * 0.13, k = ease.out(step(t, at, at + 0.28));
    if (k <= 0) return;
    card(root, photo(m.file), { x, y: y - (1 - k) * 1300, w: 330, r: r * (0.4 + 0.6 * k), grey: q, s: 1 - 0.06 * q, opacity: 1 - 0.65 * q });
  });
  const top = el("div", { position: "absolute", left: "70px", right: "70px", top: "250px", fontSize: "120px", fontWeight: "700", lineHeight: "1.15",
    color: "#F5F5F5", textShadow: "0 8px 40px rgba(0,0,0,0.7)" }, words(first));
  root.appendChild(top);
  [...top.querySelectorAll(".word")].forEach((w, i) => {
    const k = ease.out(step(t, 0.3 + i * 0.45, 0.6 + i * 0.45));
    w.style.opacity = String(k);
    w.style.transform = `translateY(${(1 - k) * 50}px)`;
  });
  const mid = el("div", { position: "absolute", left: "70px", right: "70px", top: "760px", fontSize: "132px", fontWeight: "700", lineHeight: "1.2",
    color: "#F5F5F5", textAlign: "center" }, words(second));
  root.appendChild(mid);
  const ws = [...mid.querySelectorAll(".word")];
  ws.forEach((w, i) => {
    const k = ease.out(step(t, 2.2 + i * 0.22, 2.42 + i * 0.22));
    w.style.opacity = String(k);
    w.style.transform = `scale(${1.3 - 0.3 * k})`;
  });
  if (t >= 3.2) for (const w of ws.slice(-2)) Object.assign(w.style, { background: "#F5F5F5", color: "#080808", padding: "0 14px" });
}
