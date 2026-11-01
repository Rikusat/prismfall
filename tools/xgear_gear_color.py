# -*- coding: utf-8 -*-
"""v170 §3: 機体の**識別色を画素で**測る（docs/72 §1.2 / docs/73）。

  🔴 判定の主たる面は **バルーン**（Ric が見て判定した場所）。足元の光だまりは副。
     ⚠ ただし現行 9 機に**バルーンは存在しない**（新モデル側の部位）ので、
       本版で採れるのは**足元の光だまり**のみ。バルーンは取り込み後に追加する。

  🔴 **計器に陰性対照を付けてから結果を読む**（docs/56 §5.47）。
     既知の 2 体を同色にすれば最小距離が 0 になること = `xgear.HueClash <idx>`。
  🔴 胴体は暗所でほぼ黒（v169 実測: RGB(3,0,8)）なので採らない。
  🔴 最輝画素も採らない（v169 で**背景の結晶**を拾った）。足元の既知座標の中央値を採る。

使い方:
  py -3 tools/xgear_gear_color.py [ラベル]
"""
from __future__ import annotations

import glob
import io
import math
import os
import re
import statistics as st
import sys

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

LOG = r"C:\UE\XGear5\Saved\Logs\XGear5.log"
SHOTS = r"C:\UE\XGear5\Saved\Screenshots\XGearAuto\*.png"
MIN_D = 0.15   # 見分けられる最小距離


def main() -> int:
    tag = sys.argv[1] if len(sys.argv) > 1 else ""
    log = io.open(LOG, encoding="utf-8", errors="replace").read()
    rows = re.findall(
        r"\[PRAC-PX\] 機体(\d+) profile=(\d+) 胴体\([\d.-]+, [\d.-]+\)"
        r" 足元\(([\d.-]+), ([\d.-]+)\) 框内", log)
    if not rows:
        print("🔴 0 件 — 並置ボタンが押されていない（空振りで合格にしない）")
        return 1
    shots = sorted(glob.glob(SHOTS), key=os.path.getmtime)
    if not shots:
        print("🔴 スクショが無い")
        return 1
    from PIL import Image
    img = Image.open(shots[-1]).convert("RGB")
    W, H = img.size
    px = img.load()

    print("=" * 84)
    print(f"[GEAR-COLOR] 識別色を**足元の光だまり**から採る {tag}")
    print(f"  画 {os.path.basename(shots[-1])} ({W}x{H}) / n={len(rows)}")
    print("  🔴 バルーンは現行 9 機に無い（新モデル側の部位）= 本版では採れない")
    print("=" * 84)
    out = []
    for i, prof, x, y in rows:
        X, Y = int(float(x)), int(float(y))
        sam = [px[X + dx, Y + dy]
               for dy in range(-10, 11, 2) for dx in range(-14, 15, 2)
               if 0 <= X + dx < W and 0 <= Y + dy < H]
        if not sam:
            continue
        c = tuple(int(st.median([s[k] for s in sam])) for k in range(3))
        mx = max(c)
        sat = 0.0 if mx == 0 else (mx - min(c)) / mx
        out.append((int(prof), tuple(v / 255 for v in c), sat))
        print(f"  profile={prof:>2} 足元 RGB{str(c):<18} 彩度 {sat:.2f}")
    if len(out) < 2:
        print("🔴 標本が足りない")
        return 1
    md, pair = 1e9, None
    for a in range(len(out)):
        for b in range(a + 1, len(out)):
            d = math.dist(out[a][1], out[b][1])
            if d < md:
                md, pair = d, (out[a][0], out[b][0])
    print("-" * 84)
    print(f"  🔴 **最小距離 {md:.3f}**（profile 対 {pair} / {MIN_D} 以上が条件）"
          + (" ✅ 区別できる" if md >= MIN_D else " 🔴 FAIL 見分けられない対がある"))
    print(f"  彩度 中央 {st.median([o[2] for o in out]):.2f} / 最小 {min(o[2] for o in out):.2f}")
    return 0 if md >= MIN_D else 1


if __name__ == "__main__":
    sys.exit(main())
