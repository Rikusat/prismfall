# -*- coding: utf-8 -*-
from vc import *
JAR = "jar-shatter-on-tile"; CRACK = "armor-break-dry-crack-and-scrape"; ICE = "crevasse-ice-break"; GWC = "glass-wall-collapse"; SWEEP = "low-sweep-into-black"; CANNON = "armored-arcade-cannon-low-report-and-hull-ring"
S = {"name": "killed", "label": "倒された", "group": "hit", "pri": 1, "target_lufs": -17, "lpf_hz": 6500, "len_ms": 600,
     "jitter": {"pitch_pct": 0, "vol_db": 0.0}, "pick": "A", "cands": {}, "pick_why": "", "open": ""}
def mk(kg=0.0, kf=(185, 250), klen=24, kfade=12, jg=-2.0, xg=-4.0, ng=-6.0, t0=105, ig=-6.0, lf=(176, 222, 268), lg=-3.0, md=120, mlen=86, mfade=40, la=6.0, sg=-3.0, sd=70, wg=-12.0, gg=-4.0,
       wet=-12.0, t60=500, L=600, harm=-4.0, drive=1.2, limit=9):
    knock = [{"role": "core", "syn": "sub", "f0": f, "decay_ms": 200, "len_ms": klen, "fade_out_ms": kfade, "h2": 0.2, "attack_ms": 0.8, "off_ms": 0.0, "gain_db": kg} for f in kf]
    lows = [{"role": "body", "syn": "sub", "f0": f, "decay_ms": md, "len_ms": mlen, "fade_out_ms": mfade, "h2": 0.15, "attack_ms": la, "off_ms": t0 + o, "gain_db": lg} for f, o in zip(lf, (0.5, 1.8, 3.0))]
    return {"layers": [
        {"role": "core", "src": JAR, "trim_ms": [0, 440], "lpf": 7000, "fade_out_ms": 60, "gain_db": jg},
        {"role": "core", "src": CRACK, "trim_ms": [0, 300], "lpf": 6000, "fade_out_ms": 60, "gain_db": xg},
        {"role": "core", "src": CANNON, "trim_ms": [0, 30], "hpf": 250, "lpf": 5000, "decay_ms": 8, "fade_out_ms": 14, "gain_db": ng}]
        + knock + [
        {"role": "core", "src": ICE, "trim_ms": [60, 660], "lpf": 3000, "off_ms": t0 - 110 if t0 > 110 else 0, "fade_out_ms": 80, "gain_db": ig}]
        + lows + [
        {"role": "body", "syn": "sub", "f0": 58, "f1": 47.5, "glide_ms": 120, "decay_ms": sd, "len_ms": 380, "fade_out_ms": 60, "h2": 0.3, "drive": 0.5, "attack_ms": 8.0, "off_ms": t0, "gain_db": sg},
        {"role": "body", "src": SWEEP, "trim_ms": [90, 560], "lpf": 500, "off_ms": t0 + 30, "fade_in_ms": 40, "fade_out_ms": 80, "gain_db": wg},
        {"role": "top", "src": GWC, "trim_ms": [2, 480], "hpf": 1800, "decay_ms": 150, "off_ms": t0 - 10, "fade_out_ms": 60, "gain_db": gg}],
        "room": {"t60_ms": t60, "wet_db": wet, "pre_ms": 14, "hpf": 400, "lpf": 5000},
        "bus": {"harm_db": harm, "len_ms": L, "gate_tail_ms": 60, "drive": drive}, "post": {"limit_max_db": limit}}
def extra(y, m):
    fl = 20 * np.log10(np.maximum(W.rms_flow(y, 44100, 0.010), 1e-6))
    head = float(fl[0:2].max()); hill = float(fl[6:].max()); dip = float(fl[3:9].max()); 
    return dict(head=head, hill=hill, dip=dip, hill_at=10.0 * (6 + int(np.argmax(fl[6:]))), flow=fl)
def ev(p):
    R, wc, sc, ys = ev3(S, mk(**p), 1)
    m, b = R[0]
    e = extra(ys[0], m)
    w2 = []
    if m["rise_ms"] > 8: w2.append("W2 rise %.1f" % m["rise_ms"])
    if m["punch_db"] < -11: w2.append("W2 punch %.1f" % m["punch_db"])
    return m, b, e, w2, ys[0]
def show(tag, m, b, e, w2):
    print("%-22s F%d | low %.2f sub %.2f pun %.2f rise %.1f pk@%.0f | head %.1f dip %.1f hill %.1f@%.0f (head-hill %.1f) | t20 %.0f lt20 %.0f | FILE low %.2f pun %.2f lufs %.2f tp %.1f | sd %.1f harm %.1f sub%% %.0f pure %.2f b20 %d br %.1f | %s %s %s" % (
        tag, len(b) + len(m["cfail"]) + len(w2), m["low_db"], m["sub_db"], m["punch_db"], m["rise_ms"], m["peak_at_ms"], e["head"], e["dip"], e["hill"], e["hill_at"], e["head"] - e["hill"], m["t20_ms"], m["low_t20_ms"],
        m["file_low_db"], m["file_punch_db"], m["file_lufs"], m["am"]["tpeak"], m["small_drop"], m["harm_db"], m["sub_pct"], m["pure"], m["bands20"], m["bright_pct"], [x[2] for x in b], m["cfail"], w2))
    sys.stdout.flush()
def score(m, b, e, w2):
    hard = len(b) + len(m["cfail"]) + len(w2)
    bad = max(0, -11.8 - m["low_db"]) * 10 + max(0, -15.8 - m["sub_db"]) * 6 + max(0, 1.3 - (e["head"] - e["hill"])) * 8 + max(0, m["peak_at_ms"] - 15) * 0.5 + max(0, m["rise_ms"] - 6)
    bad += max(0, 220 - m["t20_ms"]) / 10 + max(0, m["t20_ms"] - 420) / 10 + max(0, -2.7 - m["small_drop"]) * 5 + max(0, -5 - m["harm_db"]) * 2 + max(0, m["pure"] - 0.36) * 10
    bad += max(0, abs(m["file_lufs"] + 17) - 0.3) * 5 + max(0, m["am"]["tpeak"] + 1.15) * 10 + max(0, e["dip"] - (e["head"] - 6)) * 1.0 + max(0, m["sub_pct"] - 50) * 0.5 + max(0, 3.5 - m["bright_pct"]) * 2
    bad += max(0, -18.5 - min(m["oct_db"][0:7])) + max(0, (e["head"] - e["hill"]) - 3.0) * 2 + max(0, abs(e["hill_at"] - 120) - 30) / 10
    return (round(hard * 10 + bad, 3), round(-m["low_db"], 3))
if __name__ == "__main__":
    for tag, k in (("base", {}), ("kg+3", dict(kg=3, jg=0)), ("kg+3 drive2", dict(kg=3, jg=0, drive=2.0))):
        m, b, e, w2, y = ev(k); show(tag, m, b, e, w2)
        print("   flow:", " ".join("%.0f" % v for v in e["flow"][:40]))
