# Rebuild the examples

Copy a whole example into a separate writable project. Ask the agent to render it with `--compare-video`. To try a variation, edit a headline under `user_text` or replace a file in `user-assets/`. Keep originals for comparison.

| Example | What to look for | Evidence |
|---|---|---|
| [Portrait](portrait/template.json) | Circle scaling, title rise and a colour reversal at 1.5 s | [Motion](portrait/compare.mp4) · [Stills](portrait/compare.jpg) · [Checks](portrait/verify.json) |
| [Print](print/template.json) | The blue artwork fits the same cropped window as the orange original, with a 7.5% push | [Motion](print/compare.mp4) · [Poses](print/detail/match-02.jpg) · [Checks](print/verify.json) |
| [Clips](clips/template.json) | Two illustrated takes with timed captions; omit the replacement movies in your copy to try the missing-take briefs | [Motion](clips/compare.mp4) · [Stills](clips/compare.jpg) · [Checks](clips/verify.json) |

These are silent, original test compositions. Each includes independent reference media, an editable reconstruction, replacement assets where applicable, the rendered movie and measurements. The review videos put the reference above the edit for landscape or to its left for portrait. Stills always put the reference above the edit.
