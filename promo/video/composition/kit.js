// Small DOM helpers shared by the scenes.
export function el(tag, style = {}, html = "") {
  const e = document.createElement(tag);
  Object.assign(e.style, style);
  if (html) e.innerHTML = html;
  return e;
}
/** Split a line into .word spans (spaces kept), for word-by-word reveals. */
export function words(text) {
  return text.split(" ").map((w, i, a) => `<span class="word">${w}${i < a.length - 1 ? " " : ""}</span>`).join("");
}
/** Horizontal sign of "entering from the reading side": +1 from the right in RTL, -1 from the left in LTR. */
export const side = (dir) => (dir === "rtl" ? 1 : -1);
/** Wrap Latin runs (URL, Android) so RTL lines keep them whole. */
export const iso = (s) => `<bdi dir="ltr">${s}</bdi>`;

const clamp01 = (x) => Math.min(Math.max(x, 0), 1);
export const lerp = (a, b, k) => a + (b - a) * clamp01(k);

/** Which cut of a scene time t falls in: cuts = [t0, t1, ..., tn] -> { i, k (0..1 inside the cut), t0, t1 }. */
export function cut(t, cuts) {
  let i = cuts.length - 2;
  for (let j = 0; j < cuts.length - 1; j++) if (t < cuts[j + 1]) { i = j; break; }
  const t0 = cuts[i], t1 = cuts[i + 1];
  return { i, k: clamp01((t - t0) / (t1 - t0)), t0, t1 };
}

/** The dark stage: near-black with two soft grey lights drifting, so still moments still move. Greys only. */
export function bg(root, t) {
  const a = 30 + 20 * Math.sin(t * 0.21), b = 70 + 15 * Math.cos(t * 0.17);
  root.appendChild(el("div", { position: "absolute", inset: "0", background:
    `radial-gradient(900px 900px at ${a}% ${25 + 8 * Math.sin(t * 0.3)}%, #2A2A2A, transparent 70%),` +
    `radial-gradient(1000px 1000px at ${b}% ${75 + 6 * Math.cos(t * 0.25)}%, #222222, transparent 70%), #0C0C0C` }));
}

/** A photo filling the frame with a slow push-in (Ken Burns). k: 0..1 over the shot. */
export function cover(root, src, k, { from = 1.06, to = 1.16, grey = 0, dim = 0, x = 50, y = 50, opacity = 1 } = {}) {
  const img = el("img", { position: "absolute", left: "0", top: "0", width: "1080px", height: "1920px", objectFit: "cover",
    objectPosition: `${x}% ${y}%`, transform: `scale(${lerp(from, to, k)})`, opacity: String(opacity),
    filter: `grayscale(${grey}) brightness(${1 - dim})` });
  img.className = "fullbleed";
  img.src = src;
  root.appendChild(img);
  return img;
}

/** A dark gradient so white type reads over a photo: from the top (side "top") or the bottom. */
export function shade(root, sideName = "top", h = 760, a = 0.85) {
  const dirn = sideName === "top" ? "to bottom" : "to top";
  root.appendChild(el("div", { position: "absolute", left: "0", right: "0", [sideName]: "0", height: `${h}px`,
    background: `linear-gradient(${dirn}, rgba(8,8,8,${a}), rgba(8,8,8,0))` }));
}

/** A big keyword that punches in on a beat: white on a black block. k: 0..1 in, out: 0..1 away. */
export function stamp(root, text, k, { top = 300, size = 120, out = 0, rot = -3, invert = false } = {}) {
  if (k <= 0 || out >= 1) return null;
  const s = 1.4 - 0.4 * Math.min(1, k * 1.2);
  const box = el("div", { position: "absolute", left: "0", right: "0", top: `${top}px`, textAlign: "center", opacity: String(Math.min(1, k * 2) * (1 - out)) },
    `<span style="display:inline-block;padding:10px 44px;background:${invert ? "#F5F5F5" : "#080808"};color:${invert ? "#080808" : "#F5F5F5"};` +
    `font-size:${size}px;font-weight:700;line-height:1.25;transform:rotate(${rot}deg) scale(${s});box-shadow:0 24px 70px rgba(0,0,0,0.45)">${text}</span>`);
  box.className = "stamp";
  root.appendChild(box);
  return box;
}

/** A photo card (white border, shadow), for piles and stacks. */
export function card(root, src, { x, y, w, h = w * 1.25, r = 0, opacity = 1, s = 1, grey = 0, label = null }) {
  const c = el("div", { position: "absolute", left: `${x - w / 2}px`, top: `${y - h / 2}px`, width: `${w}px`, padding: "10px 10px 0", background: "#F5F5F5",
    transform: `rotate(${r}deg) scale(${s})`, opacity: String(opacity), boxShadow: "0 30px 70px rgba(0,0,0,0.5)" });
  const img = el("img", { display: "block", width: `${w - 20}px`, height: `${h - 20}px`, objectFit: "cover", filter: `grayscale(${grey})` });
  img.src = src;
  c.appendChild(img);
  c.appendChild(el("div", { padding: label ? "12px 4px 14px" : "10px 0 0", fontSize: "30px", fontWeight: "700", color: "#080808", whiteSpace: "nowrap", overflow: "hidden" }, label ?? ""));
  root.appendChild(c);
  return c;
}
