# -*- coding: utf-8 -*-
"""tune9 段 1（網の監査 s1 / s1b の U-1）: 仮のブーストの計器のはみ出しを画素で測る（ログでなく）。

  py -3 -X utf8 tools/look/beta/tune9/scripts/t9_gauge_bleed.py <撮った dir> [--out 記録.txt]

  枚 = 撮る口 13（xgear.CCShotPair 13）= 時間を止めた同じ瞬間に cvar を替えて撮った枚:
       gg_p1 / gg_off / gg_p2 / gg_off2 / gg_p1b / gg_p2b / gg_n1 / gg_n2（n = 陰性対照 = xgear.CCHudAuditBad 16 = 計器の外へ赤い光をはみ出させた枚）。
       瞬間 = 枚の名前の後ろ（s_1_start・m_012・m_024 …）。全部の瞬間を読む。
  差 = 色の最大の差 > 10（0〜255・tools/ui/xgear_ui_bleed.py の画面の段と同じ大きさ）。
  床 = 無しの 2 枚（off・off2）の差 = 時間を止めても揺れる画素（スキルの列の光など）= 数える前に引く（監査 s1b U-1 の 3）。
  決めた形 = 案 1 = 照準（画面の中心）から半径 0.085 H ± 8 px・右の ±37° + 印の箱 / 案 2 = スキルの列の上の棒の箱（HUD の式の写し・+ 4 px）。
  案 k の差 = (pk と off の差) かつ (pkb と off2 の差) かつ 床でない（2 組とも違う = 1 フレームのちらつきを数えない）。
  証人 = 決めた形の内の差 ≥ 形の面積の 5%（下限）。はみ出し = 決めた形の縁から 3 px の内の差（床の同じ帯の数も並べる）。
  陰性対照 = nk と off・off2 の両方で違い床でない画素が、縁から 3 px の内に 20 画素以上 = 道具が名指しで落とす。
  判定: 計器を出した瞬間（両案の証人あり）が 2 つ以上・その全部で はみ出し 0 かつ 陰性対照を名指し・計器を出していない瞬間は両案とも証人なし（世界の揺れが証人にならない）。
"""
import argparse
import glob
import io
import math
import os
import re
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

DIFF = 10
WIT_FRAC = 0.05
NEG_MIN = 20


def load(d, n):
    return np.asarray(Image.open(os.path.join(d, n)).convert("RGB")).astype(np.int16)


def diff(a, b):
    return np.abs(a - b).max(-1) > DIFF


def regions(H, W):
    U = H / 900.0
    yy, xx = np.mgrid[0:H, 0:W]
    cx, cy, R = W * 0.5, H * 0.5, H * 0.085
    rr = np.hypot(xx - cx, yy - cy)
    ang = np.degrees(np.arctan2(yy - cy, xx - cx))
    m1 = (np.abs(rr - R) <= 8 * U) & (np.abs(ang) <= 37.0)
    gx, gy = cx + R * math.cos(math.radians(35)) + 10 * U, cy + R * math.sin(math.radians(35)) + 8 * U
    m1 |= (np.abs(xx - gx) <= 12 * U) & (np.abs(yy - gy) <= 12 * U)
    S, Pitch, Ys = H * 0.080, W * 0.058, H * 0.855
    X0 = W * 0.331 - S * 0.5
    Wb = 3 * Pitch + S
    St = 0.55 * U
    Ty = Ys - 12 * U - 55 * St
    m2 = (xx >= X0 - 4) & (xx <= X0 + Wb + 4) & (yy >= Ty - 14 * U) & (yy <= Ty + 55 * St + 4)
    return m1, m2


def staying(masks):
    """居座る画素 = 2 つ以上の瞬間で同じ画素 か、1 つの瞬間の 4 画素以上の塊（8 近傍）。"""
    cnt = sum(m.astype(np.int32) for m in masks)
    hit = cnt >= 2
    for m in masks:
        lab, nl = ndimage.label(m, structure=np.ones((3, 3)))
        if nl:
            sz = np.asarray(ndimage.sum(np.ones_like(lab), lab, index=np.arange(1, nl + 1)))
            hit |= np.isin(lab, np.arange(1, nl + 1)[sz >= 4])
    return int(hit.sum())


