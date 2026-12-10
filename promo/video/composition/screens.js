// Phones in the characters' hands (spec §13). A screen is laid out at the app's own size (390 x 844 CSS px, as the
// captured screenshots) and scaled into the handset. Real screens come from shots/; screens of features that are not
// built yet are drawn here, in the app's black, white and greys, and always carry the «قريباً» badge.
import { el } from "./kit.js";
import { garment, person, tone } from "./people.js";
import { soonBadge } from "./world.js";
import { SITE_URL } from "./copy.js";

const SW = 390, SH = 844;
const r1 = (n) => Math.round(n * 10) / 10;

/**
 * A phone held in a hand. cx, top: stage position of the screen's top centre; w: screen width (stage px).
 * hand: { skin, sleeve, side (1 right hand, -1 left) }; draw(screen) fills the 390 x 844 screen; tap: { x, y, k } in
 * screen px; tilt in degrees; zoom: { x, y, z } pushes in on a screen point.
 */
export function handset(root, { cx = 540, top = 260, w = 560, hand = null, draw, tap = null, tilt = 0, zoom = null, name = "", k = 1 }) {
  if (k <= 0) return null;
  const s = w / SW, h = SH * s, pad = 16 * s;
  const wrap = el("div", { position: "absolute", inset: "0", opacity: String(Math.min(1, k * 1.5)) });
  if (zoom) {
    const px = cx - w / 2 + zoom.x * s, py = top + zoom.y * s;
    wrap.style.transformOrigin = `${r1(px)}px ${r1(py)}px`;
    wrap.style.transform = `scale(${r1(zoom.z * 100) / 100})`;
  }
  const lift = (1 - Math.min(1, k)) * 300;
  const body = el("div", { position: "absolute", left: `${r1(cx - w / 2 - pad)}px`, top: `${r1(top - pad + lift)}px`, width: `${r1(w + 2 * pad)}px`, height: `${r1(h + 2 * pad)}px`,
    borderRadius: `${r1(58 * s)}px`, background: "#161616", boxShadow: "0 0 0 3px #3A3A3A, 0 50px 120px rgba(0,0,0,0.5)", transform: `rotate(${tilt}deg)` });
  body.className = "handset";
  body.dataset.screen = name;
  const screen = el("div", { position: "absolute", left: `${r1(pad)}px`, top: `${r1(pad)}px`, width: `${SW}px`, height: `${SH}px`, overflow: "hidden",
    borderRadius: "40px", background: "#F5F5F5", transformOrigin: "0 0", transform: `scale(${r1(s * 1000) / 1000})`, direction: "rtl" });
  draw?.(screen);
  if (tap && tap.k > 0 && tap.k < 1) {
    const r = 14 + 40 * tap.k;
    screen.appendChild(el("div", { position: "absolute", left: `${tap.x - r}px`, top: `${tap.y - r}px`, width: `${2 * r}px`, height: `${2 * r}px`, borderRadius: "50%",
      border: "4px solid #080808", background: "rgba(8,8,8,0.12)", opacity: String(1 - tap.k) }));
  }
  body.appendChild(screen);
  wrap.appendChild(body);
  if (hand) {
    const sd = hand.side ?? 1, bx = cx + sd * (w / 2 + pad), by = top + h * 0.72 + lift;
    const g = el("div", { position: "absolute", inset: "0", pointerEvents: "none" });
    g.innerHTML = `<svg width="1080" height="1920" style="position:absolute;left:0;top:0;transform:rotate(${tilt}deg);transform-origin:${cx}px ${top + h / 2}px">` +
      `<line x1="${bx + sd * 230}" y1="2100" x2="${bx + sd * 40}" y2="${by + 230}" stroke="${hand.sleeve}" stroke-width="170" stroke-linecap="round"/>` +
      `<ellipse cx="${bx + sd * 10}" cy="${by + 140}" rx="78" ry="104" fill="${hand.skin}"/>` +
      `<ellipse cx="${bx - sd * 22}" cy="${by + 10}" rx="26" ry="66" fill="${hand.skin}" transform="rotate(${-sd * 14} ${bx - sd * 22} ${by + 10})"/>` +
      `<ellipse cx="${bx - sd * 26}" cy="${by - 34}" rx="13" ry="22" fill="${tone(hand.skin, 0.15)}" opacity="0.6" transform="rotate(${-sd * 14} ${bx - sd * 26} ${by - 34})"/></svg>`;
    wrap.appendChild(g);
  }
  root.appendChild(wrap);
  return body;
}

