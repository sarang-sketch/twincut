# BUILD.md — Open Replicate (FINAL)
## They made it a waitlist. We made it a skill.

> **AGENT: READ THIS WHOLE FILE BEFORE WRITING ANY CODE.**
> **THIS IS A SKILL. NOT A WEBSITE. NOT AN APP. NOT A SERVER. NOT A UI.**
> Do not build landing page, login, database, payments, dashboard, or hosting.
> Build only: `skills/replicate-video/SKILL.md` + `scripts/` + `references/` + `README.md`.
> A starter skill is already in this package. Improve it, test it, make it perfect. Do not throw it away and start from zero.

---

## 1. GOAL

Open-source skill that replicates any reference video as exactly as possible, with user's own photo/content/script.

Anyone installs in one command, in any agent:
```bash
npx skills add <username>/open-replicate --skill replicate-video
```
Works in: Claude Code, Codex, Cursor, OpenCode, Gemini CLI, Antigravity, Copilot — any agent that reads SKILL.md, runs commands, views images.

Then user says:
> Replicate this video: https://www.instagram.com/reel/XXXX/
> Use my photo: ./me.jpg
> My script: "One phone plays. Every phone becomes a speaker."

Agent must do ALL work itself and deliver:
- `final.mp4` — exact replica, user's content, same shots/timing/layout/animation/rhythm
- `template.json` — reusable template, change text/photo and re-render
- `VIDEO.md` — shot-by-shot breakdown
- `compare.jpg` — original vs replica, same timestamps, proof

Tagline everywhere (README, repo description, launch): **"They made it a waitlist. We made it a skill."**

## 2. WHAT "EXACTLY SAME" MEANS

| Mode | Type | Exactness | Method |
|---|---|---|---|
| A CODE | Launch film, motion graphics, kinetic type, UI demo, ad | Near frame-for-frame | Rebuild shots as HTML, render HyperFrames |
| B SWAP | Talking head, product, UGC + captions | Same framing/timing/captions/motion, user photo swapped in exact subject box | HTML/template + user asset |
| C FILMED | Dance, travel, real action | Same shot list/timing/camera/dialogue | Prompt pack for Veo/Seedance/Flow + stitch exact timing |

Default REMIX: same structure, user's content. Never reuse original logo/face/music/voice/copyrighted text.
1:1 copy only if user's own video / they have rights.
Success v1: 15-30s motion ad, compare.jpg looks same at first glance except text/photo changed.

## 3. YAML — SKILL.md FRONTMATTER (exact, do not break)

Skill discovery depends on YAML at top of SKILL.md. Folder name must match `name`.

```yaml
---
name: replicate-video
description: Replicate any reference video exactly as an editable template and rebuild it with the user's own script, photo, product and branding. Use when user gives an Instagram, YouTube, TikTok or X link, or a video file, and asks to remake, clone, replicate, copy, or make their version of it. Also use for breakdown-only requests.
license: MIT
compatibility: Needs Python 3.10+, ffmpeg, Node 22+ for HyperFrames render. Vision-capable agent required.
metadata:
  author: open-replicate
  version: "1.0.0"
  tagline: "They made it a waitlist. We made it a skill."
---
```

Rules: `name` kebab-case, matches folder `replicate-video`. `description` = what + when to use, this triggers skill, keep trigger words: replicate, remake, clone, copy, reference video, Instagram link.
Also keep `skill.yaml` manifest in skill folder mirroring this, for agents/tools that read manifest. SKILL.md frontmatter is source of truth.

## 4. REPO STRUCTURE (exact)

```text
open-replicate/
├── BUILD.md                  # this file, for builder agent only, users ignore
├── README.md                 # tagline + install + demo compare.jpg
├── LICENSE                   # MIT
├── requirements.txt
├── examples/                 # 3 real templates with compare.jpg before launch
└── skills/replicate-video/
    ├── SKILL.md              # YAML frontmatter + complete agent instructions
    ├── skill.yaml            # manifest mirror
    ├── scripts/
    │   ├── ingest.py         # link/file -> source.mp4 (yt-dlp)
    │   ├── measure.py        # cuts/keyframes/contact-sheet/colours (PySceneDetect)
    │   ├── transcribe.py     # words+timestamps+beats (faster-whisper, librosa)
    │   ├── verify.py         # compare.jpg + per-shot score
    │   └── stitch.py         # Mode C stitch clips exact timing
    ├── references/
    │   ├── template-schema.md
    │   ├── shot-types.md
    │   ├── hyperframes.md
    │   └── prompt-pack.md
    └── assets/template.example.json
```

## 5. PIPELINE AGENT MUST FOLLOW (in SKILL.md, step by step)

0. Intake: link/file, script/product, photo/logo, colours, voice, aspect. Ask only missing.
1. Ingest: `python scripts/ingest.py "<url-or-file>" --out projects/<slug>` -> source.mp4. Login wall -> ask user for file, stop retrying.
2. Measure: `python scripts/measure.py projects/<slug>/source.mp4` -> shots.json, keyframes first/mid/last per shot, contact-sheet.jpg, dominant colours, fps/size/duration. Measure, never guess.
3. Transcribe: `python scripts/transcribe.py ...` -> transcript.json word timestamps, beats.json BPM/beats. Cuts on beats must stay on beats.
4. Look: agent views contact-sheet, then every keyframe full size. Per shot record: type, class CODE/SWAP/FILMED, background hex, every text exact words/x%/y%/size%/weight/colour/align, subject_box x/y/w/h%/radius/motion, animation in/out type/direction/duration/easing, camera move, transition, spoken line, caption style. Write template.json + VIDEO.md. Classify Mode A/B/C, tell user honestly.
5. Rewrite script onto same beats/shots. Hook shot 1, CTA last shot, words per shot +-20%. Too long -> shorten line, never stretch shot.
6. Build: Mode A/B one HTML per shot for HyperFrames, absolute % positioning, exact hex/box/animation, user photo object-fit cover in exact subject box, crop never stretch, closest Google Font noted. Mode C prompt-pack per shot.
7. Render: `npx hyperframes render --output projects/<slug>/final.mp4`, exact fps/resolution/aspect. User voice/TTS/user music/silent, never original music/voice in remix. Captions same style/position/word timing if original had them.
8. Verify loop: `python scripts/verify.py source.mp4 final.mp4` -> compare.jpg + score. Agent LOOKS at compare.jpg, lists mismatches plain words, fixes worst shots, re-renders, max 3 loops. Honest final score.
9. Deliver final.mp4 + compare.jpg + template.json + VIDEO.md. Tell user template reuse: edit text/photo, re-render, no re-analysis.

