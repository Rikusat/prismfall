#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_skill_check14.py — スキルの台本 14（xgear.CCRuleTest 14 = 波 4・ジャマー）の [CC-SKILL] の行を、設計の数（docs/89 §4.5）と比べる。
  回し方: SHOTS="2" bash tools/look/cc_final/run_meas.sh s4_script14 42 "xgear.CCMatch 1, xgear.CCRi 0, xgear.CCTune 0, xgear.CC5t 0, xgear.CCRuleTest 14, xgear.CCPreSec 4"
          py -3 -X utf8 tools/net/xgear_skill_check14.py C:/xgear_tools/meas/s4_script14.log [--neg]
   🔴 xgear.CCRi 0, xgear.CCTune 0, xgear.CC5t 0 = この道具の線が書かれた時の技の形（今の既定 = xgear.CCRi 63・xgear.CCTune 255・xgear.CC5t 175 で回すと数が違う）。2026-12-28 に最後のビルド s5c_a2 で空回し = 22 / 22 行（RI1 段 5c C-5）
"""
import io
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

D = {"clones": 2.0, "clone_sec": 6.0, "mark_sec": 3.0, "pulse_sec": 3.0, "mirage_k": 1.25, "scan_sec": 5.0, "thin_k": 0.5}
MARK = re.compile(r"台本 (\d+): (.*?) ｜ 分身 (\d+)（出した (\d+)・割れた (\d+)）・B の器の印 (-?\d+)・E0 の HP ([0-9.]+)・E1 の状態 (\d+)・封印した (\d+)・Ba の速さ ([-0-9.]+)（最高速 ([0-9.]+)）・"
                  r"A の器: J の印 (\d)・Ba の印 (\d)・味方に見える分身 (-?\d+)")


REP = re.compile(r"\[CC-DECOY-REP\] t=([-0-9.]+) 分身 (\S+)（元 (\S+)・(人|bot)・ロール (\d+)）: 比べた欄 名札 (\d+)・.*?｜ 違う名札の欄 (\d+): (.*?) ｜ 違う動きの欄 (\d+): (.*?) ｜ 速さの倍率 本物 ([0-9.]+)・分身 ([0-9.]+)")


def parse(path):
    marks, ev = {}, []
    reps = []
    for ln in io.open(path, encoding="utf-8", errors="replace"):
        r = REP.search(ln)
        if r:
            reps.append(dict(t=float(r.group(1)), nid=int(r.group(6)), did=int(r.group(7)), names=r.group(8), dmv=int(r.group(9)), ko=float(r.group(11)), kd=float(r.group(12))))
            continue
        m = re.search(r"\[CC-SKILL\] t=([-0-9.]+) (.*)", ln)
        if not m:
            continue
        t, body = float(m.group(1)), m.group(2).strip()
        k = MARK.match(body)
        if k:
            g = k.groups()
            marks[int(g[0])] = dict(t=t, dec=int(g[2]), made=int(g[3]), pop=int(g[4]), bmark=int(g[5]), e0=float(g[6]), e1=int(g[7]), sil=int(g[8]), v=float(g[9]), vmax=float(g[10]),
                                    mj=int(g[11]), mb=int(g[12]), seen=int(g[13]))
        else:
            ev.append((t, body))
    parse.reps = reps
    return marks, ev


def rows(marks, ev, d):
    R = []

    def add(name, got, want, tol):
        ok = got is not None and abs(got - want) <= tol
        R.append((ok, name, "未測定" if got is None else "%.2f" % got, "%.2f ± %.2f" % (want, tol)))

    need = lambda *ks: all(k in marks for k in ks)  # noqa: E731
    if need(1, 2, 3):
        add("影分身: 出た数", float(marks[1]["dec"]), d["clones"], 0.0)
        add("影分身: 味方に見える分身（器）", float(marks[1]["seen"]), d["clones"], 0.0)
        add("影分身: 撃たれて割れた数 ≥ 1", float(min(1, marks[2]["pop"])), 1.0, 0.0)
        add("影分身: 撃った敵に付いた印（B の器）", float(marks[2]["bmark"]), 1.0, 0.0)
        tp = [t for t, b in ev if b.startswith("影分身が割れた")]
        add("影分身: 最後に割れてから %.0f 秒後の印（0 = 消えている）" % d["mark_sec"], float(marks[3]["bmark"]), 0.0 if (tp and marks[3]["t"] - tp[-1] >= d["mark_sec"]) else 1.0, 0.0)
    t_q = next((t for t, b in ev if b.startswith("影分身 ") and "2 体" in b), None)
    t_f = next((t for t, b in ev if b.startswith("ミラージュ ")), None)
    t_gone = [t for t, b in ev if b.startswith("影分身が消えた（時間")]
    add("影分身: 長さ（秒・ミラージュの分身が時間で消えた行）", None if (t_f is None or not t_gone) else t_gone[0] - t_f, d["clone_sec"], 0.06)
    if need(6, 7, 8):
        add("パルス: 封印の旗（E1 の状態の 4）", float(marks[6]["e1"] & 4), 4.0, 0.0)
        beams = [t for t, b in ev if b.startswith("リペアビーム ") and "→ XGear" in b]
        add("パルス: 封印の間に E1 のビームは出ない（13〜15 秒の行）", float(sum(1 for t in beams if 12.9 <= t < 15.0)), 0.0, 0.0)
        tp0 = next((t for t, b in ev if b.startswith("ジャミングパルス ") and "封印）" in b), None)
        add("パルス: %.0f 秒の後は封印が切れている（旗 0）" % d["pulse_sec"], float(marks[7]["e1"] & 4), 0.0 if (tp0 is not None and marks[7]["t"] - tp0 >= d["pulse_sec"]) else 4.0, 0.0)
        add("パルス: 明けた後は E1 のビームが出る（陽性対照・16 秒台の行）", float(min(1, sum(1 for t in beams if 15.9 <= t < 16.6))), 1.0, 0.0)
    if need(10, 11):
        add("ミラージュ: 分身の数（味方 2 機に 1 体ずつ）", float(marks[10]["dec"]), 2.0, 0.0)
        add("ミラージュ: 速さの最大 ÷ 最高速", marks[10]["v"] / max(marks[10]["vmax"], 0.01), d["mirage_k"], 0.02)
        add("ミラージュ: 切れた後の速さの最大 ÷ 最高速（陽性対照 = 同じ道で 1.00）", marks[11]["v"] / max(marks[11]["vmax"], 0.01), 1.0, 0.02)
    if need(13, 14, 15):
        ts = next((t for t, b in ev if b.startswith("リコンスキャン ") and "印）" in b), None)
        add("薄い影: スキャンの 1 秒後（J も Ba も印）", float(marks[13]["mj"] + marks[13]["mb"]), 2.0, 0.0)
        if ts is not None:
            dj = marks[14]["t"] - ts
            add("薄い影: %.1f 秒後の J の印（%.0f × %.1f = %.2f 秒で消える）" % (dj, d["scan_sec"], d["thin_k"], d["scan_sec"] * d["thin_k"]), float(marks[14]["mj"]), 0.0 if dj >= d["scan_sec"] * d["thin_k"] else 1.0, 0.0)
            add("薄い影: 同じ時刻の Ba の印（%.0f 秒 = 残っている）" % d["scan_sec"], float(marks[14]["mb"]), 1.0 if dj < d["scan_sec"] else 0.0, 0.0)
            add("スキャン: %.1f 秒後の Ba の印（消えている）" % (marks[15]["t"] - ts), float(marks[15]["mb"]), 0.0 if marks[15]["t"] - ts >= d["scan_sec"] else 1.0, 0.0)
        scan = next((b for t, b in ev if b.startswith("リコンスキャン ") and "印）" in b), "")
        ms = re.search(r"敵 (\d+) 機", scan)
        add("スキャン: 分身は映らない（印の付いた敵 = 本物の 2 機。分身 2 体が出ている間）", float(ms.group(1)) if ms else None, 2.0, 0.0)
    reps = getattr(parse, "reps", [])
    add("分身の欄の比べ: 比べた分身の数（Q の 2 体 + ミラージュの 2 体）", float(len(reps)), d["clones"] * 2, 0.0)
    add("分身の欄の比べ: 名札の欄の違い（全部の分身の合計 = 監査 波 4 B-1）", float(sum(r["did"] for r in reps)) if reps else None, 0.0, 0.0)
    mir = [r for r in reps if r["ko"] > 1.001]
    add("ミラージュの分身の速さの倍率 = 本物（監査 波 4 B-1 (f)・本物 × %.2f の分身）" % d["mirage_k"], (sum(r["kd"] for r in mir) / len(mir)) if mir else None, d["mirage_k"], 0.005)
    add("ミラージュの本物の速さの倍率が立っている分身の数（= 上の行の証人）", float(len(mir)), 2.0, 0.0)
    return R


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    marks, ev = parse(sys.argv[1])
    print("[SKILL-CHECK14] %s ｜ 台本の印 %d・出来事 %d" % (sys.argv[1], len(marks), len(ev)))
    if "--neg" in sys.argv:
        bad = 0
        base_ng = len([r for r in rows(marks, ev, D) if not r[0]])
        for k in D:
            d2 = dict(D)
            d2[k] = D[k] * 1.4 + 0.3
            ng = len([r for r in rows(marks, ev, d2) if not r[0]])
            hit = ng > base_ng
            bad += 0 if hit else 1
            print("  %s 設計の数 %s を %.2f → %.2f に動かす → ❌ の行 %d（元 %d）" % ("✅" if hit else "🔴", k, D[k], d2[k], ng, base_ng))
        print("[SKILL-CHECK14] 陰性対照 %s %d / %d を名指しした" % ("✅" if bad == 0 else "🔴", len(D) - bad, len(D)))
        return 0 if bad == 0 else 1
    R = rows(marks, ev, D)
    for ok, name, got, want in R:
        print("  %s %s ｜ 実測 %s ｜ 設計 %s" % ("✅" if ok else "❌", name, got, want))
    ng = sum(1 for r in R if not r[0])
    print("[SKILL-CHECK14] %s %d / %d 行が設計の数の内" % ("✅" if ng == 0 else "❌", len(R) - ng, len(R)))
    return 0 if ng == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
