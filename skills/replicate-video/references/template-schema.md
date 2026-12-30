# Editable template v1

Start with the draft from `analyze` or the [two-shot example](../assets/template.example.json). Use UTF-8 JSON, finite numbers and project-relative file names. `template.json` is the editable source. `report` regenerates VIDEO.md and updates mode. Generated HTML is disposable.

## Timeline and source

- Root: `version: 1`, `name`, `mode`, `source`, `style`, `audio`, `shots`. A is all CODE, B includes SWAP, C includes FILMED; any unfinished shot means review.
- Keep the measured `source.width`, `height`, `fps_ratio` (string like `"24"` or `"30000/1001"`), `duration` in seconds, and `variable_frame_rate`. See [measurement](measurement.md) for `render_fps`. Leave diagnostic fields intact. Template-only variants can have their own even dimensions and rate.
- Shots have sequential 1-based `id`, absolute `start` inclusive, `end` exclusive, `duration` equal to their difference. Start at zero, finish exactly at source duration, no holes or overlaps. Preserve measured `start_frame` and exclusive `end_frame`. The compiler checks seconds against shots.json. A requested retime belongs in a new variant without the old measurements.
- Each shot: `type` from [shot vocabulary](shot-types.md), `class` CODE/SWAP/FILMED, `background: {"type":"solid","colour":"#102440"}`, `elements: []`, `subject_box` object or null, `camera: {"move":"static"}` or a description of actual movement, `transition_to_next: {"type":"cut","duration":0}`, `spoken_line_original`, `spoken_line_user`, `caption_words: []` and `notes`. Camera, original words, type, reference and notes describe the scene; they do not drive animation, render words or synthesize speech.

## Layers, from back to front

Paint the base, then subject_box, then elements in array order, then captions. Coordinates `x_pct,y_pct` are the **centre** of a layer in percent of the canvas. `w_pct,h_pct` are its width and height as percent of the corresponding canvas axis. Given bounds (L,T,R,B) in a W×H frame, centre = (50(L+R)/W, 50(T+B)/H), size = (100(R-L)/W, 100(B-T)/H). `border_radius_px` and CSS `shadow` are optional. `at,until` are local seconds from the shot start, default zero to shot end.

- `kind:"text"`: `user_text`, `size_pct` of frame height, `colour`, `weight`, `align` left/center/right, optional `line_height` as a multiplier, `tracking_px`, `font_family` and `bg`. Use explicit line breaks and box widths. Auto-fit can shrink the text; inspect readability. `original_text` is an optional observation only. Set `style.font_family` as the default or `style.font_asset` to a supplied TTF/OTF/WOFF/WOFF2 file.
- `kind:"shape"`: rectangle with `colour` and optional CSS `border`. Use a large corner radius for an ellipse. Stack primitives or load original transparent artwork for complex graphics.
- `kind:"media"`: `user_asset` under `user-assets/` or `clips/`, PNG/JPEG/WebP/AVIF or MP4/WebM/MOV/M4V. Use `fit:"cover"` or `"contain"`. `focus_x_pct,focus_y_pct` set the crop alignment, default 50/50. `media_start` is source-clip trim in seconds. Clip audio is muted. `motion` animates the content inside its fixed mask: `from_scale,to_scale`, `from_x,to_x,from_y,to_y` (pixels), `easing`.
- `subject_box` uses media fields without `kind`. SWAP requires a supplied asset. FILMED defaults to full canvas and `clips/shot-01.mp4` etc.; describe the subject, action and lighting for [missing takes](prompt-pack.md).

## Movement and sound

`animation_in` and `animation_out` take `type`, `duration` in seconds, optional `distance_px` and `easing`. Use `fade`, `rise`, `fade-up`, `fade-down`, `slide-left`, `slide-right`, `scale-in`, `scale-out`, `blur-in`, `bounce-in`, `line-mask-reveal` or `none`. Each is a pose to enter from or exit toward. Transition types `cut`, `hard-cut` and `match-cut` are instantaneous. `fade` and `wipe-left` remove the outgoing scene over the last `duration` seconds to the black stage. For an overlapping dissolve use a second layer within the window.

For bespoke motion, supply `keyframes` sorted by seconds from **layer** start. `x,y` are pixel offsets from its base, `xPercent,yPercent` are percentages of the layer's own size, `scale` is a multiplier and `rotation` uses degrees. `ease` applies on the way to a pose. Use separate layers if a preset would animate the same property.

```json
[{"at":0,"y":36,"opacity":0},{"at":0.28,"y":-4,"opacity":1,"ease":"ease-out"},{"at":0.4,"y":0,"ease":"ease-in-out"}]
```

`audio.voice` and `audio.music` are null or local replacement files starting at zero; align them first. `bpm` and `beats` are reference observations. `caption_words` contains `{"word":"Ready","start":0.2,"end":0.75}` in **shot-local** seconds; use a short phrase for held captions. `style.caption_style` uses text layer fields. Split captions crossing a cut. For multiword highlighting use a persistent text layer plus timed, positioned word layers. Avoid overlapping words in the same box.
