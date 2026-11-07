# -*- coding: utf-8 -*-
"""C-2N-C: 建てた盤面で「コア（と光の輪 B）の制圧の状態が色で読めるか」を数える（同じランの A/B）。

  型抜き（どの画素がコア / 光の輪 / 群生か）= ue_mark_frac.marked（印の材 = 光を受けないマゼンタ）を
  「ブルームと霧を切った枚どうし」で取る（基準 = 印なし M0 / 印 = Mcore・Mring・Mcrys）。
  状態の枚 = ブルームと霧はそのまま（Ric が見る絵）。型抜きの中の画素の Lab の平均・彩度・色相と、
  状態どうしの差（ΔE76・色相の差）・画素ごとの最寄りの状態（中立 / 青 / 赤 の平均のどれに近いか）を出す。

  🔴 陰性対照 = 中立の枚 A と、最後に戻した枚 A2 の差（同じ状態どうし = 0 に近いこと）・
     中立の枚でコアの画素が青 / 赤の窓に入る割合（状態の色が出ていないこと）。
  🔴 陽性対照 = 争奪を青の端で止めた枚（PulseHold 0）≈ 青 / 赤の端（PulseHold 1）≈ 赤。

  使い方: py -3 -X utf8 tools/c2n/kit/ue_state_color.py <框の dir> <框の名前,…> --map "A=_A,blue=_B1,…" --mask "M0=_B8,core=_B9,…"
"""
import argparse
import glob
import json
import math
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ue_mark_frac import _lab, marked  # noqa: E402

BLUE_H, RED_H = 277.5, 7.5      # 設計の線形 RGB の Lab の色相（チームの青 / 赤 = REPORT_C2NB）= 窓の中心。描いた枚の色相は表で見る


def _hdiff(a, b):
    d = abs(a - b) % 360.0
    return min(d, 360.0 - d)


def stats(lab, m):
    px = lab[m]
    if px.shape[0] == 0:
        return None
    L, a, b = px[:, 0].mean(), px[:, 1].mean(), px[:, 2].mean()
    C = math.hypot(a, b)
    h = (math.degrees(math.atan2(b, a)) + 360.0) % 360.0
    Cp = np.hypot(px[:, 1], px[:, 2])
    hp = (np.degrees(np.arctan2(px[:, 2], px[:, 1])) + 360.0) % 360.0
    dB = np.minimum(np.abs(hp - BLUE_H) % 360.0, 360.0 - np.abs(hp - BLUE_H) % 360.0)
    dR = np.minimum(np.abs(hp - RED_H) % 360.0, 360.0 - np.abs(hp - RED_H) % 360.0)
    return {"L": round(float(L), 1), "a": round(float(a), 1), "b": round(float(b), 1), "C": round(C, 1), "h": round(h, 1),
            "n": int(px.shape[0]),
            "in_blue": round(float(((dB < 30) & (Cp >= 20)).mean()), 3), "in_red": round(float(((dR < 30) & (Cp >= 20)).mean()), 3),
            "neutral": round(float((Cp < 12).mean()), 3), "mean_lab": [float(L), float(a), float(b)]}


def de(s1, s2):
    return round(float(np.linalg.norm(np.array(s1["mean_lab"]) - np.array(s2["mean_lab"]))), 1)


def nearest(lab, m, refs):
    """画素ごとに最寄りの状態（refs = {名前: 平均 Lab}）。戻り = {名前: 割合}"""
    px = lab[m]
    if px.shape[0] == 0 or not refs:
        return {}
    names = list(refs)
    R = np.array([refs[k] for k in names])
    d = np.linalg.norm(px[:, None, :] - R[None, :, :], axis=-1)
    k = d.argmin(axis=1)
    return {names[i]: round(float((k == i).mean()), 3) for i in range(len(names))}


