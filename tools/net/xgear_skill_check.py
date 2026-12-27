#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_skill_check.py — スキルの台本（xgear.CCRuleTest 4 = 波 1・サポート）の [CC-SKILL] の行を、設計の数（docs/89 §4）と比べる。

  回し方（単独のラン・盤面 B）:
    SHOTS="5;11;22" bash tools/look/cc_final/run_meas.sh s4_script4 58 "xgear.CCMatch 1, xgear.CCRi 0, xgear.CCTune 0, xgear.CC5t 0, xgear.CCRuleTest 4, xgear.CCPreSec 4"
    py -3 -X utf8 tools/net/xgear_skill_check.py C:/xgear_tools/meas/s4_script4.log
    py -3 -X utf8 tools/net/xgear_skill_check.py <log> --neg     … 陰性対照: 設計の数を 1 つずつ動かして、全部の行が ❌ になることを確かめる

  台本（試合の時計の秒）: 3 = 置く（A0 の HP 300・S の HP 500）/ 4〜7 = S が Q（リペアビーム）/ 10〜15 = S が B0 へ E（スタンビーム）/ 20 = 奥の手を満にして F
    / 33〜36 = B0 を自陣の拠点の区画のすぐ外に置いて E（繋がる）/ 37〜40 = B0 を区画の中に置いて E（繋がらない）
  設計の数: リペア 90 HP/s・ビームの EN 20 /s・自己修復 5 秒後から 25 HP/s・スタン = 減速 ×0.70・0.8 秒で麻痺・最長 1.5 秒・区画 120 HP/s・8 秒
   🔴 xgear.CCRi 0, xgear.CCTune 0, xgear.CC5t 0 = この道具の線が書かれた時の技の形（今の既定 = xgear.CCRi 63・xgear.CCTune 255・xgear.CC5t 175 で回すと数が違う）。2026-12-28 に最後のビルド s5c_a2 で空回し = 17 / 17 行（RI1 段 5c C-5）
