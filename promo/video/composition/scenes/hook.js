// Scene 1 (0–4 s): the hook, word by word, black on white.
import { el, words } from "../kit.js";
import { ease, step } from "../timeline.js";

export function render(root, p, { copy }) {
  const box = el("div", { position: "absolute", left: "90px", right: "90px", top: "620px", fontSize: "128px", fontWeight: "700", lineHeight: "1.2", color: "#080808" }, words(copy.hook));
  root.appendChild(box);
  const ws = [...box.querySelectorAll(".word")];
  ws.forEach((w, i) => {
    const a = 0.02 + i * 0.1, k = ease.out(step(p, a, a + 0.08));
    w.style.opacity = String(k);
    w.style.transform = `translateY(${(1 - k) * 60}px)`;
  });
  // The question lands: the last words turn into a black block on the final beat.
  const hit = step(p, 0.86, 0.9);
  if (hit > 0) {
    const last = ws.slice(-2);
    for (const w of last) { w.style.background = "#080808"; w.style.color = "#F5F5F5"; w.style.padding = "0 12px"; }
  }
  root.style.transform = `scale(${1 + 0.03 * p})`;
}
