"""Write separate, explicit results for speech, beats and cut alignment."""
import argparse
import tempfile
from pathlib import Path

from common import cli, probe, read, run, write


def analyze_audio(video, model="small", skip=False):
    project = video.parent
    state = "skipped" if skip else "no_audio"
    speech = dict(status=state, text="", words=[])
    rhythm = dict(status=state, bpm=None, beats=[], onsets=[], cuts=[])
    if not skip and probe(video)["has_audio"]:
        with tempfile.TemporaryDirectory(dir=project) as tmp:
            wav = Path(tmp) / "audio.wav"
            run("ffmpeg", "-nostdin", "-v", "error", "-i", video, "-map", "0:a:0", "-ac", "1",
                "-ar", "16000", "-vn", wav)
            import math
            import wave
            import numpy as np
            total, count = 0., 0
            with wave.open(str(wav), "rb") as stream:
                while chunk := stream.readframes(16000):
                    pcm = np.frombuffer(chunk, dtype="<i2").astype(np.float64) / 32768
                    total += float(pcm @ pcm)
                    count += len(pcm)
            rhythm["mono_rms_dbfs"] = round(10*math.log10(total/count), 2) if total else None
            try:
                from faster_whisper import WhisperModel
                encoder = WhisperModel(model, device="cpu", compute_type="int8")
                segments, info = encoder.transcribe(str(wav), word_timestamps=True, vad_filter=True)
                text, words = [], []
                for segment in segments:
                    text.append(segment.text)
                    for w in segment.words or ():
                        words.append(dict(word=w.word.strip(), start=round(w.start, 4),
                                          end=round(w.end, 4), confidence=round(w.probability, 3)))
                speech.update(status="ok" if words else "no_speech_detected",
                              language=info.language, text="".join(text).strip(), words=words)
            except Exception as e:
                speech.update(status="unavailable", reason=type(e).__name__)
                print("Speech unavailable. Check requirements-audio.txt and model cache.", flush=True)
            try:
                import librosa
                y, rate = librosa.load(wav, sr=None, mono=True)
                tempo, beats = librosa.beat.beat_track(y=y, sr=rate, units="time")
                onsets = librosa.onset.onset_detect(y=y, sr=rate, units="time")
                rhythm.update(status="ok" if len(beats) else "no_beats_detected",
                              bpm=round(float(np.asarray(tempo).item()), 2) if len(beats) else None,
                              beats=[round(float(b), 4) for b in beats],
                              onsets=[round(float(t), 4) for t in onsets])
            except Exception as e:
                rhythm.update(status="unavailable", reason=type(e).__name__)
                print("Beat analysis unavailable. Check requirements-audio.txt.", flush=True)
    if (project / "shots.json").is_file() and rhythm["beats"]:
        data = read(project / "shots.json")
        for s in data["shots"][1:]:
            at = s["start"]
            beat = min(rhythm["beats"], key=lambda b: abs(at-b))
            rhythm["cuts"].append(dict(id=s["id"], nearest=beat, offset=round(at-beat, 4),
                                       on_beat=abs(at-beat) <= max(.05, 1/data["fps"])))
    write(project / "transcript.json", speech)
    write(project / "beats.json", rhythm)
    print(f"Speech: {speech['status']} ({len(speech['words'])} words); rhythm: {rhythm['status']}",
          flush=True)
    return speech, rhythm


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("video", type=Path)
    p.add_argument("--model", default="small")
    a = p.parse_args()
    analyze_audio(a.video, a.model)


if __name__ == "__main__":
    cli(main)
