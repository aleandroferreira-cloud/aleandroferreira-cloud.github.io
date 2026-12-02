#!/usr/bin/env python3
"""Score, foley, narration -> out/mix.wav. Everything is synthesized here (numpy), nothing downloaded."""
import json, os, sys
import numpy as np, soundfile as sf
from scipy.signal import lfilter, butter, resample_poly

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 44100
ev = json.load(open(f"{HERE}/events.json"))
DUR = ev["dur"]; EV = ev["ev"]
N = int(DUR * SR)
rng = np.random.default_rng(7)
tt = lambda d: np.arange(int(d * SR)) / SR

def bp(x, lo, hi, order=2):
    b, a = butter(order, [lo / (SR / 2), hi / (SR / 2)], "band"); return lfilter(b, a, x)
def lp(x, f, order=2):
    b, a = butter(order, f / (SR / 2), "low"); return lfilter(b, a, x)
def hp(x, f, order=2):
    b, a = butter(order, f / (SR / 2), "high"); return lfilter(b, a, x)

L = np.zeros(N); R = np.zeros(N)
def put(buf, snd, at, g=1.0, pan=0.0):
    i = int(at * SR)
    if i >= N or i + len(snd) <= 0: return
    s = snd[max(0, -i):]; i = max(i, 0); n = min(len(s), N - i); s = s[:n] * g
    l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    buf[0][i:i + n] += s * l; buf[1][i:i + n] += s * r

mus = (np.zeros(N), np.zeros(N)); fx = (np.zeros(N), np.zeros(N)); amb = (np.zeros(N), np.zeros(N)); vox = (np.zeros(N), np.zeros(N))
mf = lambda m: 440.0 * 2 ** ((m - 69) / 12)

# ---------------- instruments ----------------
def vibes(m, d=1.6, vel=1.0):
    t = tt(d); f = mf(m)
    s = np.sin(2 * np.pi * f * t) * np.exp(-t / 1.1) + .28 * np.sin(2 * np.pi * f * 3.98 * t) * np.exp(-t / .25) + .07 * np.sin(2 * np.pi * f * 9.2 * t) * np.exp(-t / .08)
    s *= 1 + .16 * np.sin(2 * np.pi * 5.2 * t)
    s *= np.minimum(1, t / .003) * np.minimum(1, (d - t) / .12)
    return s * vel
def bass(m, d=.5, vel=1.0):
    t = tt(d); f = mf(m)
    s = (np.sin(2 * np.pi * f * t) + .5 * np.sin(4 * np.pi * f * t) * np.exp(-t / .2) + .22 * np.sin(6 * np.pi * f * t) * np.exp(-t / .12)) * np.exp(-t / .3)
    s += .15 * hp(rng.standard_normal(len(t)), 900) * np.exp(-t / .01)
    return s * np.minimum(1, (d - t) / .05) * vel
def flute(m, d=1.0, vel=1.0):
    t = tt(d); f = mf(m); vib = 1 + .006 * np.sin(2 * np.pi * 5.1 * t) * np.minimum(1, t / .4)
    ph = 2 * np.pi * np.cumsum(f * vib) / SR
    s = np.sin(ph) + .18 * np.sin(2 * ph) + .05 * np.sin(3 * ph) + .02 * lp(rng.standard_normal(len(t)), 5000)
    env = np.minimum(1, t / .06) * np.minimum(1, (d - t) / .15)
    return s * env * vel
def brush(d=.16, vel=1.0):
    t = tt(d); n = bp(rng.standard_normal(len(t)), 3500, 9500)
    return n * (np.minimum(1, t / .02) * np.exp(-t / .07)) * vel
def snap(vel=1.0):
    t = tt(.05); return bp(rng.standard_normal(len(t)), 1800, 5200) * np.exp(-t / .008) * vel

# ---------------- foley ----------------
def thump(f0=95, f1=48, d=.3, noise=.25):
    t = tt(d); f = f1 + (f0 - f1) * np.exp(-t / .05); s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / .09)
    return s + noise * lp(rng.standard_normal(len(t)), 1800) * np.exp(-t / .02)
