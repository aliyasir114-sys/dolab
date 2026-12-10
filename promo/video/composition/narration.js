// The voice-over: who says what, and when (spec §11). Change narration here only.
// w = the woman (things that concern her), m = the man (things that concern him).
// `say` is what the voice reads when it differs from the subtitle `text` (a URL, a tone tag for the voice model).
// `sub: false` for lines already written large on screen (hook, problem, logo, "soon", call to action).

export const VOICES = {
  // ElevenLabs premade voices, Ali's choice 2026-12-10. tag: a tone direction read by eleven_v3, put before every line.
  w: { name: "Jessica", id: "cgSgspJ2msm6clMCkdW9", stability: 0.5 },
  m: { name: "Liam", id: "TX3LPaxmHKxFdv7VOQHJ", stability: 1.0, tag: "[calm, confident]", tempo: 1.08 }, // "steady" sample (Ali 2026-12-10), a touch faster to fit
};
export const VOICE_MODEL = "eleven_v3";

export const NARRATION = {
  ar: [
    { id: "hook-w", scene: "hook", speaker: "w", at: 0.3, text: "دولابك مليان…", say: "[curious] دولابك مليان…", sub: false },
    { id: "hook-m", scene: "hook", speaker: "m", at: 2.2, text: "وما عندك شي تلبسه؟", sub: false },
    { id: "problem-m", scene: "problem", speaker: "m", at: 4.4, text: "نفس القطع كل يوم، والباقي منسي في آخر الدولاب.", sub: false },
    { id: "problem-w", scene: "problem", speaker: "w", at: 9.0, text: "المشكلة ليست في ملابسك… بل في أنك لا تراها.", sub: false },
    { id: "logo-w", scene: "logo", speaker: "w", at: 12.6, text: "نقدّم لكم… دولاب.", say: "[excited] نقدّم لكم… دولاب.", sub: false },
    { id: "logo-m", scene: "logo", speaker: "m", at: 15.75, text: "دولابك الذكي، في جيبك.", sub: false },
    { id: "snap-w", scene: "snap", speaker: "w", at: 19, text: "صوّري فستانك، واكتبي اسمه ونوعه ولونه… وخلاص. في ثوانٍ يصير في دولابك الرقمي، بصورته وتفاصيله، معك أينما كنتِ." },
    { id: "sorted-m", scene: "sorted", speaker: "m", at: 36, text: "كل قطعة في مكانها: متاحة، في الغسيل، أو مخزّنة. بضغطة واحدة تعرف ماذا تلبس اليوم." },
    { id: "story-m", scene: "story", speaker: "m", at: 50.8, text: "لبست قميصك اليوم؟ اضغط «ارتديتها اليوم»، ودولاب يسجّل كم مرة لبسته، ومتى آخر مرة." },
    { id: "insight-w", scene: "insight", speaker: "w", at: 63, text: "وشاشة الإحصائيات تكشف الحقيقة: ماذا نلبس فعلاً، وماذا نسينا، وما هي ألوان دولابنا." },
    { id: "soon-m", scene: "soon", speaker: "m", at: 75.1, text: "وقريباً: مستشار أزياء يقترح إطلالتك…", say: "وقريباً: مستشار أزياء يقترح إطلالتك،" , sub: false },
    { id: "soon-w", scene: "soon", speaker: "w", at: 78.8, text: "وجرّبيها قبل أن تلبسيها…", say: "وجرّبيها قبل أن تلبسيها،" , sub: false },
    { id: "soon-m2", scene: "soon", speaker: "m", at: 81.7, text: "وتراث أزياء العالم." , sub: false },
    { id: "cta-m", scene: "cta", speaker: "m", at: 83.75, text: "ابدأ الآن على dolab.app", say: "ابدأ الآن على دولاب دوت آب", sub: false },
    { id: "cta-w2", scene: "cta", speaker: "w", at: 86.2, text: "وقريباً على أندرويد.", sub: false },
  ],
  en: [], // the English narration comes with the English version
};

const MAX = 32; // characters in one subtitle chunk: one line at 50 px

/** Split a line's subtitle into short chunks timed in proportion to their length over [at, at + dur). */
export function subChunks(line, dur) {
  const pieces = [];
  for (const part of line.text.split(/(?<=[،,.:؟?…!]) /)) {
    if (part.length <= MAX) { pieces.push(part); continue; }
    let cur = "";
    for (const w of part.split(" ")) {
      if (cur && (cur + " " + w).length > MAX) { pieces.push(cur); cur = w; } else cur = cur ? cur + " " + w : w;
    }
    if (cur) pieces.push(cur);
  }
  const merged = [];
  for (const p of pieces) {
    if (merged.length && (merged.at(-1) + " " + p).length <= MAX) merged[merged.length - 1] += " " + p;
    else merged.push(p);
  }
  const total = merged.reduce((n, p) => n + p.length, 0);
  let from = line.at;
  return merged.map((text, i) => {
    const to = i === merged.length - 1 ? line.at + dur : from + (dur * text.length) / total;
    const c = { text, from, to };
    from = to;
    return c;
  });
}

const HOLD = 0.25; // the last chunk stays this long after the voice stops

/** The subtitle on screen at time t, or null. timing: { lineId: seconds } from the recorded voice. */
export function activeSub(lines, timing, t) {
  for (const l of lines) {
    const d = timing[l.id];
    if (!d || t < l.at || t >= l.at + d + HOLD) continue;
    if (l.sub === false) return null;
    const chunks = subChunks(l, d);
    const c = chunks.find((x) => t < x.to) ?? chunks.at(-1);
    return { id: l.id, speaker: l.speaker, text: c.text, from: c.from, to: c.to };
  }
  return null;
}
