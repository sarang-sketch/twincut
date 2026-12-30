"""Compile editable layers into local HyperFrames clips. No network assets or source layers."""
import json
import math
import re
import shutil
from PIL import Image
from fractions import Fraction
from pathlib import Path
from common import asset, probe, read
from plan import media_for, mode

HERE = Path(__file__).resolve().parent
HF = "hyperframes@0.10.82"
GSAP = "gsap@3.13.0"


def checked(t, project):
    src = t["source"]
    if t["version"] != 1 or not t["shots"] or mode(t["shots"]) == "review":
        raise ValueError("Complete the vision pass. Every class must be CODE, SWAP or FILMED.")
    if src.get("variable_frame_rate") and not src.get("render_fps"):
        raise ValueError("VFR source: choose source.render_fps explicitly; source PTS remain authoritative.")
    fps = Fraction(str(src.get("render_fps") or src["fps_ratio"]))
    if not 1 <= fps <= 240 or any(type(src[k]) != int or not 0 < src[k] <= 16384
                                  for k in ("width", "height")):
        raise ValueError("Invalid dimensions or fps.")
    if src["width"] % 2 or src["height"] % 2:
        raise ValueError("H.264 delivery requires even dimensions. Choose and disclose the padding.")
    prev = 0
    measured = read(project / "shots.json") if (project / "shots.json").exists() else None
    if measured and len(measured["shots"]) != len(t["shots"]):
        raise ValueError("Shot count differs from shots.json. Reconcile the cut list.")
    if measured and any(src[k] != measured[k] for k in ("width", "height", "fps_ratio")):
        raise ValueError("Source geometry/rate changed. Make a template-only variant for reframing.")
    if measured and not measured.get("variable_frame_rate") and fps != Fraction(measured["fps_ratio"]):
        raise ValueError("Use the source frame rate or make a template-only variant.")
    for i, s in enumerate(t["shots"], 1):
        start, end = s["start"], s["end"]
        if (s["id"] != i or abs(start-prev) > .000001 or not math.isfinite(start+end)
                or round(end*fps) <= round(start*fps) or abs(end-start-s["duration"]) > .000001):
            raise ValueError(f"Shot {i}: invalid order, gap, overlap or duration shorter than one frame.")
        if measured and any(abs(s[k] - measured["shots"][i-1][k]) > .000001 for k in ("start", "end")):
            raise ValueError(f"Shot {i} timing differs from shots.json; fix the edit or use a variant folder.")
        if measured and any(s.get(k) != measured["shots"][i-1][k] for k in ("start_frame", "end_frame")):
            raise ValueError(f"Shot {i}: frame bounds must match shots.json.")
        prev = end
        if not s["type"] or s["type"] == "review" or s["camera"]["move"] == "unreviewed":
            raise ValueError(f"Shot {i}: review type and camera before rendering.")
        if s["class"] == "SWAP" and not media_for(s):
            raise ValueError(f"Shot {i}: supply subject_box.user_asset.")
        if s["class"] == "FILMED" and Path(media_for(s)).suffix.lower() not in VIDEO_TYPES:
            raise ValueError(f"Shot {i}: FILMED requires a replacement movie. Use SWAP for a still.")
        if s["background"]["type"] != "solid" or not re.fullmatch("#[a-fA-F0-9]{6}", s["background"]["colour"]):
            raise ValueError(f"Shot {i}: use a solid #RRGGBB base with additional layers.")
        if s["transition_to_next"]["type"] not in ("cut", "hard-cut", "match-cut", "fade", "wipe-left"):
            raise ValueError(f"Shot {i}: encode the transition in keyframes, or use a supported transition.")
        for word in s.get("caption_words", []):
            if not 0 <= word["start"] < word["end"] <= end-start+.000001:
                raise ValueError(f"Shot {i}: caption times must be shot-local and within duration.")
    if abs(prev-src["duration"]) > .000001:
        raise ValueError("Last shot must end at source.duration.")
    return fps


def compile_project(project, tools):
    t = read(project / "template.json")
    rate = checked(t, project)
    src = t["source"]
    folder = project / "shots-html"
    folder.mkdir(exist_ok=True)
    vendor = tools / "node_modules" / "gsap" / "dist" / "gsap.min.js"
    if not vendor.is_file():
        raise ValueError(f"Install renderer: npm install --prefix \"{tools}\" {HF} {GSAP}")
    shutil.copyfile(vendor, folder / "gsap.min.js")
    style = t.get("style", {})
    if style.get("font_asset"):
        font = asset(project, style["font_asset"])
        if font.suffix.lower() not in (".ttf", ".woff", ".woff2", ".otf"):
            raise ValueError("Expected a local font file.")
        shutil.copyfile(font, folder / ("face"+font.suffix.lower()))
        style["font_family"] = "UserFont"
    css = ("@font-face{font-family:UserFont;src:url(face"+font.suffix.lower()+")}"
           if style.get("font_asset") else "")
    snippets, actions = [], []
    for shot in t["shots"]:
        markup, layers = scene(shot, project, folder, style, rate)
        (folder / f"shot-{shot['id']:02}.html").write_text(markup, encoding="utf-8")
        snippets.append(markup)
        actions.extend(layers)
    payload = json.dumps([style, actions], allow_nan=False, ensure_ascii=True).replace("<", r"\u003c")
    js = (HERE.parent / "assets" / "timeline.js").read_text(encoding="utf-8")
    duration = round(src["duration"] * rate) / float(rate)
    html = f"""<!doctype html><html><head><meta charset="UTF-8">
<style>{css}
*{{box-sizing:border-box}}body{{margin:0;background:#000}}
#stage,.scene,.layer,.item{{position:absolute;overflow:hidden}}
.scene{{inset:0}}.item{{inset:0;width:100%;height:100%}}
</style><script src="gsap.min.js"></script></head><body>
<div id="stage" data-composition-id="main" data-width="{src['width']}" data-height="{src['height']}"
 data-start="0" data-duration="{duration}" style="width:{src['width']}px;height:{src['height']}px">
{chr(10).join(snippets)}</div>
<script>const [theme,layers]={payload}; const lengthSeconds={duration};
{js}</script></body></html>"""
    (folder / "index.html").write_text(html, encoding="utf-8")
    print(f"Composed {folder / 'index.html'} at {rate} fps", flush=True)
    return folder, rate, duration


