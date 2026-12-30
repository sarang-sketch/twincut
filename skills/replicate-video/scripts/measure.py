"""Measure cuts and motion, retain source presentation times and first/mid/last frames."""
import argparse
from bisect import bisect_right
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
from statistics import median

import numpy as np
from PIL import Image
from scenedetect import AdaptiveDetector, ContentDetector, FrameTimecode

from common import cli, probe, read, write
from frames import delta, extract, frames, sheets, thumbnail


def content_hint(image):
    """Suggest symmetric, near-black bars only. Never crop reference pixels."""
    rgb = np.asarray(image.convert("RGB").resize((256, 144)))
    visible = rgb.max(axis=2) > 18
    def margin(axis):
        occupied = np.flatnonzero(visible.mean(axis=axis) > .05)
        if not len(occupied):
            return 0
        n = visible.shape[1-axis]
        left, right = int(occupied[0]), int(n-1-occupied[-1])
        return round(100*min(left, right)/n, 2) if min(left, right) >= 3 and abs(left-right) <= 3 else 0
    x, y = margin(0), margin(1)
    if x or y:
        return dict(x_pct=50, y_pct=50, w_pct=round(100-2*x, 2), h_pct=round(100-2*y, 2))
    return None


def measure(video, detector="adaptive", threshold=None, cuts=None):
    project = video.parent
    info = probe(video)
    if info["rotation"]:
        raise ValueError("Use ingest.py to normalize rotation first.")
    fps, w, h = info["fps"], info["width"], info["height"]
    aspect = Fraction(w, h)
    if detector == "adaptive":
        engine = AdaptiveDetector(adaptive_threshold=threshold or 3.0, min_scene_len=1)
    else:
        engine = ContentDetector(threshold=threshold or 27, min_scene_len=1)
    times, motion, boundaries = [], [], []
    prev = None
    for i, t, frame in frames(video):
        if times and t <= times[-1]:
            raise ValueError(f"Non-increasing timestamps at frame {i}. Normalize first.")
        small = thumbnail(frame, 256, 144)
        boundaries.extend(x.frame_num for x in engine.process_frame(FrameTimecode(i, fps), small))
        times.append(t)
        motion.append(round(delta(small, prev), 3) if i else 0)
        prev = small
        last_length = float((frame.duration or 0) * frame.time_base)
        if i and i % 500 == 0:
            print(f"Scanned {i} frames ({t:.1f}s)", flush=True)
    if not times:
        raise ValueError("No frames decoded.")
    count = len(times)
    steps = [b-a for a, b in zip(times, times[1:])]
    typical = median(steps) if steps else 1 / fps
    duration = times[-1] + (last_length or typical)
    vfr = any(abs(d-typical) > max(.0011, .02 * typical) for d in steps)
    if cuts is not None:
        boundaries = cuts
        detector = "reviewed"
    if any(type(n) is not int or not 0 < n < count for n in boundaries):
        raise ValueError(f"Cut indices must be integers from 1 to {count-1}.")
    edges = [0, *sorted(set(boundaries)), count]
    times.append(duration)
    targets = defaultdict(list)
    shots = []
    for sid, (a, b) in enumerate(zip(edges, edges[1:]), 1):
        start, end = times[a], times[b]
        mid = bisect_right(times, (start + end) / 2, a, b) - 1
        indices = {"first": a, "mid": mid, "last": b-1}
        prefix = f"keyframes/shot-{sid:02}"
        for label, n in indices.items():
            targets[n].append(project / f"{prefix}-{label}.jpg")
        changes = motion[a+1:b]
        peaks = sorted(sorted(range(a+1, b), key=motion.__getitem__, reverse=True)[:4])
        shots.append(dict(id=sid, start_frame=a, end_frame=b, start=round(start, 8),
                          end=round(end, 8), duration=round(end-start, 8),
                          keyframe=f"{prefix}-mid.jpg", samples=indices,
                          is_static=max(changes, default=0) < 1.0, short=end-start < .25,
                          peak_motion_frames=[n for n in peaks if motion[n] >= 1]))
    extract(video, targets)
    cells = []
    for s in shots:
        path = project / s["keyframe"]
        with Image.open(path) as image:
            s["content_box_hint"] = content_hint(image)
            small = image.convert("RGB").resize((96, 96))
            palette = small.quantize(colors=5).convert("RGB").getcolors()
            s["dominant_colours"] = ["#%02X%02X%02X" % rgb for _, rgb in sorted(palette, reverse=True)]
            s["brightness"] = round(float(np.asarray(small.convert("L")).mean())/255, 4)
        cells.append([(f"{s['id']:02}   {s['start']:.3f} - {s['end']:.3f}s", path)])
    pages = sheets(project, "contact-sheet", cells, float(aspect))
    info.update(duration=round(duration, 8), frame_count=count, variable_frame_rate=vfr,
                aspect=f"{aspect.numerator}:{aspect.denominator}", detector=detector,
                shot_count=len(shots), shots=shots, contact_sheets=pages)
    write(project / "timeline.json", {"pts": [round(t, 9) for t in times], "change": motion})
    write(project / "shots.json", info)
    print(f"{w}x{h}, {info['fps_ratio']} fps, {duration:.4f}s, {count} frames, "
          f"{len(shots)} shots. Inspect {project / pages[0]}", flush=True)
    return info


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("video", type=Path)
    p.add_argument("--detector", choices=["adaptive", "content"], default="adaptive")
    p.add_argument("--threshold", type=float)
    p.add_argument("--cuts", type=Path, help="JSON list of reviewed interior cut frame indices")
    p.add_argument("--frames", type=int, nargs="+", help="Export extra frames only, starting at 0")
    a = p.parse_args()
    if a.frames:
        extract(a.video, {i: [a.video.parent / "detail" / f"{a.video.stem}-{i:07}.png"]
                          for i in a.frames})
    else:
        measure(a.video, a.detector, a.threshold, read(a.cuts) if a.cuts else None)


if __name__ == "__main__":
    cli(main)
