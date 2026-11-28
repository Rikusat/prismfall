from lab import run
from hits_gen import *
SEAL = "arcade-elimination-glass-grit-seal"; WIN = "window-glass-shatter"; JAR = "jar-shatter-on-tile"; GWC = "glass-wall-collapse"; ICE = "crevasse-ice-break"; CRACK = "armor-break-dry-crack-and-scrape"
S = {"name": "kill", "label": "撃破", "group": "hit", "pri": 2, "target_lufs": -19, "lpf_hz": 10000, "len_ms": 540,
     "jitter": {"pitch_pct": 1, "vol_db": 0.0}, "pick": "A", "cands": {}, "pick_why": "", "open": ""}
def qA(sg=0, wg=-5, lg=0, lf=(118, 176, 236), ld=46, ub=-3, ud=40, r1=-8, r2=-12, rd=170, wet=-12, L=545, harm=-8, ig=-10, post=None, wd=140, drive=0.0):
    lows = [{"role": "body", "syn": "sub", "f0": f, "decay_ms": ld, "len_ms": 240, "h2": 0.15, "attack_ms": 1.0, "off_ms": o, "gain_db": lg} for f, o in zip(lf, (0.5, 1.8, 3.0))]
    return {"layers": [
        {"role": "core", "src": SEAL, "trim_ms": [0, 291], "gain_db": sg},
        {"role": "core", "src": WIN, "trim_ms": [0, 520], "hpf": 2200, "decay_ms": wd, "gain_db": wg}]
        + lows + [
        {"role": "body", "syn": "sub", "f0": 62, "f1": 54, "glide_ms": 30, "decay_ms": ud, "len_ms": 200, "h2": 0.3, "drive": 0.5, "gain_db": ub},
        {"role": "body", "src": ICE, "trim_ms": [0, 300], "lpf": 400, "hold_ms": 20, "decay_ms": 50, "gain_db": ig},
        {"role": "top", "syn": "ring", "f": 2350, "ratios": [1.0, 1.34, 1.83, 2.41], "decay_ms": rd, "len_ms": 520, "spread": 0.03, "gain_db": r1},
        {"role": "top", "syn": "ring", "f": 3550, "ratios": [1.0, 1.21, 1.52], "decay_ms": rd * 0.8, "len_ms": 480, "off_ms": 20, "spread": 0.03, "gain_db": r2}],
        "room": {"t60_ms": 420, "wet_db": wet, "pre_ms": 12, "hpf": 500, "lpf": 7000},
        "bus": {"harm_db": harm, "len_ms": L, "gate_tail_ms": 25, "drive": drive}, "post": post or {}}
if __name__ == "__main__":
    run("qA", S, qA(), False)
    run("qA tops+4", S, qA(wg=-1, r1=-4, r2=-8), False)
