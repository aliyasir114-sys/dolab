// The story's world (spec §13): grey places drawn in SVG, framed by cameras, and the app's floating cards over them.
// Places use greys only; colour comes from the people and their clothes. A place is drawn in "set" coordinates
// (1080 wide, the floor near y = 1500) and shown through view(), which crops it with a camera.
import { el } from "./kit.js";
import { garment, tone } from "./people.js";

const r1 = (n) => Math.round(n * 10) / 10;

/** An <svg> filling a rectangle of the stage, looking at set point (x, y) with zoom z. */
export function view(rect, cam, content) {
  const [X, Y, W, H] = rect, w = W / cam.z, h = H / cam.z;
  return `<svg x="${X}" y="${Y}" width="${W}" height="${H}" viewBox="${r1(cam.x - w / 2)} ${r1(cam.y - h / 2)} ${r1(w)} ${r1(h)}" overflow="hidden">${content}</svg>`;
}

/** The stage-sized SVG a scene draws into. */
export function stageSvg(root, inner) {
  const host = el("div", { position: "absolute", inset: "0" });
  host.innerHTML = `<svg width="1080" height="1920" viewBox="0 0 1080 1920" style="position:absolute;left:0;top:0">${inner}</svg>`;
  root.appendChild(host);
  return host;
}

const rect = (x, y, w, h, fill, more = "") => `<rect x="${r1(x)}" y="${r1(y)}" width="${r1(w)}" height="${r1(h)}" fill="${fill}"${more ? " " + more : ""}/>`;
const grad = (id, a, b, vertical = true) => `<linearGradient id="${id}" x1="0" y1="0" x2="${vertical ? 0 : 1}" y2="${vertical ? 1 : 0}"><stop offset="0" stop-color="${a}"/><stop offset="1" stop-color="${b}"/></linearGradient>`;

function walls(id, top, bottom, floorTop, floorBottom, floor = 1500) {
  return `<defs>${grad(`${id}-w`, top, bottom)}${grad(`${id}-f`, floorTop, floorBottom)}</defs>` +
    rect(-400, -400, 1880, floor + 400, `url(#${id}-w)`) + rect(-400, floor, 1880, 1200, `url(#${id}-f)`) +
    rect(-400, floor - 18, 1880, 18, tone(bottom, -0.12)) +
    Array.from({ length: 9 }, (_, i) => rect(-400, floor + 60 + i * 90, 1880, 3, tone(floorTop, -0.1))).join("");
}

/** A closet bursting with colours that do not go together; open doors, a pile on the floor. */
function closet(x, y, w, h, seed = 0) {
  const cols = ["#F07F23", "#7A3FA0", "#B5D334", "#D7372F", "#2E8FD8", "#E8457C", "#F2C230", "#3E9B4F", "#8C4A2F", "#1FB5A8"];
  const kinds = ["shirt", "dress", "trousers", "jacket", "skirt", "tee"];
  let s = rect(x - 16, y - 20, w + 32, h + 20, "#5E5E5E") + rect(x, y, w, h - 30, "#262626") + rect(x + 10, y + 44, w - 20, 8, "#8A8A8A");
  const n = Math.floor(w / 62);
  for (let i = 0; i < n; i++) {
    const k = (i * 7 + seed * 3) % 10, g = kinds[(i + seed) % kinds.length];
    s += `<g transform="translate(${r1(x + 40 + i * ((w - 80) / (n - 1)))} ${y + 48}) rotate(${((i * 37 + seed) % 15) - 7}) scale(0.72)">${garment(g, cols[k], { dots: i % 4 === 1 ? cols[(k + 3) % 10] : null, stripe: i % 5 === 2 ? cols[(k + 5) % 10] : null })}</g>`;
  }
  s += `<path d="M${x - 16},${y - 20} L${x - 120},${y + 30} L${x - 120},${y + h + 40} L${x - 16},${y + h}" fill="#6E6E6E"/>`;
  s += `<path d="M${x + w + 16},${y - 20} L${x + w + 110},${y + 30} L${x + w + 110},${y + h + 40} L${x + w + 16},${y + h}" fill="#6E6E6E"/>`;
  for (let i = 0; i < 9; i++) {
    const k = (i * 3 + seed) % 10;
    s += `<g transform="translate(${r1(x - 60 + i * (w + 120) / 8)} ${y + h - 70 + (i % 3) * 18}) rotate(${((i * 53) % 120) - 60}) scale(0.62)">${garment(kinds[(i * 2 + seed) % 6], cols[k])}</g>`;
  }
  return s;
}

