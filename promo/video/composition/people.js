// The cast of the story video (spec §13): Rana, Khaled, Lamees and the DOLAB courier, in every outfit, drawn in SVG.
// Flat vector, front view with a hint of three-quarter (the face turns with `facing`). Units: the feet stand on (0, 0)
// and the top of the head is near y = -990 (y grows down, as in SVG). The world around them is grey; skin and clothes
// keep their colours, because the clothes are what the story is about (spec §2: clothes are content).

const r1 = (n) => Math.round(n * 10) / 10;
const pt = (p) => `${r1(p[0])},${r1(p[1])}`;
const lerp = (a, b, k) => a + (b - a) * k;

/** Mix a #rrggbb colour toward black (k < 0) or white (k > 0). */
export function tone(hex, k) {
  const n = parseInt(hex.slice(1), 16), c = [n >> 16, (n >> 8) & 255, n & 255];
  const to = k < 0 ? 0 : 255, a = Math.abs(k);
  return "#" + c.map((v) => Math.round(v + (to - v) * a).toString(16).padStart(2, "0")).join("");
}

export const CAST = {
  rana: { skin: "#A26A47", hair: "#1B120E", build: "f", head: "hijab", lashes: true },
  khaled: { skin: "#7A4B2E", hair: "#16100C", build: "m", head: "short", beard: true },
  lamees: { skin: "#B98260", hair: "#2E1C14", build: "f", head: "curls", lashes: true },
  courier: { skin: "#6B4430", hair: "#141010", build: "m", head: "cap" },
};

// Outfits. "clash" is before DOLAB (colours that fight); "date" is the evening, where Rana's dusty rose and cream
// answer Khaled's navy, beige and dusty-rose pocket square; the festive looks match too (emerald and gold).
export const LOOKS = {
  rana: {
    clash: { scarf: "#B5D334", top: { kind: "tunic", color: "#F07F23" }, bottom: { kind: "skirt", color: "#7A3FA0", dots: "#E8457C" }, shoes: "#D7372F" },
    date: { scarf: "#EFE3D3", top: { kind: "dress", color: "#C9848A" }, belt: "#EFE3D3", shoes: "#D8B9A0", bag: "#EFE3D3" },
    formal: { scarf: "#A9BCD0", top: { kind: "blazer", color: "#2E3A59", inner: "#F4F1EA" }, bottom: { kind: "skirt", color: "#252F4A" }, shoes: "#1A1A1A", prop: "folder" },
    traditional: { toub: { color: "#D9822B", motif: "#F6C76A" }, top: { kind: "dress", color: "#7A2E1E" }, shoes: "#C9A54C" },
    festive: { scarf: "#D9C48F", top: { kind: "gown", color: "#1F6F5C", trim: "#C9A54C" }, belt: "#C9A54C", shoes: "#C9A54C" },
    special: { scarf: "#ECE8F2", top: { kind: "gown", color: "#B79CC9", trim: "#ECE8F2", sparkle: true }, cape: "#D7C8E6", shoes: "#D9D9E0" },
  },
  khaled: {
    clash: { top: { kind: "shirt", color: "#D7372F" }, tie: "#F2C230", bottom: { kind: "trousers", color: "#3E9B4F" }, shoes: "#7A4A25" },
    date: { top: { kind: "blazer", color: "#2E3A59", inner: "#F4F4F2" }, square: "#C9848A", bottom: { kind: "trousers", color: "#C8B79A" }, shoes: "#6B4A33" },
    formal: { top: { kind: "blazer", color: "#3B3F45", inner: "#F4F4F2" }, tie: "#7A1F2B", bottom: { kind: "trousers", color: "#3B3F45" }, shoes: "#141414", prop: "briefcase" },
    traditional: { emma: "#FAFAF7", top: { kind: "jalabiya", color: "#F3F1EC" }, shawl: "#D9D2C2", shoes: "#8B5A2B" },
    festive: { top: { kind: "blazer", color: "#1F6F5C", inner: "#1A1A1A" }, square: "#C9A54C", bottom: { kind: "trousers", color: "#151515" }, shoes: "#151515" },
  },
  lamees: {
    casual: { top: { kind: "sweater", color: "#D9A441" }, bottom: { kind: "trousers", color: "#4A6FA5" }, shoes: "#F2F2F2", earrings: "#C9A54C" },
  },
  courier: {
    uniform: { top: { kind: "polo", color: "#6E6E6E", logo: true }, bottom: { kind: "trousers", color: "#3A3A3A" }, shoes: "#141414", cap: "#4A4A4A" },
  },
};

const BUILD = {
  m: { sh: 102, waist: 82, hip: 86, neck: 21, arm: [200, 186], sleeve: 46, hand: 22 },
  f: { sh: 88, waist: 66, hip: 90, neck: 18, arm: [190, 178], sleeve: 40, hand: 19 },
};

