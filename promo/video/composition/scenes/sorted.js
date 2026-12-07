// Scene 5 (35–50 s): the wardrobe grid, then the laundry and stored filters.
import { caption, phone } from "../phone.js";
import { ease, step } from "../timeline.js";

export function render(root, p, { copy, shots, taps }) {
  caption(root, copy.sorted, ease.out(step(p, 0.02, 0.08)));
  phone(root, {
    rise: ease.out(step(p, 0, 0.08)),
    layers: [{ name: "wardrobe-all", src: shots("wardrobe-all"), opacity: 1 },
      { name: "wardrobe-laundry", src: shots("wardrobe-laundry"), opacity: step(p, 0.34, 0.36) },
      { name: "wardrobe-stored", src: shots("wardrobe-stored"), opacity: step(p, 0.67, 0.69) }],
    tap: p < 0.5 ? (taps.laundry && { ...taps.laundry, k: step(p, 0.28, 0.4) }) : (taps.stored && { ...taps.stored, k: step(p, 0.61, 0.73) }),
  });
}