/** Rana's room in the evening: window with the moon, an open closet, a mirror. */
export function ranaRoom() {
  let s = walls("rr", "#D2D2D2", "#BFBFBF", "#A3A3A3", "#8C8C8C");
  for (let i = -6; i < 20; i++) s += rect(i * 80, -400, 40, 1900, "#000", 'opacity="0.025"');
  s += rect(70, 330, 330, 470, "#EDEDED") + `<defs>${grad("rr-sky", "#4A4A4A", "#8A8A8A")}</defs>` + rect(90, 350, 290, 430, "url(#rr-sky)");
  s += `<circle cx="300" cy="440" r="34" fill="#F5F5F5"/><circle cx="314" cy="430" r="30" fill="#5A5A5A"/>`;
  for (const [a, b] of [[150, 420], [210, 520], [130, 600], [330, 610]]) s += `<circle cx="${a}" cy="${b}" r="3" fill="#F5F5F5"/>`;
  s += rect(232, 350, 6, 430, "#EDEDED") + rect(90, 560, 290, 6, "#EDEDED");
  s += `<path d="M40,310 Q80,560 40,830 L110,830 Q140,560 110,310 Z" fill="#AFAFAF"/><path d="M430,310 Q390,560 430,830 L360,830 Q330,560 360,310 Z" fill="#AFAFAF"/>`;
  s += closet(640, 360, 400, 1140, 1);
  s += rect(-60, 1280, 520, 260, "#E2E2E2", 'rx="30"') + rect(-60, 1240, 200, 90, "#CFCFCF", 'rx="30"');
  for (let i = 0; i < 6; i++) s += `<g transform="translate(${60 + i * 60} ${1240 + (i % 2) * 30}) rotate(${(i * 47) % 90 - 45}) scale(0.55)">${garment(["dress", "shirt", "skirt", "tee", "jacket", "trousers"][i], ["#E8457C", "#2E8FD8", "#F2C230", "#1FB5A8", "#8C4A2F", "#7A3FA0"][i])}</g>`;
  return s;
}

/** Khaled's room: a rail of shirts, a desk, a chair buried under clothes. */
export function khaledRoom() {
  let s = walls("kr", "#C4C4C4", "#B2B2B2", "#999999", "#828282");
  s += rect(560, -400, 700, 1900, "#A9A9A9");
  s += rect(110, 380, 300, 220, "#E6E6E6") + rect(126, 396, 268, 188, "#7A7A7A") + `<path d="M140,570 L230,470 L300,540 L340,500 L380,570 Z" fill="#9A9A9A"/>`;
  s += closet(600, 400, 420, 1100, 4);
  s += rect(40, 1160, 380, 26, "#6E6E6E") + rect(60, 1186, 20, 314, "#5E5E5E") + rect(380, 1186, 20, 314, "#5E5E5E");
  s += rect(140, 1050, 200, 110, "#3A3A3A", 'rx="8"') + rect(150, 1060, 180, 90, "#8A8A8A", 'rx="4"');
  return s;
}

