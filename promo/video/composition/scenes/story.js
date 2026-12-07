// Scene 6 (50–62 s): the item card; "I wore it today" adds one to its wear count.
import { el } from "../kit.js";
import { caption, phone } from "../phone.js";
import { ease, step } from "../timeline.js";

export function render(root, p, { copy, shots, taps }) {
  caption(root, copy.story, ease.out(step(p, 0.02, 0.08)));
  phone(root, {
    rise: ease.out(step(p, 0, 0.08)),
    layers: [{ name: "item", src: shots("item"), opacity: 1 }, { name: "item-worn", src: shots("item-worn"), opacity: step(p, 0.5, 0.53) }],
    tap: taps.wear ? { ...taps.wear, k: step(p, 0.42, 0.55) } : null,
  });
  const b = step(p, 0.56, 0.62), out = step(p, 0.9, 0.98);
  if (b > 0 && out < 1) {
    const k = ease.out(b);
    root.appendChild(el("div", { position: "absolute", left: "740px", top: "1240px", width: "190px", height: "190px", borderRadius: "50%", background: "#080808",
      color: "#F5F5F5", fontFamily: "var(--font-en)", fontSize: "88px", fontWeight: "700", display: "flex", alignItems: "center", justifyContent: "center",
      transform: `scale(${0.4 + 0.6 * k})`, opacity: String(k * (1 - out)), boxShadow: "0 20px 50px rgba(8,8,8,0.35)" }, "+1"));
  }
}