## 6. template.json SCHEMA

Per shot required: id,start,end,duration,type,class,background,elements[],subject_box,camera,transition_to_next,spoken_line_original,spoken_line_user,caption_words[].
Positions % of frame, text size % of frame height, colours exact hex.
Shot types: kinetic-type, headline-card, photo-hero, product-hero, ui-demo, screen-recording, talking-head, caption-only, logo-reveal, chart, list-build, before-after, split-screen, full-bleed-video, testimonial, cta-end-card.
Animations: fade, fade-up, fade-down, slide-left, slide-right, scale-in, scale-out, blur-in, typewriter, word-by-word, line-mask-reveal, draw-on, count-up, slow-zoom-in, slow-zoom-out, pan-left, pan-right, parallax, bounce-in, whip-pan, match-cut, hard-cut.
Full example: skills/replicate-video/assets/template.example.json + references/template-schema.md. Expand example to 2 full shots (kinetic-type + photo-hero) if starter is minimal.

## 7. RESEARCH — USE THESE, DO NOT REINVENT

- OpenFilm video-remake https://github.com/openfilm/video-remake — frame-for-frame or structure/rhythm/look, side-by-side compare, never reuse footage/music/voice.
- rea-video https://github.com/JuneYaooo/rea-video Apache-2.0 — shot-by-shot filmed/AI/coded, layered VIDEO.md.
- HyperFrames https://github.com/heygen-com/hyperframes Apache-2.0 — HTML/CSS/JS -> deterministic MP4, Node 22.19+, ffmpeg, `npx skills add heygen-com/hyperframes`. Use this NOT Remotion (license).
- PySceneDetect `pip install scenedetect[opencv]` — Adaptive/ContentDetector, keyframes.
- yt-dlp — Instagram/YouTube/TikTok/X download, ffmpeg merge, graceful login-wall failure.
- faster-whisper — local, word_timestamps=True, pin compatible versions, test clean install.
Credit all in README with links/licenses. Do not copy code unless license allows + attribution.

Differentiation / why people love it: any agent one command, photo-swap first-class, verify self-fix loop, shareable template.json, Instagram-reel-first.

## 8. BUILD PHASES — ONE AT A TIME, PROOF EACH, STOP AND WAIT

Phase 1 Measure: structure, SKILL.md YAML, ingest.py, measure.py, requirements. Test Instagram link AND local mp4 -> shots.json+keyframes+contact-sheet, shot count correct. STOP show proof.
Phase 2 Understand: transcribe.py, template/VIDEO.md generation. Test 15s ad, every text/timing correct, mode correct. STOP.
Phase 3 Rebuild/Render: HTML shots + HyperFrames. Test new script+user photo -> final.mp4 same duration +-0.2s/aspect, photo right box, no overflow. STOP show final+compare.
Phase 4 Verify: verify.py compare+score, fix loop. Test deliberately broken shot flagged worst, fixed loop 2, score improves. STOP.
Phase 5 Polish/Launch-ready: Mode C prompt pack+stitch, captions, 3 examples, README demo compare.jpg, clean install test in 2 agents. Acceptance: `npx skills add <username>/open-replicate --skill replicate-video` works from scratch.

Never build all phases in one go. Never say done without running test and showing proof files.

## 9. EDGE CASES

Login wall/private -> ask file. No speech -> on-screen text+beats. Blurred bars 9:16 -> replicate content box. Flash cuts <0.25s keep if on beat. User photo wrong aspect/low-res -> smart crop, warn <720p, never stretch. Text overflow -> shrink then shorten, tell user. Unknown font -> closest Google Font, note it. Copyrighted music -> do not copy, keep beats. >3min -> warn, offer 60s. No vision agent -> stop, deliver measurement only, say vision needed. Impersonation -> refuse, user photo must be self/permission.

## 10. README MUST HAVE

Title Open Replicate. Tagline: "They made it a waitlist. We made it a skill."
Install one command. Use example link+photo+script. Demo compare.jpg at top (real, not placeholder, before launch). How it works pipeline. Exactness modes table. Outputs table. FAQ. Roadmap. Credits. Legal: remix own content, rights user responsibility, no impersonation, no paywall/DRM bypass. MIT.

## 11. FIRST MESSAGE TO BUILDER AGENT (copy-paste)

Read BUILD.md fully. Unzip starter skill, improve it, do not start from zero.
Skill only, no website/app/server/UI. Tagline: "They made it a waitlist. We made it a skill."
Build Phase 1 only, test real link + local file, show shots.json/keyframes/contact-sheet proof. Stop and wait approval.
Small readable code, simple English comments, Windows/Mac/Linux, zero hosting cost, works any agent.
Quality bar: user gives only link+photo+script, gets exact replica + template + compare proof, agent self-fixes.
