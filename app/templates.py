"""Layouts used by the demo client. Both follow: image(s), heading, subheading, call-to-action button."""
import html as H
import re

PLACEHOLDER = "https://placehold.co/"


def text_on(color: str) -> str:
    r, g, b = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    return "#111111" if (0.299 * r + 0.587 * g + 0.114 * b) / 255 > 0.6 else "#ffffff"


def derive_copy(description: str, headline: str, sub: str) -> tuple[str, str]:
    head = "" if headline in ("", "(write one)") else headline.strip()
    subtext = "" if sub in ("", "(write one)") else sub.strip()
    if not head:
        cleaned = re.sub(r"\b\d{2,4}\s*(?:x|×|by)\s*\d{2,4}\b", "", description).strip()
        parts = re.split(r"\s*[:;,—–]\s*|\.\s+", cleaned, maxsplit=1)
        head = parts[0]
        if not subtext and len(parts) > 1:
            subtext = parts[1]
    head = " ".join(head.split()[:8])
    subtext = " ".join((subtext or "Find out more below.").split()[:16])
    cap = lambda t: t[:1].upper() + t[1:]
    return H.escape(cap(head)), H.escape(cap(subtext))


def svg_art(size: int, fg: str, i: int) -> str:
    cx = (36, 62)[i % 2], (66, 38)[i % 2]
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 100 100" role="img" aria-label="Decorative graphic" '
        f'style="flex:none"><rect width="100" height="100" rx="14" fill="{fg}" opacity=".18"/>'
        f'<circle cx="{cx[0]}" cy="40" r="22" fill="{fg}"/><circle cx="{cx[1]}" cy="64" r="24" fill="{fg}" opacity=".55"/></svg>'
    )


def banner_html(w, h, color, head, sub, cta, images, urls) -> str:
    fg = text_on(color)
    btn_fg = color if fg == "#ffffff" else "#ffffff"
    wide = w >= 2 * h
    if wide:
        size = max(30, min(h - 20, 140))
        hs = max(14, min(30, int(h * 0.24)))
    else:
        per = max(40, int((w - 48) / max(images, 1)) - 12)
        size = max(30, min(int(h * 0.34), per, 140))
        hs = max(15, min(30, int(min(w / 11, h * 0.11))))
    ss = max(11, int(hs * 0.58))
    art = "".join(
        f'<img src="{H.escape(urls[i])}" alt="Banner image {i + 1}" style="width:{size}px;height:{size}px;object-fit:cover;border-radius:8px;flex:none">'
        if i < len(urls) else svg_art(size, fg, i)
        for i in range(images)
    )
    gallery = f'<div style="display:flex;gap:8px;flex:none;justify-content:center">{art}</div>' if images else ""
    button = (
        f'<a href="#" style="flex:none;background:{fg};color:{btn_fg};padding:{max(6, ss // 2)}px {ss + 6}px;'
        f'border-radius:6px;font-weight:700;font-size:{ss + 1}px;text-decoration:none">{cta}</a>'
    )
    copy = (
        f'<div style="font-size:{hs}px;font-weight:700;line-height:1.15">{head}</div>'
        f'<div style="font-size:{ss}px;line-height:1.3;margin-top:4px;opacity:.9">{sub}</div>'
    )
    base = (
        f"width:{w}px;height:{h}px;box-sizing:border-box;overflow:hidden;background:{color};color:{fg};"
        "font-family:Arial,Helvetica,sans-serif;display:flex;"
    )
    if wide:
        return f'<div style="{base}align-items:center;gap:14px;padding:0 16px">{gallery}<div style="flex:1;min-width:0">{copy}</div>{button}</div>'
    return f'<div style="{base}flex-direction:column;align-items:center;justify-content:center;gap:8px;padding:12px 24px;text-align:center">{gallery}<div>{copy}</div>{button}</div>'


def email_html(w, color, head, sub, cta, images, urls, body_text) -> str:
    tc, bg = text_on(color), color[1:]

    def pic(i, pw, ph):
        src = H.escape(urls[i]) if i < len(urls) else f"{PLACEHOLDER}{pw}x{ph}/{bg}/{tc[1:]}?text=Image+{i + 1}"
        return f'<img src="{src}" width="{pw}" height="{ph}" alt="Email image {i + 1}" style="display:block;width:100%;height:auto;border:0">'

    rows = ""
    if images == 1:
        rows += f'<tr><td style="padding:0">{pic(0, w, int(w * 0.4))}</td></tr>'
    elif images == 2:
        half = (w - 8) // 2
        rows += (
            '<tr><td style="padding:0"><table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>'
            f'<td width="50%" style="padding:0 4px 0 0">{pic(0, half, int(half * 0.7))}</td>'
            f'<td width="50%" style="padding:0 0 0 4px">{pic(1, half, int(half * 0.7))}</td></tr></table></td></tr>'
        )
    body = H.escape(" ".join(body_text.split())[:200])
    rows += (
        f'<tr><td style="padding:28px 28px 8px;font-size:28px;line-height:1.2;font-weight:700;color:#111111">{head}</td></tr>'
        f'<tr><td style="padding:0 28px 12px;font-size:18px;line-height:1.4;color:#444444">{sub}</td></tr>'
        f'<tr><td style="padding:0 28px 20px;font-size:16px;line-height:1.5;color:#555555">{body}</td></tr>'
        f'<tr><td style="padding:4px 28px 32px"><a href="#" style="display:inline-block;background:{color};color:{tc};'
        f'padding:14px 28px;border-radius:6px;font-weight:700;font-size:16px;text-decoration:none">{cta}</a></td></tr>'
    )
    return (
        f'<table role="presentation" width="{w}" cellpadding="0" cellspacing="0" style="width:{w}px;max-width:100%;'
        f'margin:0 auto;background:#ffffff;font-family:Arial,Helvetica,sans-serif;border-collapse:collapse">{rows}</table>'
    )
