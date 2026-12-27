#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_skill_check6.py — スキルの台本 6（xgear.CCRuleTest 6 = 波 2・ディフェンダー）の [CC-SKILL] の行を、設計の数（docs/89 §4.2）と比べる。
  回し方: SHOTS="2" bash tools/look/cc_final/run_meas.sh s4_script6 62 "xgear.CCMatch 1, xgear.CCRi 0, xgear.CCTune 0, xgear.CC5t 0, xgear.CCRuleTest 6, xgear.CCPreSec 4"
          py -3 -X utf8 tools/net/xgear_skill_check6.py C:/xgear_tools/meas/s4_script6.log [--neg]
  設計の数: 壁 = 置いて 1.0 秒で固まる・固まって 8 秒で崩れる・節の HP 1,200・2 回分（1 回 12 秒）/ 天蓋 = 5 秒・外からの敵の弾を止める / アンカー = 頭打ち × 0.65・ブースト不可
   🔴 xgear.CCRi 0, xgear.CCTune 0, xgear.CC5t 0 = この道具の線が書かれた時の技の形（今の既定 = xgear.CCRi 63・xgear.CCTune 255・xgear.CC5t 175 で回すと数が違う）。2026-12-28 に最後のビルド s5c_a2 で空回し = 18 / 18 行（RI1 段 5c C-5）
