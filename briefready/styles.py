"""Visual style picker: match vague style words to style cards and apply a pick.

No AI call is made here. A pick is applied through edits.apply_edits, so the
item gets the label "chosen by the client" and the brief is rebuilt from the
same builder as every other edit (evidence or silence still holds).
"""
import copy
import html
import json
import re
from pathlib import Path

from . import brief, edits, rules

CHOSEN = edits.CHOSEN  # "chosen by the client"
SUFFIX = f" ({CHOSEN})"


def load_styles():
    """List of style dicts from data/styles.json, or [] if the file is missing."""
    try:
        with open(edits.STYLES_FILE, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return []
    styles = data.get("styles", []) if isinstance(data, dict) else data
    return [s for s in styles if isinstance(s, dict) and s.get("id")]


def _picker_terms():
    # Vague words that the lexicon marks with "hasStylePicker".
    return {
        e["term"].lower() for e in rules.load_terms() if e.get("hasStylePicker")
    }


def _chosen_exists(items):
    return any(i.get("label") == CHOSEN for i in items)


def pending_style_items(result):
    """Unclear style words that still need a pick (none once a style is chosen)."""
    items = (result or {}).get("items") or []
    if _chosen_exists(items):
        return []
    terms = _picker_terms()
    return [
        i for i in items
        if i.get("label") == "Unclear"
        and not i.get("styleSkipped")
        and (i.get("quote") or "").strip().lower() in terms
    ]


def rank(items, styles):
    """Split styles into (matching any of the vague words, best first; all others)."""
    words = [(i.get("quote") or "").strip().lower() for i in items]
    scored = []
    for s in styles:
        terms = [t.lower() for t in s.get("matchingTerms", [])]
        scored.append((sum(1 for w in words if w in terms), s))
    match = [s for score, s in sorted(scored, key=lambda x: -x[0]) if score > 0]
    rest = [s for score, s in scored if score == 0]
    return match, rest


def suggest(item, styles):
    """Split styles into (matching the vague word, all the others)."""
    return rank([item], styles)


def swatch_html(style):
    """A small CSS preview: five colour blocks, the fonts and the feel."""
    palette = style.get("palette", {})
    blocks = "".join(
        f'<div title="{html.escape(name)}" style="flex:1;height:34px;'
        f'background:{html.escape(str(color))}"></div>'
        for name, color in palette.items()
    )
    fonts = style.get("fonts", {})
    font_line = html.escape(
        f"{fonts.get('heading', '')} + {fonts.get('body', '')}".strip(" +")
    )
    stack = html.escape(fonts.get("cssStack", "system-ui, sans-serif"), quote=True)
    return (
        '<div style="border:1px solid rgba(128,128,128,.35);border-radius:10px;'
        'overflow:hidden;margin-bottom:6px">'
        f'<div style="display:flex">{blocks}</div>'
        f'<div style="padding:6px 10px;font-family:{stack};font-size:.9rem">'
        f"{font_line}</div></div>"
    )


def _luminance(color):
    color = str(color).lstrip("#")
    if len(color) != 6:
        return 0.5
    try:
        r, g, b = (int(color[i:i + 2], 16) / 255 for i in (0, 2, 4))
    except ValueError:
        return 0.5
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _on(color):
    return "#111111" if _luminance(color) > 0.6 else "#FFFFFF"


def font_import_css(styles):
    """A <style> tag that loads the Google Fonts the cards use."""
    families = set()
    for s in styles:
        for key in ("heading", "body"):
            name = (s.get("fonts") or {}).get(key)
            if name:
                families.add(name)
    if not families:
        return ""
    query = "&".join(
        f"family={n.replace(' ', '+')}:wght@400;700" for n in sorted(families)
    )
    return (
        "<style>@import url('https://fonts.googleapis.com/css2?"
        f"{html.escape(query)}&display=swap');</style>"
    )


ROOT = Path(__file__).resolve().parent.parent
PROFILES_FILE = ROOT / "data" / "business_profiles.json"

DEFAULT_PROFILE = {
    "id": "default", "label": "General business", "keywords": [],
    "brand": "Your Brand", "headline": "Your business, beautifully online.",
    "tagline": "A short line that explains what you offer.", "cta": "Get started",
    "nav": ["Home", "About", "Services", "Contact"], "sectionTitle": "What we offer",
    "heroIcon": "star",
    "items": [
        {"name": "Service one", "price": "Learn more", "icon": "star"},
        {"name": "Service two", "price": "Learn more", "icon": "star"},
        {"name": "Service three", "price": "Learn more", "icon": "star"},
    ],
}

# name -> (viewBox, inner SVG). {A} is replaced by the style's accent colour.
ICONS = {
    "cake": ("0 0 130 110",
        '<ellipse cx="65" cy="100" rx="55" ry="7" fill="#000" opacity=".22"/>'
        '<rect x="18" y="58" width="94" height="38" rx="7" fill="#FBE7C6"/>'
        '<rect x="18" y="74" width="94" height="6" fill="#E9B97A"/>'
        '<path d="M18 62 h94 v8 q-6 12 -12 0 q-6 12 -12 0 q-6 12 -12 0 q-6 12 -12 0 q-6 12 -12 0 q-6 12 -12 0 q-6 12 -12 0 q-6 12 -12 0z" fill="{A}"/>'
        '<rect x="32" y="34" width="66" height="28" rx="6" fill="#FBE7C6"/>'
        '<path d="M32 38 h66 v8 q-5 11 -11 0 q-5 11 -11 0 q-5 11 -11 0 q-5 11 -11 0 q-5 11 -11 0 q-5 11 -11 0z" fill="{A}"/>'
        '<ellipse cx="65" cy="34" rx="33" ry="6" fill="{A}"/>'
        '<circle cx="52" cy="26" r="6" fill="#C81D4E"/><circle cx="68" cy="24" r="6" fill="#C81D4E"/>'
        '<circle cx="82" cy="27" r="5" fill="#E0426B"/>'),
    "cupcake": ("0 0 100 100",
        '<polygon points="22,52 78,52 70,92 30,92" fill="#C98B5B"/>'
        '<path d="M30 52 L34 92 M42 52 L44 92 M54 52 L54 92 M66 52 L64 92" stroke="#A8693F" stroke-width="2" fill="none"/>'
        '<ellipse cx="50" cy="50" rx="30" ry="12" fill="{A}"/><ellipse cx="50" cy="38" rx="22" ry="11" fill="{A}"/>'
        '<ellipse cx="50" cy="27" rx="13" ry="9" fill="{A}"/><circle cx="50" cy="15" r="5" fill="#C81D4E"/>'),
    "macaron": ("0 0 100 80",
        '<ellipse cx="50" cy="26" rx="34" ry="16" fill="{A}"/>'
        '<rect x="18" y="30" width="64" height="14" rx="6" fill="#FBF3E4"/>'
        '<ellipse cx="50" cy="50" rx="34" ry="16" fill="{A}"/>'),
    "plate": ("0 0 100 80",
        '<ellipse cx="50" cy="62" rx="42" ry="12" fill="#000" opacity=".2"/>'
        '<ellipse cx="50" cy="52" rx="40" ry="16" fill="#F4F4F4"/>'
        '<ellipse cx="50" cy="50" rx="28" ry="10" fill="#FFFFFF" stroke="#DDDDDD"/>'
        '<circle cx="42" cy="46" r="8" fill="{A}"/><circle cx="56" cy="48" r="6" fill="#6BA368"/>'
        '<circle cx="50" cy="52" r="5" fill="#E9B97A"/>'
        '<path d="M8 20 v26 M5 20 v12 M11 20 v12 M8 32 v14" stroke="#CFCFCF" stroke-width="2.5" fill="none"/>'
        '<path d="M92 20 q-6 10 0 22 v6" stroke="#CFCFCF" stroke-width="2.5" fill="none"/>'),
    "coffee": ("0 0 100 90",
        '<ellipse cx="43" cy="86" rx="34" ry="4" fill="#000" opacity=".2"/>'
        '<path d="M18 36 h50 v24 a24 24 0 0 1 -24 24 h-2 a24 24 0 0 1 -24 -24z" fill="#FFFFFF"/>'
        '<path d="M68 42 h6 a10 10 0 0 1 0 20 h-8" fill="none" stroke="#FFFFFF" stroke-width="5"/>'
        '<rect x="18" y="36" width="50" height="9" fill="{A}"/>'
        '<path d="M32 28 q-6 -8 0 -14 M44 28 q-6 -8 0 -14 M56 28 q-6 -8 0 -14" stroke="#FFFFFF" stroke-opacity=".7" stroke-width="3" fill="none" stroke-linecap="round"/>'),
    "tooth": ("0 0 100 100",
        '<path d="M30 18 q20 -10 40 0 q12 22 -2 38 q-4 28 -10 30 q-4 -20 -8 -20 q-4 0 -8 20 q-6 -2 -10 -30 q-14 -16 -2 -38z" fill="#FFFFFF" stroke="{A}" stroke-width="4" stroke-linejoin="round"/>'
        '<path d="M38 30 q6 -4 14 -2" stroke="{A}" stroke-opacity=".5" stroke-width="3" fill="none" stroke-linecap="round"/>'),
    "cross": ("0 0 100 100",
        '<circle cx="50" cy="50" r="38" fill="#FFFFFF"/>'
        '<rect x="42" y="24" width="16" height="52" rx="4" fill="{A}"/>'
        '<rect x="24" y="42" width="52" height="16" rx="4" fill="{A}"/>'),
    "dumbbell": ("0 0 100 60",
        '<rect x="34" y="26" width="32" height="8" fill="#BDBDBD"/>'
        '<rect x="22" y="12" width="12" height="36" rx="3" fill="{A}"/><rect x="66" y="12" width="12" height="36" rx="3" fill="{A}"/>'
        '<rect x="10" y="20" width="12" height="20" rx="3" fill="#E5E5E5"/><rect x="78" y="20" width="12" height="20" rx="3" fill="#E5E5E5"/>'),
    "camera": ("0 0 100 80",
        '<rect x="10" y="22" width="80" height="50" rx="8" fill="#2E2E2E"/><rect x="32" y="12" width="26" height="14" rx="4" fill="#2E2E2E"/>'
        '<circle cx="50" cy="47" r="19" fill="#CFCFCF"/><circle cx="50" cy="47" r="13" fill="{A}"/>'
        '<circle cx="45" cy="42" r="4" fill="#FFFFFF" opacity=".6"/><circle cx="80" cy="32" r="3" fill="{A}"/>'),
    "frame": ("0 0 100 80",
        '<rect x="8" y="8" width="84" height="64" rx="4" fill="#FFFFFF" stroke="#8A6B4A" stroke-width="5"/>'
        '<rect x="16" y="16" width="68" height="48" fill="#DDEBFA"/><circle cx="68" cy="30" r="7" fill="{A}"/>'
        '<path d="M16 64 l22 -26 l16 18 l10 -10 l20 18z" fill="#6E8F6A"/>'),
    "building": ("0 0 100 100",
        '<rect x="16" y="30" width="40" height="62" fill="{A}"/><rect x="56" y="48" width="28" height="44" fill="#FFFFFF" opacity=".85"/>'
        '<g fill="#FFFFFF" opacity=".85"><rect x="22" y="38" width="8" height="8"/><rect x="42" y="38" width="8" height="8"/>'
        '<rect x="22" y="54" width="8" height="8"/><rect x="42" y="54" width="8" height="8"/>'
        '<rect x="22" y="70" width="8" height="8"/><rect x="42" y="70" width="8" height="8"/></g>'
        '<rect x="8" y="92" width="84" height="3" fill="#000" opacity=".3"/>'),
    "book": ("0 0 100 80",
        '<path d="M50 18 q-18 -10 -38 -4 v52 q20 -6 38 4z" fill="#FFFFFF"/>'
        '<path d="M50 18 q18 -10 38 -4 v52 q-20 -6 -38 4z" fill="{A}"/>'
        '<path d="M50 18 v52" stroke="#000" stroke-opacity=".2" stroke-width="2"/>'),
    "laptop": ("0 0 100 80",
        '<rect x="18" y="12" width="64" height="42" rx="4" fill="#2E2E2E"/>'
        '<rect x="23" y="17" width="54" height="32" fill="{A}" opacity=".85"/>'
        '<path d="M8 60 h84 l-6 8 h-72z" fill="#CFCFCF"/>'),
    "gem": ("0 0 100 80",
        '<polygon points="28,12 72,12 92,34 50,74 8,34" fill="{A}"/>'
        '<polygon points="28,12 40,34 50,12 60,34 72,12" fill="#FFFFFF" opacity=".35"/>'
        '<polygon points="8,34 92,34 50,74" fill="#000" opacity=".15"/>'
        '<polygon points="40,34 60,34 50,74" fill="#FFFFFF" opacity=".25"/>'),
    "bag": ("0 0 100 100",
        '<path d="M34 38 v-8 a16 16 0 0 1 32 0 v8" fill="none" stroke="{A}" stroke-width="6"/>'
        '<rect x="18" y="38" width="64" height="52" rx="8" fill="{A}"/>'
        '<rect x="18" y="38" width="64" height="12" rx="6" fill="#FFFFFF" opacity=".25"/>'),
    "leaf": ("0 0 100 100",
        '<path d="M18 80 q-4 -52 36 -62 q30 -6 30 10 q0 44 -52 56z" fill="{A}"/>'
        '<path d="M22 78 q22 -24 46 -40" stroke="#FFFFFF" stroke-opacity=".7" stroke-width="3" fill="none"/>'),
    "house": ("0 0 100 90",
        '<polygon points="50,10 92,46 8,46" fill="{A}"/><rect x="18" y="46" width="64" height="38" fill="#FFFFFF"/>'
        '<rect x="42" y="58" width="16" height="26" fill="{A}"/>'
        '<rect x="24" y="54" width="12" height="12" fill="#BFD9F2"/><rect x="64" y="54" width="12" height="12" fill="#BFD9F2"/>'),
    "star": ("0 0 100 100",
        '<polygon points="50,8 61,38 93,38 67,57 77,89 50,70 23,89 33,57 7,38 39,38" fill="{A}"/>'),
}


def icon_svg(name, accent):
    """An inline SVG icon filled with the style's accent colour."""
    view_box, inner = ICONS.get(name) or ICONS["star"]
    return (
        f'<svg viewBox="{view_box}" xmlns="http://www.w3.org/2000/svg" '
        f'style="width:100%;height:100%">{inner.replace("{A}", accent)}</svg>'
    )


def load_profiles():
    """Business types from data/business_profiles.json (the default is always last)."""
    try:
        with open(PROFILES_FILE, encoding="utf-8") as f:
            data = json.load(f)
        profiles = data.get("profiles", []) if isinstance(data, dict) else data
        profiles = [p for p in profiles if isinstance(p, dict) and p.get("id")]
    except (OSError, ValueError):
        profiles = []
    return profiles + [DEFAULT_PROFILE]


def detect_business(text):
    """The business type that best matches the client's words, else a general one."""
    best, best_score = DEFAULT_PROFILE, 0
    for profile in load_profiles():
        score = sum(
            1 for kw in profile.get("keywords", [])
            if re.search(r"(?<!\w)" + re.escape(kw), text or "", re.IGNORECASE)
        )
        if score > best_score:
            best, best_score = profile, score
    return best


PREVIEW_DIR = ROOT / "assets" / "previews"
IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".webp")


