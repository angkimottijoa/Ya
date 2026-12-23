"""Noise that comes round again, for brushed strokes (tools/qi_rexform.py)."""
import numpy as np

ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))

def pnoise(x, y, per, seed):
    """Smooth noise that comes round again after `per` steps of x."""
    r = np.random.default_rng(seed).random((per, 64)); xi, yi = np.floor(x).astype(int), np.floor(y).astype(int); u, v = x - xi, y - yi; u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v); g = lambda a, b: r[(xi + a) % per, (yi + b) % 64]
    return (g(0, 0) * (1 - u) + g(1, 0) * u) * (1 - v) + (g(0, 1) * (1 - u) + g(1, 1) * u) * v
def mist(x, y, per, seed): return sum(pnoise(x * 2 ** o, y * 2 ** o + 7 * o, per * 2 ** o, seed + o) * 0.5 ** (o + 1) for o in range(4)) / 0.9375
