// Scene 9 (85–90 s): the end card, as in the first video: the logo as it is, "start now", the URL slams in as it is
// said, "coming soon on Android", and one honest line on what is here now and what is coming.
import { bg, el, iso } from "../kit.js";
import { SITE_URL } from "../copy.js";
import { ease, step } from "../timeline.js";

export function render(root, p, { copy, asset, t, voice }) {
  bg(root, t);
  const a = ease.out(step(t, 85, 85.4));
  const icon = el("img", { position: "absolute", width: "240px", height: "240px", left: "420px", top: "300px", borderRadius: "44px", opacity: String(a),
    transform: `scale(${1.4 - 0.4 * a})`, boxShadow: "0 0 0 2px #3A3A3A, 0 0 140px rgba(245,245,245,0.14)" });
  icon.src = asset("icon.svg");
  root.appendChild(icon);
  root.appendChild(el("div", { position: "absolute", left: "0", right: "0", top: "560px", textAlign: "center", color: "#F5F5F5", fontSize: "84px", fontWeight: "700", opacity: String(a) }, copy.brand));
  const m = voice("cta-m");
  const b = ease.out(step(t, m.at, m.at + 0.35));
  root.appendChild(el("div", { position: "absolute", left: "0", right: "0", top: "690px", textAlign: "center", color: "#A8A8A8", fontSize: "70px", fontWeight: "700", opacity: String(b) }, copy.ctaLead));
  const c = ease.out(step(m.k(t), 0.45, 0.62));
  root.appendChild(el("div", { position: "absolute", left: "0", right: "0", top: "800px", textAlign: "center", color: "#F5F5F5", fontSize: "150px", fontWeight: "700",
    fontFamily: "var(--font-en)", opacity: String(c), transform: `scale(${1.35 - 0.35 * c})` }, iso(SITE_URL)));
  const line = ease.inOut(step(m.k(t), 0.6, 0.9));
  root.appendChild(el("div", { position: "absolute", top: "1020px", left: `${540 - 260 * line}px`, width: `${520 * line}px`, height: "6px", background: "#F5F5F5" }));
  const w = voice("cta-w2"), d = ease.out(step(t, w.at, w.at + 0.4));
  root.appendChild(el("div", { position: "absolute", left: "90px", right: "90px", top: "1060px", textAlign: "center", color: "#A8A8A8", fontSize: "56px", fontWeight: "600", opacity: String(d) },
    copy.android.replace("Android", iso("Android"))));
  const n = ease.out(step(t, 86.2, 86.8));
  root.appendChild(el("div", { position: "absolute", left: "60px", right: "60px", top: "1180px", textAlign: "center", color: "#A8A8A8", fontSize: "34px", lineHeight: "1.5", opacity: String(n) },
    `<div>${copy.nowAvailable}</div><div>${copy.comingSoon}</div>`));
}
