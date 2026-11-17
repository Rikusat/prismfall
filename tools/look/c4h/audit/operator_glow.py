# -*- coding: utf-8 -*-
"""C-4H 段 4: OPERATOR の橙〜金の発光とチーム色（青・赤）の衝突を枚で測る（框 O-1 = 資産の役の報告 §3.4）。

撮り方（1 本 = 1 ジョブ・同じランの中で A-B-A）:
  ready --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --lookdev --kill --lookdev-sec 120 --shots 1 --force-attack 0
    --exec-extra "xgear.CCHud 0, xgear.CCColorRow 2, xgear.CCFrameABSettle 4, xgear.CCFrameExtra o1/aerial/-6/-184/3/0/-8/70, xgear.CCFrameOnly o1,
                  xgear.CCFrameABCmdA xgear.CCColorRowRole 0, xgear.CCFrameABCmdB xgear.CCColorRowRole 3, xgear.CCRig 8"
  → frame_NN_o1_A.png（ASSAULT の列）/ _B.png（OPERATOR の列）/ _A2.png（ASSAULT・A の取り直し = 陰性対照）
  色見本の列 = 出撃点 A (0, −184) から東へ 16m（At = x の向き）に機体 4 機（灯 = 青の候補 0・1・2 と赤）・見本の灯は 11m。
  🔴 窓は框のカメラの数（[CC-FRAME] の cam map= yaw= pitch= fov= view=）と機体の外形（w = 中心・ext_m = 半分の大きさ）から自分で射影する。
     框のリグの間は PlayerController の射影が框のカメラでない（px が画面の外 = 1 回目で見つけた）。

  py -3 -X utf8 operator_glow.py <UE のログ> <枚の dir>

出す数（機体の窓の中の「明るく彩度のある画素」= S ≥ 0.35・V ≥ 0.45・トーンマップの後の sRGB）:
  暖色 % = 色相 0〜70° または 330〜360° / 赤の帯 % = その枚の赤の見本の窓（R）の色相 ±20° / 青 % = 180〜260°
  OPERATOR の暖色の中央の色と赤の灯の色の色距離 ΔE76（通常 + 色覚特性 3 種の模擬 = tools/xgear_cc_color.py の行列）
🔴 色の見分けは機械の合否にしない（docs/59 C-70）= Ric が部屋で見る材料。🔴 計器の自己検査: A と A2 の数が離れたら（暖色 % か青 % の差 > 3 点）枚の外乱 = 数を使わない。
"""
import colorsys
import glob
import io
import math
import os
import re
import sys

from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
import xgear_cc_color as CC  # noqa: E402

SHIP = re.compile(r"\[CC-COLOR\] 機体 i=(\d+) px=\S+ top=\S+ bot=\S+ view=(\d+)x(\d+) on=\d role=(\d) key=(\S+) rgb=([\d.]+),([\d.]+),([\d.]+) "
                  r"ext_m=([\d.]+),([\d.]+),([\d.]+) w=([-\d.]+),([-\d.]+),([-\d.]+)")
WIN = re.compile(r"\[CC-COLOR\] 窓 name=(\S+) px=\S+ view=(\d+)x(\d+) on=\d rgb=\S+ w=([-\d.]+),([-\d.]+),([-\d.]+)")
CAM = re.compile(r"\[CC-FRAME\] 框 \d+/\d+ name=o1 kind=aerial file=(\S+) ｜ cam map=\(([-\d.]+),([-\d.]+),([-\d.]+)\) yaw=([-\d.]+) pitch=([-\d.]+) fov=([\d.]+) view=(\d+)x(\d+)")
FRAME_A = "A/B → A"


def project(cam, p):
    """框のカメラ（盤面の m・向き = atan2(dy, dx)°・俯角 + = 上・水平画角）→ 画面の px（奥行き ≤ 0 = None）"""
    x, y, z, yaw, pit, fov, vw, vh = cam
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    cp, sp = math.cos(math.radians(pit)), math.sin(math.radians(pit))
    f = (cp * cy, cp * sy, sp)
    r = (sy, -cy, 0.0)
    u = (-sp * cy, -sp * sy, cp)
    d = (p[0] - x, p[1] - y, p[2] - z)
    df = sum(a * b for a, b in zip(d, f))
    if df <= 0.01:
        return None
    k = (vw / 2.0) / math.tan(math.radians(fov / 2.0))
    return (vw / 2.0 + k * sum(a * b for a, b in zip(d, r)) / df, vh / 2.0 - k * sum(a * b for a, b in zip(d, u)) / df)


