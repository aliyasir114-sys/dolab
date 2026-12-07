// Scene 9 (83–90 s): the call to action, black background, URL large.
import { el, iso } from "../kit.js";
import { SITE_URL } from "../copy.js";
import { ease, step } from "../timeline.js";

export function render(root, p, { copy, asset }) {
  root.style.background = "#080808";
  const a = ease.out(step(p, 0.0, 0.12));
  const icon = el("img", { position: "absolute", width: "240px", height: "240px", left: "420px", top: "330px", borderRadius: "44px", opacity: String(a), boxShadow: "0 0 0 2px #2A2A2A" });
  icon.src = asset("icon.svg");
  root.appendChild(icon);
  const b = ease.out(step(p, 0.1, 0.24));
  root.appendChild(el("div", { position: "absolute", left: "0", right: "0", top: "680px", textAlign: "center", color: "#A8A8A8", fontSize: "72px", fontWeight: "600", opacity: String(b) }, copy.ctaLead));
  const c = ease.out(step(p, 0.18, 0.34));
  const url = el("div", { position: "absolute", left: "0", right: "0", top: "800px", textAlign: "center", color: "#F5F5F5", fontSize: "150px", fontWeight: "700",
    fontFamily: "var(--font-en)", opacity: String(c), transform: `scale(${0.92 + 0.08 * c})` }, iso(SITE_URL));
  root.appendChild(url);
  const d = ease.out(step(p, 0.36, 0.5));
  const android = copy.android.replace("Android", iso("Android"));
  root.appendChild(el("div", { position: "absolute", left: "90px", right: "90px", top: "1080px", textAlign: "center", color: "#858585", fontSize: "54px", opacity: String(d) }, android));
  const line = ease.inOut(step(p, 0.3, 0.5));
  root.appendChild(el("div", { position: "absolute", top: "1030px", left: `${540 - 200 * line}px`, width: `${400 * line}px`, height: "4px", background: "#5E5E5E" }));
}
