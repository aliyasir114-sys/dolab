// Scene 2 (4–12 s): clothes pile up; a few stay in use, the rest fade out (forgotten).
import { el } from "../kit.js";
import { ease, step } from "../timeline.js";

const PIECES = ["02-tee", "03-jeans", "01-shirt", "06-dress", "05-hoodie", "09-skirt", "07-jalabiya", "10-sweater", "04-chinos", "08-jacket", "11-sneakers", "12-cap"];
const WORN = new Set(["02-tee", "03-jeans", "05-hoodie"]); // "same pieces every day"
// Deterministic scatter: x, y, rotation per piece.
const SPOT = PIECES.map((_, i) => ({ x: 150 + ((i * 337) % 560), y: 620 + ((i * 211) % 520), r: ((i * 47) % 50) - 25 }));

export function render(root, p, { copy, asset }) {
  root.style.background = "#F5F5F5";
  const [a, b] = copy.problem.split(/(?<=\.) /);
  const cap = el("div", { position: "absolute", left: "90px", right: "90px", top: "250px", fontSize: "76px", fontWeight: "700", lineHeight: "1.3" });
  cap.innerHTML = `<div class="l1">${a}</div><div class="l2" style="color:#5E5E5E">${b}</div>`;
  root.appendChild(cap);
  cap.querySelector(".l1").style.opacity = String(ease.out(step(p, 0.05, 0.12)));
  cap.querySelector(".l2").style.opacity = String(ease.out(step(p, 0.62, 0.7)));
  const fade = ease.inOut(step(p, 0.66, 0.85));
  PIECES.forEach((name, i) => {
    const s = SPOT[i], k = ease.out(step(p, 0.04 + i * 0.04, 0.12 + i * 0.04));
    const img = el("img", {
      position: "absolute", width: "300px", left: `${s.x}px`, top: `${s.y}px`, borderRadius: "16px",
      boxShadow: "0 18px 40px rgba(8,8,8,0.18)", filter: "grayscale(1)",
      transform: `translateY(${(1 - k) * -260}px) rotate(${s.r * k}deg) scale(${1.15 - 0.15 * k})`,
      opacity: String(k * (WORN.has(name) ? 1 : 1 - 0.82 * fade)),
    });
    img.src = asset(`photos/${name}.jpg`);
    if (WORN.has(name)) img.style.zIndex = "2";
    root.appendChild(img);
  });
}
