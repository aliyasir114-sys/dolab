// The story's dialogue (spec §13): who says what, and when. Change the words here only.
// speaker: a character in VOICES, or a name in CHORUS for words said together (recorded once per voice, then mixed).
// `say` is what the voice reads when it differs from the subtitle `text` (a URL, tone tags for the voice model).
// `tag` replaces the voice's own tone tag for one line ("" for none).
// `sub: false` for lines already written large on screen, and for laughter.

export const VOICES = {
  // ElevenLabs premade voices. Jessica and Liam "steady" were chosen by ear by Ali on 2026-12-10.
  rana: { name: "Jessica", id: "cgSgspJ2msm6clMCkdW9", stability: 0.5 },
  khaled: { name: "Liam", id: "TX3LPaxmHKxFdv7VOQHJ", stability: 1.0, tag: "[calm, confident]", tempo: 1.08 },
  lamees: { name: "Laura", id: "FGY2WhTYpPnrIDTdsKH5", stability: 0.5 },
};
export const CHORUS = { both: ["rana", "khaled"] };
export const VOICE_MODEL = "eleven_v3";

/** The voices of a speaker: one for a character, several for a chorus. */
export const partsOf = (speaker) => CHORUS[speaker] ?? [speaker];

export const NARRATION = {
  ar: [
    { id: "rana-sigh", scene: "chaos", speaker: "rana", at: 0.8, text: "إنه يوم مهم بالنسبة لي… ولكن لا أعرف ماذا أرتدي!",
      say: "[sighs] إنه يومٌ مهمٌّ بالنسبة لي… ولكن لا أعرف ماذا أرتدي!" },
    { id: "khaled-sigh", scene: "chaos", speaker: "khaled", at: 6.0, text: "ماذا أرتدي الليلة؟… لا شيء يتناسق مع أي شيء!", tag: "[frustrated]" },
    { id: "rana-call", scene: "call", speaker: "rana", at: 11.2, text: "لميس! الليلة موعدي… ودولابي مليء بالملابس، ولا أعرف ماذا أرتدي!",
      say: "[worried] لميس! الليلة موعدي… ودولابي مليءٌ بالملابس، ولا أعرف ماذا أرتدي!" },
    { id: "lamees", scene: "call", speaker: "lamees", at: 17.4, text: "هل جرّبتِ تطبيق دولاب؟ اعتدتُ على استعماله. جرّبيه، صدّقيني لن تندمي!",
      say: "[excited] هل جرّبتِ تطبيق دولاب؟ اعتدتُ على استعماله. جرّبيه، صدّقيني لن تندمي!" },
    { id: "rana-thanks", scene: "call", speaker: "rana", at: 23.3, text: "حسناً، شكراً لكِ… لا أعرف ماذا أفعل من دونك!",
      say: "[relieved] حسناً، شكراً لكِ… لا أعرف ماذا أفعل من دونكِ!" },
    { id: "rana-wow", scene: "app", speaker: "rana", at: 32.6, text: "واو… هذا هو!", say: "[excited] واو… هذا هو!" },
    { id: "khaled-joke", scene: "date", speaker: "khaled", at: 36.6, text: "يا لها من صدفة!… هل استخدمتِ تطبيق دولاب أم ماذا؟",
      say: "[laughs] يا لها من صدفة!… [playfully] هل استخدمتِ تطبيق دولاب أم ماذا؟", tag: "" },
    { id: "rana-blush", scene: "date", speaker: "rana", at: 41.3, text: "لقد فعلتُ ذلك بالضبط!", say: "[giggles] [shyly] لقد فعلتُ ذلك بالضبط!" },
    { id: "laugh", scene: "date", speaker: "both", at: 44.9, text: "ها ها ها", say: "[laughs] ها ها ها!", tag: "", sub: false },
    { id: "khaled-life", scene: "life", speaker: "khaled", at: 48.3,
      text: "لقد أصبحتُ أستخدم دولاب في كل شيء: المقابلات الرسمية… والاحتفالات التقليدية… والحفلات." },
    { id: "rana-life", scene: "life", speaker: "rana", at: 56.9, text: "وأنا أيضاً: الرسمي… والتقليدي… والاحتفالي… والمناسبات الخاصة." },
    { id: "rana-closet", scene: "life", speaker: "rana", at: 63.0, text: "كل ملابسي هنا الآن، وأرتدي التنسيق الذي يقترحه لي للمناسبة التي أخبره بها." },
    { id: "khaled-world", scene: "world", speaker: "khaled", at: 69.8, text: "كما أن هناك مستشار أزياء عالمياً، وسوق براندات عالمية، أشتري منه ويصلني طلبي." },
    { id: "rana-door", scene: "delivery", speaker: "rana", at: 77.2, text: "لقد وصل مندوب التوصيل من دولاب!", say: "[excited] لقد وصل مندوب التوصيل من دولاب!" },
    { id: "thanks", scene: "thanks", speaker: "both", at: 83.3, text: "شكراً دولاب!", say: "[happy] شكراً دولاب!", tag: "", sub: false },
    // Recorded for the first video; kept word for word so the voice is not paid for twice.
    { id: "cta-m", scene: "cta", speaker: "khaled", at: 85.35, text: "ابدأ الآن على dolab.app", say: "ابدأ الآن على دولاب دوت آب", sub: false },
    { id: "cta-w2", scene: "cta", speaker: "rana", at: 87.75, text: "وقريباً على أندرويد.", sub: false },
  ],
  en: [], // the English narration comes with the English version
};

/** What the voice model reads for a line in a voice: its tone tag, then the words. */
export function sayFor(line, voice) {
  const tag = line.tag ?? voice.tag ?? "";
  return (tag ? `${tag} ` : "") + (line.say ?? line.text);
}

const MAX = 32; // characters in one subtitle chunk: one line at 52 px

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

/**
 * How open a character's mouth is at time t (0..1), from the voice envelopes (envelope.json: 30 values a second per
 * recorded voice, keyed "<line>" or "<line>-<character>" for a chorus). 0 when the character is not speaking.
 */
export function mouthOf(lines, timing, envelope, who, t, fps = 30) {
  for (const l of lines) {
    const d = timing[l.id];
    if (!d || t < l.at || t >= l.at + d || !partsOf(l.speaker).includes(who)) continue;
    const env = envelope[CHORUS[l.speaker] ? `${l.id}-${who}` : l.id];
    if (!env?.length) return 0;
    const x = (t - l.at) * fps, i = Math.floor(x), f = x - i;
    return (env[Math.min(i, env.length - 1)] ?? 0) * (1 - f) + (env[Math.min(i + 1, env.length - 1)] ?? 0) * f;
  }
  return 0;
}
