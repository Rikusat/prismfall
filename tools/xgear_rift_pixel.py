# -*- coding: utf-8 -*-
"""v161 §5: 亜空間の口の **距離×画素** の表を出す。

  問い = 「あそこに何かある」と読める距離はどこか。

  🔴 口なしの対照つき（docs/56 §5.27）。同じカメラ姿勢で「口あり / 口なし」を 2 枚撮り、
     **差分**を口の画素とする。地形・空・紫の霧は対照で打ち消される。
  🔴 HUD は除外する（v151/v154 で「HUD の差分を対象の面積として数えた」前例がある）。
     🔴 v195 §1: 帯（下 15% / 上 12%）ではなく**要素の実矩形**（[HUD-RECT] をログから読む）で外す。
     帯を残すと世界の光まで除外する。行が無ければ停止（黙って帯へ落ちない）。
  🔴 撮影コマンドをこのファイルに埋める（器は使う場所で 1 回使ってから完成と呼ぶ）。

撮影:
  py -3 tools/xgear_ready.py --skip-content --nomenu --kill \
      --exec-extra "xgear.KingBossNow 70, xgear.RiftHold 1, xgear.RiftPixel 150"
集計:
  py -3 tools/xgear_rift_pixel.py
"""
from __future__ import annotations

import io as _io

# 🔴 cp932 の端末でも落ちないように stdout を UTF-8 へ（表が出ないと検査にならない）
if hasattr(sys := __import__("sys"), "stdout") and sys.stdout.encoding         and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout = _io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

import glob
import os
import sys

SHOT_DIR = r"C:\UE\XGear5\Saved\Screenshots\XGearAuto"
HUD_PAD = 2         # 🔴 v195: 除外は [HUD-RECT] の実矩形 + 余白（帯は廃止）
DIFF_TH = 14        # この輝度差を超えた画素を「口の画素」と数える
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xgear_hudrect import DEF_LOG as HUD_LOG, read_hud_rects, describe as hud_describe, mask as hud_mask  # noqa: E402
DISTS = (50, 30, 15, 5)

CAPTURE_CMD = (
    'py -3 tools/xgear_ready.py --skip-content --nomenu --kill '
    '--exec-extra "xgear.KingBossNow 70, xgear.RiftHold 1, xgear.RiftPixel 150"'
)


def _load(path):
    from PIL import Image
    return Image.open(path).convert("RGB")


def main() -> int:
    try:
        from PIL import Image  # noqa: F401
    except ImportError:
        print("🔴 PIL が無い（py -3 -m pip install pillow）")
        return 2
    # 🔴 v195 §1: HUD の除外矩形をログから読む（無ければ停止）
    log_path = sys.argv[sys.argv.index("--log") + 1] if "--log" in sys.argv else HUD_LOG
    HR = read_hud_rects(log_path)
    if HR is None:
        print("🔴 [RIFT-PX] [HUD-RECT] 行がログに無い（%s）= 除外矩形を決められないので停止する"
              "（黙って帯へ落ちない / docs/13 §12）" % log_path)
        return 2
    print("  HUD 除外 = 要素の実矩形 %d 件（余白 %dpx）｜ %s" % (len(HR["rects"]), HUD_PAD, hud_describe(HR)))

    rows = []
    missing = []
    for d in DISTS:
        on = os.path.join(SHOT_DIR, f"riftpx_d{d:02d}_on.png")
        off = os.path.join(SHOT_DIR, f"riftpx_d{d:02d}_off.png")
        if not (os.path.exists(on) and os.path.exists(off)):
            missing.append(d)
            continue
        a, b = _load(on), _load(off)
        if a.size != b.size:
            print(f"🔴 {d}m: 寸法が違う {a.size} vs {b.size} = 比較しない")
            continue
        W, H = a.size
        hud = hud_mask(HR["rects"], W, H, 1.0, HUD_PAD)   # v195: 帯ではなく実矩形
        pa, pb = a.load(), b.load()
        n_hit = 0
        n_tot = 0
        peak = 0
        # 口の画素の広がり（框の中でどこに出たか）
        xs, ys = [], []
        for y in range(0, H, 2):
            for x in range(0, W, 2):
                if hud[y][x]:
                    continue
                n_tot += 1
                ra, ga, ba = pa[x, y]
                rb, gb, bb = pb[x, y]
                dv = max(abs(ra - rb), abs(ga - gb), abs(ba - bb))
                if dv > peak:
                    peak = dv
                if dv >= DIFF_TH:
                    n_hit += 1
                    xs.append(x)
                    ys.append(y)
        pct = 100.0 * n_hit / max(1, n_tot)
        # 🔴 広がりは**外接矩形ではなく中央 90%**で取る。
        #   外接矩形は、ブルームの淡い 1 画素が端にあるだけで 99.9% に張り付き、
        #   どの距離でも同じ値になって**何も言っていない列**になる（実際そうなった）。
        if xs:
            xs.sort(); ys.sort()
            lo, hi = int(len(xs) * 0.05), int(len(xs) * 0.95) - 1
            bw = (xs[hi] - xs[lo]) / W * 100.0
            bh = (ys[hi] - ys[lo]) / H * 100.0
        else:
            bw = bh = 0.0
        rows.append((d, pct, n_hit, n_tot, peak, bw, bh))

    if missing:
        print(f"🔴 画が無い距離: {missing}m — 撮影してから集計すること")
        print(f"   撮影: {CAPTURE_CMD}")
    if not rows:
        print("🔴 1 件も測れていない = 表を出さない（空振りで合格にしない / docs/56 類型D）")
        return 1

    print("=" * 78)
    print("[RIFT-PX] 亜空間の口 — 距離 × 画素（口あり − 口なしの差分 / HUD 除外）")
    print(f"  測定 = 全画面から HUD の実矩形 {len(HR['rects'])} 件を外した（v195 §1 / 帯は廃止）")
    print(f"  判定 = 輝度差 ≥ {DIFF_TH} を口の画素と数える")
    print("=" * 78)
    print(f"  {'距離':>6} {'口の画素比':>11} {'該当/標本':>14} {'最大輝度差':>10} "
          f"{'広がり 中央90%(幅×高)':>20}")
    for d, pct, hit, tot, peak, bw, bh in rows:
        print(f"  {d:>4}m {pct:>10.3f}% {hit:>7}/{tot:<6} {peak:>9} "
              f"{bw:>7.1f}% ×{bh:>6.1f}%")
    print("-" * 78)
    print("  🔴 読めるかどうかは Ric の実走で決まる（面積は材料であって合否ではない）。")
    return 0


def HOLD(f):   # noqa: N802
    return f"{f * 100:.0f}%"


if __name__ == "__main__":
    sys.exit(main())
