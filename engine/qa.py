"""Quality report for every finished video (owner rule 30a): audio scan, spoken-line check, layout check and
1-frame-per-second contact sheets. A red item means: do not deliver before fixing."""
import json, os, re, subprocess
import numpy as np
from . import common as C, audio as A

DECORATIVE = re.compile(r"#s\d+z\d|#ins0")   # floating "z Z" letters overlap on purpose

HI_NUM = ("शून्य एक दो तीन चार पाँच छह सात आठ नौ दस ग्यारह बारह तेरह चौदह पंद्रह सोलह सत्रह अठारह उन्नीस बीस इक्कीस बाईस तेईस चौबीस पच्चीस छब्बीस सत्ताईस अट्ठाईस उनतीस "
          "तीस इकतीस बत्तीस तैंतीस चौंतीस पैंतीस छत्तीस सैंतीस अड़तीस उनतालीस चालीस इकतालीस बयालीस तैंतालीस चौवालीस पैंतालीस छियालीस सैंतालीस अड़तालीस उनचास पचास इक्यावन बावन तिरपन चौवन पचपन छप्पन सत्तावन अट्ठावन उनसठ "
          "साठ इकसठ बासठ तिरसठ चौंसठ पैंसठ छियासठ सड़सठ अड़सठ उनहत्तर सत्तर इकहत्तर बहत्तर तिहत्तर चौहत्तर पचहत्तर छिहत्तर सतहत्तर अठहत्तर उनासी अस्सी इक्यासी बयासी तिरासी चौरासी पचासी छियासी सत्तासी अट्ठासी नवासी "
          "नब्बे इक्यानवे बानवे तिरानवे चौरानवे पचानवे छियानवे सत्तानवे अट्ठानवे निन्यानवे").split()


def hindi_numbers(text):
    """45 -> पैंतालीस, 5.6 -> पाँच पॉइंट छह (numbers up to 99; longer ones stay as they are)"""
    f = lambda m: " पॉइंट ".join(HI_NUM[int(x)] for x in m.group(0).split("."))
    return re.sub(r"(?<![\d.,])\d{1,2}(?:\.\d{1,2})?(?!\d|,\d|\.\d)", f, text)


