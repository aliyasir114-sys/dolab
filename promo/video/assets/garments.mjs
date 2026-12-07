// Twelve flat-lay garments drawn in code for the promo video's demo wardrobe
// (spec §9, revised: drawn by this project, no third-party images).
// Each GARMENTS[key]() returns a complete 1080x1350 SVG: one garment on a light
// grey backdrop, with a fabric gradient, a faint weave, folds, stitching and a soft shadow.

const W = 1080;
const H = 1350;

function hex(c) {
  const n = parseInt(c.slice(1), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}
/** Lighten (amt > 0) or darken (amt < 0) a colour by a fraction toward white or black. */
export function shade(c, amt) {
  const [r, g, b] = hex(c).map((v) => Math.round(amt >= 0 ? v + (255 - v) * amt : v * (1 + amt)));
  return "#" + [r, g, b].map((v) => v.toString(16).padStart(2, "0")).join("");
}

function palette(base) {
  return { base, light: shade(base, 0.14), dark: shade(base, -0.16), deep: shade(base, -0.32) };
}

function svg(base, body, { stitch } = {}) {
  const p = palette(base);
  p.stitch = stitch ?? shade(base, -0.38);
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">
<defs>
  <radialGradient id="bg" cx="50%" cy="42%" r="75%">
    <stop offset="0" stop-color="#EFEFEF"/><stop offset="1" stop-color="#DCDCDC"/>
  </radialGradient>
  <linearGradient id="fab" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="${p.light}"/><stop offset="0.55" stop-color="${p.base}"/><stop offset="1" stop-color="${p.dark}"/>
  </linearGradient>
  <linearGradient id="fab2" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="${p.base}"/><stop offset="1" stop-color="${p.dark}"/>
  </linearGradient>
  <filter id="cloth" x="-20%" y="-20%" width="140%" height="140%">
    <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="7" result="n"/>
    <feColorMatrix in="n" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0.22 0 0 0 -0.06" result="na"/>
    <feComposite in="na" in2="SourceAlpha" operator="in" result="tex"/>
    <feMerge result="g"><feMergeNode in="SourceGraphic"/><feMergeNode in="tex"/></feMerge>
    <feGaussianBlur in="SourceAlpha" stdDeviation="14" result="b"/>
    <feOffset in="b" dy="14" result="o"/>
    <feComponentTransfer in="o" result="s"><feFuncA type="linear" slope="0.26"/></feComponentTransfer>
    <feMerge><feMergeNode in="s"/><feMergeNode in="g"/></feMerge>
  </filter>
  <filter id="soft"><feGaussianBlur stdDeviation="7"/></filter>
</defs>
<rect width="${W}" height="${H}" fill="url(#bg)"/>
<g filter="url(#cloth)">${body(p)}</g>
</svg>`;
}

const stitch = (p, d, w = 3) =>
  `<path d="${d}" fill="none" stroke="${p.stitch}" stroke-width="${w}" stroke-dasharray="9 7" stroke-linecap="round" opacity="0.7"/>`;
const fold = (p, d, w = 16, o = 0.22) =>
  `<path d="${d}" fill="none" stroke="${p.deep}" stroke-width="${w}" stroke-linecap="round" opacity="${o}" filter="url(#soft)"/>`;
const shine = (p, d, w = 22, o = 0.35) =>
  `<path d="${d}" fill="none" stroke="${shade(p.base, 0.35)}" stroke-width="${w}" stroke-linecap="round" opacity="${o}" filter="url(#soft)"/>`;
const line = (p, d, w = 4, o = 0.6, c) =>
  `<path d="${d}" fill="none" stroke="${c ?? p.deep}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round" opacity="${o}"/>`;

// Short-sleeve tee.
const tee = (base) =>
  svg(base, (p) => `
<path d="M455 262 Q540 322 625 262 L742 302 L892 452 L802 548 L722 482 L724 1112 Q540 1128 356 1112 L358 482 L278 548 L188 452 L338 302 Z" fill="url(#fab)"/>
<path d="M455 262 Q540 322 625 262 Q620 278 612 286 Q540 344 468 286 Q460 278 455 262 Z" fill="${p.dark}"/>
${fold(p, "M420 640 Q470 760 440 900")}${fold(p, "M640 600 Q610 760 660 980")}${shine(p, "M470 420 Q540 470 600 430")}
${stitch(p, "M362 1086 Q540 1102 718 1086")}${stitch(p, "M292 532 L205 450")}${stitch(p, "M788 532 L875 450")}
${line(p, "M358 482 L338 302", 3, 0.25)}${line(p, "M722 482 L742 302", 3, 0.25)}`);

// Long-sleeve button-up shirt with collar and placket.
const shirt = (base) =>
  svg(base, (p) => `
<path d="M462 250 L618 250 L742 300 L828 420 L906 948 L822 976 L738 566 L734 1132 Q540 1152 346 1132 L342 566 L258 976 L174 948 L252 420 L338 300 Z" fill="url(#fab)"/>
<path d="M176 944 L258 972 L248 1020 L162 994 Z" fill="${p.dark}"/><path d="M904 944 L822 972 L832 1020 L918 994 Z" fill="${p.dark}"/>
<path d="M462 250 L540 336 L498 372 L430 276 Z" fill="${p.light}"/><path d="M618 250 L540 336 L582 372 L650 276 Z" fill="${p.light}"/>
${line(p, "M462 250 L540 336 L498 372 L430 276 Z", 3, 0.35)}${line(p, "M618 250 L540 336 L582 372 L650 276 Z", 3, 0.35)}
<rect x="522" y="336" width="36" height="806" fill="${p.base}" opacity="0.6"/>${line(p, "M522 340 L522 1142", 3, 0.3)}${line(p, "M558 340 L558 1142", 3, 0.3)}
${[410, 520, 630, 740, 850, 960, 1070].map((y) => `<circle cx="540" cy="${y}" r="9" fill="${p.light}" stroke="${p.deep}" stroke-width="2" opacity="0.9"/>`).join("")}
<path d="M600 470 L690 470 L690 560 Q645 578 600 560 Z" fill="none" stroke="${p.deep}" stroke-width="3" opacity="0.3"/>
${fold(p, "M400 700 Q450 860 410 1040")}${fold(p, "M660 680 Q630 860 680 1060")}${fold(p, "M240 600 Q260 760 230 900", 12)}${fold(p, "M840 600 Q820 760 850 900", 12)}
${shine(p, "M430 420 Q470 520 450 640")}${stitch(p, "M352 1106 Q540 1126 728 1106")}`);

// Five-pocket jeans / chinos.
const trousers = (base, { contrast } = {}) =>
  svg(base, (p) => `
<path d="M384 228 L696 228 L702 288 L748 1192 L576 1192 L540 606 L504 1192 L332 1192 L378 288 Z" fill="url(#fab)"/>
<path d="M384 228 L696 228 L702 288 L378 288 Z" fill="${p.dark}"/>
${[420, 520, 560, 660].map((x) => `<rect x="${x}" y="222" width="14" height="74" rx="4" fill="${p.base}" stroke="${p.deep}" stroke-width="2" opacity="0.9"/>`).join("")}
<circle cx="540" cy="258" r="11" fill="${contrast ? "#B9B9B9" : p.light}" stroke="${p.deep}" stroke-width="2"/>
${line(p, contrast ? "M400 296 Q470 312 486 380" : "M398 296 L470 420", 4, 0.45)}${line(p, contrast ? "M680 296 Q610 312 594 380" : "M682 296 L610 420", 4, 0.45)}
${stitch(p, "M540 296 L540 480 Q540 520 510 530", 3)}${stitch(p, "M390 300 L346 1176")}${stitch(p, "M690 300 L734 1176")}
${stitch(p, "M338 1168 L498 1168")}${stitch(p, "M582 1168 L742 1168")}
${fold(p, "M420 640 Q440 700 430 760", 14)}${fold(p, "M650 640 Q630 700 645 760", 14)}${fold(p, "M400 900 L450 930", 10)}${fold(p, "M680 900 L630 930", 10)}
${shine(p, "M450 340 Q460 700 430 1100", 26, 0.25)}${shine(p, "M630 340 Q620 700 650 1100", 26, 0.25)}`,
  { stitch: contrast });

// Pullover hoodie with hood, kangaroo pocket and drawstrings.
const hoodie = (base) =>
  svg(base, (p) => `
<path d="M420 300 Q400 150 540 140 Q680 150 660 300 Z" fill="${p.dark}"/>
<path d="M440 290 Q440 190 540 184 Q640 190 640 290 Z" fill="${p.deep}" opacity="0.55"/>
<path d="M430 270 Q540 330 650 270 L752 310 L850 440 L918 960 L830 984 L748 590 L740 1120 Q540 1138 340 1120 L332 590 L250 984 L162 960 L230 440 L328 310 Z" fill="url(#fab)"/>
<path d="M164 956 L250 980 L240 1040 L154 1014 Z" fill="${p.dark}"/><path d="M916 956 L830 980 L840 1040 L926 1014 Z" fill="${p.dark}"/>
<rect x="340" y="1060" width="400" height="62" rx="6" fill="${p.dark}"/>
<path d="M410 800 L670 800 L720 1010 L360 1010 Z" fill="${p.base}" stroke="${p.deep}" stroke-width="3" stroke-opacity="0.35"/>
${line(p, "M500 300 Q494 420 506 520", 7, 0.85, p.light)}${line(p, "M580 300 Q586 420 574 520", 7, 0.85, p.light)}
<circle cx="506" cy="528" r="8" fill="${p.light}"/><circle cx="574" cy="528" r="8" fill="${p.light}"/>
${fold(p, "M380 600 Q420 700 400 790")}${fold(p, "M700 600 Q660 700 690 790")}${fold(p, "M240 560 Q270 740 240 900", 12)}${fold(p, "M840 560 Q810 740 840 900", 12)}
${shine(p, "M450 380 Q500 440 470 560")}${stitch(p, "M410 806 L670 806")}`);

// Sleeveless midi dress with a belt.
const dress = (base) =>
  svg(base, (p) => `
<path d="M452 210 L492 210 Q540 300 588 210 L628 210 L664 420 L642 560 L796 1210 Q540 1246 284 1210 L438 560 L416 420 Z" fill="url(#fab)"/>
<path d="M438 552 L642 552 L646 594 L434 594 Z" fill="${p.deep}"/><rect x="522" y="548" width="36" height="50" rx="5" fill="none" stroke="${p.light}" stroke-width="4"/>
${line(p, "M452 210 Q540 320 628 210", 3, 0.3)}
${fold(p, "M480 640 Q460 900 400 1180")}${fold(p, "M600 640 Q620 900 680 1180")}${fold(p, "M540 620 Q545 900 540 1200", 12, 0.16)}
${shine(p, "M500 650 Q480 900 450 1150", 28, 0.25)}${shine(p, "M480 300 Q500 400 490 500")}
${stitch(p, "M298 1186 Q540 1220 782 1186")}`);

// Jalabiya: full-length robe, wide sleeves, round neck with a slit and embroidery.
const jalabiya = (base) =>
  svg(base, (p) => `
<path d="M468 196 Q540 244 612 196 L706 226 L892 616 L798 690 L694 470 L736 1272 Q540 1294 344 1272 L386 470 L282 690 L188 616 L374 226 Z" fill="url(#fab)"/>
<path d="M468 196 Q540 244 612 196 Q604 220 590 230 Q540 262 490 230 Q476 220 468 196 Z" fill="${p.dark}"/>
${line(p, "M540 244 L540 400", 4, 0.5)}
${stitch(p, "M478 214 Q540 262 602 214", 3)}${stitch(p, "M524 250 L524 404 Q540 418 556 404 L556 250", 3)}
${stitch(p, "M196 612 L290 684")}${stitch(p, "M884 612 L790 684")}${stitch(p, "M352 1248 Q540 1270 728 1248")}
<path d="M650 640 L700 640 L702 760 L652 760 Z" fill="none" stroke="${p.deep}" stroke-width="3" opacity="0.25"/>
${fold(p, "M450 520 Q430 900 400 1240")}${fold(p, "M630 520 Q650 900 690 1240")}${fold(p, "M540 520 Q546 900 540 1250", 14, 0.14)}
${fold(p, "M330 380 L260 560", 12)}${fold(p, "M750 380 L820 560", 12)}${shine(p, "M480 330 Q470 800 450 1200", 30, 0.3)}`,
  { stitch: "#9A9A94" });

// Cropped denim jacket with chest pockets.
const jacket = (base) =>
  svg(base, (p) => `
<path d="M458 220 L622 220 L748 268 L838 400 L918 900 L834 926 L752 560 L748 960 Q540 976 332 960 L328 560 L246 926 L162 900 L242 400 L332 268 Z" fill="url(#fab)"/>
<path d="M164 896 L246 922 L236 978 L152 952 Z" fill="${p.dark}"/><path d="M916 896 L834 922 L844 978 L928 952 Z" fill="${p.dark}"/>
<path d="M458 220 L540 300 L480 380 L410 250 Z" fill="${p.light}"/><path d="M622 220 L540 300 L600 380 L670 250 Z" fill="${p.light}"/>
<rect x="332" y="900" width="416" height="62" fill="${p.dark}"/>
<rect x="390" y="470" width="110" height="34" rx="6" fill="${p.dark}"/><rect x="580" y="470" width="110" height="34" rx="6" fill="${p.dark}"/>
<path d="M396 504 L494 504 L494 610 L445 630 L396 610 Z" fill="none" stroke="${p.stitch}" stroke-width="3" stroke-dasharray="9 7"/>
<path d="M586 504 L684 504 L684 610 L635 630 L586 610 Z" fill="none" stroke="${p.stitch}" stroke-width="3" stroke-dasharray="9 7"/>
${line(p, "M540 300 L540 962", 4, 0.4)}
${[380, 500, 620, 740, 860, 930].map((y) => `<circle cx="566" cy="${y}" r="10" fill="#B8B8B8" stroke="#5A5A5A" stroke-width="2"/>`).join("")}
${stitch(p, "M340 440 Q540 420 740 440")}${stitch(p, "M336 906 L744 906")}${stitch(p, "M440 640 L440 890")}${stitch(p, "M640 640 L640 890")}
${fold(p, "M260 560 Q290 720 260 860", 12)}${fold(p, "M820 560 Q790 720 820 860", 12)}${shine(p, "M400 660 Q420 760 400 860", 24, 0.3)}`,
  { stitch: "#C48A3E" });

// A-line skirt with pleats.
const skirt = (base) =>
  svg(base, (p) => `
<path d="M408 330 L672 330 L676 388 L800 1060 Q540 1096 280 1060 L404 388 Z" fill="url(#fab)"/>
<path d="M408 330 L672 330 L676 388 L404 388 Z" fill="${p.dark}"/><circle cx="640" cy="358" r="9" fill="${p.light}" stroke="${p.deep}" stroke-width="2"/>
${[0, 1, 2, 3, 4, 5].map((i) => {
  const xt = 430 + i * 44, xb = 320 + i * 88;
  return fold(p, `M${xt} 400 L${xb} 1060`, 10, 0.2) + line(p, `M${xt + 22} 400 L${xb + 44} 1060`, 2, 0.18);
}).join("")}
${shine(p, "M520 420 L500 1040", 30, 0.25)}${stitch(p, "M292 1040 Q540 1074 788 1040")}`);

// Crew-neck sweater with ribbed cuffs and hem.
const sweater = (base) =>
  svg(base, (p) => `
<path d="M450 250 Q540 300 630 250 L748 290 L846 420 L920 950 L832 976 L752 580 L744 1100 Q540 1118 336 1100 L328 580 L248 976 L160 950 L234 420 L332 290 Z" fill="url(#fab)"/>
<path d="M450 250 Q540 300 630 250 Q622 280 604 294 Q540 330 476 294 Q458 280 450 250 Z" fill="${p.dark}"/>
<path d="M336 1040 L744 1040 L744 1110 Q540 1128 336 1110 Z" fill="${p.dark}"/>
<path d="M162 946 L248 972 L234 1040 L148 1014 Z" fill="${p.dark}"/><path d="M918 946 L832 972 L846 1040 L932 1014 Z" fill="${p.dark}"/>
${Array.from({ length: 20 }, (_, i) => line(p, `M${346 + i * 20.4} 1046 L${346 + i * 20.4} 1108`, 3, 0.35)).join("")}
${Array.from({ length: 19 }, (_, i) => line(p, `M${362 + i * 20} 320 L${362 + i * 20} 1036`, 2, 0.12, p.light)).join("")}
${fold(p, "M400 620 Q430 800 400 980")}${fold(p, "M680 620 Q650 800 680 980")}${shine(p, "M520 340 Q540 380 560 340", 18, 0.3)}`);

// Low-top sneaker in side view (heel left, toe right).
const sneaker = (base) =>
  svg(base, (p) => `
<path d="M236 824 L246 690 Q252 650 296 644 L418 636 Q470 556 566 540 L626 540 Q658 552 680 596 L752 676 Q850 694 888 760 Q902 798 886 828 Z" fill="url(#fab)"/>
<path d="M296 644 L418 636 Q440 660 430 690 Q360 700 300 690 Q290 670 296 644 Z" fill="${p.deep}" opacity="0.55"/>
<path d="M752 676 Q850 694 888 760 Q902 798 886 828 L760 828 Q790 740 752 676 Z" fill="${p.dark}" opacity="0.55"/>
<path d="M236 690 L270 688 L262 824 L236 824 Z" fill="#CFCFCF"/>
<path d="M220 820 L898 820 Q912 858 874 884 L244 884 Q212 874 220 820 Z" fill="#E4E4E4" stroke="#B5B5B5" stroke-width="3"/>
${line(p, "M232 846 L892 846", 4, 0.45, "#9C9C9C")}
${[0, 1, 2, 3, 4].map((i) => `<circle cx="${478 + i * 46}" cy="${592 + i * 20}" r="7" fill="#6E6E6E"/>`).join("")}
${[0, 1, 2, 3].map((i) => line(p, `M${478 + i * 46} ${592 + i * 20} L${520 + i * 46} ${570 + i * 20}`, 8, 0.95, "#FFFFFF")).join("")}
${line(p, "M446 640 Q560 700 720 690", 4, 0.3)}${line(p, "M320 760 Q520 730 700 770", 5, 0.25, "#8E8E8E")}
${stitch(p, "M250 806 L880 806", 3)}${shine(p, "M320 700 Q430 680 520 610", 20, 0.4)}`);

// Baseball cap, three-quarter view.
const cap = (base) =>
  svg(base, (p) => `
<path d="M300 720 Q300 420 560 400 Q800 410 820 700 Q560 760 300 720 Z" fill="url(#fab)"/>
<path d="M300 720 Q560 770 820 700 Q900 760 880 820 Q600 900 360 820 Q280 790 300 720 Z" fill="${p.dark}"/>
${line(p, "M560 400 Q520 560 520 740", 4, 0.5)}${line(p, "M560 400 Q680 520 720 720", 4, 0.5)}${line(p, "M560 400 Q420 520 400 730", 4, 0.4)}
<circle cx="560" cy="402" r="16" fill="${p.base}" stroke="${p.deep}" stroke-width="3"/>
${stitch(p, "M320 712 Q560 758 806 694")}${stitch(p, "M330 760 Q600 830 860 770", 3)}
${fold(p, "M360 620 Q380 520 460 470", 14)}${shine(p, "M620 470 Q720 520 760 620", 26, 0.35)}`);

export const GARMENTS = {
  shirt_white: () => shirt("#F3F2EE"),
  tee_black: () => tee("#222222"),
  jeans_blue: () => trousers("#3C5B82", { contrast: "#C48A3E" }),
  chinos_khaki: () => trousers("#BFA57A"),
  hoodie_grey: () => hoodie("#8D9096"),
  dress_olive: () => dress("#6B7046"),
  jalabiya_white: () => jalabiya("#F6F5EF"),
  jacket_denim: () => jacket("#6F8EB6"),
  skirt_beige: () => skirt("#D6C1A2"),
  sweater_navy: () => sweater("#25334F"),
  sneaker_white: () => sneaker("#F1F1F1"),
  cap_red: () => cap("#B03A34"),
};
