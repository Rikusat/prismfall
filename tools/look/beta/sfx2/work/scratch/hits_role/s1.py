from lab import run
from hits_gen import *
ROCK = "rock-pile-impact"; CAIRN = "stone-cairn-first-piece-gives-way"; BRICK = "brick-surface-hit-by-arcade-projectile"; TILE = "roof-tile-breaking-over-planks"
GGS = "glass-guard-screen-hard-impact-and-scatter"; JAR = "jar-shatter-on-tile"; WIN = "window-glass-shatter"; CBLAST = "compact-blast"; SCB = "arcade-scatter-blast"
CONCRETE = "concrete-fountain-rim-hard-impact-and-scatter"; CLAY = "clay-brick-corner-hard-impact-and-scatter"; ICB = "indoor-concussion-blast"
S = {"name": "hit_surface", "label": "面に当たった", "group": "hit", "pri": 3, "target_lufs": -26, "lpf_hz": 10000, "len_ms": 230,
     "jitter": {"pitch_pct": 4, "vol_db": 1.0}, "variants": 3, "world": {"near_m": 12, "far_m": 70}, "pick": "A", "cands": {}, "pick_why": "", "open": ""}
def sA(rg=0, rp=-7, bg=-2, bl=300, bh=22, bd=24, sg=-9, gg=-9, kg=-14, wet=-14, L=236, harm=-8, rd=40, t60=220):
    return {"layers": [
        {"role": "core", "src": ROCK, "var": [CAIRN, TILE], "trim_ms": [0, 200], "pitch_st": rp, "decay_ms": rd, "gain_db": rg},
        {"role": "body", "src": CBLAST, "var": [SCB, CONC], "trim_ms": [0, 150], "lpf": bl, "hold_ms": bh, "decay_ms": bd, "gain_db": bg},
        {"role": "body", "syn": "sub", "f0": 66, "f1": 58, "glide_ms": 25, "decay_ms": 28, "len_ms": 130, "h2": 0.3, "drive": 0.5, "gain_db": sg},
        {"role": "top", "src": GGS, "trim_ms": [33, 260], "hpf": 1800, "decay_ms": 70, "gain_db": gg},
        {"role": "top", "syn": "crackle", "rate": 260, "band": [2500, 8000], "decay_ms": 70, "len_ms": 200, "off_ms": 12, "gain_db": kg}],
        "room": {"t60_ms": t60, "wet_db": wet, "pre_ms": 10, "hpf": 400, "lpf": 5500},
        "bus": {"harm_db": harm, "len_ms": L, "gate_tail_ms": 20}, "post": {}}
if __name__ == "__main__":
    run("sA", S, sA(), True)
    run("sA rp-12", S, sA(rp=-12), False)
