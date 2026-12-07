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
