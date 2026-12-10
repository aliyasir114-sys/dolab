// Draws frame t on demand: window.seek(t) rebuilds the current scene from scratch,
// so a frame depends on t alone, never on what was drawn before.
import { SCENES, sceneAt } from "./timeline.js";
import { COPY, dir } from "./copy.js";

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
let manifest = [];
window.ready = (async () => {
  await loadScenes();
  try { manifest = await (await fetch("/promo/video/assets/photos.json")).json(); } catch { manifest = []; }
  try { taps = await (await fetch(`/promo/video/shots/${lang}/taps.json`)).json(); } catch { taps = {}; }
  const families = ['400 40px "IBM Plex Sans Arabic"', '600 40px "IBM Plex Sans Arabic"', '700 40px "IBM Plex Sans Arabic"', '400 40px "Space Grotesk"', '700 40px "Space Grotesk"'];
  await Promise.all(families.map((f) => document.fonts.load(f, "دولاب DOLAB")));
  await document.fonts.ready;
})();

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
  await waitImages(stage);
};
