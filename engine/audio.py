"""Mix: voice + music bed (ducked under voice, small lift on the end card) + SFX on visible actions -> -14 LUFS WAV.
STATIC RULE (owner, repeated many times): no hiss/static anywhere. Every music bed and SFX is cleaned before the
mix, noisy SFX are banned, and every final mix is measured; a mix that still has static is cleaned again, and if it
still fails the job stops instead of delivering."""
import os, random, subprocess
import numpy as np
from . import common as C

SFX = {  # kind: (files, max length s, gain dB) - only files measured clean (no white-noise bodies)
    "whoosh": (["whoosh1", "whoosh2", "swoosh_6"], 1.0, -15),
    "pop": (["pop2", "pop3"], .6, -15),
    "notif": (["notif1", "notif2"], 1.0, -15),
    "hit": (["impact_1"], 1.4, -15),
    "tick": (["pop3"], .4, -18),
    "rise": (["whoosh1"], 1.3, -17),
}
NORM = os.path.join(C.ASSETS, "sfx_clean")
MCLEAN = os.path.join(C.ASSETS, "music_clean")
CLEAN_CHAIN = "highpass=f=60,lowpass=f=5000,afftdn=nf=-25"

def _norm(name):
    os.makedirs(NORM, exist_ok=True)
    out = os.path.join(NORM, name + ".wav")
    if not os.path.exists(out):
        C.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(C.ASSETS, "sfx", name + ".mp3"), "-af",
               f"{CLEAN_CHAIN},loudnorm=I=-16:TP=-2,aformat=channel_layouts=stereo:sample_rates=48000", out])
    return out

