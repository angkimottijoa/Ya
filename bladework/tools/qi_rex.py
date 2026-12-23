"""The sword qi of Rex's Masterworks (렉스의 명작의 검기): seven, one to each weapon. Their ideas began with the qi swords (tools/qi_*.py), two and two;
each is drawn for itself now, in the shape its own weapon would cut, by tools/qi_rexform.py. Here is what they do.

    python3 tools/qiwarp.py out.png rex_tide rex_ice ...
"""
from qiart import register, piece

def drawn(q): import qi_rexform; return qi_rexform.strip(q["name"], q["N"])          # (the picture that stands across its way; the cuts themselves: qiwarp.bend)


NAMES = {"rex_tide": ("#cdeee6", "#146ca8", "#0a1c3c"), "rex_ice": ("#e2f6fb", "#74b4e6", "#20509e"), "rex_star": ("#fbe8a8", "#8262e0", "#1c0f4e"), "rex_judge": ("#ffeca8", "#f0ac30", "#7a4412"),
         "rex_night": ("#e03a44", "#6a4488", "#0e0716"), "rex_levi": ("#d2ee8c", "#3aa070", "#0c4038"), "rex_drake": ("#fcc860", "#e03038", "#24040a")}
for n_, (life, length, beh, H_) in {
        "rex_tide": (1.1, 4.4, {"b": "multi", "layout": [[-1.0, 0, 0.92, -15, 0], [0, 0, 1.08, 0, 1], [1.0, 0, 0.92, 15, 2]], "fin": {"b": "ground", "speed": 13, "range": 12}}, 60),
        "rex_ice": (1.1, 4.2, {"b": "echo", "ticks": 7, "fin": {"b": "fall", "count": 7, "height": 7}}, 52),
        "rex_star": (0.55, 4.4, {"b": "beam", "range": 16, "fin": {"b": "beam", "range": 20, "great": True}}, 56),
        "rex_judge": (1.1, 4.8, {"b": "stay", "fin": {"b": "ground", "speed": 12, "range": 11}}, 60),
        "rex_night": (1.1, 4.0, {"b": "echo", "ticks": 6, "fin": {"b": "multi", "layout": [[0, 0, 1.15, 0, 0], [-0.8, 0, 0.9, -34, 2], [0.8, 0, 0.9, 34, 4], [0, 0.2, 1.0, 68, 6]]}}, 52),
        "rex_levi": (0.9, 3.4, {"b": "multi", "layout": [[-0.9, 0, 1.0, -20, 0], [0.9, 0, 1.0, 20, 1]], "fin": {"b": "boomerang", "speed": 15, "range": 8}}, 44),
        "rex_drake": (1.1, 4.6, {"b": "stay", "fin": {"b": "fly", "speed": 16, "range": 13, "pierce": 4}}, 60)}.items():
    register(n_, drawn, 112, 42, 12, V=1, face="along", life=life, length=length, material="blend", beh=beh, icon=NAMES[n_], module="qi_rex")

# what flies on from them
from qi_rexform import bird_bit, flake_bit, TIDE, ICE, LEVI, INKB, PALE, HOT, VOW, OATH, rgb
for n_, p_, f_, k_ in (
        ("rex_night", "crow", bird_bit((.045, .035, .055), (.12, .09, .14), 1.15), dict(W=24, N=10, V=2, count=3, size=(0.30, 0.48), life=(0.9, 1.5), speed=(3.5, 6), gravity=-0.8, drag=0.5, spread=0.5, stagger=6)),
        ("rex_tide", "plover", bird_bit(INKB, PALE), dict(W=24, N=8, V=2, count=1, size=(0.22, 0.32), life=(0.9, 1.4), speed=(4, 6.5), gravity=-1.2, drag=0.4, spread=0.4, stagger=6)),
        ("rex_tide", "drop", flake_bit(TIDE[:5], None, 0.45), dict(W=8, N=8, V=2, count=7, size=(0.05, 0.11), life=(0.4, 0.7), speed=(3, 6), gravity=9.0, drag=0.6, spread=0.5)),
        ("rex_star", "sliver", flake_bit(VOW[:4], OATH, 0.16), dict(W=16, N=8, V=2, count=0, size=(0.08, 0.18), life=(0.4, 0.8), speed=(1, 3), gravity=0.5, drag=1.6, spread=0.5)),
        ("rex_ice", "shard", flake_bit(ICE[:6], (1, 1, 1), 0.30), dict(W=16, N=8, V=2, count=6, size=(0.10, 0.22), life=(0.5, 0.9), speed=(2, 5), gravity=6.0, drag=0.8, spread=0.4)),
        ("rex_judge", "slab", flake_bit(rgb("8a7044", "4a3a28", "2c241e", "1b1714", "110f0e"), HOT, 0.75), dict(W=16, N=8, V=3, count=7, size=(0.12, 0.30), life=(0.6, 1.0), speed=(3, 7), gravity=11.0, drag=0.4, spread=0.6)),
        ("rex_levi", "scale", flake_bit(LEVI[1:6], None, 0.66), dict(W=16, N=8, V=2, count=4, size=(0.09, 0.17), life=(0.5, 0.8), speed=(2.5, 5), gravity=4.0, drag=1.0, spread=0.5)),
        ("rex_drake", "ash", flake_bit(rgb("6b2c1a", "2a1412", "1a0f10", "120b0c"), (0.92, 0.55, 0.26), 0.7), dict(W=16, N=8, V=3, count=8, size=(0.09, 0.20), life=(0.8, 1.4), speed=(1.5, 4), gravity=-0.9, drag=1.2, spread=0.6))):
    w_ = k_.pop("W"); piece(n_, p_, f_, w_, w_, **k_)
