"""Sound effects for the elemental weapons, synthesised from scratch (no recordings): shaped and filtered noise,
sine chirps and decaying partials. Writes RP/sounds/bw/el_<name><n>.ogg; build.py groups them into bw.el_<name>.

    python3 tools/synth.py          # regenerate (needs ffmpeg)
"""
import os, subprocess, tempfile, wave
import numpy as np

SR = 44100
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "RP", "sounds", "bw")

def t_(dur): return np.arange(int(SR * dur)) / SR
def white(n, rng): return rng.standard_normal(n)
def band(x, lo, hi):
    """Brick-wall band-pass in the frequency domain; lo/hi may be arrays over time only via `sweep`."""
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    edge = lambda c, w: 1 / (1 + np.exp(-(f - c) / max(1.0, w)))
    X *= edge(lo, lo * 0.15 + 5) * (1 - edge(hi, hi * 0.12 + 5))
    return np.fft.irfft(X, len(x))
def sweep(x, lo0, hi0, lo1, hi1, pieces=24):
    """A band-pass whose band moves from (lo0, hi0) to (lo1, hi1): overlapping windows, each filtered on its own."""
    n = len(x); out = np.zeros(n); hop = n // pieces + 1; win = hop * 2
    for i in range(pieces + 1):
        a = max(0, i * hop - hop); b = min(n, a + win)
        if b - a < 64: continue
        u = i / pieces; w = np.hanning(b - a)
        out[a:b] += band(x[a:b] * w, lo0 + (lo1 - lo0) * u, hi0 + (hi1 - hi0) * u)
    return out
def env(n, attack, decay, hold=0.0):
    t = np.arange(n) / SR
    return np.clip(t / max(1e-4, attack), 0, 1) * np.exp(-np.clip(t - attack - hold, 0, None) / decay)
def chirp(dur, f0, f1, decay):
    t = t_(dur); f = f0 + (f1 - f0) * (t / dur)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / decay) * np.clip(t / 0.004, 0, 1)
def place(buf, x, at, gain=1.0):
    i = int(at * SR); x = x[:max(0, len(buf) - i)]
    buf[i:i + len(x)] += x * gain

# ---------------------------------------------------------------- water
def splash(rng):
    n = int(SR * 0.6); x = band(white(n, rng), 500, 7000) * env(n, 0.006, 0.11)
    x += band(white(n, rng), 150, 900) * env(n, 0.02, 0.2) * 0.7                       # the body of water
    for _ in range(rng.integers(4, 8)):                                                 # droplets and bubbles after it
        f = rng.uniform(380, 900); place(x, chirp(0.05, f, f * rng.uniform(1.4, 2.0), 0.02), rng.uniform(0.08, 0.45), 0.35)
    return x
def swish(rng):                                                                         # a blade drawn through water
    n = int(SR * 0.32); x = sweep(white(n, rng), 300, 1500, 900, 5000) * np.sin(np.pi * np.arange(n) / n) ** 1.5
    place(x, chirp(0.04, 500, 950, 0.02), 0.2, 0.25)
    return x
def bubble(rng):
    x = np.zeros(int(SR * 0.5))
    for i in range(rng.integers(5, 9)):
        f = rng.uniform(300, 800); place(x, chirp(0.06, f, f * rng.uniform(1.5, 2.2), 0.022), i * 0.05 + rng.uniform(0, 0.04), rng.uniform(0.5, 1))
    return x
def wave_roll(rng):                                                                     # a swell that builds and breaks
    n = int(SR * 1.5); t = np.arange(n) / SR
    x = sweep(white(n, rng), 80, 600, 200, 2600) * np.clip(t / 0.9, 0, 1) ** 1.6 * np.exp(-np.clip(t - 1.0, 0, None) / 0.2)
    crash = band(white(n, rng), 600, 9000) * np.clip((t - 0.85) / 0.05, 0, 1) * np.exp(-np.clip(t - 0.9, 0, None) / 0.22)
    return x + crash * 0.9
