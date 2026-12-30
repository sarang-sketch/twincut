"""Create editable drafts; generate human notes and missing-shot instructions from JSON."""
from common import read, write


def draft(project):
    data = read(project / "shots.json")
    speech, beats = (read(project / file) for file in ["transcript.json", "beats.json"])
    shots = []
    for s in data["shots"]:
        line = " ".join(w["word"] for w in speech["words"] if s["start"] <= w["start"] < s["end"])
        shots.append({**{k: s[k] for k in ("id", "start_frame", "end_frame", "start", "end", "duration")},
                      "type": "review", "class": "REVIEW", "reference": s["keyframe"],
                      "background": {"type": "solid", "colour": s["dominant_colours"][0]},
                      "elements": [], "subject_box": None, "camera": {"move": "unreviewed"},
                      "transition_to_next": {"type": "cut", "duration": 0},
                      "spoken_line_original": line, "spoken_line_user": "", "caption_words": [],
                      "notes": ""})
    meta = {k: v for k, v in data.items() if k not in ("shots", "contact_sheets", "detector")}
    if data["variable_frame_rate"]:
        meta["render_fps"] = None
    template = dict(version=1, name=project.name, mode="review", source=meta,
                    style={"font_family": "Arial", "caption_style": {"size_pct": 5, "y_pct": 86}},
                    audio={"bpm": beats["bpm"], "beats": beats["beats"], "voice": None, "music": None},
                    shots=shots)
    target = project / "template.json"
    if target.exists():
        raise ValueError("template.json already exists. Reconcile reviewed cuts manually.")
    write(target, template)
    report(project)
    return template


def mode(shots):
    kinds = {s["class"] for s in shots}
    if not kinds <= {"CODE", "SWAP", "FILMED"}:
        return "review"
    return "C" if "FILMED" in kinds else "B" if "SWAP" in kinds else "A"


def media_for(s):
    box = s.get("subject_box") or {}
    return box.get("user_asset") or (f"clips/shot-{s['id']:02}.mp4" if s["class"] == "FILMED" else None)


def describe(obj):
    if not isinstance(obj, dict):
        return str(obj)
    pairs = []
    for k, v in obj.items():
        if isinstance(v, float):
            v = f"{v:.4f}".rstrip("0").rstrip(".")
        if isinstance(v, list):
            v = " → ".join(describe(item) for item in v)
        pairs.append(f"{k.replace('_', ' ')}: {describe(v)}")
    return "; ".join(pairs)


def write_brief(project, s, src):
    i = s["id"]
    pack = project / "prompt-pack"
    pack.mkdir(exist_ok=True)
    path = pack / f"shot-{i:02}.md"
    offset = (s.get("subject_box") or {}).get("media_start", 0)
    take = s["duration"] + offset
    subject = s.get("subject_description") or "the subject in the supplied brief"
    action = s.get("action") or s.get("notes") or "match the reviewed action"
    prompt = (f"{subject}. {action}. Camera: {describe(s['camera'])}. "
              f"Lighting: {s.get('lighting') or 'match the approved reference lighting'}. "
              f"Dialogue: {s.get('spoken_line_user') or 'none'}. "
              f"One continuous take for at least {take:.6f}s, {src['width']}×{src['height']}. "
              "No overlays, watermarks, added logos, extra characters, jump cuts or music.")
    guide = f"keyframes/shot-{i:02}-first.jpg"
    lines = [f"# Shot {i:02}", "", f"Save as `{media_for(s)}` in the project. "
             f"Use {offset:.6f}s to {take:.6f}s from the take. "
             f"Timeline: {s['start']:.6f}–{s['end']:.6f}s.", "",
             f"Local framing guide: `{guide}`." if (project / guide).is_file()
             else "Use the approved framing guide.", "",
             "Film this take or use an authorized replacement image with one of these prompts. "
             "Keep any extra duration at the end. Supply dialogue as a separate voice track.", "",
             f"**Veo:** {prompt}", "",
             f"**Seedance:** Preserve subject, framing and proportions from the replacement image. {prompt}", "",
             f"**Flow:** Start from the approved replacement still. Maintain continuity through the last frame. {prompt}"]
    path.write_text("\n".join(lines)+"\n", encoding="utf-8")
    return str(path)


def report(project):
    t = read(project / "template.json")
    shots, src = t["shots"], t["source"]
    status = mode(shots)
    if t["mode"] != status:
        t["mode"] = status
        write(project / "template.json", t)
    lines = [f"# {t['name']}", "", f"Mode {status} · {len(shots)} shots · {src['duration']} s · "
             f"{src['width']}×{src['height']} · {src.get('render_fps') or src['fps_ratio']} fps", ""]
    for f in ("transcript", "beats"):
        if (project / f"{f}.json").exists():
            lines.append(f"- {f}: {read(project / (f+'.json'))['status']}")
    cuts = {}
    if (project / "beats.json").is_file():
        rhythm = read(project / "beats.json")
        cuts = {c["id"]: c for c in rhythm.get("cuts", [])}
        if rhythm.get("bpm"):
            lines.append(f"- Estimated tempo: {rhythm['bpm']} BPM")
        if rhythm.get("mono_rms_dbfs") is not None:
            lines.append(f"- Reference level: {rhythm['mono_rms_dbfs']} dBFS (mono RMS)")
    lines += [f"- Audio inputs: {', '.join(str(t['audio'][k]) for k in ('voice', 'music') if t.get('audio', {}).get(k)) or 'silent'}",
              "", "| Shot | Seconds | Class / type | Movement | Replacement copy |",
              "|---:|---|---|---|---|"]
    details, missing = [], []
    for s in shots:
        i = s["id"]
        words = " · ".join(str(e.get("user_text", "")) for e in s["elements"] if e["kind"] == "text")
        captions = " ".join(w["word"] for w in s.get("caption_words", []))
        words = (words or captions or s.get("spoken_line_user", "")).replace("|", r"\|").replace("\n", " ")
        moves = [s["camera"]["move"]]
        moves += [e["animation_in"]["type"] for e in s["elements"] if e.get("animation_in")]
        lines.append(f"| {i} | {s['start']:.4f}–{s['end']:.4f} | {s['class']} / {s['type']} | {', '.join(moves)} | {words} |")
        details.extend(["", f"## Shot {i:02} · {s['duration']:.4f}s", "", s.get("notes", ""), "",
                        f"- Reference: {s.get('reference', 'not included')}",
                        f"- Background: {describe(s['background'])}; camera: {describe(s['camera'])}",
                        f"- Transition: {describe(s['transition_to_next'])}",
                        f"- Subject: {describe(s.get('subject_box') or media_for(s) or 'none')}",
                        f"- Source speech: {s.get('spoken_line_original','')}",
                        f"- Replacement speech: {s.get('spoken_line_user','')}",
                        f"- Captions: {', '.join(describe(c) for c in s.get('caption_words', [])) or 'none'}"])
        if s.get("action"):
            details.append(f"- Action: {s['action']}")
        if i in cuts:
            details.append(f"- Cut vs nearest beat: {cuts[i]['offset']:+.4f}s")
        for element in s["elements"]:
            details.append(f"- Layer: {describe(element)}")
        if s["class"] == "FILMED" and not (project / media_for(s)).is_file():
            missing.append(write_brief(project, s, src))
            details.append(f"- Missing take: [brief](prompt-pack/shot-{i:02}.md)")
    (project / "VIDEO.md").write_text("\n".join(lines+details)+"\n", encoding="utf-8")
    print(f"Mode {status}: {project / 'VIDEO.md'}", flush=True)
    return missing
