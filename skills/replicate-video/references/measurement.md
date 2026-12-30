# Measuring and correcting the edit

Use the setup placeholders S, PY and P. Analyze writes the local reference copy, metadata, timing, keyframes, optional speech/rhythm results, a draft and a report. Never run it on an existing project. Keep the original file.

- `shots.json` uses zero-based, half-open frame ranges. `timeline.json` contains one PTS in seconds per decoded frame relative to the first, plus the exclusive end. `change[i]` is the mean per-channel absolute difference from the preceding thumbnail, not a cut probability. Inspect high changes inside each shot; a subject moving is not necessarily a new shot.
- Check every `contact_sheets` page, all three views in `keyframes/` and the listed `peak_motion_frames`. Midpoint palettes are quantized from JPEGs. Sample flat interiors of extra PNGs for colour-critical areas. A `content_box_hint` suggests symmetric dark bars only. Check first/last frames and blurred margins visually. Preserve the full canvas. A frame shorter than 250 ms is flagged, not discarded.
- `transcript.json` holds estimated global word times. `beats.json` carries tempo, beats, onsets, mono RMS level in dBFS when measurable, and cut-minus-nearest-beat offsets. Positive means a late cut. No audio, skipped processing, unavailable models, and no detections have different status values. Read the status before interpreting empty arrays. Do not assume detected speech is an accurate script.
- With variable frame intervals choose `source.render_fps` explicitly, e.g. `"30000/1001"` or `"60"`, so adjacent cuts remain distinct. Boundaries round independently from absolute seconds. Output is constant rate, not a preservation of individual variable intervals. Compare using source PTS and disclose rounding. For an odd raster, prepare and disclose an even padded input before analyzing; keep the original.

## Inspect or repair

```text
PY "S/scripts/run.py" motion "P" 1 2
PY "S/scripts/run.py" motion "P" 1 2 --with-edit
```

Pass one-based shot IDs in batches. Review `detail/motion-NN.jpg` or `detail/match-NN.jpg`. The top row shows reference frames with seconds relative to the shot. The edit row gives global output time. Samples span first and last frames, time quartiles and fractions of cumulative picture change within the shot. These are cues for measuring, not object tracks. Check the actual frame pairs in `verify.json` (`worst_source_frame`, `worst_rendered_frame`) for missed changes. Speech alone can produce apparent beats; confirm the pulse before treating a tempo as musical.

```text
PY "S/scripts/measure.py" "P/source.mp4" --frames 70 71 72 73 74
PY "S/scripts/measure.py" "P/final.mp4" --frames 70 71 72 73 74
```

These save PNGs under `P/detail/` without changing measurements. Compare by time, not equal indices, if rates differ. For a transition, inspect the last stable frame, start, midpoint, last blend and first stable frame. For a motion of duration D, take poses at 0, D/4, D/2, 3D/4 and the last visible frame. Measure at the highest useful resolution. Use each frame's PTS minus the shot start for layer timing.

When the cut list is wrong, work in a **new sibling directory Q**. Ingest once from P's local copy. Try a different detector or a reviewed JSON list of interior frame indices, e.g. `[72,144,216,288]`. Exclude 0 and frame count. Use one measurement command per candidate. Keep real flashes, remove false splits on motion. Compare contact sheets. Then run transcription and plan in the chosen folder:

```text
PY "S/scripts/ingest.py" "P/source.mp4" --out "Q"
PY "S/scripts/measure.py" "Q/source.mp4" --detector content --threshold 24
PY "S/scripts/transcribe.py" "Q/source.mp4"
PY "S/scripts/run.py" plan "Q"
```

For reviewed indices in one pass use `PY "S/scripts/run.py" analyze "P/source.mp4" --out "Q" --cuts "cuts.json"` with a fresh Q. If interrupted, resume at the first missing stage in sequence. `plan` requires shots, transcript and beats and refuses to overwrite a template. Reconcile any existing edits by time. Never blindly transfer shot IDs after a changed cut list.
