"""Shared helpers for Ad Studio: paths, settings, Gemini (text + TTS), Whisper, FFmpeg, render, thumbnails."""
import base64, json, os, re, shutil, subprocess, sys, threading, time, unicodedata, urllib.error, urllib.request, wave

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
ASSETS = os.path.join(ROOT, "assets")
CLIENTS = os.path.join(DATA, "clients")
PROJECTS = os.path.join(DATA, "projects")
OUTROOT = os.path.join(ROOT, "output")
CHROME = (os.environ.get("CHROME_PATH") or shutil.which("google-chrome") or shutil.which("chromium")
          or r"C:\Program Files\Google\Chrome\Application\chrome.exe")
for d in (CLIENTS, PROJECTS):
    os.makedirs(d, exist_ok=True)

LANGS = {  # code: (name for prompts, native name, whisper code or None = time words from the voice itself, font family)
    "hi": ("Hindi", "हिंदी", "hi", "ZMukta"),
    "en": ("English", "English", "en", "ZPop"),
    "kn": ("Kannada", "ಕನ್ನಡ", "kn", "ZKan"),
    "ta": ("Tamil", "தமிழ்", "ta", "ZTam"),
    "te": ("Telugu", "తెలుగు", "te", "ZTel"),
    "ml": ("Malayalam", "മലയാളം", "ml", "ZMal"),
    "or": ("Odia", "ଓଡ଼ିଆ", None, "ZOri"),            # Whisper has no Odia
    "mwr": ("Marwari (Rajasthani)", "मारवाड़ी", "hi", "ZMukta"),  # Devanagari; Hindi model is close enough
    "mr": ("Marathi", "मराठी", "mr", "ZMukta"),
    "bn": ("Bengali", "বাংলা", "bn", "ZBen"),
    "gu": ("Gujarati", "ગુજરાતી", "gu", "ZGuj"),
    "pa": ("Punjabi", "ਪੰਜਾਬੀ", "pa", "ZGur"),
    "bho": ("Bhojpuri", "भोजपुरी", "hi", "ZMukta"),   # Whisper has no Bhojpuri -> align with Hindi model
}

def env():
    out = {}
    p = os.path.join(ROOT, ".env")
    if os.path.exists(p):
        for line in open(p, encoding="utf-8-sig"):
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip().strip('"').strip("\r")
    for k in ("GEMINI_API_KEY", "GEMINI_API_KEY_2"):   # cloud runs: keys come from the environment (GitHub secrets)
        if os.environ.get(k) and not out.get(k):
            out[k] = os.environ[k].replace(chr(0xFEFF), "").strip()
    return out

def settings():
    p = os.path.join(DATA, "settings.json")
    s = {"handle": "", "music_story": "placeit_world", "music_ad": "stylz"}
    if os.path.exists(p):
        s.update(json.load(open(p, encoding="utf-8")))
    return s

def jload(p, default=None):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default

def jsave(p, obj):
    # One tmp file per thread so concurrent writers never clobber each other,
    # and the handle is closed before the rename (Windows needs that).
    tmp = f"{p}.{threading.get_ident()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    # The watcher/readers may hold the destination open for a moment; retry
    # instead of dying with [WinError 5] Access is denied.
    last = None
    for _ in range(30):
        try:
            os.replace(tmp, p)
            return
        except OSError as e:
            last = e
            time.sleep(0.1)
    try:
        os.remove(tmp)
    except OSError:
        pass
    raise last

def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    s = re.sub(r"[^a-zA-Z0-9]+", "-", s).strip("-").lower()
    return s or "item"

def run(cmd, timeout=None, cwd=None):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore", timeout=timeout, cwd=cwd,
                       shell=isinstance(cmd, str))
    if r.returncode != 0:
        raise RuntimeError(f"command failed ({r.returncode}): {str(cmd)[:200]}\n{(r.stderr or r.stdout)[-1500:]}")
    return r.stdout

def duration(path):
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]).strip())

# ---------------- Gemini ----------------
# free limit = 20 calls a day PER MODEL, so more models = more reels (2026-12-22: three models ran dry and the stock fell to 1)
TEXT_MODELS = ["gemini-3.8-flash", "gemini-4-hydrogen", "gemini-3.7-flash", "gemini-3.6-flash", "gemini-3.5-flash", "gemini-3-flash-preview", "gemini-flash-latest",
               "gemini-4-helium", "gemini-helium", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]
TTS_MODELS = ["gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts", "gemini-3.1-flash-tts-preview"]
_bench = {}

