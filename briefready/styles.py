"""Helpers for loading and presenting the curated visual style library."""
import json
from pathlib import Path

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "styles.json"


def load_styles():
    with DATA_FILE.open(encoding="utf-8") as handle:
        data = json.load(handle)
    return data.get("styles", [])


def get_style(style_id):
    return next((style for style in load_styles() if style["id"] == style_id), None)


def swatch_html(style):
    """Return a small, accessible preview built from the library's CSS palette."""
    palette = style.get("palette", {})
    colors = [palette.get(key, "#FFFFFF") for key in
              ("background", "surface", "primary", "accent", "text")]
    name = style.get("name", "Style preview")
    feel = style.get("feel", "")
    heading = style.get("fonts", {}).get("heading", "System")
    body = style.get("fonts", {}).get("body", "System")
    # Color values come from the checked-in style data; restrict to hex strings.
    safe_colors = [c if isinstance(c, str) and len(c) == 7 and c.startswith("#")
                   else "#FFFFFF" for c in colors]
    return f"""
    <div style="border:1px solid #d9dee7;border-radius:12px;overflow:hidden;
                font-family:system-ui,sans-serif;margin:0 0 8px 0;">
      <div style="height:68px;background:{safe_colors[0]};padding:12px;
                  display:flex;gap:8px;align-items:flex-end;">
        <div style="background:{safe_colors[1]};border-radius:8px;padding:8px 12px;
                    color:{safe_colors[4]};flex:1;font-size:12px;">
          <div style="font-weight:700;color:{safe_colors[2]};font-size:16px;">Aa</div>
          <div>Sample content</div>
        </div>
        <div style="width:30px;height:30px;border-radius:8px;background:{safe_colors[3]};"></div>
      </div>
      <div style="padding:10px 12px;background:white;color:#1f2937;">
        <div style="display:flex;gap:5px;margin-bottom:7px;">
          {''.join(f'<span style="display:inline-block;width:20px;height:12px;border-radius:3px;background:{c};border:1px solid #ddd;"></span>' for c in safe_colors)}
        </div>
        <div style="font-size:12px;color:#475569;">{heading} + {body}</div>
        <div style="font-size:12px;color:#64748b;margin-top:4px;">{feel}</div>
      </div>
    </div>
    """


def choose_style_item(item, style):
    """Turn the client-selected style card into a confirmed constraint."""
    item.update({
        "label": "Confirmed",
        " category": "constraint",
        "category": "constraint",
        "point": style["briefStatement"],
        "quote": None,
        "start": None,
        "end": None,
        "reason": "The client selected this style card.",
        "question": None,
        "priority": None,
        "decisionId": "style_refs",
        "styleId": style["id"],
        "styleName": style["name"],
    })
    item.pop(" category", None)
    return item
