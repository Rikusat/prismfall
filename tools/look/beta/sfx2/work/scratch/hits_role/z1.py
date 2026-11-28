from lab import run
from hits_gen import *
from q1 import SEAL, WIN, JAR, GWC, ICE, CRACK
SWEEP = "low-sweep-into-black"
S = {"name": "killed", "label": "倒された", "group": "hit", "pri": 1, "target_lufs": -17, "lpf_hz": 6500, "len_ms": 600,
     "jitter": {"pitch_pct": 0, "vol_db": 0.0}, "pick": "A", "cands": {}, "pick_why": "", "open": ""}
def zA(jg=-5, ig=0, it=60, t0=110, lg=-4, lf=(150, 198, 246), ld=60, sg=-3, sd=70, wg=-8, gg=-8, wet=-12, L=600, harm=-6, drive=0.8, post=None):
    lows = [{"role": "body", "syn": "sub", "f0": f, "decay_ms": ld, "len_ms": 300, "h2": 0.15, "attack_ms": 6.0, "off_ms": t0 + o, "gain_db": lg} for f, o in zip(lf, (0.5, 1.8, 3.0))]
    return {"layers": [
        {"role": "core", "src": JAR, "trim_ms": [0, 440], "lpf": 7000, "gain_db": jg},
        {"role": "core", "src": ICE, "trim_ms": [it, 660], "lpf": 3000, "gain_db": ig}]
        + lows + [
        {"role": "body", "syn": "sub", "f0": 58, "f1": 47.5, "glide_ms": 120, "decay_ms": sd, "len_ms": 380, "h2": 0.3, "drive": 0.5, "attack_ms": 8.0, "off_ms": t0, "gain_db": sg},
        {"role": "body", "src": SWEEP, "trim_ms": [90, 560], "lpf": 500, "off_ms": t0 + 30, "fade_in_ms": 40, "gain_db": wg},
        {"role": "top", "src": GWC, "trim_ms": [2, 480], "hpf": 1800, "decay_ms": 150, "off_ms": t0 - 10, "gain_db": gg}],
        "room": {"t60_ms": 500, "wet_db": wet, "pre_ms": 14, "hpf": 400, "lpf": 5000},
        "bus": {"harm_db": harm, "len_ms": L, "gate_tail_ms": 60, "drive": drive}, "post": post or {"limit_max_db": 9}}
if __name__ == "__main__":
    run("zA", S, zA(), False)
