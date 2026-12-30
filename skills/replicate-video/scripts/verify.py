"""Compare every reference PTS with the nearest rendered frame. Scores are diagnostics."""
import argparse
import tempfile
from bisect import bisect_left
from fractions import Fraction
from pathlib import Path

import numpy as np
from common import cli, probe, read, run, write
from frames import delta, frames, sheets, thumbnail


def edges(a):
    y = a.astype(np.float32).mean(axis=2)
    return np.abs(np.diff(y, axis=1, prepend=0))[:, 1:] + np.abs(np.diff(y, axis=0, prepend=0))[:, 1:]


def score(a, b):
    # Compare region colour and coarse edge energy separately. Different words still matter.
    colour = delta(a, b)
    ea, eb = edges(a), edges(b)
    def blocks(m):
        return m[:, :150].reshape(9, 10, 15, 10).mean(axis=(1, 3))
    ea, eb = blocks(ea), blocks(eb)
    mass = float((ea+eb).sum())
    layout = float(np.abs(ea-eb).sum()) / max(100, mass)
    return 100 * (1 - (.70*colour/255 + .30*layout)), colour, 100*(1-layout)


def observed(video, pts, changes):
    prev = None
    for i, t, frame in frames(video):
        b = thumbnail(frame)
        pts.append(t)
        changes.append(delta(prev, b) if i else 0.)
        prev = b
        yield i, t, frame, b


