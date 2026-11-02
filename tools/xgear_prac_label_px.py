# -*- coding: utf-8 -*-
"""v178 §2: 確認部屋ボタンの**ラベルが画素として描かれているか**を測る。

  問い = 「押せる」のではなく「**何のボタンか読める**」か。

  🔴 v173 は「ラベルで出ています」と報告したが、**ログの文字列を見て書いたもの**で
     画素を見ていなかった（docs/56 §5.31 = 描画関数が走ったことは画素を意味しない）。
     Ric には空白に見えていた。真因 = 入り切らないラベルを**描かずに捨てていた**。

  🔴 陰性対照つき（§5.47）。`xgear.PracLabel 0` で**同じ矩形**をもう 1 枚撮り、
     差分を「ラベルの墨」とする。枠線・アイコン・下地は対照で打ち消される。
     対照で墨が出るなら、測っているのはラベルではない（計器の故障）。

撮影（2 枚 = ラベルあり / なし）:
  py -3 tools/xgear_ready.py --skip-content --practice --nomenu --kill --shots \
      --exec-extra "xgear.PracLabel 1"
  py -3 tools/xgear_ready.py --skip-content --practice --nomenu --kill --shots \
      --exec-extra "xgear.PracLabel 0"
集計:
  py -3 tools/xgear_prac_label_px.py --on <label_on.png> --off <label_off.png> --log <XGear5.log>
"""
from __future__ import annotations

import argparse
import io as _io
import os
import re
import sys

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout = _io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

LOG_DEFAULT = r"C:\UE\XGear5\Saved\Logs\XGear5.log"
SHOT_DIR = r"C:\UE\XGear5\Saved\Screenshots\XGearAuto"
# 🔴 これを下回る割合しか墨が無い矩形は「描かれていない」とする。
#   値は C++ 側の V178::LabelInkMinFrac と同じ意味（表を 2 か所に持たないため註を置く）。
INK_MIN_FRAC = 0.004
DIFF_TH = 10   # この輝度差を超えた画素を「墨」と数える

RE_RECT = re.compile(
    r"\[PRAC-LABEL-PX\]\s+(\d+)\s+rect=([-\d.]+),([-\d.]+),([-\d.]+),([-\d.]+)\s+"
    r"scale=([\d.]+)\s+name=(.*)$")
RE_CENSUS = re.compile(r"\[PRAC-LABEL\].*")


def read_rects(log_path):
    """最後に出た census のぶんだけを採る（版をまたいだ古い行を混ぜない）。"""
    if not os.path.exists(log_path):
        return None, "🔴 ログが無い: %s" % log_path
    rects = {}
    census = None
    with open(log_path, "r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            m = RE_RECT.search(line)
            if m:
                k = int(m.group(1))
                rects[k] = dict(
                    x=float(m.group(2)), y=float(m.group(3)),
                    w=float(m.group(4)), h=float(m.group(5)),
                    scale=float(m.group(6)), name=m.group(7).strip())
                continue
            if "[PRAC-LABEL]" in line:
                census = line.strip()
    return (rects, census), None


BRIGHT_TH = 90   # パネル（14,20,32 ≈ 輝度 20）より十分上。文字は 170〜255 で描いている


def ink_frac(on, off, r):
    """矩形内の墨を 2 通りで測る（docs/56「同じ量を 2 通りで測る」）。

      ① 差分  = ラベルあり/なしの輝度差が閾値を超えた画素の割合（対照つき・構図に弱い）
      ② 絶対値 = パネル地より明るい画素の割合（構図に強い・対照は別に要る）
    どちらか一方だけで合否を出さない。食い違ったら計器の側を疑う。
    """
    x0 = max(0, int(r["x"]) - 1)
    y0 = max(0, int(r["y"]) - 1)
    x1 = min(on.size[0], int(r["x"] + r["w"]) + 2)
    y1 = min(on.size[1], int(r["y"] + r["h"]) + 2)
    if x1 <= x0 or y1 <= y0:
        return 0.0, 0.0, 0
    nd = nb = tot = 0
    pa = on.load()
    pb = off.load() if off is not None else None
    for yy in range(y0, y1):
        for xx in range(x0, x1):
            ra, ga, ba = pa[xx, yy]
            la = 0.299 * ra + 0.587 * ga + 0.114 * ba
            tot += 1
            if la > BRIGHT_TH:
                nb += 1
            if pb is not None:
                rb, gb, bb = pb[xx, yy]
                lb = 0.299 * rb + 0.587 * gb + 0.114 * bb
                if abs(la - lb) > DIFF_TH:
                    nd += 1
    return (nd / tot if tot else 0.0), (nb / tot if tot else 0.0), tot


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--on", default=os.path.join(SHOT_DIR, "praclabel_on.png"))
    ap.add_argument("--off", default=os.path.join(SHOT_DIR, "praclabel_off.png"))
    ap.add_argument("--log", default=LOG_DEFAULT)
    a = ap.parse_args()

    try:
        from PIL import Image
    except ImportError:
        print("🔴 PIL が無い（py -3 -m pip install pillow）")
        return 2

    got, err = read_rects(a.log)
    if err:
        print(err)
        return 2
    rects, census = got
    print("=" * 96)
    print("[LABEL-PX] v178 §2 — ラベルは画素として描かれているか")
    print("-" * 96)
    if census:
        print("  census: %s" % census)
    if not rects:
        print("🔴 [PRAC-LABEL-PX] の行が 1 件も無い。")
        print("   → 確認部屋に入っていないか、描画が 1 周していない。")
        print("   🔴 **0 件を合格にしない**（docs/56 類型D = 空振りの合格）")
        return 1
    if not os.path.exists(a.on):
        print("🔴 ラベルありのスクショが無い: %s" % a.on)
        print("   → 矩形は %d 件読めている。撮影だけが未了。🔴 未測定と呼ぶ。" % len(rects))
        return 1
    on = Image.open(a.on).convert("RGB")
    off = None
    if os.path.exists(a.off):
        off = Image.open(a.off).convert("RGB")
        if on.size != off.size:
            print("🔴 2 枚の寸法が違う %s vs %s（同じ構図で撮り直す）" % (on.size, off.size))
            off = None
    if off is None:
        print("⚠ 対照（xgear.PracLabel 0）が無い → **差分は出さない**。絶対値だけで報告する。")

    ok = bad = 0
    print("  %-3s %-32s %6s %9s %9s %s" % ("#", "ラベル", "縮小", "差分", "絶対", "判定"))
    for k in sorted(rects):
        r = rects[k]
        fd, fb, tot = ink_frac(on, off, r)
        good = (fb >= INK_MIN_FRAC) and (off is None or fd >= INK_MIN_FRAC)
        ok += 1 if good else 0
        bad += 0 if good else 1
        print("  %-3d %-32s ×%.2f %8.3f%% %8.3f%% %s  (画素 %d)"
              % (k, r["name"][:32], r["scale"], fd * 100.0, fb * 100.0,
                 "✅" if good else "🔴 空白", tot))
    print("-" * 96)
    print("[LABEL-PX] 矩形 %d / ✅ %d / 🔴 %d ｜ 閾値 %.3f%%"
          % (len(rects), ok, bad, INK_MIN_FRAC * 100.0))
    print("  🔴 2 通りで測っている（差分 = 対照つき / 絶対 = 構図に強い）。食い違ったら計器を疑う。")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
