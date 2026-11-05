# -*- coding: utf-8 -*-
"""xgear_look_probe.py — 🔴 v201 §1〜§3: 質感の切り分けと前後（同じ資産・同じ框・同じランで、光の寄与を 1 つずつ切って撮った枚を読む）。

  撮る側 = `xgear.LookProbe <実秒>`（tools/ue/cpp_src/XGear/XGearLook.cpp）。世界を止め、AA を切り、HUD を消して
  base → spec_off → base2 → lightspec0_<類> … → skylight_off → spec_sky_off → fog_off → … → emissive_only → diffuse_off
  → gbuf_rough / gbuf_metal / gbuf_base（画面に載っている材質の値）→ base3
  → 候補（`xgear.LookProbeExtra "名前=cvar:値+cvar:値@…"`）ごとに <名前> / <名前>_specoff → base4 を連続で撮る。

  読み方（全部 同じランの枚の差分 = memory: pixel-measure-intra-run）:
    非発光面         = emissive_only（直接光・空の光・反射を全部切った枚）で輝度 ≤ --emis の画素。空も発光も霧も自動で外れる。
    照り返し         = base − spec_off（ShowFlag.Specular を切ると落ちる輝度）。
    🔴 艶の 2 つの量（別物。v201 で分けた）:
      スペキュラの割合 = Σ 照り返し / Σ base（非発光面・符号つき）。見えている明るさの何 % が照り返しか = **量**。
                         金属は拡散を持たないので、暗い世界ではここが高いのは材質の性質（下げると黒くなるだけ）。
      集中度           = 照り返しの明るい方から 1% の画素が持つ、照り返しの総量の割合。点に集まっている度合い = **艶**。
                         鏡面に点光 = 少数の画素に集まる（F-2 の自機 33%）。粗い面・面光源・明るい空の映り込み = 広がる（V0 の自機 8%）。
                         🔴 面の細かい凹凸（法線）でも上がるので、同じ資産どうし（前後・世界どうし）で比べる。
      ハイライト画素   = 照り返しの明るい側から数えて、照り返しの総量の**半分**を担うところまでの画素。
                         → 「非発光面のハイライト画素の割合」= その画素数 / 非発光面の画素数。**小さいほど点に集まっている = 艶**
                           （F-2 の自機 2% 台 → 面に広がると 10% 台）。
      （参考）鋭い明点 = 照り返し ≥ --hl かつ 周りの平均の 2.5 倍以上 / 支配 = 照り返しが見えの半分以上 かつ ≥ hl/2 / 絶対 = 照り返し ≥ hl。
               🔴 これらは世界どうしを分けなかった（F-2 の自機 4.0% / V0 3.5%）= 主指標にしない。
    類ごとの寄与     = Σ(base − lightspec0_<類>) / Σ 照り返し。どの光の照り返しか。
    空の光           = Σ(base − skylight_off) / Σ base。うち拡散 = Σ(spec_off − spec_sky_off) / Σ base、残りが空の反射。
    霧               = Σ(base − fog_off) / Σ base。
    白飛び画素       = 最大チャネル ≥ 250 の画素（発光面 / 非発光面を分けて数える）。
    揺らぎの床       = base2 − base / base3 − base / base4 − base（同じ状態の撮り直し）。これより小さい差は読まない。
    🔴 割合は**表示の値**（トーンカーブの後）の差分なので、足しても 100 にならない（肩で潰れた分は小さく、足元は大きく出る）。
    被写体の画素     = 矩形（[LOOK-RECT]）の中で、床・空ではない画素。床・空 = GBuffer の (roughness, metallic, baseColor) が
                       画面で 3% 以上を占める同じ値の面（単色の床材・空）。明るい床の世界で「矩形 = ほとんど床」になるのを避ける。
    roughness の表示値 = gbuf_rough の画素値（0〜255）。🔴 トーンカーブを通った表示値で、材質の値そのものではない
                       （F-2 の床: 材の 0.75 → 186 / 0.28 → 55）。順序と分布を読む。絶対値は glb の ORM（scratch の census）で。
    候補の前後       = <名前> と <名前>_specoff を base / spec_off と同じ計算にかけて並べる（画素の集合は base のまま）。
    発光の色相差     = 発光面（emissive_only の輝度 ≥ 60）のうち、前後とも飽和していない**同じ画素**の色相の差（度）。家族色が動いたか。
                       🔴 画面全体の値は読まない（色の違う発光の重みが変わるだけで動く）。被写体ごとに読む。

  使い方:
    py -3 tools/xgear_look_probe.py --dir <枚の dir> --tag f2t0 [--log XGear5.log] [--hl 16] [--emis 28] [--json out.json] [--census]
"""
from __future__ import annotations

