"""One flow from the first word to the last (owner 2026-12-19): every phrase gets the same speaking speed and level,
and no pause is longer than MAX_GAP. Works on any voice (local clone or Gemini). Pitch is kept (FFmpeg atempo)."""
import os, re, tempfile
from . import common as C

TARGET = 8.2      # letters per second of real speech: the pace of the sample's fastest, liveliest line
MAX_GAP = 0.16    # s, pause inside a line (was up to 0.7 s)
LINE_GAP = 0.14   # s, pause between lines
FASTEST = 9.4     # a lively voice (Gemini) may keep its own pace up to here
TEMPO = (0.80, 1.35)
LEVEL = -16.0     # LUFS per line


def letters(t):
    """spoken length of a text: Devanagari consonants and full vowels, Latin letters a little lighter"""
    return len(re.findall("[\u0915-\u0939\u0904-\u0914]", t)) + 0.6 * len(re.findall(r"[A-Za-z]", t)) + 3 * len(re.findall(r"\d", t))


def _regions(wav):
    """speech stretches; dips shorter than MAX_GAP belong to the same stretch"""
    out = []
    for a, b in C.speech_frames(wav, db=-42):
        if out and a - out[-1][1] <= MAX_GAP: out[-1][1] = b
        else: out.append([a, b])
    return out


def rate(wav, text):
    r = _regions(wav)
    return letters(text) / max(.1, sum(b - a for a, b in r))


def pace(wavs, texts):
    """one speed for the whole reel: the voice's own middle speed, never slower than TARGET or faster than FASTEST"""
    r = sorted(rate(w, t) for w, t in zip(wavs, texts))
    return min(FASTEST, max(TARGET, r[len(r) // 2]))


def even_line(wav, text, out, target=TARGET):
    """trim long pauses, bring the line to the target speed and LEVEL loudness; returns (seconds, tempo used)"""
    r = _regions(wav); d = C.duration(wav)
    if not r: raise RuntimeError(f"no speech in {wav}")
    tempo = min(TEMPO[1], max(TEMPO[0], target / rate(wav, text)))
    keep = MAX_GAP * tempo / 2                    # half of the allowed pause on each side, measured before speeding up
    cuts = []
    for i, (a, b) in enumerate(r):
        pa = r[i - 1][1] if i else max(0, a - .05)
        nb = r[i + 1][0] if i + 1 < len(r) else min(d, b + .08)
        cuts.append((max(pa, a - min(keep, (a - pa) / 2)) if i else pa, min(nb, b + min(keep, (nb - b) / 2)) if i + 1 < len(r) else nb))
    fc = "".join(f"[0:a]atrim={a:.3f}:{b:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.012,afade=t=out:st={max(0, b - a - .012):.3f}:d=0.012[p{i}];"
                 for i, (a, b) in enumerate(cuts))
    fc += "".join(f"[p{i}]" for i in range(len(cuts))) + f"concat=n={len(cuts)}:v=0:a=1,atempo={tempo:.4f},aresample=48000[o]"
    with tempfile.TemporaryDirectory() as td:
        t = os.path.join(td, "t.wav")
        C.run(["ffmpeg", "-v", "error", "-y", "-i", wav, "-filter_complex", fc, "-map", "[o]", "-ac", "1", t])
        lu = C.loudness(t)[0]
        gain = 0 if lu is None else max(-8, min(8, LEVEL - lu))
        C.run(["ffmpeg", "-v", "error", "-y", "-i", t, "-af", f"volume={gain:.2f}dB,alimiter=limit=0.89:level=disabled", "-ac", "1", out])
    return C.duration(out), tempo


def check(wavs, texts):
    """[] when the whole reel flows; otherwise what is wrong. Used as a stop gate before posting."""
    bad, rates, lv = [], [rate(w, t) for w, t in zip(wavs, texts)], [C.loudness(w)[0] for w in wavs]
    mid = sorted(rates)[len(rates) // 2]
    for i, (w, v) in enumerate(zip(wavs, rates)):
        if abs(v / mid - 1) > 0.15: bad.append(f"line {i + 1} speed {v:.1f} vs {mid:.1f}")
        r = C.speech_frames(w, db=-42); g = max([b[0] - a[1] for a, b in zip(r, r[1:])] or [0])
        if g > 0.30: bad.append(f"line {i + 1} pause {g:.2f}s")
        if lv[i] is not None and abs(lv[i] - LEVEL) > 2: bad.append(f"line {i + 1} level {lv[i]}")
    return bad, rates
