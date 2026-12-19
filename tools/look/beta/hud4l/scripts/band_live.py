# -*- coding: utf-8 -*-
"""HUD4l 手順 3（BP200 の行の確かめ・描き方の設定は変えない）: 遊びの中（時間は止めない）で、遠くの縁の帯が「いつ・どれくらい」暗くなるかを数える。
  ffmpeg の gdigrab で画面の小さな四角（帯の所）だけを、ゲームと同じ 60 コマ/秒で無圧縮に撮り、コマごとの明るさの平均を並べる。
  使い方: py -3 -X utf8 band_live.py <撮った rgb24 の生のファイル> <幅> <高さ> [<出す png>]
  見る事: 明るさの谷（周りより 3 階調以上 暗いコマ）の間隔（コマ）と、谷が続くコマの数。止めた瞬間の測り（HUD4k）からの見込み = 68 コマに 1 回・続けて 3 コマ"""
import sys

import numpy as np

p, w, h = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
png = sys.argv[4] if len(sys.argv) > 4 else ""
raw = np.fromfile(p, dtype=np.uint8)
n = raw.size // (w * h * 3)
f = raw[: n * w * h * 3].reshape(n, h, w, 3).astype(np.float32)
# 帯の行 = 四角の中で、コマの間の揺れがいちばん大きい行の帯（上下 2 行ずつ）
lum = 0.2126 * f[..., 0] + 0.7152 * f[..., 1] + 0.0722 * f[..., 2]
rowvar = lum.mean(axis=2).std(axis=0)
r0 = int(np.argmax(rowvar))
band = lum[:, max(0, r0 - 2): r0 + 3, :].mean(axis=(1, 2))
med = np.median(band)
dips = np.where(band < med - 3.0)[0]
print("コマ %d ｜ 帯の行 %d（揺れ %.2f）｜ 明るさ 中央 %.1f・最小 %.1f・最大 %.1f ｜ 谷（中央 − 3 より暗い）%d コマ" % (n, r0, rowvar[r0], med, band.min(), band.max(), dips.size))
runs = []
for i in dips:
    if runs and i == runs[-1][1] + 1:
        runs[-1][1] = i
    else:
        runs.append([i, i])
print("谷の塊（始め〜終わりのコマ・長さ）:", [(a, b, b - a + 1) for a, b in runs][:40])
if len(runs) > 1:
    gaps = np.diff([a for a, _b in runs])
    print("谷の始めの間隔（コマ）: 中央 %.0f ｜ %s" % (np.median(gaps), list(gaps[:30])))
if png:
    from PIL import Image, ImageDraw
    W2 = min(n, 1200)
    im = Image.new("RGB", (W2 * 2, 220), (16, 16, 20))
    d = ImageDraw.Draw(im)
    lo, hi = band.min() - 2, band.max() + 2
    pts = [(i * 2, 200 - (band[i] - lo) / max(hi - lo, 1e-3) * 180) for i in range(W2)]
    d.line(pts, fill=(255, 220, 80), width=1)
    d.line([(0, 200 - (med - 3 - lo) / max(hi - lo, 1e-3) * 180), (W2 * 2, 200 - (med - 3 - lo) / max(hi - lo, 1e-3) * 180)], fill=(200, 60, 60), width=1)
    im.save(png)
    print("画 =", png)
