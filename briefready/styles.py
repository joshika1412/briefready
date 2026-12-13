"""Visual style picker: match vague style words to style cards and apply a pick.

No AI call is made here. A pick is applied through edits.apply_edits, so the
item gets the label "chosen by the client" and the brief is rebuilt from the
same builder as every other edit (evidence or silence still holds).
"""
import copy
import html
import json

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


def suggest(item, styles):
    """Split styles into (matching the vague word, all the others)."""
    word = (item.get("quote") or "").strip().lower()
    match = [s for s in styles if word in [t.lower() for t in s.get("matchingTerms", [])]]
    rest = [s for s in styles if s not in match]
    return match, rest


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