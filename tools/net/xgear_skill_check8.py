#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_skill_check8.py — スキルの台本 8（xgear.CCRuleTest 8 = 波 3・オペレーターの スキャン / ドローン / レイ / 過負荷）の [CC-SKILL] の行を、設計の数（docs/89 §4.4）と比べる。
  回し方: SHOTS="2" bash tools/look/cc_final/run_meas.sh s4_script8 82 "xgear.CCMatch 1, xgear.CCRi 0, xgear.CCTune 0, xgear.CC5t 0, xgear.CCRuleTest 8, xgear.CCPreSec 4, xgear.CCEndgameSec 60"
          py -3 -X utf8 tools/net/xgear_skill_check8.py C:/xgear_tools/meas/s4_script8.log [--neg]
   🔴 xgear.CCRi 0, xgear.CCTune 0, xgear.CC5t 0 = この道具の線が書かれた時の技の形（今の既定 = xgear.CCRi 63・xgear.CCTune 255・xgear.CC5t 175 で回すと数が違う）。2026-12-28 に最後のビルド s5c_a2 で空回し = 14 / 14 行（RI1 段 5c C-5）
"""
import io
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

D = {"scan_sec": 5.0, "drone_speed": 24.0, "drone_dmg": 160.0, "ray_windup": 1.5, "ray_dmg": 350.0, "ray_edge": 0.4, "over": 1.4}
DART = 48.0   # オペレーターの主射撃 1 発（docs/89 §3 = 60 → 48・段 5 の統計から。ここは 60 のままだった = RI1 段 5c C-5 で直した）
MARK = re.compile(r"台本 (\d+): (.*?) ｜ 印 (-?\d+)・B0 の HP ([0-9.]+)・B1 の HP ([0-9.]+)・出したドローン (\d+)・落とされた (\d+)・レイ (\d+) 発（当たり (\d+)）・O の奥の手 (\d+)・当たった弾 (\d+)・相 (\d+)")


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
            marks[int(g[0])] = dict(t=t, marks=int(g[2]), b0=float(g[3]), b1=float(g[4]), sent=int(g[5]), down=int(g[6]), rays=int(g[7]), rhit=int(g[8]), ult=int(g[9]), hits=int(g[10]), ph=int(g[11]))
        else:
            ev.append((t, body))
    return marks, ev


def rows(marks, ev, d):
    R = []

    def add(name, got, want, tol):
        ok = got is not None and abs(got - want) <= tol
        R.append((ok, name, "未測定" if got is None else "%.2f" % got, "%.2f ± %.2f" % (want, tol)))

    need = lambda *ks: all(k in marks for k in ks)  # noqa: E731
    if need(1, 2):
        add("スキャン: 押した後の印（r 70 m の内の敵 2 機）", float(marks[1]["marks"]), 2.0, 0.0)
        ts = next((t for t, b in ev if b.startswith("リコンスキャン ") and "印）" in b), None)
        add("スキャン: %.0f 秒の後の印" % d["scan_sec"], float(marks[2]["marks"]), 0.0 if (ts is not None and marks[2]["t"] - ts >= d["scan_sec"]) else 2.0, 0.0)
    else:
        add("スキャンの印", None, 0, 0)
    send = [(t, b) for t, b in ev if b.startswith("追尾ドローン ") and "間隔" in b]
    att = [(t, b) for t, b in ev if b.startswith("追尾ドローンが張り付いた")]
    if send and att:
        gap = float(re.search(r"間隔 ([0-9.]+) m", send[0][1]).group(1))
        add("ドローン: 届くまで（秒 = (間隔 − 3 m) ÷ %.0f m/s）" % d["drone_speed"], att[0][0] - send[0][0], (gap - 3.0) / d["drone_speed"], 0.12)
    else:
        add("ドローンが張り付いた行", None, 0, 0)
    if need(0, 3, 4, 5, 6):
        add("ドローン: 張り付いている間の印", float(marks[3]["marks"]), 1.0, 0.0)
        add("ドローン: 4 秒で与えたダメージ", marks[0]["b0"] - marks[4]["b0"], d["drone_dmg"], 4.0)
        add("ドローン: 2 機目は撃ち落とされた（数）", float(marks[6]["down"]), 1.0, 0.0)
        add("ドローン: 撃ち落とした B0 の HP は変わらない（差）", marks[5]["b0"] - marks[6]["b0"], 0.0, 0.01)
    casts = [t for t, b in ev if b.startswith("サテライトレイ ") and "前触れ" in b]
    lands = [t for t, b in ev if b.startswith("サテライトレイの着弾")]
    add("レイ: 前触れ（秒）", (lands[0] - casts[0]) if (casts and lands) else None, d["ray_windup"], 0.04)
    hits = [re.search(r"中心から ([0-9.]+) m・([0-9.]+)）", b) for t, b in ev if b.startswith("サテライトレイが当たった")]
    hits = [(float(m.group(1)), float(m.group(2))) for m in hits if m]
    if hits:
        err = max(abs(dm - d["ray_dmg"] * (1.0 - (1.0 - d["ray_edge"]) * dist / 7.0)) for dist, dm in hits)
        add("レイ: ダメージの式（中心 %.0f・縁 %.0f%%）からの外れの最大（%d 件）" % (d["ray_dmg"], d["ray_edge"] * 100, len(hits)), err, 0.0, 0.6)
        add("レイ: 中心から 3 m より外に当たった件（陽性対照 = 縁の式が効いている）", float(sum(1 for dist, _ in hits if dist > 3.0) > 0), 1.0, 0.0)
    else:
        add("レイが当たった行", None, 0, 0)
    if need(8, 10, 11):
        add("レイ: 終盤より前は 1 発（台本 8 の印まで）", float(marks[8]["rays"]), 1.0, 0.0)
        add("レイ: 終盤は F を 3 回押して 2 発だけ出る（合計 3）", float(marks[10]["rays"]), 3.0, 0.0)
        add("証人: 台本 10 の相 = 終盤（2）", float(marks[10]["ph"]), 2.0, 0.0)
        nh = marks[11]["hits"] - marks[10]["hits"]
        add("過負荷: 終盤の主射撃 1 発のダメージ（%.0f × %.1f・当たった %d 発）" % (DART, d["over"], nh), (marks[10]["b1"] - marks[11]["b1"]) / nh if nh > 0 else None, DART * d["over"], 0.5)
    return R


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    marks, ev = parse(sys.argv[1])
    print("[SKILL-CHECK8] %s ｜ 台本の印 %d・出来事 %d" % (sys.argv[1], len(marks), len(ev)))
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
        print("[SKILL-CHECK8] 陰性対照 %s %d / %d を名指しした" % ("✅" if bad == 0 else "🔴", len(D) - bad, len(D)))
        return 0 if bad == 0 else 1
    R = rows(marks, ev, D)
    for ok, name, got, want in R:
        print("  %s %s ｜ 実測 %s ｜ 設計 %s" % ("✅" if ok else "❌", name, got, want))
    ng = sum(1 for r in R if not r[0])
    print("[SKILL-CHECK8] %s %d / %d 行が設計の数の内" % ("✅" if ng == 0 else "❌", len(R) - ng, len(R)))
    return 0 if ng == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
