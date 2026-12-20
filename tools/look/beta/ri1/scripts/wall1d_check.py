# -*- coding: utf-8 -*-
"""RI1 段 1d: 「壁（Q）の今の形（規則のビット 128 切 = 既定）の見えは、段 1c の最後と同じ」を画素で確かめる（UE なし）。
  わけ = 段 1d は壁の C++ を触った（新しい形を口の後ろに足した・当たりの直し）。HUD の画素の基準の 20 場面には壁が写らない（台帳 C-429）= 20 / 20 は壁の証拠にならない。
  比べる物 = 段 1c の最後のビルド（c8）で撮った ri1s1c/shot_w3 ↔ 段 1d の最後のビルドで同じ命令で撮った ri1s1d/shot_w3d
             （どちらも口 xgear.CCWallThin を 2 秒ごとに 0 ↔ 1。段 1d の既定 = 1 = 細い筋）。
  組 = 同じ口の値どうし（1 ↔ 1・0 ↔ 0）を、その時の最後の壁を出してからの秒でそろえる（4.4〜10.4 秒 = 止まって閃きが終わった後・差 0.6 秒以内）。
  対照 = 同じランの中の同じ値どうし（揺れの床）・段 1d のランの中の 口 1 ↔ 口 0（陽性 = 道具が違いを見ているか）。
  線（測る前に決めた・段 1c の WALL0 と同じ）: 前後の差 ≤ 0.2 %・陽性 ≥ 20 %・揺れの床 ≤ 0.2 %・材の式のハッシュが段 1c の最後（d924db95）と同じ。
使い方: py -3 -X utf8 wall1d_check.py   （1 行目 = 判定 [WALL1D]）"""
import hashlib
import io
import os
import re
import subprocess
import sys

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RUNS = {"w3": "C:/xgear_tools/ri1s1c/shot_w3/", "w3d": "C:/xgear_tools/ri1s1d/shot_w3d/"}
REPO = "C:/Users/佐藤　陸/prismfall/prismfall"


def sec(s):
    h, m, x, ms = re.match(r"\[[0-9.]+-(\d+)\.(\d+)\.(\d+):(\d+)\]", s).groups()
    return int(h) * 3600 + int(m) * 60 + int(x) + int(ms) / 1000.0


def frames(tag):
    """撮りのログから (その時の最後の壁を出してからの秒, 枚の名前, その時の口の値)。壁は 12 秒ごとに同じ所へ出る = どの壁も同じ秒の窓で数える"""
    casts = []
    val = "?"
    rows = []
    for ln in io.open(RUNS[tag] + "ue.log", encoding="utf-8", errors="replace"):
        if not ln.startswith("["):
            continue
        m = re.search(r"CC-SKILL\] t=([0-9.]+) 結晶の壁 .*進む壁を出した", ln)
        if m:
            casts.append(sec(ln))
        m = re.search(r"CC-HUD-SEQ\] 実秒 .*xgear\.CCWallThin (\d)", ln)
        if m:
            val = m.group(1)
        m = re.search(r"CC-FLOW-RIG\] 枚 .*/(m_\d+)\.png", ln)
        if m:
            rows.append((sec(ln), m.group(1), val))
    out = []
    for i, (t, n, v) in enumerate(rows):
        steady = i > 0 and rows[i - 1][2] == v   # 口を替えた直後の 1 枚は材の置き直しと重なる = 同じ値の 2 枚目から
        before = [c for c in casts if c <= t]
        if before and 4.4 <= t - before[-1] <= 10.4 and steady:
            out.append((t - before[-1], n, v))
    return out


def win(tag, n):
    a = np.asarray(Image.open(RUNS[tag] + n + ".png").convert("RGB"), dtype=np.float32)
    h, w = a.shape[:2]
    return a[int(h * 0.27):int(h * 0.48), int(w * 0.36):int(w * 0.64)]   # 壁が立つ窓（段 1c の WALL0 と同じ）


def diff(a, b):
    d = np.abs(a - b).max(axis=2)
    return (d >= 24).mean() * 100.0, float(d.mean())


