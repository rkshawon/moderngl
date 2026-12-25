"""Free, local voice: Kokoro text-to-speech and Whisper word times. No account, no API, no quota.

Kokoro (Apache 2.0 model, MIT runtime) speaks the script and reports when each phoneme is spoken, which gives the word
times directly. Whisper (MIT) is only needed to time a recording of your own voice.

`match` copies the timing and tone of an existing take (a folder with voice.mp3 + words.json of the same script):
every phrase between pauses starts and ends where it does in the reference, and a gentle EQ moves the voice's
long-term spectrum toward the reference's. A scene built on the reference's word times then fits the new voice.
"""

import json
import os
import subprocess
from pathlib import Path

import numpy as np

from . import _store, _validate

ROOT = Path(__file__).resolve().parents[2]
MODELS = Path(os.environ.get("ENGINE_MODELS") or ROOT / "models")
KOKORO = ("kokoro-v1.0.onnx", "voices-v1.0.bin")
RELEASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/"
DEFAULT_VOICE = "am_liam:0.8,am_fenrir:0.2"
SR = 24000
PUNCT = set("\"'“”‘’.,!?;:—–-…()[] ")
SENTENCE_PAUSE, CLAUSE_PAUSE = 0.5, 0.16  # measured on Liam's ElevenLabs takes
PHRASE_GAP = 0.3  # a pause this long in the reference, or a sentence end, starts a new locked phrase


def _ffmpeg():
    from ..audio import ffmpeg

    return ffmpeg()


def _pcm(path):
    raw = subprocess.check_output([_ffmpeg(), "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"])
    return np.frombuffer(raw, np.float32).copy()


def _filter(audio, chain):
    return np.frombuffer(
        subprocess.run(
            [_ffmpeg(), "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-af", chain, "-f", "f32le", "-"],
            input=audio.astype(np.float32).tobytes(),
            capture_output=True,
            check=True,
        ).stdout,
        np.float32,
    ).copy()


def _kokoro():
    from kokoro_onnx import Kokoro

    folder = MODELS / "kokoro"
    missing = [f for f in KOKORO if not (folder / f).exists()]
    if missing:
        raise FileNotFoundError(f"Put {', '.join(missing)} in {folder} (download from {RELEASE})")
    return Kokoro(str(folder / KOKORO[0]), str(folder / KOKORO[1]))


def _style(k, spec):
    """'am_liam' or a blend such as 'am_liam:0.8,am_fenrir:0.2'. Returns (voice, language)."""
    parts = [p.strip().split(":") for p in spec.split(",") if p.strip()]
    names = k.get_voices()
    for p in parts:
        if p[0] not in names:
            raise ValueError(f"Unknown Kokoro voice {p[0]!r}. English voices: {' '.join(v for v in names if v[0] in 'ab')}")
    lang = "en-gb" if parts[0][0].startswith("b") else "en-us"
    if len(parts) == 1:
        return parts[0][0], lang
    weights = np.array([float(p[1]) if len(p) > 1 else 1.0 for p in parts])
    weights = weights / weights.sum()
    return sum(w * k.get_voice_style(p[0]) for w, p in zip(weights, parts)), lang


def _say(k, text, voice, lang, speed):
    """Speak text; return trimmed audio and one (start, end) per whitespace token, or None where they don't line up."""
    audio, _, timings = k.create_timed(
        text, voice=voice, speed=float(speed), lang=lang, sentence_pause=SENTENCE_PAUSE, clause_pause=CLAUSE_PAUSE
    )
    words, cur, seq, heads = [], None, [], []
    for t in timings:
        if t.phoneme == " ":
            cur = None
        elif t.phoneme not in PUNCT:
            if cur is None:
                cur = [t.start, t.end]
                words.append(cur)
                heads.append(len(seq))
            cur[1] = t.end
            seq.append((t.start, t.end))
    tokens = text.split()
    if seq and len(words) != len(tokens):
        words = _unmerge(k, tokens, lang, seq, heads)
    loud = np.flatnonzero(np.abs(audio) > np.abs(audio).max() * 0.01)
    a = max(int(loud[0]) - int(0.02 * SR), 0)
    b = min(int(loud[-1]) + int(0.04 * SR), len(audio))
    audio = audio[a:b]
    spans = None
    if len(words) == len(tokens):
        spans = [(max(s - a / SR, 0.0), min(e - a / SR, len(audio) / SR)) for s, e in words]
    return audio, spans


