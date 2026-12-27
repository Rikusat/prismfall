#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_skill_check11.py — スキルの台本 11（xgear.CCRuleTest 11 = 波 4・アサルト）の [CC-SKILL]・[CC-RULE] の行を、設計の数（docs/89 §4.1）と比べる。
  回し方: SHOTS="2" bash tools/look/cc_final/run_meas.sh s4_script11 40 "xgear.CCMatch 1, xgear.CCRi 0, xgear.CCTune 0, xgear.CC5t 0, xgear.CCRuleTest 11, xgear.CCPreSec 4"
          py -3 -X utf8 tools/net/xgear_skill_check11.py C:/xgear_tools/meas/s4_script11.log [--neg]
  🔴 撮る時刻（SHOTS）を 0.1 秒の押しの窓の近くに置かない（撮影の引っ掛かり 0.2 秒が窓を飛び越える = 1 本目でゲートインパクトが出なかった）
   🔴 xgear.CCRi 0, xgear.CCTune 0, xgear.CC5t 0 = この道具の線が書かれた時の技の形（今の既定 = xgear.CCRi 63・xgear.CCTune 255・xgear.CC5t 175 で回すと数が違う）。2026-12-28 に最後のビルド s5c_a2 で空回し = 15 / 15 行（RI1 段 5c C-5）
"""
import io
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

D = {"dash_m": 22.0, "dash_cd": 8.0, "dash_dmg": 120.0, "push_side": 4.8, "break_k": 1.25, "impact_dmg": 150.0, "impact_push": 14.0, "cap_k": 2.0, "tail_k": 0.5}
SHOT = 35.0   # 台本のアサルトの主射撃 1 発
CAP = 6.0     # コアの制圧 秒（1 機）
MARK = re.compile(r"台本 (\d+): (.*?) ｜ As \(([-0-9.]+), ([-0-9.]+)\)・B0 \(([-0-9.]+), ([-0-9.]+)\) HP ([0-9.]+)・B1 \(([-0-9.]+), ([-0-9.]+)\) HP ([0-9.]+) ｜ "
                  r"突進 (\d+) 回（当てた (\d+)）・再使用の残り ([0-9.]+)・衝撃で当てた (\d+)・追い風 (\d+)・当たった弾 (\d+)・コアの持ち主 (-?\d+)")


def parse(path):
    marks, ev = {}, []
    for ln in io.open(path, encoding="utf-8", errors="replace"):
        m = re.search(r"\[CC-(?:SKILL|RULE)\] t=([-0-9.]+) (.*)", ln)
        if not m:
            continue
        t, body = float(m.group(1)), m.group(2).strip()
        k = MARK.match(body)
        if k:
            g = k.groups()
            marks[int(g[0])] = dict(t=t, ax=float(g[2]), ay=float(g[3]), b0x=float(g[4]), b0y=float(g[5]), b0=float(g[6]), b1x=float(g[7]), b1y=float(g[8]), b1=float(g[9]),
                                    dash=int(g[10]), dhit=int(g[11]), cd=float(g[12]), ihit=int(g[13]), tail=int(g[14]), shots=int(g[15]), core=int(g[16]))
        else:
            ev.append((t, body))
    return marks, ev


def rows(marks, ev, d):
    R = []

    def add(name, got, want, tol):
        ok = got is not None and abs(got - want) <= tol
        R.append((ok, name, "未測定" if got is None else "%.2f" % got, "%.2f ± %.2f" % (want, tol)))

    need = lambda *ks: all(k in marks for k in ks)  # noqa: E731
    if need(0, 1, 2):
        add("突進: 進んだ距離（m）", abs(marks[0]["ax"] - marks[1]["ax"]), d["dash_m"], 0.4)
        add("突進: 触れた敵のダメージ", marks[0]["b0"] - marks[1]["b0"], d["dash_dmg"], 0.5)
        add("突進: 触れた敵が横へ動いた（m・押し %.1f + 機体どうしの押し合い）" % d["push_side"], abs(marks[1]["b0y"] - marks[0]["b0y"]), d["push_side"], 0.8)
        add("突進: 0.6 秒後の再使用の残り（%.0f − 0.6）" % d["dash_cd"], marks[1]["cd"], d["dash_cd"] - (marks[1]["t"] - 4.0), 0.08)
        add("突進: 再使用の内の Q は出ない（回数）", float(marks[2]["dash"]), 1.0, 0.0)
    if need(3, 4):
        add("突進: %.0f 秒後の Q は出る（回数 2・距離 m）" % d["dash_cd"], abs(marks[3]["ax"] - marks[4]["ax"]) if marks[4]["dash"] == 2 else None, d["dash_m"], 0.4)
        add("突進: 誰にも触れない（当てた数は 1 のまま）", float(marks[4]["dhit"]), 1.0, 0.0)
    if need(5, 6):
        n = marks[6]["shots"] - marks[5]["shots"]
        add("破甲: %d 発のダメージ（1 発目 %.0f + 残り × %.2f）" % (n, SHOT, d["break_k"]), marks[5]["b1"] - marks[6]["b1"], SHOT + (n - 1) * SHOT * d["break_k"] if n > 0 else -1, 1.0)
    if need(7, 8):
        add("衝撃: B0 のダメージ", marks[7]["b0"] - marks[8]["b0"], d["impact_dmg"], 0.5)
        add("衝撃: B1 のダメージ", marks[7]["b1"] - marks[8]["b1"], d["impact_dmg"], 0.5)
        add("衝撃: B0 が外へ動いた（m）", abs(marks[8]["b0x"] - marks[7]["b0x"]), d["impact_push"], 0.6)
        add("衝撃: B1 が外へ動いた（m）", abs(marks[8]["b1y"] - marks[7]["b1y"]), d["impact_push"], 0.6)
    if need(9, 10):
        k = marks[10]["tail"] - marks[9]["tail"]
        add("追い風: 倒した %d 機ぶん再使用が半分ずつ（0.2 秒後の残り）" % k, marks[10]["cd"], marks[9]["cd"] * (d["tail_k"] ** k) - (marks[10]["t"] - marks[9]["t"]), 0.08)
        add("証人: 追い風の数 ≥ 2", float(min(2, k)), 2.0, 0.0)
    t0 = next((t for t, b in ev if b.startswith("コア: 制圧が始まった")), None)
    t1 = next((t for t, b in ev if b.startswith("コア: 制圧 = チーム")), None)
    add("衝撃の後の制圧の秒（%.0f ÷ %.0f）" % (CAP, d["cap_k"]), None if (t0 is None or t1 is None) else t1 - t0, CAP / d["cap_k"], 0.08)
    return R


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    marks, ev = parse(sys.argv[1])
    print("[SKILL-CHECK11] %s ｜ 台本の印 %d・出来事 %d" % (sys.argv[1], len(marks), len(ev)))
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
        print("[SKILL-CHECK11] 陰性対照 %s %d / %d を名指しした" % ("✅" if bad == 0 else "🔴", len(D) - bad, len(D)))
        return 0 if bad == 0 else 1
    R = rows(marks, ev, D)
    for ok, name, got, want in R:
        print("  %s %s ｜ 実測 %s ｜ 設計 %s" % ("✅" if ok else "❌", name, got, want))
    ng = sum(1 for r in R if not r[0])
    print("[SKILL-CHECK11] %s %d / %d 行が設計の数の内" % ("✅" if ng == 0 else "❌", len(R) - ng, len(R)))
    return 0 if ng == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