def instant(d, sfx, out):
    L = lambda n: load(d, "%s_%s.png" % (n, sfx))
    need = ("gg_p1", "gg_off", "gg_p2", "gg_off2", "gg_p1b", "gg_p2b", "gg_n1", "gg_n2")
    miss = [n for n in need if not os.path.exists(os.path.join(d, "%s_%s.png" % (n, sfx)))]
    if miss:
        out.append("[T9-GAUGE-BLEED] %s ｜ 🔴 枚が欠けた %s = 未測定" % (sfx, ",".join(miss)))
        return None
    p1, off, p2, off2, p1b, p2b, n1, n2 = (L(n) for n in need)
    H, W = off.shape[:2]
    m1, m2 = regions(H, W)
    floor = diff(off, off2)
    out.append("[T9-GAUGE-BLEED] %s ｜ 床（無しの 2 枚 = 同じ瞬間）の差 %d 画素" % (sfx, int(floor.sum())))
    res = {}
    for k, name, a1, a2, ng, m in ((1, "案 1（照準の右の弧）", p1, p1b, n1, m1), (2, "案 2（スキルの列の上の棒）", p2, p2b, n2, m2)):
        both = diff(a1, off) & diff(a2, off2) & ~floor
        edge_band = ndimage.binary_dilation(m, iterations=3) & ~m
        inside = int((both & m).sum())
        area = int(m.sum())
        wit = inside >= WIT_FRAC * area
        edge = int((both & edge_band).sum())
        fl_edge = int((floor & edge_band).sum())
        negd = diff(ng, off) & diff(ng, off2) & ~floor
        neg_edge = int((negd & edge_band).sum())
        res[k] = {"wit": wit, "inside": inside, "area": area, "edge": edge, "fl_edge": fl_edge, "neg_edge": neg_edge, "name": name,
                  "edge_mask": both & edge_band, "neg_mask": negd & edge_band}
        out.append("[T9-GAUGE-BLEED] %s ｜ %s ｜ 証人 = 決めた形の内の差（床を引いた）%d 画素 / 形の面積 %d（%.1f%%・下限 %.0f%%）%s ｜ 縁から 3 px の内の差 %d 画素（床の同じ帯 %d）｜ 陰性対照の枚の同じ帯 %d 画素" % (
            sfx, name, inside, area, 100.0 * inside / max(1, area), 100 * WIT_FRAC, "描かれた" if wit else "描かれていない",
            edge, fl_edge, neg_edge))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    sfxs = sorted(set(re.sub(r"^gg_off_", "", os.path.basename(p))[:-4] for p in glob.glob(os.path.join(a.dir, "gg_off_*.png"))))
    out = []
    R = {}
    bad = []
    for sfx in sfxs:
        r = instant(a.dir, sfx, out)
        if r is None:
            bad.append(sfx)
        else:
            R[sfx] = r
    shown = [x for x in R if R[x][1]["wit"] and R[x][2]["wit"]]
    ctrl = [x for x in R if not R[x][1]["wit"] and not R[x][2]["wit"]]
    for x in R:
        if x not in shown and x not in ctrl:
            bad.append(x)
            out.append("    → 🔴 %s: 片方の案だけ証人あり = 描く条件は両案で同じ筈" % x)
    ok_all = len(shown) >= 2 and not bad
    for k in (1, 2):
        nm = R[shown[0]][k]["name"] if shown else ("案 %d" % k)
        # 居座るはみ出し（tools/ui の監査と同じ考え = 時間を止めても揺れる画素は数えない）: 出した瞬間の 2 つ以上で同じ画素 か 4 画素以上の塊
        if shown:
            stay = staying([R[x][k]["edge_mask"] for x in shown])
            neg_stay = staying([R[x][k]["neg_mask"] for x in shown])
            raw = [R[x][k]["edge"] for x in shown]
        else:
            stay, neg_stay, raw = -1, -1, []
        negfloor = max([R[x][k]["neg_edge"] for x in ctrl] or [0])
        need = max(NEG_MIN, 2 * negfloor)
        negs = [R[x][k]["neg_edge"] for x in shown]
        neg_ok = bool(negs) and all(v >= need for v in negs) and neg_stay >= NEG_MIN   # 🔴 同じ「居座る」の数え方を通しても名指すこと
        good = stay == 0 and neg_ok
        ok_all = ok_all and good
        out.append("[T9-GAUGE-BLEED] %s ｜ 居座るはみ出し（2 瞬間以上の同じ画素 か 4 画素以上の塊）%s 画素（瞬間ごとの縁の差 %s）｜ 陰性対照 %s 画素（線 = %d 以上 = 出していない瞬間の同じ数 %d の 2 倍か %d）・同じ数え方で居座る %s 画素 %s ｜ %s" % (
            nm, stay if stay >= 0 else "—", "・".join(str(v) for v in raw) or "—", "・".join(str(v) for v in negs) or "—", need, negfloor, NEG_MIN, neg_stay,
            "名指した" if neg_ok else "🔴 見逃した", "✅" if good else "🔴"))
    for x in ctrl:
        out.append("    → 計器を出していない瞬間 %s: 両案とも証人なし ✅（世界の揺れは証人にならない・陰性対照も描かれない = 判定に使わない）" % x)
    out.append("[T9-GAUGE-BLEED] まとめ ｜ 計器を出した瞬間 %d（%s）・出していない瞬間 %d（%s）・🔴 %d ｜ %s" % (
        len(shown), ",".join(shown), len(ctrl), ",".join(ctrl), len(bad),
        "✅ はみ出し 0（2 瞬間以上・陰性対照を名指し）" if ok_all else "🔴 判定できない / はみ出しあり"))
    good = ok_all
    txt = "\n".join(out)
    print(txt)
    if a.out:
        io.open(a.out, "w", encoding="utf-8").write(txt + "\n")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
