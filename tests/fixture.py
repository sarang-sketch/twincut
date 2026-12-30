"""Generate an independent original 15s ad and replacement artwork for manual/CI checks."""
import argparse
import math
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def art(warm):
    colors = (["#FDCC82", "#F54F32", "#B33122", "#551B26", "#271521"] if warm else
              ["#98E6D6", "#EDFFBE", "#3A93A0", "#125076", "#102440"])
    im = Image.new("RGB", (720, 900), colors[0])
    d = ImageDraw.Draw(im)
    d.ellipse((170, 114, 550, 494), fill=colors[1])
    for i, c in enumerate(colors[2:]):
        points = [(x, 410 + 120*i + 92*math.sin(x/162+i*2.5)) for x in range(720)]
        d.polygon([*points, (720, 900), (0, 900)], fill=c)
    for x, y in ((65, 120), (511, 74), (623, 349)):
        d.polygon([(x,y-16),(x+4,y-4),(x+16,y),(x+4,y+4),(x,y+16),(x-4,y+4),
                   (x-16,y),(x-4,y-4)], fill="#FFFFFF")
    return im


p = argparse.ArgumentParser()
p.add_argument("directory", type=Path)
p.add_argument("--font", default="arialbd.ttf", help="Path to a bold sans-serif font")
out = (args := p.parse_args()).directory
out.mkdir(parents=True, exist_ok=True)
art(False).save(out / "dusk.png")
poster = art(True)
poster.save(out / "dawn.png")
ink, paper, red = "#172124", "#F9F3DB", "#FA573E"
scenes = [(ink, paper, "Dawn.", "01   /   THE PRINT SERIES"),
          (paper, ink, "New light.", "02   /   LIMITED EDITION"),
          (red, ink, "On paper.", "03   /   HAND FINISHED"),
          (paper, ink, "At home.", "04   /   YOUR SPACE"),
          (ink, paper, "Find yours.", "05   /   SHOP THE SERIES")]
cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
       "-s", "960x540", "-r", "24", "-i", "-", "-an", "-c:v", "libx264",
       "-pix_fmt", "yuv420p", "-crf", "15", str(out / "reference.mp4")]
proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
for frame in range(360):
    shot, local = divmod(frame, 72)
    bg, fg, title, label = scenes[shot]
    im = Image.new("RGB", (960, 540), bg)
    d = ImageDraw.Draw(im)
    product = shot in (1, 3)
    x = 255 if product else 480
    if product:
        size = 320 + int(24 * local / 72)
        tile = poster.resize((size, round(size*1.25)))
        im.paste(tile.crop(((size-320)//2,(tile.height-400)//2,(size-320)//2+320,
                            (tile.height-400)//2+400)), (550,70))
    lift = 30 * max(0, 1-local/12)**2
    d.text((x, 265+lift), title, font=ImageFont.truetype(args.font, 81 if product else 108),
           fill=fg, anchor="mm")
    d.text((x, 375), label, font=ImageFont.truetype(args.font, 16), fill=fg, anchor="mm")
    d.rounded_rectangle((x-25, 150, x+25, 158), 4, fill=red if shot!=2 else paper)
    proc.stdin.write(im.tobytes())
proc.stdin.close()
if proc.wait():
    raise SystemExit("Fixture encode failed")
