#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_skill_check10.py — スキルの台本 10（xgear.CCRuleTest 10 = 波 3・オペレーターの飛行）の「飛行:」の行を、設計の数（docs/89 §13.3）と比べる。
  回し方: SHOTS="2" bash tools/look/cc_final/run_meas.sh s4_script10 66 "xgear.CCMatch 1, xgear.CCRi 0, xgear.CCTune 0, xgear.CC5t 0, xgear.CCRuleTest 10, xgear.CCPreSec 4"
          py -3 -X utf8 tools/net/xgear_skill_check10.py C:/xgear_tools/meas/s4_script10.log [--neg]
   🔴 xgear.CCRi 0, xgear.CCTune 0, xgear.CC5t 0 = この道具の線が書かれた時の技の形（今の既定 = xgear.CCRi 63・xgear.CCTune 255・xgear.CC5t 175 で回すと数が違う）。2026-12-28 に最後のビルド s5c_a2 で空回し = 15 / 16 = 1 行は盤面を替えた後の場面の無さ・台帳 C-443 行（RI1 段 5c C-5）
"""
import io
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

D = {"height": 12.0, "en": 12.0, "speed_k": 0.9, "grace": 5.0, "hover": 0.78}
VMAX = 16.5   # オペレーターの最高速（docs/89 §13.2 の表）
PAT = re.compile(r"\[CC-SKILL\] t=([-0-9.]+) 飛行: 飛んでいる (\d)・基準の床からの高さ ([-0-9.]+) m・EN ([0-9.]+)・下に床 (\d)・猶予 ([0-9.]+)・自動 (\d)・速さ ([-0-9.]+)・出発点から ([0-9.]+) m・落下中 (\d) ｜ "
                 r"始めた (\d+)・降りた (\d+)・指した (\d+)・自動で探した (\d+)・引っ掛かりから戻した (\d+)・HP ([0-9.]+)")


def parse(path):
    rows, fell = [], 0
    for ln in io.open(path, encoding="utf-8", errors="replace"):
        if "落ちた機体" in ln:
            fell += 1
        m = PAT.search(ln)
        if m:
            g = m.groups()
            rows.append(dict(t=float(g[0]), fly=int(g[1]), h=float(g[2]), en=float(g[3]), floor=int(g[4]), grace=float(g[5]), auto=int(g[6]), v=float(g[7]), dist=float(g[8]), drop=int(g[9]),
                             starts=int(g[10]), lands=int(g[11]), desig=int(g[12]), finds=int(g[13]), unstuck=int(g[14]), hp=float(g[15])))
    return rows, fell


def checks(rows, fell, d):
    R = []

    def add(name, got, want, tol):
        ok = got is not None and abs(got - want) <= tol
        R.append((ok, name, "未測定" if got is None else "%.2f" % got, "%.2f ± %.2f" % (want, tol)))

    f1 = [r for r in rows if 4.0 <= r["t"] < 40.0]
    f2 = [r for r in rows if r["t"] >= 40.0]
    cruise = [r for r in f1 if r["fly"] and r["en"] > 5.0 and r["t"] >= 6.5]
    if len(cruise) >= 4:
        add("飛んでいる間の高さ（基準の床 + %.0f m + 浮き %.2f）" % (d["height"], d["hover"]), sum(r["h"] for r in cruise) / len(cruise), d["height"] + d["hover"], 0.15)
        a, b = cruise[0], cruise[-1]
        add("EN の減り（/s）", (a["en"] - b["en"]) / (b["t"] - a["t"]), d["en"], 0.4)
        add("飛んでいる間の速さ（最高速 %.1f × %.1f）" % (VMAX, d["speed_k"]), max(abs(r["v"]) for r in cruise), VMAX * d["speed_k"], 0.3)
    else:
        add("飛んでいる行", None, 0, 0)
    # 猶予 = EN が 0 になった最初の行 → 自動で探した最初の行（行は 0.5 秒ごと = 許す幅 0.6）。🔴 設計の数から逆算しない（自明な検査にしない）
    g0 = next((r["t"] for r in f1 if r["fly"] and r["en"] <= 0.0), None)
    g1 = next((r["t"] for r in f1 if r["auto"]), None)
    if g0 is not None:
        add("EN が切れてから自動で探すまで（秒・猶予）", None if g1 is None else (g1 - g0), d["grace"], 0.6)
    else:
        add("猶予に入った行（空洞の上で EN が切れた）", None, 0, 0)
    last1 = f1[-1] if f1 else None
    last2 = f2[-1] if f2 else None
    if last1:
        add("1 回目: 自動で探した数", float(last1["finds"]), 1.0, 0.0)
        add("1 回目: 降りた後の高さ（浮き）", last1["h"], d["hover"], 0.1)
        add("1 回目: 降りた後の落下中（0）", float(last1["drop"]), 0.0, 0.0)
    if last2:
        add("2 回目: 空洞の上で切った → 指した数", float(last2["desig"]), 1.0, 0.0)
        add("2 回目: 降りた所（出発点から m・指した点 = 50 m。余白の無い縁なら 4 m まで内へ寄る）", last2["dist"], 50.0, 5.0)
        add("2 回目: 降りた後の高さ（浮き）", last2["h"], d["hover"], 0.1)
        add("2 回目: 降りた後の落下中（0）", float(last2["drop"]), 0.0, 0.0)
        add("降りた数の合計", float(last2["lands"]), 2.0, 0.0)
        add("無傷（HP の最小 − 最大）", min(r["hp"] for r in rows) - max(r["hp"] for r in rows), 0.0, 0.01)
        add("引っ掛かりから戻した数（0 = 柵の上に降りていない）", float(last2["unstuck"]), 0.0, 0.0)
    add("底なしに落ちて戻された機体（0）", float(fell), 0.0, 0.0)
    add("証人: 空洞の上を飛んだ行（下に床 0・飛んでいる 1）≥ 4", float(min(4, sum(1 for r in rows if r["fly"] and not r["floor"]))), 4.0, 0.0)
    return R


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    rows, fell = parse(sys.argv[1])
    print("[SKILL-CHECK10] %s ｜ 飛行の行 %d" % (sys.argv[1], len(rows)))
    if "--neg" in sys.argv:
        bad = 0
        base_ng = len([r for r in checks(rows, fell, D) if not r[0]])
        for k in D:
            d2 = dict(D)
            d2[k] = D[k] * 1.3 + 0.3
            ng = len([r for r in checks(rows, fell, d2) if not r[0]])
            hit = ng > base_ng
            bad += 0 if hit else 1
            print("  %s 設計の数 %s を %.2f → %.2f に動かす → ❌ の行 %d（元 %d）" % ("✅" if hit else "🔴", k, D[k], d2[k], ng, base_ng))
        print("[SKILL-CHECK10] 陰性対照 %s %d / %d を名指しした" % ("✅" if bad == 0 else "🔴", len(D) - bad, len(D)))
        return 0 if bad == 0 else 1
    R = checks(rows, fell, D)
    for ok, name, got, want in R:
        print("  %s %s ｜ 実測 %s ｜ 設計 %s" % ("✅" if ok else "❌", name, got, want))
    ng = sum(1 for r in R if not r[0])
    print("[SKILL-CHECK10] %s %d / %d 行が設計の数の内" % ("✅" if ng == 0 else "❌", len(R) - ng, len(R)))
    return 0 if ng == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
