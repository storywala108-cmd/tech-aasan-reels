"""Repair only the bad spots in the sound of a finished reel; the picture is copied untouched.
python repair_audio.py in.mp4 out.mp4 --noise 31.93-32.11 --whistle 28.75-29.8"""
import argparse, os, subprocess, sys, tempfile, wave
import numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("out")
ap.add_argument("--noise", action="append", default=[]); ap.add_argument("--whistle", action="append", default=[]); a = ap.parse_args()
SR = 48000; span = lambda t: [int(float(v) * SR) for v in t.split("-")]
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", a.src, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
x = np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64).copy()
def fade_in(i, j, new, f):                       # new sound inside [i, j], soft edges of f samples
    w = np.ones(j - i); r = .5 - .5 * np.cos(np.linspace(0, np.pi, f)); w[:f] = r; w[-f:] = r[::-1]
    x[i:j] = x[i:j] * (1 - w[:, None]) + new * w[:, None]
for t in a.whistle:                              # take out only the high ringing tones, speech around them stays
    i, j = span(t); X = np.fft.rfft(x[i:j], axis=0); f = np.fft.rfftfreq(j - i, 1 / SR); m = np.abs(X).sum(1); z = (f > 4000) & (f < 5200)
    c = f[z][m[z].argmax()]; X *= (1 - np.exp(-((f - c) / 90.0) ** 4))[:, None]; print(f"whistle at {c:.0f} Hz removed")
    fade_in(i, j, np.fft.irfft(X, j - i, axis=0), 2400)
for t in a.noise:                                # the music just after the spot covers it
    i, j = span(t); n = j - i; fade_in(i, j, x[j + 480:j + 480 + n].copy(), 480); print(f"noise {i / SR:.2f}-{j / SR:.2f} replaced by the music behind it")
with tempfile.TemporaryDirectory() as d:
    w = os.path.join(d, "a.wav")
    with wave.open(w, "wb") as o: o.setnchannels(2); o.setsampwidth(2); o.setframerate(SR); o.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.src, "-i", w, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", a.out], check=True)