def stamp(): return thump(120, 55, .28, .5)
def swoosh(d=.5, lo=700, hi=4500, peak=.5):
    t = tt(d); n = bp(rng.standard_normal(len(t)), lo, hi); e = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 1.6
    return n * e
def pen(d):
    t = tt(d); n = bp(rng.standard_normal(len(t)), 2800, 7500)
    gate = np.zeros(len(t)); i = 0
    while i < len(t):
        L1 = int(rng.uniform(.04, .1) * SR); gate[i:i + L1] = rng.uniform(.4, 1); i += L1 + int(rng.uniform(.015, .06) * SR)
    gate = lp(gate, 90, 1)
    return n * gate * np.minimum(1, t / .1) * np.minimum(1, (d - t) / .15)
def book(): return thump(160, 85, .18, .6) * .9
def coin():
    t = tt(.5); f = rng.uniform(2300, 3100); return (np.sin(2 * np.pi * f * t) + .5 * np.sin(2 * np.pi * f * 1.51 * t)) * np.exp(-t / .13) * np.minimum(1, t / .001)
def bread(): t = tt(.12); return lp(rng.standard_normal(len(t)), 900) * np.exp(-t / .03)
def pop():
    t = tt(.25); f = 900 + 1700 * np.minimum(1, t / .08); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / .07)
def ding(): return vibes(91, 1.6, .9)

# ---------------- cue map: 108 bpm, one chord per section ----------------
BPM = 108.0; BEAT = 60 / BPM
SECT = [  # (t0, t1, bass root, third, chord midis, melody)
    (0.0, 5.2, 38, 4, [62, 66, 69, 73], [81, 78, 81, 83]),
    (5.2, 11.3, 38, 4, [62, 66, 69, 73], [81, 83, 85, 81, 78, 76]),
    (11.7, 17.0, 43, 4, [67, 71, 74, 78], [86, 83, 79, 83]),
    (17.0, 22.0, 40, 3, [64, 67, 71, 74], [83, 79, 76, 79]),
    (22.0, 25.0, 38, 4, [62, 66, 69, 73], [81, 78, 74]),
]
for (a, b, root, third, ch, mel) in SECT:
    nb = int((b - a) / BEAT)
    for k in range(nb):
        t = a + k * BEAT
        step = [0, third, 7, 5][k % 4]
        put(mus, bass(root + step + (12 if k % 8 == 7 else 0)), t, .7, -.1)
        if k % 2 == 1:
            put(mus, snap(.5), t, .5, .3); put(mus, brush(.2, .8), t, .5, .25)
        else:
            put(mus, brush(.14, .5), t + BEAT * .66, .35, .15)
        if k % 4 == 0:
            for j, m in enumerate(ch):
                put(mus, vibes(m, 2.0, .5), t + j * .03, .5, -.25 + j * .15)
        if k % 4 == 2:
            for j, m in enumerate(ch[1:]):
                put(mus, vibes(m, 1.0, .4), t + BEAT * .5 + j * .02, .45, .2)
    # flute melody on beats 3 of each bar
    for j, m in enumerate(mel):
        t = a + (2 + j * 2) * BEAT
        if t < b - .6: put(mus, flute(m, BEAT * 1.9, .35), t, .4, .35)
# closing chord on "Amor e caridade", big and left to ring
for j, m in enumerate([62, 66, 69, 73, 76]):
    put(mus, vibes(m, 4.4, .8), 25.66 + j * .045, .8, -.4 + j * .2)
put(mus, bass(38, 3.5, 1.0), 25.66, .8, 0); put(mus, flute(81, 3.8, .6), 25.7, .45, .3)

# silences: the music (and the room) stop before the turn and before the last chord
def gain_env(dips, fade=.06):
    e = np.ones(N)
    for a, b in dips:
        i, j = int(a * SR), int(b * SR); f = int(fade * SR)
        e[i:j] = 0; e[max(0, i - f):i] = np.linspace(1, 0, i - max(0, i - f)); e[j:j + f] = np.linspace(0, 1, len(e[j:j + f]))
    return e
