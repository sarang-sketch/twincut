"""Exercise a checkout or installed copy with independent reference videos, offline after setup."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
CASES = {"portrait": [0, 45, 90], "print": [0, 72, 144, 216, 288, 360], "clips": [0, 36, 72]}


def run(*cmd, reject=None):
    result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                            timeout=300)
    if reject and result.returncode and reject in result.stderr:
        return
    if result.returncode or reject:
        raise RuntimeError(f"{cmd} returned {result.returncode}: {result.stdout[-800:]} {result.stderr[-800:]}")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check(root, name, cli, tools, render):
    project, sample = root / name, ROOT / "examples" / name
    run(*cli, "analyze", sample / "source.mp4", "--out", project)
    shots = read(project / "shots.json")["shots"]
    assert [s["start_frame"] for s in shots] + [shots[-1]["end_frame"]] == CASES[name]
    run(*cli, "build", project, "--tools", tools, reject="vision pass")
    # Substitute the reviewed edit only once the measurements have passed.
    shutil.copyfile(sample / "template.json", project / "template.json")
    if name == "print":
        shutil.copyfile(sample / "user-assets/dusk.png", project / "user-assets/dusk.png")
    if name == "clips":
        run(*cli, "render", project, "--tools", tools, reject="Replacement clips needed")
        assert len(list((project / "prompt-pack").glob("shot-*.md"))) == 2
        assert not (project / "final.mp4").exists()
        shutil.copytree(sample / "clips", project / "clips")
    if render:
        run(*cli, "render", project, "--tools", tools, "--compare-video")
    else:
        shutil.copyfile(sample / "final.mp4", project / "final.mp4")
        run(*cli, "verify", project, "--compare-video")
    report = read(project / "verify.json")
    assert all(report["checks"].values()) and report["duration_error_s"] == 0
    assert report["rendered_frames"] == CASES[name][-1] and not report["review_cuts"]
    assert all(s["cut_offset_s"] == 0 for s in report["shots"])
    assert (project / report["comparison_video"]["file"]).stat().st_size > 0
    run(*cli, "motion", project, "1", "--with-edit")
    assert (project / "detail/match-01.jpg").is_file()
    if name == "print":
        run("ffmpeg", "-nostdin", "-loglevel", "error", "-i", project / "final.mp4",
            "-vf", "negate=enable='between(n,144,215)'", "-an", "-c:v", "libx264",
            "-crf", "15", project / "defect.mp4")
        (project / "defect.mp4").replace(project / "final.mp4")
        run(*cli, "verify", project)
        bad = read(project / "verify.json")
        assert bad["worst_shot"] == 3
        assert bad["shots"][2]["score"] < report["shots"][2]["score"] - 20
    print(f"{name}: {report['rendered_frames']} frames, cuts aligned, checks passed", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skill", type=Path, default=ROOT / "skills/replicate-video")
    parser.add_argument("--tools", type=Path, default=Path(".replicate-tools"))
    parser.add_argument("--render", action="store_true", help="Rebuild instead of using the shipped edits")
    args = parser.parse_args()
    with TemporaryDirectory(prefix="open replicate ") as tmp:
        for case in CASES:
            check(Path(tmp), case, [sys.executable, "-B", args.skill.resolve() / "scripts/run.py"],
                  args.tools.resolve(), args.render)
