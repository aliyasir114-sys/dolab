"""The emails DOLAB sends, in the account's language (notice #123).

Each email has a plain-text part and an HTML part with the same content. The HTML is written for
email clients, not browsers: layout tables, inline styles, a system font stack, and nothing
loaded from elsewhere (no images, web fonts, scripts or tracking), so it reads the same with
remote content blocked. Colours are the design system's only: #080808, #F5F5F5 and greys.

No provider or sender address here: that is step H (Amazon SES, #97).
"""
from __future__ import annotations

from dataclasses import dataclass
from html import escape

BLACK = "#080808"
WHITE = "#F5F5F5"
GREY_TEXT = "#5E5E5E"  # secondary text, 6.0:1 on WHITE
GREY_RULE = "#D9D9D9"  # dividers

FONTS = {
    "ar": "'IBM Plex Sans Arabic', Tahoma, 'Segoe UI', Arial, sans-serif",
    "en": "'Space Grotesk', 'Segoe UI', Helvetica, Arial, sans-serif",
}
MONO = "'SFMono-Regular', Menlo, Consolas, 'Courier New', monospace"


@dataclass(frozen=True)
class Email:
    subject: str
    text: str
    html: str


def minutes_ar(n: int) -> str:
    """Arabic counted noun: 1 دقيقة واحدة, 2 دقيقتين, 3-10 دقائق, 11+ دقيقة (100, 200... دقيقة)."""
    if n == 1:
        return "دقيقة واحدة"
    if n == 2:
        return "دقيقتين"
    if 3 <= n % 100 <= 10:
        return f"{n} دقائق"
    return f"{n} دقيقة"


def minutes_en(n: int) -> str:
    return "1 minute" if n == 1 else f"{n} minutes"


_TEXTS = {
    "ar": {
        "brand": "دولاب",
        "subject": "رمز إعادة تعيين كلمة مرور دولاب",
        "preheader": "رمزك لاختيار كلمة مرور جديدة، صالح لمرة واحدة.",
        "title": "إعادة تعيين كلمة المرور",
        "intro": "طلبتَ اختيار كلمة مرور جديدة لحسابك في دولاب. انسخ هذا الرمز والصقه في صفحة «كلمة مرور جديدة»:",
        "expiry": "يعمل الرمز مرة واحدة، وتنتهي صلاحيته بعد {minutes}. وإن طلبتَ رمزاً جديداً بطل هذا الرمز.",
        "button": "افتح صفحة إعادة التعيين",
        "ignore": "إن لم تطلب ذلك فتجاهل هذه الرسالة؛ كلمة مرورك لم تتغير.",
        "never": "لن يطلب منك دولاب كلمة مرورك أو هذا الرمز في رسالة أو اتصال. لا تشاركه مع أحد.",
        "footer": "رسالة آلية من دولاب، فلا تردّ عليها.",
        "minutes": minutes_ar,
    },
    "en": {
        "brand": "DOLAB",
        "subject": "Your DOLAB password reset code",
        "preheader": "Your code to choose a new password. It works once.",
        "title": "Reset your password",
        "intro": "You asked to choose a new password for your DOLAB account. Copy this code and paste it on the New password page:",
        "expiry": "The code works once and expires in {minutes}. Asking for a new code cancels this one.",
        "button": "Open the reset page",
        "ignore": "If you did not ask for this, ignore this message. Your password has not changed.",
        "never": "DOLAB will never ask you for your password or this code by email or phone. Do not share it with anyone.",
        "footer": "An automatic message from DOLAB. Please do not reply.",
        "minutes": minutes_en,
    },
}


def password_reset(code: str, locale: str, minutes: int, web_url: str = "") -> Email:
    """The reset email. The code is never put in a link; the link (when web_url is set) opens
    the page where the visitor pastes it."""
    lang = "en" if locale == "en" else "ar"
    t = _TEXTS[lang]
    expiry = t["expiry"].format(minutes=t["minutes"](minutes))
    link = f"{web_url}/{lang}/reset-password" if web_url else ""

    text_parts = [t["title"], "", t["intro"], "", code, "", expiry]
    if link:
        text_parts += ["", f"{t['button']}: {link}"]
    text_parts += ["", t["ignore"], "", t["never"], "", "-- ", t["footer"]]
    text = "\n".join(text_parts) + "\n"

    return Email(subject=t["subject"], text=text, html=_reset_html(lang, t, code, expiry, link))