def comparison_movie(source, final, data, rate, count):
    """Silent local review copy. Normalize each stream to the same zero and frame grid."""
    if (source.parent / "compare.mp4").resolve() in (source.resolve(), final.resolve()):
        raise ValueError("Use a distinct filename for comparison inputs.")
    w, h = data["width"], data["height"]
    wide = w >= h
    factor = min(1, 960 / max(w, h), 540 / min(w, h))
    w, h = (max(2, round(n * factor / 2) * 2) for n in (w, h))
    stack = "vstack" if wide else "hstack"
    pad = f"{w}:{h+4}" if wide else f"{w+4}:{h}"
    base = (f"setpts=PTS-STARTPTS,fps={rate}:round=near,scale={w}:{h},setsar=1,"
            "format=yuv420p,tpad=stop_mode=clone:stop=1")
    filters = (f"[0:v:0]{base},pad={pad}:0:0:color=0x73818b[ref];"
               f"[1:v:0]{base}[edit];[ref][edit]{stack}=shortest=1[pair]")
    with tempfile.TemporaryDirectory(dir=source.parent) as work:
        movie = Path(work) / "compare.mp4"
        run("ffmpeg", "-nostdin", "-v", "error", "-i", source, "-i", final,
            "-filter_complex", filters, "-map", "[pair]", "-an", "-frames:v", count,
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-movflags", "+faststart", movie)
        if abs(probe(movie)["duration"] - count / float(rate)) > .51 / float(rate):
            raise ValueError("Comparison movie duration mismatch. Review the stills instead.")
        movie.replace(source.parent / movie.name)
    return {"file": movie.name, "reference": "top" if wide else "left"}


def verify(source, final, compare_video=False):
    project = source.parent
    data, actual = read(project / "shots.json"), probe(final)
    template = read(project / "template.json") if (project / "template.json").exists() else {}
    rate = Fraction(str(template.get("source", {}).get("render_fps") or data["fps_ratio"]))
    fps = float(rate)
    if not data["shots"]:
        raise ValueError("No shots to compare.")
    pts, changes = [], []
    stream = observed(final, pts, changes)
    current = next(stream, None)
    if current is None:
        raise ValueError("No rendered video frames.")
    following = next(stream, None)
    cols, samples, rows = [], [], []
    shots = data["shots"]
    idx, values, count, entry = 0, [], 0, False
    with tempfile.TemporaryDirectory(dir=project) as tmp:
        for i, t, frame in frames(source):
            if idx == len(shots):
                raise ValueError("Source has extra frames. Re-measure in a fresh project.")
            while following and following[1]-t < t-current[1]:
                current, following = following, next(stream, None)
            s = shots[idx]
            if i == s["start_frame"]:
                entry = False
            a = thumbnail(frame)
            result = score(a, current[3])
            values.append((*result, i, current[0]))
            mid = i == s["samples"]["mid"]
            after = not entry and (t >= s["start"]+.1-1e-6 or i == s["end_frame"]-1)
            if mid or after:
                entry = entry or after
                paths = [Path(tmp)/f"{i}-{n}.jpg" for n in range(2)]
                for img, path in zip((frame, current[2]), paths):
                    small = img.to_image()
                    small.thumbnail((540, 720))
                    small.save(path, quality=94)
                cell = [(f"{s['id']:02}  REF   {t:.3f}s", paths[0]),
                        (f"EDIT   {current[1]:.3f}s   /   {result[0]:.1f}", paths[1])]
                if mid:
                    cols.append(cell)
                if after:
                    samples.append(cell)
            count += 1
            if i == s["end_frame"]-1:
                avg = np.mean(values, axis=0)
                lowest = min(values)
                rows.append(dict(id=s["id"], score=round(float(avg[0]), 2),
                                 rgb_mae=round(float(avg[1]), 2), edge_score=round(float(avg[2]), 2),
                                 worst_source_frame=lowest[3], worst_rendered_frame=lowest[4],
                                 frames=len(values)))
                idx += 1
                values = []
        for _ in stream:
            pass
        if count != data["frame_count"] or idx != len(shots):
            raise ValueError("Source changed or shots are incomplete. Re-measure in a fresh project.")
        ratio = actual["width"]/actual["height"]
        pages = sheets(project, "compare", cols, ratio, 3)
        pages += sheets(project, "compare-entry", samples, ratio, 3)

    for j, (row, s) in enumerate(zip(rows, shots)):
        if j == 0:
            row["cut_offset_s"] = 0.
            continue
        # Nearest strong visual event. A dissolve or matching backgrounds may be inconclusive.
        t = s["start"]
        window = min(.25, s["duration"]*.49, shots[j-1]["duration"]*.49)
        begin = max(1, bisect_left(pts, t-window))
        end = bisect_left(pts, t+window+1e-7)
        event = max(range(begin, end), key=changes.__getitem__, default=None)
        row["cut_offset_s"] = (round(pts[event]-t, 6) if event and changes[event] >= 5 else None)
    expected = round(data["duration"] * fps)
    geometry = all(actual[k] == data[k] for k in ("width", "height"))
    checks = dict(size=geometry, fps=abs(actual["fps"]-fps) < .0001, frames=len(pts) == expected,
                  duration=abs(actual["duration"]-data["duration"]) <= 1/fps+.00001)
    if "audio" in template:
        checks["audio_presence"] = actual["has_audio"] == any(template["audio"].get(k) for k in ("voice", "music"))
    issues = [r["id"] for r in rows if r["cut_offset_s"] is None or abs(r["cut_offset_s"]) > 1/fps+.00001]
    worst = min(rows, key=lambda r: r["score"])
    report = dict(checks=checks, source_frames=count, rendered_frames=len(pts), expected_frames=expected,
                  duration_error_s=round(actual["duration"]-data["duration"], 7),
                  review_cuts=issues, worst_shot=worst["id"], shots=rows, comparisons=pages)
    write(project / "verify.json", report)
    print(f"Compared {count} source frames. Worst shot: {worst['id']} ({worst['score']}). "
          f"Review cuts: {issues}. Inspect {project / pages[0]} and entry sheets.", flush=True)
    if not all(checks.values()):
        raise ValueError(f"Output checks failed: {checks}. See verify.json.")
    if compare_video:
        report["comparison_video"] = comparison_movie(source, final, data, rate, expected)
        write(project / "verify.json", report)
        print(f"Review motion: {project / 'compare.mp4'} (reference {report['comparison_video']['reference']})")
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("final", type=Path)
    p.add_argument("--compare-video", action="store_true")
    a = p.parse_args()
    verify(a.source, a.final, a.compare_video)


if __name__ == "__main__":
    cli(main)
