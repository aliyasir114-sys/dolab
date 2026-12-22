// Draws frame t on demand: window.seek(t) rebuilds the current scene from scratch,
// so a frame depends on t alone, never on what was drawn before.
import { SCENES, sceneAt } from "./timeline.js";
import { COPY, dir } from "./copy.js";
import { NARRATION, activeSub, mouthOf } from "./narration.js";

const params = new URLSearchParams(location.search);
const lang = params.get("lang") === "en" ? "en" : "ar";
// The cut: "photo" draws Gemini's stills (scenes-photo/), falling back to the drawn scene where it has none.
const cut = params.get("cut") === "photo" ? "photo" : "drawn";
document.documentElement.dataset.cut = cut;
document.documentElement.lang = lang;
document.documentElement.dir = dir(lang);
const stage = document.getElementById("stage");
const shots = (name) => `/promo/video/shots/${lang}/${name}.png`;
const asset = (p) => `/promo/video/assets/${p}`;
const photo = (file) => asset(`photos/${file}`);

const modules = {};
async function loadScenes() {
  for (const s of SCENES) {
    modules[s.id] = null;
    for (const dirName of cut === "photo" ? ["scenes-photo", "scenes"] : ["scenes"]) {
      try { modules[s.id] = await import(`./${dirName}/${s.id}.js`); break; } catch { /* try the next */ }
    }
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
let envelope = {}; // loudness per frame of each recorded voice, for the mouths
window.ready = (async () => {
  await loadScenes();
  try { manifest = await (await fetch("/promo/video/assets/photos.json")).json(); } catch { manifest = []; }
  try { taps = await (await fetch(`/promo/video/shots/${lang}/taps.json`)).json(); } catch { taps = {}; }
  try { timing = await (await fetch(`/promo/video/assets/voice/${lang}/timing.json`)).json(); } catch { timing = {}; }
  try { envelope = await (await fetch(`/promo/video/assets/voice/${lang}/envelope.json`)).json(); } catch { envelope = {}; }
  const families = ['400 40px "IBM Plex Sans Arabic"', '600 40px "IBM Plex Sans Arabic"', '700 40px "IBM Plex Sans Arabic"', '400 40px "Space Grotesk"', '700 40px "Space Grotesk"'];
  await Promise.all(families.map((f) => document.fonts.load(f, "دولاب DOLAB")));
  await document.fonts.ready;
})();

// The words being spoken, on a dark band just above the platform UI (bottom 420 px), with the speaker's name above
// it. Karaoke style: words already said are white, the rest grey, timed in proportion to their length.
// A scene may move it (subtitleBottom: speaker → px), as the split screen does for the person in the top half.
function subtitle(sub, t, bottom = 430) {
  if (!sub) return;
  const wrap = document.createElement("div");
  wrap.style.cssText = `position:absolute;left:60px;right:60px;bottom:${bottom}px;text-align:center`;
  const who = document.createElement("div");
  who.className = "speaker";
  who.style.cssText = "display:inline-block;margin-bottom:10px;padding:4px 22px;border-radius:999px;background:#F5F5F5;color:#080808;font-size:32px;font-weight:700";
  who.textContent = COPY[lang].names?.[sub.speaker] ?? "";
  wrap.appendChild(who);
  wrap.appendChild(document.createElement("br"));
  const band = document.createElement("span");
  band.className = "subtitle";
  band.dataset.speaker = sub.speaker;
  band.style.cssText = "display:inline-block;max-width:960px;padding:14px 34px;border-radius:28px;background:rgba(8,8,8,0.86);" +
    "color:#F5F5F5;font-size:52px;font-weight:700;line-height:1.35;box-shadow:0 0 0 2px #2A2A2A";
  const ws = sub.text.split(" "), total = ws.reduce((n, w) => n + w.length + 1, 0);
  let acc = 0;
  ws.forEach((w, i) => {
    const said = (t - sub.from) / Math.max(0.01, sub.to - sub.from) >= acc / total;
    acc += w.length + 1;
    const span = document.createElement("span");
    span.textContent = w + (i < ws.length - 1 ? " " : "");
    span.style.color = said ? "#F5F5F5" : "#6E6E6E";
    band.appendChild(span);
  });
  wrap.appendChild(band);
  stage.appendChild(wrap);
}

/** Times of a narration line from the recorded voice: { at, end, k(t) } (k: 0..1 while it is spoken). */
function voiceLine(id) {
  const l = (NARRATION[lang] ?? []).find((x) => x.id === id);
  if (!l) return { at: 0, end: 0, k: () => 0 };
  const end = l.at + (timing[l.id] ?? 2);
  return { at: l.at, end, k: (t) => Math.min(Math.max((t - l.at) / (end - l.at), 0), 1) };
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
  if (m) await m.render(root, p, { lang, dir: dir(lang), copy: COPY[lang], shots, asset, photo, taps, manifest, t, scene, voice: voiceLine,
    mouth: (who, x = t) => mouthOf(NARRATION[lang] ?? [], timing, envelope, who, x) });
  else placeholder(root, scene.id);
  const sub = activeSub(NARRATION[lang] ?? [], timing, t);
  subtitle(sub, t, (sub && m?.subtitleBottom?.(sub.speaker)) ?? 430);
  await waitImages(stage);
};
