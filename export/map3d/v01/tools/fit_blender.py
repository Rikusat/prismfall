# -*- coding: utf-8 -*-
"""fit_blender.py — v01b: Blender で描いた「光ごとの画」（bl_color_test.py）を、ゲームの見本の画（ref_game_*）に合わせる。UE なし・GPU なし。
モデル（Blender のコンポジターと色の管理でそのまま組める形だけ）:
  線形 = 周辺減光(a) × ( Σ 強さ_i × 光の画_i + 強さ_bg × (1 − α) × 全周の画 )
  見え = Blender の View Transform（+ Look）( 彩度 s で広げた線形 )        ← 3 次元の表（bl_vt_lut.py）で写す
強さ = World（空の光）・太陽（W/m²）・光の線・資産の焼いた発光・unlit（雲海と霧）・結晶（藤色 / 白）・ランタン（夜）・背景（カメラから見える空）
段 1: すべての View Transform で強さを当てる（s = 1.1・a = 0.1）→ 段 2: 上位で s と a を振る → 段 3: 一番の組で結晶の色を色ごとに当てる。
使い方: py -3 -X utf8 fit_blender.py stage1 | stage2 | stage3"""
import json
import math
import os
import sys
import time

import numpy as np

sys.path.append("C:/xgear_tools/map3d/pylib")
import OpenEXR  # noqa: E402
import scipy.ndimage as ndi  # noqa: E402
from PIL import Image  # noqa: E402
from scipy.optimize import least_squares  # noqa: E402

W0 = "C:/xgear_tools/map3d"
O = W0 + "/out/bl_color"
VTD = W0 + "/out/bl_vt"
EXP = "C:/Users/佐藤　陸/prismfall/prismfall/export/map3d/v01"
KEYS = ["t0000_morning", "t0090_day", "t0180_sunset", "t0300_night"]
VIEWS = ["aerial_v3", "core_low", "halo_road_lookup", "island_aerial", "bridge_near"]
RW, RH = 800, 450
LW = np.array([0.2126, 0.7152, 0.0722])
LJ = json.load(open(VTD + "/luts.json"))
LO, HI, N = LJ["lo"], LJ["hi"], LJ["n"]
SKIP_DUP = {"Standard__Medium_Contrast", "AgX__AgX__Base_Contrast", "Khronos_PBR_Neutral__Medium_Contrast", "Filmic__Medium_Contrast"}
LUTS = {k: np.load("%s/%s.npy" % (VTD, k)) for k in LJ["luts"] if k not in SKIP_DUP}
CLS = {"sky": (0, 0, 0), "floor": (255, 0, 0), "crys": (0, 255, 0), "core": (0, 255, 255), "sea": (255, 255, 0), "glow": (255, 0, 255), "other": (0, 0, 255)}
CAMS = json.load(open(EXP + "/sky/ref_cameras.json", encoding="utf-8"))["views"]


def exr(p):
    ch = OpenEXR.File(p).channels()
    if "RGBA" in ch:
        return ch["RGBA"].pixels.astype(np.float64)
    if "RGB" in ch:
        return ch["RGB"].pixels.astype(np.float64)
    return np.dstack([ch[c].pixels for c in "RGBA" if c in ch]).astype(np.float64)


def ray_dirs(cam, w, h):
    b = cam["blender"]
    a, bb, gg = [math.radians(v) for v in b["rotation_euler_xyz_deg"]]
    rx = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    ry = np.array([[math.cos(bb), 0, math.sin(bb)], [0, 1, 0], [-math.sin(bb), 0, math.cos(bb)]])
    rz = np.array([[math.cos(gg), -math.sin(gg), 0], [math.sin(gg), math.cos(gg), 0], [0, 0, 1]])
    R = rz @ ry @ rx
    tx = math.tan(math.radians(cam["hfov_deg"]) / 2)
    ty = tx * h / w
    X, Y = np.meshgrid(((np.arange(w) + 0.5) / w * 2 - 1) * tx, (1 - (np.arange(h) + 0.5) / h * 2) * ty)
    d = np.dstack([X, Y, -np.ones_like(X)]) @ R.T
    return d / np.linalg.norm(d, axis=2, keepdims=True)