/** Lamees on the other end of the call: a sofa, a lamp, a plant, softer and darker. */
export function lameesRoom() {
  let s = walls("lr", "#B9B9B9", "#A6A6A6", "#8E8E8E", "#7A7A7A");
  s += rect(80, 300, 280, 360, "#CFCFCF") + rect(96, 316, 248, 328, "#9A9A9A");
  s += `<circle cx="860" cy="560" r="140" fill="#F5F5F5" opacity="0.14"/>` + rect(850, 640, 20, 860, "#5E5E5E") + `<path d="M780,560 L940,560 L900,660 L820,660 Z" fill="#E6E6E6"/>`;
  s += rect(-40, 1120, 1160, 260, "#6E6E6E", 'rx="60"') + rect(-40, 940, 1160, 240, "#7E7E7E", 'rx="60"');
  for (let i = 0; i < 7; i++) s += `<ellipse cx="${120 + (i % 3) * 26}" cy="${900 - i * 40}" rx="22" ry="54" fill="#5A5A5A" transform="rotate(${(i % 2 ? 30 : -30)} ${120 + (i % 3) * 26} ${900 - i * 40})"/>`;
  return s;
}

/** The café at night: city window, string lights, a round table between two chairs. */
export function cafe(t = 0, { table = true } = {}) {
  let s = `<defs>${grad("cf-w", "#1E1E1E", "#262626")}</defs>` + rect(-400, -400, 1880, 2800, "url(#cf-w)");
  s += rect(-40, 260, 1160, 760, "#121212");
  for (let i = 0; i < 12; i++) {
    const bx = -40 + i * 100, bh = 200 + ((i * 97) % 380);
    s += rect(bx, 1020 - bh, 90, bh, i % 2 ? "#2A2A2A" : "#303030");
    for (let j = 0; j < 8; j++) if ((i * 7 + j * 3) % 4 === 0) s += rect(bx + 12 + (j % 3) * 24, 1040 - bh + Math.floor(j / 3) * 40 + 20, 12, 16, "#F5F5F5", 'opacity="0.55"');
  }
  for (let i = 0; i < 4; i++) s += rect(-40 + i * 290, 260, 14, 760, "#3A3A3A");
  s += `<path d="M-60,200 Q540,330 1140,200" stroke="#5E5E5E" stroke-width="3" fill="none"/>`;
  for (let i = 0; i <= 14; i++) {
    const x = -60 + i * 86, y = 200 + 130 * (1 - Math.pow((x - 540) / 600, 2)) * 1, glow = 0.35 + 0.25 * Math.sin(t * 2 + i);
    s += `<circle cx="${x}" cy="${r1(y + 14)}" r="30" fill="#F5F5F5" opacity="${r1(glow * 0.25 * 100) / 100}"/><circle cx="${x}" cy="${r1(y + 14)}" r="8" fill="#F5F5F5"/>`;
  }
  for (let i = 0; i < 10; i++) s += `<circle cx="${(i * 137) % 1080}" cy="${400 + ((i * 211) % 500)}" r="${18 + (i % 4) * 10}" fill="#F5F5F5" opacity="0.05"/>`;
  s += rect(-400, 1360, 1880, 1200, "#1A1A1A");
  if (table) s += cafeTable();
  return s;
}
/** The table in front of the couple (drawn over their legs). */
export function cafeTable() {
  return `<path d="M120,1250 L960,1250 L1010,1950 L70,1950 Z" fill="#333333"/><path d="M120,1250 L960,1250 L966,1290 L114,1290 Z" fill="#454545"/>` +
    `<ellipse cx="540" cy="1250" rx="430" ry="40" fill="#4E4E4E"/>` +
    `<path d="M420,1200 L470,1200 L465,1238 L425,1238 Z" fill="#F5F5F5"/><ellipse cx="445" cy="1240" rx="40" ry="8" fill="#D9D9D9"/>` +
    `<path d="M610,1200 L660,1200 L655,1238 L615,1238 Z" fill="#F5F5F5"/><ellipse cx="635" cy="1240" rx="40" ry="8" fill="#D9D9D9"/>` +
    `<circle cx="540" cy="1205" r="46" fill="#F5F5F5" opacity="0.12"/><rect x="530" y="1196" width="20" height="40" rx="4" fill="#E6E6E6"/>`;
}