SIL = [(11.3, 11.72), (25.05, 25.62)]
sil = gain_env(SIL)

# ---------------- foley from the page's events ----------------
for e in EV:
    t, k = e["t"], e["type"]
    if k == "stamp": put(fx, stamp(), t, 1.0, 0)
    elif k == "iris": put(fx, swoosh(.5, 900, 6000), t, .55, 0)
    elif k == "wipe": put(fx, swoosh(.55, 500, 3500), t, .6, 0)
    elif k == "title":
        put(fx, stamp(), .35, .8, -.2); put(fx, stamp(), .6, .8, .2)
    elif k == "pen": put(fx, pen(e["d"]), t, .55, -.2)
    elif k == "book": put(fx, book(), t, .8, .45)
    elif k == "ding": put(fx, ding(), t, .35, 0)
    elif k == "whoosh": put(fx, swoosh(.35, 600, 3000), t, .5, 0)
    elif k == "thump": put(fx, thump(110, 55, .3, .5), t, 1.0, .25)
    elif k == "coin": put(fx, coin(), t, .4, rng.uniform(-.2, .5))
    elif k == "bread": put(fx, bread(), t + .38, .8, .3)
    elif k == "pop": put(fx, pop(), t, .5, 0)

# ambience: brown-noise room tone + a clock tick on the grid, cut in the silences
br = lp(np.cumsum(rng.standard_normal(N)) / 600, 400, 1) if False else lp(rng.standard_normal(N), 350)
for c in (0, 1): amb[c][:] = br * .12
k = 0
while k * BEAT < DUR:
    put(amb, bp(rng.standard_normal(int(.012 * SR)), 2000, 5000) * np.exp(-tt(.012) / .003), k * BEAT, .05 if k % 2 else .035, -.7); k += 1
for c in (0, 1): amb[c][:] = amb[c] * sil

# ---------------- narration: compress, then place ----------------
dur = json.load(open(f"{HERE}/out/voice/dur.json")); starts = {"l0": .4, "l1": 5.6, "l2": 12.2, "l3": 17.1, "l4": 22.5}
tl = open(f"{HERE}/timeline.js").read()
import re
for m_ in re.finditer(r"(l\d): \{ t: ([0-9.]+)", tl): starts[m_.group(1)] = float(m_.group(2))
for lid, st in starts.items():
    w, sr = sf.read(f"{HERE}/out/voice/{lid}.wav"); w = w if w.ndim == 1 else w.mean(1)
    w = resample_poly(w, SR, sr)
    env = np.sqrt(lp(w ** 2, 25, 1) + 1e-9); gain = np.clip(.12 / env, .35, 2.5)   # gentle compression
    w = w * lp(gain, 12, 1); w /= max(1e-6, np.abs(w).max()); w *= .8
    put(vox, w, st, 1.0, 0)

# duck the music under the voice (about 8 dB)
act = np.abs(vox[0]) + np.abs(vox[1]); act = (lp(act, 8, 1) > .02).astype(float); duck = 1 - .6 * lp(act, 6, 1).clip(0, 1)

def rms(x): return np.sqrt(np.mean(x ** 2) + 1e-12)
vrms = rms(np.concatenate([vox[0][np.abs(vox[0]) > .01]]))
music_rms = rms(mus[0][(np.abs(mus[0]) > 1e-4) & (act < .5)])
scale = vrms * .45 / music_rms
mix = []
for c in (0, 1):
    x = mus[c] * scale * sil * duck + fx[c] * .5 + amb[c] * .35 * vrms + vox[c]
    mix.append(x)
mix = np.stack(mix, 1)
mix /= max(1e-6, np.abs(mix).max()) / .9
mix[-int(.6 * SR):] *= np.linspace(1, 0, int(.6 * SR))[:, None]
os.makedirs(f"{HERE}/out", exist_ok=True)
sf.write(f"{HERE}/out/mix.wav", mix.astype(np.float32), SR, subtype="PCM_16")
print("mix.wav", DUR, "s  voice rms", round(float(vrms), 3), "music scale", round(float(scale), 3))
