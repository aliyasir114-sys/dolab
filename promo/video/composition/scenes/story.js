// Scene 6 (50–62 s): the item card; "I wore it today" adds one to its wear count.
import { el } from "../kit.js";
import { SCREEN_TOP, SCREEN_W, caption, phone } from "../phone.js";
import { ease, step } from "../timeline.js";

export function render(root, p, { copy, shots, taps }) {
  caption(root, copy.story, ease.out(step(p, 0.02, 0.08)));
  // Scroll so the wear count (the point of the scene) sits above the faded bottom of the phone.
  const visible = (1380 - SCREEN_TOP) / (SCREEN_W / 390);
  const scroll = taps.wearCount ? Math.max(0, Math.min(260, taps.wearCount.y + 40 - visible)) : 0;
  phone(root, {
    scroll,
    rise: ease.out(step(p, 0, 0.08)),
    layers: [{ name: "item", src: shots("item"), opacity: 1 }, { name: "item-worn", src: shots("item-worn"), opacity: step(p, 0.5, 0.53) }],
    tap: taps.wear ? { ...taps.wear, k: step(p, 0.42, 0.55) } : null,
  });
  // "+1" beside the wear count, on the side away from it; isolated LTR so RTL does not show "1+".
  const b = step(p, 0.56, 0.62), out = step(p, 0.9, 0.98);
  if (b > 0 && out < 1 && taps.wearCount) {
    const k = ease.out(b), scale = SCREEN_W / 390, left0 = (1080 - SCREEN_W) / 2;
    const cy = SCREEN_TOP + (taps.wearCount.y - scroll) * scale;
    const countX = left0 + taps.wearCount.x * scale;
    const bx = countX > 540 ? left0 + 60 : left0 + SCREEN_W - 230;
    const bubble = el("div", { position: "absolute", left: `${bx}px`, top: `${cy - 85}px`, width: "170px", height: "170px", borderRadius: "50%", background: "#080808",
      color: "#F5F5F5", fontFamily: "var(--font-en)", fontSize: "80px", fontWeight: "700", display: "flex", alignItems: "center", justifyContent: "center", direction: "ltr",
      transform: `scale(${0.4 + 0.6 * k})`, opacity: String(k * (1 - out)), boxShadow: "0 20px 50px rgba(8,8,8,0.35)" }, "+1");
    bubble.className = "plus-one";
    root.appendChild(bubble);
  }
}
