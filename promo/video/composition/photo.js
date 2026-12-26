// The photo cut: Ali's stills of Rana, Khaled, Lamees and the courier, made in Gemini from the prompts in
// gemini-prompts.md (same faces in every shot), with our own camera moves, shading and cards.
import { el } from "./kit.js";
import { ease, step } from "./timeline.js";

/** Natural size of the stills, in pixels: all are 9:16. */
const sizeOf = () => [756, 1344];
const src = (name) => `/promo/video/assets/supplied/ai/${name}.jpg`;
const r1 = (v) => Math.round(v * 10) / 10;

/** A camera on a plate: the image point (cx, cy) at the centre of the frame, at zoom z (1 = just covers the frame). */
export const cam = (cx, cy, z = 1) => ({ cx, cy, z });

/** Ease from camera a to camera b as k goes 0..1. */
export function move(a, b, k) {
  const e = ease.inOut(Math.min(Math.max(k, 0), 1));
  return { cx: a.cx + (b.cx - a.cx) * e, cy: a.cy + (b.cy - a.cy) * e, z: a.z + (b.z - a.z) * e };
}

/** Camera along keyframes [[t, cam], ...], easing over `len` seconds after each keyframe time. */
export function track(t, keys, len = 0.8) {
  let c = keys[0][1];
  for (let i = 1; i < keys.length; i++) c = move(c, keys[i][1], step(t, keys[i][0], keys[i][0] + len));
  return c;
}

/**
 * Draw a plate into rect [x, y, w, h] through camera c, clipped to the rect; the image always covers it.
 * Returns map(px, py): where an image point lands on the stage, to pin cards to things in the photo.
 */
export function plate(root, name, { rect = [0, 0, 1080, 1920], c = null, blur = 0, dim = 0, cls = "" } = {}) {
  const [x, y, w, h] = rect, [iw, ih] = sizeOf(name);
  const cv = c ?? cam(iw / 2, ih / 2, 1);
  const s = Math.max(w / iw, h / ih) * Math.max(1, cv.z);
  const left = Math.min(0, Math.max(w - iw * s, w / 2 - cv.cx * s)), top = Math.min(0, Math.max(h - ih * s, h / 2 - cv.cy * s));
  const box = el("div", { position: "absolute", left: `${x}px`, top: `${y}px`, width: `${w}px`, height: `${h}px`, overflow: "hidden", background: "#080808" });
  box.className = `plate ${cls}`.trim();
  box.dataset.plate = name;
  const img = el("img", { position: "absolute", left: `${r1(left)}px`, top: `${r1(top)}px`, width: `${r1(iw * s)}px`, height: `${r1(ih * s)}px`, maxWidth: "none",
    ...(blur ? { filter: `blur(${blur}px)`, transform: "scale(1.08)" } : {}) });
  img.src = src(name);
  box.appendChild(img);
  if (dim > 0) box.appendChild(el("div", { position: "absolute", inset: "0", background: `rgba(8,8,8,${dim})` }));
  root.appendChild(box);
  return (px, py) => [x + left + px * s, y + top + py * s];
}

/** Dark gradients at the top and bottom of a rect: our cards and subtitles stay readable over any photo. */
export function shade(root, [x, y, w, h] = [0, 0, 1080, 1920], { top = 300, bottom = 540, a = 0.62 } = {}) {
  if (top) root.appendChild(el("div", { position: "absolute", left: `${x}px`, top: `${y}px`, width: `${w}px`, height: `${top}px`,
    background: `linear-gradient(rgba(8,8,8,${a}), rgba(8,8,8,0))` }));
  if (bottom) root.appendChild(el("div", { position: "absolute", left: `${x}px`, top: `${y + h - bottom}px`, width: `${w}px`, height: `${bottom}px`,
    background: `linear-gradient(rgba(8,8,8,0), rgba(8,8,8,${a + 0.1}))` }));
}

/** A soft edge vignette, the finishing touch on every photo. */
export function vignette(root, a = 0.35) {
  root.appendChild(el("div", { position: "absolute", inset: "0", pointerEvents: "none",
    background: `radial-gradient(ellipse 80% 70% at 50% 48%, rgba(8,8,8,0) 55%, rgba(8,8,8,${a}) 100%)` }));
}

/** Voice bars for a call card: heights follow the speaker's recorded voice. */
export function bars(level, n = 9) {
  return Array.from({ length: n }, (_, i) => {
    const h = 8 + 44 * level * (0.45 + 0.55 * Math.abs(Math.sin(i * 1.9 + level * 7)));
    return `<span style="display:inline-block;width:8px;height:${r1(h)}px;margin:0 4px;border-radius:4px;background:#F5F5F5;vertical-align:middle"></span>`;
  }).join("");
}

/** A shot: a plate pushed in slowly over [t0, t1], from zoom z0 to z1 around image point (cx, cy). */
export function shot(root, name, t, t0, t1, { cx = 378, cy = 672, z0 = 1.0, z1 = 1.08, rect, cls } = {}) {
  const k = Math.min(Math.max((t - t0) / Math.max(0.01, t1 - t0), 0), 1);
  return plate(root, name, { rect, cls, c: cam(cx, cy, z0 + (z1 - z0) * k) });
}

/** A cross-fade in from black over `len` seconds after t0. */
export function fadeIn(root, t, t0, len = 0.4) {
  const k = 1 - step(t, t0, t0 + len);
  if (t >= t0 && k > 0) root.appendChild(el("div", { position: "absolute", inset: "0", background: "#080808", opacity: String(k) }));
}
