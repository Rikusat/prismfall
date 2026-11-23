#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_bot_jammer.py — ジャマーの bot の使い方の読み（完成フェーズ 段 8・Ric 2026-11-22「ジャマーが居るとチームが損をする件」）。

  束のサーバーのログ（C:/xgear_tools/s5/batch/<名前>/s*_c*/server.log）と jsonl を読むだけ。乗り換え切の束で使う（機体のロールが試合の間 同じ）。
  出す物（役ごとに並べる = ジャマーだけを見ない）:
    ① 居た所 = 目的ごとの秒の割合（jsonl の obj）
    ② 撃破（最後の一撃の武器の名前で数える）・被撃破・倒されるまでの秒（復帰から倒れるまで）
    ③ 分身: 出した回数・割れた数・分身が出ている 6 秒の窓の内と外で、チームの撃破と被撃破の 1 分あたりの数
    ④ パルス: 使った回数・封印が効いた敵の数の分布（0 機 = 空振り）
    ⑤ ミラージュ（奥の手）: 回数・分身を付けた味方の数
  使い方:
    py -3 -X utf8 tools/net/xgear_bot_jammer.py <束の名前> [--root C:/xgear_tools/s5/batch]
"""
import argparse
import glob
import io
import json
import os
import re
import statistics as st
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
S5 = os.path.abspath(os.path.join(HERE, "..", "look", "cc_final", "s5"))
RN = ["アサルト", "ディフェンダー", "サポート", "オペレーター", "ジャマー"]
WEAPON_ROLE = {"パルス砲": 0, "重砲": 1, "ニードル": 2, "誘導ダート": 3, "アーク散弾": 4}
ON = ["コアへ", "守る", "自サブ", "敵サブ", "付く", "退く", "橋"]
RE_ATT = re.compile(r"\[CC-BOT\] 付けた: 番号 (\d+) = (\w+)（チーム ([AB])・(\S+?)・強さ")
RE_KILL = re.compile(r"\[CC-RULE\] t=([\d.]+) 撃破 XGearCCPawn_(\d+)（チーム ([AB])）← XGearCCPawn_(\d+)（([^）]+)）")
RE_RESP = re.compile(r"\[CC-RULE\] t=([\d.]+) 復帰 XGearCCPawn_(\d+)（")
RE_DECOY = re.compile(r"\[CC-SKILL\] t=([\d.]+) 影分身 XGearCCPawn_(\d+)（(\d+) 体・([\d.]+) 秒）")
RE_POP = re.compile(r"\[CC-SKILL\] t=([\d.]+) 影分身が割れた（XGearCCPawn_(\d+) の分身")
RE_PULSE = re.compile(r"\[CC-SKILL\] t=([\d.]+) ジャミングパルス XGearCCPawn_(\d+)（r [\d.]+ m・敵 (\d+) 機に")
RE_MIR = re.compile(r"\[CC-SKILL\] t=([\d.]+) ミラージュ XGearCCPawn_(\d+)（味方 (\d+) 機に")
RE_MIR5 = re.compile(r"\[CC-SKILL\] t=([\d.]+) ミラージュ XGearCCPawn_(\d+)（本体の分身 (\d+) 体")   # 🔴 docs/78 §5t の作り替え（味方は分身しない）
RE_END = re.compile(r"\[CC-MATCH\] 結果 .*? t=([\d.]+) ")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--root", default="C:/xgear_tools/s5/batch")
    a = ap.parse_args()
    role_of_name = {r: i for i, r in enumerate(RN)}
    n_games = 0
    life = {r: [] for r in range(5)}
    kills = {r: 0 for r in range(5)}
    deaths = {r: 0 for r in range(5)}
    role_min = {r: 0.0 for r in range(5)}
    n_cast = n_pop = n_decoys = 0
    win_sec = out_sec = 0.0
    win_k = win_d = out_k = out_d = 0
    pulse = {}
    mir = []
    mir5 = []
    for d in sorted(glob.glob(os.path.join(a.root, a.name, "s*_c*"))):
        p = os.path.join(d, "server.log")
        if not os.path.exists(p):
            continue
        txt = io.open(p, encoding="utf-8", errors="replace").read()
        me = RE_END.search(txt)
        if not me:
            continue
        t_end = float(me.group(1))
        n_games += 1
        slot_role, slot_team = {}, {}
        for m in RE_ATT.finditer(txt):
            slot_role[int(m.group(1))] = role_of_name.get(m.group(4), -1)
            slot_team[int(m.group(1))] = m.group(3)
        for s, r in slot_role.items():
            if r >= 0:
                role_min[r] += t_end / 60.0
        ks = [(float(t), int(v), vt, int(k), w) for t, v, vt, k, w in RE_KILL.findall(txt)]
        last_up = {s: 0.0 for s in slot_role}
        for m in RE_RESP.finditer(txt):
            pass
        resp = [(float(t), int(s)) for t, s in RE_RESP.findall(txt)]
        ev = sorted([(t, 0, v) for t, v, vt, k, w in ks] + [(t, 1, s) for t, s in resp])
        for t, kind, s in ev:
            if kind == 0:
                r = slot_role.get(s, -1)
                if r >= 0:
                    life[r].append(t - last_up.get(s, 0.0))
                    deaths[r] += 1
            else:
                last_up[s] = t
        for t, v, vt, k, w in ks:
            r = WEAPON_ROLE.get(w, slot_role.get(k, -1))
            if r >= 0:
                kills[r] += 1
        # 分身の窓
        casts = [(float(t), int(s), int(nn), float(sec)) for t, s, nn, sec in RE_DECOY.findall(txt)]
        n_cast += len(casts)
        n_decoys += sum(c[2] for c in casts)
        n_pop += len(RE_POP.findall(txt))
        for team in "AB":
            jam = [s for s, r in slot_role.items() if r == 4 and slot_team.get(s) == team]
            if not jam:
                continue
            wins = sorted((t, t + sec) for t, s, nn, sec in casts if s in jam)
            # 窓をまとめる
            merged = []
            for w0, w1 in wins:
                if merged and w0 <= merged[-1][1]:
                    merged[-1][1] = max(merged[-1][1], w1)
                else:
                    merged.append([w0, w1])
            ws = sum(min(w1, t_end) - w0 for w0, w1 in merged if w0 < t_end)
            win_sec += ws
            out_sec += t_end - ws
            for t, v, vt, k, w in ks:
                inw = any(w0 <= t <= w1 for w0, w1 in merged)
                kteam = slot_team.get(k, "?")
                if kteam == team and vt != team:
                    if inw:
                        win_k += 1
                    else:
                        out_k += 1
                elif vt == team:
                    if inw:
                        win_d += 1
                    else:
                        out_d += 1
        for t, s, nn in RE_PULSE.findall(txt):
            pulse[int(nn)] = pulse.get(int(nn), 0) + 1
        mir += [int(nn) for t, s, nn in RE_MIR.findall(txt)]
        mir5 += [int(nn) for t, s, nn in RE_MIR5.findall(txt)]
    print("== %s: 試合 %d" % (a.name, n_games))
    # jsonl から 目的の秒・ダメージ
    rows = [json.loads(l) for l in io.open(os.path.join(S5, a.name + ".jsonl"), encoding="utf-8") if l.strip()]
    rows = [r for r in rows if "bots" in r]
    print("① 居た所（目的の秒の割合）と ② 撃破・被撃破（役ごと・1 分あたり）:")
    for r in range(5):
        bs = [b for g in rows for b in g["bots"] if b["role"] == r]
        if not bs:
            continue
        tot = sum(sum(b["obj"]) for b in bs) or 1.0
        obj = [100.0 * sum(b["obj"][i] for b in bs) / tot for i in range(7)]
        mins = sum(b["alive"] for b in bs) / 60.0
        allmin = max(role_min[r], 1e-6)
        print("  %-7s %s ｜ 撃破 %.2f・被撃破 %.2f・ダメージ %5.0f / 分 ｜ 倒されるまでの秒 中央値 %.0f（n %d）｜ 動けない %.1f 秒 / 試合" % (
            RN[r], " ".join("%s %2.0f%%" % (ON[i], obj[i]) for i in range(7)), kills[r] / allmin, deaths[r] / allmin,
            sum(b["dmg"] for b in bs) / allmin, st.median(life[r]) if life[r] else 0, len(life[r]), st.mean([b["idle"] for b in bs])))
    print("③ 分身: 出した %d 回（%d 体）・割れた %d（1 体あたり %.0f%%）" % (n_cast, n_decoys, n_pop, 100.0 * n_pop / max(n_decoys, 1)))
    print("   分身が出ている窓の内: %.0f 分・チームの撃破 %.2f / 分・被撃破 %.2f / 分 ｜ 窓の外: %.0f 分・撃破 %.2f / 分・被撃破 %.2f / 分" % (
        win_sec / 60, win_k / max(win_sec / 60, 1e-6), win_d / max(win_sec / 60, 1e-6), out_sec / 60, out_k / max(out_sec / 60, 1e-6), out_d / max(out_sec / 60, 1e-6)))
    tot_p = sum(pulse.values())
    print("④ パルス: %d 回 ｜ 封印が効いた敵の数: %s ｜ 1 回あたり %.2f 機" % (tot_p, "・".join("%d 機 = %d 回" % kv for kv in sorted(pulse.items())), sum(k * v for k, v in pulse.items()) / max(tot_p, 1)))
    if mir:
        print("⑤ ミラージュ: %d 回・分身を付けた味方 平均 %.1f 機" % (len(mir), st.mean(mir)))
    if mir5:
        print("⑤ ミラージュ（§5t の作り替え）: %d 回・本体の分身 平均 %.1f 体" % (len(mir5), st.mean(mir5)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
