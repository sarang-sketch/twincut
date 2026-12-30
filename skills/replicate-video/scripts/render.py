"""Compile, preview, or render a project. Source audio is never an implicit layer."""
import argparse
import os
import subprocess
import tempfile
import time
from pathlib import Path
from common import asset, cli, probe, read, run, write
from compose import compile_project, HF, GSAP
from plan import report


def finish(project, video, audio, duration, output):
    inputs = [asset(project, audio[k]) for k in ("voice", "music") if audio.get(k)]
    if not inputs:
        video.replace(output)
        return
    command = ["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", video]
    for track in inputs:
        command += ["-i", track]
    if len(inputs) == 2:
        filters = ("[1:a]apad,asplit=2[voice][key];[2:a]apad,volume=0.35[bed];"
                   "[bed][key]sidechaincompress=threshold=0.03:ratio=6:attack=15:release=300[duck];"
                   "[voice][duck]amix=inputs=2:normalize=0,alimiter=limit=0.95[mix]")
    else:
        filters = "[1:a]apad[mix]"
    run(*command, "-filter_complex", filters, "-map", "0:v:0", "-map", "[mix]",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", duration, "-movflags",
        "+faststart", output)


def render(project, tools, action="render", workers=2, quality="high"):
    started = time.perf_counter()
    project, tools = project.resolve(), tools.resolve()
    missing = report(project)
    if missing:
        raise ValueError("Replacement clips needed. See: " + ", ".join(missing))
    folder, rate, duration = compile_project(project, tools)
    if action == "build":
        return
    executable = tools / "node_modules" / "hyperframes" / "bin" / "hyperframes.mjs"
    if not executable.is_file():
        raise ValueError(f"Missing renderer. Install {HF} and {GSAP} under {tools}")
    node = ["node", str(executable)]
    env = dict(os.environ, HYPERFRAMES_NO_TELEMETRY="1")
    if action == "preview":
        subprocess.run(node + ["preview"], cwd=folder, check=True, env=env)
        return
    t = read(project / "template.json")
    with tempfile.TemporaryDirectory(dir=project) as work:
        video, output = Path(work)/"picture.mp4", Path(work)/"output.mp4"
        subprocess.run(node + ["render", "--fps", str(rate), "--output", str(video), "--workers",
                               str(workers), "--quality", quality, "--no-best-effort", "--strict"],
                       check=True, cwd=folder, env=env)
        finish(project, video, t.get("audio", {}), duration, output)
        info = probe(output)
        if (any(info[k] != t["source"][k] for k in ("width", "height"))
                or abs(info["fps"]-float(rate)) > .0001
                or abs(info["duration"]-duration) > .51/float(rate)):
            raise ValueError(f"Unexpected render geometry/timing: {info}")
        output.replace(project / "final.mp4")
    elapsed = time.perf_counter() - started
    write(project / "render.json", dict(**info, renderer=HF, wall_seconds=round(elapsed, 3),
                                        realtime_factor=round(elapsed/duration, 3)))
    print(f"Rendered {duration:.4f}s in {elapsed:.1f}s: {project / 'final.mp4'}", flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("project", type=Path)
    p.add_argument("--tools", type=Path, default=Path(".replicate-tools"))
    p.add_argument("--workers", type=int, default=2)
    p.add_argument("--quality", choices=["draft", "high"], default="high")
    p.add_argument("--action", choices=["build", "preview", "render"], default="render")
    a = p.parse_args()
    render(a.project, a.tools, a.action, a.workers, a.quality)


if __name__ == "__main__":
    cli(main)
