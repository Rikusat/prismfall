# -*- coding: utf-8 -*-
"""HUD4c 2: 秒読みの輪を回る白い光 = 見本 v4 と同じ瞬間（残り 5.00 から 0.05 秒ごとに 8 コマ）を並べ、頭の角度と明るさを測る。
  UE の枚 = xgear.CCHudMock 3・xgear.CCResp4MockRun 1・xgear.CCH4MotionSlow 10・xgear.CCHudStamp 1 で撮った置き場（枚の刻み = HUD の時計）。
  5.00 の瞬間 = ログ「[CC-RESP4] 輪を回る光: 始め … 5.00 の瞬間 = HUD の時計 X 秒（遅く S）」/ 見本 = 1.803 秒（数字の 5 → 4.97 と光の頭の当てはめ = 下の数）
  py -3 -X utf8 h4c_sweep.py <UE の置き場> <出力の jpg>
"""
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import h4_cmpG as g  # noqa: E402

g.TMP = "C:/xgear_tools/hud4c/mp4f"
MP = "C:/xgear_tools/incoming/hud4_motion_respawn_countdown_v4_20261215.mp4"
M0 = 1.803          # 見本の残り 5.00 の瞬間（秒）
CX, CY = 960.0, 640.0


def polar(img, r, ang):
    xs = CX + r * np.sin(ang)
    ys = CY - r * np.cos(ang)
    return img[np.round(ys).astype(int), np.round(xs).astype(int)]


def head(img, base):
    """基の枚との差（明るさ）を半径 106〜116 で角ごとに最大 → +40 を越える角の区間の先頭（時計回りの頭）と最大の差"""
    ang = np.radians(np.arange(0, 360, 1.0))
    d = np.max(np.stack([polar(img - base, r, ang) for r in range(106, 117)]), axis=0)
    hot = np.where(d > 40)[0]
    if len(hot) == 0:
        return None, float(d.max())
    # 区間（0° をまたぐ）の最後 = 頭
    s = set(hot.tolist())
    ends = [a for a in hot if (a + 1) % 360 not in s]
    best = max(ends, key=lambda a: d[a])
    return int(best), float(d.max())


def main():
    d, out = sys.argv[1], sys.argv[2]
    t0 = slow = None
    for ln in open(os.path.join(d, "ue.log"), encoding="utf-8", errors="replace"):
        m = re.search(r"5\.00 の瞬間 = HUD の時計 ([\d.]+) 秒（遅く ([\d.]+)）", ln)
        if m:
            t0, slow = float(m.group(1)), float(m.group(2))
            break
    st = g.stamps(d)
    print("5.00 の瞬間 = HUD の時計 %.3f 秒・遅く %.1f・刻みの読めた枚 %d" % (t0, slow, len(st)))
    gray = lambda im: np.asarray(im.convert("L")).astype(float)
    pre = min(st, key=lambda n: abs(st[n] - (t0 - 1.0 * slow * 0.1)))   # 5.00 の 0.1 秒前 = 光の無い基
    ue_base = gray(Image.open(os.path.join(d, pre + ".png")))
    mk_base = gray(g.mock_frame(MP, M0 - 0.10, "resp"))
    W = 300
    S = Image.new("RGB", (W * 8, W * 2 + 90), (20, 22, 28))
    dr = ImageDraw.Draw(S)
    f = g.font(22)
    dr.text((8, 4), "上 = 見本 v4（hud4_motion_respawn_countdown_v4）/ 下 = UE（10 倍遅く撮った枚・刻みの時計で選んだ）・残り 5.00 からの秒", fill=(230, 230, 230), font=f)
    rows = []
    for k in range(8):
        td = 0.05 * k
        n = min(st, key=lambda q: abs((st[q] - t0) / slow - td))
        tue = (st[n] - t0) / slow
        ue = Image.open(os.path.join(d, n + ".png")).convert("RGB")
        mk = g.mock_frame(MP, M0 + td, "resp")
        hu, pu = head(gray(ue), ue_base)
        hm, pm = head(gray(mk), mk_base)
        u = min(max(tue / 0.35, 0.0), 1.0)
        model = (360.0 * (u * u * (3 - 2 * u))) % 360 if tue >= 0 else None
        rows.append((td, n, tue, hm, hu, model, pm, pu))
        box = (int(CX - 150), int(CY - 150), int(CX + 150), int(CY + 150))
        S.paste(mk.crop(box), (k * W, 40))
        S.paste(g.clean(ue).crop(box), (k * W, 40 + W + 40))
        dr.text((k * W + 6, 40 + W + 6), "+%.2f 秒（UE +%.3f）" % (td, tue), fill=(255, 230, 120), font=f)
    S.save(out, quality=90)
    print("| 残り 5.00 から | 見本の頭 | UE の頭 | 式（0.35 秒・ease-in-out）| 見本の明るさの差 | UE の明るさの差 |")
    print("|---|---|---|---|---|---|")
    for td, n, tue, hm, hu, model, pm, pu in rows:
        print("| +%.2f（UE %s = +%.3f）| %s | %s | %s | +%.0f | +%.0f |" % (td, n, tue, "%d°" % hm if hm is not None else "無し", "%d°" % hu if hu is not None else "無し",
                                                               "%.0f°" % model if model is not None else "-", pm, pu))
    print("→", out)


if __name__ == "__main__":
    main()