// Hand targets for the screen-left (a) and screen-right (b) arms. A scene can also pass its own { a, b }.
export const POSES = {
  stand: { a: [-116, -392], b: [116, -392] },
  hips: { a: [-100, -545], b: [100, -545] },
  ear: { a: [-116, -392], b: [58, -868], phone: "ear" },
  look: { a: [-116, -392], b: [36, -600], phone: "hand", fore: 0.5 },
  hold: { a: [-116, -392], b: [150, -880], hanger: true },
  wave: { a: [-116, -392], b: [205, -1010] },
  point: { a: [-116, -392], b: [255, -730] },
  shy: { a: [-58, -842], b: [100, -545] },
  laugh: { a: [-18, -826], b: [40, -540], fore: 0.6 },
  chin: { a: [-40, -560], b: [10, -800], fore: 0.6 },
  box: { a: [-80, -548], b: [80, -548], box: true, fore: 0.42 },
  open: { a: [-225, -650], b: [225, -650] },
  cheer: { a: [-185, -1005], b: [185, -1005] },
};

/** Blend two poses (their hand targets) by k. */
export function blendPose(p, q, k) {
  const P = typeof p === "string" ? POSES[p] : p, Q = typeof q === "string" ? POSES[q] : q;
  const mix = (u, v) => [lerp(u[0], v[0], k), lerp(u[1], v[1], k)];
  return { ...(k < 0.5 ? P : Q), a: mix(P.a, Q.a), b: mix(P.b, Q.b), fore: lerp(P.fore ?? 1, Q.fore ?? 1, k) };
}

/** Two-bone arm: the elbow that sits outward and low. Returns [shoulder, elbow, hand]. */
function arm(S, H, l1, l2, side) {
  let dx = H[0] - S[0], dy = H[1] - S[1], d = Math.hypot(dx, dy);
  const dd = Math.min(Math.max(d, Math.abs(l1 - l2) + 1), l1 + l2 - 1);
  const ux = dx / (d || 1), uy = dy / (d || 1);
  const A = Math.acos((l1 * l1 + dd * dd - l2 * l2) / (2 * l1 * dd)), base = Math.atan2(uy, ux);
  const cand = [base + A, base - A].map((g) => [S[0] + l1 * Math.cos(g), S[1] + l1 * Math.sin(g)]);
  const score = (E) => 0.45 * side * E[0] + E[1]; // elbows hang down, a little outward
  const E = score(cand[0]) >= score(cand[1]) ? cand[0] : cand[1];
  return [S, E, [S[0] + ux * dd, S[1] + uy * dd]];
}

/** Blinks at their own rhythm per character (seed), 0 (open) .. 1 (closed). */
export function blinkAt(t, seed = 0) {
  const period = 3.1 + (seed % 5) * 0.37, ph = (t + seed * 1.37) % period;
  return ph < 0.14 ? 1 - Math.abs(ph - 0.07) / 0.07 : 0;
}

// ---- pieces ---------------------------------------------------------------------------------------------------

const P = (d, fill, more = "") => `<path d="${d}" fill="${fill}"${more ? " " + more : ""}/>`;
/** The same shape again under the shared light: darker on the left, a touch lighter on the right. */
const lit = (d, more = "") => `<path d="${d}" fill="url(#dolab-light)"${more ? " " + more : ""}/>`;
export const LIGHT = `<linearGradient id="dolab-light" x1="0" x2="1" y1="0" y2="0"><stop offset="0" stop-color="#000" stop-opacity="0.2"/>` +
  `<stop offset="0.45" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#FFF" stop-opacity="0.08"/></linearGradient>`;
const line = (pts, color, w, more = "") => `<polyline points="${pts.map(pt).join(" ")}" fill="none" stroke="${color}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"${more ? " " + more : ""}/>`;

function shoes(o, long) {
  const c = o.shoes ?? "#222", x = long ? 36 : 50, rx = long ? 30 : 42;
  return [-1, 1].map((s) => `<ellipse cx="${s * x}" cy="-24" rx="${rx}" ry="${long ? 17 : 24}" fill="${c}"/>` +
    `<path d="M${s * x - rx * 0.8},-12 Q${s * x},-4 ${s * x + rx * 0.8},-12" stroke="${tone(c, -0.35)}" stroke-width="4" fill="none"/>`).join("");
}

function legs(o) {
  const c = o.bottom.color, k = tone(c, -0.18);
  return [-1, 1].map((s) => P(`M${s * 88},-470 L${s * 6},-470 L${s * 12},-48 L${s * 80},-48 Z`, c) + lit(`M${s * 88},-470 L${s * 6},-470 L${s * 12},-48 L${s * 80},-48 Z`) +
    line([[s * 46, -440], [s * 47, -70]], k, 3)).join("") + shoes(o, false);
}