"""
import io
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

D = {"repair": 90.0, "en": 20.0, "self": 25.0, "self_wait": 5.0, "slow": 0.70, "stun_in": 0.8, "stun_max": 1.5, "field": 120.0, "field_sec": 8.0}


def parse(path):
    marks, ev = {}, []
    for ln in io.open(path, encoding="utf-8", errors="replace"):
        m = re.search(r"\[CC-SKILL\] t=([-0-9.]+) (.*)", ln)
        if not m:
            continue
        t, body = float(m.group(1)), m.group(2).strip()
        k = re.match(r"台本 (\d+): (.*?) ｜ A0 の HP ([0-9.]+)・S の HP ([0-9.]+)・S の EN ([0-9.]+)・奥の手 ([0-9.]+)・B0 の麻痺 (\d)・速さの倍率 ([0-9.]+)・繋がり (\d)", body)
        if k:
            marks[int(k.group(1))] = {"t": t, "a0": float(k.group(3)), "s": float(k.group(4)), "en": float(k.group(5)), "ult": float(k.group(6)),
                                      "stun": int(k.group(7)), "k": float(k.group(8)), "link": int(k.group(9))}
        else:
            ev.append((t, body))
    return marks, ev


def first(ev, pat, after=-1e9):
    for t, b in ev:
        if t >= after and re.search(pat, b):
            return t
    return None


def rows(marks, ev, d):
    R = []

    def add(name, got, want, tol, unit=""):
        ok = got is not None and abs(got - want) <= tol
        R.append((ok, name, "未測定" if got is None else "%.2f%s" % (got, unit), "%.2f%s ± %.2f" % (want, unit, tol)))

    def need(*ks):
        return all(k in marks for k in ks)

    # リペアビーム: 2 秒の間（台本 1 → 2）と 3 秒の間（1 → 3）
    if need(1, 2, 3):
        t_on = first(ev, r"^リペアビーム \S+ → XGear", marks[1]["t"] - 0.1)
        base = t_on if t_on is not None else marks[1]["t"]
        add("リペアビームの回復（HP/s・繋いでから 3 秒）", (marks[3]["a0"] - marks[1]["a0"]) / (marks[3]["t"] - base), d["repair"], d["repair"] * 0.04)
        add("ビームの EN（/s・同じ間）", (marks[1]["en"] - marks[3]["en"]) / (marks[3]["t"] - base), d["en"], d["en"] * 0.04)
    else:
        add("リペアビームの回復（HP/s）", None, d["repair"], 0)
    # 自己修復: 置いて（3 秒）から 5 秒は 0・その後 25 HP/s（台本 3 = 7 秒 → 台本 4 = 10 秒）
    if need(0, 3, 4):
        add("自己修復が始まる前（7 秒の S の HP − 置いたときの HP）", marks[3]["s"] - marks[0]["s"], 0.0, 0.5)
        add("自己修復（HP/s・待ち %.0f 秒の後）" % d["self_wait"], (marks[4]["s"] - marks[0]["s"]) / max(0.01, marks[4]["t"] - (marks[0]["t"] + d["self_wait"])), d["self"], d["self"] * 0.06)
    # スタンビーム
    t_c = first(ev, r"^スタンビーム \S+ → XGear", 9.5)
    t_in = first(ev, r"^麻痺が入った", 9.5)
    t_out = first(ev, r"^麻痺が切れた .*最長", 9.5)
    add("麻痺が入るまで（秒）", None if (t_c is None or t_in is None) else t_in - t_c, d["stun_in"], 0.05)
    add("麻痺の長さ（秒・最長）", None if (t_in is None or t_out is None) else t_out - t_in, d["stun_max"], 0.05)
    if need(5, 6, 7):
        add("0.5 秒当てた所の速さの倍率（減速だけ・麻痺 0）", marks[5]["k"] + marks[5]["stun"] * 10, d["slow"], 0.005)
        add("1.5 秒当てた所の麻痺（1 = 入っている）", float(marks[6]["stun"]), 1.0, 0.0)
        add("3 秒当てた所の麻痺（0 = 切れている）", float(marks[7]["stun"]), 0.0, 0.0)
    # EN が切れた後、押したままでも繋ぎ直さない（14 秒台に「スタンビーム → 」の行が無い）
    re_on = [t for t, b in ev if 13.0 <= t < 16.0 and re.match(r"スタンビーム \S+ → ", b)]
    add("EN が切れた後に繋ぎ直した回数（13〜16 秒）", float(len(re_on)), 0.0, 0.0)
    # リカバリーフィールド
    t_f = first(ev, r"^リカバリーフィールド", 19.5)
    t_fe = first(ev, r"^区画が消えた", 19.5)
    if need(9, 10) and t_f is not None:
        add("リカバリーフィールドの回復（HP/s・2 秒の間）", (marks[10]["a0"] - marks[9]["a0"]) / (marks[10]["t"] - t_f), d["field"], d["field"] * 0.04)
    else:
        add("リカバリーフィールドの回復（HP/s）", None, d["field"], 0)
    add("区画の長さ（秒）", None if (t_f is None or t_fe is None) else t_fe - t_f, d["field_sec"], 0.06)
    if need(9, 10):
        add("奥の手を使った後のたまり（F の 2 秒後は 30 より下）", 1.0 if marks[10]["ult"] < 30.0 else 0.0, 1.0, 0.0)
    # 拠点の安全地帯（敵対の効果の口）
    if need(12, 14):
        add("区画のすぐ外の敵に繋がる（陽性対照 = 1）", float(marks[12]["link"]), 1.0, 0.0)
        add("区画の中の敵に繋がらない（0）", float(marks[14]["link"]), 0.0, 0.0)
        add("区画の中の敵の速さの倍率（1.00 のまま）", marks[14]["k"], 1.0, 0.001)
    else:
        add("拠点の安全地帯の場面", None, 0, 0)
    zin = [b for t, b in ev if "区画の場面（中）" in b]
    add("証人: 区画の場面（中）で B0 が自陣の区画の中（1）", None if not zin else float(re.search(r"B0 は自陣の区画の中 (\d)", zin[0]).group(1)), 1.0, 0.0)
    return R


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    marks, ev = parse(sys.argv[1])
    print("[SKILL-CHECK] %s ｜ 台本の印 %d・出来事 %d" % (sys.argv[1], len(marks), len(ev)))
    if "--neg" in sys.argv:
        # 陰性対照: 設計の数を 1 つずつ動かす → その数に掛かる行が ❌ になること
        bad = 0
        for k in D:
            d2 = dict(D)
            d2[k] = D[k] * 1.25 + 0.3
            ng = [r for r in rows(marks, ev, d2) if not r[0]]
            base_ng = [r for r in rows(marks, ev, D) if not r[0]]
            hit = len(ng) > len(base_ng)
            bad += 0 if hit else 1
            print("  %s 設計の数 %s を %.2f → %.2f に動かす → ❌ の行 %d（元 %d）" % ("✅" if hit else "🔴", k, D[k], d2[k], len(ng), len(base_ng)))
        print("[SKILL-CHECK] 陰性対照 %s %d / %d を名指しした" % ("✅" if bad == 0 else "🔴", len(D) - bad, len(D)))
        return 0 if bad == 0 else 1
    R = rows(marks, ev, D)
    for ok, name, got, want in R:
        print("  %s %s ｜ 実測 %s ｜ 設計 %s" % ("✅" if ok else "❌", name, got, want))
    ng = sum(1 for r in R if not r[0])
    print("[SKILL-CHECK] %s %d / %d 行が設計の数の内" % ("✅" if ng == 0 else "❌", len(R) - ng, len(R)))
    return 0 if ng == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
