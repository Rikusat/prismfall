# -*- coding: utf-8 -*-
"""β F3（Ric 2026-11-26）: 置かれた部品 5 つ（H1 支柱・H2 繋ぎ・E2 台座・E13 閂・E14 落とし口の襟）の形を読む。読むだけ（原本も conform 済みも 1 バイトも書かない）。

  入力 = conform 済みの assets/ai_processed/cc_kit/<鍵>_ai.glb（局所 = cc_face_fit.load_local: u 長手・v 短手・h 上・底の中心が原点）
  出力 = <out>/f3_parts_views.png（部品ごとに 上・前・端・下 の 4 面の陰影の画）+ <out>/f3_parts.json（数）+ 標準出力の数の行
  数（部品ごと・合否は持たない = 受け入れの判定は f3_accept の物差し / ここは形の手がかり）:
    H1 = 高さの帯ごとの幅（柱頭・軸・台の境 = 伸ばす帯）・頂の平ら（上から見た頂の面の高さのばらつき）
    H2 = 下の面の高さ（長手の位置ごと = アーチの口の形・脚の有無）・上の面の高さ・端の面の平ら
    E14 = 上から見た占有の格子（L 字か = 4 象限の占有・内の角が抜けているか）・腕の向き
    E13 = 長い 2 面の平ら（帯ごとの奥行き）・高さの帯ごとの幅
  py -3 -X utf8 tools/look/beta/board/f3_parts.py <out dir>"""
import json
import math
import os
import sys