def _unmerge(k, tokens, lang, seq, heads):
    """eSpeak joins little words into one sound-word ("in the" -> "ɪnðə"). Match script words to sound-words by
    phoneme count (each sound-word takes 1-3 script words), then share a joined sound-word's phonemes by size."""
    if len(heads) > len(tokens):
        return []
    sizes = [max(sum(c not in PUNCT for c in k.tokenizer.phonemize(t, lang)), 1) for t in tokens]
    bounds = heads + [len(seq)]
    lengths = [b - a for a, b in zip(bounds, bounds[1:])]
    n, m, inf = len(tokens), len(lengths), float("inf")
    cost = [[inf] * (m + 1) for _ in range(n + 1)]
    back = [[0] * (m + 1) for _ in range(n + 1)]
    cost[0][0] = 0.0
    for j in range(1, m + 1):
        for i in range(1, n + 1):
            for take in (1, 2, 3):
                if i - take >= 0 and cost[i - take][j - 1] < inf:
                    c = cost[i - take][j - 1] + abs(sum(sizes[i - take : i]) - lengths[j - 1]) + (take - 1) * 0.5
                    if c < cost[i][j]:
                        cost[i][j], back[i][j] = c, take
    if cost[n][m] == inf:
        return []
    groups, i = [], n
    for j in range(m, 0, -1):
        groups.append((i - back[i][j], i, j - 1))
        i -= back[i][j]
    out = []
    for t0, t1, w in reversed(groups):
        a, b = bounds[w], bounds[w + 1]
        part = sizes[t0:t1]
        edges = [a + round((b - a) * c / sum(part)) for c in np.concatenate([[0], np.cumsum(part)])]
        for x, y in zip(edges, edges[1:]):
            y = max(y, x + 1)
            out.append([seq[min(x, b - 1)][0], seq[min(y, b) - 1][1]])
    return out


def _spread(tokens, s, e):
    """Fallback word times: share the span by letter count."""
    sizes = np.array([max(len(t.strip(".,!?;:\"'")), 1) for t in tokens], float)
    edges = s + (e - s) * np.concatenate([[0], np.cumsum(sizes)]) / sizes.sum()
    return list(zip(edges[:-1], edges[1:]))


def _phrases(ref):
    groups, cur = [], [0]
    for i in range(1, len(ref)):
        if ref[i]["s"] - ref[i - 1]["e"] >= PHRASE_GAP or ref[i - 1]["w"].rstrip("\"'”’)")[-1:] in ".!?":
            groups.append(cur)
            cur = []
        cur.append(i)
    return groups + [cur]


def _tone(reference, audio):
    """An EQ (1/3-octave, 80 Hz-9 kHz, at most 6 dB) moving audio's long-term spectrum toward reference's."""

    def ltas(x):
        n, hop = 2048, 512
        fr = np.stack([x[i : i + n] for i in range(0, len(x) - n, hop)])
        rms = np.sqrt((fr**2).mean(1))
        fr = fr[rms > rms.max() * 0.1]
        p = (np.abs(np.fft.rfft(fr * np.hanning(n), axis=1)) ** 2).mean(0)
        f = np.fft.rfftfreq(n, 1 / SR)
        return f, p / p[(f > 500) & (f < 2000)].mean()

    f, pr = ltas(reference)
    _, pa = ltas(audio)
    centres = 80 * 2 ** (np.arange(0, 22) / 3)
    centres = centres[centres < 9500]
    gains = []
    for c in centres:
        m = (f >= c / 2 ** (1 / 6)) & (f < c * 2 ** (1 / 6))
        gains.append(10 * np.log10(pr[m].mean() / pa[m].mean()))
    gains = np.convolve(np.pad(gains, 1, mode="edge"), [0.25, 0.5, 0.25], "valid")
    return list(zip(centres, np.clip(gains, -6, 6)))


def _finish(audio, reference=None, eq=None):
    chain = []
    if eq:
        chain.append("firequalizer=gain_entry='" + ";".join(f"entry({c:.0f},{g:.2f})" for c, g in eq) + "'")
    if chain:
        audio = _filter(audio, ",".join(chain))
    level = lambda x: np.sqrt(np.mean(x[np.abs(x) > np.abs(x).max() * 0.05] ** 2))
    target = level(reference) if reference is not None else 0.1
    audio = audio * (target / level(audio))
    peak = np.abs(audio).max()
    if peak > 0.97:
        audio = audio * (0.97 / peak)
    return subprocess.run(
        [_ffmpeg(), "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-ar", "44100", "-b:a", "192k", "-f", "mp3", "-"],
        input=audio.astype(np.float32).tobytes(),
        capture_output=True,
        check=True,
    ).stdout