const div = (parent, style, html = "") => { const d = el("div", style, html); parent.appendChild(d); return d; };
const ICON = "/promo/video/assets/icon.svg";

/** The app's black header with its tabs, as on the real site. */
function appBar(s, tabs, active = 0) {
  div(s, { position: "absolute", left: "0", right: "0", top: "0", height: "112px", background: "#080808", color: "#F5F5F5" },
    `<div style="position:absolute;right:22px;top:40px;font-size:20px;font-weight:700;display:flex;align-items:center;gap:8px"><img src="${ICON}" style="width:26px;height:26px;border-radius:6px">دولاب</div>` +
    `<div style="position:absolute;right:18px;left:18px;top:76px;display:flex;gap:8px;font-size:12px">${tabs.map((t, i) => `<span style="padding:4px 10px;border-radius:8px;${i === active ? "background:#F5F5F5;color:#080808" : "color:#A8A8A8"}">${t}</span>`).join("")}</div>`);
}
const TABS = ["دولابي", "الإحصائيات", "ملفي", "خروج"];

/** A browser: the address bar types dolab.app (typed 0..1), then the app opens (load 0..1). */
export function browser(s, typed, load) {
  const url = SITE_URL.slice(0, Math.round(SITE_URL.length * Math.min(1, typed)));
  div(s, { position: "absolute", inset: "0", background: "#E6E6E6" });
  div(s, { position: "absolute", left: "16px", right: "16px", top: "52px", height: "44px", borderRadius: "22px", background: "#F5F5F5", boxShadow: "0 0 0 1px #D0D0D0",
    direction: "ltr", fontFamily: "var(--font-en)", fontSize: "19px", lineHeight: "44px", padding: "0 18px", color: "#080808" }, `${url}<span style="opacity:${typed < 1 ? 1 : 0}">|</span>`);
  if (load > 0) div(s, { position: "absolute", left: "16px", top: "100px", height: "4px", width: `${r1(358 * Math.min(1, load * 1.6))}px`, background: "#080808" });
  if (load > 0.55) div(s, { position: "absolute", left: "0", right: "0", top: "112px", bottom: "0", background: "#080808", opacity: String(Math.min(1, (load - 0.55) * 4)) },
    `<img src="${ICON}" style="position:absolute;left:135px;top:250px;width:120px;height:120px;border-radius:26px;box-shadow:0 0 0 1px #3A3A3A">` +
    `<div style="position:absolute;left:0;right:0;top:390px;text-align:center;color:#F5F5F5;font-size:40px;font-weight:700">دولاب</div>`);
}

/** A real screen of the app (a screenshot), scrolled by `scroll` CSS px. */
export function real(s, src, scroll = 0) {
  const img = el("img", { position: "absolute", left: "0", top: `${-scroll}px`, width: `${SW}px` });
  img.src = src;
  img.className = "real-screen";
  s.appendChild(img);
}

/** A search page: the query types in, then DOLAB's ad slides up (ad 0..1). */
export function search(s, query, typed, ad, copy) {
  div(s, { position: "absolute", inset: "0", background: "#F5F5F5" });
  div(s, { position: "absolute", left: "16px", right: "16px", top: "52px", height: "46px", borderRadius: "23px", background: "#E6E6E6", fontSize: "18px", lineHeight: "46px", padding: "0 20px", color: "#080808" },
    query.slice(0, Math.round(query.length * Math.min(1, typed))) + (typed < 1 ? "|" : ""));
  for (let i = 0; i < 6; i++) {
    div(s, { position: "absolute", right: "20px", top: `${130 + i * 90}px`, width: `${200 + (i * 53) % 130}px`, height: "14px", borderRadius: "7px", background: "#D0D0D0" });
    div(s, { position: "absolute", right: "20px", top: `${154 + i * 90}px`, width: `${280 + (i * 31) % 70}px`, height: "10px", borderRadius: "5px", background: "#E0E0E0" });
  }
  if (ad > 0) div(s, { position: "absolute", left: "14px", right: "14px", top: `${r1(300 + (1 - Math.min(1, ad)) * 600)}px`, height: "330px", borderRadius: "26px", background: "#080808", color: "#F5F5F5",
    boxShadow: "0 20px 60px rgba(0,0,0,0.4)" }, `<div class="ad" style="position:absolute;left:16px;top:14px;font-size:12px;color:#858585">${copy.adLabel}</div>` +
    `<img src="${ICON}" style="position:absolute;right:24px;top:30px;width:72px;height:72px;border-radius:16px;box-shadow:0 0 0 1px #3A3A3A">` +
    `<div style="position:absolute;right:110px;top:38px;font-size:30px;font-weight:700">دولاب</div><div style="position:absolute;right:110px;top:80px;font-size:15px;color:#A8A8A8;direction:ltr">${SITE_URL}</div>` +
    `<div style="position:absolute;right:24px;left:24px;top:130px;font-size:24px;font-weight:700;line-height:1.35">${copy.adLine}</div>` +
    `<div style="position:absolute;right:24px;left:24px;bottom:24px;height:54px;border-radius:27px;background:#F5F5F5;color:#080808;text-align:center;line-height:54px;font-size:20px;font-weight:700">${copy.adButton}</div>`);
}

/** A small figure on a light panel, for the try-on and suggestion screens. */
function figure(who, look, { pose = "stand", mood = "happy" } = {}) {
  return `<svg width="100%" height="100%" viewBox="-230 -1060 460 1100">${person(who, { look, pose, face: { mood, blink: 0 } })}</svg>`;
}

/** Virtual try-on (not built yet): the figure tries looks until the suggested one lands (k 0..1). */
export function tryOn(s, who, k, copy, { from = "clash", to = "date" } = {}) {
  appBar(s, TABS, 0);
  const look = k < 0.3 ? from : k < 0.55 ? (who === "rana" ? "formal" : "formal") : to;
  div(s, { position: "absolute", right: "20px", top: "128px", fontSize: "26px", fontWeight: "700", color: "#080808" }, copy.tryOn);
  div(s, { position: "absolute", left: "18px", top: "130px" }, soonBadge(copy.soonBadge, 15));
  div(s, { position: "absolute", right: "20px", top: "166px", fontSize: "15px", color: "#5E5E5E" }, copy.tryOnSub);
  div(s, { position: "absolute", left: "20px", right: "20px", top: "200px", height: "460px", borderRadius: "22px", background: "#E6E6E6", overflow: "hidden" },
    figure(who, look, { mood: k > 0.6 ? "happy" : "neutral" }) + (k > 0.6 ? `<div style="position:absolute;right:14px;top:14px;padding:4px 12px;border-radius:999px;background:#080808;color:#F5F5F5;font-size:14px;font-weight:700">${copy.suggested}</div>` : ""));
  div(s, { position: "absolute", left: "20px", right: "20px", top: "676px", height: "52px", borderRadius: "26px", background: "#080808", color: "#F5F5F5", textAlign: "center", lineHeight: "52px", fontSize: "19px", fontWeight: "700" }, copy.tryNow);
  div(s, { position: "absolute", left: "20px", right: "20px", top: "742px", fontSize: "11px", color: "#858585", lineHeight: "1.5" }, copy.tryOnNote);
}

/** "Which occasion?" (not built yet): chips, a tap, then the suggested outfit (k 0..1). */
export function occasionScreen(s, who, k, copy, { active = 3, look = "special" } = {}) {
  appBar(s, TABS, 0);
  div(s, { position: "absolute", right: "20px", top: "128px", fontSize: "24px", fontWeight: "700", color: "#080808" }, copy.whichOccasion);
  div(s, { position: "absolute", left: "18px", top: "130px" }, soonBadge(copy.soonBadge, 15));
  div(s, { position: "absolute", left: "14px", right: "14px", top: "172px" }, copy.occasions.map((o, i) =>
    `<span style="display:inline-block;margin:4px;padding:7px 14px;border-radius:999px;font-size:15px;${i === active && k > 0.25 ? "background:#080808;color:#F5F5F5" : "background:#E6E6E6;color:#5E5E5E"}">${o}</span>`).join(""));
  if (k > 0.4) div(s, { position: "absolute", left: "20px", right: "20px", top: "270px", height: "480px", borderRadius: "22px", background: "#E6E6E6", overflow: "hidden",
    opacity: String(Math.min(1, (k - 0.4) * 4)) }, figure(who, look) + `<div style="position:absolute;right:14px;top:14px;padding:4px 12px;border-radius:999px;background:#080808;color:#F5F5F5;font-size:14px;font-weight:700">${copy.suggested}</div>`);
}

/** The world fashion stylist (not built yet): a chat that suggests tonight's look. */
export function stylistScreen(s, k, copy) {
  appBar(s, ["الرئيسية", "دولابي", "المستشار", "السوق"], 2);
  div(s, { position: "absolute", right: "20px", top: "128px", fontSize: "24px", fontWeight: "700", color: "#080808" }, copy.stylist);
  div(s, { position: "absolute", left: "18px", top: "130px" }, soonBadge(copy.soonBadge, 15));
  div(s, { position: "absolute", right: "20px", top: "180px", width: "56px", height: "56px", borderRadius: "50%", background: "#2A2A2A" },
    `<svg viewBox="-100 -1000 200 230" width="56" height="56">${person("lamees", { look: "casual", face: { mood: "happy", blink: 0 } }).replace(/#D9A441/g, "#5E5E5E")}</svg>`);
  if (k > 0.1) div(s, { position: "absolute", right: "86px", left: "40px", top: "184px", padding: "12px 16px", borderRadius: "18px 4px 18px 18px", background: "#E6E6E6", fontSize: "16px", lineHeight: "1.5", color: "#080808" }, copy.stylistSays);
  if (k > 0.35) div(s, { position: "absolute", left: "40px", right: "86px", top: "300px", height: "380px", borderRadius: "18px", background: "#E6E6E6", overflow: "hidden", opacity: String(Math.min(1, (k - 0.35) * 4)) },
    figure("khaled", "festive"));
  if (k > 0.6) div(s, { position: "absolute", left: "20px", top: "700px", padding: "10px 18px", borderRadius: "4px 18px 18px 18px", background: "#080808", color: "#F5F5F5", fontSize: "16px" }, copy.stylistReply);
}

/** The brands market (not built yet): pieces from many brands; one goes in the bag. */
export function marketScreen(s, k, copy) {
  appBar(s, ["الرئيسية", "دولابي", "المستشار", "السوق"], 3);
  div(s, { position: "absolute", right: "20px", top: "128px", fontSize: "24px", fontWeight: "700", color: "#080808" }, copy.market);
  div(s, { position: "absolute", left: "18px", top: "130px" }, soonBadge(copy.soonBadge, 15));
  const items = [["jacket", "#1F6F5C"], ["shirt", "#F4F4F2"], ["dress", "#C9848A"], ["trousers", "#2E3A59"], ["skirt", "#C9A54C"], ["tee", "#B79CC9"]];
  items.forEach(([kind, color], i) => {
    const x = 20 + (i % 2) * 180, y = 176 + Math.floor(i / 2) * 200, on = i === 0 && k > 0.5;
    div(s, { position: "absolute", left: `${x}px`, top: `${y}px`, width: "170px", height: "188px", borderRadius: "16px", background: "#E6E6E6", boxShadow: on ? "0 0 0 3px #080808" : "none" },
      `<svg viewBox="-110 -30 220 280" width="170" height="130">${garment(kind, color)}</svg>` +
      `<div style="position:absolute;right:10px;bottom:30px;font-size:13px;color:#080808;font-weight:700">${copy.brandNames[i]}</div><div style="position:absolute;right:10px;bottom:10px;font-size:12px;color:#5E5E5E">${copy.marketPick}</div>` +
      (on ? `<div style="position:absolute;left:8px;top:8px;width:30px;height:30px;border-radius:50%;background:#080808;color:#F5F5F5;text-align:center;line-height:30px;font-size:18px">✓</div>` : ""));
  });
  div(s, { position: "absolute", left: "20px", right: "20px", top: "780px", height: "50px", borderRadius: "25px", background: "#080808", color: "#F5F5F5", textAlign: "center", lineHeight: "50px", fontSize: "18px", fontWeight: "700" }, copy.addToBag);
}

/** The order is on its way (not built yet). */
export function orderScreen(s, k, copy) {
  appBar(s, ["الرئيسية", "دولابي", "المستشار", "السوق"], 3);
  div(s, { position: "absolute", left: "18px", top: "130px" }, soonBadge(copy.soonBadge, 15));
  div(s, { position: "absolute", left: "0", right: "0", top: "220px", textAlign: "center" },
    `<div style="display:inline-block;width:110px;height:110px;border-radius:50%;background:#080808;color:#F5F5F5;font-size:64px;line-height:110px;transform:scale(${r1(0.6 + 0.4 * Math.min(1, k * 3))})">✓</div>` +
    `<div style="margin-top:24px;font-size:28px;font-weight:700;color:#080808">${copy.ordered}</div><div style="margin-top:10px;font-size:17px;color:#5E5E5E">${copy.orderWhen}</div>`);
  div(s, { position: "absolute", left: "40px", right: "40px", top: "560px", height: "6px", borderRadius: "3px", background: "#D0D0D0" });
  div(s, { position: "absolute", right: "40px", top: "560px", height: "6px", borderRadius: "3px", width: `${r1(310 * Math.min(1, k))}px`, background: "#080808" });
}
