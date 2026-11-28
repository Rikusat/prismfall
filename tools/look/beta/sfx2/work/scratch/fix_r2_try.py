# -*- coding: utf-8 -*-
"""第 2 ラウンドの直しの試しの台（リポジトリの new2 と設計は触らない）。
  py -3 -X utf8 fix_r2_try.py [mods.json]   … mods = {音の名前: [[層の番号 or "bus" or "spec", キー, 値], …]}（番号 = 今の候補の層・"+" = 層を足す）
"""
import copy
import json
import os
import shutil
import subprocess
import sys

REPO = "C:/Users/佐藤　陸/prismfall/prismfall"
SP = "C:/Users/佐藤　陸/AppData/Local/Temp/claude/dc90ace8c32ba409/ad2869fa-7737-4e8e-95cf-745a2cbd6296/scratchpad"
TRY = SP + "/fix_try"
sys.path.insert(0, REPO + "/tools/audio")
import xgear_sfx_burst2 as B2  # noqa: E402

mods = json.load(open(sys.argv[1], encoding="utf-8"))
specs = json.load(open(REPO + "/data/audio/cc_sfx_specs2.json", encoding="utf-8"))
if os.path.isdir(TRY):
    shutil.rmtree(TRY)
os.makedirs(TRY)
NEW2 = REPO + "/assets/audio/cc/new2"
for f in os.listdir(NEW2):
    if f.endswith(".wav"):
        shutil.copy(os.path.join(NEW2, f), TRY)
S = copy.deepcopy(specs)
by = {s["name"]: s for s in S["sounds"]}
for name, ops in mods.items():
    s = by[name]
    c = s["cands"][s["pick"]]
    for op in ops:
        where, key, val = op
        if where == "spec":
            s[key] = val
        elif where == "bus":
            c.setdefault("bus", {})
            if val is None:
                c["bus"].pop(key, None)
            else:
                c["bus"][key] = val
        elif where == "room":
            c.setdefault("room", {})[key] = val
        elif where == "post":
            if c.get("post") is None:
                c["post"] = {}
            c["post"][key] = val
        elif where == "+":
            c["layers"].append(val)
        elif where == "-":
            c["layers"].pop(int(key))
        else:
            L = c["layers"][int(where)]
            if val is None:
                L.pop(key, None)
            else:
                L[key] = val
sp = TRY + "/specs.json"
json.dump(S, open(sp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
env = dict(os.environ)
env["PATH"] = "C:/Program Files/nodejs;" + env.get("PATH", "")
names = ",".join(mods.keys())
r = subprocess.run([sys.executable, "-X", "utf8", REPO + "/tools/audio/xgear_sfx_render2.py", "--specs", sp, "--out", TRY, "--only", names],
                   capture_output=True, text=True, encoding="utf-8", env=env)
if r.returncode != 0:
    print("🔴 書き出し", r.stdout[-1500:], r.stderr[-1500:])
    sys.exit(1)
for tool, out in (("xgear_sfx_judge2.py", "j2"), ("xgear_sfx_judge1on2.py", "j1")):
    r = subprocess.run([sys.executable, "-X", "utf8", REPO + "/tools/audio/" + tool, "--dir", TRY, "--specs", sp, "--md", TRY + "/%s.md" % out, "--json", TRY + "/%s.json" % out],
                       capture_output=True, text=True, encoding="utf-8")
    print("%s rc=%d %s" % (tool, r.returncode, (r.stdout.strip().splitlines() or [""])[-1][:200]))
J2 = json.load(open(TRY + "/j2.json", encoding="utf-8"))
J1 = json.load(open(TRY + "/j1.json", encoding="utf-8"))
B0 = json.load(open(REPO + "/tools/look/beta/sfx2/r2/judge2_after.json", encoding="utf-8"))   # 前 = 第 2 ラウンドの直しの後（今の new2）
b0 = {r_["name"]: r_["m"] for r_ in B0["rows"]}
K = ["low_db", "sub_db", "punch_db", "rise_ms", "t20_ms", "low_t20_ms", "bright_pct", "harsh_pct", "harm_db", "small_drop", "sub_pct", "pure", "sweep_oct", "flat", "high_pct", "file_low_db", "file_punch_db", "file_lufs", "dur_ms", "train_gain_lu", "train_depth_db"]
for row in J2["rows"]:
    if row["name"] not in mods:
        continue
    m, o = row["m"], b0.get(row["name"], {})
    print("== %s" % row["name"])
    print("   " + "  ".join("%s %s→%s" % (k.replace("_db", "").replace("_ms", "").replace("_pct", "%"), ("%.2f" % o[k]) if isinstance(o.get(k), (int, float)) else "-", ("%.2f" % m[k]) if isinstance(m.get(k), (int, float)) else "-") for k in K))
    bad = [t for n, ok, t in row["res"] if not ok]
    if bad:
        print("   🔴 " + " / ".join(bad))
print("判定2 不合格 %s / 判定1 不合格 %s" % (J2["fails"], J1["fails"]))
for c in J2["cross"]:
    print("   %s %s %s" % (c[0], "✅" if c[1] else "🔴", c[2]))
for row in J1.get("rows", []):
    if row.get("bad"):
        print("   判定1 🔴 %s: %s" % (row.get("name"), " / ".join(str(b) for b in row["bad"])))
for c in J1.get("c8", []):
    print("   判定1 C8 🔴 %s" % (c,))
import numpy as np  # noqa: E402
import xgear_sfx_analyze as A  # noqa: E402
PAIRS = [("impact", "anchor_field"), ("mirage", "recovery_field"), ("hit_dealt", "hit_taken"), ("hit_dealt", "shot_assault"), ("hit_surface", "hit_dealt"), ("hit_taken", "shot_defender"), ("anchor_field", "recovery_field"), ("impact", "mirage"),
         ("impact", "recovery_field"), ("anchor_field", "mirage"), ("jam_pulse", "crystal_grow"), ("shot_defender", "shot_operator"), ("kill", "killed")]
def _sim(d, x, z):
    yx, fx = A.load(os.path.join(d, x + ".wav")); yz, fz = A.load(os.path.join(d, z + ".wav"))
    rs = float(np.corrcoef(A.mel_profile(yx, fx), A.mel_profile(yz, fz))[0, 1]); re_ = float(np.corrcoef(A.env600(yx, fx), A.env600(yz, fz))[0, 1])
    dr = max(len(yx) / fx, len(yz) / fz) / max(1e-6, min(len(yx) / fx, len(yz) / fz))
    return rs, re_, dr
for x, z in PAIRS:
    a0 = _sim(NEW2, x, z); a1 = _sim(TRY, x, z)
    print("   聞き分け %s ↔ %s: r_spec %.3f→%.3f・r_env %.3f→%.3f・長さの比 %.2f→%.2f" % (x, z, a0[0], a1[0], a0[1], a1[1], a0[2], a1[2]))
R = B2.run(TRY, 0.04)
for role, v in R.items():
    print("   連射 %s 始めの谷 最小 %.1f（線 %.0f）・撃ち直し（尾を 40 ms で消す）%s" % (role, v["start_spin_min"], v["line"], v["refire_min"]))
