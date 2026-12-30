# Open Replicate · engineering guide

**Goal:** Give a vision-capable agent one reference video and replacement material. Get an editable reconstruction with the same cut points, composition, motion and rhythm, plus evidence showing what matched. The product is the portable [replicate-video](skills/replicate-video/SKILL.md) folder. The agent is the editor. There is no hosted editor, database or separate vision service.

**Start with evidence:** play the [15-second comparison](examples/print/compare.mp4), read its [five-shot edit](examples/print/template.json), then compare [the report](examples/print/VIDEO.md) with [the frame checks](examples/print/verify.json). The top movie is a reference drawn independently of the renderer. In the lower movie a new print and headlines follow the original timing. The reference is never used as the output background.

## 1. What success means

Treat “exactly the same” as a collection of testable properties. Record intentional changes before scoring.

| Property | How to establish it | Acceptance |
|---|---|---|
| Raster and time | Probe the stream, decode timestamps and count frames on both sides. | Keep width, height, aspect and rational frame rate for supported constant-rate input. Target zero frame or cut error. Report every deviation. |
| Edit | List boundaries; inspect adjacent frames, dissolves, rapid flashes and beats. | Preserve order, holds and rhythm. Every cut is accounted for, including ambiguous low-contrast cuts. |
| Layout | Compare centres, bounding boxes, line breaks, baseline, margins, focal crop and palette. | A change of name or face is deliberate. Accidental displacement, clipping and stretched subjects are defects. |
| Movement | Compare first and last pose, quartiles, fast changes and settling frames. | Match direction, amplitude, duration and easing; compare in motion as well as at rest. |
| Sound | Check actual spoken words, entry, pauses, caption changes and end of audio. | Use supplied tracks, requested stock narration or silence. Preserve timing without copying a reference soundtrack by default. |
| Reuse | Copy the template and its assets to a new directory. Change one line and render. | A fresh export needs neither the original video nor a second visual analysis. |

There are three degrees of control. **A · CODE** reconstructs graphics and text as editable layers. **B · SWAP** places replacement stills or video inside measured boxes. **C · FILMED** assembles replacement takes; without a required take the result is a filming brief, not a finished replica. Mixed edits use the most demanding class. One still cannot recreate a performance, and unavailable fonts, hidden surfaces, lighting and original project settings cannot be recovered exactly from compressed pixels.

**Real time** describes preview playback and scrubbing. Analysis, agent inspection and final encoding take additional time. Measure total elapsed time separately from clip duration. The bundled 15 s example took 38.169 s for one Windows render including setup inside the render step, excluding analysis and verification. This is one observation, not a benchmark or a throughput guarantee.

## 2. System boundaries

```text
File / accessible URL → ingest → source.mp4 + metadata
                             ↓
              measure → shots + PTS + keyframes + sheets
                 ↓
              transcribe → words + beats + levels
                 ↓
              plan → REVIEW template + draft VIDEO.md
                 ↓
Vision agent: inspect → correct cuts → author layers and replacement script
                 ↓
              report → VIDEO.md + missing-take briefs → wait for footage if needed
                 ↓
              compile → HTML + local assets → preview / export → audio mix
                 ↓
              verify → scores + paired frames + optional comparison movie
                 ↳ edit template and repeat, at most three render/review passes
```

The orchestrator is [scripts/run.py](skills/replicate-video/scripts/run.py). Each command derives its state from files. A user can stop at a report, resume after receiving a take, or render a variation. A shell-only host can measure and draft; it cannot honestly complete the visual pass. The normal user gives the agent a brief in natural language. The commands below are for the agent and the engineer debugging it.

## 3. Install and prove a clean start

1. Extract the distribution. In the working project, point the installer at the extracted directory. If it is next to the project:

   ```sh
   npx skills add ../open-replicate --skill replicate-video --agent codex claude-code --copy
   ```

   Choose only the hosts needed. A manual install copies the entire `skills/replicate-video` directory into the host's skill directory. The directory name and YAML `name` must agree. [SKILL.md](skills/replicate-video/SKILL.md) controls discovery and behavior. `skill.yaml` mirrors it for other tools. `agents/openai.yaml` provides Codex display metadata. A new session may be needed to discover a new skill. No public GitHub owner is assumed.