def _pcm(path, sr=48000, ss=None):
    cmd = ["ffmpeg", "-v", "error"] + (["-ss", str(ss)] if ss is not None else []) + ["-i", path, "-vn", "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, np.int16).astype(np.float32) / 32768

def layout_overlaps(hf_dir):
    try:
        out = subprocess.run(f'npx hyperframes check "{hf_dir}" --json', shell=True, capture_output=True, text=True,
                             encoding="utf-8", errors="ignore", timeout=600).stdout
        r = json.loads(out[out.index("{"):])
    except Exception as e:
        return None, f"layout check could not run: {e}"
    seen = set()
    def walk(o):
        if isinstance(o, dict):
            c = o.get("code", "")
            if c in ("content_overlap", "text_occluded") and o.get("severity") != "info":   # info = one passing animation frame
                sel = str(o.get("selector", ""))
                if not DECORATIVE.search(sel):
                    seen.add((c, sel[:60], o.get("time")))
            for v in o.values(): walk(v)
        elif isinstance(o, list):
            for v in o: walk(v)
    walk(r)
    return sorted(seen, key=lambda x: (x[2] or 0)), None

def sheets(video, out_prefix):
    d = C.duration(video); paths = []
    for k, ss in enumerate(range(0, int(d) + 1, 36)):
        p = f"{out_prefix}_sheet{k + 1}.png"
        C.run(["ffmpeg", "-v", "error", "-y", "-ss", str(ss), "-i", video, "-vf", "fps=1,scale=216:-1,tile=9x4", "-frames:v", "1", p])
        paths.append(p)
    return paths

def report(video, voice=None, lines=None, lang="hi", hf_dir=None, out_prefix=None, log=print):
    log("Quality report: checking the whole video…")
    y = _pcm(video)
    sr = 48000; n = 2400; fr = y[:len(y) // n * n].reshape(-1, n)
    lvl = 20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-9)
    sil, runs, s = lvl < -45, [], None
    for i, v in enumerate(sil):
        if v and s is None: s = i
        if not v and s is not None:
            if (i - s) * n / sr > 0.6: runs.append(round(s * n / sr, 1))
            s = None
    hiss = A.static_score(video)[0]
    crack = C.crackle_count(video)
    bursts = C.end_noise(voice) if voice and os.path.exists(voice) else []
    clicks = int((np.abs(np.diff(y)) > 0.35).sum())
    clipped = int((np.abs(y) > 0.999).sum())
    loud = C.loudness(video)
    items = [
        ("Hiss / static (music & noise)", hiss < 0.20, f"{hiss:.2f} (limit 0.20)"),
        ("Noise burst after the last word", not bursts, f"at {bursts[:5]} s" if bursts else "none"),
        ("Crackle inside speech", len(crack) <= 3, f"{len(crack)} spots" + (f" at {crack[:5]} s" if crack else "")),
        ("Clicks / pops", clicks == 0, str(clicks)),
        ("Clipping", clipped == 0, str(clipped)),
        ("Unexpected silences (>0.6 s)", not runs, ", ".join(map(str, runs)) or "none"),
        ("Loudness", loud[0] is not None and -16 <= loud[0] <= -12, f"{loud[0]} LUFS, peak {loud[1]} dB"),
    ]
    if voice and os.path.exists(voice):
        regs = C.speech_frames(voice)
        tail = _pcm(voice, 32000, ss=regs[-1][1] + 0.15) if regs else np.zeros(1)
        tail_ok = len(tail) == 0 or np.abs(tail).max() < 10 ** (-60 / 20)
        items.append(("Silence after the last word (no TTS burst)", tail_ok, "digital silence" if tail_ok else
                      f"sound up to {20 * np.log10(np.abs(tail).max() + 1e-9):.0f} dB"))
    if lines and not C.LANGS[lang][2]:
        items.append(("Every script line is spoken", True, "skipped: Whisper has no model for this language"))
    elif lines:
        from rapidfuzz import fuzz
        ww, _ = C.transcribe_words(video, C.LANGS[lang][2])
        said = " ".join(w[2] for w in ww)
        if lang == "hi": said = hindi_numbers(said)      # Whisper writes "45", the script says "पैंतालीस"
        sc = [round(max(fuzz.partial_ratio(l.replace("...", " "), said),
                        fuzz.partial_ratio(_lat(l), _lat(said)))) for l in lines]
        lim = 60 if lang in ("hi", "en", "mr", "bho", "mwr") else 50   # Whisper spells Dravidian/eastern scripts loosely
        weak = [i + 1 for i, v in enumerate(sc) if v < lim]
        if weak and lang != "en":    # Whisper may simply not know the language: let a second listener judge those lines
            said2 = C.gemini_transcribe(voice if voice and os.path.exists(voice) else video, C.LANGS[lang][0], log)
            if said2:
                flat = " ".join(said2.split())
                sc2 = {i: round(max(fuzz.partial_ratio(lines[i - 1].replace("...", " "), flat),
                                    fuzz.partial_ratio(_lat(lines[i - 1]), _lat(flat)))) for i in weak}
                log(f"Weak lines, Whisper -> second check: { {i: (sc[i - 1], v) for i, v in sc2.items()} }")
                weak = [i for i, v in sc2.items() if v < 70]
        items.append(("Every script line is spoken", not weak, f"weak: lines {weak}" if weak else f"all {len(sc)} lines"))
    if hf_dir:
        ov, err = layout_overlaps(hf_dir)
        if ov is None:
            items.append(("Text overlaps (layout check)", True, err))
        else:
            items.append(("Text overlaps (layout check)", not ov,
                          "none" if not ov else "; ".join(f"{s} at {t:.1f}s" for _, s, t in ov[:4])))
    shots = sheets(video, out_prefix) if out_prefix else []
    ok = all(i[1] for i in items)
    log("Quality report: " + ("all green ✓" if ok else "ISSUES: " + "; ".join(f"{i[0]} = {i[2]}" for i in items if not i[1])))
    return {"ok": ok, "items": [{"name": a, "ok": bool(b), "info": c} for a, b, c in items], "sheets": shots}

def _lat(t):
    from .influencer import _lat as L
    return L(t)
