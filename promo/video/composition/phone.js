// A phone showing captured screens (1170x2532 at 3x, i.e. 390x844 CSS px).
import { el } from "./kit.js";

export const SCREEN_W = 640;
const SCALE = SCREEN_W / 390; // CSS px of the screenshot -> stage px
export const SCREEN_H = Math.round(844 * SCALE);

/**
 * layers: [{ name, src, opacity }] drawn bottom to top; the top visible one names the phone (data-shot).
 * scroll: CSS px of the screenshot scrolled up (for full-page shots). tap: { x, y, k } in CSS px, k in [0,1].
 */
export const SCREEN_TOP = 440 + 22; // stage y of the screen's top edge when the phone is in place
// The phone fades out above the bottom 420 px, which the platforms' UI covers (spec §5).
const FADE_FROM = 1400, FADE_TO = 1495;

export function phone(root, { layers, scroll = 0, tap = null, top = 440, rise = 1, tilt = 0 }) {
  const y = top + (1 - rise) * 900;
  const mask = `linear-gradient(to bottom, #000 ${FADE_FROM - y}px, transparent ${FADE_TO - y}px)`;
  const frame = el("div", {
    position: "absolute", left: `${(1080 - SCREEN_W - 44) / 2}px`, top: `${y}px`, padding: "22px",
    maskImage: mask, webkitMaskImage: mask,
    background: "#161616", borderRadius: "96px", boxShadow: "0 40px 90px rgba(8,8,8,0.35), inset 0 0 0 3px #2A2A2A",
    transform: `rotate(${tilt}deg)`,
  });
  frame.className = "phone";
  const visible = layers.filter((l) => l.opacity > 0.5);
  frame.dataset.shot = (visible.at(-1) ?? layers[0]).name;
  frame.dataset.scroll = String(Math.round(scroll));
  const screen = el("div", { position: "relative", width: `${SCREEN_W}px`, height: `${SCREEN_H}px`, overflow: "hidden", borderRadius: "74px", background: "#F5F5F5" });
  for (const l of layers) {
    if (l.opacity <= 0) continue;
    const img = el("img", { position: "absolute", left: "0", top: `${-scroll * SCALE}px`, width: `${SCREEN_W}px`, opacity: String(l.opacity) });
    img.src = l.src;
    screen.appendChild(img);
  }
  if (tap && tap.k > 0 && tap.k < 1) {
    const r = 30 + 70 * tap.k;
    screen.appendChild(el("div", { position: "absolute", left: `${tap.x * SCALE - r}px`, top: `${(tap.y - scroll) * SCALE - r}px`, width: `${2 * r}px`, height: `${2 * r}px`,
      borderRadius: "50%", border: "6px solid #080808", background: "rgba(8,8,8,0.12)", opacity: String(1 - tap.k) }));
  }
  frame.appendChild(screen);
  root.appendChild(frame);
  return frame;
}

/** A caption above the phone: up to two lines, the second one grey. */
export function caption(root, text, k = 1, maxHeight = 180) {
  const parts = text.split(/(?<=[.:؟?…]) /);
  const box = el("div", { position: "absolute", left: "90px", right: "90px", top: "240px", fontSize: "64px", fontWeight: "700", lineHeight: "1.25",
    opacity: String(k), transform: `translateY(${(1 - k) * 30}px)` });
  box.className = "caption-app";
  box.innerHTML = `<div>${parts[0]}</div>${parts[1] ? `<div style="color:#5E5E5E">${parts.slice(1).join(" ")}</div>` : ""}`;
  root.appendChild(box);
  // Fit above what follows (two lines by default): long English lines shrink.
  for (let size = 64; box.offsetHeight > maxHeight && size > 40; size -= 4) box.style.fontSize = `${size - 4}px`;
  return box;
}
