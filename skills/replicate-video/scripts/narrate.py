"""Create timed narration from the approved replacement lines, using an installed voice."""
import argparse
from pathlib import Path
import sys
import tempfile
import wave

from common import cli, read, run, write


def narrate(project, rate, voice):
    import pyttsx3

    path = project / "template.json"
    t = read(path)
    lines = [s.get("spoken_line_user", "").strip() for s in t["shots"]]
    if not any(lines):
        raise ValueError("Supply approved spoken_line_user text before creating narration.")
    if rate <= 0:
        raise ValueError("Use a positive speaking rate.")
    engine = pyttsx3.init()
    if voice is not None:
        voices = engine.getProperty("voices")
        match = next((v for v in voices if voice in (v.name, v.id)), None)
        if not match:
            raise ValueError("Choose an installed voice: " + ", ".join(v.name for v in voices))
        engine.setProperty("voice", match.id)
    engine.setProperty("rate", rate)
    folder = project / "user-assets"
    folder.mkdir(exist_ok=True)
    hz = 24000
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        output = Path(tmp) / "narration.wav"
        # Windows SAPI can hang on a second loop. Other drivers may only queue one file.
        takes = [Path(tmp) / f"take-{i:02}.wav" for i in range(1, len(lines)+1)]
        for text, take in zip(lines, takes):
            if text:
                engine.save_to_file(text, str(take))
                if sys.platform != "win32":
                    engine.runAndWait()
        if sys.platform == "win32":
            engine.runAndWait()
        with wave.open(str(output), "wb") as mix:
            mix.setparams((1, 2, hz, 0, "NONE", "not compressed"))
            cursor = 0
            for shot, text, take in zip(t["shots"], lines, takes):
                if round(shot["start"]*hz) != cursor:
                    raise ValueError("Reconcile the cut list before creating narration.")
                end = round(shot["end"]*hz)
                if end <= cursor:
                    raise ValueError(f"Shot {shot['id']}: expected a positive duration.")
                if text:
                    if not take.is_file():
                        raise ValueError(f"Shot {shot['id']}: system voice produced no file.")
                    pcm = take.with_suffix(".pcm")
                    run("ffmpeg", "-v", "error", "-nostdin", "-i", take, "-ar", hz, "-ac", 1,
                        "-f", "s16le", pcm)
                    data = pcm.read_bytes()
                    if not data or len(data)//2 > end-cursor:
                        raise ValueError(f"Shot {shot['id']}: voice lasts {len(data)/2/hz:.3f}s "
                                         f"for a {(end-cursor)/hz:.3f}s slot. Adjust rate or copy.")
                    mix.writeframes(data)
                    cursor += len(data)//2
                mix.writeframes(b"\x00\x00"*(end-cursor))
                cursor = end
        destination = folder / "narration.wav"
        n = 1
        while destination.exists():
            n += 1
            destination = folder / f"narration-{n}.wav"
        output.replace(destination)
    t.setdefault("audio", {})["voice"] = destination.relative_to(project).as_posix()
    write(path, t)
    print(f"Voice track: {destination}. Review pronunciation and timing before rendering.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("project", type=Path)
    p.add_argument("--rate", type=int, default=165)
    p.add_argument("--voice", help="Exact name of a locally installed system voice")
    args = p.parse_args()
    narrate(args.project.resolve(), args.rate, args.voice)


if __name__ == "__main__":
    cli(main)