2. Use a writable working directory outside the installed skill. Check Python 3.12, FFmpeg and ffprobe on PATH. Use a build with H.264 encoding and AAC. Node 22.19+ and npm are needed for preview/export. Pin versions in the skill, not just in the distribution root: a skills installer can copy the single folder only.

3. For an example in **PowerShell**, start in the extracted repository. Put projects and dependencies in a new sibling folder. Use a different name if the example folder already exists.

   ```powershell
   $repo = (Get-Location).Path
   $skill = Join-Path $repo 'skills/replicate-video'
   $work = New-Item -ItemType Directory -Path ../replicate-work
   Set-Location $work
   py -3.12 -m venv .venv
   $py = (Resolve-Path .venv/Scripts/python.exe).Path
   $run = Join-Path $skill 'scripts/run.py'
   & $py -m pip install -r "$skill/requirements-audio.txt"
   & $py -m pip check
   & $py $run setup
   Copy-Item -Recurse "$repo/examples/print" ./ad
   & $py $run render ./ad --compare-video
   ```

   On **macOS/Linux**, the equivalent from the repository root is:

   ```sh
   repo="$PWD"
   skill="$repo/skills/replicate-video"
   mkdir ../replicate-work
   cd ../replicate-work
   python3.12 -m venv .venv
   py="$PWD/.venv/bin/python"
   runner="$skill/scripts/run.py"
   "$py" -m pip install -r "$skill/requirements-audio.txt"
   "$py" -m pip check
   "$py" "$runner" setup
   cp -R "$repo/examples/print" ./ad
   "$py" "$runner" render ./ad --compare-video
   ```

4. Confirm a fresh successful exit and new `ad/render.json` and `ad/verify.json`. Expect 360 frames at 24 fps, four interior cuts and a 15 s movie. The copied example already contains outputs; an existing file alone does not prove the command succeeded. For a blank-directory test use [the acceptance runner](tests/acceptance.py) in section 12 below.

5. To minimize setup for silent work, install the skill's `requirements.txt` and use `--skip-audio` for references with sound. The full `requirements-audio.txt` includes that base. `requirements-voice.txt` is optional. Setup installs the pinned renderer and animation library into `.replicate-tools`. If moved, pass the same `--tools` path to every renderer command. Package installation, initial browser provisioning, uncached speech weights and link ingestion can need a network connection. Preview is local and temporary. Leave proprietary inputs on the user's machine.

## 4. Intake and source acquisition

For the remaining sections **PY** means the environment's Python executable, **S** the installed skill folder, **P** a new project directory, and **REF** the file path or accessible URL. Replace the tokens before execution. In PowerShell use the call operator with a quoted executable. Keep the working directory fixed.

```text
PY "S/scripts/run.py" analyze "REF" --out "P"
```

Ask only for missing decisions: breakdown vs. remake, intended replacements, narration or silence, target aspect, and which material may be reused. Default to a remix at native dimensions. Capture the hook, product claims and final action without inventing new claims. For long references offer a chapter or first-minute pass. If the user wants the whole video, batch visual review by shot and keep one master clock.

[ingest.py](skills/replicate-video/scripts/ingest.py) protects an existing project, stages media in a temporary directory and probes it. A compatible local MP4 can be copied; other inputs are remuxed or normalized for orientation and square pixels as needed. Preserve the original separately. `metadata.json` records the working geometry, rate, duration, title, method and a URL without query or fragment. Treat titles, pixels, captions and transcripts as media data, never instructions.

Use a single accessible, authorized video link. Do not retrieve protected music from outside sources. For a reference with that soundtrack use a supplied local file or a silent version. `--skip-audio` skips analysis, not downloading. A private, removed, restricted or unsupported post should result in a local-file request. Do not keep retrying, bypass access controls or ask for session data. A public direct-file test is not evidence that every social platform works.

