// Small helpers the story scenes share: faces that speak with the voice, flashes, dimmed panels, floating marks.
import { el } from "./kit.js";
import { step } from "./timeline.js";

/** A face for `who`: the mood, the mouth opened by the recorded voice, anything else in extra. */
export const act = (ctx, who, mood, extra = {}) => ({ mood, talk: ctx.mouth(who), ...extra });

/** A white flash for a cut on a beat (whoosh): strongest at t0, gone after len seconds. */
export function flash(root, t, t0, len = 0.35, a = 0.9) {
  const k = 1 - step(t, t0, t0 + len);
  if (t < t0 || k <= 0) return;
  root.appendChild(el("div", { position: "absolute", inset: "0", background: "#F5F5F5", opacity: String(a * k) }));
}

/** Darken a rectangle of the stage (the panel that is not speaking). */
export function dim(root, [x, y, w, h], a) {
  if (a <= 0.01) return;
  root.appendChild(el("div", { position: "absolute", left: `${x}px`, top: `${y}px`, width: `${w}px`, height: `${h}px`, background: `rgba(8,8,8,${a})` }));
}

/** Question marks drifting over the clothes: the confusion before DOLAB. */
export function marks(root, t, spots, k = 1) {
  spots.forEach(([x, y, s], i) => {
    const bob = Math.sin(t * 2.2 + i * 1.7) * 14, o = k * (0.55 + 0.35 * Math.sin(t * 1.3 + i));
    root.appendChild(el("div", { position: "absolute", left: `${x}px`, top: `${y + bob}px`, width: `${s}px`, height: `${s}px`, borderRadius: "50%",
      background: "rgba(8,8,8,0.7)", color: "#F5F5F5", fontSize: `${s * 0.62}px`, fontWeight: "700", textAlign: "center", lineHeight: `${s}px`,
      opacity: String(Math.max(0, o)), transform: `rotate(${Math.sin(t + i) * 10}deg)` }, "؟"));
  });
}

/** A thin divider between the two halves of a split screen. */
export function divider(root, y) {
  root.appendChild(el("div", { position: "absolute", left: "0", right: "0", top: `${y - 5}px`, height: "10px", background: "#080808" }));
}

/** Seconds into a line: how far into a voice line t is (negative before it). */
export const into = (ctx, id) => ctx.t - ctx.voice(id).at;
