# First run

Use a writable workspace outside the skill. **S** is the installed directory containing SKILL.md, not the repository root. **P** is a project subdirectory. Resolve both to absolute paths, and replace the placeholders in each command. Keep the same working directory so the renderer cache is shared across projects. Reuse a working environment; don't modify system Python.

1. Confirm Python 3.12, FFmpeg with H.264/AAC support, and ffprobe on PATH. For build, preview or render also check Node ≥22.19 and npm. Run `ffmpeg -version`, `ffprobe -version`, `node --version`, `npm --version`. Install missing prerequisites through the host's usual package manager when permitted. See [Python](https://www.python.org/downloads/), [FFmpeg](https://ffmpeg.org/download.html) and [Node](https://nodejs.org/en/download). Restart the shell if PATH changed.
2. Create a workspace environment. On Windows run `py -3.12 -m venv .venv` and set **PY** to `.venv\Scripts\python.exe`. On macOS/Linux run `python3.12 -m venv .venv` and use `.venv/bin/python`. No activation needed. In PowerShell prefix a quoted executable path with `&`.
3. For speech and rhythm use the full list below. For a silent edit, an offline model limitation or a requested visual-only pass, install `requirements.txt` inside S instead and use `analyze ... --skip-audio` if the reference has sound. A breakdown does not need the renderer.

```text
PY -m pip install -r "S/requirements-audio.txt"
PY -m pip check
PY "S/scripts/run.py" setup
```

Setup installs pinned HyperFrames and GSAP under `.replicate-tools` in the current workspace. If choosing another path, pass the same `--tools "absolute/path"` to setup, build, preview and render. First export may provision a browser, and speech analysis downloads model weights on first use; allow space and network access for these. Use `--model "local/model/path"` for cached compatible weights. Media processing stays local. A link itself needs network access.

For a quick smoke test, copy `S/assets/template.example.json` as `P/template.json` and `S/assets/dusk.png` as `P/user-assets/dusk.png`. Run `PY "S/scripts/run.py" render "P"`. Expect a silent six-second, two-shot 960×540 MP4. No source means no comparison. Use a fresh directory for real analysis.

## Optional narration

When asked for text-to-speech, put approved lines in each shot's `spoken_line_user`. Leave intentional pauses empty. Use a stock system voice. The host needs an installed speech engine and voice (on Linux, eSpeak).

```text
PY -m pip install -r "S/requirements-voice.txt"
PY "S/scripts/narrate.py" "P" --rate 165
```

Optionally pass `--voice "installed name"`. The script writes a new WAV under `user-assets/` and selects it as `audio.voice` only after all takes fit. Keep the previous track if synthesis fails. It starts lines at shot boundaries, pads short lines and rejects overruns. Adjust the rate or shorten approved copy; never trim a spoken word. Check the actual voice and align captions to it before final export. Rerun narration after changing lines. For a supplied recording, set `audio.voice` directly instead.
