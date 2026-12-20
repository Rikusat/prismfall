# -*- coding: utf-8 -*-
"""RI1 段 1c: 「壁（Q）の白い筋の直しは、口 0（既定）で見えを変えていない」を画素で確かめる（UE なし）。
  わけ = HUD の画素の基準の 20 場面には壁（Q）が 1 つも写らない = 20 / 20 だけでは壁の証拠にならない（空振り）。
  比べる物 = 段 1c の前のビルド（段 1b の最後 b10）で撮った w0 ↔ 最後のビルド（c8）で同じ命令で撮った w2（どちらも口 xgear.CCWallThin を置いていない = 既定）。
  枚は試合の時計の秒で組にする（4.4〜10.4 秒の間・差 0.6 秒以内）。壁は 2.3 秒に止まって白く閃く（材の Flash 1 → 0）= 閃きの間は秒がそろわないと比べられない = 閃きが終わって止まった絵だけを比べる（隣どうしの揺れ 0.002 %）。窓 = 壁の所（x 0.36〜0.64・y 0.27〜0.48）。違う画素 = どれかの色が 24 以上違う。
  対照 = 同じランの中の口 0 どうし（揺れの床）・最後のビルドの中の 口 1 ↔ 口 0（陽性 = 道具が違いを見ているか）。
  線（測る前に決めた）: 前後の差 ≤ 0.2 %・陽性 ≥ 20 %・材の資産と材の式のハッシュが段 1c の前と同じ。
使い方: py -3 -X utf8 wall0_check.py   （1 行目 = 判定 [WALL0]）"""
import hashlib
import io
import re
import subprocess
import sys

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
R = "C:/xgear_tools/ri1s1c/"
REPO = "C:/Users/佐藤　陸/prismfall/prismfall"


def sec(s):
    h, m, x, ms = re.match(r"\[[0-9.]+-(\d+)\.(\d+)\.(\d+):(\d+)\]", s).groups()
    return int(h) * 3600 + int(m) * 60 + int(x) + int(ms) / 1000.0


def frames(tag):
    """撮りのログから (試合の秒, 枚の名前, その時の口の値) の並び"""
    t0 = None
    val = "既定"
    rows = []
    for ln in io.open(R + "shot_%s/ue.log" % tag, encoding="utf-8", errors="replace"):
        if not ln.startswith("["):
            continue
        m = re.search(r"CC-SKILL\] t=([0-9.]+) 結晶の壁 .*進む壁を出した", ln)
        if m and t0 is None:
            t0 = sec(ln) - float(m.group(1))
        m = re.search(r"CC-HUD-SEQ\] 実秒 .*xgear\.CCWallThin (\d)", ln)
        if m:
            val = m.group(1)
        m = re.search(r"CC-FLOW-RIG\] 枚 .*/(m_\d+)\.png", ln)
        if m:
            rows.append((sec(ln), m.group(1), val))
    return [(t - t0, n, v) for t, n, v in rows if t0 is not None and 4.4 <= t - t0 <= 10.4]


def win(tag, n):
    a = np.asarray(Image.open(R + "shot_%s/%s.png" % (tag, n)).convert("RGB"), dtype=np.float32)
    h, w = a.shape[:2]
    return a[int(h * 0.27):int(h * 0.48), int(w * 0.36):int(w * 0.64)]


def diff(a, b):
    d = np.abs(a - b).max(axis=2)
    return (d >= 24).mean() * 100.0, float(d.mean())


f0, f2, f3 = frames("w0"), frames("w2"), frames("w3")
cross = []
for t, n, _v in f0:
    u = min(f2, key=lambda r: abs(r[0] - t))
    if abs(u[0] - t) <= 0.6:
        cross.append((t, n, u[0], u[1]) + diff(win("w0", n), win("w2", u[1])))
noise = [diff(win(g, a[1]), win(g, b[1])) for g, f in (("w0", f0), ("w2", f2)) for a, b in zip(f, f[1:])]
z3, o3 = [r for r in f3 if r[2] == "0"], [r for r in f3 if r[2] == "1"]
# 口を替えた直後の 1 枚は材の置き直しと重なる = 替えてから 0.5 秒より後の枚だけ（同じ値の 2 枚目）
z3 = [r for i, r in enumerate(f3) if r[2] == "0" and i > 0 and f3[i - 1][2] == "0"]
o3 = [r for i, r in enumerate(f3) if r[2] == "1" and i > 0 and f3[i - 1][2] == "1"]
pos = [diff(win("w3", a[1]), win("w3", b[1])) for a in o3 for b in z3]
back = [diff(win("w3", a[1]), win("w3", b[1])) for i, a in enumerate(z3) for b in z3[i + 1:]]
before = {ln.split()[0] for ln in io.open(R + "wall_asset_before.txt", encoding="utf-8") if ln.strip()}   # ハッシュだけ（控えの名前は途中で切れている）
same_asset = []
for nm in ("M_X2_CrystalWall_A.uasset", "M_X2_CrystalWall_F.uasset"):
    h = hashlib.sha256(open("C:/UE/XGear5/Content/XGear/VFX2/" + nm, "rb").read()).hexdigest()
    same_asset.append(h in before)


def code_hash(ref=None):
    src = subprocess.run(["git", "show", ref + ":tools/vfx/x2_shaders.py"], cwd=REPO, capture_output=True).stdout.decode("utf-8") if ref else io.open(REPO + "/tools/vfx/x2_shaders.py", encoding="utf-8").read()
    sys.path.insert(0, REPO + "/tools/vfx")
    ns = {"__name__": "x", "__file__": REPO + "/tools/vfx/x2_shaders.py"}
    exec(compile(src, "x2", "exec"), ns)
    d = ns["MATS"]["CrystalWall"]
    return hashlib.sha256((d["code"] + str(d.get("wpo"))).encode()).hexdigest()[:12]


c_old, c_new = code_hash("003fadf6"), code_hash()
mx = max(c[4] for c in cross) if cross else 99.0
nx = max(x[0] for x in noise) if noise else 0.0
pn = min(p[0] for p in pos) if pos else 0.0
bk = max(b[0] for b in back) if back else 99.0
ok = len(cross) >= 5 and mx <= 0.2 and pn >= 20.0 and bk <= 0.2 and all(same_asset) and c_old == c_new
print("[WALL0] %s 口 0 の前後の差（段 1b のビルド b10 ↔ 最後のビルド c8）= 最大 %.3f %%（%d 組・線 0.2 %%）｜ 同じランの揺れの床 = 最大 %.3f %% ｜ 陽性対照（口 1 ↔ 口 0）= 最小 %.1f %%（線 20 %%）・口を戻すと 最大 %.3f %% ｜ 材の資産 %s・材の式 %s = %s"
      % ("✅" if ok else "🔴", mx, len(cross), nx, pn, bk, "同じ" if all(same_asset) else "🔴 違う", c_old, "同じ" if c_old == c_new else "🔴 違う " + c_new))
for c in cross:
    print("   前 t=%.2f %s ↔ 後 t=%.2f %s ｜ 違う画素 %.3f %%・差の平均 %.2f" % c)
print("   口 1 の枚 %s ・ 口 0 の枚 %s（w3）" % ([r[1] for r in o3], [r[1] for r in z3]))
sys.exit(0 if ok else 1)