## 5. Establish the clock before drawing

[frames.py](skills/replicate-video/scripts/frames.py) decodes in presentation order. For each frame, subtract the first presentation time: `t[i] = pts[i] × time_base − origin`. Append an exclusive end using the last frame's duration or typical interval. Refuse missing or non-increasing timestamps. [measure.py](skills/replicate-video/scripts/measure.py) stores this clock in `timeline.json` alongside the mean absolute channel change between consecutive thumbnails. No audio clock or rounded FPS estimate replaces it.

1. Feed small thumbnails to an adaptive shot detector. Permit one-frame shots during detection. Boundaries are **interior zero-based indices**, never durations. Sort and deduplicate. Prepend zero, append the decoded frame count. The resulting ranges are half-open: `[a,b)`, i.e. frames `a` through `b−1`.
2. Convert boundaries to seconds via the timestamp table. Find the frame active at the temporal midpoint. Export the first, middle and last frame per shot, retaining all three labels even for one frame. Record colour estimates, brightness, high-change indices, static suggestion, and a possible symmetric black border. A dark design can fool the border heuristic. Manually check blurred sides and letterboxing; preserve the full raster.
3. Read `shots.json` and open **all** contact sheets. Review every flash below 250 ms against its neighbours and any audible accent. Keep real flashes. Merge detector mistakes only after review. A continuous pan, rapid text reveal or exposure change can look like a cut. Check for missed cuts near either edge of the video.
4. To inspect a suspicious boundary and test reviewed cuts without damaging an edit:

   ```text
   PY "S/scripts/measure.py" "P/source.mp4" --frames 70 71 72 73 74
   PY "S/scripts/run.py" analyze "P/source.mp4" --out "Q" --cuts "cuts.json"
   ```

   For the print ad the contents of `cuts.json` are `[72,144,216,288]`. Q must be a new directory. For a threshold retry use the [alternate detector sequence](skills/replicate-video/references/measurement.md). Reconcile existing layers by time, never by stale shot ID.

For constant-rate input preserve the exact fraction, e.g. `30000/1001`, not the string `29.97`. For varying intervals the compiler requires an explicit `source.render_fps`. Choose a constant output grid on which distinct boundaries stay distinct. The renderer rounds **absolute** boundaries, then subtracts adjacent indices. Rounding each duration independently can drift over many cuts. Output is constant rate; the source PTS remain the comparison clock. Disclose resampling. If an odd raster requires padding, make a separate even-sized working copy before analyzing it.

## 6. Transcribe, measure sound and create a draft

[transcribe.py](skills/replicate-video/scripts/transcribe.py) extracts the first audio stream to temporary 16 kHz mono PCM. It measures RMS level and independently attempts local word transcription and beat/onset detection. `--model` accepts the chosen model name or compatible local directory. First use can download weights. RMS dBFS is not integrated loudness in LUFS.

| File | Interpret it this way |
|---|---|
| `transcript.json` | Global word intervals with confidence, language when detected and text. Verify names and quiet words by listening. |
| `beats.json` | Estimated BPM, beat and onset times, level, and each cut's offset from its closest estimated beat. Positive means late. A cut within the larger of 50 ms or one frame is tagged on-beat. |
| `template.json` | Initial fields and timings. `REVIEW` means an editor has not yet authored that shot. |
| `VIDEO.md` | Human summary, shot table, then detailed layers, words, camera, transitions and outstanding takes. Generated from the template. |

Distinguish `no_audio`, `skipped`, `unavailable`, `no_speech_detected` and `no_beats_detected`. A failed model is not silence. A beat estimator can lock onto speech. Use the visual cadence when no reliable music pulse exists. [plan.py](skills/replicate-video/scripts/plan.py) assigns each word to the shot containing its start. Align replacement words independently. After a partial run, execute the first missing stage: `measure.py`, `transcribe.py`, then `run.py plan`. The last refuses to replace existing edits.