import argparse
import glob
import io
import json
import os
import re
import sys

import numpy as np
from PIL import Image

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

CLASSES = [("head", "前照灯"), ("gaze", "視線"), ("body", "機体光"), ("mob", "PE光"), ("land", "道標"), ("sun", "太陽"), ("other", "その他")]
RE_RECT = re.compile(r"\[LOOK-RECT\] 札=(\S+) label=(\S+) x=(-?\d+) y=(-?\d+) w=(\d+) h=(\d+) vp=(\d+)x(\d+)")
BUILTIN = {"base", "spec_off", "base2", "base3", "base4", "lightspec0_all", "reflenv_off", "ssr_off", "skylight_off", "spec_sky_off",
           "fog_off", "bloom_off", "tonemap_off", "emissive_only", "diffuse_off", "objmask", "gbuf_rough", "gbuf_metal", "gbuf_base"} \
          | {"lightspec0_" + k for k, _ in CLASSES}
GLINT_K = 2.5        # 鋭い照り返し = 周りの平均の何倍か
SMOOTH_V = 64        # roughness の表示値がこれ未満 = 滑らか（F-2 の床の対応: 材の 0.28 → 55）


def load(dirp, tag):
    out = {}
    for p in sorted(glob.glob(os.path.join(dirp, "look_%s_*.png" % tag))):
        m = re.search(r"look_%s_(\d+)_(.+)\.png$" % re.escape(tag), os.path.basename(p))
        if m:
            out[m.group(2)] = np.asarray(Image.open(p).convert("RGB")).astype(np.float32)
    return out


def lum(a):
    return a[..., 0] * 0.2126 + a[..., 1] * 0.7152 + a[..., 2] * 0.0722


def box_sum(a, r):
    """(2r+1)² の箱の和（端は切る）。積分画像。"""
    H, W = a.shape
    ii = np.zeros((H + 1, W + 1), dtype=np.float64)
    ii[1:, 1:] = a.astype(np.float64).cumsum(0).cumsum(1)
    y0, y1 = np.clip(np.arange(H) - r, 0, H), np.clip(np.arange(H) + r + 1, 0, H)
    x0, x1 = np.clip(np.arange(W) - r, 0, W), np.clip(np.arange(W) + r + 1, 0, W)
    return ii[y1][:, x1] - ii[y0][:, x1] - ii[y1][:, x0] + ii[y0][:, x0]


def hue_mean(img, mask):
    """mask の中の色相の円平均（度）。重み = 彩度 × 明度（無彩色は色相を持たない）。"""
    if int(mask.sum()) < 30:
        return None, 0.0
    a = img[mask] / 255.0
    mx, mn = a.max(axis=1), a.min(axis=1)
    d = mx - mn
    ok = d > 0.04
    if int(ok.sum()) < 30:
        return None, 0.0
    a, mx, d = a[ok], mx[ok], d[ok]
    r, g, b = a[:, 0], a[:, 1], a[:, 2]
    h = np.where(mx == r, ((g - b) / d) % 6.0, np.where(mx == g, (b - r) / d + 2.0, (r - g) / d + 4.0)) * 60.0
    ang = np.deg2rad(h)
    x, y = float((np.cos(ang) * d).sum()), float((np.sin(ang) * d).sum())
    return (float(np.rad2deg(np.arctan2(y, x))) % 360.0), float(d.sum())


def hue_diff(a, b):
    if a is None or b is None:
        return None
    d = abs(a - b) % 360.0
    return min(d, 360.0 - d)


