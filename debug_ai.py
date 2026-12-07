import os
import tomllib

with open(".streamlit/secrets.toml", "rb") as f:
    os.environ["LLM_API_KEY"] = tomllib.load(f)["LLM_API_KEY"]

from briefready import extract

text = "Hi, I need a modern website for my bakery quickly. It should have a menu and online ordering. I'll send photos later."

try:
    points = extract.extract_points(text, "website")
    print("WORKED, points found:", len(points))
    for p in points:
        print(p["label"], "|", p["point"], "|", p["quote"])
except Exception as e:
    print("ERROR TYPE:", type(e).__name__)
    print("ERROR:", str(e)[:600])