f_old, f_new = frames("w3"), frames("w3d")
cross = []
for t, n, v in f_old:
    cands = [r for r in f_new if r[2] == v]
    if not cands:
        continue
    u = min(cands, key=lambda r: abs(r[0] - t))
    if abs(u[0] - t) <= 0.6:
        cross.append((v, t, n, u[0], u[1]) + diff(win("w3", n), win("w3d", u[1])))
noise = []
for g, f in (("w3", f_old), ("w3d", f_new)):
    for a, b in zip(f, f[1:]):
        if a[2] == b[2]:
            noise.append(diff(win(g, a[1]), win(g, b[1])))
z, o = [r for r in f_new if r[2] == "0"], [r for r in f_new if r[2] == "1"]
pos = [diff(win("w3d", a[1]), win("w3d", b[1])) for a in o for b in z]


def code_hash(key, ref=None):
    src = subprocess.run(["git", "show", ref + ":tools/vfx/x2_shaders.py"], cwd=REPO, capture_output=True).stdout.decode("utf-8") if ref else io.open(REPO + "/tools/vfx/x2_shaders.py", encoding="utf-8").read()
    sys.path.insert(0, REPO + "/tools/vfx")
    ns = {"__name__": "x", "__file__": REPO + "/tools/vfx/x2_shaders.py"}
    exec(compile(src, "x2", "exec"), ns)
    d = ns["MATS"][key]
    return hashlib.sha256((d["code"] + str(d.get("wpo"))).encode()).hexdigest()[:12]


codes = [(k, code_hash(k, "d924db95"), code_hash(k)) for k in ("CrystalWall", "CrystalWall2")]
assets = []
for nm in ("M_X2_CrystalWall_A", "M_X2_CrystalWall_F", "M_X2_CrystalWall2_A", "M_X2_CrystalWall2_F"):
    p = "C:/UE/XGear5/Content/XGear/VFX2/%s.uasset" % nm
    assets.append((nm, os.path.getmtime(p)))
import datetime
s1d_start = datetime.datetime(2026, 12, 21, 2, 20).timestamp()   # 段 1d の始まり（依頼 02:2x）
asset_ok = all(t < s1d_start for _n, t in assets)
v1 = [c for c in cross if c[0] == "1"]
v0 = [c for c in cross if c[0] == "0"]
mx = max(c[5] for c in cross) if cross else 99.0
nx = max(x[0] for x in noise) if noise else 99.0
pn = min(p[0] for p in pos) if pos else 0.0
ok = len(v1) >= 2 and len(v0) >= 1 and mx <= 0.2 and nx <= 0.2 and pn >= 20.0 and asset_ok and all(a == b for _k, a, b in codes)
print("[WALL1D] %s 壁（Q）の今の形の前後の差（段 1c の最後 c8 ↔ 段 1d の最後）= 最大 %.3f %%（口 1 = 細い筋 = 段 1d の既定 %d 組・口 0 %d 組・線 0.2 %%）｜ 同じランの揺れの床 = 最大 %.3f %% ｜ 陽性対照（口 1 ↔ 口 0）= 最小 %.1f %%（線 20 %%）｜ 材の資産 %s ｜ 材の式 %s"
      % ("✅" if ok else "🔴", mx, len(v1), len(v0), nx, pn, "段 1d の前に作ったまま（4 個）" if asset_ok else "🔴 段 1d の中で作り直した物が在る",
         "・".join("%s %s" % (k, "同じ" if a == b else "🔴 違う") for k, a, b in codes)))
for c in cross:
    print("   口 %s ｜ 前 t=%.2f %s ↔ 後 t=%.2f %s ｜ 違う画素 %.3f %%・差の平均 %.2f" % c)
print("   陽性の組 %d・揺れの組 %d ｜ 段 1d の口 1 の枚 %s ・ 口 0 の枚 %s" % (len(pos), len(noise), [r[1] for r in o], [r[1] for r in z]))
for n, t in assets:
    print("   %s.uasset ｜ %s" % (n, datetime.datetime.fromtimestamp(t).strftime("%m-%d %H:%M")))
sys.exit(0 if ok else 1)
