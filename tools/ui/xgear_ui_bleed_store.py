# -*- coding: utf-8 -*-
"""RI1 段 5a D（台帳 C-472）: ストア（口 16）の仮の見えの「はみ出し」を画素で測る。UE なし。

  py -3 -X utf8 tools/ui/xgear_ui_bleed_store.py <撮った dir> [<撮った dir> …] [--out 記録.txt]   （ログ = 各 dir の ue.log）

  枚 = 撮る口 17（xgear.CCShotPair 17）で、時間を止めた同じ瞬間に cvar を替えて撮った 7 枚（有り 3・無し 3・陰性対照 1）:
       xgear.CCShotList st_on/st_off@xgear.CCHudPartHide=8192/st_off2@xgear.CCHudPartHide=8192/st_on2/st_on3/st_off3@xgear.CCHudPartHide=8192/st_n@xgear.CCHudAuditBad=128
       （st_on = ストアを描く / st_off = 隠す口 8192 で丸ごと描かない / st_n = 陰性対照 = ポーチの箱の左の外へ赤い板）
       🔴 順は 有り・無し・無し・有り・有り・無し（交互にしない）= 1 フレームごとに替わる世界の揺れ（描く側のずらし）が「有りと無しの差」に化けない（shot_d5a = 交互に撮って自機の縁の線 28 画素を拾った）。
       口 17 は 1 つの世界で 1 回だけ撮る = 瞬間を増やす時はランを分けて、dir を並べて渡す。
  決めた形 = ログの [CC-HUD-RECT] <st_on…> id=STORE_TOP / STORE_POUCH（kind=store）の箱 + 3 px。
  RI1 段 5b（2026-12-27）: R の画面と飛ぶ途中も測る = 箱 STORE_INFO（R の画面の説明の板）・STORE_HG・STORE_FLY（飛ぶ絵 = 残像を含む外枠）が出る。R の画面の「無し」の枚 = 隠す口 16384（ストアの中身だけ描かない・暗い幕は残す）= 台本 tools/look/beta/ri1/scripts/c2.sh。
  🔸 飛ぶ途中は 7 枚を撮る間に絵が動く = 同じ状態の枚どうしの違いは「揺れ」として数えない・箱 STORE_FLY の内は見ていない。
  差 = 色の最大の差 > 10（0〜255・画面の段と同じ大きさ）。揺れ = 同じ状態の 3 枚どうし（有り 3 枚・無し 3 枚）で違う画素 = 時間を止めても揺れる世界（粒・光）= 数えない。
  ストアが描いた画素 = 有り 3 枚 × 無し 3 枚の 9 組が全部違う かつ 揺れでない（同じ状態では同じ・状態が違えば必ず違う）。
  証人 = 箱ごとに、内の差 ≥ 150 画素（0 = 描かれていない = 通さない）。
  はみ出し = 決めた形の外の「ストアが描いた画素」のうち、4 画素以上の塊（8 近傍）。孤立した点の数は別に出す。
  陰性対照 = st_n が 有り 3 枚の全部と違い、揺れでない画素が、決めた形の外に 20 画素以上の塊 = 道具が名指しで落とす。
  判定: 箱の在る瞬間が 2 つ以上（状態の違うランを並べる = ポーチが空 / 品と砂時計の印が在る）・その全部で 証人あり・はみ出し 0・陰性対照を名指し。
"""
import argparse
import glob
import io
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
GROW = 3
WIT_MIN = 150
NEG_MIN = 20
BLOB = 4
NEED = ("st_on", "st_on2", "st_on3", "st_off", "st_off2", "st_off3", "st_n")
ROW = re.compile(r"\[CC-HUD-RECT\] (\S+) id=(STORE_\w+) kind=store x=(-?[\d.]+) y=(-?[\d.]+) w=(-?[\d.]+) h=(-?[\d.]+)")


def load(p):
    return np.asarray(Image.open(p).convert("RGB")).astype(np.int16)


def diff(a, b):
    return np.abs(a - b).max(-1) > DIFF


def blobs(m):
    """4 画素以上の塊（8 近傍）の画素の数と、孤立した点の数。"""
    lab, n = ndimage.label(m, structure=np.ones((3, 3)))
    if not n:
        return 0, 0, None
    sz = np.asarray(ndimage.sum(np.ones_like(lab), lab, index=np.arange(1, n + 1)))
    big = np.isin(lab, np.arange(1, n + 1)[sz >= BLOB])
    where = None
    if big.any():
        ys, xs = np.nonzero(big)
        where = (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))
    return int(big.sum()), int(m.sum() - big.sum()), where


def box_mask(shape, b, grow=0):
    H, W = shape
    x0, y0 = max(0, int(np.floor(b[0])) - grow), max(0, int(np.floor(b[1])) - grow)
    x1, y1 = min(W, int(np.ceil(b[0] + b[2])) + grow), min(H, int(np.ceil(b[1] + b[3])) + grow)
    m = np.zeros(shape, bool)
    if x1 > x0 and y1 > y0:
        m[y0:y1, x0:x1] = True
    return m