function skirt(o, b) {
  const c = o.bottom.color;
  const d = `M${-b.waist - 4},-545 C${-110},-380 ${-128},-200 -140,-50 Q0,-30 140,-50 C128,-200 110,-380 ${b.waist + 4},-545 Z`;
  let s = P(d, c) + lit(d);
  if (o.bottom.dots) for (let i = 0; i < 26; i++) {
    const y = -520 + ((i * 37) % 460), w = 70 + (y + 520) * 0.15, x = (((i * 53) % 100) / 50 - 1) * w;
    s += `<circle cx="${r1(x)}" cy="${y}" r="9" fill="${o.bottom.dots}"/>`;
  }
  s += line([[-30, -500], [-52, -70]], tone(c, -0.15), 4) + line([[34, -500], [58, -70]], tone(c, -0.15), 4);
  return s;
}

/** The torso and anything hanging from it to the hem, by the kind of top. */
function torso(o, b, who) {
  const t = o.top, c = t.color, dk = tone(c, -0.16), sh = b.sh, n = b.neck;
  const shoulders = `M${-n},-792 C${-n - 28},-786 ${-sh + 14},-780 ${-sh + 2},-766 C${-sh - 8},-754 ${-sh - 6},-730 ${-sh + 2},-700`;
  const back = `L${sh - 2},-700 C${sh + 6},-730 ${sh + 8},-754 ${sh - 2},-766 C${sh - 14},-780 ${n + 28},-786 ${n},-792 Z`;
  let hemY = -452, out = "";
  const body = (hem) => {
    if (hem === "hip") return `${shoulders} L${-b.waist - 6},-545 C${-b.hip - 2},-500 ${-b.hip},-470 ${-b.hip + 2},${hemY} L${b.hip - 2},${hemY} C${b.hip},-470 ${b.hip + 2},-500 ${b.waist + 6},-545 ${back}`;
    if (hem === "knee") return `${shoulders} L${-b.waist - 4},-545 C${-100},-470 ${-114},-380 -120,-292 Q0,-276 120,-292 C114,-380 100,-470 ${b.waist + 4},-545 ${back}`;
    if (hem === "ankle") return `${shoulders} L${-b.waist - 4},-545 C${-104},-380 ${-130},-200 -146,-46 Q0,-26 146,-46 C130,-200 104,-380 ${b.waist + 4},-545 ${back}`;
    if (hem === "gown") return `${shoulders} L${-b.waist - 2},-548 C${-120},-380 ${-160},-180 -182,-40 Q0,-14 182,-40 C160,-180 120,-380 ${b.waist + 2},-548 ${back}`;
    return `${shoulders} L${-sh + 10},-560 C${-sh + 6},-380 ${-sh},-200 ${-sh - 20},-42 Q0,-28 ${sh + 20},-42 C${sh},-200 ${sh - 6},-380 ${sh - 10},-560 ${back}`; // robe
  };
  if (t.kind === "dress" || t.kind === "gown") {
    out += P(body(t.kind === "gown" ? "gown" : "ankle"), c) + lit(body(t.kind === "gown" ? "gown" : "ankle"));
    out += line([[-36, -500], [-66, -60]], dk, 4) + line([[38, -500], [70, -60]], dk, 4);
    if (t.trim) {
      out += P(`M${-n - 6},-792 Q0,-736 ${n + 6},-792 L${n + 2},-784 Q0,-748 ${-n - 2},-784 Z`, t.trim);
      out += `<path d="M-182,-40 Q0,-14 182,-40" stroke="${t.trim}" stroke-width="12" fill="none"/>`;
      out += `<path d="M-160,-150 Q0,-128 160,-150" stroke="${t.trim}" stroke-width="5" fill="none" opacity="0.8"/>`;
    }
    if (t.sparkle) for (let i = 0; i < 22; i++) {
      const y = -700 + ((i * 41) % 640), w = 60 + (y + 700) * 0.17, x = (((i * 61) % 100) / 50 - 1) * w;
      out += `<path d="M${r1(x)},${y - 9} L${r1(x + 3)},${y} L${r1(x)},${y + 9} L${r1(x - 3)},${y} Z" fill="#FFFFFF" opacity="0.85"/>`;
    }
  } else if (t.kind === "tunic") {
    out += P(body("knee"), c) + lit(body("knee")) + line([[-30, -520], [-48, -300]], dk, 4);
  } else if (t.kind === "jalabiya") {
    out += P(body("robe"), c) + lit(body("robe"));
    out += line([[0, -786], [0, -640]], dk, 4) + line([[-50, -500], [-70, -60]], dk, 3) + line([[52, -500], [74, -60]], dk, 3);
  } else {
    out += P(body("hip"), c) + lit(body("hip"));
    if (t.kind === "sweater") out += `<path d="M${-n - 6},-792 Q0,-760 ${n + 6},-792" stroke="${dk}" stroke-width="10" fill="none"/>` +
      `<path d="M${-b.hip + 2},-462 L${b.hip - 2},-462" stroke="${dk}" stroke-width="12"/>`;
    if (t.kind === "shirt" || t.kind === "polo") {
      out += P(`M${-n - 2},-794 L${-n - 26},-772 L-4,-750 Z`, tone(c, 0.12)) + P(`M${n + 2},-794 L${n + 26},-772 L4,-750 Z`, tone(c, 0.12));
      out += [-720, -660, -600, -540].slice(0, t.kind === "polo" ? 1 : 4).map((y) => `<circle cx="0" cy="${y}" r="4.5" fill="${dk}"/>`).join("");
      out += line([[0, -752], [0, t.kind === "polo" ? -690 : -460]], dk, 2.5);
    }
    if (t.logo) out += `<image href="/promo/video/assets/icon.svg" x="${sh - 62}" y="-718" width="34" height="34"/>`;
    if (t.kind === "blazer") {
      out += P(`M${-n - 4},-792 L${n + 4},-792 L0,-606 Z`, t.inner);
      out += P(`M${-n - 4},-792 L${-n - 22},-780 L-3,-742 Z`, tone(t.inner, -0.08)) + P(`M${n + 4},-792 L${n + 22},-780 L3,-742 Z`, tone(t.inner, -0.08));
      out += P(`M${-n - 4},-792 L${-n - 36},-742 L${-n - 14},-712 L0,-606 L${-n + 2},-700 Z`, dk);
      out += P(`M${n + 4},-792 L${n + 36},-742 L${n + 14},-712 L0,-606 L${n - 2},-700 Z`, dk);
      out += `<circle cx="0" cy="-575" r="5" fill="${tone(c, -0.4)}"/><circle cx="0" cy="-520" r="5" fill="${tone(c, -0.4)}"/>`;
      out += line([[0, -606], [0, -455]], dk, 2.5) + line([[sh - 52, -690], [sh - 18, -690]], dk, 3);
    }
  }
  if (o.tie) out += P(`M-11,-790 L11,-790 L8,-768 L-8,-768 Z`, tone(o.tie, -0.12)) + P(`M-8,-768 L8,-768 L17,-580 L0,-556 L-17,-580 Z`, o.tie);
  if (o.square) out += P(`M${sh - 50},-690 L${sh - 43},-712 L${sh - 34},-698 L${sh - 25},-716 L${sh - 20},-690 Z`, o.square);
  if (o.belt) out += `<rect x="${-b.waist - 4}" y="-556" width="${2 * b.waist + 8}" height="20" rx="6" fill="${o.belt}"/>`;
  void who;
  return out;
}

