# -*- coding: utf-8 -*-
"""1 つの音の直しの候補を書き出して、その音の線（W1・W2・W4・W8・W9・W10）の余白を版 3 つの最小で並べる。
  py -3 -X utf8 opt_one.py <名前> <候補.json>   候補 = {"札": [[層, キー, 値], …], …}（fix_r2_try.py と同じ書き方）
"""
import copy
import json
import os
import shutil
import subprocess
import sys

REPO = "C:/Users/佐藤　陸/prismfall/prismfall"
SP = "C:/Users/佐藤　陸/AppData/Local/Temp/claude/dc90ace8c32ba409/ad2869fa-7737-4e8e-95cf-745a2cbd6296/scratchpad"
sys.path.insert(0, REPO + "/tools/audio")
import xgear_sfx_weight as W  # noqa: E402

LINES = {  # 名前: (low, sub, punch or None, t20 lo, t20 hi, rate or None, depth line)
    "hit_taken": (-13, -18, -11, 90, 260, 6, 14),
    "shot_defender": (-13, -18, -11, 150, 400, 1.25, 20),
    "shot_operator": (-15, -20, -11, 150, 400, 1.0, 20),
    "shot_assault": (-16, -22, -11, 60, 160, 8, 14),
    "hit_dealt": (-16, -22, -11, 90, 260, 8, 14),
    "hit_surface": (-18, -26, -11, 90, 260, None, 14),
    "kill": (-14, -20, -11, 200, 450, None, 14),
    "ray_land": (-11, -14, -9, 300, 99999, None, 14),
}
name = sys.argv[1]
cands = json.load(open(sys.argv[2], encoding="utf-8"))
VS = sys.argv[3].split(",") if len(sys.argv) > 3 else []
import numpy as np  # noqa: E402
import xgear_sfx_analyze as A  # noqa: E402
NEW2 = REPO + "/assets/audio/cc/new2"
def _sim(px, pz):
    yx, fx = A.load(px); yz, fz = A.load(pz)
    return float(np.corrcoef(A.mel_profile(yx, fx), A.mel_profile(yz, fz))[0, 1]), float(np.corrcoef(A.env600(yx, fx), A.env600(yz, fz))[0, 1])
specs = json.load(open(REPO + "/data/audio/cc_sfx_specs2.json", encoding="utf-8"))
env = dict(os.environ)
env["PATH"] = "C:/Program Files/nodejs;" + env.get("PATH", "")
lo_, sub_, pu_, t20a, t20b, rate, dline = LINES[name]
rows = []
for tag, ops in cands.items():
    S = copy.deepcopy(specs)
    s = [x for x in S["sounds"] if x["name"] == name][0]
    c = s["cands"][s["pick"]]
    for where, key, val in ops:
        if where == "bus":
            c.setdefault("bus", {})[key] = val
        elif where == "room":
            c.setdefault("room", {})[key] = val
        elif where == "+":
            c["layers"].append(val)
        elif where == "spec":
            s[key] = val
        else:
            L = c["layers"][int(where)]
            if val is None:
                L.pop(key, None)
            else:
                L[key] = val
    d = os.path.join(SP, "opt", name, tag)
    if os.path.isdir(d):
        shutil.rmtree(d)
    os.makedirs(d)
    sp = os.path.join(d, "specs.json")
    json.dump(S, open(sp, "w", encoding="utf-8"), ensure_ascii=False)
    r = subprocess.run([sys.executable, "-X", "utf8", REPO + "/tools/audio/xgear_sfx_render2.py", "--specs", sp, "--out", d, "--only", name], capture_output=True, text=True, encoding="utf-8", env=env)
    if r.returncode != 0:
        print("🔴", tag, r.stdout[-600:])
        continue
    jit = s.get("jitter") or {}
    mins = {}
    vals = {}
    for suf in ("", "_b", "_c"):
        p = os.path.join(d, name + suf + ".wav")
        if not os.path.isfile(p):
            continue
        y, fs = W.load(p, norm=-20.0)
        m = W.measure(y, fs, name)
        _tot = float((y * y).sum())
        _b = lambda lo, hi: 100.0 * float((W.band(y, fs, lo, hi) ** 2).sum()) / max(_tot, 1e-20)  # noqa: E731
        m["harsh_pct"], m["high_pct"] = _b(2000, 5000), _b(5000, None)
        mg = {"low": m["low_db"] - lo_, "sub": m["sub_db"] - sub_, "t20a": m["t20_ms"] - t20a, "t20b": t20b - m["t20_ms"],
              "small": m["small_drop"] + 3, "harm": m["harm_db"] + 7, "sub%": 55 - m["sub_pct"], "harsh": 45 - m["harsh_pct"], "high": 15 - m["high_pct"]}
        if pu_ is not None:
            mg["punch"] = m["punch_db"] - pu_
        if name.startswith(("shot_", "hit_", "kill")):
            mg["rise"] = 8 - m["rise_ms"]
            mg["pure"] = 0.40 - m["pure"]
            mg["sweep"] = 0.35 - m["sweep_oct"]
        if rate:
            _, T = W.train(y, fs, rate, float(jit.get("pitch_pct", 4)), float(jit.get("vol_db", 1)))
            one = W.lufs_k(y, fs)
            mg["train"] = 3.0 - (T["train_lufs"] - one)
            mg["depth"] = T["train_depth_db"] - dline
        yf, _ = W.load(p)
        mf = W.measure(yf, fs, "f")
        vals[suf or "_a"] = (m["low_db"], m["punch_db"], m["small_drop"], m["pure"], mf["low_db"], mf["punch_db"], m["bright_pct"])
        for k, v in mg.items():
            mins[k] = min(mins.get(k, 99), v)
    scale = {"pure": 20.0, "sweep": 10.0, "t20a": 0.05, "t20b": 0.05, "sub%": 0.25, "harsh": 0.25, "high": 0.5}
    worst = min(mins.items(), key=lambda kv: kv[1] * scale.get(kv[0], 1.0))
    sims = " ".join("%s r %.3f/%.3f" % ((v,) + _sim(os.path.join(d, name + ".wav"), os.path.join(NEW2, v + ".wav"))) for v in VS)
    rows.append((tag, worst, mins, vals.get("_a") + (sims,)))
for tag, worst, mins, va in sorted(rows, key=lambda r: -r[1][1] * {"pure": 20.0, "sweep": 10.0, "t20a": 0.05, "t20b": 0.05, "sub%": 0.25}.get(r[1][0], 1.0)):
    print("%-10s 最も薄い %-6s %+.2f | %s | 版a 形 low %.2f punch %.2f small %.2f pure %.2f / ファイル low %.2f punch %.2f / >2k %.1f%% | %s" % (
        tag, worst[0], worst[1], " ".join("%s %+.2f" % (k, v) for k, v in sorted(mins.items())), *va))