def _post(model, body, timeout):
    key = env().get("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("GEMINI_API_KEY missing in AdStudio\\.env")
    req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                                 data=json.dumps(body).encode(), method="POST",
                                 headers={"x-goog-api-key": key, "Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=timeout))

def _repair_json(t):
    t = t.strip()
    t = re.sub(r"^```(?:json)?|```$", "", t, flags=re.M).strip()
    a, b = t.find("{"), t.rfind("}")
    if a >= 0 and b > a:
        t = t[a:b + 1]
    t = re.sub(r",\s*([}\]])", r"\1", t)
    return json.loads(t)

def gemini_json(prompt, log=print, temperature=0.9, strong=False):
    """Ask for JSON; model chain + circuit breaker + retries + repair."""
    last = None
    for rnd in range(3):
        for m in [x for x in TEXT_MODELS if not (strong and "lite" in x)]:     # strong: writing work, never the small model
            if _bench.get(m, 0) > time.time():
                continue
            try:
                r = _post(m, {"contents": [{"parts": [{"text": prompt}]}],
                              "generationConfig": {"responseMimeType": "application/json", "temperature": temperature, "thinkingConfig": {"thinkingLevel": "low"}}}, 150)
                txt = "".join(p.get("text", "") for p in r["candidates"][0]["content"]["parts"])
                out = _repair_json(txt)
                log(f"AI script written by {m}")
                return out
            except urllib.error.HTTPError as e:
                last = f"{m}: HTTP {e.code}"
                if e.code in (429, 500, 502, 503, 504):
                    _bench[m] = time.time() + 600
            except Exception as e:
                last = f"{m}: {e}"
                _bench[m] = time.time() + 300
            log(f"AI model busy ({last}), trying next…")
        time.sleep(20)
        _bench.clear()
    raise RuntimeError(f"Gemini did not answer: {last}")

VOICE_TEMPO = {"Sadachbia": 1.08}   # approved by owner 2026-11-16: storyteller voice slightly faster, pitch kept

def _frames(path, n, h=240, sr=24000):
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, np.int16).astype(np.float64) / 32768
    if len(x) < n: return np, None, None, None
    fr = np.lib.stride_tricks.sliding_window_view(x, n)[::h]
    return np, fr, np.abs(np.fft.rfft(fr * np.hanning(n), axis=1)) ** 2 + 1e-13, np.fft.rfftfreq(n, 1 / sr)


def _spans(np, hot, n, min_len, h=240, sr=24000):
    out = []
    for i in np.flatnonzero(hot):
        a, b = i * h / sr, (i * h + n) / sr
        if out and a - out[-1][1] <= 0.03: out[-1][1] = b
        else: out.append([a, b])
    return [(round(float(a), 2), round(float(b), 2)) for a, b in out if b - a >= min_len]


def noise_bursts(path, min_len=0.06):
    """Loud white-noise bursts (hiss) in an UNFILTERED voice take, even when glued to a word. White noise is flat over all
    bands and also loud below 700 Hz; s / sh / f sounds have almost nothing there, vowels are never flat."""
    np, fr, P, f = _frames(path, 480)
    if fr is None: return []
    q = P[:, (f > 200) & (f < 5500)]; flat = np.exp(np.log(q).mean(1)) / q.mean(1)
    lvl = 20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-9); low = 10 * np.log10(P[:, (f >= 200) & (f < 700)].mean(1))
    return _spans(np, (flat > .30) & (lvl > -27) & (low > 2), 480, min_len)


