// Draws frame t on demand: window.seek(t) rebuilds the current scene from scratch,
// so a frame depends on t alone, never on what was drawn before.
import { SCENES, sceneAt } from "./timeline.js";
import { COPY, dir } from "./copy.js";
import { NARRATION, activeSub } from "./narration.js";

const lang = new URLSearchParams(location.search).get("lang") === "en" ? "en" : "ar";
document.documentElement.lang = lang;
document.documentElement.dir = dir(lang);
const stage = document.getElementById("stage");
const shots = (name) => `/promo/video/shots/${lang}/${name}.png`;
const asset = (p) => `/promo/video/assets/${p}`;

const modules = {};
async function loadScenes() {
  for (const s of SCENES) {
    try { modules[s.id] = await import(`./scenes/${s.id}.js`); } catch { modules[s.id] = null; }
  }
}

function placeholder(root, id) {
  root.innerHTML = `<div class="caption" style="top:900px;text-align:center;color:#A8A8A8;font-size:64px">${id}</div>`;
}

async function waitImages(root) {
  await Promise.all([...root.querySelectorAll("img")].map((i) => i.decode().catch(() => {})));
}

let taps = {};
let timing = {}; // seconds per narration line, from the recorded voice; none means no subtitles
let manifest = [];
window.ready = (async () => {
  await loadScenes();
  try { manifest = await (await fetch("/promo/video/assets/photos.json")).json(); } catch { manifest = []; }
  try { taps = await (await fetch(`/promo/video/shots/${lang}/taps.json`)).json(); } catch { taps = {}; }
  try { timing = await (await fetch(`/promo/video/assets/voice/${lang}/timing.json`)).json(); } catch { timing = {}; }
  const families = ['400 40px "IBM Plex Sans Arabic"', '600 40px "IBM Plex Sans Arabic"', '700 40px "IBM Plex Sans Arabic"', '400 40px "Space Grotesk"', '700 40px "Space Grotesk"'];
  await Promise.all(families.map((f) => document.fonts.load(f, "دولاب DOLAB")));
  await document.fonts.ready;
})();

// The words being spoken, on a dark band just above the platform UI (bottom 420 px).
function subtitle(sub) {
  if (!sub) return;
  const wrap = document.createElement("div");
  wrap.style.cssText = "position:absolute;left:60px;right:60px;bottom:430px;text-align:center";
  const band = document.createElement("span");
  band.className = "subtitle";
  band.dataset.speaker = sub.speaker;
  band.textContent = sub.text;
  band.style.cssText = "display:inline-block;max-width:900px;padding:14px 34px;border-radius:28px;background:rgba(8,8,8,0.82);" +
    "color:#F5F5F5;font-size:50px;font-weight:600;line-height:1.35";
  wrap.appendChild(band);
  stage.appendChild(wrap);
}

window.seek = async (t) => {
  await window.ready;
  const { scene, p } = sceneAt(t);
  stage.innerHTML = "";
  stage.dataset.scene = scene.id;
  const root = document.createElement("div");
  root.className = "layer";
  stage.appendChild(root);
  const m = modules[scene.id];
  if (m) await m.render(root, p, { lang, dir: dir(lang), copy: COPY[lang], shots, asset, taps, manifest, t, scene });
  else placeholder(root, scene.id);
  subtitle(activeSub(NARRATION[lang] ?? [], timing, t));
  await waitImages(stage);
};
