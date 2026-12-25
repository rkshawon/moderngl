# New Device Setup & Video Format Index

Quick reference for **Claude Code**, **Gemini (Antigravity)**, and any other AI working in `moderngl`.

## 1. Required Tools
- **Git** (`winget install Git.Git`)
- **Python 3.10+** — tested `3.12.10` (`winget install Python.Python.3.12`, tick *Add to PATH*)
- **FFmpeg** (`winget install Gyan.FFmpeg.Essentials`)
- **GPU with OpenGL 3.3+** (latest driver)
- **AI tool:** Claude Code (auto-reads `CLAUDE.md` → `AGENTS.md`) and/or Gemini / Antigravity (auto-reads `GEMINI.md` → `AGENTS.md`)

## 2. One-Time Setup
```powershell
git clone https://github.com/rkshawon/moderngl.git
cd moderngl

# Windows (macOS/Linux: bash install.sh)
powershell -ExecutionPolicy Bypass -File install.ps1

# Free offline voice + template deps (no API key)
.venv\Scripts\python.exe -m pip install -r requirements-local-voice.txt pyyaml soundfile

# Verify Python, GPU/OpenGL, FFmpeg, voice
.venv\Scripts\python.exe -m engine doctor
```
- **Offline Kokoro v1.0 voice files** go in `models/kokoro/` (`kokoro-v1.0.onnx` + `voices-v1.0.bin` from [kokoro-onnx releases](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.1)). Whisper `small.en` downloads to `models/whisper/` on first use.
- **Git-ignored folders** (copy manually from your main PC if you want existing templates): `stories/` (`new_chapter.py`, `sharp_scene.py`, `final_check.py`, `kit/`, `speaker/`, `space-100-years/`, `jump-anywhere/`), `models/kokoro/`. Never commit `.env`.
- Optional `.env` keys (see `.env.example`): `ENGINE_OUT=<output folder>`, `ELEVENLABS_API_KEY=<optional>`.

## 3. What Videos This Folder Can Make (Reference Map)

| Video Type | Format | Read First | Working Examples |
| :--- | :--- | :--- | :--- |
| **Long What-If Stories** (8–10 min, 10–13 chapters) | 16:9 widescreen, cartoon engine | `docs/what-if-stories.md`, `docs/start-prompt.md` | `stories/space-100-years/`, `stories/jump-anywhere/`, `stories/double-every-hour/` *(git-ignored)* |
| **Explainer Shorts** (*Explained By Building*) | 9:16 vertical, path-traced, chunked | `docs/explainer-shorts.md` | `stories/speaker/` (template), `stories/electric-fan/` *(git-ignored)* |
| **Cartoon Shorts** (engine stories) | 9:16 or 16:9, toon engine | `.agents/skills/animation-engine/SKILL.md`, `engine/SCENE_API.md` | `examples/avalanche/`, `examples/quick-test/`, `examples/character-swap/` |
| **Low-Poly Twist Shorts** (*If That Doesn't Work*) | 9:16 vertical (~12–15 s), realistic low-poly + comedy twist | `.agents/skills/animation-engine/SKILL.md`, `engine/SCENE_API.md` | `stories/fishing-grip/`, `stories/campfire-twist/`, `stories/coconut-twist/` *(git-ignored)* |

## 4. Core Rules & Docs
- **Rules & checks:** `AGENTS.md` (read automatically by `CLAUDE.md` and `GEMINI.md`)
- **Workflow & API:** `docs/workflow.md`, `docs/custom-characters.md`, `docs/troubleshooting.md`, `engine/SCENE_API.md`
- **Built-in agent guides:** `prompts/` (`direction.md`, `generation.md`, `review.md`, `storytelling.md`, `voice.md`)
- **Always:** show script/shot list and wait for `"yes"` before rendering; one render at a time; check neighbouring frames for flicker; never edit `engine/` for one video; never print/commit `.env`; never upload without `"yes"`.