def music_texture(path):
    """median spectral flatness above 2 kHz over the track: lo-fi/vinyl/hiss beds score high (0.19-0.27),
    clean beds stay low (0.03-0.09). Beds above 0.10 are never used (owner wants ZERO static)."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-t", "90", "-ac", "1", "-ar", "32000", "-f", "s16le", "-"],
                         capture_output=True).stdout
    y = np.frombuffer(raw, np.int16).astype(np.float32) / 32768; n = 4096
    fr = y[:len(y) // n * n].reshape(-1, n) * np.hanning(n); sp = np.abs(np.fft.rfft(fr, axis=1)) ** 2
    f = np.fft.rfftfreq(n, 1 / 32000); lvl = 10 * np.log10(sp.sum(1) / n + 1e-12); act = lvl > -55
    flat = np.exp(np.mean(np.log(sp[:, f > 2000] + 1e-12), 1)) / (np.mean(sp[:, f > 2000], 1) + 1e-12)
    return float(np.median(flat[act])) if act.any() else 1.0

def clean_music(name):
    os.makedirs(MCLEAN, exist_ok=True)
    src = os.path.join(C.ASSETS, "music", name + ".mp3")
    if not os.path.exists(src) or music_texture(src) > 0.10:
        name = "placeit_world"           # noisy or missing bed -> the cleanest approved bed
    out = os.path.join(MCLEAN, name + ".wav")
    if not os.path.exists(out):
        C.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(C.ASSETS, "music", name + ".mp3"), "-af",
               f"{CLEAN_CHAIN},aformat=channel_layouts=stereo:sample_rates=48000", out])
    return out

def static_score(path, start=0.0, end=None, quiet_only=True):
    """Worst 0.5 s window: spectral flatness above 3 kHz (1.0 = pure white noise, clean music ~0.03-0.08).
    quiet_only: only judge windows where the overall level is low-ish (where hiss is audible)."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "32000", "-f", "s16le", "-"],
                         capture_output=True).stdout
    y = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    sr, n = 32000, 16000
    a = int(start * sr); b = int((end or len(y) / sr) * sr); y = y[a:b]
    worst = (0.0, 0.0)
    for i in range(0, max(0, len(y) - n), n // 2):
        fr = y[i:i + n] * np.hanning(n)
        lvl = 20 * np.log10(np.sqrt((fr ** 2).mean()) + 1e-9)
        if lvl < -60:
            continue
        sp = np.abs(np.fft.rfft(fr)) ** 2; f = np.fft.rfftfreq(n, 1 / sr); hs = sp[f > 3000] + 1e-12
        hf_share = hs.sum() / (sp.sum() + 1e-12)
        flat = float(np.exp(np.mean(np.log(hs))) / np.mean(hs))
        score = flat if hf_share > 0.002 else 0.0      # ignore windows with almost no high frequencies
        if score > worst[0]:
            worst = (score, start + i / sr)
    return worst

def mix(voice, music, total, end_card_at, events, out, music_vol=0.28, log=print):
    rnd = random.Random(7)
    ins = ["-i", voice, "-i", clean_music(music)]
    fc = [f"[0:a]aformat=channel_layouts=stereo:sample_rates=48000,apad=whole_dur={total}[v]", "[v]asplit=2[vm][vsc]",
          f"[1:a]atrim=0:{total},asetpts=PTS-STARTPTS,volume={music_vol},"
          f"afade=t=in:d=0.4,afade=t=out:st={max(0, total - 1.2):.3f}:d=1.2[mu]",
          "[mu][vsc]sidechaincompress=threshold=0.035:ratio=5:attack=20:release=350[mud]",
          f"[mud]volume='if(gt(t,{end_card_at:.3f}),1.4,1)':eval=frame[mus]"]
    labels, last = [], {}
    events = sorted(e for e in events if 0 <= e[0] < total - .2)
    k = 0
    for t, kind in events:
        if kind not in SFX or t - last.get(kind, -9) < .25:
            continue
        last[kind] = t
        files, ln, db = SFX[kind]
        ins += ["-i", _norm(rnd.choice(files))]
        ms = int(t * 1000)
        fc.append(f"[{k + 2}:a]atrim=0:{ln},asetpts=PTS-STARTPTS,afade=t=out:st={max(0, ln - .15):.3f}:d=0.15,"
                  f"volume={db}dB,adelay={ms}|{ms}[s{k}]")
        labels.append(f"[s{k}]"); k += 1
    fc.append(f"[vm][mus]{''.join(labels)}amix=inputs={2 + k}:normalize=0:duration=first,"
              f"loudnorm=I=-14:TP=-1.5:LRA=9,atrim=0:{total}[out]")
    C.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(fc), "-map", "[out]", "-ar", "48000", out])
    # ---- static gate on the finished mix ----
    sc, at = static_score(out)
    if sc > 0.20:
        log(f"Static check on final mix: noisy spot at {at:.1f}s (score {sc:.2f}) — cleaning…")
        tmp = out + ".clean.wav"
        C.run(["ffmpeg", "-v", "error", "-y", "-i", out, "-af", "afftdn=nf=-30,lowpass=f=9000,loudnorm=I=-14:TP=-1.5:LRA=9",
               "-ar", "48000", tmp])
        os.replace(tmp, out)
        sc, at = static_score(out)
    cr = C.crackle_count(out)
    if len(cr) > 3:
        log(f"Crackle check on final mix: {len(cr)} spots (e.g. {cr[:4]}) — smoothing…")
        tmp = out + ".dc.wav"
        C.run(["ffmpeg", "-v", "error", "-y", "-i", out, "-af", "adeclick,deesser=i=0.5,lowpass=f=8500,loudnorm=I=-14:TP=-1.5:LRA=9",
               "-ar", "48000", tmp])
        os.replace(tmp, out); cr = C.crackle_count(out); sc, at = static_score(out)
    if len(cr) > 3:
        raise RuntimeError(f"Crackle still audible at {cr[:6]} s — video NOT delivered")
    if sc > 0.20:
        raise RuntimeError(f"Static still audible at {at:.1f}s (score {sc:.2f}) — video NOT delivered; change the music track")
    log(f"Static check on final mix: clean ✓ (hiss score {sc:.2f}, crackle spots {len(cr)})")
    return C.loudness(out)
