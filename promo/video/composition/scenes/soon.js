// Scene 8 (75–83 s): stylist and try-on, redrawn in greys from design/Stylist.dc.html and
// design/TryOn.dc.html (never captured: they are not in the pilot), under a "coming soon" badge.
import { el } from "../kit.js";
import { caption } from "../phone.js";
import { ease, step } from "../timeline.js";

const UI = {
  ar: { look: "إطلالة اليوم", occ: ["عمل", "مناسبة", "يومي"], title: "إطلالة كلاسيكية أنيقة", badge: "كاملة من دولابك",
    pieces: ["القميص الأبيض", "البنطلون الأسود", "الحذاء الأسود"], own: "من دولابك · متاح",
    stage: "ضع صورتك الكاملة هنا", pick: "اختر قطعة من دولابك", chips: ["قميص أبيض", "جلابية بيضاء"], run: "جرّب الآن" },
  en: { look: "Today's look", occ: ["Work", "Occasion", "Everyday"], title: "Classic smart look", badge: "Complete",
    pieces: ["White shirt", "Black trousers", "Black shoes"], own: "From your wardrobe · available",
    stage: "Place your full-body photo here", pick: "Choose a piece from your wardrobe", chips: ["White shirt", "White jalabiya"], run: "Try it now" },
};

function mock(left, tilt, k, title, body) {
  const f = el("div", { position: "absolute", left: `${left}px`, top: `${560 + (1 - k) * 700}px`, width: "430px", height: "880px", padding: "16px",
    background: "#161616", borderRadius: "70px", transform: `rotate(${tilt}deg)`, boxShadow: "0 30px 70px rgba(8,8,8,0.35)" });
  const s = el("div", { width: "100%", height: "100%", borderRadius: "56px", overflow: "hidden", background: "#F5F5F5", padding: "70px 30px 30px", fontSize: "26px" });
  s.innerHTML = `<div style="font-weight:700;font-size:38px;margin-bottom:22px">${title}</div>${body}`;
  f.appendChild(s);
  return f;
}

export function render(root, p, { copy, lang }) {
  const u = UI[lang];
  caption(root, copy.soon, ease.out(step(p, 0.02, 0.1)));
  const chip = (t, on) => `<span style="display:inline-block;padding:10px 20px;margin:0 0 10px 10px;border:2px solid #080808;${on ? "background:#080808;color:#F5F5F5" : ""}">${t}</span>`;
  const stylist = `<div style="color:#5E5E5E;margin-bottom:14px">${u.look}</div><div>${u.occ.map((o, i) => chip(o, i === 0)).join("")}</div>
    <div style="margin-top:18px;padding:20px;border:2px solid #D9D9D9"><div style="font-weight:700;font-size:30px">${u.title}</div>
    <div style="display:inline-block;margin:10px 0;padding:4px 12px;background:#080808;color:#F5F5F5;font-size:22px">${u.badge}</div>
    ${u.pieces.map((n) => `<div style="display:flex;gap:16px;align-items:center;margin-top:14px"><div style="width:72px;height:72px;background:#D9D9D9"></div><div><div style="font-weight:600">${n}</div><div style="color:#858585;font-size:20px">${u.own}</div></div></div>`).join("")}</div>`;
  const tryOn = `<div style="height:360px;background:#2A2A2A;color:#A8A8A8;display:flex;align-items:center;justify-content:center;text-align:center;padding:30px;position:relative">
    <svg width="120" height="260" viewBox="0 0 120 260" style="position:absolute;opacity:0.35"><circle cx="60" cy="34" r="28" fill="#A8A8A8"/><path d="M20 80 Q60 60 100 80 L110 250 L10 250 Z" fill="#A8A8A8"/></svg>
    <span style="position:relative">${u.stage}</span></div><div style="margin:20px 0 12px;color:#5E5E5E">${u.pick}</div>
    <div>${u.chips.map((c, i) => chip(c, i === 0)).join("")}</div><div style="margin-top:18px;padding:18px;background:#080808;color:#F5F5F5;text-align:center;font-weight:700">${u.run}</div>`;
  const a = ease.out(step(p, 0.05, 0.25)), b = ease.out(step(p, 0.12, 0.32));
  root.appendChild(mock(lang === "ar" ? 560 : 90, lang === "ar" ? 4 : -4, a, copy.stylist, stylist));
  root.appendChild(mock(lang === "ar" ? 90 : 560, lang === "ar" ? -4 : 4, b, copy.tryOn, tryOn));
  const c = ease.out(step(p, 0.34, 0.46));
  root.appendChild(el("div", { position: "absolute", left: "0", right: "0", top: "980px", textAlign: "center" },
    `<span style="display:inline-block;padding:24px 64px;background:#080808;color:#F5F5F5;font-size:96px;font-weight:700;transform:rotate(-6deg) scale(${0.6 + 0.4 * c});opacity:${c};box-shadow:0 20px 60px rgba(8,8,8,0.4)">${copy.soonBadge}</span>`));
}