/** The face: eyes, brows, nose, mouth and cheeks, turned a little toward `facing`. */
function face(c, e, facing) {
  const dx = 7 * facing, ink = "#24160F", lip = tone(c.skin, -0.45);
  let s = "";
  const mood = e.mood ?? "neutral";
  // Brows: up raises both, angle > 0 lifts the inner ends (worried), < 0 drops them (frustrated).
  const up = e.browUp ?? { happy: 0.3, worried: 0.2, frustrated: -0.2, surprised: 1, laugh: 0.4, shy: 0.1, excited: 0.8 }[mood] ?? 0;
  const ang = e.browAngle ?? { worried: 1, frustrated: -1, shy: 0.4, sad: 1 }[mood] ?? 0;
  for (const sd of [-1, 1]) {
    const xi = dx + sd * 16, xo = dx + sd * 46, y = -918 - up * 9;
    s += line([[xi, y - ang * 7], [(xi + xo) / 2, y - 4 - ang * 2], [xo, y + ang * 3]], c.hair, 6.5);
  }
  // Eyes.
  const blink = e.blink ?? 0, look = e.look ?? [0, 0];
  for (const sd of [-1, 1]) {
    const x = dx + sd * 30, y = -886;
    if (mood === "laugh" || (mood === "excited" && e.squint)) s += line([[x - 11, y + 3], [x, y - 8], [x + 11, y + 3]], ink, 5);
    else if (blink > 0.55) s += line([[x - 10, y + 1], [x, y + 4], [x + 10, y + 1]], ink, 4.5);
    else {
      const ry = (mood === "surprised" ? 12.5 : mood === "shy" ? 8 : 10.5) * (1 - blink * 0.8);
      s += `<ellipse cx="${r1(x + look[0] * 3)}" cy="${r1(y + look[1] * 3)}" rx="8.5" ry="${r1(ry)}" fill="${ink}"/>`;
      s += `<circle cx="${r1(x + look[0] * 3 + 3)}" cy="${r1(y + look[1] * 3 - 4)}" r="3" fill="#FFFFFF"/>`;
      if (c.lashes) s += line([[x + sd * 8, y - 6], [x + sd * 15, y - 11]], ink, 3.5);
    }
  }
  // Nose.
  s += `<path d="M${r1(dx * 1.6 - 2)},-878 Q${r1(dx * 1.6 + 7)},-862 ${r1(dx * 1.6 - 4)},-856" stroke="${tone(c.skin, -0.3)}" stroke-width="4.5" fill="none" stroke-linecap="round"/>`;
  // Cheeks.
  const blush = e.blush ?? 0;
  for (const sd of [-1, 1]) s += `<ellipse cx="${dx + sd * 46}" cy="-852" rx="17" ry="9.5" fill="#E0606A" opacity="${r1((0.12 + 0.5 * blush) * 100) / 100}"/>`;
  // Mouth: open with the voice, otherwise the mood's shape.
  const mx = dx * 1.2, my = -834, talk = Math.min(1, e.talk ?? 0);
  const smile = e.smile ?? { happy: 0.9, laugh: 1, excited: 1, worried: -0.35, frustrated: -0.6, shy: 0.6, surprised: 0, neutral: 0.35 }[mood] ?? 0.3;
  if (mood === "laugh" || talk > 0.07) {
    const open = mood === "laugh" ? Math.max(0.75, talk) : talk, w = 17 + 6 * open + Math.max(0, smile) * 3, h = 6 + 20 * open;
    const lift = Math.max(0, smile) * 4;
    s += `<path d="M${r1(mx - w)},${r1(my - lift)} Q${r1(mx)},${r1(my - 4 - lift * 0.5)} ${r1(mx + w)},${r1(my - lift)} Q${r1(mx + w * 0.8)},${r1(my + h)} ${r1(mx)},${r1(my + h)} Q${r1(mx - w * 0.8)},${r1(my + h)} ${r1(mx - w)},${r1(my - lift)} Z" fill="#3A1410"/>`;
    if (open > 0.3) s += `<path d="M${r1(mx - w * 0.72)},${r1(my - lift * 0.6 - 1)} Q${r1(mx)},${r1(my - 3)} ${r1(mx + w * 0.72)},${r1(my - lift * 0.6 - 1)} L${r1(mx + w * 0.6)},${r1(my + 4)} Q${r1(mx)},${r1(my + 6)} ${r1(mx - w * 0.6)},${r1(my + 4)} Z" fill="#F5F1EA"/>`;
    if (open > 0.45) s += `<ellipse cx="${r1(mx)}" cy="${r1(my + h - 5)}" rx="${r1(w * 0.45)}" ry="${r1(3 + 3 * open)}" fill="#C25A57"/>`;
  } else if (mood === "surprised") {
    s += `<ellipse cx="${r1(mx)}" cy="${my + 2}" rx="8" ry="11" fill="#3A1410"/>`;
  } else {
    const w = 17;
    s += `<path d="M${r1(mx - w)},${r1(my - smile * 3)} Q${r1(mx)},${r1(my + smile * 13)} ${r1(mx + w)},${r1(my - smile * 3)}" stroke="${lip}" stroke-width="5.5" fill="none" stroke-linecap="round"/>`;
  }
  return s;
}

