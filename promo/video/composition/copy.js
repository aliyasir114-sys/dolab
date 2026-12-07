// Every word on screen, in both languages (spec §5). Change copy here only.
export const SITE_URL = "dolab.app"; // placeholder until the domain is decided (Ali, 2026-12-07)

export const COPY = {
  ar: {
    hook: "دولابك مليان… وما عندك شي تلبسه؟",
    problem: "نفس القطع كل يوم. والباقي منسي.",
    brand: "دولاب",
    snap: "صوّر قطعك. دولابك صار في جيبك.",
    sorted: "كل قطعة في مكانها: متاح، في الغسيل، مخزّن.",
    story: "لبستها اليوم؟ دولاب يتذكّر.",
    insight: "اعرف ماذا تلبس فعلاً… وماذا نسيت.",
    soon: "قريباً: مستشار أزيائك، وجرّبها قبل أن تلبسها.",
    soonBadge: "قريباً",
    stylist: "مستشار الأزياء",
    tryOn: "التجربة الافتراضية",
    ctaLead: "ابدأ الآن",
    cta: `ابدأ الآن: ${SITE_URL}`,
    android: "قريباً على Android",
  },
  en: {
    hook: "A full closet… and nothing to wear?",
    problem: "Same pieces every day. The rest, forgotten.",
    brand: "DOLAB",
    snap: "Snap your clothes. Your closet, in your pocket.",
    sorted: "Everything in its place: available, in the laundry, stored.",
    story: "Wore it today? DOLAB remembers.",
    insight: "See what you really wear… and what you forgot.",
    soon: "Coming soon: your stylist, and try it before you wear it.",
    soonBadge: "Coming soon",
    stylist: "Fashion stylist",
    tryOn: "Virtual try-on",
    ctaLead: "Start now",
    cta: `Start now: ${SITE_URL}`,
    android: "Coming soon on Android",
  },
};

export const dir = (lang) => (lang === "ar" ? "rtl" : "ltr");
