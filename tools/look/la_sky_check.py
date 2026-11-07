# -*- coding: utf-8 -*-
"""L-A（docs/80 §13.5 夕暮れ）: 盤面 B の同じランの A/B の框から、夕暮れの太陽の検査を数える。

  框 = Saved/Screenshots/XGearAuto/frame_NN_<名前>_<状態>.png（xgear.CCRig 8・xgear.CCFrameABCmdA/B）。
  型抜き = 同じランの印の状態（xgear.CCKitMark・光を受けないマゼンタ）と、その基準の状態（ブルームと霧を切った枚）の差（tools/c2n/kit/ue_mark_frac.py と同じ判定）。
    🔴 型抜きは光の状態に依らない（形だけ）= 1 回の印で全部の光の状態に使える。
  数える物（状態ごと・框ごと）:
    ① 陣営の明るさの差（C-2N 7.8 ②）: 青の框と赤の写しの框（<名前>R）の平均の L*（空とチーム色を除く）の差 % = ±3% 以内
    ② 暗い東の側（C-2N 7.8 ④ の作法）: 框の L* の p10（空・チーム色を除く）と潰れ（L* < 12 の割合）+ 構造物の面の p10。🔴 目安 p10 ≥ 37・潰れ 0%
    ③ 発光が映えるか（C-2N 7.7 の目安）: コア・結晶・チーム色の L*・彩度 C*・白飛び（L* > 95）・まわりの輪との L* の差（≥ +10）
    ④ 陰性対照: A と A2（同じ状態へ戻した枚）の L* の差の平均（0 に近いこと = 計器が動く物を拾っていない）
  使い方: py -3 -X utf8 tools/look/la_sky_check.py <框の dir> --states A,B1,...,A2 --names B1=空22,... [--off B9 --struct B10 --all B11 --team B12 --core B13 --crystal B14] [--json out.json]
"""
import argparse
import glob
import json
import os
import sys

import numpy as np
from PIL import Image, ImageFilter


def _lab(rgb):
    c = rgb.astype(np.float32) / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    X = c[..., 0] * 0.4124 + c[..., 1] * 0.3576 + c[..., 2] * 0.1805
    Y = c[..., 0] * 0.2126 + c[..., 1] * 0.7152 + c[..., 2] * 0.0722
    Z = c[..., 0] * 0.0193 + c[..., 1] * 0.1192 + c[..., 2] * 0.9505

    def f(t):
        return np.where(t > 0.008856, np.cbrt(t), 7.787 * t + 16.0 / 116.0)
    fx, fy, fz = f(X / 0.9505), f(Y), f(Z / 1.089)
    return np.stack([116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)], -1)


def frame(d, name, sfx):
    c = sorted(glob.glob(os.path.join(d, "frame_*_%s_%s.png" % (name, sfx))))
    return c[0] if c else None


def load_lab(p):
    return _lab(np.asarray(Image.open(p).convert("RGB")))


def marked(off_lab, mark_lab):
    dE = np.linalg.norm(off_lab - mark_lab, axis=-1)
    h = (np.degrees(np.arctan2(mark_lab[..., 2], mark_lab[..., 1])) + 360.0) % 360.0
    C = np.hypot(mark_lab[..., 1], mark_lab[..., 2])
    return (dE > 20.0) & (h > 300.0) & (h < 345.0) & (C > 30.0)


def erode(m, k=3):
    return np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(k))) > 127


def dilate(m, k):
    return np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(k))) > 127


