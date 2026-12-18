# -*- coding: utf-8 -*-
"""HUD4j: 部品 v3.3.1 の差分 zip を、上書きの前（か後）に確かめる。
  1. zip の PNG 54 枚の 1 枚ずつ: 置き場に同じ名前の物が在る・大きさが同じ
  2. 今の置き場の物（v3.3）との差の画素が、節の丸（中心から 半径 + 余白）の内だけに在るか。外に在れば名指し
  3. 節の丸の線の内の縁より完全に内の画素の不透明度の最大（v3.3 と v3.3.1）
  使い方: py -3 -X utf8 v331_check.py [--copy]    --copy = 確かめが全部通った時だけ、置き場へ写す（上書き）"""
import json
import os
import shutil
import sys
import numpy as np
from PIL import Image

Z = "C:/xgear_tools/hud4j/zip/XGEAR_HUD4_parts_v3_3_1_patch/"
B = "C:/Users/佐藤　陸/prismfall/prismfall/assets/ui/core_conquest/"
MAP = {"parts/": "hud4/parts/", "parts_red/": "hud4/parts_red/", "parts_nobar/": "hud4/parts_nobar/", "store/": "hud4_store/shell/",
       "x2/parts/": "hud4/x2/parts/", "x2/parts_red/": "hud4/x2/parts_red/", "x2/parts_nobar/": "hud4/x2/parts_nobar/", "x2/store/": "hud4/x2/store/"}
OTHER = {"src/draw.py": "hud4/src/draw.py", "src/make.py": "hud4/src/make.py", "ref/XGEAR_HUD4_parts_v3_3_1_node_fix.png": "hud4/ref/XGEAR_HUD4_parts_v3_3_1_node_fix.png",
         "README_v3_3_1.txt": "hud4/README_v3_3_1.txt"}
V = {e["name"]: e for e in json.load(open(B + "hud4/vertices/XGEAR_HUD4_parts_v3_vertices.json", encoding="utf-8"))}


def ws(w):
    return 1.0 if w < 1.8 else (2.0 if w < 2.8 else (3.0 if w < 4.0 else float(round(w))))


def core(fn):
    b = fn[len("XGEAR_HUD4_"):-4]
    for suf in ("_nobar_red", "_nobar", "_red"):
        if b.endswith(suf):
            return b[:-len(suf)]
    return b


def nodes(name, kx, sc=1.0):
    out = []
    for d in V[name]["items"]:
        if d.get("kind") == "N":
            out.append(((np.floor(d["x"]) + 0.5) * kx * sc, (np.floor(d["y"]) + 0.5) * kx * sc, d["r"] * kx * sc, ws(d["w"]) * kx * sc))
    return out


def main():
    rows, bad = [], 0
    pairs = []
    for zsub, dsub in MAP.items():
        d = Z + zsub
        for fn in sorted(os.listdir(d)):
            if fn.endswith(".png"):
                pairs.append((d + fn, B + dsub + fn, 2 if zsub.startswith("x2/") else 1))
    print("zip の PNG %d 枚" % len(pairs))
    tot_in = tot_out = 0
    for src, dst, kx in pairs:
        fn = os.path.basename(src)
        if not os.path.exists(dst):
            print("🔴 置き場に無い:", dst); bad += 1; continue
        a = np.asarray(Image.open(dst).convert("RGBA")).astype(int)
        b = np.asarray(Image.open(src).convert("RGBA")).astype(int)
        if a.shape != b.shape:
            print("🔴 大きさが違う:", fn, a.shape, b.shape); bad += 1; continue
        name = core(fn)
        sc = 0.62 if name == "store_reserve_slot" else 1.0   # 予約の口 = 品の枠の 0.62 倍で描き出す（README v3）
        nd = nodes(name if name in V else "item_slot", kx) if name in V else []
        if name == "store_reserve_slot":
            nd = [(x * 0.62, y * 0.62, r * 0.62, w * 0.62) for (x, y, r, w) in nodes("store_reserve_slot", kx)]
        d = np.abs(a - b).max(axis=2)
        ch = d > 0
        yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
        near = np.zeros(ch.shape, bool)
        in_max_old = in_max_new = 0
        for (cx, cy, r, w) in nd:
            dc = np.hypot(xx + 0.5 - cx, yy + 0.5 - cy)
            near |= dc <= r + w + 10 * kx           # 丸の線の外の縁 + 光のにじみの分（10 px）
            ins = dc + 0.7072 <= r - w / 2
            if ins.any():
                in_max_old = max(in_max_old, int(a[..., 3][ins].max()))
                in_max_new = max(in_max_new, int(b[..., 3][ins].max()))
        n_in, n_out = int((ch & near).sum()), int((ch & ~near).sum())
        tot_in += n_in; tot_out += n_out
        # 丸の内の不透明度: 0 が望み。2 倍の版の選ばれた枠は、内の縁に接する画素に 10 / 255 以下が残る（丸の線の縁のぼかし・測った = 中心から 7.0〜7.1 px・内の縁 8.0 px）= 12 までは通す
        flag = "✅" if (n_out == 0 and in_max_new <= 12) else "🔴"
        if flag == "🔴":
            bad += 1
        rows.append("%s %-46s x%d 節 %d ｜ 変わった画素: 節のまわり %5d・ほか %4d（差の最大 %3d）｜ 丸の内の不透明度の最大: v3.3 %3d → v3.3.1 %3d"
                    % (flag, os.path.relpath(src, Z).replace(os.sep, "/"), kx, len(nd), n_in, n_out, int(d.max()), in_max_old, in_max_new))
    print("\n".join(rows))
    print("[V331] 枚 %d ｜ 変わった画素 = 節のまわり %d・ほか %d ｜ 🔴 %d" % (len(pairs), tot_in, tot_out, bad))
    if "--copy" in sys.argv:
        if bad:
            print("🔴 確かめが通っていない = 写さない")
            return 1
        n = 0
        for src, dst, _kx in pairs:
            shutil.copyfile(src, dst); n += 1
        for zs, ds in OTHER.items():
            shutil.copyfile(Z + zs, B + ds); n += 1
        print("[V331] 写した %d 個（PNG %d + 台本 2 + 比べの画 1 + README 1）" % (n, len(pairs)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
