# -*- coding: utf-8 -*-
"""L-B 段 0a の続き: 置かれた 8 体（箱に一致の発注）を「発注どおりの箱へ各軸で合わせる」のでなく、数で使い分けたらどこまで合うか。

  置き方 X（提案・Transform だけ = メッシュは触らない）:
    ① 高さを当たりの箱の高さに合わせる一様の倍率（面の模様を引き伸ばさない）
    ② 長さ = 一様の倍率のままの長さ L_nat を n 個並べて箱の長さを埋める（1 個あたりの長さの倍率 = 箱の長さ ÷ (n × L_nat)・上限 1.25 / 下限 0.80）
    ③ 厚み = 機体の高さの帯（床 +0.15〜1.0m）の「面の中央値」が当たりの箱の面に来るように厚みの倍率を決める（笠石・基部の出っ張りは箱の外へ出る / くぼみは箱の中へ入る）
  数（機体の高さの帯の中・両側の面）:
    見えない当たり = 当たりの箱の面より内側に見えの面がある体積 ÷ 箱の体積（帯）/ 当たらない見え = 見えが箱の外へ出る体積 ÷ 箱の体積（帯）
    面のずれ（cm）= 見えの面 − 箱の面（+ = 内側 = 見えない当たり / − = 外側 = はみ出し）の p5 / p50 / p95
  道具 = intake0_hull.depth_maps（6 方向の奥行き）。陽性対照 = 解析の箱（全部 0）。
"""
import io
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import intake0 as I0  # noqa: E402
import intake0_hull as HU  # noqa: E402
import intake0_sil as SIL  # noqa: E402

OUT = os.path.dirname(os.path.abspath(__file__))
N = HU.N
BAND = (0.15, 1.0)
_CACHE = {}
BOXES = {"遮蔽 10m": (10.0, 2.0, 1.8), "遮蔽 6m": (6.0, 2.0, 1.8), "胸壁": (7.15, 1.5, 1.8), "腰壁（5m の区画）": (5.0, 0.5, 1.2)}
ALLB = ["遮蔽 10m", "遮蔽 6m", "胸壁", "腰壁（5m の区画）"]
USE = {k: ALLB for k in ("CC_COVER_BOX_10A", "CC_COVER_BOX_10B", "CC_COVER_BOX_06A", "CC_COVER_BOX_06B", "CC_PARAPET_01", "CC_PARAPET_02", "CC_WAISTWALL_01", "CC_WAISTWALL_02")}


