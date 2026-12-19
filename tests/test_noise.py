"""The hiss the owner heard (2026-12-19) must be cut from a raw take and must stop a finished reel."""
import os, shutil, sys, tempfile
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(H))
from engine import common as C, audio as A
raw, flt = (os.path.join(H, "audio", x) for x in ("raw_burst.wav", "filtered_burst.wav"))
assert C.noise_bursts(raw) and C.end_noise(flt), "the burst is not seen"
with tempfile.TemporaryDirectory() as d:
    w = shutil.copy(raw, os.path.join(d, "w.wav")); n = C.duration(w)
    assert C.cut_end_burst(w, lambda m: None) and .1 < n - C.duration(w) < .3, "cut too little or too much"
    assert not C.noise_bursts(w) and not C.cut_end_burst(w), "noise left after the cut"
assert not {"whoosh2", "swoosh_6", "notif1"} & {f for v in A.SFX.values() for f in v[0]}, "a hissy sound effect is back"
print("no hiss gets through")
