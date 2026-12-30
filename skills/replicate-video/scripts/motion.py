"""Turn frame changes into time-labelled pose sheets for a visual editor."""
from bisect import bisect_left, bisect_right
from collections import defaultdict
from itertools import accumulate
from pathlib import Path
from tempfile import TemporaryDirectory

from common import probe, read
from frames import extract, sheets


def poses(shot, pts, changes):
    a, b = shot["start_frame"], shot["end_frame"]
    selected = {a, b-1}
    # Include holds as well as brief motion. Exclude the cut into the shot.
    for i in range(1, 4):
        time = pts[a] + (pts[b]-pts[a])*i/4
        selected.add(bisect_right(pts, time, a, b)-1)
    movement = list(accumulate(changes[a+1:b], initial=0))
    if movement[-1] > 0:
        for i in range(1, 6):
            selected.add(a + bisect_left(movement, movement[-1]*i/6))
    return sorted(selected)


def inspect_motion(project, ids, with_edit):
    data = read(project / "shots.json")
    timeline = read(project / "timeline.json")
    pts = timeline["pts"]
    shots = {s["id"]: s for s in data["shots"]}
    if not set(ids) <= shots.keys():
        raise ValueError(f"Choose shot IDs from 1 through {len(shots)}.")
    edit = project / "final.mp4"
    if with_edit:
        info = probe(edit)
        rate = info["fps"]
        last = round(info["duration"]*rate)-1
    folder = project / "detail"
    folder.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=folder) as tmp:
        refs, edits, groups = defaultdict(list), defaultdict(list), {}
        for sid in dict.fromkeys(ids):
            cells = groups[sid] = []
            for n in poses(shots[sid], pts, timeline["change"]):
                path = Path(tmp) / f"ref-{n}.jpg"
                refs[n].append(path)
                elapsed = pts[n] - pts[shots[sid]["start_frame"]]
                cell = [(f"REF  f{n}   +{elapsed:.4f}s", path)]
                if with_edit:
                    m = min(round(pts[n]*rate), last)
                    dst = Path(tmp) / f"edit-{n}.jpg"
                    edits[m].append(dst)
                    cell.append((f"EDIT  f{m}   {m/rate:.4f}s", dst))
                cells.append(cell)
        extract(project / "source.mp4", refs)
        if with_edit:
            extract(edit, edits)
        for sid, cells in groups.items():
            prefix = "match" if with_edit else "motion"
            pages = sheets(folder, f"{prefix}-{sid:02}", cells, data["width"]/data["height"])
            for page in pages:
                print(folder / page)
