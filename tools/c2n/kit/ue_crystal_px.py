# -*- coding: utf-8 -*-
"""C-2N-G: 結晶の画素の計器（質感の版 = 画素のゲートの基準が動く = 前後の値を記録する・登録はしない）。
   型抜き = 計測の枚（不透明の奥行きの色 IDO・xgear.CCCrystalLook 3）から群生 / コアの画素を読む（ue_sort_check.classify と同じ規則）= 見えの枚と同じ框・同じラン。
   見えの枚（look 0 / 1 / 2）ごとに:
     ① 白い照り返しの点（C-2N-C ②・v201）: 群生の型抜きの中の「ほぼ白（L* > 95・彩度 < 5）」の小さな塊（2〜40 画素）の数
     ② コアの白い筋（C-2N-C ④）: コアの型抜きの中で、いちばん明るい成分 ≥ 0.93（237/255）の画素の数と割合
     ③ 明るさ L* の中央値と p95（群生 / コア）・彩度の平均（群生）
   使い方: py -3 -X utf8 tools/c2n/kit/ue_crystal_px.py --dir <框の dir> --mask B4 --looks A,B1,B2 --names xcp,xcr,... [--json out.json]
"""
import argparse
import glob
import json
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ue_mark_frac import _lab  # noqa: E402
from ue_sort_check import classify  # noqa: E402


def fr(d, name, sfx):
    c = sorted(glob.glob(os.path.join(d, "frame_*_%s_%s.png" % (name, sfx))))
    return c[0] if c else None


def blobs(mask, lo=2, hi=40):
    """連結成分（4 近傍）のうち大きさ lo〜hi の数"""
    from collections import deque
    H, W = mask.shape
    seen = np.zeros_like(mask, dtype=bool)
    n = 0
    ys, xs = np.nonzero(mask)
    for y0, x0 in zip(ys, xs):
        if seen[y0, x0]:
            continue
        q = deque([(y0, x0)])
        seen[y0, x0] = True
        sz = 0
        while q:
            y, x = q.popleft()
            sz += 1
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                yy, xx = y + dy, x + dx
                if 0 <= yy < H and 0 <= xx < W and mask[yy, xx] and not seen[yy, xx]:
                    seen[yy, xx] = True
                    q.append((yy, xx))
        if lo <= sz <= hi:
            n += 1
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--mask", default="B4")
    ap.add_argument("--looks", default="B1,A,B2")
    ap.add_argument("--names", required=True)
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    names = [n for n in a.names.replace(",", " ").split() if n]
    looks = [n for n in a.looks.replace(",", " ").split() if n]
    acc = {lk: {"outer_px": 0, "core_px": 0, "white_blobs": 0, "core_bright": 0, "L_outer": [], "L_core": [], "sat_outer": [], "frames": 0} for lk in looks}
    rows = []
    for nm in names:
        pm = fr(a.dir, nm, a.mask)
        if not pm:
            rows.append({"frame": nm, "missing": "mask"})
            continue
        crys, core = classify(np.asarray(Image.open(pm).convert("RGB")).astype(np.int32))
        row = {"frame": nm, "outer_px": int(crys.sum()), "core_px": int(core.sum())}
        for lk in looks:
            p = fr(a.dir, nm, lk)
            if not p:
                row[lk] = "missing"
                continue
            img = np.asarray(Image.open(p).convert("RGB"))
            lab = _lab(img)
            L = lab[..., 0]
            chroma = np.sqrt(lab[..., 1] ** 2 + lab[..., 2] ** 2)
            white = (L > 95) & (chroma < 5) & crys
            nb = blobs(white)
            mx = img.max(axis=2)
            cb = int(((mx >= 237) & core).sum())
            hsv = np.asarray(Image.open(p).convert("HSV")).astype(np.float32) / 255.0
            r = {"white_blobs": nb, "core_bright": cb, "core_bright_pct": (100.0 * cb / max(1, int(core.sum()))),
                 "L_outer_med": float(np.median(L[crys])) if crys.any() else None, "L_outer_p95": float(np.percentile(L[crys], 95)) if crys.any() else None,
                 "L_core_med": float(np.median(L[core])) if core.any() else None, "L_core_p95": float(np.percentile(L[core], 95)) if core.any() else None,
                 "sat_outer": float(hsv[..., 1][crys].mean()) if crys.any() else None}
            row[lk] = r
            A = acc[lk]
            A["frames"] += 1
            A["outer_px"] += int(crys.sum())
            A["core_px"] += int(core.sum())
            A["white_blobs"] += nb
            A["core_bright"] += cb
            if crys.any():
                A["L_outer"].append(L[crys])
                A["sat_outer"].append(hsv[..., 1][crys])
            if core.any():
                A["L_core"].append(L[core])
        rows.append(row)
    print("[CRYS-PX] 型抜き = %s（計測の枚）・框 %d" % (a.mask, len(names)))
    print("  | look | 框 | 群生の画素 | ① 白い点（塊） | コアの画素 | ② コア ≥0.93 の画素（%%） | 群生 L* 中央 / p95 | コア L* 中央 / p95 | 群生の彩度 |")
    summ = {}
    for lk in looks:
        A = acc[lk]
        Lo = np.concatenate(A["L_outer"]) if A["L_outer"] else np.array([0.0])
        Lc = np.concatenate(A["L_core"]) if A["L_core"] else np.array([0.0])
        So = np.concatenate(A["sat_outer"]) if A["sat_outer"] else np.array([0.0])
        summ[lk] = {"frames": A["frames"], "outer_px": A["outer_px"], "white_blobs": A["white_blobs"], "core_px": A["core_px"], "core_bright": A["core_bright"],
                    "core_bright_pct": 100.0 * A["core_bright"] / max(1, A["core_px"]), "L_outer_med": float(np.median(Lo)), "L_outer_p95": float(np.percentile(Lo, 95)),
                    "L_core_med": float(np.median(Lc)), "L_core_p95": float(np.percentile(Lc, 95)), "sat_outer": float(So.mean())}
        s_ = summ[lk]
        print("  | %s | %d | %s | %d | %s | %s（%.2f%%） | %.1f / %.1f | %.1f / %.1f | %.3f |"
              % (lk, s_["frames"], format(s_["outer_px"], ","), s_["white_blobs"], format(s_["core_px"], ","), format(s_["core_bright"], ","), s_["core_bright_pct"],
                 s_["L_outer_med"], s_["L_outer_p95"], s_["L_core_med"], s_["L_core_p95"], s_["sat_outer"]))
    if a.json:
        json.dump({"rows": rows, "summary": summ}, open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