def preview_path(style, business=None):
    """A generated preview image, if one exists.

    Looks for assets/previews/<business id>/<style id>.jpg (made by
    scripts/generate_previews.py), then for a "previewImage" path in styles.json.
    """
    biz = business.get("id") if isinstance(business, dict) else None
    sid = style.get("id")
    if biz and biz != "default" and isinstance(sid, str):
        for ext in IMAGE_EXTS:
            path = PREVIEW_DIR / biz / f"{sid}{ext}"
            if path.is_file():
                return path
    name = style.get("previewImage")
    if not isinstance(name, str) or not name:
        return None
    path = (ROOT / name).resolve()
    if ROOT in path.parents and path.is_file():
        return path
    return None


def mockup_html(style, business=None):
    """A website preview for this style, filled with the client's kind of business."""
    profile = business if isinstance(business, dict) else DEFAULT_PROFILE
    p = style.get("palette", {})
    bg = html.escape(p.get("background", "#FFFFFF"))
    surface = html.escape(p.get("surface", "#F3F4F6"))
    primary = html.escape(p.get("primary", "#111111"))
    accent_raw = p.get("accent", "#2563EB")
    accent = html.escape(accent_raw)
    on_accent = _on(accent_raw)
    text = html.escape(p.get("text", "#222222"))
    fonts = style.get("fonts", {})
    head_f = html.escape(
        f"'{fonts.get('heading', 'Inter')}', Georgia, serif", quote=True)
    body_f = html.escape(
        f"'{fonts.get('body', 'Inter')}', system-ui, sans-serif", quote=True)
    esc = lambda value: html.escape(str(value))

    cards = "".join(
        f'<div style="flex:1;background:{surface};border-radius:10px;padding:8px 6px;'
        'text-align:center;display:flex;flex-direction:column;align-items:center">'
        f'<div style="height:56px;width:100%;display:flex;align-items:center;'
        f'justify-content:center">{icon_svg(item.get("icon"), accent_raw)}</div>'
        f'<div style="font-family:{head_f};font-size:.72rem;font-weight:700;color:{primary};'
        f'margin-top:4px">{esc(item.get("name", ""))}</div>'
        f'<div style="font-size:.7rem;opacity:.85">{esc(item.get("price", ""))}</div></div>'
        for item in (profile.get("items") or [])[:3]
    )
    nav = " &nbsp; ".join(esc(n) for n in profile.get("nav", []))
    return (
        f'<div style="background:{bg};color:{text};font-family:{body_f};'
        'border:1px solid rgba(128,128,128,.35);border-radius:12px;overflow:hidden;'
        'margin-bottom:8px">'
        f'<div style="background:{surface};padding:8px 12px;display:flex;'
        'justify-content:space-between;align-items:center">'
        f'<span style="font-family:{head_f};font-weight:700;color:{primary};'
        f'font-size:.95rem">{esc(profile.get("brand", "Your Brand"))}</span>'
        f'<span style="font-size:.64rem;opacity:.8">{nav}</span></div>'
        '<div style="display:flex;align-items:center;gap:8px;padding:16px 14px 10px">'
        '<div style="flex:1.2">'
        f'<div style="font-family:{head_f};font-weight:700;color:{primary};'
        f'font-size:1.4rem;line-height:1.1">{esc(profile.get("headline", ""))}</div>'
        f'<div style="font-size:.74rem;margin:6px 0 10px;opacity:.85">'
        f'{esc(profile.get("tagline", ""))}</div>'
        f'<span style="display:inline-block;background:{accent};color:{on_accent};'
        'padding:5px 14px;border-radius:999px;font-size:.74rem;font-weight:700">'
        f'{esc(profile.get("cta", "Get started"))}</span></div>'
        '<div style="flex:1;height:110px;display:flex;align-items:center;'
        f'justify-content:center">{icon_svg(profile.get("heroIcon"), accent_raw)}</div></div>'
        f'<div style="text-align:center;font-family:{head_f};font-size:.8rem;'
        f'font-weight:700;color:{primary};padding:2px 0 6px">'
        f'{esc(profile.get("sectionTitle", ""))}</div>'
        f'<div style="display:flex;gap:8px;padding:0 14px 14px">{cards}</div></div>'
    )


