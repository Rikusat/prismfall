# -*- coding: utf-8 -*-
"""C-4H 段 7（設計の役）: 参照を読んだ「画素の線」の道具（ref_seeded.py）を、設計の樹を框 ④ と同じ透視で描いた枚に回す
   = 参照（画素の線）と設計（画素の線）を同じ道具で読む。種 = 設計の軸を框へ写した先端と軸の 40% の点（道具の拾い方は参照と同じ）。
   比べる物: 画素の線で拾った角 対 設計の軸を写した角（道具の確かめ）/ 見える長い棘の数・包絡・先の高さ（参照と並べる数）。
   🔴 出力の枚は scratch だけ。py -3 -X utf8 sig_pixel.py <board dir> <段> <出力の頭（scratch）> [<ref_numbers.json>]"""
import json
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
for p in (os.path.join(HERE, "kit_new"), os.path.join(REPO, "tools", "c2n", "kit"), os.path.join(REPO, "tools")):
    if p not in sys.path:
        sys.path.insert(0, p)
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402
import crystal_gen2 as C2  # noqa: E402
import crystal_tree as CT  # noqa: E402

bdir, tier, outp = sys.argv[1], int(sys.argv[2]), sys.argv[3]
refp = sys.argv[4] if len(sys.argv) > 4 and sys.argv[4] else os.path.join(HERE, "ref_numbers.json")
PITCH_ARG = float(sys.argv[5]) if len(sys.argv) > 5 else None      # 框 ④ の上下°（既定 = 樹の 0.45 H を見る / 0 = 参照のように水平 = 先が框の上端に来る）
meta = json.load(open(os.path.join(bdir, "board.json"), encoding="utf-8"))
ped = [p for p in meta["peds"] if p["name"].endswith("_SW")][0]
iso = {i["name"].split("_", 1)[1]: i for i in meta["isles"]}["SW"]
H = CT.TIERS[tier]
zf, zt = ped["z0"], ped["z1"]
T = np.array([iso["x"], iso["y"], zt])
oct_l = CT.oct_local_poly(3.0)
cs, col, rec = CT.tree_local(H, oct_l, zf + CT.CLEAR_M - zt, zf - zt)
ws = [CT.place(c, T, 1.0) for c in cs]
# 框 ④（frames7.py と同じ）: 樹の軸から 1.8 H・入口の軸から 25° ずらす・目の高さ 1.9 m・樹の 0.45 H を見る
back = (iso["entry_heading"] + 180.0) % 360.0
D = 1.8 * H
a4 = math.radians(back + 25.0)
cam = np.array([iso["x"] + D * math.cos(a4), iso["y"] + D * math.sin(a4), zf + 1.9])
yaw = math.atan2(iso["y"] - cam[1], iso["x"] - cam[0])
pitch = math.atan2((zf + 1.2 + 0.45 * H) - cam[2], D) if PITCH_ARG is None else math.radians(PITCH_ARG)
f = np.array([math.cos(pitch) * math.cos(yaw), math.cos(pitch) * math.sin(yaw), math.sin(pitch)])
r = np.array([math.sin(yaw), -math.cos(yaw), 0.0])
u = np.cross(r, f)
W, Hh = 1280, 720                       # 参照の框と同じ大きさ
fx = (W / 2) / math.tan(math.radians(44.0))


def proj(P):
    v = np.atleast_2d(P) - cam[None, :]
    z = v @ f
    return np.stack([W / 2 + fx * (v @ r) / z, Hh / 2 - fx * (v @ u) / z], 1)


ONLY = [x for x in os.environ.get("SIGPX_ONLY", "").split(",") if x]      # 🔴 その結晶だけを描く（線の乗り移りを分ける・名前 = 種の名前）


def _nm(i, c):
    return "%s_%d" % (c["part"].replace("fan_", ""), i)


img = Image.new("L", (W, Hh), 0)
d = ImageDraw.Draw(img)
for i_, c in enumerate(ws):
    if ONLY and _nm(i_, c) not in ONLY:
        continue
    faces = C2.polyhedron(c["P"])
    for _fi, pts in faces:
        q = proj(pts + c["O"][None, :])
        d.polygon([tuple(x) for x in q], fill=255)
# 襟（盃と縁）も明るい物として描く（参照の襟の縁は明るい）
th = np.linspace(0, 2 * math.pi, 48)
for zz, rr_ in (() if ONLY else ((col["z_top"] - col["tube"], col["r_out"]), (col["z_bot"], col["r_cup_bot"]))):
    ring = np.stack([T[0] + rr_ * np.cos(th), T[1] + rr_ * np.sin(th), np.full(len(th), T[2] + zz)], 1)
    d.polygon([tuple(x) for x in proj(ring)], fill=255)