def glow(L, C, m, ring_px=14):
    if m.sum() < 20:
        return None
    ring = dilate(m, 2 * ring_px + 1) & ~m
    o = {"px": int(m.sum()), "L": float(L[m].mean()), "C": float(C[m].mean()), "blown": float((L[m] > 95).mean())}
    o["dL"] = o["L"] - float(L[ring].mean()) if ring.any() else None
    return o


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--frames", default="v3,d1,d1R,d2m,d3m,d3mR,d6,ge,m2")
    ap.add_argument("--states", default="A,B1,B2,B3,B4,B5,B6,B7,B8,A2")
    ap.add_argument("--names", default="")
    ap.add_argument("--off", default="B9")
    ap.add_argument("--struct", default="B10")
    ap.add_argument("--all", default="B11")
    ap.add_argument("--team", default="B12")
    ap.add_argument("--core", default="B13")
    ap.add_argument("--crystal", default="B14")
    ap.add_argument("--pairs", default="d1,d3m")
    ap.add_argument("--east", default="d3m,d3mR")
    ap.add_argument("--west", default="d2m")
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    names = dict(kv.split("=", 1) for kv in a.names.split(",") if "=" in kv)
    frames = [f for f in a.frames.split(",") if f]
    states = [s for s in a.states.split(",") if s]
    out = {"frames": {}, "pairs": {}, "neg": {}}
    masks = {}
    for fn in frames:
        po = frame(a.dir, fn, a.off)
        if not po:
            print("[LA-SKY-CHK] %s 🔴 型抜きの基準の枚が無い（%s）" % (fn, a.off))
            continue
        off = load_lab(po)
        mk = {}
        for key, st in (("struct", a.struct), ("all", a.all), ("team", a.team), ("core", a.core), ("crystal", a.crystal)):
            pm = frame(a.dir, fn, st)
            mk[key] = marked(off, load_lab(pm)) if pm else None
        sky = ~dilate(mk["all"], 3) if mk["all"] is not None else np.zeros(off.shape[:2], bool)
        team = dilate(mk["team"], 5) if mk["team"] is not None else np.zeros(off.shape[:2], bool)
        mk["keep"] = ~sky & ~team
        mk["struct_e"] = erode(mk["struct"]) if mk["struct"] is not None else None
        masks[fn] = mk
        print("[LA-SKY-CHK] %-5s 型抜き: 空 %.1f%%・チーム色 %.1f%%・構造物 %.1f%%・コア %.2f%%・結晶 %.2f%%" % (
            fn, 100 * sky.mean(), 100 * team.mean(), 100 * (mk["struct"].mean() if mk["struct"] is not None else 0),
            100 * (mk["core"].mean() if mk["core"] is not None else 0), 100 * (mk["crystal"].mean() if mk["crystal"] is not None else 0)))
    for fn in frames:
        if fn not in masks:
            continue
        mk = masks[fn]
        rows = {}
        for st in states:
            p = frame(a.dir, fn, st)
            if not p:
                continue
            lab = load_lab(p)
            L, C = lab[..., 0], np.hypot(lab[..., 1], lab[..., 2])
            k = mk["keep"]
            r = {"L": float(L[k].mean()), "p10": float(np.percentile(L[k], 10)), "crushed": float((L[k] < 12).mean())}
            if mk["struct_e"] is not None and mk["struct_e"].sum() > 50:
                r["struct_p10"] = float(np.percentile(L[mk["struct_e"]], 10))
                r["struct_med"] = float(np.median(L[mk["struct_e"]]))
            for g in ("core", "crystal", "team"):
                if mk[g] is not None:
                    r[g] = glow(L, C, erode(mk[g]) if mk[g].sum() > 200 else mk[g])
            rows[st] = r
        out["frames"][fn] = rows
        # 陰性対照 A ↔ A2
        pa, pa2 = frame(a.dir, fn, "A"), frame(a.dir, fn, "A2")
        if pa and pa2:
            out["neg"][fn] = float(np.abs(load_lab(pa)[..., 0] - load_lab(pa2)[..., 0]).mean())
    # 陣営の明るさの差（青の框 ↔ 赤の写し）
    for pn in [p for p in a.pairs.split(",") if p]:
        if pn not in masks or pn + "R" not in masks:
            continue
        res = {}
        for st in states:
            fa, fb = frame(a.dir, pn, st), frame(a.dir, pn + "R", st)
            if not (fa and fb):
                continue
            LA_, LB_ = load_lab(fa)[..., 0], load_lab(fb)[..., 0]
            la, lb = float(LA_[masks[pn]["keep"]].mean()), float(LB_[masks[pn + "R"]["keep"]].mean())
            res[st] = {"LA": la, "LB": lb, "diff_pct": 100.0 * (lb - la) / max(la, 1e-6), "flip_mad": float(np.abs(LA_ - LB_[:, ::-1]).mean())}
        out["pairs"][pn] = res
    # 表
    def nm(st):
        return "%s（%s）" % (st, names[st]) if st in names else st
    print("\n[LA-SKY-CHK] 陰性対照 A ↔ A2（L* の差の平均）: " + " ・ ".join("%s %.2f" % (f, v) for f, v in out["neg"].items()))
    for pn, res in out["pairs"].items():
        print("[LA-SKY-CHK] 陣営の差 %s / %sR: " % (pn, pn) + " ・ ".join("%s %+.2f%%（反転の差 %.1f）" % (nm(st), v["diff_pct"], v["flip_mad"]) for st, v in res.items()))
    for side, lst in (("東", a.east), ("西", a.west)):
        for fn in [f for f in lst.split(",") if f]:
            if fn not in out["frames"]:
                continue
            print("[LA-SKY-CHK] %s %-5s " % (side, fn) + " ・ ".join(
                "%s L* %.1f p10 %.1f 潰れ %.1f%% 構造 p10 %s" % (nm(st), r["L"], r["p10"], 100 * r["crushed"], ("%.1f" % r["struct_p10"]) if "struct_p10" in r else "—")
                for st, r in out["frames"][fn].items()))
    for g, jp in (("core", "コア"), ("crystal", "結晶"), ("team", "チーム色")):
        for fn, rows in out["frames"].items():
            cells = []
            for st, r in rows.items():
                v = r.get(g)
                if v:
                    cells.append("%s L* %.0f C %.0f 白飛び %.0f%% 差 %+.1f" % (nm(st), v["L"], v["C"], 100 * v["blown"], v["dL"] if v["dL"] is not None else float("nan")))
            if cells:
                print("[LA-SKY-CHK] %s %-5s %s" % (jp, fn, " ・ ".join(cells)))
    if a.json:
        json.dump(out, open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