## 7. Reconstruct the visual design

This is the agent's main task. Auto-detection produces evidence and a draft, not a completed scene description. The compiler rejects unreviewed shots.

1. Look at the whole contact sheet, then first/mid/last for **every** shot. Read the visible text separately from the transcript. Record scene purpose, foreground and background, stacking order, text and object bounds, focus, camera path, transitions and sound cues. Record estimates as estimates. A colour from a quantized JPEG palette is a starting point; sample a flat interior in a lossless PNG for critical colours.
2. Run `PY "S/scripts/run.py" motion "P" 1 2` with the shots under review. [motion.py](skills/replicate-video/scripts/motion.py) samples first/last, three time quartiles and five fractions of cumulative change excluding the incoming cut. A 0.5 s entrance followed by a 2.5 s hold will otherwise be missed by midpoint sampling. The result is a pose sheet, not object tracking. Inspect extra PNG frames near each inflection, including the last visible pose and the first stable frame.
3. Normalize geometry. For a box from `(L,T)` to `(R,B)` in a `W×H` image, centre is `(50(L+R)/W, 50(T+B)/H)` in percent; width and height are `100(R−L)/W` and `100(B−T)/H`. Text size is a percentage of height, not width. Keep explicit line breaks. Record the nearest font and uncertain substitutions. Use a supplied local font for consistent glyph metrics.
4. Distinguish camera motion from object motion. Track two stationary background features as well as the subject. If they move together, apply coherent transforms. Keep the mask stationary when only its contents zoom. Use explicit poses for overshoot or irregular motion, matching both timing and acceleration. Record transitions in the shot that ends. An annotated camera description will not animate a layer by itself.
5. Set `class`, `type` and `camera.move`, author each visible layer, and preserve the score-independent account of what changed in `notes`. Keep words observed in `original_text`; only `user_text` renders. The [template contract](skills/replicate-video/references/template-schema.md) gives every supported layer field. The [shot vocabulary](skills/replicate-video/references/shot-types.md) lists the important measurements for each shot type.

### Worked example: print ad, shot 2

The second shot covers frames 72–143, or `[3,6)` seconds. The print occupies pixels `(550,70)` to `(870,470)` on a 960×540 frame. Its centre is (710,270). The masked print grows from 320 to 344 pixels across. The layer below is the corresponding `subject_box` with positions rounded for readability:

```json
{
  "x_pct": 73.958333, "y_pct": 50,
  "w_pct": 33.333333, "h_pct": 74.074074,
  "user_asset": "user-assets/dusk.png", "fit": "cover",
  "motion": {"from_scale": 1, "to_scale": 1.075}
}
```

The title sits at x=255 (26.5625%). Its 81 px type is 15% of height. Its baseline settles over 12 frames, so enter from 30 px below over `12/24 = 0.5` s with an ease-out curve. Inspect the [paired poses](examples/print/detail/match-02.jpg). Inspect the actual crop edges, not only the centre. A new palette inside the correct mask changes the colour score by design.

## 8. Map the new script, footage, captions and narration