/** Backdrops for the occasions: an office, a traditional celebration, a party, an evening hall. */
export function occasion(kind, t = 0) {
  let s = "";
  if (kind === "formal") {
    s += walls("of", "#DADADA", "#C8C8C8", "#9E9E9E", "#8A8A8A");
    for (let i = 0; i < 5; i++) s += rect(-20 + i * 230, 200, 210, 900, "#EFEFEF") + rect(-20 + i * 230, 1100, 210, 14, "#B0B0B0");
    for (let i = 0; i < 8; i++) s += rect(20 + i * 140, 700 + ((i * 73) % 300), 70, 400, "#D0D0D0");
    s += rect(-100, 1330, 1280, 40, "#6E6E6E");
  } else if (kind === "traditional") {
    s += walls("tr", "#B8B8B8", "#A0A0A0", "#8A8A8A", "#757575");
    s += `<path d="M-100,160 Q540,420 1180,160 L1180,-200 L-100,-200 Z" fill="#7A7A7A"/>`;
    for (let i = 0; i < 9; i++) s += `<path d="M${-100 + i * 160},160 L${-20 + i * 160},300 L${60 + i * 160},160 Z" fill="${i % 2 ? "#5E5E5E" : "#909090"}"/>`;
    for (let i = 0; i < 5; i++) {
      const x = 120 + i * 210, y = 380 + (i % 2) * 70, g = 0.2 + 0.1 * Math.sin(t * 3 + i);
      s += `<line x1="${x}" y1="200" x2="${x}" y2="${y - 50}" stroke="#5E5E5E" stroke-width="3"/><circle cx="${x}" cy="${y}" r="70" fill="#F5F5F5" opacity="${r1(g * 100) / 100}"/>` +
        `<path d="M${x - 26},${y - 40} L${x + 26},${y - 40} L${x + 34},${y + 36} L${x - 34},${y + 36} Z" fill="#E6E6E6"/>`;
    }
    for (let i = 0; i < 14; i++) s += rect(-60 + i * 90, 1500, 60, 40, i % 2 ? "#6E6E6E" : "#5A5A5A");
  } else if (kind === "festive") {
    s += rect(-400, -400, 1880, 2800, "#121212");
    for (let i = 0; i < 26; i++) {
      const x = (i * 197) % 1100, y = 160 + ((i * 331) % 1200), r = 20 + (i % 5) * 16, o = 0.06 + 0.08 * (0.5 + 0.5 * Math.sin(t * 2.3 + i));
      s += `<circle cx="${x}" cy="${y}" r="${r}" fill="#F5F5F5" opacity="${r1(o * 100) / 100}"/>`;
    }
    for (let i = 0; i < 40; i++) {
      const x = (i * 89 + t * 30 * ((i % 3) + 1)) % 1100, y = (i * 151 + t * 120 * (1 + (i % 4) * 0.3)) % 1500;
      s += rect(x, y, 10, 22, i % 2 ? "#F5F5F5" : "#8A8A8A", `transform="rotate(${(i * 40 + t * 90) % 360} ${x} ${y})" opacity="0.8"`);
    }
    s += `<path d="M300,-100 L780,-100 L1000,1500 L80,1500 Z" fill="#F5F5F5" opacity="0.06"/>` + rect(-400, 1480, 1880, 900, "#1E1E1E");
  } else {
    s += walls("sp", "#2E2E2E", "#242424", "#3A3A3A", "#2A2A2A");
    s += `<path d="M200,1500 L200,640 Q540,260 880,640 L880,1500" stroke="#8A8A8A" stroke-width="18" fill="none"/>`;
    for (let i = 0; i < 22; i++) {
      const g = Math.PI * (1.05 + i * 0.043), x = 540 + 360 * Math.cos(g), y = 700 + 380 * Math.sin(g);
      s += `<circle cx="${r1(x)}" cy="${r1(y)}" r="${16 + (i % 3) * 6}" fill="${i % 2 ? "#D9D9D9" : "#A8A8A8"}"/>`;
    }
    s += `<circle cx="540" cy="200" r="160" fill="#F5F5F5" opacity="0.08"/><path d="M470,150 L610,150 L580,230 L500,230 Z" fill="#D9D9D9"/>`;
    s += `<ellipse cx="540" cy="1500" rx="420" ry="60" fill="#F5F5F5" opacity="0.08"/>`;
  }
  return s;
}

