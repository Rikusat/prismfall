#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_rule_check.py — 規則の台本（xgear.CCRuleTest 1）の [CC-RULE] の行を、設計の数（docs/89 §1.1・§2）から計算した時刻・得点と比べる。

  回し方（描かないサーバーだけ・盤面 B）:
    MSYS_NO_PATHCONV=1 py -3 -X utf8 tools/net/xgear_net_run.py --map /Game/XGear/Maps/XGear_CCK_HaloB --sec 100 --server-only \
        --server-exec "xgear.CCMatch 1, xgear.CCRuleTest 1" --out C:/xgear_tools/rule_1x
    py -3 -X utf8 tools/net/xgear_rule_check.py C:/xgear_tools/rule_1x/server.log [--tol 0.15]

  台本（試合の時計の秒）: 3 = A の 1 機をコアへ / 20 = B の 1 機をコアへ / 26 = A の機体を倒す / 40 = B の 2 機目をサブ拠点 0 へ / 60 = B の機体を倒し A の 3 機をコアへ / 80 = 終わり。
  設計の数: コア = 中立化 4 秒 + 制圧 6 秒（2 機 ×1.25・3 機以上 ×1.5）・サブ拠点 = 中立化 3 + 制圧 5・得点 = 1 P/s + 持っているサブ拠点 1 つごとに +1・復帰 8 秒。
"""
import io
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

NEUT, CAP, SUBCAP, RESP = 4.0, 6.0, 5.0, 8.0
EXPECT = [
    # (名前, 行の正規表現, 設計の時刻)
    ("A が中立のコアを制圧（3 + 6）", r"コア: 制圧 = チーム A の物", 3.0 + CAP),
    ("争奪（B が入った）", r"コア: 争奪（", 20.0),
    ("A の機体の撃破", r"撃破 \S+（チーム A）", 26.0),
    ("争奪が解けた", r"コア: 争奪が解けた", 26.0),
    ("B が中立化（26 + 4）", r"コア: 中立化（チーム B", 26.0 + NEUT),
    ("A の機体の復帰（26 + 8）", r"復帰 \S+（チーム A）", 26.0 + RESP),
    ("B がコアを制圧（26 + 4 + 6）", r"コア: 制圧 = チーム B の物", 26.0 + NEUT + CAP),
    ("B がサブ拠点 0 を制圧（40 + 5）", r"サブ拠点 0: 制圧 = チーム B", 40.0 + SUBCAP),
    ("B の機体の撃破", r"撃破 \S+（チーム B）", 60.0),
    ("A が 3 機で中立化（60 + 4 ÷ 1.5）", r"コア: 中立化（チーム A", 60.0 + NEUT / 1.5),
    ("A が 3 機で制圧（60 + 4 ÷ 1.5 + 6 ÷ 1.5）", r"コア: 制圧 = チーム A の物", 60.0 + NEUT / 1.5 + CAP / 1.5),
]
# 得点（台本の印の行に出る値）: 20 秒 = A が 9〜20 を 1 P/s = 11 / 60 秒 = B が 36〜40 を 1 P/s + 40〜45 を 1 P/s + 45〜60 を 2 P/s = 39 / 80 秒 = A が 66.67〜80 = 13.33 を足して 24.33
SCORES = [(1, 20.0, 11.0, 0.0), (4, 60.0, 11.0, 39.0), (5, 80.0, 11.0 + (80.0 - (60.0 + NEUT / 1.5 + CAP / 1.5)), 39.0)]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    tol = float(sys.argv[sys.argv.index("--tol") + 1]) if "--tol" in sys.argv else 0.15
    lines = []
    for l in io.open(args[0], encoding="utf-8", errors="replace"):
        m = re.search(r"\[CC-RULE\] t=(-?[\d.]+) (.*)$", l)
        if m:
            lines.append((float(m.group(1)), m.group(2).strip()))
    ok = True
    print("[RULE-CHECK] %s ｜ [CC-RULE] の行 %d ｜ 許す幅 時刻 ±%.2f 秒・得点 ±0.3" % (args[0], len(lines), tol))
    used = set()
    for name, pat, t in EXPECT:
        hit = [(i, x) for i, x in enumerate(lines) if i not in used and re.search(pat, x[1]) and abs(x[0] - t) <= 3.0]
        if not hit:
            print("  🔴 未測定 %-34s 設計 %6.2f 秒 ｜ 行が無い" % (name, t))
            ok = False
            continue
        i, (tt, _txt) = min(hit, key=lambda h: abs(h[1][0] - t))
        used.add(i)
        good = abs(tt - t) <= tol
        ok = ok and good
        print("  %s %-34s 設計 %6.2f ｜ 実測 %6.2f（差 %+.2f）" % ("✅" if good else "🔴", name, t, tt, tt - t))
    for step, t, ea, eb in SCORES:
        m = next((re.search(r"得点 A ([\d.]+)・B ([\d.]+)", x[1]) for x in lines if re.search(r"台本 %d:" % step, x[1])), None)
        if not m:
            print("  🔴 未測定 得点（台本 %d・%.0f 秒）｜ 行が無い" % (step, t))
            ok = False
            continue
        a, b = float(m.group(1)), float(m.group(2))
        good = abs(a - ea) <= 0.3 and abs(b - eb) <= 0.3
        ok = ok and good
        print("  %s 得点（%.0f 秒）                        設計 A %6.2f・B %6.2f ｜ 実測 A %6.2f・B %6.2f" % ("✅" if good else "🔴", t, ea, eb, a, b))
    print("[RULE-CHECK] %s" % ("✅ 全部の行が設計の数の内" if ok else "🔴 外れた行・無い行が在る"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