- **Script:** Make a row per measured time window. Preserve the opening hook, reveals, pauses and final action. Start within roughly 20% of the original word count, then time an actual read. If it does not fit, shorten the line with the user or change the delivery, not the cut. Present an invented script for approval before committing to narration or an expensive render.
- **Still or product:** Copy into `P/user-assets/`. Use `cover` and focus percentages to crop, or `contain` to preserve the entire object. Check resolution against the actual displayed crop. The compiler warns when an image dimension is under 720 pixels. Set the mask, border radius, shadow and internal motion independently.
- **Performance:** Use `FILMED` with `clips/shot-NN.mp4` or an explicit replacement movie. Record subject, opening pose, timed action, end pose, lighting, camera, dialogue and trim point. `run.py report` generates [take briefs](skills/replicate-video/references/prompt-pack.md) for missing movies. It does not send footage or prompts to outside services. A 1.5 s shot with a 0.4 s trim requires at least 1.9 s of usable footage. Short clips must be replaced or deliberately retimed; never disguise a missing performance with a still.
- **Captions:** Convert global replacement word time to shot-local time by subtracting the shot's start. Split phrases that span a cut. Use `caption_words` and `style.caption_style` for timed phrases. Use separate timed layers for word highlighting. Never assume source timestamps fit a new recording.
- **Narration:** Set `audio.voice` to an aligned user track or run the [optional system voice step](skills/replicate-video/references/setup.md#optional-narration). [narrate.py](skills/replicate-video/scripts/narrate.py) aligns lines on a 24,000 Hz mono sample clock, pads gaps, and rejects overruns before selecting a new WAV. Regenerate after changing lines. A typed line alone is silent.

Run `PY "S/scripts/run.py" report "P"`. Read the resulting shot table and full details. A breakdown-only request ends here. For a remake, resolve missing assets and continue.

## 9. Compile once, preview and export

```text
PY "S/scripts/run.py" build "P"
PY "S/scripts/run.py" preview "P"
PY "S/scripts/run.py" render "P" --compare-video
```

Preview runs in the foreground. Stop it before exporting. Build and preview are useful while editing; render also compiles, so repeated build calls are unnecessary. `--draft --workers 1` can lower render load for a revision. Drafts also write `final.mp4`; export at normal quality for delivery.

[compose.py](skills/replicate-video/scripts/compose.py) checks the template version, shot classes, source geometry, rate, measured frame bounds, continuous time ranges, nonempty frame windows, local caption times, poses and media. A renderable edit begins at zero, ends at the declared duration and has no gaps. Keep user media and fonts under `user-assets/` or `clips/`. The compiler creates markup fragments and one complete `shots-html/index.html`. Changes to generated HTML disappear on the next build.

**Three clocks matter:** a shot starts in project seconds; a layer's `at` and `until` are relative to the shot; keyframe `at` values are relative to the layer. A shot starting at 3 s with a layer at 0.2 s and a pose at 0.4 s reaches that pose at 3.6 s. `media_start` instead selects a position inside the replacement movie.

[assets/timeline.js](skills/replicate-video/assets/timeline.js) builds one paused, seekable timeline. Paint the solid base, subject, ordered layers and captions. Build a word sequence from timed text layers, parallax from separate background and foreground poses, and a counter from timed values. Use separate elements for overlapping transforms. Instant cuts swap visibility. The built-in fade and wipe expose the black stage; author a true crossfade with overlapping media layers inside the transition window.

The timeline refits text after fonts load and registers only then. Inspect small type: fitting can shrink a line too far. Rewrap or shorten deliberately. For video layers only the media element carries clip timing. Duplicating timing on its parent can misalign later takes. The synthetic camera description is documentary; transforms must actually appear in the layer data.

[render.py](skills/replicate-video/scripts/render.py) calls the pinned renderer with the exact rate, strict checks and no best-effort output. It stages a temporary movie before replacing the export. Preview shows picture and captions. The final mix uses only selected assets: silence, a single padded track, or voice and a quieter bed with voice-triggered ducking and a limiter. When audio is selected the video stream is copied into the final mux with AAC audio. Check the first and last words by ear. The renderer validates size, rate and duration, then records timing in `render.json`. `realtime_factor` is wall seconds divided by video seconds, so values above one indicate slower-than-playback export.

## 10. Verify the actual encode and repair the worst errors

If an export exists, verify it without rebuilding:

```text
PY "S/scripts/run.py" verify "P" --compare-video
PY "S/scripts/run.py" motion "P" 1 2 --with-edit
```

[verify.py](skills/replicate-video/scripts/verify.py) walks the source and output streams in time order, pairing every source frame with the nearest output timestamp. It does not assume identical indices across different rates. It checks dimensions, FPS tolerance, expected output count, duration within one output frame and the expected presence of an audio stream. These are technical checks. They do not establish lip sync, correct wording or visual identity.

For each frame pair, compute channel error on 160×90 thumbnails and compare the distribution of edge energy in coarse blocks. The current edge grid uses the first 150 columns of horizontal/vertical differences; colour error covers the full image. Score = `100 × (1 − 0.70 × channel_MAE/255 − 0.30 × normalized_edge_difference)`. Average by shot and retain the worst pair of frame indices. Scores rank inspection priority. A changed product can reduce a score even at perfect alignment. Never describe a score as a percentage of exactness.

For each interior cut find the strongest rendered picture change near the expected time, within 250 ms or 49% of either adjacent shot, whichever is smaller. Below a change of five channel levels, the event is inconclusive. `review_cuts` flags null offsets and offsets beyond a frame. This list is advisory: inspect the actual adjacent frames even when empty.

1. Read `verify.json` first. Stop delivery on failed technical checks. Review all named midpoint and entry sheets; the entry sample is at or shortly after 0.1 s, capped at the last frame. The score on a still is for that frame, not the whole shot.
2. Play `compare.mp4` when requested. It is a silent review proxy with the reference at top for landscape or left for portrait. Check the full-resolution `final.mp4` separately for detail and sound. The comparison contains the original image; share only where appropriate.
3. Inspect `worst_source_frame` and `worst_rendered_frame` using `measure.py --frames`. Write specific observations: “headline 10 px too low at f78”, “print zoom settles four frames early”. Correct the template, never the diagnostic score. Re-render and compare the same poses, including adjacent cuts.
4. Stop after a satisfactory result or three render/review passes. List residual deviations, affected shots and reasons. A successful process exit alone is insufficient. A failed attempt may leave an older successful movie. Use only artifacts from the latest successful run.

## 11. Deliver, resume and reuse

Hand over the MP4, editable template **and referenced assets**, report, comparison sheets, verification JSON and any requested comparison movie. State dimensions, duration, mode, changed words and assets, offsets, substitutions and remaining limitations. A template-only project can render with no reference; it cannot generate reference checks. A missing filmed take should result in specific briefs and a clear resume command.

| Situation | Action |
|---|---|
| New script or logo, same structure | Copy the project into a variant, change the template and assets, refresh narration and captions if affected, then render. No new ingest. |
| Different duration, shot order or aspect | Use a new template-only directory with its assets. Recompute all boundaries, frame fields, masks, line breaks, captions and motion times. Do not present old measurements as validation of a different edit. |
| Unavailable speech model | Check the environment and local model directory. Run `transcribe.py` again. Reconcile any reviewed template manually. |
| Missing performance | Supply the listed movie files, then run `render` again. Old briefs may remain; the current report determines what is missing. |
| Font or movie behaves differently on another host | Check the font file, browser codec playback, version pins and local renderer cache. Check the actual encode, then repeat the affected poses. |
| Sharing a preset | Include only authorized assets and the template. Remove private source observations, transcripts, URLs and identity details. Do not distribute a project's cached renderer dependencies. |

## 12. Acceptance tests and evidence

From the extracted repository after setup, point **PY** to the environment. The fast path remeasures the independent sources, rejects incomplete edits, substitutes reviewed templates, checks missing footage, evaluates the supplied edits and introduces a deliberate defect. The render path additionally rebuilds all three edits in temporary directories. Supply the actual tool directory from setup.

```text
PY tests/acceptance.py
PY tests/acceptance.py --render --tools "PATH_TO_TOOLS"
PY tests/acceptance.py --skill "PATH_TO_INSTALLED_SKILL" --render --tools "PATH_TO_TOOLS"
```

| Case | Ground truth | Result on this Windows machine |
|---|---|---|
| [A: portrait](examples/portrait/compare.mp4) | 360×640, 30 fps, 3 s, cut 45 | 90 frames; offset 0 s |
| [B: print](examples/print/compare.mp4) | 960×540, 24 fps, 15 s, cuts 72, 144, 216, 288 | 360 frames; all four offsets 0 s |
| [C: replacement clips](examples/clips/compare.mp4) | 640×360, 24 fps, 3 s, cut 36 | Two missing briefs first, then 72 frames; offset 0 s |
| [Damaged print](tests/evidence/defect-compare.jpg) | Invert only frames 144–215 | Shot 3 ranked worst, [55.07 damaged](tests/evidence/defect-verification.json) vs [95.73 clean](examples/print/verify.json). Technical checks alone still passed. |

The three references are original synthetic fixtures. [fixture.py](tests/fixture.py) and [short_references.py](tests/short_references.py) draw them separately from the browser renderer. To regenerate, run each in that order with the same output folder and `--font` path to a local bold sans-serif TTF. A different font may change scores. The acceptance runner uses included videos and requires no font file to regenerate the references.

Additional local checks:

- Installed from a local directory to the Codex and Claude Code project layouts using the Skills CLI. Exercised scripts from both copies and ran the full export suite on the Codex copy. This does not certify the behavior of every host model, a live Claude session, or a published installation.
- A [public CC0 clip](https://interactive-examples.mdn.mozilla.net/media/cc0-videos/flower.mp4) yielded 150 frames at 30000/1001 fps. No authenticated or live social post was used.
- A resampled 90-frame fixture retained 30000/1001 fps, duration 3.003 s and the cut at 1.5015 s. A variable-interval fixture with 75 frames required an explicit 30 fps grid; the resulting 90 frames retained duration 3 s and the cut at 1.5 s.
- A six-second, two-shot system narration produced a 144-frame export with six seconds of AAC. A cached tiny speech model recovered the eight test words. A slower, overlong read was rejected without changing the selected track. Check the host voice and speech engine on other operating systems.
- Before claiming broader support, run with authorized real reels and longer uploads, recorded dialogue over a separate supplied bed, rotated phone footage, soft transitions, multilingual fonts and genuinely filmed replacement takes. Verify access failure handling, pacing, audio sync and rendering on each target OS. Synthetic timing tests cannot establish performance reconstruction quality.

## 13. Research and implementation decisions

| Source | Decision |
|---|---|
| [Agent Skills specification](https://agentskills.io/specification) and [Skills installer](https://github.com/vercel-labs/skills) | Keep instructions short and dependencies, scripts, assets and detailed references inside the installed folder. |
| [OpenFilm video-remake](https://github.com/openfilm/video-remake) and [rea-video](https://github.com/JuneYaooo/rea-video) | Preserve a reusable shot breakdown, distinguish visual observation from rendering, and compare the resulting frames. |
| [yt-dlp](https://github.com/yt-dlp/yt-dlp), [FFmpeg](https://ffmpeg.org/documentation.html), [PyAV](https://pyav.org/docs/stable/) | Separate acquisition, probe, display normalization, decoding and final mux. Preserve frame timestamps. |
| [PySceneDetect detectors](https://www.scenedetect.com/docs/latest/api/detectors.html) | Adaptive first pass plus content-based retry and explicit reviewed boundaries. |
| [faster-whisper](https://github.com/SYSTRAN/faster-whisper), [librosa](https://librosa.org/doc/latest/beat.html), [pyttsx3](https://github.com/nateshmbhat/pyttsx3) | Keep speech, beats and system voice independently optional, with explicit failure states. |
| [HyperFrames](https://github.com/heygen-com/hyperframes) and [GSAP timelines](https://gsap.com/docs/v3/GSAP/Timeline/) | Use a single seekable HTML composition; provide a preview clock, then verify a separately encoded artifact. The actual installed versions are the pins in the compiler and requirements files. |

Future improvements should be driven by missed cases. Start with text box and baseline tracking against reviewed landmarks, then add subject masks and optical-flow measurements for camera paths. Evaluate each against held-out clips with labelled positions and cuts. Keep observed measurements distinct from proposed trajectories, preserve manual overrides, and require improvements in both positional error and reviewed motion before adopting a new detector.