def instant(d, sfx, rects, out):
    miss = [n for n in NEED if not os.path.exists(os.path.join(d, "%s_%s.png" % (n, sfx)))]
    if miss:
        out.append("[STORE-BLEED] %s ｜ 🔴 枚が欠けた %s = 未測定" % (sfx, ",".join(miss)))
        return None
    on, on2, on3, off, off2, off3, ng = (load(os.path.join(d, "%s_%s.png" % (n, sfx))) for n in NEED)
    bx = rects.get("st_on_" + sfx) or {}
    if not bx:
        out.append("[STORE-BLEED] %s ｜ 箱の行が無い（R の画面が開いている・ストアが切・ログが違う）= この瞬間は測らない" % sfx)
        return {"skip": True}
    shp = off.shape[:2]
    ons, offs = (on, on2, on3), (off, off2, off3)
    floor = diff(on, on2) | diff(on, on3) | diff(on2, on3) | diff(off, off2) | diff(off, off3) | diff(off2, off3)
    drawn = ~floor
    for a_ in ons:
        for b_ in offs:
            drawn &= diff(a_, b_)
    shape = np.zeros(shp, bool)
    wit = {}
    for k, b in sorted(bx.items()):
        shape |= box_mask(shp, b, GROW)
        wit[k] = int((drawn & box_mask(shp, b, 0)).sum())
    out_px, out_dots, where = blobs(drawn & ~shape)
    negd = diff(ng, on) & diff(ng, on2) & diff(ng, on3) & ~floor & ~shape
    neg_px, _, neg_where = blobs(negd)
    ok_w = all(v >= WIT_MIN for v in wit.values()) and len(wit) >= 2
    out.append("[STORE-BLEED] %s ｜ 画面 %d x %d・揺れ（同じ状態の 3 枚どうしの差）%d 画素 ｜ 証人 = %s（下限 %d）%s ｜ 決めた形の外 = 塊 %d 画素%s・孤立した点 %d ｜ 陰性対照の枚の外の塊 %d 画素%s（下限 %d）" % (
        sfx, shp[1], shp[0], int(floor.sum()), "・".join("%s 内の差 %d" % (k, v) for k, v in sorted(wit.items())), WIT_MIN, "" if ok_w else " 🔴 描かれていない箱が在る",
        out_px, ("（%d,%d〜%d,%d）" % where) if where else "", out_dots, neg_px, ("（%d,%d〜%d,%d）" % neg_where) if neg_where else "", NEG_MIN))
    return {"skip": False, "wit": ok_w, "bleed": out_px, "neg": neg_px >= NEG_MIN}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dirs", nargs="+")
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    out, R = [], {}
    for d in a.dirs:
        logp = os.path.join(d, "ue.log")
        rects = {}
        if os.path.exists(logp):
            for ln in io.open(logp, encoding="utf-8", errors="replace"):
                m = ROW.search(ln)
                if m:
                    rects.setdefault(m.group(1), {})[m.group(2)] = tuple(float(m.group(i)) for i in (3, 4, 5, 6))
        tag = os.path.basename(os.path.normpath(d))
        for sfx in sorted(set(os.path.basename(p)[len("st_off_"):-4] for p in glob.glob(os.path.join(d, "st_off_*.png")))):
            n0 = len(out)
            R[tag + ":" + sfx] = instant(d, sfx, rects, out)
            out[n0:] = [x.replace("[STORE-BLEED] ", "[STORE-BLEED] %s:" % tag, 1) for x in out[n0:]]
    meas = [x for x in R if R[x] and not R[x]["skip"]]
    bad = [x for x in R if R[x] is None] + [x for x in meas if not (R[x]["wit"] and R[x]["bleed"] == 0 and R[x]["neg"])]
    ok = len(meas) >= 2 and not bad
    out.append("[STORE-BLEED] まとめ: %s ｜ 瞬間 %d（測った %d・箱が無くて測らない %d）｜ 証人あり %d・はみ出し 0 の瞬間 %d・陰性対照を名指し %d%s" % (
        "✅" if ok else "🔴", len(R), len(meas), len([x for x in R if R[x] and R[x]["skip"]]),
        len([x for x in meas if R[x]["wit"]]), len([x for x in meas if R[x]["bleed"] == 0]), len([x for x in meas if R[x]["neg"]]),
        "" if ok else (" ｜ 落ちた瞬間 %s" % "・".join(bad[:6]) if bad else " ｜ 測った瞬間が 2 つに足りない")))
    print("\n".join(out))
    if a.out:
        io.open(a.out, "w", encoding="utf-8").write("\n".join(out) + "\n")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
