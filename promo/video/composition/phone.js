// A phone showing captured screens (1170x2532 at 3x, i.e. 390x844 CSS px), filmed by a camera that can push in
// on any point of the screen so the app reads at phone size.
import { el } from "./kit.js";

export const SCREEN_W = 640;
export const SCALE = SCREEN_W / 390; // CSS px of the screenshot -> stage px
export const SCREEN_H = Math.round(844 * SCALE);
export const SCREEN_TOP = 440 + 22; // stage y of the screen's top edge when the phone is in place
const LEFT0 = (1080 - SCREEN_W) / 2;
// The phone fades out above the bottom 420 px, which the platforms' UI covers (spec §5); the fade is in stage
// coordinates, so it holds whatever the camera does.
const FADE_FROM = 1400, FADE_TO = 1495;
// Where the camera puts the point it looks at.
export const TARGET = { x: 540, y: 860 };

/** Stage position of a screenshot point (CSS px) with the phone in place and the camera wide. */
export const onStage = (x, y, scroll = 0) => ({ x: LEFT0 + x * SCALE, y: SCREEN_TOP + (y - scroll) * SCALE });

/**
 * A camera state: zoom z looking at screenshot point (x, y) in CSS px. Wide is { z: 1 } (no move).
 * Blend two states with k in [0, 1].
 */
export function shot(a, b = a, k = 0) {
  const f = (s) => (s.x == null ? { z: s.z ?? 1, ...TARGET, wide: true } : { z: s.z, ...onStage(s.x, s.y, s.scroll ?? 0) });
  const A = f(a), B = f(b);
  return { z: A.z + (B.z - A.z) * k, x: A.x + (B.x - A.x) * k, y: A.y + (B.y - A.y) * k };
}

/**
 * layers: [{ name, src, opacity, reveal }] drawn bottom to top; the top visible one names the phone (data-shot).
 * reveal (0..1) uncovers a layer top-down, like a form filling in.
 * scroll: CSS px of the screenshot scrolled up. tap: { x, y, k } in CSS px, k in [0,1].
 * cam: a shot() state. overlay(screen, toPx): draw extra things in screenshot coordinates.
 */
export function phone(root, { layers, scroll = 0, tap = null, top = 440, rise = 1, tilt = 0, cam = null, overlay = null }) {
  const y = top + (1 - rise) * 900;
  const mask = `linear-gradient(to bottom, #000 ${FADE_FROM}px, transparent ${FADE_TO}px)`;
  const outer = el("div", { position: "absolute", inset: "0", maskImage: mask, webkitMaskImage: mask });
  const c = cam ?? { z: 1, ...TARGET };
  const camera = el("div", { position: "absolute", inset: "0", transformOrigin: "0 0",
    transform: `translate(${TARGET.x - c.z * c.x}px, ${TARGET.y - c.z * c.y}px) scale(${c.z})` });
  camera.className = "camera";
  const frame = el("div", {
    position: "absolute", left: `${LEFT0 - 22}px`, top: `${y}px`, padding: "22px",
    background: "#1C1C1C", borderRadius: "96px",
    boxShadow: "0 50px 120px rgba(0,0,0,0.6), 0 0 0 3px #3A3A3A, 0 0 160px rgba(245,245,245,0.07)",
    transform: `rotate(${tilt}deg)`,
  });
  frame.className = "phone";
  const visible = layers.filter((l) => l.opacity > 0.5 && (l.reveal == null || l.reveal > 0.5));
  frame.dataset.shot = (visible.at(-1) ?? layers[0]).name;
  frame.dataset.scroll = String(Math.round(scroll));
  frame.dataset.zoom = String(Math.round(c.z * 100) / 100);
  const screen = el("div", { position: "relative", width: `${SCREEN_W}px`, height: `${SCREEN_H}px`, overflow: "hidden", borderRadius: "74px", background: "#F5F5F5" });
  for (const l of layers) {
    if (l.opacity <= 0 || l.reveal === 0) continue;
    const img = el("img", { position: "absolute", left: "0", top: `${-scroll * SCALE}px`, width: `${SCREEN_W}px`, opacity: String(l.opacity) });
    if (l.reveal != null && l.reveal < 1) img.style.clipPath = `inset(0 0 ${(1 - l.reveal) * 100}% 0)`;
    img.src = l.src;
    screen.appendChild(img);
  }
  const toPx = (x, yy) => ({ x: x * SCALE, y: (yy - scroll) * SCALE });
  if (tap && tap.k > 0 && tap.k < 1) {
    const r = 30 + 70 * tap.k, p = toPx(tap.x, tap.y);
    screen.appendChild(el("div", { position: "absolute", left: `${p.x - r}px`, top: `${p.y - r}px`, width: `${2 * r}px`, height: `${2 * r}px`,
      borderRadius: "50%", border: "6px solid #080808", background: "rgba(8,8,8,0.12)", opacity: String(1 - tap.k) }));
  }
  if (overlay) overlay(screen, toPx);
  frame.appendChild(screen);
  camera.appendChild(frame);
  outer.appendChild(camera);
  root.appendChild(outer);
  return frame;
}

/** A caption above the phone: up to two lines, the second one grey. */
export function caption(root, text, k = 1, maxHeight = 180, color = "#080808") {
  const parts = text.split(/(?<=[.:؟?…]) /);
  const box = el("div", { position: "absolute", left: "90px", right: "90px", top: "240px", fontSize: "64px", fontWeight: "700", lineHeight: "1.25",
    color, opacity: String(k), transform: `translateY(${(1 - k) * 30}px)` });
  box.className = "caption-app";
  box.innerHTML = `<div>${parts[0]}</div>${parts[1] ? `<div style="color:#858585">${parts.slice(1).join(" ")}</div>` : ""}`;
  root.appendChild(box);
  for (let size = 64; box.offsetHeight > maxHeight && size > 40; size -= 4) box.style.fontSize = `${size - 4}px`;
  return box;
}
