# Instructions for any AI agent working in this folder

- **Explainer Shorts** (path traced films in `stories/`, such as `speaker` and `electric-fan`): read `docs/explainer-shorts.md` first and follow it. Start new ones from `stories/speaker/`.
- **Long what-if stories** (widescreen cartoon chapters, such as `stories/jump-anywhere`, built with the shared tools in `stories/kit`): read `docs/what-if-stories.md` first and follow it. Start each chapter with `stories/new_chapter.py`. A chapter is finished only when `check_film.py` prints `ALL CHECKS PASSED`.
- **Cartoon Shorts with the engine** (`python -m engine ...`): follow `.agents/skills/animation-engine/SKILL.md`.
- **Low-Poly Twist Shorts** (9:16, ~12–15 s, e.g. `stories/fishing-grip`, `stories/campfire-twist`): follow `.agents/skills/animation-engine/SKILL.md` and `engine/SCENE_API.md`.
- **New device setup & full video-type reference map:** read `docs/new-device-setup.md` (plus `docs/start-prompt.md` for starting a new long story, `docs/workflow.md`, and `prompts/`).
- **Every finished video, whichever tool made it:** look at neighbouring pictures, not only single stills. Grain that changes from picture to picture makes the whole scene tremble and cannot be seen in a still.
- An explainer Short is finished only when `python stories/final_check.py <film.mp4>` passes. Never loosen or skip the check to make it pass.
- `stories/` is ignored by git, so searches that respect `.gitignore` do not show it. List the folder directly. Nothing in it can be undone: copy a finished film or chapter to a new folder, never edit it.
- Several AIs may work here. Work on one film or chapter at a time, never on one another AI is building, and never run two renders at once. Do not change `engine/` or `stories/kit/` for one film.
- Show the story or shot list and wait for the user's yes before building. Show the finished film and wait again before starting the next.
- Never print or commit `.env`. Never upload or publish without the user's yes.
