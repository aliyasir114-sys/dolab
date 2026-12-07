// Scene 3 (12–18 s): cut to black; the icon, then the name; a white panel wipes in to end it.
import { el, side } from "../kit.js";
import { ease, step } from "../timeline.js";

export function render(root, p, { copy, asset, dir, lang }) {
  root.style.background = "#080808";
  const k = ease.out(step(p, 0.02, 0.22));
  const icon = el("img", { position: "absolute", width: "360px", height: "360px", left: "360px", top: "560px", borderRadius: "64px",
    transform: `scale(${0.6 + 0.4 * k})`, opacity: String(k), boxShadow: "0 0 0 2px #2A2A2A" });
  icon.src = asset("icon.svg");
  root.appendChild(icon);
  const n = ease.out(step(p, 0.28, 0.46));
  const name = el("div", { position: "absolute", left: "0", right: "0", top: "980px", textAlign: "center", color: "#F5F5F5",
    fontSize: "150px", fontWeight: "700", lineHeight: "1.1", opacity: String(n), transform: `translateY(${(1 - n) * 40}px)` }, copy.brand);
  root.appendChild(name);
  const other = lang === "ar" ? "DOLAB" : "دولاب";
  const o = ease.out(step(p, 0.5, 0.64));
  root.appendChild(el("div", { position: "absolute", left: "0", right: "0", top: "1170px", textAlign: "center", color: "#A8A8A8",
    fontSize: "48px", letterSpacing: lang === "ar" ? "0.3em" : "0", fontFamily: lang === "ar" ? "var(--font-en)" : "var(--font-ar)", opacity: String(o) }, other));
  const w = ease.inOut(step(p, 0.9, 1));
  if (w > 0) root.appendChild(el("div", { position: "absolute", inset: "0", background: "#F5F5F5", transform: `translateX(${side(dir) * (1 - w) * 1080}px)` }));
}
