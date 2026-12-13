"""Make website preview images with Gemini, once, and save them in the repo.

The app never calls an image model. It only shows the files this script saves:
    assets/previews/<business id>/<style id>.jpg

Setup (once):  pip install google-genai pillow
Key:           set LLM_API_KEY, or keep it in .streamlit/secrets.toml

Examples:
    python scripts/generate_previews.py --dry-run --business bakery   # only print the prompts
    python scripts/generate_previews.py --business bakery clinic      # make those two
    python scripts/generate_previews.py --all --pause 8               # make everything
    python scripts/generate_previews.py --business gym --force        # redo images

Existing images are skipped unless you pass --force, so it is safe to re-run
after a rate-limit or a failed image. Check every image before you commit it:
AI images sometimes garble text. Disclose the model in docs/disclosures.md.
"""
import argparse
import io
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from briefready import styles as lib  # noqa: E402

OUT = ROOT / "assets" / "previews"
DEFAULT_STYLES = ["clean-minimal", "modern-bold", "premium-luxe", "warm-friendly"]
# Tried in order. Check Google AI Studio for the current image model name.
MODELS = ["gemini-3.1-flash-image", "gemini-2.5-flash-image"]
MAX_WIDTH = 1200


def get_key():
    key = os.environ.get("LLM_API_KEY")
    if key:
        return key
    secrets = ROOT / ".streamlit" / "secrets.toml"
    if secrets.is_file():
        import tomllib
        with open(secrets, "rb") as f:
            return tomllib.load(f).get("LLM_API_KEY")
    return None


def build_prompt(profile, style):
    palette = style.get("palette", {})
    names = ", ".join(i["name"] for i in profile.get("items", []))
    fonts = style.get("fonts", {})
    return (
        f"A polished, modern website homepage design for a {profile['label'].lower()} "
        f"called \"{profile['brand']}\". Show the full desktop homepage as a flat UI design: "
        f"a navigation bar, a large hero section with the headline \"{profile['headline']}\" "
        f"and a \"{profile['cta']}\" button, then a row of three featured items ({names}). "
        "Use beautiful, realistic photography for the products or services. "
        f"Visual style: {style['name']} - {style.get('feel', '')}. "
        f"Colour palette: background {palette.get('background')}, surface {palette.get('surface')}, "
        f"main {palette.get('primary')}, accent {palette.get('accent')}. "
        f"Typography feel: {fonts.get('heading', '')} headings. "
        f"Layout: {str(style.get('layoutNotes', '')).rstrip('. ')}. "
        "Keep all text short and correctly spelled. No browser frame, no device mockup, "
        "no watermark, no logos of real brands."
    )


def generate_bytes(client, types, model, prompt):
    last = None
    for modalities in (["IMAGE"], ["TEXT", "IMAGE"]):
        for with_ratio in (True, False):
            try:
                kwargs = {"response_modalities": modalities}
                if with_ratio:
                    kwargs["image_config"] = types.ImageConfig(aspect_ratio="3:2")
                response = client.models.generate_content(
                    model=model, contents=prompt,
                    config=types.GenerateContentConfig(**kwargs),
                )
                for part in response.candidates[0].content.parts:
                    data = getattr(part, "inline_data", None)
                    if data and data.data:
                        return data.data
                last = RuntimeError("The model returned no image")
            except Exception as error:  # try the next option
                last = error
    raise last


def save_jpeg(raw, path):
    from PIL import Image
    image = Image.open(io.BytesIO(raw)).convert("RGB")
    if image.width > MAX_WIDTH:
        image = image.resize((MAX_WIDTH, round(image.height * MAX_WIDTH / image.width)))
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, "JPEG", quality=85, optimize=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--business", nargs="*", default=[], help="business ids, e.g. bakery clinic")
    parser.add_argument("--all", action="store_true", help="every business type")
    parser.add_argument("--styles", nargs="*", default=DEFAULT_STYLES, help="style ids")
    parser.add_argument("--model", help="use this model name only")
    parser.add_argument("--pause", type=float, default=5.0, help="seconds between images")
    parser.add_argument("--force", action="store_true", help="redo images that already exist")
    parser.add_argument("--dry-run", action="store_true", help="print the prompts, make nothing")
    args = parser.parse_args()

    profiles = [p for p in lib.load_profiles() if p["id"] != "default"]
    if not args.all:
        profiles = [p for p in profiles if p["id"] in args.business]
    if not profiles:
        ids = ", ".join(p["id"] for p in lib.load_profiles() if p["id"] != "default")
        sys.exit(f"Choose --business <ids> or --all. Business ids: {ids}")
    all_styles = {s["id"]: s for s in lib.load_styles()}
    unknown = [s for s in args.styles if s not in all_styles]
    if unknown:
        sys.exit(f"Unknown style ids: {unknown}. Known: {sorted(all_styles)}")

    jobs = [(p, all_styles[s]) for p in profiles for s in args.styles]
    if args.dry_run:
        for profile, style in jobs:
            print(f"\n== {profile['id']} / {style['id']} ==\n{build_prompt(profile, style)}")
        return

    key = get_key()
    if not key:
        sys.exit("No LLM_API_KEY found (environment variable or .streamlit/secrets.toml).")
    from google import genai
    from google.genai import types
    client = genai.Client(api_key=key)
    models = [args.model] if args.model else MODELS

    made, skipped, failed = 0, 0, []
    for number, (profile, style) in enumerate(jobs, 1):
        path = OUT / profile["id"] / f"{style['id']}.jpg"
        label = f"[{number}/{len(jobs)}] {profile['id']} / {style['id']}"
        if path.exists() and not args.force:
            print(f"{label}: already there, skipped")
            skipped += 1
            continue
        prompt = build_prompt(profile, style)
        done = False
        for model in models:
            for attempt in range(2):
                try:
                    raw = generate_bytes(client, types, model, prompt)
                    save_jpeg(raw, path)
                    print(f"{label}: saved with {model}")
                    made += 1
                    done = True
                    break
                except Exception as error:
                    print(f"{label}: {model} try {attempt + 1} failed: {str(error)[:140]}")
                    time.sleep(args.pause)
            if done:
                break
        if not done:
            failed.append(f"{profile['id']}/{style['id']}")
        time.sleep(args.pause)

    print(f"\nMade {made}, skipped {skipped}, failed {len(failed)}.")
    if failed:
        print("Failed (run again to retry only these):", ", ".join(failed))
    print(f"Images are in {OUT.relative_to(ROOT)}. Look at each one before you commit.")


if __name__ == "__main__":
    main()