def _statement(style):
    text = style.get("briefStatement") or style.get("name", "")
    text = text.strip().rstrip(".")
    if text.endswith(SUFFIX):
        text = text[: -len(SUFFIX)]
    return text


def apply_style(result, item_id, style_id):
    """New result with the chosen style in the brief. The input is not changed."""
    action = {"type": "select_style", "targetId": item_id, "styleId": style_id}
    out = edits.apply_edits(result, [action], "")
    style = next((s for s in load_styles() if s["id"] == style_id), None)
    terms = _picker_terms()
    for item in out["items"]:
        if item.get("label") == "Unclear" and (item.get("quote") or "").strip().lower() in terms:
            item["question"] = None  # the client already picked a style
    if style is not None:
        for item in out["items"]:
            if item.get("styleId") == style_id and item.get("label") == CHOSEN:
                item["point"] = _statement(style)
        built = brief.build(out["items"])
        out["briefText"] = built["briefText"]
        out["checklist"] = built["checklist"]
        out["questions"] = built["questions"]
    return out


def skip_style(result, item_id):
    """Mark the style point as skipped. It stays Unclear / To be confirmed."""
    out = copy.deepcopy(result)
    for item in out.get("items", []):
        if item.get("id") == item_id:
            item["styleSkipped"] = True
    return out