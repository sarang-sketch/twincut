"""Small shared IO helpers for all stages. Paths belong to the project, never the skill."""
import json
import subprocess
import sys
from fractions import Fraction
from pathlib import Path


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write(path, value):
    path = Path(path)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                    encoding="utf-8")
    temp.replace(path)


def run(*args, cwd=None, timeout=None):
    result = subprocess.run(list(map(str, args)), cwd=cwd, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, timeout=timeout, encoding="utf-8", errors="replace")
    if result.returncode:
        raise ValueError(f"{Path(args[0]).name}: {(result.stderr or result.stdout)[-1250:].strip()}")
    return result.stdout.strip()


def probe(path):
    raw = json.loads(run("ffprobe", "-v", "error", "-show_streams", "-show_format",
                         "-of", "json", Path(path).resolve()))
    videos = [s for s in raw["streams"] if s["codec_type"] == "video"
              and not s.get("disposition", {}).get("attached_pic")]
    if not videos:
        raise ValueError("No playable video stream.")
    v = videos[0]
    rate = next((Fraction(v[k]) for k in ("avg_frame_rate", "r_frame_rate")
                 if v.get(k) not in (None, "N/A", "0/0", "0/1")), None)
    if not rate or rate <= 0:
        raise ValueError("Missing frame rate; export a timed video first.")
    rotation = next((d["rotation"] for d in v.get("side_data_list", []) if "rotation" in d), 0)
    return dict(width=v["width"], height=v["height"], fps=float(rate), fps_ratio=str(rate),
                duration=float(v.get("duration", raw["format"].get("duration", 0))),
                rotation=rotation, sar=v.get("sample_aspect_ratio", "1:1"),
                codec=v["codec_name"], stream=v["index"],
                has_audio=any(s["codec_type"] == "audio" for s in raw["streams"]))


def asset(project, name):
    if not isinstance(name, str) or not name:
        raise ValueError("Expected a file in user-assets/ or clips/.")
    path = (project / name).resolve()
    if not any(path.is_relative_to(project.resolve() / d) for d in ("user-assets", "clips")):
        raise ValueError(f"Asset must stay under user-assets/ or clips/: {name}")
    if not path.is_file():
        raise ValueError(f"Missing asset: {path}")
    return path


def cli(function):
    try:
        function()
    except (OSError, ValueError, KeyError, TypeError, ImportError, subprocess.SubprocessError) as e:
        sys.exit(f"Error: {e}")
