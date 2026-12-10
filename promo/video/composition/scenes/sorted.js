// Scene 5 (35–50 s): "everything in its place": the pieces fly into a grid, sort themselves into
// available / in the laundry / stored as each is named, then the real filters in the app, close up.
import { bg, card, cut, el } from "../kit.js";
import { phone, shot } from "../phone.js";
import { ease, step } from "../timeline.js";

const GROUPS = ["available", "laundry", "stored"];

export function render(root, p, { copy, dir, shots, photo, taps, manifest, t, voice }) {
  bg(root, t);
  const c = cut(t, [35, 41.0, 50]);
  if (c.i === 0) {
    const v = voice("sorted-m");
    // Grid slots (3 x 4) and group stacks (three columns, first one on the reading side).
    const col = (g) => { const i = GROUPS.indexOf(g); return dir === "rtl" ? 2 - i : i; };
    const named = GROUPS.map((_, i) => ease.out(step(v.k(t), [0.2, 0.3, 0.42][i], [0.25, 0.35, 0.47][i])));
    const counters = { available: 0, laundry: 0, stored: 0 };
    manifest.slice(0, 12).forEach((m, i) => {
      const gx = 200 + (i % 3) * 340, gy = 420 + Math.floor(i / 3) * 300;
      const at = 35.05 + i * 0.09, inK = ease.out(step(t, at, at + 0.35));
      const gi = GROUPS.indexOf(m.status);
      let x = gx, y = gy + (1 - inK) * 1400, r = 0, opacity = inK, s = 1;
      if (gi < 0) opacity *= 1 - step(t, 37.2, 37.6); // repair: not one of the three named
      else {
        const n = counters[m.status]++, go = ease.inOut(step(named[gi], 0, 1));
        x += (200 + col(m.status) * 340 - gx) * go; y += (780 + n * 70 - gy) * go; r = ((n % 2 ? 1 : -1) * (3 + n)) * go; s = 1 - 0.05 * go;
      }
      if (opacity > 0) card(root, photo(m.file), { x, y, w: 290, h: 280, r, opacity, s });
    });
    GROUPS.forEach((g, i) => {
      const k = named[i];
      if (k > 0) root.appendChild(el("div", { position: "absolute", left: `${200 + col(g) * 340 - 160}px`, width: "320px", top: "470px", textAlign: "center",
        fontSize: "58px", fontWeight: "700", color: "#F5F5F5", opacity: String(k), transform: `translateY(${(1 - k) * 30}px)` }, copy.statuses[i]));
    });
    return;
  }
  // The app: the status filters, close enough to read, tapped one after the other.
  const chips = { x: 195, y: 380, z: 1.8 }, wide = { x: 195, y: 520, z: 1.35 };
  phone(root, {
    rise: ease.out(step(t, 41.0, 41.6)),
    layers: [{ name: "wardrobe-all", src: shots("wardrobe-all"), opacity: 1 },
      { name: "wardrobe-laundry", src: shots("wardrobe-laundry"), opacity: step(t, 43.9, 44.0) },
      { name: "wardrobe-stored", src: shots("wardrobe-stored"), opacity: step(t, 46.9, 47.0) }],
    tap: t < 45.5 ? (taps.laundry && { ...taps.laundry, k: step(t, 43.4, 44.3) }) : (taps.stored && { ...taps.stored, k: step(t, 46.4, 47.3) }),
    cam: shot(chips, wide, ease.inOut(step(t, 47.6, 49.6))),
  });
}
