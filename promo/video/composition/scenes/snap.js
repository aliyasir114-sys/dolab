// Scene 4 (18–35 s): "photograph your dress": the dress fills the screen in a viewfinder, the shutter fires,
// then the camera goes into the phone as the form fills in, the photo flies in, and the piece lands in the closet.
import { bg, card, cover, cut, el, stamp } from "../kit.js";
import { onStage, phone, shot } from "../phone.js";
import { ease, step } from "../timeline.js";

const FORM = { x: 195, y: 410, z: 1.75 };

function viewfinder(root, k) {
  const L = 150, T = 430, R = 930, B = 1400, s = 90, w = 8;
  for (const [x, y, sx, sy] of [[L, T, 1, 1], [R, T, -1, 1], [L, B, 1, -1], [R, B, -1, -1]]) {
    root.appendChild(el("div", { position: "absolute", left: `${sx > 0 ? x : x - s}px`, top: `${sy > 0 ? y : y - w}px`, width: `${s}px`, height: `${w}px`, background: "#F5F5F5", opacity: String(k) }));
    root.appendChild(el("div", { position: "absolute", left: `${sx > 0 ? x : x - w}px`, top: `${sy > 0 ? y : y - s}px`, width: `${w}px`, height: `${s}px`, background: "#F5F5F5", opacity: String(k) }));
  }
}

export function render(root, p, { copy, shots, photo, taps, manifest, t }) {
  bg(root, t);
  const dress = photo((manifest.find((e) => e.role === "snap") ?? manifest[0]).file);
  const c = cut(t, [18, 21.6, 26.4, 30.2, 35]);
  if (c.i === 0) {
    const shut = 20.3, shrink = ease.inOut(step(t, shut + 0.2, 21.5));
    if (t < shut + 0.2) {
      cover(root, dress, step(t, 18, shut), { from: 1.2, to: 1.08 });
      viewfinder(root, ease.out(step(t, 18.2, 18.6)));
    } else {
      card(root, dress, { x: 540, y: 900 - 60 * shrink, w: 1080 - 640 * shrink, h: 1350 - 800 * shrink, r: -5 * shrink });
    }
    stamp(root, copy.snapWord, ease.out(step(t, 18.9, 19.3)), { top: 260, out: step(t, 21.2, 21.5) });
    const flash = step(t, shut, shut + 0.06) * (1 - step(t, shut + 0.06, shut + 0.4));
    if (flash > 0) root.appendChild(el("div", { position: "absolute", inset: "0", background: "#F5F5F5", opacity: String(flash) }));
    return;
  }
  if (c.i === 1) {
    phone(root, {
      rise: ease.out(step(t, 21.6, 22.2)),
      layers: [{ name: "new-empty", src: shots("new-empty"), opacity: 1 },
        { name: "new-filled", src: shots("new-filled"), opacity: 1, reveal: ease.inOut(step(t, 22.4, 25.8)) }],
      cam: shot({ z: 1 }, FORM, ease.inOut(step(t, 21.8, 22.8))),
    });
    return;
  }
  if (c.i === 2) {
    // new-photo is captured scrolled down to the photo picker; its file summary stays hidden until the tap.
    const photosAt = taps.photos ?? { x: 329, y: 686 };
    const cam = shot({ x: 195, y: photosAt.y - 20, z: 1.6 }, { x: 195, y: photosAt.y - 60, z: 1.45 }, ease.inOut(step(t, 26.4, 30.2)));
    const shown = step(t, 28.1, 28.3);
    phone(root, {
      layers: [{ name: "new-photo", src: shots("new-photo"), opacity: 1 }],
      tap: { ...photosAt, k: step(t, 27.5, 28.2) }, cam,
      overlay: (screen, toPx) => {
        if (shown >= 1) return;
        const a = toPx(14, photosAt.y - 24), b = toPx(photosAt.x - 70, photosAt.y + 24);
        screen.appendChild(el("div", { position: "absolute", left: `${a.x}px`, top: `${a.y}px`, width: `${b.x - a.x}px`, height: `${b.y - a.y}px`, background: "#F5F5F5", opacity: String(1 - shown) }));
      },
    });
    // The captured dress flies into the picker.
    const f = ease.inOut(step(t, 26.7, 27.9));
    if (f > 0 && f < 1) {
      const p0 = onStage(photosAt.x, photosAt.y), land = { x: 540 + cam.z * (p0.x - cam.x), y: 860 + cam.z * (p0.y - cam.y) };
      card(root, dress, { x: 540 + (land.x - 540) * f, y: 520 + (land.y - 520) * f, w: 440 - 320 * f, h: 550 - 400 * f, r: -5 + 5 * f, opacity: 1 - step(f, 0.85, 1) });
    }
    return;
  }
  // The piece is in the closet: from the first tile back out to the whole phone.
  phone(root, {
    layers: [{ name: "wardrobe-all", src: shots("wardrobe-all"), opacity: 1 }],
    cam: shot({ x: 195, y: 620, z: 1.9 }, { z: 1 }, ease.inOut(step(t, 30.6, 33.6))),
  });
}
