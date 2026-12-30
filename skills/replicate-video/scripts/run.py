"""Agent entry point. Analyze once; edit the template and render as often as needed."""
import argparse
from pathlib import Path
from common import cli


def main():
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(dest="command", required=True)
    setup = commands.add_parser("setup", help="Install the renderer into a local tools directory")
    setup.add_argument("--tools", type=Path, default=Path(".replicate-tools"))
    analysis = commands.add_parser("analyze", help="Create measurements, draft template and VIDEO.md")
    analysis.add_argument("source")
    analysis.add_argument("--out", required=True, type=Path)
    analysis.add_argument("--model", default="small")
    analysis.add_argument("--skip-audio", action="store_true")
    analysis.add_argument("--cuts", type=Path, help="JSON list of reviewed cut frame indices")
    motion = commands.add_parser("motion", help="Inspect holds and motion peaks in selected shots")
    motion.add_argument("project", type=Path)
    motion.add_argument("shots", nargs="+", type=int, help="One or more 1-based shot IDs")
    motion.add_argument("--with-edit", action="store_true", help="Pair with current final.mp4 frames")
    for choice in ("plan", "report", "build", "preview", "render", "verify"):
        sub = commands.add_parser(choice)
        sub.add_argument("project", type=Path)
        if choice in ("build", "preview", "render"):
            sub.add_argument("--tools", type=Path, default=Path(".replicate-tools"))
        if choice in ("render", "verify"):
            sub.add_argument("--compare-video", action="store_true",
                             help="Also make a silent, synchronized comparison MP4 when a reference exists")
        if choice == "render":
            sub.add_argument("--workers", type=int, default=2)
            sub.add_argument("--draft", action="store_true")
    a = p.parse_args()
    if a.command == "setup":
        import shutil
        import subprocess
        from compose import HF, GSAP
        npm = shutil.which("npm.cmd") or shutil.which("npm")
        if not npm:
            raise ValueError("Install Node 22.19+ including npm.")
        subprocess.run([npm, "install", "--prefix", str(a.tools.resolve()), "--no-audit", "--no-fund",
                        "--save-exact", HF, GSAP], check=True)
        return
    if a.command == "analyze":
        from ingest import ingest
        from measure import measure
        from transcribe import analyze_audio
        from plan import draft
        video = ingest(a.source, a.out)
        from common import read
        measure(video, cuts=read(a.cuts) if a.cuts else None)
        analyze_audio(video, a.model, a.skip_audio)
        draft(video.parent)
        print("Review the contact sheets and keyframes. Complete template.json before rendering.")
        return
    project = a.project.resolve()
    if a.command == "motion":
        from motion import inspect_motion
        inspect_motion(project, a.shots, a.with_edit)
        return
    if a.command == "plan":
        from plan import draft
        draft(project)
        return
    if a.command == "report":
        from plan import report
        for pack in report(project):
            print(f"Missing clip: see {pack}")
        return
    if a.command != "verify":
        from render import render
        render(project, a.tools, a.command, getattr(a, "workers", 2),
               "draft" if getattr(a, "draft", False) else "high")
        if a.command != "render":
            return
        if not all((project / n).is_file() for n in ("source.mp4", "shots.json")):
            print("Rendered from template only; no source comparison available.")
            return
    from verify import verify
    verify(project / "source.mp4", project / "final.mp4", a.compare_video)


if __name__ == "__main__":
    cli(main)
