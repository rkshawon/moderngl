# Low-Poly Twist Shorts ("If That Doesn't Work")

Reference & reusable prompt for 9:16 vertical (~12–15 s) realistic low-poly survival/outdoor comedy Shorts. Source scripts & shared rig live in `examples/twist-shorts/` (copied from `stories/` without `.mp3`/`.mp4` binaries).

## Formula (Keep Consistent Across Every Episode)
1. **Length & format:** `9:16` vertical (`1080×1920`), `30 fps`, **`12–15 s`**, offline Kokoro voice.
2. **Script pattern (~28–38 words):**
   - **Hook question (0–2.5 s):** Everyday outdoor problem (`"Tent stake won't go into rocky ground?"`).
   - **Real 3-step tip + fail (2.5–9 s):** Real useful method → clearly fails → frustrated open-palm shrug.
   - **Delayed absurd twist (final ~3 s):** *"If that doesn't work, just..."* → **hard cut ~0.45 s BEFORE the punchline noun** revealing an absurd oversized solution (rocket booster, anvil, laser cannon, twin jet engines, mega bug zapper, wrecking ball) that fires/hits right on the word!
3. **Art style:** Smooth high-mid-poly realistic 3D outdoorsman (`examples/twist-shorts/_shared/rig.py` + `base.glsl`), **zero cartoon outlines**, faceted/sculpted nature props, warm golden-hour/dawn/dusk/alpine lighting.
4. **Files per episode:** `scene.py`, `script.txt`, `story.md`, `words.json` (plus optional custom `.glsl` shader; `voice.mp3` generated locally with Kokoro).

## Existing Episodes (Do Not Duplicate)
| Folder | Topic | Punchline ("If that doesn't work...") |
| :--- | :--- | :--- |
| `examples/twist-shorts/fishing-grip/` | Slippery fish grip (`12.8 s`) | *"...just shoot the fish."* (cartoon slapstick) |
| `examples/twist-shorts/campfire-twist/` | Bamboo fire-saw (`12.1 s`) | *"...just use a rocket booster."* |
| `examples/twist-shorts/canoe-jet-twist/` | Canoe stuck on mud bank | *"...just strap on twin jet engines."* |
| `examples/twist-shorts/coconut-twist/` | Opening a coconut | *"...just drop a giant anvil."* |
| `examples/twist-shorts/log-laser-twist/` | Splitting a knotty log | *"...just use a laser cannon."* |
| `examples/twist-shorts/mosquito-twist/` | Camp mosquitoes | *"...just use a mega bug zapper."* |
| `examples/twist-shorts/tent-stake-twist/` | Tent stake in rocky ground | *"...just use a wrecking ball."* |

## Copy-Paste Prompt to Make New Episodes on Another Device
```text
Create a NEW 9:16 Low-Poly Twist Short ("If That Doesn't Work" series) inside this repo.

Read first:
1. AGENTS.md
2. docs/twist-shorts.md
3. examples/twist-shorts/_shared/rig.py and base.glsl
4. Two reference episodes in examples/twist-shorts/ (e.g. campfire-twist/ and coconut-twist/)

Rules:
- Copy examples/twist-shorts/_shared/ into stories/_shared/ if it isn't there yet, and put the new episode in stories/<new-short-name>/.
- Pick a NEW everyday outdoor/DIY/camping problem (not any of the 7 existing episodes listed in docs/twist-shorts.md).
- Write a 12-15 s script following the exact formula: Hook question -> Real 3-step tip -> Fails with shrug -> "If that doesn't work, just [absurd oversized twist]."
- Hard cut ~0.45 s before the punchline word to reveal the twist prop, and trigger the impact/explosion/SFX right on that word.
- Use the shared realistic low-poly rig (no cartoon outlines) and generate offline Kokoro voice first so every beat follows words.json.
- Show me the script + 3-beat shot list and STOP for my "yes" before building or rendering.
- Never edit engine/ or .env, and never upload/schedule without my "yes".
```

## Channel Notes
- Built for **`If That Doesn't Work`** (`@IfThatDoesntWork`).
- `fishing-grip` (fish grip) and `campfire-twist` (campfire rocket) are already scheduled on YouTube; keep future twist Shorts punchy (~12–15 s) with crisp immediate hooks so viewers stay past the first 2 seconds in the Shorts feed.