def geyser(rng):                                                                        # water driven upward, then raining back
    n = int(SR * 1.1); t = np.arange(n) / SR
    x = sweep(white(n, rng), 200, 1200, 1500, 9000) * env(n, 0.03, 0.3, 0.15)
    x += band(white(n, rng), 60, 220) * env(n, 0.01, 0.12) * 1.2
    for _ in range(10): place(x, chirp(0.04, rng.uniform(500, 1100), rng.uniform(900, 1800), 0.015), rng.uniform(0.45, 1.0), 0.22)
    return x
def roar(rng):                                                                          # the water dragon: a growl inside a rush of water
    n = int(SR * 1.5); t = np.arange(n) / SR
    growl = sweep(np.cumsum(white(n, rng)) * 0.02 + white(n, rng) * 0.3, 140, 900, 60, 420)
    growl *= (0.55 + 0.45 * np.sin(2 * np.pi * (31 - 9 * t) * t) ** 2) * env(n, 0.06, 0.55, 0.25)       # a rattle that slows as it dies
    voice = np.sin(2 * np.pi * np.cumsum(150 * np.exp(-t / 0.9) + 55) / SR) * env(n, 0.08, 0.5, 0.2) * 0.5
    rush = sweep(white(n, rng), 500, 3000, 1200, 7000) * env(n, 0.1, 0.5, 0.2) * 0.45
    return growl / (np.abs(growl).max() + 1e-9) + voice + rush
# ---------------------------------------------------------------- fire
def crackles(n, rng, rate):
    x = np.zeros(n)
    for _ in range(int(rate * n / SR)):
        i = rng.integers(0, n - 200); L = rng.integers(20, 120)
        x[i:i + L] += band(white(L, rng), 1500, 9000) * np.exp(-np.arange(L) / (L * 0.3)) * rng.uniform(0.3, 1)
    return x
def flame(rng):                                                                         # a gust of flame
    n = int(SR * 0.55); x = sweep(white(n, rng), 120, 900, 60, 500) * env(n, 0.04, 0.16)
    return x + crackles(n, rng, 30) * 0.35 * env(n, 0.02, 0.25)
def fireblast(rng):                                                                     # the burst: a thump, a roar, crackling after
    n = int(SR * 1.3); t = np.arange(n) / SR
    x = np.sin(2 * np.pi * np.cumsum(70 * np.exp(-t / 0.25) + 32) / SR) * np.exp(-t / 0.22) * 1.2
    x += sweep(white(n, rng), 100, 1800, 60, 500) * env(n, 0.015, 0.3)
    return x + crackles(n, rng, 45) * 0.4 * env(n, 0.1, 0.5)
def burning(rng):
    n = int(SR * 0.8); return band(white(n, rng), 80, 500) * 0.35 * np.sin(np.pi * np.arange(n) / n) + crackles(n, rng, 55) * 0.6
# ---------------------------------------------------------------- lightning
def zap(rng):                                                                           # a buzzing snap of electricity
    n = int(SR * 0.22); t = np.arange(n) / SR; f = rng.uniform(90, 140)
    buzz = np.sign(np.sin(2 * np.pi * f * t)) * np.sign(np.sin(2 * np.pi * f * 7.3 * t + 1))
    x = band(buzz + white(n, rng) * 0.8, 900, 9000) * env(n, 0.002, 0.06)
    gate = (np.sin(2 * np.pi * rng.uniform(45, 80) * t) > -0.2).astype(float)            # stuttering
    return x * (0.4 + 0.6 * gate)
