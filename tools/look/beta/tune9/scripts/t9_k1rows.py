# -*- coding: utf-8 -*-
"""tune9 段 2（Ric 2026-12-13 17:45・docs/78 §5z-36 の 4）: 型 1 の機体の行（型 1 の設計値 = docs/78 §5z-34 の合格の走行）。毎ビルド測る。
   行 1「2.0 秒で各ロールの最高速」= 台本 41 の直線で Space を押した刻みから上限に着くまで 236〜242 刻み（1/120 秒）・上限 = ロールの最高速（± 0.05 m/s）
   行 2「保つ（揺れ 0）」= 上限に着いてから Space を離すまでの速さの幅 ≤ 0.01 m/s
   行 3「跳ね返りで止まる 0 件」= 台本 41 の 12 場面（壁・遮蔽物・見えない壁 × 正面 / 斜め × Space / W）で、最初の当たりで止まった 0・面へ 4 m/s より速いのに跳ね返らない 0
   行 4「外環の縁で落下 0」= 5 ロール × 外向き 4 方角（edges_k1.txt）で降下 0・高さの最小 −3 m より上
   入力 = t9_k1ref.sh の 5 本（shot_<札>_r0〜r4）と edges_k1.txt の 1 本（t9_shot.sh）
   py -3 -X utf8 t9_k1rows.py <札> <外環の dir> [--neg]   （--neg = 陰性対照: 読んだ数を崩して 4 行とも 🔴 になる事を見る）"""
import argparse
import io
import json
import os
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
ROLE = ["アサルト", "ディフェンダー", "サポート", "オペレーター", "ジャマー"]
VMAX = [22.50, 16.20, 22.50, 19.80, 20.25]   # docs/78 §5z-34（Ric 2026-12-13 01:43 の合格）
RS = re.compile(r"\[CC-ROLE-SCRIPT\] t=[0-9.]+ 試合 ([0-9.]+) 打つ: (.*)")
RP = re.compile(r"\[CC-PROTO\] 速さ ([\-0-9.]+) m/s.*跳ね返り (\d+) 回（最後 ([\-0-9.]+) m/s）・壁 (\d+)・縁 (\d+)・降下 (\d+) ｜ 位置 \(([\-0-9.]+), ([\-0-9.]+)\) 高さ ([\-0-9.]+)")
KIND = re.compile(r"\[CC-MOVEKIND\] 走行の型 = (\d)")


def scene(log):
    js = log + ".k1rows.json"
    p = subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "t9_scene.py"), log, "--side", "L", "--json", js], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0 or not os.path.exists(js):
        return None, p.stdout[-300:]
    return json.load(io.open(js, encoding="utf-8")), ""


