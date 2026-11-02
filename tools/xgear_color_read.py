# -*- coding: utf-8 -*-
"""v180 §1: **暗所で識別色が読めるか**を画素で測る。

  Ric の所見 = 「9 色あるはずが 5 色に見える」。
  測るのは **CaptureDrone のバルーン**（Ric が見て判定した対象）。胴体は副。

  出す量 = **最小の色距離**（全ペアのうち最も近い 2 体の色の隔たり）。
    これが小さいほど「見分けがつかない」。距離ごとに出す。

  🔴 陰性対照（§5.47）: `xgear.ColorReadCtl 1` で既知の 2 体を同色にして撮る。
     **最小色距離が 0 になること。** ならなければ計器の側が壊れている。
  🔴 白飛びも数える: 画素が飽和していれば色相は**壊れている**。
     v179 で「自発光が白く飛ぶ」と報告した。9 色 → 5 色の正体がこれかどうかを見る。

撮影:
  py -3 tools/xgear_ready.py --skip-content --skip-build --practice --nomenu \
      --lookdev --lookdev-sec 60 --kill --exec-extra "xgear.ColorRead 20"
  （対照）  --exec-extra "xgear.ColorRead 20, xgear.ColorReadCtl 1"
集計:
  py -3 tools/xgear_color_read.py --log <XGear5.log>
"""
from __future__ import annotations

import argparse
import colorsys
import io as _io
import math
import os
import re
import sys

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout = _io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

LOG_DEFAULT = r"C:\UE\XGear5\Saved\Logs\XGear5.log"
SHOT_DIR = r"C:\UE\XGear5\Saved\Screenshots\XGearAuto"
PATCH = 3          # 標本は座標まわり ±PATCH 画素の中央値（1 画素では雑音に負ける）
SAT_TH = 247       # これ以上の値が 3 チャンネルとも出ていれば「白飛び」
DARK_TH = 26       # これ以下は背景（暗所なので拾わない）

RE_ROW = re.compile(
    r"\[COLOR-READ\] d=(\d+) i=(\d+) profile=(\d+) balloon=\(([-\d]+),([-\d]+)\)(\[框外\])?"
    r"\s+r=([-\d]+)"
    r"\s+body=\(([-\d]+),([-\d]+)\)(\[框外\])?\s+tint=\(([\d.]+),([\d.]+),([\d.]+)\)")
# 🔴 陰性対照で**どの 2 体を揃えたか**をログから読む。
#   1 ラン目は「全ペアの最小」を見ており、**揃えていないペアで合格**していた
#   （= 対照が対照になっていない / docs/56 §5.47）。揃えた組を名指しで見る。
RE_CTL = re.compile(r"\[COLOR-READ\] 陰性対照: \*\*i=(\d+) と i=(\d+) を同じ profile")


def read_rows(log_path):
    if not os.path.exists(log_path):
        return None, None, "🔴 ログが無い: %s" % log_path
    out = {}
    ctl_pair = None
    for line in _io.open(log_path, encoding="utf-8", errors="replace"):
        mc = RE_CTL.search(line)
        if mc:
            ctl_pair = (int(mc.group(1)), int(mc.group(2)))
        m = RE_ROW.search(line)
        if not m:
            continue
        d = int(m.group(1))
        out.setdefault(d, {})[int(m.group(2))] = dict(
            profile=int(m.group(3)),
            bx=int(m.group(4)), by=int(m.group(5)), boff=bool(m.group(6)),
            rad=int(m.group(7)),
            gx=int(m.group(8)), gy=int(m.group(9)), goff=bool(m.group(10)),
            tint=(float(m.group(11)), float(m.group(12)), float(m.group(13))))
    return out, ctl_pair, None


