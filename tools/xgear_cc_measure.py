#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_cc_measure.py — CORE CONQUEST の計測リグ（xgear.CCRig）のログを表にする（UE を起動しない・ログを読むだけ）。

  py -3 tools/xgear_cc_measure.py [UE のログ…]          既定 = C:\\UE\\XGear5\\Saved\\Logs\\XGear5.log

  読む行（XGearCCGameMode.cpp の [CC-RIG]）:
    自転        入力なし（アイドリング前進だけ）で機体の向きと胴体の相対ヨーが変わらないか
    停止時の舵  止まったまま舵いっぱいで向きが変わらないか（舵 = 止まっていると曲がれない）
    旋回        最高速 + 舵いっぱいの定常: 半径 = v / ω。同じ旋回の位置の列に円を当てはめた半径も出す（同じ量を 2 通りで測る）
    最高速      役割ごと（機動 % を圧縮した後）
    到達        拠点 A / B の出撃点 → 制圧エリアの縁（レーンごと）。A と B の差を % で出す
  数は全部ログから。式や期待値をここで足さない（設計値はログの行に UE が自分で書いている値を写す）。
"""
from __future__ import annotations

import math
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

DEF_LOG = r"C:\UE\XGear5\Saved\Logs\XGear5.log"
F = r"(-?\d+(?:\.\d+)?)"


def fit_circle(pts):
    """Kåsa の最小二乗: x² + y² + D x + E y + F = 0。戻り = (中心 x, 中心 y, 半径, 残差の RMS)"""
    n = len(pts)
    if n < 6:
        return None
    sx = sy = sxx = syy = sxy = sz = sxz = syz = 0.0
    for x, y in pts:
        z = x * x + y * y
        sx += x; sy += y; sxx += x * x; syy += y * y; sxy += x * y
        sz += z; sxz += x * z; syz += y * z
    A = [[sxx, sxy, sx], [sxy, syy, sy], [sx, sy, float(n)]]
    B = [-sxz, -syz, -sz]
    for i in range(3):                      # 掃き出し
        p = max(range(i, 3), key=lambda r: abs(A[r][i]))
        A[i], A[p] = A[p], A[i]
        B[i], B[p] = B[p], B[i]
        if abs(A[i][i]) < 1e-12:
            return None
        for r in range(i + 1, 3):
            f = A[r][i] / A[i][i]
            for c in range(i, 3):
                A[r][c] -= f * A[i][c]
            B[r] -= f * B[i]
    X = [0.0] * 3
    for i in (2, 1, 0):
        X[i] = (B[i] - sum(A[i][c] * X[c] for c in range(i + 1, 3))) / A[i][i]
    cx, cy = -X[0] / 2, -X[1] / 2
    r2 = cx * cx + cy * cy - X[2]
    if r2 <= 0:
        return None
    r = math.sqrt(r2)
    rms = math.sqrt(sum((math.hypot(x - cx, y - cy) - r) ** 2 for x, y in pts) / n)
    return cx, cy, r, rms


def main():
    logs = sys.argv[1:] or [DEF_LOG]
    lines = []
    for p in logs:
        try:
            with open(p, encoding="utf-8", errors="replace") as fh:
                lines += [l.rstrip("\n") for l in fh if "[CC" in l]
        except OSError as e:
            print("🔴 読めない: %s (%s)" % (p, e))
            return 2
    rig = [l.split("[CC-RIG] ", 1)[1] for l in lines if "[CC-RIG] " in l]
    boot = [l for l in lines if "[CC] mode=CoreConquest" in l]
    print("=" * 110)
    print("[CC-MEASURE] ソース: %s ｜ [CC-RIG] %d 行" % (" + ".join(logs), len(rig)))
    if boot:
        print("  起動行: " + boot[-1].split("[CC] ", 1)[1][:230])
    else:
        print("  🔴 起動行（[CC] mode=CoreConquest）が無い = CORE CONQUEST のランではない")
    bad = 0

    # ---- 自転 ----
    m = [re.search(r"自転 入力なし " + F + r"s: 機体の向き " + F + "° → " + F + r"°（差 " + F + r"°）｜ 胴体の相対ヨー " + F + "° → " + F
                   + r"°（差 " + F + r"°）.*進んだ距離 " + F + r"m.*舵の利きの最大 " + F, l) for l in rig]
    m = [x for x in m if x]
    print("-" * 110)
    if m:
        for x in m:
            dy, db = abs(float(x.group(4))), abs(float(x.group(7)))
            ok = dy <= 0.1 and db <= 0.1
            bad += 0 if ok else 1
            print("  自転（入力なし %ss・アイドリング前進で %sm 進む）: 機体の向きの変化 %.3f° ｜ 胴体の相対ヨーの変化 %.3f° ｜ 舵の利きの最大 %s°/s → %s"
                  % (x.group(1), x.group(8), dy, db, x.group(9), "✅ 回っていない" if ok else "🔴"))
    else:
        print("  自転: 未測定（[CC-RIG] 自転 の行が無い）")

    # ---- 停止時の舵 ----
    m = [re.search(r"停止時の舵 " + F + r"s 舵いっぱい・ブレーキ: 向きの変化 " + F + r"° ｜ 舵の利きの最大 " + F + r"°/s ｜ 動いた距離 " + F + "m", l) for l in rig]
    m = [x for x in m if x]
    if m:
        for x in m:
            dy = abs(float(x.group(2)))
            # 🔴 C-4H: 挙動の組 1 以降は止まっていても向きを変えられる（設計の値が同じ行に在る）= 実測を設計と比べる。無い行（前のログ・組 0）は前の決まり
            dsg = re.search(r"設計: 止まったままの舵の利き " + F + r"°/s → 向きの変化 " + F + r"°（挙動の組 (\d+)）", x.string)
            if dsg and float(dsg.group(2)) > 0.5:
                d = abs(float(dsg.group(2)))
                ok = abs(dy - d) <= max(0.5, 0.03 * d)
                verdict = ("✅ 設計どおり向きを変える（設計 %.3f°・挙動の組 %s）" % (d, dsg.group(3))) if ok else ("🔴 設計 %.3f° と違う" % d)
            else:
                ok = dy <= 0.5
                verdict = "✅ 止まっていると曲がれない" if ok else "🔴 曲がった"
            bad += 0 if ok else 1
            print("  停止時の舵（%ss 舵いっぱい・速さ 0）: 向きの変化 %.3f° ｜ 舵の利きの最大 %s°/s ｜ 動いた距離 %sm → %s"
                  % (x.group(1), dy, x.group(3), x.group(4), verdict))
        st = [re.search(r"発進しながら舵 t=" + F + r": 速さ " + F + r" m/s・舵の利き " + F, l) for l in rig]
        st = [x for x in st if x]
        if st:
            print("    発進しながら舵いっぱい: " + " / ".join("t=%ss v=%s m/s ω=%s°/s" % x.groups() for x in st))
    else:
        print("  停止時の舵: 未測定")

    # ---- 旋回 ----
    print("-" * 110)
    turn = [re.search(r"旋回 role=(\w+) 定常.*前後の速さ " + F + r" m/s・舵の利き " + F + r"°/s → 半径 v/ω = " + F + r" m ｜ 180° に " + F
                      + r"s ｜ 設計: 最高速 " + F + r" m/s・舵の利き " + F + r"°/s・半径 " + F + r" m ｜ 横すべり " + F + r" m/s ｜ 壁 (\d+)", l) for l in rig]
    turn = [x for x in turn if x]
    pts = {}
    for l in rig:
        x = re.search(r"旋回の点 role=(\w+) t=" + F + " x=" + F + " y=" + F, l)
        if x:
            pts.setdefault(x.group(1), []).append((float(x.group(2)), float(x.group(3)), float(x.group(4))))
    # 🔴 C-4H: 旋回の点に mode（0 = アイドリング前進 / 1 = 最高速 / 2 = ブースト）が入った。前の正規表現は 1 行も読めず、円の当てはめが黙って消えていた
    MODE_NAME = {"0": "アイドリング前進", "1": "最高速", "2": "ブースト"}
    pts4 = {}
    for l in rig:
        x = re.search(r"旋回の点 role=(\w+) mode=(\d) t=" + F + " x=" + F + " y=" + F, l)
        if x:
            pts4.setdefault((x.group(1), MODE_NAME.get(x.group(2), x.group(2))), []).append((float(x.group(3)), float(x.group(4)), float(x.group(5))))
    turn4 = [re.search(r"旋回 role=(\w+) 点=(\S+) 定常.*前後の速さ " + F + r" m/s・舵の利き " + F + r"°/s → 半径 v/ω = " + F + r" m ｜ 180° に " + F
                       + r"s ｜ 設計: 速さ " + F + r" m/s・舵の利き " + F + r"°/s・半径 " + F + r" m（横すべり込みの式。横すべり無しの式 = " + F
                       + r" m.*｜ 横すべり " + F + r" m/s ｜ 壁 (\d+)", l) for l in rig]
    turn4 = [x for x in turn4 if x]
    if turn4:
        print("  旋回（C-4H = 役割 × 点）| 前後の速さ | 舵の利き | 半径 v/ω | 円の当てはめ（点・残差）| 設計（横すべり込み）| 円 ÷ v/ω | 判定（2 通りが 3% で合う・設計 ±5%・壁 0）")
        for x in turn4:
            role, pt = x.group(1), x.group(2)
            v, w, r_vw, t180, _dv, _dw, r_d, _r0, slip = [float(x.group(i)) for i in range(3, 12)]
            P4 = pts4.get((role, pt), [])
            tmax = max((p[0] for p in P4), default=0.0)
            sel = [(p[1], p[2]) for p in P4 if p[0] >= 0.4 * tmax]
            fit = fit_circle(sel)
            fs = ("%.2f m（%d 点・%.2f m）" % (fit[2], len(sel), fit[3])) if fit else "—（点が足りない）"
            ok = abs(r_vw / r_d - 1) <= 0.05 and fit is not None and abs(fit[2] / r_vw - 1) <= 0.03 and x.group(12) == "0"
            bad += 0 if ok else 1
            print("    %-9s %-8s | %6.2f m/s | %6.1f °/s | %6.2f m | %-22s | %6.2f m        | %s | %s"
                  % (role, pt, v, w, r_vw, fs, r_d, ("%.3f" % (fit[2] / r_vw)) if fit else "—", "✅" if ok else "🔴"))
    if turn:
        print("  旋回（最高速 + 舵いっぱい）  | 前後の速さ | 舵の利き  | 半径 v/ω | 円の当てはめ（点・残差）| 設計の半径 | 180° に | 横すべり | 判定  ※ v = 合計の速さ（前後 + 横）")
        for x in turn:
            role = x.group(1)
            v, w, r_vw, t180, _dv, _dw, r_d, slip = [float(x.group(i)) for i in range(2, 10)]
            P = pts.get(role, [])
            tmax = max((p[0] for p in P), default=0.0)
            fit = fit_circle([(p[1], p[2]) for p in P if p[0] >= 0.4 * tmax])
            fs = ("%.2f m（%d 点・%.2f m）" % (fit[2], sum(1 for p in P if p[0] >= 0.4 * tmax), fit[3])) if fit else "—"
            # 🔴 横すべりのぶん、進む向きは機首より外を向く = 実際の軌跡の半径は v/ω より大きい。判定は軌跡（円の当てはめ）で
            r_real = fit[2] if fit else r_vw
            # 判定: ① 2 通りの測り方（合計の速さ ÷ 舵の利き / 位置の列の円）が 3% 以内で合う ② 設計（横すべりなしの式）の ±10% の内
            ok = abs(r_vw / r_d - 1) <= 0.10 and (fit is None or abs(fit[2] / r_vw - 1) <= 0.03) and x.group(10) == "0"
            bad += 0 if ok else 1
            print("    %-9s                  | %6.2f m/s | %5.2f °/s | %6.2f m | %-22s | %6.2f m   | %4.2f s | %4.2f m/s | %s"
                  % (role, v, w, r_vw, fs, r_d, t180, slip,
                     ("✅ 2 通りが合う・設計 ±10%% の内" if ok else "🔴") + ("（軌跡の半径は設計の %.2f 倍・旋回の間の壁 %s 回）" % (r_real / r_d, x.group(10)))))
    elif not turn4:
        print("  旋回: 未測定")

    # ---- 最高速 ----
    # 🔴 C-4H: 「最高速 role=X 点=Y 機動 …」（点 = 最高速 / ブースト）も読む。点の語は役割の名前の後ろに付けて出す
    vm = [re.search(r"最高速 role=(\w+) (?:点=\S+ )?機動 " + F + r"% → 実効 " + F + r" ｜ 設計 " + F + r" m/s ｜ 実測 " + F + r" m/s.*95% に " + F + r"s ｜ 走った距離 " + F + r"m ｜ 壁 (\d+)", l) for l in rig]
    vm = [x for x in vm if x]
    if vm:
        print("  最高速（裏道を直進）        | 機動 %  | 圧縮後  | 設計     | 実測（0.5 秒の移動距離）| 95% に | 壁 | 判定")
        for x in vm:
            d, a = float(x.group(4)), float(x.group(5))
            ok = abs(a / d - 1) <= 0.03 and x.group(8) == "0"
            bad += 0 if ok else 1
            _pm = re.search(r"点=(\S+)", x.string)
            lab = x.group(1) + ((" " + _pm.group(1)) if _pm else "")
            print("    %-18s         | %5s%%  | ×%s | %5.2f m/s | %5.2f m/s               | %5ss | %s  | %s"
                  % (lab, x.group(2), x.group(3), d, a, x.group(6), x.group(8), "✅" if ok else "🔴"))
    else:
        print("  最高速: 未測定")

    # ---- 到達 ----
    print("-" * 110)
    arr = [re.search(r"到達 route=(\w+) team=(\w): (\S+) " + F + r"s ｜ 道のり " + F + r"m ｜ 平均 " + F + r" m/s ｜ 壁 (\d+) 回 ｜ 役割 (\w+)", l) for l in rig]
    arr = [x for x in arr if x]
    if arr:
        by = {}
        for x in arr:
            by.setdefault(x.group(1), {})[x.group(2)] = x
        print("  到達（出撃点 → 制圧エリアの縁・%s）| A 秒   | B 秒   | 差      | 道のり A / B m    | 平均 m/s A / B | 壁 A / B | 判定（両陣営 ±5%%）" % arr[0].group(8))
        for rt, d in by.items():
            a, b = d.get("A"), d.get("B")
            if not (a and b):
                print("    %-12s 🔴 片側しか無い（A %s / B %s）" % (rt, "有" if a else "無", "有" if b else "無"))
                bad += 1
                continue
            ta, tb = float(a.group(4)), float(b.group(4))
            diff = (ta - tb) / ((ta + tb) / 2) * 100.0
            ok = abs(diff) <= 5.0 and a.group(3) == "✅" and b.group(3) == "✅"
            bad += 0 if ok else 1
            print("    %-12s                        | %6.2f | %6.2f | %+5.2f%% | %7s / %-7s | %5s / %-5s  | %2s / %-2s  | %s"
                  % (rt, ta, tb, diff, a.group(5), b.group(5), a.group(6), b.group(6), a.group(7), b.group(7),
                     "✅" if ok else "🔴"))
    else:
        print("  到達: 未測定")
    print("-" * 110)
    print("[CC-MEASURE] %s" % ("✅ 測った項目は全部 範囲の内" if bad == 0 else "🔴 範囲の外 %d 件" % bad))
    print("=" * 110)
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
