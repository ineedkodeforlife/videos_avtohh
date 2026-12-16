import json
import os
import re
from pathlib import Path

# Height of the desk edge in the 1080 x 1920 frame.
EDGE = {"office":1110, "city":1044, "studio":1088, "home":1150}


def choose(draft):
    text = " ".join(str(draft.get(k,"")) for k in ("topic","title")).casefold()
    if draft.get("format") == "dialogue":
        return "office"
    if re.search(r"зарплат|оклад|доход|карьерн\w* рост|повышени|оффер|оплат\w* труд", text):
        return "city"
    if re.search("собеседован|интервью|рекрутер", text):
        return "office"
    if draft.get("format") == "example" or re.search("ошиб|разбор|плохо",text):
        return "studio"
    return "home"


def scene(job,root):
    script = job / "script.json"
    draft = json.loads(script.read_text(encoding="utf-8-sig")) if script.exists() else {}
    mode = os.getenv("VIDEO_BACKGROUND","auto").strip().lower() or "auto"
    name = choose(draft) if mode == "auto" else mode
    if name not in EDGE:
        return None,0
    if not (root / (name+".png")).is_file():
        name = "office"
    path = root / (name+".png")
    if not path.is_file():
        return None,0
    print("Location:", name)
    return path, EDGE[name]-958
