# -*- coding: utf-8 -*-
"""本作成 1 回目: 共通の行 K-1（山の位置）・K-3（終わりが切れない）・K-10（1 コマの跳び）を、続くコマの場面（60 コマ/秒）で数える
  r1_knum.py <置き場> [場面,…]
  強さ E(t) = 効果の無い枚（基準）から変わった量 max(ΔE − 3, 0) の、見る箱の中の平均。基準 = 効果の前の枚（始まりの場面）か、終わった後の枚（終わりの場面）
  K-1 = 山のコマ（寿命の始めの 1/4 に在るか）・山の後の 1 コマの跳ね返り（山の何 %）
  K-3 = 最後に見えるコマの強さ ÷ 山（終わりの場面 V7・V9 = 終わる 0.25 秒前と、消える直前の 1 コマの落ち）
  K-10 = 続くコマの差の中で、1 コマだけの光（前と後の両方より強い）の最大（山の何 %）
"""
import os
import sys
import numpy as np
from PIL import Image
sys.stdout.reconfigure(encoding="utf-8")
M = np.array([[.4124, .3576, .1805], [.2126, .7152, .0722], [.0193, .1192, .9505]], np.float32)


def lab(p, box):
    a = np.asarray(Image.open(p).convert("RGB").crop(box).resize(((box[2] - box[0]) // 2, (box[3] - box[1]) // 2), Image.BOX), dtype=np.float32) / 255
    l = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    x = l @ M.T / np.array([.9505, 1, 1.089], np.float32); f = np.where(x > 0.008856, np.cbrt(np.maximum(x, 1e-9)), 7.787 * x + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


# 場面: (名, 見る箱, 基準のコマ, 寿命の秒（始まりの場面）/ None（終わりの場面）)
SC = {"V1": ("ゲートインパクト 自分", (240, 300, 1680, 1000), 0, 0.45), "V2": ("ゲートインパクト 敵・中 9 m", (240, 300, 1680, 1000), 0, 0.45), "V3": ("ゲートインパクト 敵・外 20 m", (240, 300, 1680, 1000), 0, 0.45),
      "V4": ("破甲 敵 6.5 m の当たり", (960, 380, 1340, 700), 0, 4.0), "V5": ("破甲 自機が受ける", (480, 480, 1440, 1000), 0, 4.0), "V6": ("構えの始まり", (300, 480, 1620, 1060), 0, 6.0), "V7": ("構えの終わり", (300, 480, 1620, 1060), -1, None),
      "V8": ("パネルが開く", (240, 420, 1680, 1000), 0, 0.6), "V9": ("制圧 2 倍の終わり", (240, 400, 1680, 1060), -1, None)}
d = sys.argv[1]; want = sys.argv[2].split(",") if len(sys.argv) > 2 else list(SC)
for s in want:
    nm, box, b, life = SC[s]; fs = sorted(f for f in os.listdir(d) if f.startswith(s + "_") and f.endswith(".jpg"))
    if not fs:
        print(s, nm, "枚なし = 未測定"); continue
    L = [lab(os.path.join(d, f), box) for f in fs]; B = L[b]
    E = np.array([np.maximum(np.sqrt(((x - B) ** 2).sum(-1)) - 3, 0).mean() for x in L]); pk = int(E.argmax()); n = len(E)
    spike = max((min(E[i] - E[i - 1], E[i] - E[i + 1]) for i in range(1, n - 1)), default=0) / max(E.max(), 1e-6)
    if life:
        aft = E[pk + 1:]; rb = max((aft[i + 1] - aft[i] for i in range(len(aft) - 1)), default=0) / max(E.max(), 1e-6)
        print("%s %s: 山 = コマ %d（%.3f 秒・寿命 %.2f 秒の %.0f %%）%s ｜ 山の後の跳ね返り 最大 %.1f %% %s ｜ 1 コマだけの光 %.1f %% ｜ E = %s" % (s, nm, pk, pk / 60, life, 100 * pk / 60 / life, "✅" if pk / 60 <= life / 4 else "🔴", 100 * rb, "✅" if rb <= .15 else "🔴", 100 * spike, " ".join("%.1f" % e for e in E[::max(1, n // 18)])))
    else:
        vis = [i for i in range(n) if E[i] > 0.04 * E.max()]; last = vis[-1] if vis else 0; drop = max(E[i] - E[i + 1] for i in range(n - 1)) / max(E.max(), 1e-6); di = int(np.argmax([E[i] - E[i + 1] for i in range(n - 1)]))
        print("%s %s: 最後に見えるコマ %d の強さ = 山の %.1f %% %s ｜ 1 コマの一番大きい落ち %.1f %%（コマ %d）｜ 1 コマだけの光 %.1f %% ｜ E = %s" % (s, nm, last, 100 * E[last] / E.max(), "✅" if E[last] / E.max() <= .08 else "🔴", 100 * drop, di, 100 * spike, " ".join("%.1f" % e for e in E[::max(1, n // 18)])))
