// Scene 4 (18–35 s): add an item: empty form, filled form, then the photo goes in.
import { el } from "../kit.js";
import { caption, phone } from "../phone.js";
import { ease, step } from "../timeline.js";

export function render(root, p, { copy, shots, asset, taps, manifest }) {
  caption(root, copy.snap, ease.out(step(p, 0.02, 0.08)));
  const filled = step(p, 0.3, 0.34), photo = step(p, 0.66, 0.7);
  phone(root, {
    rise: ease.out(step(p, 0, 0.08)),
    layers: [{ name: "new-empty", src: shots("new-empty"), opacity: 1 }, { name: "new-filled", src: shots("new-filled"), opacity: filled },
      { name: "new-photo", src: shots("new-photo"), opacity: photo }],
    tap: taps.photos ? { ...taps.photos, k: step(p, 0.56, 0.66) } : null,
  });
  // The dress's photo flies into the phone just before it appears in the form.
  const f = step(p, 0.48, 0.68);
  if (f > 0 && f < 1) {
    const k = ease.inOut(f);
    const card = el("img", { position: "absolute", width: `${380 - 260 * k}px`, left: `${120 + 300 * k}px`, top: `${1180 - 300 * k}px`, borderRadius: "20px",
      boxShadow: "0 24px 60px rgba(8,8,8,0.3)", transform: `rotate(${-8 + 8 * k}deg)`, opacity: String(1 - step(f, 0.85, 1)) });
    card.src = asset(`photos/${(manifest.find((e) => e.role === "snap") ?? manifest[0]).file}`);
    root.appendChild(card);
  }
}