def face_stats(tris, ext, box):
    """戻り = 置き方 X の数（dict）"""
    L0, T0, H0 = ext
    Lb, Tb, Hb = box
    u = Hb / H0                          # 一様の倍率
    L_nat, T_nat = L0 * u, T0 * u
    n = max(1, int(round(Lb / L_nat)))
    kL = Lb / (n * L_nat)
    if kL > 1.25 and n >= 1:
        n2 = n + 1
        if 0.80 <= Lb / (n2 * L_nat) <= 1.25:
            n, kL = n2, Lb / (n2 * L_nat)
    lo, hi = np.array([-L0 / 2, -T0 / 2, 0.0]), np.array([L0 / 2, T0 / 2, H0])
    key_ = (len(tris), tris[0], tris[-1])       # 🔴 id(tris) を鍵にしない（解放された配列の id が再利用される）= 中身で鍵を作る
    if key_ not in _CACHE:
        _CACHE[key_] = HU.depth_maps(tris, lo, hi)
    maps = _CACHE[key_]
    # 軸 1（厚み T）の奥行き: maps[1] = (dmin, dmax)・格子 (L, H)。帯 = 高さ
    z = (np.arange(N) + 0.5) / N * Hb
    band = (z >= BAND[0]) & (z <= BAND[1])
    dmin, dmax = maps[1]
    rec_m = dmin[:, band]                  # − の側のくぼみ（厚みの割合）
    rec_p = 1.0 - dmax[:, band]
    ok_m, ok_p = np.isfinite(rec_m), np.isfinite(rec_p)
    med = 0.5 * (np.median(rec_m[ok_m]) + np.median(rec_p[ok_p]))
    T_vis = Tb / max(1e-6, 1.0 - 2.0 * med)          # 面の中央値が箱の面に来る厚み
    kT = T_vis / T_nat
    dev = np.concatenate([(rec_m[ok_m] - med) * T_vis, (rec_p[ok_p] - med) * T_vis])   # m・+ = 見えが箱の面より内側
    miss = 1.0 - (ok_m.sum() + ok_p.sum()) / float(rec_m.size + rec_p.size)             # 面が無い所（穴・欠け）
    inv = 2.0 * float(np.maximum(dev, 0).mean()) / Tb + miss
    over = 2.0 * float(np.maximum(-dev, 0).mean()) / Tb
    # 帯より上（笠石）のはみ出しの最大
    top = ~band & (z > BAND[1])
    cap = 0.0
    if top.any():
        rm, rp = dmin[:, top], 1.0 - dmax[:, top]
        v = np.concatenate([rm[np.isfinite(rm)], rp[np.isfinite(rp)]])
        cap = float(max(0.0, (med - np.percentile(v, 2)) * T_vis)) if v.size else 0.0
    # 長さの端（軸 0）: 端の面のくぼみ（帯）
    emin, emax = maps[0]
    e_m, e_p = emin[:, band], 1.0 - emax[:, band]
    ev = np.concatenate([e_m[np.isfinite(e_m)], e_p[np.isfinite(e_p)]])
    end_med = float(np.median(ev)) * L_nat * kL if ev.size else 0.0
    return {"n": n, "kL": kL, "kT": kT, "L_nat": L_nat, "T_nat": T_nat, "T_vis": T_vis, "inv": inv, "over": over, "dev_p5": float(np.percentile(dev, 5)) * 100,
            "dev_p50": float(np.percentile(dev, 50)) * 100, "dev_p95": float(np.percentile(dev, 95)) * 100, "absdev": float(np.abs(dev).mean()) * 100,
            "cap_over": cap * 100, "end_med": end_med * 100, "miss": miss, "stretch": max(kL, kT, 1.0) / min(kL, kT, 1.0)}


def main():
    meas = json.load(io.open(os.path.join(OUT, "intake_measure.json"), encoding="utf-8"))
    ctl = face_stats(SIL.box_tris(10, 2, 1.8), (10, 2, 1.8), (10.0, 2.0, 1.8))
    print("対照（解析の箱 10 × 2 × 1.8 → 遮蔽 10m）: 見えない当たり %.2f%%・はみ出し %.2f%%・面のずれ p5 / p95 %.1f / %.1f cm・倍率 長 %.2f 厚 %.2f" % (
        100 * ctl["inv"], 100 * ctl["over"], ctl["dev_p5"], ctl["dev_p95"], ctl["kL"], ctl["kT"]))
    print("| 鍵 | 置く先 | 個数 × 長さの倍率 | 厚みの倍率 | 引き伸ばし（最大 ÷ 最小）| 見えない当たり（帯）| はみ出し（帯）| 面のずれ cm p5 / p50 / p95（+ = 内）| 平均 |ずれ| cm | 笠石のはみ出し cm | 面の欠け | 判定 |")
    res = {}
    for key, uses in USE.items():
        tris, ext = I0.load_local(key, meas[key])
        for bname in uses:
            s = face_stats(tris, ext, BOXES[bname])
            okL = 0.80 <= s["kL"] <= 1.25
            okT = 0.80 <= s["kT"] <= 1.25
            okI = s["inv"] <= 0.03 and s["over"] <= 0.03 and max(abs(s["dev_p5"]), abs(s["dev_p95"])) <= 10.0
            verdict = "✅ 使える" if (okL and okT and okI) else ("△ " + "・".join(x for x, f in (("長さの倍率", okL), ("厚みの倍率", okT), ("面のずれ > 10cm か 3% 超", okI)) if not f))
            res["%s@%s" % (key, bname)] = s
            print("| %s | %s | %d × %.2f | %.2f | %.2f | %.1f%% | %.1f%% | %+.1f / %+.1f / %+.1f | %.1f | %.1f | %.1f%% | %s |" % (
                key, bname, s["n"], s["kL"], s["kT"], s["stretch"], 100 * s["inv"], 100 * s["over"], s["dev_p5"], s["dev_p50"], s["dev_p95"], s["absdev"], s["cap_over"],
                100 * s["miss"], verdict))
    json.dump(res, io.open(os.path.join(OUT, "intake0_fit.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
