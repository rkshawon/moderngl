# Explainer Shorts: rules for every AI or person who builds one

For the "Explained By Building" films in `stories/` (path traced, built in chunks). Read this before making or changing one.

**Start from `stories/speaker/`.** Copy its files; do not start from `induction-cooker` (older, has none of the fixes below).
Keep `stories/sharp_scene.py` and `stories/final_check.py` where they are: every film's `build.py` uses them.

## Never again: grain and a small shake over the whole scene

What the user saw (23 Dec 2026, fan and speaker): noise on the walls and "small shake all over the scene".

| Cause | Fix, already in the template |
|---|---|
| Each picture is drawn with only 24 light samples per pixel (to keep the render short). What the cleaner leaves behind is different in every picture, so still walls seem to tremble. | **Sharp Scene** (`sharp_scene.py`): finds the same spot in the 5 pictures before and after, averages the grain away, then sharpens a little. Things that move are left alone. |
| Saving the video too small added a faint blocky flicker on smooth walls. | `-crf 12` instead of 16. |
| HD colours were saved with the wrong colour rule, so they shifted a little. | Convert to and label as `bt709`. |
| **Why it was missed:** only single still pictures were checked. One still looks clean. The fault only exists *between* pictures. | `final_check.py` compares neighbouring pictures of the finished video and stops the build if it shimmers. |

Rules:
1. Build the final with `build.py --quality hd`. Never publish something made with `--raw` (it skips Sharp Scene).
2. The build must end with `Final check passed`. If it fails, fix the cause. Do not raise `LIMIT`, remove the check or work around it.
3. Never call a film finished from stills alone. Look at neighbouring pictures, or play it.
4. Another tool or renderer? The same rule holds: run `python stories/final_check.py film.mp4` on the finished file.
5. If shimmer comes back: compare drawn pictures (`frames/hd`), cleaned ones (`frames/hd_sharp`) and the video, in that order, to find the step that adds it. More samples per pixel also help, but cost render time in proportion.

## Text and arrows near the edge

Tall phones crop about 10% off each side of a Short. Labels, captions and arrows stay inside the middle 80%.
The build stops if a label or caption is outside. Arrows are part of the 3D scene and are **not** checked: look at them.

## Style the user wants

- Open with "What if ...". Never say or show what is being built. Every fix causes the next problem (But... So...). The last line names it.
- 3-4 small labels in a whole film, one at a time, only for what the picture cannot explain, never giving away the ending.
- No draft film. A few private stills, then 1080p; afterwards redraw only changed chunks (`--only`).
- Peak of the finished sound at or below -1 dB, loudness about -14 LUFS.
- Never upload or schedule without the user's yes.