CODE_GROUP = 11  # characters between break points: a 43-character code is 22 + 21 on a phone


def _code_html(code: str) -> str:
    """The code with a break point every CODE_GROUP characters, so narrow screens wrap it in
    near-equal lines instead of leaving a character alone. <wbr> adds no character: a copy
    gives the exact code."""
    return "<wbr>".join(escape(code[i:i + CODE_GROUP]) for i in range(0, len(code), CODE_GROUP))


def _reset_html(lang: str, t: dict, code: str, expiry: str, link: str) -> str:
    direction = "rtl" if lang == "ar" else "ltr"
    align = "right" if lang == "ar" else "left"
    font = FONTS[lang]
    e = escape
    button = ""
    if link:
        button = (
            f'<tr><td style="padding:0 32px 24px 32px;" align="{align}">'
            f'<table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr>'
            f'<td bgcolor="{BLACK}" style="background:{BLACK};">'
            f'<a href="{e(link, quote=True)}" style="display:inline-block;padding:14px 24px;font-family:{font};'
            f'font-size:15px;font-weight:700;color:{WHITE};text-decoration:none;">{e(t["button"])}</a>'
            f"</td></tr></table></td></tr>"
        )
    paragraph = f"margin:0;font-family:{font};font-size:15px;line-height:1.7;color:{BLACK};"
    small = f"margin:0;font-family:{font};font-size:13px;line-height:1.7;color:{GREY_TEXT};"
    return f"""<!DOCTYPE html>
<html lang="{lang}" dir="{direction}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light only">
<meta name="supported-color-schemes" content="light only">
<title>{e(t["subject"])}</title>
</head>
<body style="margin:0;padding:0;background:{WHITE};" bgcolor="{WHITE}">
<div style="display:none;max-height:0;overflow:hidden;">{e(t["preheader"])}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="{WHITE}" style="background:{WHITE};">
<tr><td align="center" style="padding:24px 12px;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" dir="{direction}" style="max-width:560px;border:1px solid {GREY_RULE};background:{WHITE};" bgcolor="{WHITE}">
<tr><td bgcolor="{BLACK}" style="background:{BLACK};padding:16px 32px;" align="{align}">
<span style="font-family:{font};font-size:22px;font-weight:700;color:{WHITE};">{e(t["brand"])}</span>
</td></tr>
<tr><td style="padding:32px 32px 8px 32px;" align="{align}">
<h1 style="margin:0;font-family:{font};font-size:24px;line-height:1.4;font-weight:700;color:{BLACK};">{e(t["title"])}</h1>
</td></tr>
<tr><td style="padding:8px 32px 16px 32px;" align="{align}"><p style="{paragraph}">{e(t["intro"])}</p></td></tr>
<tr><td style="padding:0 32px 16px 32px;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr>
<td dir="ltr" align="center" style="border:2px solid {BLACK};padding:16px;font-family:{MONO};font-size:16px;line-height:1.6;font-weight:700;letter-spacing:0.5px;color:{BLACK};overflow-wrap:anywhere;word-wrap:break-word;">{_code_html(code)}</td>
</tr></table>
</td></tr>
<tr><td style="padding:0 32px 24px 32px;" align="{align}"><p style="{paragraph}">{e(expiry)}</p></td></tr>
{button}
<tr><td style="padding:0 32px;"><div style="border-top:1px solid {GREY_RULE};line-height:0;font-size:0;">&nbsp;</div></td></tr>
<tr><td style="padding:24px 32px 8px 32px;" align="{align}"><p style="{small}">{e(t["ignore"])}</p></td></tr>
<tr><td style="padding:8px 32px 32px 32px;" align="{align}"><p style="{small}">{e(t["never"])}</p></td></tr>
</table>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="max-width:560px;">
<tr><td style="padding:16px 32px;" align="{align}" dir="{direction}"><p style="{small}">{e(t["footer"])}</p></td></tr>
</table>
</td></tr>
</table>
</body>
</html>
"""