def synthesize_local(folder, text, voice=DEFAULT_VOICE, speed=1.0, match=None):
    if not text.strip() or not 0.5 <= speed <= 2.0:
        raise ValueError("Provide nonempty text and speed 0.5 to 2.0")
    k = _kokoro()
    style, lang = _style(k, voice)
    tokens = text.split()
    if match is None:
        audio, spans = _say(k, text, style, lang, speed)
        if spans is None:
            raise ValueError("Kokoro's word count differs from the script; spell out numbers and symbols")
        words = [dict(w=t, s=round(s, 3), e=round(e, 3)) for t, (s, e) in zip(tokens, spans)]
        _store(folder, _finish(audio), _validate(words))
        return
    match = Path(match)
    if match.resolve() == Path(folder).resolve():
        raise ValueError("--match must be another folder: writing here would replace the reference take")
    ref = json.loads((match / "words.json").read_text(encoding="utf-8"))
    if [w["w"] for w in ref] != tokens:
        raise ValueError("--match needs a take of the same script (its words.json must equal the script's words)")
    reference = _pcm(match / "voice.mp3")
    out = np.zeros(int((ref[-1]["e"] + 0.3) * SR), np.float32)
    words, stretch, guessed = [], [], 0
    for group in _phrases(ref):
        part = tokens[group[0] : group[-1] + 1]
        t0, t1 = ref[group[0]]["s"], ref[group[-1]]["e"]
        target = t1 - t0
        text_part = " ".join(part)
        audio, spans = _say(k, text_part, style, lang, speed)
        rate = float(np.clip(speed * len(audio) / SR / target, 0.6, 1.8))
        audio, spans = _say(k, text_part, style, lang, rate)  # let Kokoro find the pace, then fine-tune
        ratio = len(audio) / SR / target
        stretch.append(ratio)
        if abs(ratio - 1) > 0.005:
            audio = _filter(audio, f"atempo={min(max(ratio, 0.5), 2.0):.5f}")
        audio = audio[: int(target * SR)]
        i = int(t0 * SR)
        out[i : i + len(audio)] += audio[: len(out) - i]
        if spans is None:
            guessed += len(part)
            spans = _spread(part, 0, target)
        else:
            spans = [(s / ratio, e / ratio) for s, e in spans]
        words += [dict(w=t, s=round(t0 + s, 3), e=round(min(t0 + e, t1), 3)) for t, (s, e) in zip(part, spans)]
    for a, b in zip(words, words[1:]):  # keep word times ordered across rounding
        b["s"] = max(b["s"], a["e"])
        b["e"] = max(b["e"], b["s"])
    eq = _tone(reference, out)
    _store(folder, _finish(out, reference, eq), _validate(words))
    print(
        f"timing locked to {match}: {len(stretch)} phrases, Kokoro pace fine-tuned by "
        f"{min(stretch):.2f}x-{max(stretch):.2f}x; tone EQ {min(g for _, g in eq):+.1f} to {max(g for _, g in eq):+.1f} dB"
        + (f"; {guessed} word times estimated" if guessed else "")
    )


def _whisper():
    os.environ.setdefault("HF_HOME", str(MODELS / "hf"))
    os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
    os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
    import ctranslate2
    from faster_whisper import WhisperModel

    gpu = ctranslate2.get_cuda_device_count() > 0
    return WhisperModel(
        os.environ.get("ENGINE_WHISPER", "small.en"),
        device="cuda" if gpu else "cpu",
        compute_type="float16" if gpu else "int8",
        download_root=str(MODELS / "whisper"),
    )


def hear(path):
    """Whisper's words and times for a recording: [(word, start, end)]."""
    raw = subprocess.check_output([_ffmpeg(), "-v", "error", "-i", str(path), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"])
    segments, _ = _whisper().transcribe(  # decoded here: faster-whisper's own decoder breaks on newer PyAV
        np.frombuffer(raw, np.float32), language="en", word_timestamps=True, condition_on_previous_text=False
    )
    return [(w.word.strip(), w.start, w.end) for s in segments for w in s.words if w.word.strip()]


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def align(heard, tokens):
    """Put script tokens on Whisper's times; words it misheard share the time around them."""
    from difflib import SequenceMatcher

    out = [None] * len(tokens)
    a, b = [_norm(t) for t in tokens], [_norm(h[0]) for h in heard]
    for op, i1, i2, j1, j2 in SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal":
            for i, j in zip(range(i1, i2), range(j1, j2)):
                out[i] = (heard[j][1], heard[j][2])
        elif op == "replace":
            for i, span in zip(range(i1, i2), _spread(tokens[i1:i2], heard[j1][1], heard[j2 - 1][2])):
                out[i] = span
    for i in range(len(tokens)):  # words Whisper did not hear at all
        if out[i] is None:
            j = i
            while j < len(tokens) and out[j] is None:
                j += 1
            s = out[i - 1][1] if i else 0.0
            e = out[j][0] if j < len(tokens) else s + 0.3 * (j - i)
            for n, span in enumerate(_spread(tokens[i:j], s, max(e, s + 0.05 * (j - i)))):
                out[i + n] = span
    words = [dict(w=t, s=round(s, 3), e=round(e, 3)) for t, (s, e) in zip(tokens, out)]
    for x, y in zip(words, words[1:]):
        y["s"] = max(y["s"], x["e"])
        y["e"] = max(y["e"], y["s"])
    return words


def transcribe_local(folder, source, text=None):
    """Time your own recording with Whisper on this PC. With text, the script's words are kept exactly."""
    audio = (
        source.read_bytes()
        if source.suffix.lower() == ".mp3"
        else subprocess.check_output([_ffmpeg(), "-v", "error", "-i", str(source), "-vn", "-b:a", "192k", "-f", "mp3", "-"])
    )
    heard = hear(source)
    if not heard:
        raise ValueError("No words found in recording")
    words = align(heard, text.split()) if text else [dict(w=w, s=round(s, 3), e=round(e, 3)) for w, s, e in heard]
    _store(folder, audio, _validate(words))
