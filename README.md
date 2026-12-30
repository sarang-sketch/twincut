# TwinCut

**They made it a waitlist. We made it a skill.**

TwinCut is an open-source agent skill that copies a reference video with your own material. Send your agent an Instagram Reel, YouTube video, YouTube Short, Instagram video, TikTok or X link (or a local file). The agent measures the edit, asks for your photo, product, script or voice, rebuilds every shot, renders the MP4 and checks it against the reference.

![Print ad: original above, new artwork and headlines below](demo.gif)

[Watch the TwinCut launch video](launch.mp4)

<video controls width="960" poster="launch-poster.png" src="launch.mp4">
  <a href="launch.mp4">Watch the TwinCut launch video</a>
</video>

[Watch the synchronized comparison](examples/print/compare.mp4) · [Inspect all five shots](examples/print/compare.jpg) · [Play the edit](examples/print/final.mp4) · [Engineering guide](implementation.md)

## Copy this into Claude, Codex, Cursor or any agent

Give your agent this prompt. Replace the parts in `< >`.

```text
Install and use the open-source skill at https://github.com/sarang-sketch/twincut
Read and follow skills/replicate-video/SKILL.md.

Copy this reference video using my material:
Reference: <paste an Instagram Reel, Instagram video, YouTube, YouTube Shorts, TikTok or X link, or a local file path>
My material: <paths or attachments for my photo, product image, video clips, logo or screenshots>
My script/text: "<my headline, captions or voiceover, or leave blank to adapt>"
My voice/music: <"use my voice file", "make it silent", or "use this music track">

If I have not sent some material, download and measure the reference first, show me the contact sheet and shot list, then ask me for the missing inputs. Keep the original timing, framing and animation. Deliver final.mp4, template.json, VIDEO.md and the comparison files.
```

The agent can install the skill itself from the repo link. You can also install it before the chat:

```sh
npx skills add sarang-sketch/twincut --skill replicate-video
```

Or clone the repo and copy `skills/replicate-video/` into your agent's skills directory:

```sh
git clone https://github.com/sarang-sketch/twincut.git
cp -r twincut/skills/replicate-video ~/.claude/skills/
```