const FACE = "M-76,-888 C-76,-950 -42,-978 0,-978 C42,-978 76,-950 76,-888 C76,-836 44,-794 0,-790 C-44,-794 -76,-836 -76,-888 Z";
const HOLE = "M-64,-892 C-64,-936 -36,-956 0,-956 C36,-956 64,-936 64,-892 C64,-842 38,-800 0,-797 C-38,-800 -64,-842 -64,-892 Z";
const WRAP = "M-100,-892 C-102,-968 -56,-1010 0,-1010 C56,-1010 102,-968 100,-892 C99,-850 94,-818 104,-772 L-104,-772 C-94,-818 -99,-850 -100,-892 Z";

/** What sits behind the body: the back of a scarf or toub, curls, a cape. */
function behind(c, o, b) {
  let s = "";
  const scarf = o.toub?.color ?? o.scarf;
  if (c.head === "hijab") s += P(WRAP, scarf) + lit(WRAP);
  if (o.toub) s += P(`M-104,-780 C-150,-560 -170,-300 -176,-60 L176,-60 C170,-300 150,-560 104,-780 Z`, tone(o.toub.color, -0.12));
  if (o.cape) s += P(`M${-b.sh},-770 C-170,-560 -200,-300 -205,-36 L205,-36 C200,-300 170,-560 ${b.sh},-770 Z`, o.cape, 'opacity="0.9"');
  if (c.head === "curls") {
    const curls = [];
    for (let i = 0; i <= 12; i++) { const g = Math.PI * (1.05 + i * 0.075); curls.push([96 * Math.cos(g), -902 + 92 * Math.sin(g), 36]); }
    for (const sd of [-1, 1]) curls.push([sd * 96, -852, 36], [sd * 104, -806, 34], [sd * 102, -760, 30], [sd * 88, -726, 24]);
    s += curls.map(([x, y, r]) => `<circle cx="${r1(x)}" cy="${r1(y)}" r="${r}" fill="${c.hair}"/>`).join("");
    s += curls.filter((_, i) => i % 3 === 0).map(([x, y]) => `<circle cx="${r1(x - 8)}" cy="${r1(y - 10)}" r="10" fill="${tone(c.hair, 0.12)}"/>`).join("");
  }
  return s;
}