def thunder(rng):                                                                       # the crack, then the rumble rolling away
    n = int(SR * 1.9); t = np.arange(n) / SR
    crack = band(white(n, rng), 700, 12000) * np.exp(-t / 0.035) * 1.6
    crack += band(white(n, rng), 300, 5000) * np.exp(-np.clip(t - 0.05, 0, None) / 0.09) * (t > 0.05) * 0.8
    rumble = band(np.cumsum(white(n, rng)) * 0.02, 35, 260)
    rumble *= env(n, 0.03, 0.55) * (0.6 + 0.4 * np.sin(2 * np.pi * 3.1 * t + rng.uniform(0, 6)) ** 2)
    return crack + rumble / (np.abs(rumble).max() + 1e-9) * 1.1
# ---------------------------------------------------------------- ice
def partials(dur, freqs, decay, rng):
    t = t_(dur); x = np.zeros(len(t))
    for f in freqs: x += np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) * np.exp(-t / (decay * rng.uniform(0.5, 1.3))) * rng.uniform(0.4, 1)
    return x * np.clip(t / 0.002, 0, 1)
def ice_form(rng):                                                                      # ice creaking into being: a crunch and a ring
    n = int(SR * 0.6); x = np.zeros(n)
    place(x, band(white(int(SR * 0.12), rng), 1200, 7000) * env(int(SR * 0.12), 0.003, 0.03), 0, 0.9)
    place(x, partials(0.55, rng.uniform(2200, 6500, 6), 0.11, rng), 0.01, 0.5)
    for k in range(4): place(x, band(white(900, rng), 2000, 9000) * np.exp(-np.arange(900) / 180), 0.05 + k * rng.uniform(0.04, 0.08), 0.5)
    return x
def shatter(rng):                                                                       # everything breaking at once, pieces falling
    n = int(SR * 1.0); x = np.zeros(n)
    place(x, band(white(int(SR * 0.2), rng), 1500, 12000) * env(int(SR * 0.2), 0.002, 0.05), 0, 1.3)
    for _ in range(26):
        f = rng.uniform(2500, 9000); place(x, partials(0.12, [f, f * rng.uniform(1.3, 1.9)], 0.03, rng), rng.uniform(0, 0.7) ** 1.5 * 0.9, rng.uniform(0.15, 0.6))
    return x
def chill(rng):                                                                         # a breath of cold: airy, with a faint shimmer
    n = int(SR * 0.45); x = sweep(white(n, rng), 2500, 9000, 1200, 5000) * np.sin(np.pi * np.arange(n) / n) ** 2 * 0.7
    place(x, partials(0.4, rng.uniform(3000, 7000, 4), 0.09, rng), 0.03, 0.25)
    return x

SOUNDS = {   # name: (maker, variants)
    "splash": (splash, 3), "swish": (swish, 3), "bubble": (bubble, 3), "wave": (wave_roll, 2), "geyser": (geyser, 2), "roar": (roar, 2),
    "flame": (flame, 3), "fireblast": (fireblast, 2), "burning": (burning, 2),
    "zap": (zap, 3), "thunder": (thunder, 2),
    "ice": (ice_form, 3), "shatter": (shatter, 2), "chill": (chill, 3),
}

def main():
    os.makedirs(ROOT, exist_ok=True)
    for name, (make, count) in SOUNDS.items():
        for i in range(count):
            x = make(np.random.default_rng(hash((name, i)) % (2 ** 32) if False else (sum(map(ord, name)) * 131 + i)))
            n = len(x); fade = int(SR * 0.012); x[-fade:] *= np.linspace(1, 0, fade)        # no click at the end
            x = x / (np.abs(x).max() + 1e-9) * 0.89
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp: path = tmp.name
            with wave.open(path, "wb") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype("<i2").tobytes())
            out = os.path.join(ROOT, f"el_{name}{i + 1}.ogg")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-c:a", "libvorbis", "-q:a", "4", "-bitexact", "-map_metadata", "-1", out], check=True)
            os.remove(path)
    print("synthesised", sum(c for _, c in SOUNDS.values()), "sounds ->", os.path.normpath(ROOT))

if __name__ == "__main__":
    main()