def sample(im, x, y, rad):
    """バルーンを**探してから**測る。

    🔴 1 ラン目は投影座標の画素をそのまま読み、割当色とまるで合わない値を出した。
       「座標が合っているのか / 色が沈んでいるのか」を切り分けられない読み方だった。
       → 半径 rad の範囲で**最も明るい塊**を探し、**どれだけずれていたか**を返す。
         ずれが大きければ、それは色の話ではなく**投影の話**である。
    """
    w, h = im.size
    px = im.load()
    r = max(4, min(int(rad) if rad > 0 else 8, 40))
    best, bx, by = -1, None, None
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy > r * r:
                continue
            xx, yy = x + dx, y + dy
            if 0 <= xx < w and 0 <= yy < h:
                c = px[xx, yy]
                v = c[0] + c[1] + c[2]
                if v > best:
                    best, bx, by = v, xx, yy
    if bx is None or best <= DARK_TH * 3:
        return None, 0, -1
    got = []
    for dy in range(-PATCH, PATCH + 1):
        for dx in range(-PATCH, PATCH + 1):
            xx, yy = bx + dx, by + dy
            if 0 <= xx < w and 0 <= yy < h:
                c = px[xx, yy]
                if max(c) > DARK_TH:
                    got.append(c)
    if not got:
        return None, 0, -1
    got.sort(key=lambda c: -(c[0] + c[1] + c[2]))
    mid = got[len(got) // 2]
    nsat = sum(1 for c in got if min(c) >= SAT_TH)
    off = math.hypot(bx - x, by - y)
    return mid, nsat, off


def hue_sat(c):
    h, l, s = colorsys.rgb_to_hls(c[0] / 255.0, c[1] / 255.0, c[2] / 255.0)
    return h * 360.0, s, l


def dist(a, b):
    """色の隔たり。**色相だけ**だと白飛びで 0 に潰れるのが見えないので、
    彩度で重み付けした色相差 + 明度差の合成で測る（単純な RGB 距離では
    明るさ違いを色違いと誤認する）。"""
    ha, sa, la = hue_sat(a)
    hb, sb, lb = hue_sat(b)
    dh = abs(ha - hb)
    dh = min(dh, 360.0 - dh) / 180.0                 # 0..1
    w = min(sa, sb)                                   # 両方が彩度を持つときだけ色相が効く
    return math.sqrt((dh * w) ** 2 + (0.35 * (la - lb)) ** 2) * 100.0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--log", default=LOG_DEFAULT)
    ap.add_argument("--shots", default=SHOT_DIR)
    ap.add_argument("--ctl", type=int, default=0, help="対照のファイル名を読む（0/1）")
    a = ap.parse_args()
    try:
        from PIL import Image
    except ImportError:
        print("🔴 PIL が無い（py -3 -m pip install pillow）")
        return 2

    rows, ctl_pair, err = read_rows(a.log)
    if err:
        print(err)
        return 2
    print("=" * 100)
    print("[COLOR-READ] v180 §1 — 暗所で識別色が読めるか（主 = バルーン / 副 = 胴体）")
    print("=" * 100)
    if not rows:
        print("🔴 [COLOR-READ] の行が 1 件も無い。リグが走っていない。")
        print("   🔴 **0 件を合格にしない**（docs/56 類型D）")
        return 1

    worst_overall = None
    ctl_dists = []
    for d in sorted(rows):
        png = os.path.join(a.shots, "colorread_d%02d_ctl%d.png" % (d, a.ctl))
        if not os.path.exists(png):
            print("  d=%dm 🔴 スクショが無い: %s → **未測定**" % (d, png))
            continue
        im = Image.open(png).convert("RGB")
        items = rows[d]
        print("-" * 100)
        print("  距離 **%dm**（%s）  画像 %dx%d" % (d, os.path.basename(png), *im.size))
        print("  %-3s %-8s %-18s %-18s %6s %6s %6s" %
              ("i", "profile", "割当 tint", "画素 RGB", "彩度", "白飛び", "ずれpx"))
        meas = {}
        nbad = 0
        for i in sorted(items):
            it = items[i]
            c, nsat, off = sample(im, it["bx"], it["by"], it["rad"])
            if c is None:
                nbad += 1
                print("  %-3d %-8d %-18s %-18s %6s %6s %6s  🔴 その座標に光が無い"
                      % (i, it["profile"], "(%.2f,%.2f,%.2f)" % it["tint"], "—", "—", "—", "—"))
                continue
            hh, ss, ll = hue_sat(c)
            meas[i] = c
            print("  %-3d %-8d %-18s %-18s %6.2f %6d %6.1f%s"
                  % (i, it["profile"], "(%.2f,%.2f,%.2f)" % it["tint"],
                     "(%d,%d,%d)" % c, ss, nsat, off,
                     ("  🔴 飽和" if nsat else "")))
        if nbad:
            print("  🔴 %d 体は座標に光が無かった = **投影か配置の問題**。"
                  "色の話として読まないこと。" % nbad)
        if len(meas) < 2:
            print("  🔴 2 体未満しか測れていない = ペアが作れない。**未測定**")
            continue
        ks = sorted(meas)
        pairs = []
        for x in range(len(ks)):
            for y in range(x + 1, len(ks)):
                pairs.append((dist(meas[ks[x]], meas[ks[y]]), ks[x], ks[y]))
        pairs.sort()
        mn = pairs[0]
        print("  🔴 **最小の色距離 = %.2f**（i=%d と i=%d が最も近い）｜ ペア %d"
              % (mn[0], mn[1], mn[2], len(pairs)))
        near = [p for p in pairs if p[0] < 5.0]
        print("     見分けにくいペア（距離 < 5）: **%d 組**%s"
              % (len(near), ("  " + "・".join("%d-%d" % (p[1], p[2]) for p in near[:8]))
                 if near else ""))
        worst_overall = mn[0] if worst_overall is None else min(worst_overall, mn[0])
        # 🔴 対照は**揃えた組そのもの**を見る（全ペアの最小では別の組で受かってしまう）
        if ctl_pair and ctl_pair[0] in meas and ctl_pair[1] in meas:
            dd = dist(meas[ctl_pair[0]], meas[ctl_pair[1]])
            ctl_dists.append((d, dd))
            print("     🔴 対照の組 i=%d と i=%d の距離 = **%.2f**"
                  % (ctl_pair[0], ctl_pair[1], dd))
    print("-" * 100)
    if a.ctl:
        if not ctl_dists:
            print("  🔴 **陰性対照が成立していない**（揃えた組を測れていない）。"
                  "結果を読んではいけない。")
            return 1
        worst = max(dd for _, dd in ctl_dists)
        ok = worst < 1.0
        print("  🔴 **陰性対照**（i=%d と i=%d を同色にした）: 距離 %s → %s"
              % (ctl_pair[0], ctl_pair[1],
                 " / ".join("d=%dm:%.2f" % (d, dd) for d, dd in ctl_dists),
                 "✅ 0 に落ちた = 計器は同色を同色と読める"
                 if ok else "🔴 0 に落ちない = **計器が壊れている**。結果を読んではいけない"))
        print("  ⚠ 全ペアの最小ではなく**揃えた組そのもの**で判定している"
              "（最小で見ると別の組で受かってしまう / §5.47）")
        return 0 if ok else 1
    print("  ⚪ これは本番側の測定。**先に対照（--ctl 1）を通してから**読むこと（§5.47）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
