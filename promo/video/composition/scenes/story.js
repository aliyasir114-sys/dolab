// Scene 6 (50–62 s): "wore your shirt today?": the shirt fills the screen, then the camera is on the
// "I wore it today" button as it is tapped, and on the wear count as it goes up by one.
import { bg, cover, cut, el } from "../kit.js";
import { phone, shot } from "../phone.js";
import { ease, step } from "../timeline.js";

export function render(root, p, { shots, photo, taps, manifest, t }) {
  bg(root, t);
  const c = cut(t, [50, 52.6, 62]);
  if (c.i === 0) {
    cover(root, photo((manifest.find((e) => e.role === "story") ?? manifest[0]).file), c.k, { from: 1.08, to: 1.22 });
    return;
  }
  const wear = taps.wear ?? { x: 319, y: 422 }, count = taps.wearCount ?? { x: 339, y: 723 };
  const onButton = { ...wear, z: 2.0 }, onCount = { x: count.x > 195 ? count.x - 90 : count.x + 90, y: count.y, z: 2.0 };
  const cam = t < 56.2 ? shot({ z: 1.2, x: 195, y: 480 }, onButton, ease.inOut(step(t, 52.6, 53.4)))
    : t < 59.6 ? shot(onButton, onCount, ease.inOut(step(t, 56.2, 57.0))) : shot(onCount, { z: 1.15, x: 195, y: 560 }, ease.inOut(step(t, 59.6, 61.4)));
  const b = step(t, 56.9, 57.3), out = step(t, 60.6, 61.2);
  phone(root, {
    layers: [{ name: "item", src: shots("item"), opacity: 1 }, { name: "item-worn", src: shots("item-worn"), opacity: step(t, 54.4, 54.6) }],
    tap: { ...wear, k: step(t, 53.7, 54.6) },
    cam,
    // "+1" beside the wear count, on the side away from it; isolated LTR so RTL does not show "1+".
    overlay: (screen, toPx) => {
      if (b <= 0 || out >= 1) return;
      const k = ease.out(b), at = toPx(count.x > 195 ? count.x - 150 : count.x + 150, count.y);
      const bubble = el("div", { position: "absolute", left: `${at.x - 60}px`, top: `${at.y - 60}px`, width: "120px", height: "120px", borderRadius: "50%",
        background: "#080808", color: "#F5F5F5", fontFamily: "var(--font-en)", fontSize: "60px", fontWeight: "700", display: "flex", alignItems: "center",
        justifyContent: "center", direction: "ltr", transform: `scale(${0.4 + 0.6 * k})`, opacity: String(k * (1 - out)), boxShadow: "0 14px 40px rgba(8,8,8,0.35)" }, "+1");
      bubble.className = "plus-one";
      screen.appendChild(bubble);
    },
  });
}