/** Hair, scarf front, turban or cap: what frames the face. */
function headwear(c, o) {
  let s = "";
  const scarf = o.toub?.color ?? o.scarf;
  if (c.head === "hijab") {
    s += P(`${WRAP} ${HOLE}`, scarf, 'fill-rule="evenodd"');
    s += `<path d="M-64,-930 C-40,-962 40,-962 64,-930" stroke="${tone(scarf, -0.12)}" stroke-width="5" fill="none"/>`;
    if (o.toub) for (let i = 0; i < 16; i++) {
      const g = Math.PI * (1.02 + i * 0.062), x = 84 * Math.cos(g), y = -900 + 92 * Math.sin(g);
      s += `<circle cx="${r1(x)}" cy="${r1(y)}" r="5" fill="${o.toub.motif}"/>`;
    }
  }
  if (c.head === "short") {
    if (o.emma) {
      s += P("M-90,-902 C-100,-990 -44,-1040 0,-1040 C44,-1040 100,-990 90,-902 C60,-926 -60,-926 -90,-902 Z", o.emma);
      for (const [a, b2] of [[-70, -960], [-50, -1000], [-20, -1025]]) s += `<path d="M${a},${b2 + 50} Q${-a * 0.3},${b2} ${-a},${b2 + 30}" stroke="${tone(o.emma, -0.14)}" stroke-width="5" fill="none"/>`;
    } else {
      s += P("M-80,-884 C-86,-952 -46,-998 6,-996 C56,-994 88,-956 80,-884 C76,-906 70,-924 60,-934 C30,-926 -18,-936 -52,-948 C-66,-932 -76,-910 -80,-884 Z", c.hair);
      s += `<path d="M-30,-976 Q10,-990 46,-970" stroke="${tone(c.hair, 0.18)}" stroke-width="6" fill="none" stroke-linecap="round"/>`;
      for (const sd of [-1, 1]) s += `<rect x="${sd > 0 ? 68 : -76}" y="-904" width="8" height="34" rx="4" fill="${c.hair}"/>`;
    }
  }
  if (c.head === "curls") {
    for (let i = 0; i < 7; i++) s += `<circle cx="${-54 + i * 18}" cy="${-952 + (i % 2) * 8}" r="${20 - (i % 2) * 3}" fill="${c.hair}"/>`;
  }
  if (c.head === "cap") {
    s += P("M-78,-924 C-80,-986 -40,-1008 0,-1008 C40,-1008 80,-986 78,-924 Z", o.cap);
    s += P("M-84,-926 Q0,-948 92,-926 Q100,-912 84,-908 Q0,-930 -84,-912 Z", tone(o.cap, -0.3));
    s += `<image href="/promo/video/assets/icon.svg" x="-17" y="-990" width="34" height="34"/>`;
  }
  return s;
}

/** A garment on a hanger, hook at (0, 0): for closets, piles and the hand that holds one up. */
export function garment(kind, color, { dots = null, stripe = null } = {}) {
  const dk = tone(color, -0.18);
  let s = `<path d="M0,0 Q0,-14 10,-14 Q18,-14 16,-4" stroke="#8A8A8A" stroke-width="4" fill="none"/>` +
    `<path d="M-62,34 L0,6 L62,34" stroke="#8A8A8A" stroke-width="6" fill="none" stroke-linecap="round"/>`;
  if (kind === "shirt" || kind === "tee") {
    s += P("M-24,10 L-64,26 L-88,74 L-66,90 L-52,64 L-52,190 L52,190 L52,64 L66,90 L88,74 L64,26 L24,10 Q0,30 -24,10 Z", color);
    s += `<path d="M0,26 L0,190" stroke="${dk}" stroke-width="3"/>`;
  } else if (kind === "dress") {
    s += P("M-22,10 L-48,24 L-46,90 L-84,250 Q0,266 84,250 L46,90 L48,24 L22,10 Q0,30 -22,10 Z", color);
    s += `<path d="M-46,96 Q0,104 46,96" stroke="${dk}" stroke-width="5" fill="none"/>`;
  } else if (kind === "trousers") {
    s += P("M-50,12 L50,12 L56,230 L14,230 L0,80 L-14,230 L-56,230 Z", color);
  } else if (kind === "skirt") {
    s += P("M-46,14 L46,14 L80,200 Q0,214 -80,200 Z", color);
  } else if (kind === "jacket") {
    s += P("M-26,10 L-66,24 L-92,180 L-70,190 L-58,90 L-56,200 L56,200 L58,90 L70,190 L92,180 L66,24 L26,10 L0,120 Z", color);
  }
  if (dots) for (let i = 0; i < 12; i++) s += `<circle cx="${-36 + ((i * 29) % 72)}" cy="${40 + ((i * 47) % 150)}" r="6" fill="${dots}"/>`;
  if (stripe) for (let y = 40; y < 190; y += 26) s += `<rect x="-52" y="${y}" width="104" height="8" fill="${stripe}"/>`;
  return s;
}

/** The phone in a hand: a dark slab with a bright screen, tilted by angle (degrees). */
export function handPhone(x, y, angle = -8, s = 1) {
  return `<g transform="translate(${r1(x)} ${r1(y)}) rotate(${angle}) scale(${s})"><rect x="-25" y="-52" width="50" height="100" rx="10" fill="#161616"/>` +
    `<rect x="-21" y="-46" width="42" height="88" rx="7" fill="#F5F5F5"/><rect x="-8" y="-43" width="16" height="4" rx="2" fill="#161616"/></g>`;
}

