# -*- coding: utf-8 -*-
"""hud_contrast.py — HUD の字と下地のコントラスト比を枚から数える（docs/92 §4: 字 4.5 : 1 以上・明るい場面と暗い場面の両方で）。

  決まった窓（画面の比）の中で、字の明るい側（輝度の上位 4%）と下地の側（輝度の中央値）の相対輝度の比 = (L1 + 0.05) / (L2 + 0.05)。
  🔴 これは「窓の中に字が在る」前提の物差し（字が無い窓 = 比が小さく出る）。窓は 1600×900 の枚の HUD の定位置（docs/89 §7.1）。
  🔴 字が暗く下地が明るい窓では逆になる = 窓ごとに「字が明るい」と決めて測っている（今の HUD は全部 明るい字 + 暗い板）。

  使い方:
    py -3 -X utf8 tools/look/cc_final/hud_contrast.py <枚.png> [<枚.png> …]
  出す物: 窓ごとの比・線（4.5）を切った窓の数。
"""
import sys

from PIL import Image

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

# 窓 = (名前, x0, y0, x1, y1) 画面の比
WINS = [
    ("上中央の点と時計", 0.405, 0.012, 0.595, 0.062),
    ("上中央の拠点の札", 0.340, 0.078, 0.660, 0.108),
    ("左上の味方の名前", 0.010, 0.024, 0.180, 0.056),
    ("左下の HP の数", 0.012, 0.846, 0.110, 0.892),
    ("下中央のスキルの名前", 0.400, 0.910, 0.660, 0.940),
    ("下中央の残り秒", 0.400, 0.940, 0.660, 0.985),
]


def lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def lum(px):
    r, g, b = px[:3]
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def measure(path):
    im = Image.open(path).convert("RGB")
    w, h = im.size
    out = []
    for name, x0, y0, x1, y1 in WINS:
        box = im.crop((int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h)))
        ls = sorted(lum(p) for p in box.getdata())
        n = len(ls)
        hi = sum(ls[int(n * 0.96):]) / max(1, n - int(n * 0.96))
        mid = ls[n // 2]
        out.append((name, (hi + 0.05) / (mid + 0.05)))
    return out


def main():
    files = sys.argv[1:]
    if not files:
        print(__doc__)
        return 2
    bad = 0
    for f in files:
        rows = measure(f)
        low = [r for r in rows if r[1] < 4.5]
        bad += len(low)
        print("%s ｜ %s ｜ 線 4.5 を切った窓 %d / %d" % (f.replace("\\", "/").split("/")[-1], "・".join("%s %.1f" % (n, v) for n, v in rows), len(low), len(rows)))
    print("[HUD-CONTRAST] 枚 %d・線を切った窓の合計 %d" % (len(files), bad))
    return 0


if __name__ == "__main__":
    sys.exit(main())