def edges(log):
    seg, rows, kind = None, [], None
    for ln in io.open(log, encoding="utf-8", errors="replace"):
        if kind is None:
            k = KIND.search(ln)
            if k:
                kind = int(k.group(1))
        m = RS.search(ln)
        if m and "me:" in m.group(2):
            if seg:
                rows.append(seg)
            seg = {"cmd": m.group(2).strip().split()[-1], "vmax": 0.0, "d0": None, "d1": 0, "zmin": 99.0, "e0": None, "e1": 0}
            continue
        m = RP.search(ln)
        if m and seg:
            v, d, z, e = float(m.group(1)), int(m.group(6)), float(m.group(9)), int(m.group(5))
            if seg["d0"] is None:
                seg["d0"], seg["e0"] = d, e
            seg["vmax"] = max(seg["vmax"], v)
            seg["d1"], seg["e1"] = d, e
            seg["zmin"] = min(seg["zmin"], z)
    if seg:
        rows.append(seg)
    return [r for r in rows if r["d0"] is not None], kind


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tag")
    ap.add_argument("edges_dir")
    ap.add_argument("--neg", action="store_true")
    a = ap.parse_args()
    ok = {1: True, 2: True, 3: True, 4: True}
    lines = []
    for r in range(5):
        d = "C:/xgear_tools/tune9/shot_%s_r%d" % (a.tag, r)
        log = os.path.join(d, "ue.log")
        if not os.path.exists(log):
            print("🔴 %s のログが無い = 未測定" % d)
            ok = {k: False for k in ok}
            continue
        sc, err = scene(log)
        if not sc:
            print("🔴 %s を読めない = 未測定 %s" % (d, err))
            ok = {k: False for k in ok}
            continue
        rp, tot = sc["ramp"], sc["tot"]
        steps, cap = rp.get("steps"), rp.get("cap") or 0.0
        hw = (rp.get("hold_max") or 0.0) - (rp.get("hold_min") or 0.0)
        if a.neg:   # 陰性対照: 加速を 30 刻み遅く・上限を 1 m/s 低く・保つ幅 0.5 m/s・止まった 1
            steps = (steps or 0) + 30; cap -= 1.0; hw += 0.5; tot = dict(tot, stop_first=tot["stop_first"] + 1)
        r1 = sc["kind"] == 1 and steps is not None and 236 <= steps <= 242 and abs(cap - VMAX[r]) <= 0.05
        r2 = sc["kind"] == 1 and rp.get("hold_n", 0) >= 120 and hw <= 0.01
        r3 = sc["kind"] == 1 and tot["hits"] >= 1 and tot["stop_first"] == 0 and tot["nobounce_fast"] == 0
        ok[1] &= r1; ok[2] &= r2; ok[3] &= r3
        lines.append("| %s | %s 刻み（%.3f 秒）・上限 %.2f（設計 %.2f）%s | %d 刻み・幅 %.4f m/s %s | 当たり %d・跳ね返り %d・最初の当たりで止まった %d・4 m/s 超で跳ね返らない %d %s |" % (
            ROLE[r], steps, (steps or 0) / 120.0, cap, VMAX[r], "✅" if r1 else "🔴", rp.get("hold_n", 0), hw, "✅" if r2 else "🔴",
            tot["hits"], tot["bounced"], tot["stop_first"], tot["nobounce_fast"], "✅" if r3 else "🔴"))
    er, ek = edges(os.path.join(a.edges_dir, "ue.log")) if os.path.exists(os.path.join(a.edges_dir, "ue.log")) else ([], None)
    falls = [x for x in er if (x["d1"] - x["d0"]) > 0 or x["zmin"] < -3.0]
    noedge = [x for x in er if (x["e1"] - x["e0"]) < 1]   # 縁に 1 回も当たらなかった場面 = 測れていない（助走が足りない など）
    if a.neg and er:
        falls = falls + [er[0]]
    ok[4] = ek == 1 and len(er) >= 30 and not falls and not noedge
    vfast = max((x["vmax"] for x in er if x["cmd"].startswith(("me:80:", "me:-80:"))), default=0.0)
    print("| ロール | 行 1「2.0 秒で各ロールの最高速」| 行 2「保つ（揺れ 0）」| 行 3「跳ね返りで止まる 0 件」|")
    print("|---|---|---|---|")
    for ln in lines:
        print(ln)
    print("- 行 4「外環の縁で落下 0」: 型 %s・場面 %d（5 ロール × 輪の上から外向き 4 方角 + 最高速で東西 2）・落ちた %d・縁に当たらなかった %d・最高速の場面の最大 %.2f m/s %s%s" % (
          ek, len(er), len(falls), len(noedge), vfast, "✅" if ok[4] else "🔴", "（" + " / ".join(f["cmd"] for f in (falls + noedge)[:4]) + "）" if (falls or noedge) else ""))
    print("[T9-K1ROWS] %s%s ｜ 行 1 %s・行 2 %s・行 3 %s・行 4 %s" % (a.tag, "（陰性対照）" if a.neg else "", *("✅" if ok[k] else "🔴" for k in (1, 2, 3, 4))))
    return 0 if all(ok.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
