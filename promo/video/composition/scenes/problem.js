// Scene 2 (4–12 s): a closet packed full (Ali's photos 1 and 2), slowly pushing in;
// on "the rest, forgotten" the picture drains to grey and dims.
import { el } from "../kit.js";
import { ease, step } from "../timeline.js";

function photo(root, src, k, opacity, grey) {
  const img = el("img", { position: "absolute", left: "0", top: "0", width: "1080px", height: "1920px", objectFit: "cover",
    transform: `scale(${1.04 + 0.14 * k})`, opacity: String(opacity), filter: `grayscale(${grey}) brightness(${1 - 0.45 * grey})` });
  img.src = src;
  root.appendChild(img);
}

export function render(root, p, { copy, asset }) {
  root.style.background = "#080808";
  const grey = ease.inOut(step(p, 0.64, 0.82));
  photo(root, asset("supplied/1.webp"), p, 1, grey);
  const swap = ease.inOut(step(p, 0.4, 0.5));
  if (swap > 0) photo(root, asset("supplied/2.webp"), p, swap, grey);
  root.appendChild(el("div", { position: "absolute", left: "0", right: "0", top: "0", height: "760px", background: "linear-gradient(to bottom, rgba(8,8,8,0.85), rgba(8,8,8,0))" }));
  const [a, b] = copy.problem.split(/(?<=\.) /);
  const cap = el("div", { position: "absolute", left: "90px", right: "90px", top: "250px", fontSize: "80px", fontWeight: "700", lineHeight: "1.3", color: "#F5F5F5" });
  cap.innerHTML = `<div class="l1">${a}</div><div class="l2" style="color:#A8A8A8">${b}</div>`;
  root.appendChild(cap);
  const k1 = ease.out(step(p, 0.05, 0.12)), k2 = ease.out(step(p, 0.62, 0.7));
  Object.assign(cap.querySelector(".l1").style, { opacity: String(k1), transform: `translateY(${(1 - k1) * 30}px)` });
  Object.assign(cap.querySelector(".l2").style, { opacity: String(k2), transform: `translateY(${(1 - k2) * 30}px)` });
}