def one(d, name, smap, mmap):
    def f(sfx):
        c = sorted(glob.glob(os.path.join(d, "frame_*_%s%s.png" % (name, sfx))))
        return c[0] if c else None
    out = {"frame": name}
    p0 = f(mmap["M0"])
    if not p0:
        return {"frame": name, "missing": "M0"}
    masks = {}
    for k, sfx in mmap.items():
        if k == "M0":
            continue
        pm = f(sfx)
        if pm:
            masks[k] = marked(p0, pm)
    H, W = next(iter(masks.values())).shape if masks else (0, 0)
    out["frac"] = {k: round(100.0 * float(v.mean()), 3) for k, v in masks.items()}
    labs = {}
    for st, sfx in smap.items():
        p = f(sfx)
        if p:
            labs[st] = _lab(np.asarray(Image.open(p).convert("RGB")))
    out["states"] = {}
    for reg, m in masks.items():
        out["states"][reg] = {st: stats(lab, m) for st, lab in labs.items()}
    # 状態どうしの差（コアと光の輪）+ 群生との差
    pairs = [("A", "blue"), ("A", "red"), ("blue", "red"), ("A", "A2"), ("blue", "hold_blue"), ("red", "hold_red"),
             ("A", "trans_A"), ("blue", "trans_blue"), ("trans_A", "trans_blue")]
    out["dE"] = {}
    for reg in ("core", "ring"):
        S = out["states"].get(reg) or {}
        out["dE"][reg] = {"%s~%s" % p: de(S[p[0]], S[p[1]]) for p in pairs if S.get(p[0]) and S.get(p[1])}
        out["dE"][reg].update({"%s~%s.dh" % p: round(_hdiff(S[p[0]]["h"], S[p[1]]["h"]), 1) for p in pairs[:3] if S.get(p[0]) and S.get(p[1])})
    # 群生の色（中立の枚）とコアの中立 / 青の差 = 群生と色で分かれるか・チームの青が群生に紛れないか
    if "crys" in masks and "core" in masks and "A" in labs:
        cs = stats(labs["A"], masks["crys"])
        out["crys_A"] = cs
        for st in ("A", "blue", "trans_A"):
            if st in labs:
                s = out["states"]["core"].get(st)
                if s and cs:
                    out["dE"]["core"]["%s~crys" % st] = de(s, cs)
                    out["dE"]["core"]["%s~crys.dh" % st] = round(_hdiff(s["h"], cs["h"]), 1)
    # 画素ごとの最寄り（コア）: 基準 = この框の 中立 / 青 / 赤 の平均
    S = out["states"].get("core") or {}
    refs = {k: S[k]["mean_lab"] for k in ("A", "blue", "red") if S.get(k)}
    out["nearest"] = {}
    for st in ("A", "blue", "red", "hold_blue", "hold_red", "live", "trans_A", "trans_blue", "A2"):
        if st in labs and "core" in masks:
            out["nearest"][st] = nearest(labs[st], masks["core"], refs)
    out["W"], out["H"] = int(W), int(H)
    return out


def parse_map(s):
    return dict(kv.split("=", 1) for kv in s.split(",") if kv)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("names")
    ap.add_argument("--map", required=True, help="状態の名前=接尾辞（A・blue・red・hold_blue・hold_red・live・trans_A・trans_blue・A2）")
    ap.add_argument("--mask", required=True, help="型抜き = M0（印なし・ブルームと霧を切った枚）・core・ring・crys")
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    smap, mmap = parse_map(a.map), parse_map(a.mask)
    res = [one(a.dir, n, smap, mmap) for n in a.names.split(",")]
    for r in res:
        if r.get("missing"):
            print("%-6s 🔴 枚が無い（%s）" % (r["frame"], r["missing"]))
            continue
        print("%-6s 写る %% = %s" % (r["frame"], r["frac"]))
        for reg in ("core", "ring"):
            S = r["states"].get(reg) or {}
            row = " ｜ ".join("%s L%.0f C%.0f h%.0f 青%.0f%% 赤%.0f%%" % (st, s["L"], s["C"], s["h"], 100 * s["in_blue"], 100 * s["in_red"])
                             for st, s in S.items() if s)
            print("   %-4s %s" % (reg, row))
            print("        ΔE %s" % r["dE"].get(reg))
        if r.get("crys_A"):
            c = r["crys_A"]
            print("   群生 L%.0f C%.0f h%.0f" % (c["L"], c["C"], c["h"]))
        print("   最寄り（コア）%s" % r["nearest"])
    if a.json:
        for r in res:
            for reg in (r.get("states") or {}).values():
                for s in reg.values():
                    if s:
                        s.pop("mean_lab", None)
            if r.get("crys_A"):
                r["crys_A"].pop("mean_lab", None)
        json.dump(res, open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