def read_log(log):
    """框のリグが始まった後（最初の「A/B → A」の後）の機体の外形（i ごとに最後の行）・見本の窓の位置・框のカメラ"""
    txt = io.open(log, encoding="utf-8", errors="replace").read()
    k = txt.find(FRAME_A)
    if k < 0:
        raise SystemExit("🔴 框のリグの行（%s）が無い" % FRAME_A)
    ships, wins = {}, {}
    for m in SHIP.finditer(txt, k):
        ships[int(m.group(1))] = dict(role=int(m.group(4)), key=m.group(5), rgb=(float(m.group(6)), float(m.group(7)), float(m.group(8))),
                                      ext=(float(m.group(9)), float(m.group(10)), float(m.group(11))),
                                      w=(float(m.group(12)), float(m.group(13)), float(m.group(14))))
    for m in WIN.finditer(txt, k):
        wins[m.group(1)] = dict(w=(float(m.group(4)), float(m.group(5)), float(m.group(6))))
    cams = list(CAM.finditer(txt))
    if not cams:
        raise SystemExit("🔴 框 o1 のカメラの行が無い")
    m = cams[0]
    cam = tuple(float(m.group(i)) for i in range(2, 8)) + (int(m.group(8)), int(m.group(9)))
    for sh in ships.values():
        cx, cy_, cz = sh["w"]
        ex, ey, ez = sh["ext"]
        pts = [project(cam, (cx + a * ex, cy_ + b * ey, cz + c * ez)) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
        pts = [q for q in pts if q]
        sh["box"] = (min(q[0] for q in pts), min(q[1] for q in pts), max(q[0] for q in pts), max(q[1] for q in pts)) if len(pts) == 8 else None
    for wv in wins.values():
        wv["px"] = project(cam, wv["w"])
    return ships, wins, cam


def hue_stats(im, box):
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(im.width, x1), min(im.height, y1)
    hs, cols, n = [], [], 0
    for r, g, b in im.crop((x0, y0, x1, y1)).getdata():
        n += 1
        h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
        if s >= 0.35 and v >= 0.45:
            hs.append(h * 360.0)
            cols.append((r, g, b))
    return n, hs, cols


def circ_mean(hs):
    if not hs:
        return float("nan")
    x = sum(math.cos(math.radians(h)) for h in hs)
    y = sum(math.sin(math.radians(h)) for h in hs)
    return math.degrees(math.atan2(y, x)) % 360.0


def hdist(a, b):
    d = abs(a - b) % 360.0
    return min(d, 360.0 - d)


def hue_of(c):
    return colorsys.rgb_to_hsv(*[v / 255.0 for v in c])[0] * 360.0


def main():
    log, d = sys.argv[1], sys.argv[2]
    ships, wins, cam = read_log(log)
    if len(ships) < 4:
        raise SystemExit("🔴 機体の窓が %d（4 を想定）" % len(ships))
    print("■ 框 o1 のカメラ: 盤面 (%.1f, %.1f, %.1f)m・向き %.0f°・俯角 %.0f°・画角 %.0f°・%dx%d" % cam)
    shots = {}
    for st, pat in (("A", "A"), ("B1", "B"), ("A2", "A2")):
        h = glob.glob(os.path.join(d, "frame_*_o1_%s.png" % pat)) or glob.glob(os.path.join(d, "frame_*_o1_%s1.png" % pat))
        if len(h) != 1:
            raise SystemExit("🔴 枚が無い: o1 %s" % pat)
        shots[st] = Image.open(h[0]).convert("RGB")
    if shots["A"].size != (cam[6], cam[7]):
        raise SystemExit("🔴 枚の大きさ %s と框の画面 %dx%d が違う（窓が外れる）" % (shots["A"].size, cam[6], cam[7]))
    for i in sorted(ships):
        b = ships[i]["box"]
        if not b or b[0] < 0 or b[2] > cam[6] or b[1] < 0 or b[3] > cam[7]:
            raise SystemExit("🔴 機体 %d の窓が画面の外 %s（框を置き直す）" % (i, b))
    rw = wins.get("R")
    rbox = None
    if rw and rw["px"]:
        rbox = (rw["px"][0] - 6, rw["px"][1] - 4, rw["px"][0] + 6, rw["px"][1] + 4)
    red_rows = {}
    for st, im in shots.items():
        if rbox:
            _n, hs, _c = hue_stats(im, rbox)
            red_rows[st] = (circ_mean(hs), len(hs))
    print("■ 赤の見本の窓（R・灯の真下の台・%s）の色相 = その枚の「赤」: %s" % (
        "px %.0f,%.0f" % rw["px"] if rbox else "無い", " / ".join("%s %.1f°（%d 画素）" % (st, v[0], v[1]) for st, v in red_rows.items())))
    red_h = red_rows.get("B1", (354.9, 0))[0]
    if red_h != red_h:
        red_h = 354.9
        print("   🔴 R の窓に彩度のある画素が無い = 赤の帯は C++ の赤の色相 354.9° で数える")
    print("■ 機体の窓（外形の箱 8 隅の射影の外接）× 状態（A = ASSAULT の列 / B1 = OPERATOR の列 / A2 = ASSAULT の取り直し）")
    print("| 機体（灯）| 状態 | 機体 | 窓 px | 明るく彩度のある画素 | 暖色 % | 赤の帯 % | 青 % | 暖色（15〜70°）の色相の平均 |")
    out = {}
    for i in sorted(ships):
        sh = ships[i]
        box = sh["box"]
        lab = "赤" if sh["rgb"][0] > 0.9 and sh["rgb"][2] < 0.5 else "青の候補 %d" % i
        for st in ("A", "B1", "A2"):
            n, hs, cols = hue_stats(shots[st], box)
            k = max(len(hs), 1)
            warm = [h for h in hs if h <= 70.0 or h >= 330.0]
            redb = [h for h in hs if hdist(h, red_h) <= 20.0]
            blue = [h for h in hs if 180.0 <= h <= 260.0]
            wm = circ_mean([h for h in hs if 15.0 <= h <= 70.0])
            out[(i, st)] = dict(n=len(hs), warm=100.0 * len(warm) / k, red=100.0 * len(redb) / k, blue=100.0 * len(blue) / k, wm=wm,
                                wcols=[c for c, h in zip(cols, hs) if 15.0 <= h <= 70.0])
            print("| %d（%s）| %s | %s | %.0f,%.0f〜%.0f,%.0f | %d / %d | %.1f | %.1f | %.1f | %s |" % (
                i, lab, st, "OPERATOR" if st == "B1" else "ASSAULT", box[0], box[1], box[2], box[3], len(hs), n,
                out[(i, st)]["warm"], out[(i, st)]["red"], out[(i, st)]["blue"], "—" if wm != wm else "%.1f°" % wm))
    bad = [i for i in sorted(ships) if abs(out[(i, "A")]["warm"] - out[(i, "A2")]["warm"]) > 3.0 or abs(out[(i, "A")]["blue"] - out[(i, "A2")]["blue"]) > 3.0]
    print("■ 陰性対照（A と A2 = 同じ ASSAULT の列の取り直し）: %s" % (
        "✅ 暖色 % と青 % の差 ≤ 3 点（全機）" if not bad else "🔴 機体 %s が 3 点より離れた = 枚の外乱（数を使わない）" % bad))
    opw = []
    for i in sorted(ships):
        opw += out[(i, "B1")]["wcols"]
    if opw and rbox:
        opw.sort(key=hue_of)
        mc = opw[len(opw) // 2]
        _n, _hs, rc = hue_stats(shots["B1"], rbox)
        if rc:
            rc.sort(key=hue_of)
            r0 = rc[len(rc) // 2]
            print("■ OPERATOR の暖色（15〜70°）の中央の色 sRGB %s（色相 %.1f°）と、赤の灯の台の色 %s（色相 %.1f°）= 色相の差 %.1f°" % (
                mc, hue_of(mc), r0, hue_of(r0), hdist(hue_of(mc), hue_of(r0))))
            a = [CC.s2l(v) for v in mc]
            b = [CC.s2l(v) for v in r0]
            for nm, M in CC.CVD.items():
                print("   ΔE76（%s）= %.1f" % (nm, CC.dE(CC.lab(CC.sim(a, M)), CC.lab(CC.sim(b, M)))))
    print("🔴 色の見分けは機械の合否にしない（docs/59 C-70）。数は Ric が部屋で見るときの材料。")


if __name__ == "__main__":
    main()