import numpy as np

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tools", "c2n", "kit"))
sys.path.insert(0, os.path.join(REPO, "tools"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import cc_face_fit as FF  # noqa: E402

CK = os.path.join(REPO, "assets", "ai_processed", "cc_kit")
PARTS = [("H1", "CC_HALO_PILLAR_01"), ("H2", "CC_HALO_SPAN_01"), ("E2", "CC_RELIC_PLINTH_01"), ("E13", "CC_TB_BAR_01"),
         ("E14", "CC_TB_HATCH_COLLAR_01")]
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join("C:/xgear_tools", "board", "f3_parts")
os.makedirs(OUT, exist_ok=True)


def sample(tris, n=500000, seed=7):
    T = np.asarray(tris, np.float64)
    a, b, c = T[:, 0], T[:, 1], T[:, 2]
    cr = np.cross(b - a, c - a)
    ar = 0.5 * np.linalg.norm(cr, axis=1)
    rng = np.random.default_rng(seed)
    idx = rng.choice(len(T), size=n, p=ar / ar.sum())
    r1, r2 = rng.random(n), rng.random(n)
    f = r1 + r2 > 1.0
    r1[f], r2[f] = 1.0 - r1[f], 1.0 - r2[f]
    P = a[idx] + r1[:, None] * (b[idx] - a[idx]) + r2[:, None] * (c[idx] - a[idx])
    Nn = cr[idx] / np.maximum(2.0 * ar[idx][:, None], 1e-12)
    return P, Nn


def render(P, Nn, right, up, toward, px=300):
    """正射影の陰影（近い点が勝つ）。right・up・toward = 局所の単位ベクトル"""
    R, U, F = (np.asarray(v, np.float64) for v in (right, up, toward))
    x, y, d = P @ R, P @ U, P @ F
    span = max(x.max() - x.min(), y.max() - y.min(), 1e-9)
    s = (px - 8) / span
    W = int(math.ceil((x.max() - x.min()) * s)) + 8
    H = int(math.ceil((y.max() - y.min()) * s)) + 8
    ix = np.clip(((x - x.min()) * s + 4).astype(int), 0, W - 1)
    iy = np.clip(((y.max() - y) * s + 4).astype(int), 0, H - 1)
    L = F * 0.75 + U * 0.45 - R * 0.35
    L = L / np.linalg.norm(L)
    sh = 0.22 + 0.78 * np.abs(Nn @ L)
    dn = (d - d.min()) / max(d.max() - d.min(), 1e-9)
    val = sh * (0.55 + 0.45 * dn)
    img = np.zeros((H, W), np.float64)
    o = np.argsort(d)
    img[iy[o], ix[o]] = val[o]
    return img


def profile(P, axis_h, axis_w, nb=40):
    h = P[:, axis_h]
    lo, hi = h.min(), h.max()
    out = []
    for k in range(nb):
        m = (h >= lo + (hi - lo) * k / nb) & (h <= lo + (hi - lo) * (k + 1) / nb)
        if m.sum() < 20:
            out.append(None)
            continue
        out.append([float(np.percentile(P[m, a_], 99.5) - np.percentile(P[m, a_], 0.5)) for a_ in axis_w])
    return out


def main():
    from PIL import Image, ImageDraw
    sheet_rows, rep = [], {}
    for pid, key in PARTS:
        path = os.path.join(CK, key + "_ai.glb")
        tris, ext = FF.load_local(path)
        L0, T0, H0 = ext
        P, Nn = sample(tris)
        r = {"key": key, "ext_luh": [L0, T0, H0], "tris": len(tris)}
        print("[F3-PARTS] %s %s ｜ 局所 長 %.3f × 短 %.3f × 高 %.3f（比 長/高 %.2f・短/高 %.2f・長/短 %.2f）・tris %d"
              % (pid, key, L0, T0, H0, L0 / H0, T0 / H0, L0 / T0, len(tris)))
        if pid in ("H1", "E13"):
            pr = profile(P, 2, (0, 1), nb=50 if pid == "H1" else 20)
            r["width_by_height"] = pr
            ws = [max(q) if q else float("nan") for q in pr]
            print("   高さの帯（%d 等分・下→上）ごとの幅（長手・短手の大きい方 ÷ 全体の長手）: %s" % (len(pr), " ".join("%.2f" % (w / L0) for w in ws)))
        if pid == "H1":
            # 頂の平ら: 上の 3% の帯の点の高さのばらつき・上から見た頂の面の占有
            top = P[P[:, 2] >= H0 - 0.03 * H0]
            r["top_slice_extent"] = [float(np.ptp(top[:, 0])), float(np.ptp(top[:, 1]))]
            print("   頂の 3%% の帯の差し渡し 長 %.3f × 短 %.3f（全体 %.3f × %.3f）" % (r["top_slice_extent"][0], r["top_slice_extent"][1], L0, T0))
        if pid == "H2":
            nb = 40
            u = P[:, 0]
            mid = np.abs(P[:, 1]) <= 0.25 * T0
            bot, top_ = [], []
            for k in range(nb):
                m = (u >= -L0 / 2 + L0 * k / nb) & (u <= -L0 / 2 + L0 * (k + 1) / nb)
                mm = m & mid
                bot.append(float(np.percentile(P[mm, 2], 0.5)) / H0 if mm.sum() > 20 else float("nan"))
                top_.append(float(np.percentile(P[m, 2], 99.5)) / H0 if m.sum() > 20 else float("nan"))
            r["bottom_by_len"], r["top_by_len"] = bot, top_
            print("   下の面の高さ ÷ 高（長手 %d 等分・端→端・短手の真ん中 50%%）: %s" % (nb, " ".join("%.2f" % v for v in bot)))
            print("   上の面の高さ ÷ 高: %s" % " ".join("%.2f" % v for v in top_))
            for side, sg in (("端 −", -1), ("端 +", 1)):
                e = P[(sg * P[:, 0]) >= L0 / 2 - 0.03 * L0]
                print("   %s の 3%% の帯: 短 %.3f × 高 %.3f の範囲に点 %d（端の面の広さ ÷ 断面 = %.2f × %.2f）"
                      % (side, float(np.ptp(e[:, 1])) if len(e) else 0, float(np.ptp(e[:, 2])) if len(e) else 0, len(e),
                         (float(np.ptp(e[:, 1])) / T0) if len(e) else 0, (float(np.ptp(e[:, 2])) / H0) if len(e) else 0))
        if pid == "E14":
            g = 24
            occ = np.zeros((g, g), bool)
            iu = np.clip(((P[:, 0] + L0 / 2) / L0 * g).astype(int), 0, g - 1)
            iv = np.clip(((P[:, 1] + T0 / 2) / T0 * g).astype(int), 0, g - 1)
            occ[iu, iv] = True
            q = {"--": occ[: g // 2, : g // 2].mean(), "-+": occ[: g // 2, g // 2:].mean(), "+-": occ[g // 2:, : g // 2].mean(), "++": occ[g // 2:, g // 2:].mean()}
            r["occ_quadrants"] = {k_: float(v) for k_, v in q.items()}
            r["occ_all"] = float(occ.mean())
            print("   上から見た占有（格子 %d × %d・全体 %.0f%%）象限（長 −/+・短 −/+）: %s" % (g, g, 100 * occ.mean(), " ".join("%s %.0f%%" % (k_, 100 * v) for k_, v in q.items())))
            for row in range(g):
                print("     " + "".join("#" if occ[row, c_] else "." for c_ in range(g)))
        rep[pid] = r
        # 4 面の画
        views = [("top", (1, 0, 0), (0, 1, 0), (0, 0, 1)), ("front", (1, 0, 0), (0, 0, 1), (0, -1, 0)),
                 ("end", (0, 1, 0), (0, 0, 1), (1, 0, 0)), ("bottom", (1, 0, 0), (0, -1, 0), (0, 0, -1))]
        ims = []
        for nm, R_, U_, F_ in views:
            a = render(P, Nn, R_, U_, F_)
            im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).convert("RGB")
            ims.append((nm, im))
        Wt = sum(im.size[0] for _, im in ims) + 10 * (len(ims) + 1)
        Ht = max(im.size[1] for _, im in ims) + 34
        row = Image.new("RGB", (Wt, Ht), (24, 20, 32))
        d = ImageDraw.Draw(row)
        x = 10
        d.text((10, 4), "%s %s  L %.3f x T %.3f x H %.3f  tris %d" % (pid, key, L0, T0, H0, len(tris)), fill=(255, 255, 255))
        for nm, im in ims:
            row.paste(im, (x, 24))
            d.text((x + 2, 24), nm, fill=(255, 220, 120))
            x += im.size[0] + 10
        sheet_rows.append(row)
    Ws = max(r_.size[0] for r_ in sheet_rows)
    Hs = sum(r_.size[1] for r_ in sheet_rows)
    sheet = Image.new("RGB", (Ws, Hs), (24, 20, 32))
    y = 0
    for r_ in sheet_rows:
        sheet.paste(r_, (0, y))
        y += r_.size[1]
    sp = os.path.join(OUT, "f3_parts_views.png")
    sheet.save(sp)
    with open(os.path.join(OUT, "f3_parts.json"), "w", encoding="utf-8") as fh:
        json.dump(rep, fh, ensure_ascii=False, indent=1)
    print("[F3-PARTS] → %s" % sp)


if __name__ == "__main__":
    main()