def end_noise(path, end=None, span=0.35):
    """The same burst after filtering or under music: is there sound WITHOUT any voice pitch in the last part of the voice?"""
    np, fr, P, f = _frames(path, 960)
    if fr is None: return []
    end = end or duration(path); band = lambda lo, hi: 10 * np.log10(P[:, (f >= lo) & (f < hi)].mean(1))
    env = np.apply_along_axis(lambda r: np.convolve(r, np.ones(21) / 21, "same"), 1, P)          # flatten the tone colour
    ac = np.fft.irfft(np.where((f > 150) & (f < 3600), P / env, 0), axis=1)
    pitch = ac[:, 24000 // 400:24000 // 70].max(1) / ac[:, 0]
    q = P[:, (f > 200) & (f < 4500)]; flat = np.exp(np.log(q).mean(1)) / q.mean(1)            # a breathy vowel stays below .03
    return [x for x in _spans(np, (pitch < .30) & (flat > .04) & (band(200, 700) > 4) & (band(2200, 3300) > -14), 960, .09) if x[1] > end - span and x[0] < end]


def cut_end_burst(wav, log=print):
    """Gemini ends a take with ~0.15 s of loud noise directly after the last word (no pause before it): cut it off."""
    d = duration(wav); b = [x for x in noise_bursts(wav, .04) if x[1] > d - .12]
    if not b: return False
    t = max(.1, b[0][0] - .005); tmp = wav + ".cut.wav"
    run(["ffmpeg", "-v", "error", "-y", "-i", wav, "-af", f"atrim=0:{t:.3f},afade=t=out:st={max(0, t - .03):.3f}:d=0.03", tmp])
    os.replace(tmp, wav); log(f"cut {d - t:.2f}s of noise after the last word"); return True


def gemini_tts(text, out_wav, voice, log=print, tempo=None, models=None):
    tempo = tempo or VOICE_TEMPO.get(voice, 1.0)
    models = models or TTS_MODELS
    body = {"contents": [{"parts": [{"text": text}]}],
            "generationConfig": {"responseModalities": ["AUDIO"],
                                 "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
    last = None
    for rnd in range(4):
        for m in models:
            try:
                r = _post(m, body, 240)
                pcm = base64.b64decode(r["candidates"][0]["content"]["parts"][0]["inlineData"]["data"])
                raw = out_wav + ".raw.wav"
                with wave.open(raw, "wb") as w:
                    w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(pcm)
                # cut TTS edge noise bursts / hiss tail, gentle voice polish
                run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af",
                     "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,areverse,"
                     "silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.12,areverse,"
                     "highpass=f=70,acompressor=threshold=0.15:ratio=2.5:attack=8:release=150,"
                     f"atempo={tempo},aresample=48000", out_wav])
                os.remove(raw)
                cut_end_burst(out_wav, log)
                d = duration(out_wav); sil = silent_seconds(out_wav)
                if d < 2 or sil > 0.35 * d:
                    raise RuntimeError(f"voice check failed: {sil:.1f}s of {d:.1f}s is silent")
                log(f"Voice made with {m} ({voice}), {d:.1f}s")
                return m
            except urllib.error.HTTPError as e:
                last = f"{m}: HTTP {e.code}"
            except Exception as e:
                last = f"{m}: {e}"
            log(f"Voice model busy ({last}), trying next…")
        time.sleep(60)
    raise RuntimeError(f"Gemini TTS failed: {last} (free limit is 10 voices/day per model; try again later)")

# Every voice (TTS or Veo) gets this: removes clicks, harsh sibilant crackle and hiss (owner heard static 3 times)
VOICE_POLISH = "adeclick,deesser=i=0.5,afftdn=nf=-28,lowpass=f=7800"

def crackle_count(path, thresh=0.10, min_db=-35):
    """windows (50 ms) where >9 kHz energy is >10 % of the total while sound is present = audible crackle/static"""
    import numpy as np
    y = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "32000", "-f", "s16le", "-"],
                                     capture_output=True).stdout, np.int16).astype(np.float32) / 32768
    n, sr, bad = 1600, 32000, []
    for i in range(0, len(y) - n, n):
        fr = y[i:i + n] * np.hanning(n); sp = np.abs(np.fft.rfft(fr)) ** 2; f = np.fft.rfftfreq(n, 1 / sr); tot = sp.sum() + 1e-12
        if 10 * np.log10(tot / n + 1e-12) < min_db:
            continue
        if sp[f > 9000].sum() / tot > thresh:
            bad.append(round(i / sr, 2))
    return bad