/** A front door, open by k (0 shut .. 1 open); the doorway shows a grey hall. */
export function doorway(k = 0, variant = 0) {
  let s = walls("dw" + variant, variant ? "#BDBDBD" : "#CFCFCF", variant ? "#ABABAB" : "#BCBCBC", "#9A9A9A", "#858585");
  s += rect(250, 360, 580, 1150, "#4A4A4A") + rect(280, 390, 520, 1110, "#E2E2E2") + rect(280, 1380, 520, 120, "#D0D0D0");
  const w = 520 * (1 - 0.82 * k);
  s += rect(280, 390, w, 1110, variant ? "#6A6A6A" : "#5A5A5A");
  if (w > 120) s += rect(280 + w - 60, 950, 30, 80, "#D9D9D9", 'rx="10"') + rect(300, 420, w - 40, 400, "#000", 'opacity="0.08"');
  s += rect(860, 900, 40, 60, "#3A3A3A", 'rx="8"') + `<circle cx="880" cy="930" r="12" fill="#D9D9D9"/>`;
  s += rect(330, 1510, 420, 40, "#6E6E6E", 'rx="10"');
  return s;
}

// ---- the app's floating cards (greys only, like the app) ---------------------------------------------------

/** A dark glass card at (x, y) (top-left, stage px). k fades and lifts it in. */
export function floatCard(root, { x, y, w = null, k = 1, html, cls = "", invert = false }) {
  if (k <= 0) return null;
  const c = el("div", { position: "absolute", left: `${x}px`, top: `${y}px`, ...(w ? { width: `${w}px` } : {}), padding: "22px 30px", borderRadius: "30px",
    background: invert ? "rgba(245,245,245,0.94)" : "rgba(8,8,8,0.84)", color: invert ? "#080808" : "#F5F5F5", boxShadow: "0 0 0 2px #2A2A2A, 0 30px 70px rgba(0,0,0,0.4)",
    opacity: String(Math.min(1, k)), transform: `translateY(${r1((1 - Math.min(1, k)) * 30)}px) scale(${r1((0.94 + 0.06 * Math.min(1, k)) * 1000) / 1000})`, fontWeight: "700" }, html);
  c.className = `float-card ${cls}`.trim();
  root.appendChild(c);
  return c;
}

/** The «قريباً» badge: on every shot of a feature that is not built yet. */
export const soonBadge = (text, size = 30) =>
  `<span class="soon-badge" style="display:inline-block;padding:6px 20px;border-radius:999px;background:#F5F5F5;color:#080808;font-size:${size}px;font-weight:700;box-shadow:0 0 0 2px #080808">${text}</span>`;

/** A row of occasion chips; the active one turns white. tap (0..1) draws a ring on it. */
export function occasionBar(root, { items, active = -1, tap = 0, k = 1, y = 250, title }) {
  const chips = items.map((it, i) => `<span class="chip" style="display:inline-block;margin:6px;padding:12px 26px;border-radius:999px;font-size:34px;` +
    `${i === active ? "background:#F5F5F5;color:#080808" : "background:#1E1E1E;color:#A8A8A8;box-shadow:0 0 0 2px #3A3A3A"};position:relative">${it}` +
    (i === active && tap > 0 && tap < 1 ? `<span style="position:absolute;left:50%;top:50%;width:${80 + 120 * tap}px;height:${80 + 120 * tap}px;margin:${-(40 + 60 * tap)}px 0 0 ${-(40 + 60 * tap)}px;border-radius:50%;border:5px solid #F5F5F5;opacity:${1 - tap}"></span>` : "") +
    `</span>`).join("");
  return floatCard(root, { x: 60, y, w: 960, k, cls: "occasion-bar", html: `<div style="font-size:30px;color:#858585;margin:0 6px 8px">${title}</div><div>${chips}</div>` });
}