/** The DOLAB box: black, the white logo, a grey ribbon. */
export function box(x, y, s = 1) {
  return `<g transform="translate(${r1(x)} ${r1(y)}) scale(${s})"><rect x="-105" y="-62" width="210" height="140" rx="10" fill="#101010"/>` +
    `<path d="M-105,-52 L-88,-84 L88,-84 L105,-52 Z" fill="#2A2A2A"/><rect x="-10" y="-84" width="20" height="162" fill="#5E5E5E"/>` +
    `<image href="/promo/video/assets/icon.svg" x="-34" y="-22" width="68" height="68"/></g>`;
}

/**
 * A person, as an SVG <g>. o: { look, pose (name or { a, b }), x, y, s (scale), facing (1 right, -1 left), t (for
 * blinking and breathing), face: { mood, talk, blush, look, blink, browUp, browAngle, squint }, tilt (head, degrees),
 * phone: "hand" | "ear" | null (overrides the pose), hanger: { kind, color, dots }, prop }.
 */
export function person(who, o = {}) {
  const c = CAST[who], b = BUILD[c.build];
  const look = LOOKS[who][o.look ?? Object.keys(LOOKS[who])[0]];
  const facing = o.facing ?? 1, t = o.t ?? 0, seed = { rana: 1, khaled: 2, lamees: 3, courier: 4 }[who];
  let pose = typeof o.pose === "object" ? o.pose : POSES[o.pose ?? "stand"];
  if (facing < 0) pose = { ...pose, a: [-pose.b[0], pose.b[1]], b: [-pose.a[0], pose.a[1]], flip: true };
  const breathe = Math.sin(t * 2.2 + seed) * 3;
  const skirtLike = ["dress", "gown", "tunic", "jalabiya"].includes(look.top.kind) || look.bottom?.kind === "skirt";
  const long = ["dress", "gown", "jalabiya"].includes(look.top.kind) || look.bottom?.kind === "skirt";

  let s = behind(c, look, b);
  if (look.bottom?.kind === "trousers" && !skirtLike) s += legs(look);
  if (look.top.kind === "tunic") s += P("M-52,-300 L-46,-48 L-14,-48 L-10,-300 Z M52,-300 L46,-48 L14,-48 L10,-300 Z", tone(look.bottom.color, -0.25));
  if (long || look.top.kind === "tunic") s += shoes(look, true);
  if (look.bottom?.kind === "skirt") s += skirt(look, b);
  s += `<g transform="translate(0 ${r1(breathe * 0.5)})">` + torso(look, b, who);
  if (look.toub) {
    const tc = look.toub.color;
    s += P("M-104,-778 C-60,-700 60,-560 120,-430 C130,-300 140,-180 150,-70 L60,-60 C40,-200 10,-360 -70,-470 C-100,-560 -112,-680 -104,-778 Z", tc);
    s += `<path d="M-90,-700 C-20,-600 70,-500 118,-420" stroke="${tone(tc, -0.18)}" stroke-width="5" fill="none"/>`;
    for (let i = 0; i < 30; i++) {
      const k = (i * 0.618) % 1, y = -740 + k * 660, x = lerp(-90, 120, (y + 740) / 660) + (((i * 37) % 40) - 20);
      s += `<circle cx="${r1(x)}" cy="${r1(y)}" r="6" fill="${look.toub.motif}"/>`;
    }
  }
  if (look.shawl) for (const sd of [-1, 1]) {
    s += P(`M${sd * 30},-792 C${sd * 70},-780 ${sd * 92},-760 ${sd * 86},-700 L${sd * 74},-500 L${sd * 38},-500 L${sd * 44},-700 Z`, look.shawl);
    for (let i = 0; i < 6; i++) s += `<rect x="${r1(sd > 0 ? 40 + i * 6 : -74 + i * 6)}" y="-500" width="3" height="18" fill="${tone(look.shawl, -0.2)}"/>`;
  }
  if (c.head === "hijab") {
    const sc = look.toub?.color ?? look.scarf;
    s += P("M-100,-870 C-86,-808 -52,-792 0,-790 C52,-792 86,-808 100,-870 L124,-706 C84,-650 -84,-650 -124,-706 Z", sc);
    s += `<path d="M-90,-760 C-40,-716 40,-716 90,-760" stroke="${tone(sc, -0.14)}" stroke-width="5" fill="none"/>`;
  } else s += `<rect x="${-b.neck}" y="-812" width="${2 * b.neck}" height="58" fill="${tone(c.skin, -0.14)}"/>`;
  // Head (tilts around the neck).
  s += `<g transform="rotate(${r1((o.tilt ?? 0) * facing)} 0 -800)">`;
  if (c.head !== "hijab") for (const sd of [-1, 1]) s += `<ellipse cx="${sd * 74}" cy="-878" rx="11" ry="17" fill="${c.skin}"/>`;
  if (look.earrings) for (const sd of [-1, 1]) s += `<circle cx="${sd * 76}" cy="-852" r="9" fill="none" stroke="${look.earrings}" stroke-width="4"/>`;
  s += P(FACE, c.skin) + lit(FACE, 'opacity="0.7"');
  if (c.beard) {
    s += P("M-77,-884 C-77,-830 -48,-786 0,-782 C48,-786 77,-830 77,-884 L70,-880 C64,-848 46,-826 26,-824 C16,-830 -16,-830 -26,-824 C-46,-826 -64,-848 -70,-880 Z", c.hair, 'opacity="0.92"');
  }
  const fe = { blink: blinkAt(t, seed), ...(o.face ?? {}) };
  s += face(c, fe, facing);
  if (c.beard) s += `<path d="M${-24 + 8 * facing},-846 Q${8 * facing},-860 ${24 + 8 * facing},-846 Q${12 + 8 * facing},-842 ${8 * facing},-847 Q${-12 + 8 * facing},-842 ${-24 + 8 * facing},-846 Z" fill="${c.hair}"/>`;
  s += headwear(c, look);
  s += "</g></g>";

  // Arms, hands and what they hold.
  const shX = b.sh - 12, shY = -752 + breathe * 0.5;
  const phoneMode = o.phone !== undefined ? o.phone : pose.phone;
  const sleeve = look.top.kind === "blazer" ? look.top.color : look.toub ? look.top.color : look.top.color;
  const cuff = look.top.kind === "blazer" ? look.top.inner : look.top.trim ?? null;
  for (const [key, side] of [["a", -1], ["b", 1]]) {
    const [S, E, H] = arm([side * shX, shY], pose[key], b.arm[0], b.arm[1] * (pose.fore ?? 1), side);
    const holdsPhone = phoneMode && key === (pose.flip ? "a" : "b");
    if (holdsPhone && phoneMode === "ear") s += handPhone(H[0] - side * 4, H[1] - 6, side * 12);
    s += line([S, E, H], sleeve, b.sleeve);
    if (look.toub) s += line([S, [lerp(S[0], E[0], 0.9), lerp(S[1], E[1], 0.9)]], look.toub.color, b.sleeve + 8);
    if (cuff) { const k = 0.82; s += line([[lerp(E[0], H[0], k), lerp(E[1], H[1], k)], [lerp(E[0], H[0], 0.9), lerp(E[1], H[1], 0.9)]], cuff, b.sleeve - 2); }
    if (holdsPhone && phoneMode === "hand") s += handPhone(H[0] + side * 2, H[1] - 44, -side * 8);
    s += `<circle cx="${r1(H[0])}" cy="${r1(H[1])}" r="${b.hand}" fill="${c.skin}"/>`;
    s += `<ellipse cx="${r1(H[0] - side * 10)}" cy="${r1(H[1] - 10)}" rx="9" ry="12" fill="${tone(c.skin, -0.08)}"/>`;
    if (pose.hanger && key === (pose.flip ? "a" : "b") && o.hanger) s += `<g transform="translate(${r1(H[0])} ${r1(H[1] - 14)})">${garment(o.hanger.kind, o.hanger.color, o.hanger)}</g>`;
    if ((o.prop ?? look.prop) === "folder" && key === (pose.flip ? "b" : "a")) s += `<rect x="${r1(H[0] - 46)}" y="${r1(H[1] - 120)}" width="92" height="124" rx="6" fill="#E6E6E6" transform="rotate(${-side * 6} ${r1(H[0])} ${r1(H[1])})"/>`;
    if ((o.prop ?? look.prop) === "briefcase" && key === (pose.flip ? "b" : "a")) s += `<g transform="translate(${r1(H[0])} ${r1(H[1])})"><path d="M-18,4 L-18,-10 L18,-10 L18,4" stroke="#4A3020" stroke-width="7" fill="none"/><rect x="-62" y="4" width="124" height="92" rx="10" fill="#6B4528"/><rect x="-62" y="36" width="124" height="6" fill="#4A3020"/></g>`;
    if (look.bag && key === (pose.flip ? "a" : "b") && !holdsPhone && !pose.box) s += `<g transform="translate(${r1(lerp(E[0], H[0], 0.55))} ${r1(lerp(E[1], H[1], 0.55))})"><path d="M-22,0 Q0,-34 22,0" stroke="${tone(look.bag, -0.2)}" stroke-width="5" fill="none"/><rect x="-36" y="0" width="72" height="54" rx="12" fill="${look.bag}"/></g>`;
  }
  if (pose.box) s += box((pose.a[0] + pose.b[0]) / 2, (pose.a[1] + pose.b[1]) / 2 + 20, 0.9);
  const x = o.x ?? 0, y = o.y ?? 0, sc = o.s ?? 1;
  return `<g class="person" data-who="${who}" data-look="${o.look ?? ""}" transform="translate(${r1(x)} ${r1(y)}) scale(${sc})"><defs>${LIGHT}</defs>${s}</g>`;
}