def sample_equirect(img, d):
    H, Wd = img.shape[:2]
    u = 0.5 - np.arctan2(d[..., 1], d[..., 0]) / (2 * math.pi)
    v = 0.5 - np.arcsin(np.clip(d[..., 2], -1, 1)) / math.pi
    x = np.clip((u * Wd).astype(int) % Wd, 0, Wd - 1)
    y = np.clip((v * H).astype(int), 0, H - 1)
    return img[y, x]


def apply_lut(lut, x):
    lx = (np.log2(np.maximum(x, 2.0 ** LO)) - LO) / (HI - LO) * (N - 1)
    lx = np.clip(lx, 0, N - 1)
    c = lx.reshape(-1, 3).T
    out = np.stack([ndi.map_coordinates(lut[..., k], c, order=1, mode="nearest") for k in range(3)], -1)
    return out.reshape(x.shape)


def satmix(x, s):
    L = (x @ LW)[..., None]
    return np.maximum(L + s * (x - L), 0.0)


PASSES = ["world", "sun", "glow", "aemis", "unlit", "crysF", "crysC", "lamp", "bg"]


def load_time(key, step):
    rows = []
    sky = exr(EXP + "/sky/%s/sky_%s.exr" % (key, key))[..., :3]
    for v in VIEWS:
        P = {}
        for pn in ("world", "sun", "glow", "aemis", "unlit", "crys", "lamp"):
            p = "%s/%s_%s_%s.exr" % (O, key, v, pn)
            P[pn] = exr(p) if os.path.exists(p) else None
        alpha = P["world"][..., 3]
        mask = np.asarray(Image.open("%s/mask_%s.png" % (O, v)).convert("RGB"), dtype=np.int32)
        cls = np.full(mask.shape[:2], "other", dtype=object)
        for nm, c in CLS.items():
            cls[np.all(np.abs(mask - np.array(c)) < 40, axis=2)] = nm
        bg = sample_equirect(sky, ray_dirs(CAMS[v], RW, RH)) * (1.0 - alpha)[..., None]
        crys = P["crys"][..., :3]
        stack = [P["world"][..., :3], P["sun"][..., :3], P["glow"][..., :3], P["aemis"][..., :3], P["unlit"][..., :3],
                 crys * (cls == "crys")[..., None], crys * (cls == "core")[..., None],
                 P["lamp"][..., :3] if P["lamp"] is not None else np.zeros_like(crys), bg]
        game = np.asarray(Image.open(EXP + "/" + CAMS[v]["images"][key]).convert("RGB").resize((RW, RH), Image.BILINEAR), dtype=np.float64) / 255.0
        yy, xx = np.mgrid[0:RH, 0:RW]
        nx = (xx + 0.5) / RW * 2 - 1
        ny = ((yy + 0.5) / RH * 2 - 1) * RH / RW
        r2 = nx * nx + ny * ny
        sl = (slice(step // 2, None, step), slice(step // 2, None, step))
        rows.append({"view": v, "P": np.stack([s_[sl].reshape(-1, 3) for s_ in stack], axis=1),
                     "game": game[sl].reshape(-1, 3), "r2": r2[sl].ravel(), "cls": cls[sl].ravel()})
    return rows


def forward(P, r2, wts, s, a, lut, crys_rgb=None):
    w = np.asarray(wts)
    lin = np.einsum("mkc,k->mc", P, w)
    if crys_rgb is not None:
        lin = lin + P[:, 5, :] * (crys_rgb[0] - w[5]) + P[:, 6, :] * (crys_rgb[1] - w[6])
    lin = lin * (1.0 / (1.0 + a * r2) ** 2)[:, None]
    return apply_lut(lut, satmix(lin, s))


def fit(data, lut, s, a, night, x0=None, crys_rgb=False):
    P = np.concatenate([d["P"] for d in data])
    G = np.concatenate([d["game"] for d in data])
    r2 = np.concatenate([d["r2"] for d in data])
    act = [i for i, n in enumerate(PASSES) if n != "lamp" or night]
    k0 = np.array([1.0, 3.0, 1.0, 0.3, 1.0, 1.0, 1.0, 1.0, 1.0])
    if x0 is not None:
        k0 = np.array(x0, dtype=float)
    nb = len(act)

    def unpack(z):
        w = np.zeros(len(PASSES))
        w[act] = np.exp(z[:nb])
        cr = None
        if crys_rgb:
            cr = (np.exp(z[nb:nb + 3]), np.exp(z[nb + 3:nb + 6]))
        return w, cr

    def res(z):
        w, cr = unpack(z)
        return (forward(P, r2, w, s, a, lut, cr) - G).ravel()

    z0 = np.log(np.maximum(k0[act], 1e-4))
    if crys_rgb:
        z0 = np.concatenate([z0, np.log(np.maximum([k0[5]] * 3, 1e-4)), np.log(np.maximum([k0[6]] * 3, 1e-4))])
    z0 = np.clip(z0, -8.9, 6.9)
    r = least_squares(res, z0, loss="soft_l1", f_scale=0.05, bounds=(-9, 7), x_scale=1.0, diff_step=1e-3, max_nfev=200)
    w, cr = unpack(r.x)
    return w, cr, r


def errors(data, w, s, a, lut, cr=None):
    out = {}
    tot, n = 0.0, 0
    per = {}
    for d in data:
        pred = forward(d["P"], d["r2"], w, s, a, lut, cr)
        e = np.abs(pred - d["game"]).mean(axis=1) * 255
        tot += e.sum()
        n += len(e)
        for c in CLS:
            m = d["cls"] == c
            if m.any():
                per.setdefault(c, [0.0, 0])
                per[c][0] += e[m].sum()
                per[c][1] += int(m.sum())
    out["all"] = round(tot / n, 2)
    for c, (sm, k) in per.items():
        out[c] = round(sm / k, 2)
        out[c + "_share"] = round(k / n, 3)
    return out


def stage1():
    res = {}
    t0 = time.time()
    for key in KEYS:
        data = load_time(key, 6)
        res[key] = {}
        for name, lut in LUTS.items():
            w, _, r = fit(data, lut, 1.1, 0.1, key == "t0300_night")
            res[key][name] = {"weights": dict(zip(PASSES, [round(float(x), 4) for x in w])), "err": errors(data, w, 1.1, 0.1, lut)}
            print("%s %-38s 差 %.2f（%.0f s）" % (key, name, res[key][name]["err"]["all"], time.time() - t0), flush=True)
    rank = sorted(LUTS, key=lambda n: np.mean([res[k][n]["err"]["all"] for k in KEYS]))
    json.dump({"stage": 1, "s": 1.1, "a": 0.1, "rank": [(n, round(float(np.mean([res[k][n]["err"]["all"] for k in KEYS])), 2)) for n in rank], "fits": res},
              open(W0 + "/out/color_fit_stage1.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("順位", [(n, round(float(np.mean([res[k][n]["err"]["all"] for k in KEYS])), 2)) for n in rank[:8]])


def stage2():
    s1 = json.load(open(W0 + "/out/color_fit_stage1.json", encoding="utf-8"))
    top = [n for n, _ in s1["rank"][:3]]
    res = {}
    t0 = time.time()
    for key in KEYS:
        data = load_time(key, 6)
        res[key] = {}
        for name in top:
            for s in (1.0, 1.1, 1.2, 1.3):
                for a in (0.0, 0.1, 0.2):
                    x0 = [s1["fits"][key][name]["weights"][p] for p in PASSES]
                    w, _, r = fit(data, LUTS[name], s, a, key == "t0300_night", x0=x0)
                    res[key]["%s|%.1f|%.1f" % (name, s, a)] = {"weights": dict(zip(PASSES, [round(float(x), 4) for x in w])), "err": errors(data, w, s, a, LUTS[name])}
            print(key, name, "%.0f s" % (time.time() - t0), flush=True)
    combos = list(res[KEYS[0]].keys())
    rank = sorted(combos, key=lambda c: np.mean([res[k][c]["err"]["all"] for k in KEYS]))
    json.dump({"stage": 2, "rank": [(c, round(float(np.mean([res[k][c]["err"]["all"] for k in KEYS])), 2)) for c in rank], "fits": res},
              open(W0 + "/out/color_fit_stage2.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("順位", [(c, round(float(np.mean([res[k][c]["err"]["all"] for k in KEYS])), 2)) for c in rank[:8]])


def stage2b():
    s1 = json.load(open(W0 + "/out/color_fit_stage1.json", encoding="utf-8"))
    s2 = json.load(open(W0 + "/out/color_fit_stage2.json", encoding="utf-8"))
    res = s2["fits"]
    t0 = time.time()
    for key in KEYS:
        data = load_time(key, 6)
        for name in ("Filmic__High_Contrast", "ACES_2.0__None", "AgX__AgX__Medium_High_Contrast"):
            for sat in (1.1, 1.2):
                for a in (0.3, 0.45, 0.6):
                    x0 = [s1["fits"][key][name]["weights"][p] for p in PASSES]
                    w, _, r = fit(data, LUTS[name], sat, a, key == "t0300_night", x0=x0)
                    res[key]["%s|%.1f|%.2f" % (name, sat, a)] = {"weights": dict(zip(PASSES, [round(float(x), 4) for x in w])), "err": errors(data, w, sat, a, LUTS[name])}
            print(key, name, "%.0f s" % (time.time() - t0), flush=True)
    combos = [c for c in res[KEYS[0]] if all(c in res[k] for k in KEYS)]
    rank = sorted(combos, key=lambda c: np.mean([res[k][c]["err"]["all"] for k in KEYS]))
    json.dump({"stage": "2b", "rank": [(c, round(float(np.mean([res[k][c]["err"]["all"] for k in KEYS])), 2)) for c in rank], "fits": res},
              open(W0 + "/out/color_fit_stage2.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("順位", [(c, round(float(np.mean([res[k][c]["err"]["all"] for k in KEYS])), 2)) for c in rank[:10]])


BEST = ("Filmic__High_Contrast", 1.1, 0.30)
ALTS = [("ACES_2.0__None", 1.2, 0.30), ("AgX__AgX__Medium_High_Contrast", 1.2, 0.30)]


def stage3(only=None):
    s2 = json.load(open(W0 + "/out/color_fit_stage2.json", encoding="utf-8"))
    hints = json.load(open(EXP + "/sky/blender_hints.json", encoding="utf-8"))["times"]
    out = {"best": {"lut": BEST[0], "saturation": BEST[1], "vignette_a": BEST[2]}, "times": {}}
    if only and os.path.exists(W0 + "/out/color_fit_final.json"):
        out = json.load(open(W0 + "/out/color_fit_final.json", encoding="utf-8"))
    t0 = time.time()
    for key in KEYS:
        if only and key not in only:
            continue
        data = load_time(key, 3)
        night = key == "t0300_night"
        name, sat, a = BEST
        x0 = [s2["fits"][key]["%s|%.1f|%.2f" % (name, sat, a)]["weights"][q] for q in PASSES]
        w, cr, r = fit(data, LUTS[name], sat, a, night, x0=x0, crys_rgb=True)
        e_best = errors(data, w, sat, a, LUTS[name], cr)
        # 比べ: 結晶の色を当てない（強さだけ）
        w2, _, _ = fit(data, LUTS[name], sat, a, night, x0=x0)
        e_plain = errors(data, w2, sat, a, LUTS[name])
        # 比べ: v01 の目安のまま（Standard・彩度 1・周辺減光なし・World と背景 = world_strength・太陽 = blender_sun_strength・発光 ×1）
        h = hints[key]
        wv = np.array([h["world_strength"], h["blender_sun_strength"], 1.0, 1.0, 1.0, 1.0, 1.0, 1.0 if night else 0.0, h["world_strength"]])
        e_v01 = errors(data, wv, 1.0, 0.0, LUTS["Standard__None"])
        alts = {}
        for an, asat, aa in ALTS:
            x0a = [s2["fits"][key]["%s|%.1f|%.2f" % (an, asat, aa)]["weights"][q] for q in PASSES]
            wa, cra, _ = fit(data, LUTS[an], asat, aa, night, x0=x0a, crys_rgb=True)
            alts[an] = {"saturation": asat, "vignette_a": aa, "weights": dict(zip(PASSES, [round(float(x), 4) for x in wa])),
                        "crystal_field_rgb": [round(float(x), 4) for x in cra[0]], "crystal_core_rgb": [round(float(x), 4) for x in cra[1]],
                        "err": errors(data, wa, asat, aa, LUTS[an], cra)}
        out["times"][key] = {"weights": dict(zip(PASSES, [round(float(x), 4) for x in w])),
                             "crystal_field_rgb": [round(float(x), 4) for x in cr[0]], "crystal_core_rgb": [round(float(x), 4) for x in cr[1]],
                             "err": e_best, "err_without_crystal_color": e_plain, "err_v01_hints_standard": e_v01, "alternatives": alts}
        print(key, "推し", e_best["all"], "結晶の色なし", e_plain["all"], "v01 の目安", e_v01["all"], {k: v["err"]["all"] for k, v in alts.items()}, "%.0f s" % (time.time() - t0), flush=True)
    json.dump(out, open(W0 + "/out/color_fit_final.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def sheets():
    """推しの組で、5 か所 × 4 時刻の「Blender の合成（左）/ ゲーム（右）」の並べを作る（作業の場所・確かめ用）。"""
    fin = json.load(open(W0 + "/out/color_fit_final.json", encoding="utf-8"))
    name, sat, a = BEST
    os.makedirs(W0 + "/out/color_sheets", exist_ok=True)
    for key in KEYS:
        t = fin["times"][key]
        w = np.array([t["weights"][q] for q in PASSES])
        cr = (np.array(t["crystal_field_rgb"]), np.array(t["crystal_core_rgb"]))
        data = load_time(key, 1)
        tiles = []
        for d in data:
            pred = forward(d["P"], d["r2"], w, sat, a, LUTS[name], cr).reshape(RH, RW, 3)
            game = d["game"].reshape(RH, RW, 3)
            tiles.append(np.concatenate([pred, game], axis=1))
        sheet = np.concatenate(tiles, axis=0)
        Image.fromarray((np.clip(sheet, 0, 1) * 255 + 0.5).astype(np.uint8)).resize((RW, RH * 5 // 2), Image.LANCZOS).save(W0 + "/out/color_sheets/%s.png" % key)
        print(key, "ok", flush=True)


def test():
    t0 = time.time()
    data = load_time("t0090_day", 6)
    print("読み込み %.1f s・画素 %d" % (time.time() - t0, sum(len(d["game"]) for d in data)))
    for name in ("Standard__None", "AgX__None"):
        t1 = time.time()
        w, _, r = fit(data, LUTS[name], 1.1, 0.1, False)
        print(name, "当て %.1f s・評価 %d" % (time.time() - t1, r.nfev), dict(zip(PASSES, np.round(w, 3))), errors(data, w, 1.1, 0.1, LUTS[name]))


if __name__ == "__main__":
    if sys.argv[1] == "stage3" and len(sys.argv) > 2:
        stage3(sys.argv[2].split(","))
    else:
        {"stage1": stage1, "stage2": stage2, "stage2b": stage2b, "stage3": stage3, "sheets": sheets, "test": test}[sys.argv[1]]()