def rects(log, tag):
    out = {}
    if not log or not os.path.exists(log):
        return out
    with io.open(log, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            m = RE_RECT.search(line)
            if m and m.group(1) == tag:
                x, y, w, h = [int(v) for v in m.groups()[2:6]]
                if w > 2 and h > 2:
                    out[m.group(2)] = (x, y, w, h)
    return out


def log_lines(log, key):
    out = []
    if log and os.path.exists(log):
        with io.open(log, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if key in line:
                    out.append(line.strip())
    return out


class Probe(object):
    def __init__(self, dirp, tag, log=None, hl=16.0, emis=28.0):
        self.S = load(dirp, tag)
        self.tag, self.hl, self.emis = tag, hl, emis
        self.ok = all(k in self.S for k in ("base", "spec_off", "base2", "emissive_only"))
        if not self.ok:
            return
        self.B = lum(self.S["base"])
        self.H, self.W = self.B.shape
        self.rad = max(4, int(round(self.W * 0.0125)))                # 41px の箱（1600 幅）
        self.E = lum(self.S["emissive_only"])
        self.nonem = self.E <= emis                                   # 非発光面（空・発光・霧・その暈は外れる）
        self.emsurf = (self.E >= 60) & (self.S["emissive_only"].max(axis=2) < 245)   # 発光面（飽和していない）= 色相を読む集合
        self.R = rects(log, tag)
        self.bg = self.background()                                   # 床・空（GBuffer が同じ値の広い面）。None = GBuffer の枚が無い
        self.rough = self.S["gbuf_rough"][..., 1] if "gbuf_rough" in self.S else None
        self.metal = self.S["gbuf_metal"][..., 1] if "gbuf_metal" in self.S else None
        self.masks = [("画面全体", np.ones_like(self.nonem), self.W * self.H, False)]
        for label, (x, y, w, h) in self.R.items():
            x0, y0, x1, y1 = max(0, x), max(0, y), min(self.W, x + w), min(self.H, y + h)
            if x1 - x0 < 3 or y1 - y0 < 3:
                continue
            m = np.zeros_like(self.nonem)
            m[y0:y1, x0:x1] = True
            obj = self.bg is not None
            if obj:
                m &= ~self.bg
            self.masks.append((label, m, (x1 - x0) * (y1 - y0), obj))
        keys = list(self.S.keys())
        self.cands = sorted([k for k in self.S if k not in BUILTIN and not k.endswith("_specoff") and (k + "_specoff") in self.S], key=keys.index)
        self._blur_den = np.maximum(box_sum(self.nonem.astype(np.float32), self.rad), 1.0)

    def background(self):
        """床・空 = GBuffer の (roughness, metallic, baseColor の輝度) を 8 刻みに丸めた値が、画面の 3% 以上を占める面。"""
        if not all(k in self.S for k in ("gbuf_rough", "gbuf_metal", "gbuf_base")):
            return None
        q = lambda a: (np.clip(a, 0, 255) // 8).astype(np.int64)
        key = q(self.S["gbuf_rough"][..., 1]) * 1024 + q(self.S["gbuf_metal"][..., 1]) * 32 + q(lum(self.S["gbuf_base"]))
        vals, cnt = np.unique(key, return_counts=True)
        big = vals[cnt >= 0.03 * key.size]
        bg = np.isin(key, big)
        # 丸めの境目をまたぐ分（±1 刻み）も床に入れる
        for v in big:
            r0, m0, b0 = v // 1024, (v // 32) % 32, v % 32
            for dr in (-1, 0, 1):
                for dm in (-1, 0, 1):
                    for db in (-1, 0, 1):
                        bg |= key == ((r0 + dr) * 1024 + (m0 + dm) * 32 + (b0 + db))
        return bg

    def spec_stats(self, base, soff, mn):
        """照り返しの量と鋭さ（mn = 画素の集合）。"""
        hl = self.hl
        Bi = lum(self.S[base])
        D = Bi - lum(self.S[soff])
        n = int(mn.sum())
        base_sum = float(Bi[mn].sum())
        spec_sum = float(D[mn].sum())
        Dp = np.clip(D, 0, None) * self.nonem
        Dbl = box_sum(Dp, self.rad) / self._blur_den
        pos = float(Dp[mn].sum())
        v = np.sort(Dp[mn])[::-1]
        conc = 100.0 * float(v[:max(1, n // 100)].sum()) / max(1e-6, pos)
        cs = np.cumsum(v)
        h50 = 100.0 * float(int(np.searchsorted(cs, 0.5 * pos)) + 1) / n if pos > 1e-6 else float("nan")
        return dict(lum=base_sum / n, spec=spec_sum / n, spec_share=100.0 * spec_sum / max(1e-6, base_sum),
                    conc=conc, h50=h50,
                    glint=100.0 * int((mn & (Dp >= hl) & (Dp >= GLINT_K * Dbl)).sum()) / n,
                    hl_abs=100.0 * int((mn & (D >= hl)).sum()) / n,
                    hl_dom=100.0 * int((mn & (D >= 0.5 * Bi) & (D >= hl * 0.5)).sum()) / n,
                    _D=D, _spec_sum=spec_sum, _base_sum=base_sum)

    def region(self, mask, label, area, obj, base="base", soff="spec_off", full=True):
        S, hl = self.S, self.hl
        mn = mask & self.nonem
        n = int(mn.sum())
        if n < 50:
            return None
        r = dict(label=label, px=n, cover=100.0 * n / max(1, area), obj=bool(obj))
        st = self.spec_stats(base, soff, mn)
        spec_sum, base_sum = st.pop("_spec_sum"), st.pop("_base_sum")
        st.pop("_D")
        r.update(st)
        mx = S[base].max(axis=2)
        r["white"] = int((mn & (mx >= 250)).sum())
        me = mask & ~self.nonem
        r["em_px"] = int(me.sum())
        r["white_em"] = int((me & (mx >= 250)).sum())
        r["white_em_pct"] = 100.0 * r["white_em"] / max(1, r["em_px"])
        r["em_lum"] = float(lum(S[base])[me].mean()) if r["em_px"] else 0.0
        r["hue"], r["hue_w"] = hue_mean(S[base], mask & self.emsurf & (mx < 250))
        if not full:
            # 候補: 前（base）と後（候補）の両方で飽和していない同じ画素の上で、色相を比べる
            both = mask & self.emsurf & (mx < 250) & (S["base"].max(axis=2) < 250)
            h0, _ = hue_mean(S["base"], both)
            h1, _ = hue_mean(S[base], both)
            r["hue_same_px"] = hue_diff(h0, h1)
            r["hue_px"] = int(both.sum())
            return r
        if self.rough is not None:
            g = self.rough[mn]
            r["rough_med"] = float(np.median(g))
            r["smooth_pct"] = 100.0 * float((g < SMOOTH_V).mean())
            r["metal_med"] = float(np.median(self.metal[mn])) if self.metal is not None else float("nan")
        fl = []
        for k in ("base2", "base3", "base4"):
            if k in S:
                d = lum(S[k]) - self.B
                fl.append((abs(float(d[mn].sum())) / max(1e-6, abs(spec_sum)) * 100.0, 100.0 * int((mn & (np.abs(d) >= hl)).sum()) / n))
        r["floor_share"] = max(f[0] for f in fl) if fl else 0.0
        r["floor_px"] = max(f[1] for f in fl) if fl else 0.0
        parts = {}
        for k, name in [("lightspec0_all", "局所光+太陽の全部"), ("ssr_off", "SSR"), ("reflenv_off", "反射キャプチャ")] + \
                       [("lightspec0_" + key, name) for key, name in CLASSES]:
            if k in S:
                parts[name] = 100.0 * float((self.B - lum(S[k]))[mn].sum()) / max(1e-6, spec_sum)
        r["parts"] = parts
        if "diffuse_off" in S:
            r["diffuse_share"] = 100.0 * float((self.B - lum(S["diffuse_off"]))[mn].sum()) / max(1e-6, base_sum)
        if "skylight_off" in S:
            r["sky_share"] = 100.0 * float((self.B - lum(S["skylight_off"]))[mn].sum()) / max(1e-6, base_sum)
            if "spec_sky_off" in S:
                r["sky_diff_share"] = 100.0 * float((lum(S["spec_off"]) - lum(S["spec_sky_off"]))[mn].sum()) / max(1e-6, base_sum)
                r["sky_spec_share"] = r["sky_share"] - r["sky_diff_share"]
        if "fog_off" in S:
            r["fog_share"] = 100.0 * float((self.B - lum(S["fog_off"]))[mn].sum()) / max(1e-6, base_sum)
        if "tonemap_off" in S:
            Tm = S["tonemap_off"]
            r["tm_lum"] = float(lum(Tm)[mn].mean())
            r["tm_white"] = int((mn & (Tm.max(axis=2) >= 250)).sum())
        return r

    def analyze(self):
        res = dict(tag=self.tag, n=self.W * self.H, nonem=int(self.nonem.sum()), nonem_pct=100.0 * float(self.nonem.mean()),
                   hl=self.hl, emis=self.emis, regions=[], cands={},
                   bg_pct=(100.0 * float(self.bg.mean())) if self.bg is not None else None)
        for label, m, area, obj in self.masks:
            r = self.region(m, label, area, obj)
            if r:
                res["regions"].append(r)
        if "bloom_off" in self.S:
            res["bloom_mean"] = float((self.B - lum(self.S["bloom_off"])).mean())
        for c in self.cands:
            rows = []
            for label, m, area, obj in self.masks:
                r = self.region(m, label, area, obj, base=c, soff=c + "_specoff", full=False)
                if r:
                    rows.append(r)
            res["cands"][c] = rows
        if "base4" in self.S:
            d = np.abs(lum(self.S["base4"]) - self.B)
            res["base4_mean_abs"] = float(d.mean())
            res["base4_px_ge8"] = int((d >= 8).sum())
            d3 = np.abs(lum(self.S["base3"]) - self.B) if "base3" in self.S else d
            res["base3_mean_abs"] = float(d3.mean())
            res["base3_px_ge8"] = int((d3 >= 8).sum())
        return res

    def save_masks(self, path):
        """確認用: 被写体の画素（白）/ 床・空（黒）/ 矩形の枠。"""
        if self.bg is None:
            return
        a = np.zeros((self.H, self.W, 3), dtype=np.uint8)
        a[~self.bg] = (90, 90, 90)
        for label, m, area, obj in self.masks[1:]:
            a[m & self.nonem] = (255, 255, 255)
            a[m & ~self.nonem] = (255, 160, 0)
        Image.fromarray(a).save(path)


def show(res, only=None):
    hl, emis = res["hl"], res["emis"]
    print("=" * 118)
    print("[LOOK-PROBE] 札 %s ｜ 非発光面 %d 画素（画面の %.1f%% / emissive_only の輝度 ≤ %.0f）%s"
          % (res["tag"], res["nonem"], res["nonem_pct"], emis,
             (" ｜ 床・空と読んだ面 %.1f%%（被写体はその外）" % res["bg_pct"]) if res["bg_pct"] is not None else " ｜ 🔴 GBuffer の枚が無い = 被写体は矩形のまま（床を含む）"))
    if not res["regions"]:
        print("  🔴 非発光面が無い")
        return

    def line(x):
        return ("%-9s 非発光 %7d 画素（%s の %5.1f%%）｜ 輝度 %6.1f ｜ 🔴 スペキュラの割合 %5.1f%% ｜ 🔴 集中度 %5.1f%% ｜ 🔴 ハイライト画素 %5.2f%%（参考 鋭い明点 %5.2f%% / 支配 %5.2f%% / 絶対≥%.0f %5.2f%%）"
                "｜ 拡散 %5.1f%% ｜ 空の光 %5.1f%%（拡散 %4.1f / 反射 %4.1f）｜ 霧 %5.1f%% ｜ roughness 表示値 中央 %s・滑らかな面 %s ｜ 白飛び %d ｜ 床 %.1f%%・%.2f%%"
                % (x["label"], x["px"], "矩形−床" if x["obj"] else "矩形", x["cover"], x["lum"], x["spec_share"], x["conc"], x["h50"], x["glint"], x["hl_dom"], hl, x["hl_abs"],
                   x.get("diffuse_share", float("nan")), x.get("sky_share", float("nan")), x.get("sky_diff_share", float("nan")), x.get("sky_spec_share", float("nan")),
                   x.get("fog_share", float("nan")), ("%.0f" % x["rough_med"]) if "rough_med" in x else "—", ("%.0f%%" % x["smooth_pct"]) if "smooth_pct" in x else "—",
                   x["white"], x["floor_share"], x["floor_px"]))
    f = res["regions"][0]
    print("  " + line(f))
    print("  スペキュラの内訳（Σ(base − 切った枚) / Σ 照り返し・符号つき・非発光面）: " + " / ".join("%s %.1f%%" % (k, v) for k, v in f["parts"].items()))
    print("  発光面の白飛び %d 画素（発光面の %.2f%%）" % (f["white_em"], f["white_em_pct"])
          + ((" ｜ ブルーム 画面平均 %+.2f" % res["bloom_mean"]) if "bloom_mean" in res else "")
          + ((" ｜ トーンマッパを切ると 非発光面の輝度 %.1f → %.1f・白飛び %d → %d" % (f["lum"], f["tm_lum"], f["white"], f["tm_white"])) if "tm_lum" in f else ""))
    for x in res["regions"][1:]:
        print("  " + line(x))
        print("      内訳: " + " / ".join("%s %.0f%%" % (k, v) for k, v in x["parts"].items())
              + " ｜ 発光 %d 画素・白飛び %.1f%%・輝度 %.0f・色相 %s" % (x["em_px"], x["white_em_pct"], x["em_lum"], ("%.0f°" % x["hue"]) if x["hue"] is not None else "—"))
    if res["cands"]:
        base = {r["label"]: r for r in res["regions"]}
        print("-" * 118)
        print("  候補（同じランの同じ框・画素の集合は base のまま）")
        for c, rows in res["cands"].items():
            if only and c not in only:
                continue
            print("  ▼ %s" % c)
            for x in rows:
                b = base.get(x["label"])
                if not b:
                    continue
                hd = x.get("hue_same_px")
                print("    %-9s 輝度 %6.1f → %6.1f（×%.2f）｜ スペキュラ %5.1f%% → %5.1f%% ｜ 集中度 %5.1f%% → %5.1f%% ｜ ハイライト画素 %5.2f%% → %5.2f%% ｜ 白飛び %d → %d "
                      "｜ 発光の白飛び %.1f%% → %.1f%% ｜ 発光の輝度 %.0f → %.0f ｜ 色相差 %s"
                      % (x["label"], b["lum"], x["lum"], x["lum"] / max(1e-6, b["lum"]), b["spec_share"], x["spec_share"], b["conc"], x["conc"],
                         b["h50"], x["h50"], b["white"], x["white"], b["white_em_pct"], x["white_em_pct"], b["em_lum"], x["em_lum"],
                         ("%.1f°" % hd) if hd is not None else "—"))
        if "base4_mean_abs" in res:
            print("  戻ったか（base4 − base）: 平均 |差| %.3f / 差 ≥ 8 の画素 %d ｜ 対照（base3 − base = 候補の前の撮り直し）: %.3f / %d"
                  % (res["base4_mean_abs"], res["base4_px_ge8"], res["base3_mean_abs"], res["base3_px_ge8"]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--log")
    ap.add_argument("--hl", type=float, default=16.0)
    ap.add_argument("--emis", type=float, default=28.0)
    ap.add_argument("--json")
    ap.add_argument("--only", default="", help="候補の名前（カンマ区切り）だけ出す")
    ap.add_argument("--masks", default="", help="確認用: 被写体の画素の枚を書き出す")
    ap.add_argument("--census", action="store_true", help="ログの [LOOK-OTHER] / [LOOK-FLOOR] / [LOOK-WORLD]（リグの時点）も出す")
    a = ap.parse_args()
    log = a.log or os.path.join(a.dir, "XGear5.log")
    p = Probe(a.dir, a.tag, log, a.hl, a.emis)
    if not p.ok:
        print("[LOOK-PROBE] 🔴 %s: 枚が足りない（base / spec_off / base2 / emissive_only）: %s" % (a.tag, a.dir))
        return 2
    res = p.analyze()
    show(res, set(x for x in a.only.split(",") if x) or None)
    if a.masks:
        p.save_masks(a.masks)
    if a.census:
        for key in ("[LOOK-OTHER] リグ", "[LOOK-FLOOR] リグ", "[LOOK-WORLD] リグ", "[LOOK-LIGHTS] リグ"):
            for ln in log_lines(log, key)[-1:]:
                print("  " + ln[ln.index("[LOOK"):])
    if a.json:
        def clean(o):
            if isinstance(o, dict):
                return {k: clean(v) for k, v in o.items()}
            if isinstance(o, list):
                return [clean(v) for v in o]
            if isinstance(o, (np.floating, np.integer)):
                return float(o)
            return o
        io.open(a.json, "w", encoding="utf-8").write(json.dumps(clean(res), ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