VIDEO_TYPES = {".mp4", ".webm", ".mov", ".m4v"}
ANIMATIONS = {"fade", "fade-up", "fade-down", "slide-left", "slide-right", "scale-in",
              "scale-out", "blur-in", "bounce-in", "rise", "line-mask-reveal", "none"}
POSE = {"at", "x", "y", "scale", "opacity", "rotation", "ease", "xPercent", "yPercent"}


def scene(shot, project, folder, style, rate):
    sid = shot["id"]
    start, end = (round(shot[k] * rate) / float(rate) for k in ("start", "end"))
    length = end - start
    elements = list(shot["elements"])
    if media_for(shot):
        elements.insert(0, dict({"x_pct": 50, "y_pct": 50, "w_pct": 100, "h_pct": 100},
                               **(shot.get("subject_box") or {})))
        elements[0].update(kind="media", user_asset=media_for(shot))
    for word in shot.get("caption_words", []):
        el = {"x_pct": 50, "y_pct": 86, "size_pct": 5, "colour": "#FFFFFF", "weight": 700,
              "bg": "#111111", **style.get("caption_style", {})}
        el.update(kind="text", user_text=word["word"], at=word["start"], until=word["end"])
        elements.append(el)
    bg = shot["background"]["colour"]
    markup = [f'<div class="scene" id="s{sid}" style="background:{bg};opacity:0">']
    actions = [[f"s{sid}", start, length, {"kind": "scene"}]]
    transition = shot["transition_to_next"]
    if transition["type"] in ("fade", "wipe-left"):
        d = transition["duration"]
        if not 0 < d <= length:
            raise ValueError(f"Shot {sid}: invalid transition duration.")
        actions.append([f"s{sid}", end-d, d, {"kind": "transition", "effect": transition["type"]}])
    for j, el in enumerate(elements, 1):
        name, kind = f"s{sid}e{j}", el["kind"]
        at, until = el.get("at", 0), min(el.get("until", length), length)
        if el.get("until", length) > max(length, shot["duration"])+.000001:
            raise ValueError(f"{name}: until exceeds shot duration.")
        if any(not 0 < el.get(k, 100) < 10000 for k in ("w_pct", "h_pct")):
            raise ValueError(f"{name}: use positive width and height percentages.")
        if not 0 <= at < until or any(not math.isfinite(el[k]) for k in ("x_pct", "y_pct")):
            raise ValueError(f"{name}: invalid placement or local time.")
        dur = until-at
        for key in ("animation_in", "animation_out"):
            a = el.get(key, {})
            if a.get("type", "none") not in ANIMATIONS or not 0 <= a.get("duration", 0) <= dur+.000001:
                raise ValueError(f"{name}: unsupported {key} or duration. Use explicit keyframes.")
        prev = -1
        for pose in el.get("keyframes", []):
            if set(pose)-POSE or not 0 <= pose["at"] <= dur+.000001 or pose["at"] <= prev:
                raise ValueError(f"{name}: invalid or unordered pose.")
            prev = pose["at"]
        content = '<div class="item"></div>'
        if kind == "media":
            if el.get("fit", "cover") not in ("cover", "contain"):
                raise ValueError(f"{name}: use cover or contain; never stretch the asset.")
            path = asset(project, el["user_asset"])
            ext = path.suffix.lower()
            filename = f"{name}{ext}"
            if ext in VIDEO_TYPES:
                offset = float(el.get("media_start", 0))
                if not math.isfinite(offset) or offset < 0 or probe(path)["duration"] + .5/float(rate) < offset+dur:
                    raise ValueError(f"{name}: replacement too short. Supply at least {offset+dur:.4f}s.")
                content = (f'<video class="item clip" id="{name}v" muted playsinline src="{filename}" '
                           f'data-start="{start+at}" data-duration="{dur}" data-media-start="{offset}" '
                           f'data-track-index="{j}"></video>')
            elif ext in (".png", ".jpg", ".jpeg", ".webp", ".avif"):
                with Image.open(path) as im:
                    if min(im.size) < 720:
                        print(f"Check sharpness: {name} uses {path.name} ({im.width}x{im.height}).")
                content = f'<img class="item" src="{filename}" alt="">'
            else:
                raise ValueError(f"Unsupported media extension: {ext}")
            shutil.copyfile(path, folder / filename)
        elif kind == "text":
            if not isinstance(el.get("user_text"), str) or not el.get("size_pct", 0) > 0:
                raise ValueError(f"{name}: missing user_text or positive size_pct.")
        elif kind != "shape":
            raise ValueError(f"{name}: use text, shape or media.")
        markup.append(f'<div class="layer" id="{name}">{content}</div>')
        actions.append([name, start+at, dur, el])
    markup.append("</div>")
    return "\n".join(markup), actions