"""
import io
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

D = {"solid": 1.0, "life": 8.0, "node_hp": 1200.0, "recharge": 12.0, "canopy_sec": 5.0, "anchor_k": 0.65}
DPS = 35.0 * 8.0   # 台本の B0 = アサルトの主射撃（35 × 8 /s）
MARK = re.compile(r"台本 (\d+): (.*?) ｜ D の HP ([0-9.]+)・壁の残り (\d+)・置いた壁 (\d+)・壁に当たった弾 (\d+)（削った ([0-9.]+)）・B0 と D の間隔 ([0-9.]+) m・B0 の速さ ([-0-9.]+) ｜ "
                  r"天蓋に当たった弾 (\d+)・区画 (\d+)・B0 は敵の区画の中 (\d)・B0 の最高速 ([0-9.]+)")


def parse(path):
    marks, ev = {}, []
    for ln in io.open(path, encoding="utf-8", errors="replace"):
        m = re.search(r"\[CC-SKILL\] t=([-0-9.]+) (.*)", ln)
        if not m:
            continue
        t, body = float(m.group(1)), m.group(2).strip()
        k = MARK.match(body)
        if k:
            g = k.groups()
            marks[int(g[0])] = dict(t=t, hp=float(g[2]), ch=int(g[3]), walls=int(g[4]), whit=int(g[5]), wdmg=float(g[6]), gap=float(g[7]), v=float(g[8]),
                                    chit=int(g[9]), fld=int(g[10]), infld=int(g[11]), vmax=float(g[12]))
        else:
            ev.append((t, body))
    return marks, ev


def rows(marks, ev, d):
    R = []

    def add(name, got, want, tol):
        ok = got is not None and abs(got - want) <= tol
        R.append((ok, name, "未測定" if got is None else "%.2f" % got, "%.2f ± %.2f" % (want, tol)))

    def flag(name, cond):
        R.append((bool(cond), name, "未測定" if cond is None else ("はい" if cond else "いいえ"), "はい"))

    places = [(t, b) for t, b in ev if "→ 置いた（" in b]
    falls = [t for t, b in ev if b.startswith("結晶の壁が崩れた（時間")]
    if places:
        t0, b0 = places[0]
        ms = re.search(r"節 (\d) 枚・機体から ([0-9.]+) m・固まる t=([0-9.]+)・崩れる t=([0-9.]+)", b0)
        add("壁: 置いてから固まるまで（秒）", float(ms.group(3)) - t0 if ms else None, d["solid"], 0.03)
        add("壁: 機体からの間隔（m・8〜35 の内）", float(ms.group(2)) if ms else None, 21.5, 13.5)
        add("壁: 固まってから崩れるまで（秒・実際に崩れた行）", (falls[0] - float(ms.group(3))) if (ms and falls) else None, d["life"], 0.06)
    else:
        add("壁を置いた行", None, 1, 0)
    need = lambda *ks: all(k in marks for k in ks)  # noqa: E731
    if need(0, 1, 3, 4, 5):
        add("壁: 置いた後の残り回数", float(marks[1]["ch"]), 1.0, 0.0)
        add("壁: 2 秒 撃たれても D の HP は満のまま（HP の差）", marks[0]["hp"] - marks[3]["hp"], 0.0, 0.01)
        add("壁: その間に壁に当たった弾（8 /s × 2 秒）", float(marks[3]["whit"]), 16.0, 2.0)
        brk = [t for t, b in ev if b.startswith("結晶の壁の節が割れた")]
        add("壁: 節が割れるまで（秒・1 枚 %.0f ÷ %.0f /s）" % (d["node_hp"], DPS), (brk[0] - 6.0) if brk else None, d["node_hp"] / DPS, 0.25)
        flag("壁: 節が割れた後は D に当たる（HP が減った）", marks[4]["hp"] < marks[0]["hp"] - 1.0)
        add("壁: %.0f 秒で 1 回分 戻る（置いた 4.5 秒 → 17 秒の残り）" % d["recharge"], float(marks[5]["ch"]), 2.0 if (17.0 - 4.52) >= d["recharge"] else 1.0, 0.0)
    if need(7, 8) and len(places) >= 2:
        ms2 = re.search(r"機体から ([0-9.]+) m", places[1][1])
        wall_gap = float(ms2.group(1)) if ms2 else 0.0
        flag("壁: 走ってきた敵が壁の手前で止まる（間隔 > 壁まで・速さ < 1）", marks[7]["gap"] > wall_gap + 0.5 and abs(marks[7]["v"]) < 1.0)
        flag("壁: 崩れた後は進む（陽性対照 = 速さ > 5）", abs(marks[8]["v"]) > 5.0)
    if need(9, 11, 12):
        add("天蓋: 外から 3 秒 撃たれても D の HP は満のまま（HP の差）", marks[9]["hp"] - marks[11]["hp"], 0.0, 0.01)
        flag("天蓋: その間に天蓋が止めた弾 ≥ 20", marks[11]["chit"] >= 20)
        tc = next((t for t, b in ev if b.startswith("結晶の天蓋 ") and "r " in b), None)
        te = next((t for t, b in ev if b.startswith("区画が消えた（種類 3")), None)
        add("天蓋: 長さ（秒）", None if (tc is None or te is None) else te - tc, d["canopy_sec"], 0.06)
        flag("天蓋: 消えた後は D に当たる（陽性対照）", marks[12]["hp"] < marks[9]["hp"] - 1.0)
    if need(15, 16):
        flag("アンカー: 敵が区画の中に居る（証人）", marks[15]["infld"] == 1)
        add("アンカー: 区画の中の速さ ÷ 最高速（ブーストを押している）", abs(marks[15]["v"]) / max(marks[15]["vmax"], 0.01), d["anchor_k"], 0.02)
        flag("アンカー: 区画が消えた後はブーストが効く（速さ > 最高速）", abs(marks[16]["v"]) > marks[16]["vmax"] + 1.0)
    return R


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    marks, ev = parse(sys.argv[1])
    print("[SKILL-CHECK6] %s ｜ 台本の印 %d・出来事 %d" % (sys.argv[1], len(marks), len(ev)))
    if "--neg" in sys.argv:
        bad = 0
        base_ng = len([r for r in rows(marks, ev, D) if not r[0]])
        for k in D:
            d2 = dict(D)
            d2[k] = D[k] * 1.3 + 0.2
            ng = len([r for r in rows(marks, ev, d2) if not r[0]])
            hit = ng > base_ng
            bad += 0 if hit else 1
            print("  %s 設計の数 %s を %.2f → %.2f に動かす → ❌ の行 %d（元 %d）" % ("✅" if hit else "🔴", k, D[k], d2[k], ng, base_ng))
        print("[SKILL-CHECK6] 陰性対照 %s %d / %d を名指しした" % ("✅" if bad == 0 else "🔴", len(D) - bad, len(D)))
        return 0 if bad == 0 else 1
    R = rows(marks, ev, D)
    for ok, name, got, want in R:
        print("  %s %s ｜ 実測 %s ｜ 設計 %s" % ("✅" if ok else "❌", name, got, want))
    ng = sum(1 for r in R if not r[0])
    print("[SKILL-CHECK6] %s %d / %d 行が設計の数の内" % ("✅" if ng == 0 else "❌", len(R) - ng, len(R)))
    return 0 if ng == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