Use the folder for your host (`.claude/skills/`, `.codex/skills/`, `.cursor/skills/`, `.agents/skills/` or the host's global skills folder). Start a new session if needed. Use an agent that can read files, run local commands and view images. The agent follows [first-run setup](skills/replicate-video/references/setup.md) to prepare Python 3.12, FFmpeg, ffprobe and, for export, Node 22.19+ with npm. First use may download dependencies or model files.

## What happens in the chat

1. You send a reference link or file. The agent downloads a public link or reads your local file, then measures cuts, frame timing, colours, motion, speech and beats.
2. The agent shows you the contact sheet and shot list. If you did not send your material yet, it asks for your photo, product image, video clips, logo, script, captions and voice or music choice. It asks once and waits for your answer.
3. The agent reviews each shot, writes the replacement text and layers, and keeps the measured timing, framing, crop, animation and transitions.
4. If a shot needs new live action, it writes a filming or AI prompt brief. Supply the replacement clip yourself; the skill does not upload your files or call paid services.
5. The agent renders `final.mp4`, compares every source frame with the closest output frame, fixes the worst differences and shows you the result.

You can also ask for a breakdown only. The agent then stops after `VIDEO.md` and the keyframes.

## Supported references

| Reference | How it works |
|---|---|
| Instagram Reel, Instagram video or short | Public link through `yt-dlp`; a login wall needs a local file |
| YouTube video or YouTube Short | Public link through `yt-dlp`; age or region locks need a local file |
| TikTok or X video | Public link through `yt-dlp` when the platform allows it |
| Local video | MP4, MOV, WebM, M4V or anything FFmpeg can decode |
| Photo or product | PNG, JPEG, WebP, AVIF, or a clip for a moving subject |

A login wall, private post or blocked URL gives a clear error. Supply the downloaded video file instead. The agent never bypasses access controls.

## Match modes

| Mode | What can be matched | Working example |
|---|---|---|
| A · Code | Editable typography, shapes, graphics and timed layers | [Vertical title animation](examples/portrait/compare.mp4) |
| B · Swap | Framing, mask, motion and timing with new artwork or footage | [15-second print ad](examples/print/compare.mp4) |
| C · Filmed | Edit and captions using replacement takes; a missing take gets a filming brief | [Two illustrated replacement clips](examples/clips/compare.mp4) |

[All examples and templates](examples/README.md) · [Known defect caught by verification](tests/evidence/defect-compare.jpg)

## Files you get

| File | Purpose |
|---|---|
| `final.mp4` | Finished edit when the required material is available |
| `template.json` and its assets | Reusable layers, timing, captions and replacement files |
| `VIDEO.md` | Shot-by-shot decisions, original speech and notes |
| `compare.jpg` and `compare-entry.jpg` | Reference above edit at matched midpoints and shot entrances |
| `verify.json` | Technical checks, offsets and per-shot diagnostics |
| `compare.mp4` | Optional silent motion comparison, with reference on top or on the left |

## Reuse the edit

Edit `user_text` in `template.json`, replace a file in `user-assets/` or `clips/`, and render again. No new analysis is needed. Only the template and its referenced inputs are required for a new export. Keep the reference and measurements for the next comparison.

## FAQ

**Is it pixel-identical?** The skill targets the reference's timing, framing, edit, typography and movement. New text, footage, fonts and tracking decisions change pixels. A score helps find differences; it cannot certify a perfect copy. Filmed action needs corresponding footage.

**Can it really ask me for my inputs?** Yes. If you send only a link, the agent measures the video first, shows the shots and then asks for your material in plain language. You never need to edit JSON or run the scripts yourself.

**Which links work?** Any public link that `yt-dlp` supports, including Instagram Reels and videos, YouTube videos and Shorts, TikTok and X. If a platform requires sign-in, send the local video file.

**Is it real time?** The local preview supports playback and scrubbing. Analysis and export are separate. The final audio mix is made during export.

**Which agents and costs?** The skill works in agents that can read files, run local commands and view images, such as Claude Code, Codex, Cursor, OpenCode, Gemini CLI, Antigravity and Copilot. Processing runs locally with no hosting cost. Your agent, optional services and computing resources may have costs.

## Develop and test

```sh
git clone https://github.com/sarang-sketch/twincut.git
cd twincut
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt   # Windows
.venv/bin/python -m pip install -r requirements.txt       # macOS / Linux
.venv/Scripts/python tests/acceptance.py --render          # Windows
.venv/bin/python tests/acceptance.py --render              # macOS / Linux
```

The skill lives in [`skills/replicate-video/`](skills/replicate-video/). It contains `SKILL.md`, `skill.yaml`, scripts and reference guides. The examples in [`examples/`](examples/README.md) include their reference video, template, replacement assets, rendered output and verification report.

## Credits and terms

Design references: [OpenFilm video-remake](https://github.com/openfilm/video-remake) (MIT) and [rea-video](https://github.com/JuneYaooo/rea-video) (Apache-2.0). Rendering uses [HyperFrames](https://github.com/heygen-com/hyperframes) (Apache-2.0), [GSAP](https://gsap.com/standard-license/) (Standard License) and [FFmpeg](https://ffmpeg.org/legal.html) (build-dependent LGPL/GPL). Analysis uses [PySceneDetect](https://github.com/Breakthrough/PySceneDetect) (BSD-3-Clause), [yt-dlp](https://github.com/yt-dlp/yt-dlp) (Unlicense for the main project), [faster-whisper](https://github.com/SYSTRAN/faster-whisper) (MIT) and [librosa](https://github.com/librosa/librosa) (ISC). Optional local narration uses [pyttsx3](https://github.com/nateshmbhat/pyttsx3) (MPL-2.0).

Use material you have permission to use. Do not impersonate people or bypass access controls. Use a supplied file or silent version for references with protected music. Comparison files contain reference images. TwinCut is [MIT licensed](LICENSE); third-party tools, fonts, models and media retain their own terms.

## Roadmap

The next priorities are measuring text baselines and subject motion, testing real camera footage across platforms, and making reviewed aspect-ratio variants easier to produce. See [the implementation and acceptance criteria](implementation.md).
