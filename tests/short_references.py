"""Independent, silent timing targets for portrait graphics and replacement clips."""
import argparse
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps


def encode(path, size, rate, pictures):
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", size, "-r", str(rate), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p",
           "-crf", "15", str(path)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for picture in pictures:
            proc.stdin.write(picture.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise SystemExit(f"Could not write {path}")


def portrait(font):
    for n in range(90):
        i, f = divmod(n, 45)
        a, b = ("#102440", "#98E6D6")[::(1 if i == 0 else -1)]
        frame = Image.new("RGB", (360, 640), a)
        draw = ImageDraw.Draw(frame)
        r = 61.2 * (1 - 0.6 * (1-f/45)**2)
        draw.ellipse((180-r, 237-r, 180+r, 237+r), fill=b)
        remaining = max(0, 1 - f/10.5)**2
        text = Image.new("RGB", frame.size, a)
        ImageDraw.Draw(text).text((180, 362+38.4*remaining), ("Daybreak.", "Moonrise.")[i],
                                  anchor="mm", fill=b, font=ImageFont.truetype(font, 44))
        patch = Image.blend(frame, text, 1-remaining)
        frame.paste(patch.crop((0, 316, 360, 480)), (0, 316))
        yield frame


def takes(root, font):
    # Separate, mirrored compositions with original caption text. No renderer dependency.
    for n in range(72):
        i, f = divmod(n, 36)
        with Image.open(root/("dawn.png", "dusk.png")[i]) as source:
            artwork = ImageOps.mirror(source.convert("RGB"))
        if i:
            frame = artwork.resize((800, 1000)).crop((80, 100, 720, 460))
        else:
            scale = 1 + f*.002
            frame = artwork.resize((round(640*scale), round(360*scale)))
            x, y = (frame.width-640)//2, (frame.height-360)//2
            frame = frame.crop((x, y, x+640, y+360))
        if .1 <= f/24 < 1.45:
            draw = ImageDraw.Draw(frame)
            draw.rectangle((0, 296, 639, 322), fill="#111111")
            draw.text((320, 308), ("Morning", "Evening")[i], anchor="mm", fill="#FFFFFF",
                      font=ImageFont.truetype(font, 18))
        yield frame


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Folder produced by fixture.py")
    parser.add_argument("--font", default="arialbd.ttf")
    args = parser.parse_args()
    encode(args.directory/"vertical.mp4", "360x640", 30, portrait(args.font))
    encode(args.directory/"takes.mp4", "640x360", 24, takes(args.directory, args.font))
