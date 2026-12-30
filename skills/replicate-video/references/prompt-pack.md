# Replacement takes

When a performance or camera move needs new footage, set class FILMED. Fill `subject_description` from the user's approved material, `action` with starting pose, timed action and end pose, `camera` with framing, movement, direction and speed, `lighting` and `spoken_line_user`. Describe framing and motion locally. Use a supplied replacement still as the visual guide for generation, not someone else's identity.

Run `PY "S/scripts/run.py" report "P"`. For each missing take, hand off the specific brief in `P/prompt-pack/shot-NN.md`. It gives framing, action, duration, negative constraints, filename and suggested wording for Veo, Seedance or Flow. Recording is equally valid. This skill does not upload material or operate those services. Review the briefs; if they need changes edit the template and regenerate.

Place replacement movies at `P/clips/shot-NN.mp4` or use `subject_box.user_asset`. Check the action begins at `media_start` and lasts through the entire shot. A longer clip is trimmed; a shorter one must be replaced or deliberately retimed first. Put dialogue in the separately aligned voice file. Run `PY "S/scripts/run.py" render "P"` to assemble all clips, overlays and captions and verify. Only current missing-file messages count; earlier briefs can remain after a take arrives.