def static_scan(path, words=None, start=0.0, end=None):
    """Find hiss/static: 30 ms windows that are noisy (many zero crossings) but not speech.
    Checks pauses between words (if given) and everything after the last word. Returns list of times."""
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         capture_output=True).stdout
    y = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    n = 480; frames = y[:len(y) // n * n].reshape(-1, n)
    rms = 20 * np.log10(np.sqrt((frames ** 2).mean(1)) + 1e-9)
    zcr = (np.abs(np.diff(np.sign(frames), axis=1)) > 0).mean(1)
    t = np.arange(len(frames)) * n / 16000
    speech = np.zeros(len(frames), bool)
    for a, b, _ in (words or []):
        speech[(t >= a - .05) & (t <= b + .05)] = True
    end = end if end is not None else t[-1] if len(t) else 0
    bad = (~speech) & (rms > -48) & (zcr > 0.28) & (t >= start) & (t <= end)
    return [round(float(x), 2) for x in t[bad]]

def silent_seconds(path, db=-40, mind=0.6):
    o = subprocess.run(["ffmpeg", "-i", path, "-af", f"silencedetect=noise={db}dB:d={mind}", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="ignore").stderr
    return sum(float(x) for x in re.findall(r"silence_duration: ([\d.]+)", o))

# ---------------- Whisper ----------------
_wm, _wlock = None, threading.Lock()

def whisper():
    global _wm
    with _wlock:
        if _wm is None:
            from faster_whisper import WhisperModel
            _wm = WhisperModel("large-v3-turbo", device="cpu", compute_type="int8", cpu_threads=os.cpu_count() or 4)
    return _wm

def _quiet_cuts(path, every=8.0):
    """cut points near every `every` s at the quietest 50 ms frame (+-2 s) - works on voice and on a music mix"""
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         capture_output=True).stdout
    y = np.frombuffer(raw, np.int16).astype(np.float32) / 32768; n = 800
    lv = np.sqrt((y[:len(y) // n * n].reshape(-1, n) ** 2).mean(1)); fps = 16000 / n; tot = len(y) / 16000
    cuts, t = [0.0], every
    while t < tot - 3:
        a, b = int((t - 2) * fps), int((t + 2) * fps)
        k = a + int(np.argmin(lv[a:b])); cuts.append(k / fps); t = k / fps + every
    return cuts + [tot]

def transcribe_words(path, lang=None):
    """Hindi/English: batched pipeline (15 s chunks + VAD; plain transcribe() drops windows on long TTS audio).
    Other Indian scripts: Whisper cuts long windows short at a broken multi-byte token (Kannada lost whole
    scenes, 2026-12-12) -> transcribe ~8 s pieces cut at pauses and join them."""
    if lang not in (None, "hi", "en"):
        import tempfile
        cuts = _quiet_cuts(path); words = []
        with tempfile.TemporaryDirectory() as td:
            for a, b in zip(cuts, cuts[1:]):
                piece = os.path.join(td, "p.wav")
                run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", path, "-ac", "1", "-ar", "16000", piece])
                segs, _ = whisper().transcribe(piece, language=lang, beam_size=1, word_timestamps=True,
                                               vad_filter=True, condition_on_previous_text=False)
                for sg in segs:
                    for w in (sg.words or []):
                        t = w.word.replace("\ufffd", "").strip()
                        if t:
                            words.append([round(a + w.start, 3), round(a + min(w.end, w.start + 1.6), 3), t])
        return words, lang
    from faster_whisper import BatchedInferencePipeline
    bp = BatchedInferencePipeline(model=whisper())
    segs, info = bp.transcribe(path, language=lang, beam_size=1, word_timestamps=True, batch_size=8,
                               chunk_length=15, vad_filter=True)
    words = [[round(w.start, 3), round(w.end, 3), w.word.strip()] for s in segs for w in (s.words or [])]
    for w in words:            # a "word" longer than 1.6 s means Whisper skipped audio: don't let it stretch timing
        if w[1] - w[0] > 1.6:
            w[1] = round(w[0] + 0.6, 3)
    return words, info.language

def map_script_words(script, ww, t0=None, t1=None):
    """Script words -> times by character share against Whisper's words (robust to spelling/translit differences)."""
    sw = [w for w in script.replace("...", "… ").split() if w.strip("…")]
    if not ww:
        a, b = (t0 or 0), (t1 or 1)
        n = len(sw)
        return [[a + (b - a) * i / n, a + (b - a) * (i + 1) / n, w] for i, w in enumerate(sw)]
    wl = [max(1, len(w[2])) for w in ww]; tot = sum(wl)
    pts = [(0.0, ww[0][0])]; c = 0
    for (s, e, t), n in zip(ww, wl):
        c += n; pts.append((c / tot, e))
    def t_at(f):
        for (f0, a0), (f1, a1) in zip(pts, pts[1:]):
            if f <= f1:
                return a0 + (a1 - a0) * ((f - f0) / (f1 - f0) if f1 > f0 else 0)
        return pts[-1][1]
    sl = [len(w) for w in sw]; st = sum(sl) or 1; out = []; c = 0
    for w, n in zip(sw, sl):
        a = t_at(c / st); c += n; b = t_at(c / st)
        out.append([round(a, 3), round(b, 3), w])
    return out

def gemini_transcribe(path, lang_name, log=print):
    """Second listener for languages Whisper hears badly (Malayalam blocked every reel 2026-12-12..16).
    The expected script is NOT given to the model, so it cannot simply repeat it. None = no answer."""
    mp3 = path + ".stt.mp3"
    run(["ffmpeg", "-v", "error", "-y", "-i", path, "-vn", "-ac", "1", "-ar", "16000", "-b:a", "48k", mp3])
    data = base64.b64encode(open(mp3, "rb").read()).decode(); os.remove(mp3)
    body = {"contents": [{"parts": [
        {"text": f"Transcribe this {lang_name} voice-over word for word in its native script (brand names may be Latin). "
                 "Write only what is really spoken; do not add, guess, translate or summarise. Return only the transcript."},
        {"inlineData": {"mimeType": "audio/mpeg", "data": data}}]}], "generationConfig": {"temperature": 0}}
    for m in TEXT_MODELS:
        try:
            r = _post(m, body, 150)
            t = "".join(p.get("text", "") for p in r["candidates"][0]["content"]["parts"]).strip()
            if t:
                log(f"Voice checked a second time with {m}")
                return t
        except Exception as e:
            log(f"Second voice check: {m} did not answer ({e})")
    return None

def speech_frames(path, db=-38, hop=0.02):
    """energy-based voice activity: list of (start, end) where the audio is really sounding"""
    import numpy as np
    y = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                                     capture_output=True).stdout, np.int16).astype(np.float32) / 32768
    n = int(16000 * hop); fr = y[:len(y) // n * n].reshape(-1, n)
    on = 20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-9) > db
    regs, s = [], None
    for i, v in enumerate(on):
        if v and s is None: s = i
        if not v and s is not None:
            regs.append([s * hop, i * hop]); s = None
    if s is not None: regs.append([s * hop, len(on) * hop])
    merged = []
    for r in regs:                         # bridge tiny dips inside words (< 120 ms)
        if merged and r[0] - merged[-1][1] < 0.12: merged[-1][1] = r[1]
        else: merged.append(r)
    return [r for r in merged if r[1] - r[0] > 0.06]

def energy_align(script, path):
    """Fallback timing when Whisper misses speech (e.g. Bhojpuri): spread script words over the voiced time by characters."""
    regs = speech_frames(path)
    sw = [w for w in script.replace("...", "… ").split() if w.strip("…")]
    voiced = sum(b - a for a, b in regs) or 1
    def t_at(frac):
        left = frac * voiced
        for a, b in regs:
            if left <= b - a: return a + left
            left -= b - a
        return regs[-1][1] if regs else 0
    sl = [len(w) for w in sw]; st = sum(sl) or 1; out = []; c = 0
    for w, n in zip(sw, sl):
        a = t_at(c / st); c += n; b = t_at(c / st)
        out.append([round(a, 3), round(b, 3), w])
    return out

def alignment_ok(ww, script, path):
    """Whisper timing is trusted only if it covers the real speech: starts near the first sound, ends near the last,
    and heard a reasonable share of the words."""
    regs = speech_frames(path)
    if not ww or not regs: return False
    n_script = len([w for w in script.split() if w.strip("….")])
    return (ww[0][0] - regs[0][0] < 0.8 and regs[-1][1] - ww[-1][1] < 1.2 and len(ww) >= 0.7 * n_script)

# ---------------- render ----------------
def hf_render(proj_dir, out_mp4, log=print):
    log("Rendering video frames (this takes a few minutes)…")
    run(f'npx hyperframes render "{proj_dir}" -o "{out_mp4}" --quality delivery --quiet', timeout=3600)

def mux(video, audio, out):
    run(["ffmpeg", "-v", "error", "-y", "-i", video, "-i", audio, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
         "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", out])

def loudness(path):
    o = subprocess.run(["ffmpeg", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True,
                       text=True, encoding="utf-8", errors="ignore").stderr
    i = re.findall(r"I:\s+(-?[\d.]+) LUFS", o); p = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", o)
    return (float(i[-1]) if i else None, float(p[-1]) if p else None)

def chrome_shot(html_path, out_png, w=1080, h=1920):
    run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
         "--force-device-scale-factor=1", f"--window-size={w},{h}", "--virtual-time-budget=4000",
         f"--screenshot={out_png}", furl(html_path)] + (["--no-sandbox"] if os.name != "nt" else []), timeout=120)

def furl(p):
    p = p.replace("\\", "/")
    return "file://" + p if p.startswith("/") else "file:///" + p

def fonts_css(base="assets/fonts"):
    return "".join([
        f"@font-face{{font-family:ZMukta;src:url('{base}/Mukta-ExtraBold.ttf');font-weight:800}}",
        f"@font-face{{font-family:ZKan;src:url('{base}/NotoSansKannada.ttf');font-weight:100 900}}",
        f"@font-face{{font-family:ZPop;src:url('{base}/Poppins-Medium.ttf');font-weight:500}}",
        f"@font-face{{font-family:ZPop;src:url('{base}/Poppins-SemiBold.ttf');font-weight:600}}",
        f"@font-face{{font-family:ZPop;src:url('{base}/Poppins-Bold.ttf');font-weight:700}}",
        f"@font-face{{font-family:ZPop;src:url('{base}/Poppins-ExtraBold.ttf');font-weight:800}}",
        f"@font-face{{font-family:ZPop;src:url('{base}/Poppins-Black.ttf');font-weight:900}}",
        f"@font-face{{font-family:ZTam;src:url('{base}/NotoSansTamil.ttf');font-weight:100 900}}",
        f"@font-face{{font-family:ZTel;src:url('{base}/NotoSansTelugu.ttf');font-weight:100 900}}",
        f"@font-face{{font-family:ZMal;src:url('{base}/NotoSansMalayalam.ttf');font-weight:100 900}}",
        f"@font-face{{font-family:ZOri;src:url('{base}/NotoSansOriya.ttf');font-weight:100 900}}",
        f"@font-face{{font-family:ZBen;src:url('{base}/NotoSansBengali.ttf');font-weight:100 900}}",
        f"@font-face{{font-family:ZGuj;src:url('{base}/NotoSansGujarati.ttf');font-weight:100 900}}",
        f"@font-face{{font-family:ZGur;src:url('{base}/NotoSansGurmukhi.ttf');font-weight:100 900}}",
    ])

def copy_assets(dst_assets, extra=()):
    os.makedirs(dst_assets, exist_ok=True)
    if not os.path.exists(os.path.join(dst_assets, "fonts")):
        shutil.copytree(os.path.join(ASSETS, "fonts"), os.path.join(dst_assets, "fonts"))
    for src in extra:
        shutil.copy(src, dst_assets)

ICONS = {
 "phone": 'M6.6 10.8a15.1 15.1 0 0 0 6.6 6.6l2.2-2.2c.3-.3.7-.4 1-.2 1.1.4 2.3.6 3.6.6.6 0 1 .4 1 1V20c0 .6-.4 1-1 1A17 17 0 0 1 3 4c0-.6.4-1 1-1h3.5c.6 0 1 .4 1 1 0 1.3.2 2.5.6 3.6.1.3 0 .7-.2 1z',
 "chat": 'M12 2a10 10 0 0 0-8.7 15l-1.3 5 5.1-1.3A10 10 0 1 0 12 2zm-4 9a1.3 1.3 0 1 1 0 2.6A1.3 1.3 0 0 1 8 11zm4 0a1.3 1.3 0 1 1 0 2.6 1.3 1.3 0 0 1 0-2.6zm4 0a1.3 1.3 0 1 1 0 2.6 1.3 1.3 0 0 1 0-2.6z',
 "mic": 'M12 15a4 4 0 0 0 4-4V5a4 4 0 0 0-8 0v6a4 4 0 0 0 4 4zm7-4a7 7 0 0 1-6 6.9V21h3v2H8v-2h3v-3.1A7 7 0 0 1 5 11h2a5 5 0 0 0 10 0z',
 "video": 'M3 5h12a1 1 0 0 1 1 1v3.5l5-3v11l-5-3V18a1 1 0 0 1-1 1H3a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1z',
 "image": 'M4 4h16a1 1 0 0 1 1 1v14a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1zm1 13h14l-4.5-6-3.5 4.5-2.5-3zM8 7a1.8 1.8 0 1 0 0 3.600 1.800 1.800 0 0 0 0-3.600z',
 "text": 'M4 5h16v3h-6.500v12h-3V8H4z',
 "bolt": 'M13 2 4 14h7l-1 8 9-12h-7z',
 "moon": 'M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z',
 "cart": 'M7 18a2 2 0 1 0 0 4 2 2 0 0 0 0-4zm10 0a2 2 0 1 0 0 4 2 2 0 0 0 0-4zM5.2 4H2V2h4.6l.9 2H22l-3.4 8.3a2 2 0 0 1-1.9 1.2H8.1l-1 1.8V17h12v-2H9.4l.9-1.6h6.4z',
 "calendar": 'M7 2h2v2h6V2h2v2h3a1 1 0 0 1 1 1v15a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1h3zm12 8H5v9h14zm-8.5 7.2-3-3 1.4-1.4 1.6 1.6 4.1-4.1 1.4 1.4z',
 "globe": 'M11.99 2C6.47 2 2 6.48 2 12s4.47 10 9.99 10C17.52 22 22 17.52 22 12S17.52 2 11.99 2zm6.93 6h-2.95c-.32-1.25-.78-2.45-1.38-3.56 1.84.63 3.37 1.91 4.33 3.56zM12 4.04c.83 1.2 1.48 2.53 1.91 3.96h-3.82c.43-1.43 1.08-2.76 1.91-3.96zM4.26 14C4.1 13.36 4 12.69 4 12s.1-1.36.26-2h3.38c-.08.66-.14 1.32-.14 2s.06 1.34.14 2H4.26zm.82 2h2.95c.32 1.25.78 2.45 1.38 3.56-1.84-.63-3.37-1.9-4.33-3.56zm2.95-8H5.08c.96-1.66 2.49-2.93 4.33-3.56C8.81 5.55 8.35 6.75 8.03 8zM12 19.96c-.83-1.2-1.48-2.53-1.91-3.96h3.82c-.43 1.43-1.08 2.76-1.91 3.96zM14.34 14H9.66c-.09-.66-.16-1.32-.16-2s.07-1.35.16-2h4.68c.09.65.16 1.32.16 2s-.07 1.34-.16 2zm.25 5.56c.6-1.11 1.06-2.31 1.38-3.56h2.95c-.96 1.65-2.49 2.93-4.33 3.56zM16.36 14c.08-.66.14-1.32.14-2s-.06-1.34-.14-2h3.38c.16.64.26 1.31.26 2s-.1 1.36-.26 2h-3.38z',
 "mail": 'M3 5h18a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1H3a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1zm9 7.2L4 7.3V17h16V7.3z',
 "x": 'M18.3 5.7 12 12l6.3 6.3-1.4 1.4L10.6 13.4 4.3 19.7 2.9 18.3 9.2 12 2.9 5.7l1.4-1.4 6.3 6.3 6.3-6.3z',
 "check": 'M9 16.2 4.8 12l-1.4 1.4L9 19 21 7l-1.4-1.4z',
 "card": 'M3 5h18a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1H3a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1zm1 3v2h16V8zm0 5v4h16v-4zm2 1h5v2H6z',
 "gear": 'M19.4 13a7.5 7.5 0 0 0 0-2l2.1-1.6-2-3.5-2.5 1a7.6 7.6 0 0 0-1.7-1L15 3h-4l-.4 2.9a7.6 7.6 0 0 0-1.7 1l-2.5-1-2 3.5L6.6 11a7.5 7.5 0 0 0 0 2l-2.1 1.6 2 3.5 2.5-1c.5.4 1.1.7 1.7 1L11 21h4l.4-2.9c.6-.3 1.2-.6 1.7-1l2.5 1 2-3.5zM13 15.5a3.5 3.5 0 1 1 0-7 3.5 3.5 0 0 1 0 7z',
 "star": 'M12 2l3 6.6 7 .7-5.3 4.7 1.6 7L12 17.3 5.7 21l1.6-7L2 9.3l7-.7z',
 "truck": 'M3 5h11v9h1V8h4l3 4v5h-2a3 3 0 0 1-6 0H9a3 3 0 0 1-6 0H1V6zm16 5h-2v3h4zM6 16a1.5 1.5 0 1 0 0 3 1.5 1.5 0 0 0 0-3zm11 0a1.5 1.5 0 1 0 0 3 1.5 1.5 0 0 0 0-3z',
 "heart": 'M12 21 10.6 19.7C5.4 15 2 12 2 8.3 2 5.3 4.4 3 7.4 3c1.7 0 3.4.8 4.6 2.1A6.2 6.2 0 0 1 16.6 3C19.6 3 22 5.3 22 8.3c0 3.7-3.4 6.7-8.6 11.4z',
 "shield": 'M12 2 4 5v6c0 5 3.4 9.7 8 11 4.6-1.3 8-6 8-11V5zm-1.2 14.2-3.5-3.5 1.4-1.4 2.1 2.1 4.6-4.6 1.4 1.4z',
 "chart": 'M3 3h2v16h16v2H3zm4 10 4-4 3 3 5-6 1.5 1.3-6.4 7.6-3-3-2.6 2.5z',
 "clock": 'M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm1 10.4 4 2.3-1 1.7-5-2.9V6h2z',
 "tag": 'M21.4 11.6 12.4 2.6A2 2 0 0 0 11 2H4a2 2 0 0 0-2 2v7c0 .5.2 1 .6 1.4l9 9a2 2 0 0 0 2.8 0l7-7a2 2 0 0 0 0-2.8zM6.5 8a1.5 1.5 0 1 1 0-3 1.5 1.5 0 0 1 0 3z',
 "home": 'M12 3 2 12h3v8h5v-6h4v6h5v-8h3z',
 "user": 'M12 12a5 5 0 1 0 0-10 5 5 0 0 0 0 10zm0 2c-4.4 0-9 2.2-9 5v3h18v-3c0-2.8-4.6-5-9-5z',
 "app": 'M7 1h10a2 2 0 0 1 2 2v18a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V3a2 2 0 0 1 2-2zm0 4v14h10V5zm5 15.5a1 1 0 1 0 0-2 1 1 0 0 0 0 2z',
 "whatsapp": 'M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413Z',
 "robot": 'M11 2h2v3h4a3 3 0 0 1 3 3v8a3 3 0 0 1-3 3H7a3 3 0 0 1-3-3V8a3 3 0 0 1 3-3h4zm-2 8a1.5 1.5 0 1 0 0 3 1.5 1.5 0 0 0 0-3zm6 0a1.5 1.5 0 1 0 0 3 1.5 1.5 0 0 0 0-3zM8 20h8v2H8z',
}

def icon(name, cls="", text=""):
    if "whatsapp" in str(text).lower() or "व्हाट्सएप" in str(text) or "ವಾಟ್ಸಾಪ್" in str(text):
        name = "whatsapp"   # anything about WhatsApp always shows the WhatsApp mark, never a generic SMS bubble
    d = ICONS.get(name, ICONS["star"])
    return f'<svg class="{cls}" viewBox="0 0 24 24"><path fill="currentColor" d="{d}"/></svg>'

ICON_NAMES = ", ".join(ICONS.keys())

def hexrgb(h):
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    try:
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    except Exception:
        return (43, 214, 95)

# owner 2026-12-12: start with these, then every business type that is common in India
PRIORITY_BUSINESSES = ["Bakery / cake shop", "Granite & marble business", "Kirana / grocery store", "Hardware shop",
                       "Salon / beauty parlour"]
EXAMPLE_BUSINESSES = PRIORITY_BUSINESSES + [
    "Sweet shop / mithai", "Restaurant / dhaba", "Mobile & electronics shop", "Pharmacy / medical store",
    "Clinic / doctor", "Dental clinic", "Tiles & sanitaryware shop", "Paint shop", "Electrical shop",
    "Furniture shop", "Jewellery shop", "Boutique / clothing store", "Tailor / stitching shop", "Footwear shop",
    "Optical shop", "Stationery & gift shop", "Dairy / milk centre", "Fruit & vegetable shop", "Meat & chicken shop",
    "Car / bike service garage", "Coaching institute / tuition", "Gym / fitness", "Real estate agent",
    "Hotel / lodge", "Travel agency", "Caterer / tiffin service", "Photo studio", "Wedding / event planner",
    "CA / tax consultant", "Building material / cement dealer", "Steel & plywood shop", "Printing press / flex shop",
    "Laundry / dry cleaner", "Agri inputs / seeds & fertiliser shop"]

# "WhatsApp now" button text per language (owner: no English reels since 2026-12-12)
CTA_WHATSAPP = {"hi": "अभी WhatsApp करें", "kn": "ಈಗಲೇ WhatsApp ಮಾಡಿ", "ta": "இப்போதே WhatsApp செய்யுங்கள்",
                "te": "ఇప్పుడే WhatsApp చేయండి", "ml": "ഇപ്പോൾ തന്നെ WhatsApp ചെയ്യൂ", "or": "ଏବେ WhatsApp କରନ୍ତୁ",
                "mwr": "अबार ही WhatsApp करो सा", "mr": "आत्ताच WhatsApp करा", "bn": "এখনই WhatsApp করুন",
                "gu": "હમણાં જ WhatsApp કરો", "pa": "ਹੁਣੇ WhatsApp ਕਰੋ", "bho": "अबहीं WhatsApp करीं", "en": "WhatsApp us now"}
