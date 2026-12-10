// Scene 3 (12–18 s): the drop. A flash, the icon punches in with a ring, the name lands as it is spoken,
// then the promise: "your smart closet, in your pocket".
import { bg, el } from "../kit.js";
import { ease, step } from "../timeline.js";

export function render(root, p, { copy, asset, lang, t, voice }) {
  bg(root, t);
  const k = ease.out(step(t, 12, 12.5));
  for (const [d, w] of [[0, 6], [0.25, 3]]) {
    const r = ease.out(step(t, 12 + d, 13.4 + d));
    if (r > 0 && r < 1) root.appendChild(el("div", { position: "absolute", left: `${540 - 200 - 500 * r}px`, top: `${740 - 200 - 500 * r}px`,
      width: `${400 + 1000 * r}px`, height: `${400 + 1000 * r}px`, borderRadius: "50%", border: `${w}px solid #A8A8A8`, opacity: String(1 - r) }));
  }
  const icon = el("img", { position: "absolute", width: "380px", height: "380px", left: "350px", top: "550px", borderRadius: "70px",
    transform: `scale(${1.5 - 0.5 * k})`, opacity: String(k), boxShadow: "0 0 0 2px #3A3A3A, 0 0 180px rgba(245,245,245,0.15)" });
  icon.src = asset("icon.svg");
  root.appendChild(icon);
  const lw = voice("logo-w"), n = ease.out(step(lw.k(t), 0.62, 0.8));
  root.appendChild(el("div", { position: "absolute", left: "0", right: "0", top: "980px", textAlign: "center", color: "#F5F5F5",
    fontSize: "170px", fontWeight: "700", lineHeight: "1.1", opacity: String(n), transform: `scale(${1.25 - 0.25 * n})`, letterSpacing: `${(1 - n) * 20}px` }, copy.brand));
  const o = ease.out(step(lw.k(t), 0.8, 1));
  root.appendChild(el("div", { position: "absolute", left: "0", right: "0", top: "1180px", textAlign: "center", color: "#858585",
    fontSize: "46px", letterSpacing: lang === "ar" ? "0.35em" : "0", fontFamily: lang === "ar" ? "var(--font-en)" : "var(--font-ar)", opacity: String(o) },
    lang === "ar" ? "DOLAB" : "دولاب"));
  const lm = voice("logo-m"), g = ease.out(step(t, lm.at, lm.at + 0.4));
  root.appendChild(el("div", { position: "absolute", left: "80px", right: "80px", top: "1290px", textAlign: "center", color: "#F5F5F5",
    fontSize: "66px", fontWeight: "700", opacity: String(g), transform: `translateY(${(1 - g) * 30}px)` }, copy.tagline));
  const flash = 1 - step(t, 12, 12.3);
  if (flash > 0) root.appendChild(el("div", { position: "absolute", inset: "0", background: "#F5F5F5", opacity: String(0.85 * flash) }));
}
