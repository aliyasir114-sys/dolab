// Scene 9 (83–90 s): the call to action. A wall of the closet drifts behind in grey; the drop, the icon,
// "start now", the URL slams in as it is said, then "coming soon on Android".
import { bg, el, iso } from "../kit.js";
import { SITE_URL } from "../copy.js";
import { ease, step } from "../timeline.js";

export function render(root, p, { copy, asset, photo, manifest, t, voice }) {
  bg(root, t);
  // The closet wall: two rows of greyed pieces sliding slowly, dimmed far back.
  const wall = el("div", { position: "absolute", inset: "0", opacity: "0.16" });
  manifest.slice(0, 12).forEach((m, i) => {
    const row = i % 2, x = ((i >> 1) * 260 + (row ? 1 : -1) * (t - 83) * 40) % 1560 - 240;
    const img = el("img", { position: "absolute", left: `${x}px`, top: `${row ? 1180 : 120}px`, width: "240px", height: "300px", objectFit: "cover", filter: "grayscale(1)" });
    img.src = photo(m.file);
    wall.appendChild(img);
  });
  root.appendChild(wall);
  const a = ease.out(step(t, 83, 83.4));
  const icon = el("img", { position: "absolute", width: "240px", height: "240px", left: "420px", top: "330px", borderRadius: "44px", opacity: String(a),
    transform: `scale(${1.4 - 0.4 * a})`, boxShadow: "0 0 0 2px #3A3A3A, 0 0 140px rgba(245,245,245,0.14)" });
  icon.src = asset("icon.svg");
  root.appendChild(icon);
  const m = voice("cta-m");
  const b = ease.out(step(t, m.at, m.at + 0.35));
  root.appendChild(el("div", { position: "absolute", left: "0", right: "0", top: "660px", textAlign: "center", color: "#A8A8A8", fontSize: "80px", fontWeight: "700", opacity: String(b) }, copy.ctaLead));
  const c = ease.out(step(m.k(t), 0.45, 0.62));
  root.appendChild(el("div", { position: "absolute", left: "0", right: "0", top: "790px", textAlign: "center", color: "#F5F5F5", fontSize: "160px", fontWeight: "700",
    fontFamily: "var(--font-en)", opacity: String(c), transform: `scale(${1.35 - 0.35 * c})` }, iso(SITE_URL)));
  const line = ease.inOut(step(m.k(t), 0.6, 0.9));
  root.appendChild(el("div", { position: "absolute", top: "1030px", left: `${540 - 260 * line}px`, width: `${520 * line}px`, height: "6px", background: "#F5F5F5" }));
  const w = voice("cta-w2"), d = ease.out(step(t, w.at, w.at + 0.4));
  root.appendChild(el("div", { position: "absolute", left: "90px", right: "90px", top: "1090px", textAlign: "center", color: "#A8A8A8", fontSize: "58px", fontWeight: "600", opacity: String(d) },
    copy.android.replace("Android", iso("Android"))));
}