outp = outp + ("" if PITCH_ARG is None else "_p%g" % PITCH_ARG) + ("_only_" + "_".join(ONLY) if ONLY else "")
png = outp + "_T%d.png" % tier
img.convert("RGB").save(png)
Xc, Yp = proj(T)[0]
apex = proj(T + np.array([0.0, 0.0, H]))[0]
H_px = float(Yp - apex[1])
# 種 = 設計の軸（根元 O → 先）を写した先端と 40% の点（枠の内の物だけ）
seeds, ana = [], []
for i, c in enumerate(ws):
    if not str(c["part"]).startswith(("fan", "center")):
        continue
    tip = c["O"] + c["ax"] * c["L"]
    low = c["O"] + c["ax"] * (0.4 * c["L"])
    pt, pl = proj(tip)[0], proj(low)[0]
    if not (0 <= pt[0] < W and 0 <= pt[1] < Hh):
        continue
    name = _nm(i, c)
    if ONLY and name not in ONLY:
        continue
    seeds.append({"name": name, "tier": "fan" if c["part"] != "center" else "center", "tip": [float(pt[0]), float(pt[1])], "low": [float(pl[0]), float(pl[1])], "half": 25, "tol": 8})
    ana.append({"name": name, "part": c["part"], "ang": math.degrees(math.atan2(pt[0] - pl[0], pl[1] - pt[1])), "tip_h": float((Yp - pt[1]) / H_px)})
sp = outp + "_T%d_seeds.json" % tier
json.dump(seeds, open(sp, "w", encoding="utf-8"), indent=1)
res = subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "ref_seeded.py"), png, sp, "95", "%.2f" % Xc, "%.2f" % Yp, outp + "_T%d_seeded" % tier],
                     capture_output=True, text=True, encoding="utf-8", errors="replace")
meas = {q["name"]: q for q in json.load(open(outp + "_T%d_seeded.json" % tier, encoding="utf-8"))["spikes"] if q.get("ok")}
L = ["[SIG-PIXEL] 段 %d（H %.0f m）: 框 ④ の透視（カメラ (%.1f, %.1f, %.2f)・向き %.1f°・上下 %+.1f°・1280 × 720・画角 88°）で樹を白で描き、参照と同じ画素の道具（ref_seeded.py・L > 95）で読んだ。台座の上面 (%.1f, %.1f)・H = %.0f px（参照 371 px）" % (
    tier, H, cam[0], cam[1], cam[2], math.degrees(yaw) % 360.0, math.degrees(pitch), Xc, Yp, H_px)]
dev = []
rows = []
for a in ana:
    m = meas.get(a["name"])
    if not m:
        rows.append((a["name"], a["ang"], None, None, None))
        continue
    dang = m["ang_deg"] - a["ang"]
    dev.append(abs(dang))
    rows.append((a["name"], a["ang"], m["ang_deg"], m["len_axis_px"] / H_px, m["tip_h_px"] / H_px))
L.append("  道具の確かめ: 画素の線で拾った角 − 設計の軸を写した角 = 平均 %.2f°・最大 %.2f°（%d 本）・拾えなかった種 %d" % (
    float(np.mean(dev)) if dev else -1, float(np.max(dev)) if dev else -1, len(dev), sum(1 for r_ in rows if r_[2] is None)))
longs = sorted([r_ for r_ in rows if r_[2] is not None and r_[3] >= 0.55 and abs(r_[2]) >= 3.0 and not r_[0].startswith("center")], key=lambda q: q[2])
distinct = []
for q in longs:
    if not distinct or abs(q[2] - distinct[-1][2]) > 3.0:
        distinct.append(q)
ref = json.load(open(refp, encoding="utf-8"))
env = max([abs(q[2]) for q in longs] + [0.0])
outer_tip = [q[4] for q in rows if q[2] is not None and q[0].startswith("outer")]
L.append("  画素の線で読んだ設計: 長い棘（軸から ≥ 0.55 H）の別の向き %d（%s）・包絡 %.1f°・外の群の先の高さ %.2f〜%.2f H" % (
    len(distinct), " ".join("%+.0f" % q[2] for q in distinct), env, min(outer_tip) if outer_tip else -1, max(outer_tip) if outer_tip else -1))
L.append("  参照（同じ道具）: 長い棘 %d（%s）・包絡 %.1f°・外の先の高さ %.2f〜%.2f H" % (
    len(ref["fan_long"]), " ".join("%+.0f" % q["ang"] for q in ref["fan_long"]), ref["envelope_deg"], ref["outer_tip_h"][0], ref["outer_tip_h"][1]))
L.append("  棘ごと（名前 ｜ 設計の軸の角 ｜ 画素の線の角 ｜ 軸からの長さ ÷ H ｜ 先の高さ ÷ H）: " + " / ".join(
    "%s %+.0f→%s" % (n, a, ("%+.0f %.2f %.2f" % (b, c_, d_)) if b is not None else "拾えない") for n, a, b, c_, d_ in rows))
print("\n".join(L))
open(outp + "_T%d.txt" % tier, "w", encoding="utf-8").write("\n".join(L) + "\n")
