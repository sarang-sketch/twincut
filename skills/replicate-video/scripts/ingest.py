"""Ingest a single accessible URL or a local video without modifying the input."""
import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

from common import cli, probe, run, write


def download(url, work):
    parts = urlsplit(url)
    if not parts.hostname or parts.username or parts.password:
        raise ValueError("Supply a public URL without embedded credentials.")
    try:
        run(sys.executable, "-m", "yt_dlp", "--ignore-config", "--no-plugin-dirs",
            "--no-playlist", "--playlist-items", "1", "--match-filter", "!is_live",
            "--retries", "1", "--extractor-retries", "0", "--fragment-retries", "1",
            "--socket-timeout", "20", "--no-progress", "--no-simulate",
            "-f", "bv*+ba/b", "--merge-output-format", "mp4", "-o", "media.%(ext)s",
            "--print-to-file", "after_move:filepath", "path.txt",
            "--print-to-file", "after_move:title", "title.txt", "--", url, cwd=work)
    except (subprocess.SubprocessError, ValueError):
        raise ValueError("Download failed. Supply the local video file instead; "
                         "check yt-dlp installation if all public links fail.") from None
    if not (work / "path.txt").is_file():
        raise ValueError("No downloadable video. Supply a local file instead.")
    path = (work / (work / "path.txt").read_text(encoding="utf-8").strip()).resolve()
    if not path.is_relative_to(work) or not path.is_file():
        raise ValueError("Expected one video. Supply a local file instead.")
    title = (work / "title.txt").read_text(encoding="utf-8").strip()
    return path, title, urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))


def ingest(source, out):
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    dest = out / "source.mp4"
    if any((out / n).exists() for n in ("source.mp4", "shots.json", "template.json", "final.mp4")):
        raise ValueError("Project already in use. Resume it or choose a new --out directory.")
    with tempfile.TemporaryDirectory(dir=out) as folder:
        work = Path(folder)
        if source.lower().startswith(("https://", "http://")):
            src, title, url = download(source, work)
        else:
            src = Path(source).expanduser().resolve()
            if not src.is_file():
                raise ValueError(f"File not found: {src}")
            title, url = src.stem, None
        info = probe(src)
        tmp = work / "source.mp4"
        flags = ["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", src, "-map",
                 f"0:{info['stream']}", "-map", "0:a:0?"]
        try:
            if info["rotation"] or info["sar"] not in ("1:1", "N/A", "0:1"):
                raise ValueError("Normalize display geometry")
            if src.suffix.lower() == ".mp4" and info["stream"] == 0:
                shutil.copyfile(src, tmp)
                method = "copy"
            else:
                run(*flags, "-c", "copy", tmp)
                method = "remux"
        except ValueError:
            run(*flags, "-vf", "scale=trunc(iw*sar/2+0.5)*2:ceil(ih/2)*2,setsar=1",
                "-fps_mode", "passthrough", "-c:v", "libx264", "-crf", "15",
                "-pix_fmt", "yuv420p", "-c:a", "aac", tmp)
            method = "normalized"
        result = probe(tmp)
        if result["duration"] <= 0 or result["rotation"]:
            raise ValueError("Invalid duration or display orientation. Export a square-pixel MP4.")
        tmp.replace(dest)
        write(out / "metadata.json", dict(title=title, url=url, method=method, **result))
    (out / "user-assets").mkdir(exist_ok=True)
    print(f"Ready: {dest} ({method})", flush=True)
    return dest


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input")
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    ingest(args.input, args.out)


if __name__ == "__main__":
    cli(main)
