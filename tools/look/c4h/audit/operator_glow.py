# -*- coding: utf-8 -*-
"""C-4H 段 4: OPERATOR の橙〜金の発光とチーム色（青・赤）の衝突を枚で測る（框 O-1 = 資産の役の報告 §3.4）。

撮り方（1 本 = 1 ジョブ・同じランの中で A-B-A）:
  ready --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --lookdev --kill --lookdev-sec 120 --shots 1 --force-attack 0
    --exec-extra "xgear.CCHud 0, xgear.CCColorRow 2, xgear.CCFrameABSettle 4, xgear.CCFrameExtra o1/aerial/0/-188/3/90/-5/60, xgear.CCFrameOnly o1,
                  xgear.CCFrameABCmdA xgear.CCColorRowRole 0, xgear.CCFrameABCmdB xgear.CCColorRowRole 3, xgear.CCRig 8"
  → frame_NN_o1_A.png（ASSAULT の列）/ _B1.png（OPERATOR の列）/ _A2.png（ASSAULT・A の取り直し = 陰性対照）
  色見本の列 = 出撃点の 16m 先に機体 4 機（灯 = 青の候補 0・1・2 と赤）。機体の窓 = [CC-COLOR] 機体 の行（胴の中心・外形の上下）。

  py -3 -X utf8 operator_glow.py <UE のログ> <枚の dir> [<出力 dir>]

出す数（機体の窓の中の「明るく彩度のある画素」= S ≥ 0.35・V ≥ 0.45・トーンマップの後の sRGB）:
  暖色 % = 色相 0〜70° または 330〜360° / 赤の帯 % = その枚の赤の見本の窓（R）の色相 ±20° / 青 % = 180〜260°
  OPERATOR の暖色の中央の色と赤の灯の色の色距離 ΔE76（通常 + 色覚特性 3 種の模擬 = tools/xgear_cc_color.py の行列）
🔴 色の見分けは機械の合否にしない（docs/59 C-70）= Ric が部屋で見る材料。🔴 計器の自己検査: A と A2 の数が離れたら（暖色 % の差 > 3 点）枚の外乱 = 数を出さない。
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

SHIP = re.compile(r"\[CC-COLOR\] 機体 i=(\d+) px=([-\d.]+),([-\d.]+) top=([-\d.]+) bot=([-\d.]+) view=(\d+)x(\d+) on=(\d) role=(\d) key=(\S+) rgb=([\d.]+),([\d.]+),([\d.]+) ext_m=([\d.]+),([\d.]+),([\d.]+)")
WIN = re.compile(r"\[CC-COLOR\] 窓 name=(\S+) px=([-\d.]+),([-\d.]+) view=(\d+)x(\d+) on=(\d)")
FRAME_A = "A/B → A"


def ships_after_rig(log):
    """框のリグが始まった後（最初の「A/B → A」の後）の機体の窓（i ごとに最後の行）と見本の窓"""
    txt = io.open(log, encoding="utf-8", errors="replace").read()
    k = txt.find(FRAME_A)
    if k < 0:
        raise SystemExit("🔴 框のリグの行（%s）が無い" % FRAME_A)
    ships, wins = {}, {}
    for m in SHIP.finditer(txt, k):
        ships[int(m.group(1))] = dict(px=float(m.group(2)), py=float(m.group(3)), top=float(m.group(4)), bot=float(m.group(5)),
                                      vw=int(m.group(6)), vh=int(m.group(7)), on=int(m.group(8)), role=int(m.group(9)), key=m.group(10),
                                      rgb=(float(m.group(11)), float(m.group(12)), float(m.group(13))),
                                      ext=(float(m.group(14)), float(m.group(15)), float(m.group(16))))
    for m in WIN.finditer(txt, k):
        wins[m.group(1)] = dict(px=float(m.group(2)), py=float(m.group(3)), vw=int(m.group(4)), vh=int(m.group(5)), on=int(m.group(6)))
    return ships, wins


def hue_stats(im, box):
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(im.width, x1), min(im.height, y1)
    px = im.crop((x0, y0, x1, y1)).getdata()
    hs, cols = [], []
    n = 0
    for r, g, b in px:
        n += 1
        h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
        if s >= 0.35 and v >= 0.45:
            hs.append(h * 360.0)
            cols.append((r, g, b))
    return n, hs, cols


def circ_med(hs):
    if not hs:
        return float("nan")
    x = sum(math.cos(math.radians(h)) for h in hs)
    y = sum(math.sin(math.radians(h)) for h in hs)
    return math.degrees(math.atan2(y, x)) % 360.0


def hdist(a, b):
    d = abs(a - b) % 360.0
    return min(d, 360.0 - d)


def srgb_to_lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def main():
    log, d = sys.argv[1], sys.argv[2]
    ships, wins = ships_after_rig(log)
    if len(ships) < 4:
        raise SystemExit("🔴 機体の窓が %d（4 を想定）" % len(ships))
    shots = {}
    for st in ("A", "B1", "A2"):
        h = glob.glob(os.path.join(d, "frame_*_o1_%s.png" % st))
        if len(h) != 1:
            raise SystemExit("🔴 枚が無い: o1 %s" % st)
        shots[st] = Image.open(h[0]).convert("RGB")
    vw, vh = ships[0]["vw"], ships[0]["vh"]
    if shots["A"].size != (vw, vh):
        raise SystemExit("🔴 枚の大きさ %s と射影の画面 %dx%d が違う（窓が外れる）" % (shots["A"].size, vw, vh))
    rw = wins.get("R")
    red_rows = {}
    for st, im in shots.items():
        if rw and rw["on"]:
            _n, hs, _c = hue_stats(im, (rw["px"] - 6, rw["py"] - 4, rw["px"] + 6, rw["py"] + 4))
            red_rows[st] = (circ_med(hs), len(hs))
    print("■ 赤の見本の窓（R・灯の真下の台）の色相 = その枚の「赤」: %s" % " / ".join(
        "%s %.1f°（%d 画素）" % (st, v[0], v[1]) for st, v in red_rows.items()))
    red_h = red_rows.get("B1", red_rows.get("A", (354.9, 0)))[0]
    if not (red_h == red_h):
        red_h = 354.9
    print("■ 機体の窓（胴の中心 ± 外形の高さの 0.7 倍・幅 = 高さ × 外形の幅 ÷ 高さ）× 状態（A = ASSAULT の列 / B1 = OPERATOR の列 / A2 = ASSAULT の取り直し）")
    print("| 機体（灯）| 状態 | 鍵 | 明るく彩度のある画素 | 暖色 % | 赤の帯 % | 青 % | 暖色の中央の色相 |")
    out = {}
    for i in sorted(ships):
        sh = ships[i]
        hh = max(6.0, (sh["bot"] - sh["top"]) * 0.7)
        hw = hh * max(sh["ext"][0], sh["ext"][1]) / max(sh["ext"][2], 0.1)
        box = (sh["px"] - hw, sh["py"] - hh, sh["px"] + hw, sh["py"] + hh)
        lab = "赤" if sh["rgb"][0] > 0.9 and sh["rgb"][2] < 0.5 else "青%d" % i
        for st in ("A", "B1", "A2"):
            n, hs, cols = hue_stats(shots[st], box)
            k = max(len(hs), 1)
            warm = [h for h in hs if h <= 70.0 or h >= 330.0]
            redb = [h for h in hs if hdist(h, red_h) <= 20.0]
            blue = [h for h in hs if 180.0 <= h <= 260.0]
            wm = circ_med([h for h in warm if 15.0 <= h <= 70.0])
            out[(i, st)] = dict(n=len(hs), warm=100.0 * len(warm) / k, red=100.0 * len(redb) / k, blue=100.0 * len(blue) / k, wm=wm,
                                wcols=[c for c, h in zip(cols, hs) if 15.0 <= h <= 70.0])
            print("| %d（%s）| %s | %s | %d / %d | %.1f | %.1f | %.1f | %s |" % (i, lab, st, "OPERATOR" if st == "B1" else "ASSAULT", len(hs), n,
                  out[(i, st)]["warm"], out[(i, st)]["red"], out[(i, st)]["blue"], "—" if wm != wm else "%.1f°" % wm))
    # 自己検査（A と A2）
    bad = [i for i in sorted(ships) if abs(out[(i, "A")]["warm"] - out[(i, "A2")]["warm"]) > 3.0 or abs(out[(i, "A")]["blue"] - out[(i, "A2")]["blue"]) > 3.0]
    print("■ 陰性対照（A と A2 = 同じ ASSAULT の列の取り直し）: %s" % ("✅ 暖色 % と青 % の差 ≤ 3 点（全機）" if not bad else "🔴 機体 %s が 3 点より離れた = 枚の外乱（数を使わない）" % bad))
    # OPERATOR の暖色の中央の色 と 赤の灯（R の窓）の色距離（色覚の模擬つき）
    opw = []
    for i in sorted(ships):
        opw += out[(i, "B1")]["wcols"]
    if opw and rw:
        opw.sort(key=lambda c: colorsys.rgb_to_hsv(c[0] / 255.0, c[1] / 255.0, c[2] / 255.0)[0])
        mc = opw[len(opw) // 2]
        _n, _hs, rc = hue_stats(shots["B1"], (rw["px"] - 6, rw["py"] - 4, rw["px"] + 6, rw["py"] + 4))
        if rc:
            rc.sort()
            r0 = rc[len(rc) // 2]
            a = [CC.s2l(v) for v in mc]
            b = [CC.s2l(v) for v in r0]
            print("■ OPERATOR の暖色の中央の色 sRGB %s（色相 %.1f°）と赤の灯の台の色 %s（色相 %.1f°）= 色相の差 %.1f°" % (
                mc, colorsys.rgb_to_hsv(*[v / 255.0 for v in mc])[0] * 360.0, r0, colorsys.rgb_to_hsv(*[v / 255.0 for v in r0])[0] * 360.0,
                hdist(colorsys.rgb_to_hsv(*[v / 255.0 for v in mc])[0] * 360.0, colorsys.rgb_to_hsv(*[v / 255.0 for v in r0])[0] * 360.0)))
            for nm, M in CC.CVD.items():
                print("   ΔE76（%s）= %.1f" % (nm, CC.dE(CC.lab(CC.sim(a, M)), CC.lab(CC.sim(b, M)))))
    print("🔴 色の見分けは機械の合否にしない（docs/59 C-70）。数は Ric が部屋で見るときの材料。")


if __name__ == "__main__":
    main()
