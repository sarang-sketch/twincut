"""Sequential decode: every frame keeps its presentation time, even on VFR phones."""
from pathlib import Path
import av
import numpy as np
from PIL import Image, ImageDraw, ImageFont


def frames(path):
    origin = None
    with av.open(str(Path(path).resolve())) as container:
        stream = container.streams.video[0]
        stream.thread_type = "AUTO"
        for i, frame in enumerate(container.decode(stream)):
            if frame.pts is None:
                raise ValueError(f"Missing PTS on frame {i}. Normalize video first.")
            t = frame.pts * frame.time_base
            if origin is None:
                origin = t
            yield i, float(t - origin), frame


def thumbnail(frame, width=160, height=90):
    return frame.to_ndarray(width=width, height=height, format="bgr24")


def delta(a, b):
    return float(np.abs(a.astype(np.float32) - b).mean())


def extract(video, targets):
    """Map decode indices to one or more file paths. Never seek across a cut."""
    pending = dict(targets)
    for i, _, frame in frames(video):
        if i in pending:
            image = frame.to_image()
            for path in pending.pop(i):
                path.parent.mkdir(parents=True, exist_ok=True)
                image.save(path, quality=96, subsampling=0)
            if not pending:
                return
    if pending:
        raise ValueError(f"Missing frame {min(pending)}")


def sheets(folder, name, columns, aspect, rows_per_page=5):
    """One or more labeled images per column. Keep portrait thumbnails legible."""
    width = 320 if aspect >= 1 else 216
    height = min(410, round(width / aspect))
    count = min(5 if aspect >= 1 else 6, len(columns))
    cell_h = (height + 32) * len(columns[0]) + 10
    page_size = rows_per_page * count
    pages = []
    font = ImageFont.load_default(size=14)
    for start in range(0, len(columns), page_size):
        subset = columns[start:start+page_size]
        rows = (len(subset) + count - 1) // count
        canvas = Image.new("RGB", ((width+10)*count+10, rows*cell_h+10), "#131B25")
        pen = ImageDraw.Draw(canvas)
        for i, items in enumerate(subset):
            x = 10 + (i % count) * (width + 10)
            for j, (label, image) in enumerate(items):
                y = 8 + (i // count) * cell_h + j * (height + 32)
                pen.text((x, y+6), label, fill=["#C5D9EE", "#61E3B9"][j % 2], font=font)
                im = image.copy() if isinstance(image, Image.Image) else Image.open(image)
                im.thumbnail((width, height))
                canvas.paste(im, (x+(width-im.width)//2, y+29+(height-im.height)//2))
                im.close()
        filename = f"{name}.jpg" if not start else f"{name}-{len(pages)+1:02}.jpg"
        canvas.save(folder / filename, quality=93, subsampling=0)
        pages.append(filename)
    return pages
