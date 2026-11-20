#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_bot_stats.py — 無人の試合の束の統計（完成フェーズ 段 5・docs/90 K2・K4）。

  入力 = tools/net/xgear_bot_batch.py が書いた jsonl（1 試合 1 行）。
  出す数:
    K2 = 全部の試合が決着（落ちた試合 0）・点差の中央値 ≤ 200
    K4 = 青（A）の勝ち 6〜14（20 試合のとき。n が違えば二項分布の 96% の帯を出す）・動けない時間・コア / サブ / 橋へ行った試合の割合・目的の使い分け
    編成の入れ替え（comp 0 / 1）で、側（A / B）の偏りと役（O の側 / J の側）の偏りを分ける
  使い方:
    py -3 -X utf8 tools/net/xgear_bot_stats.py tools/look/cc_final/s5/<名前>.jsonl [--k4] [--expect-strong B|A]
  終了コード: --k4 のとき、K2・K4 の線を全部通れば 0。
"""
import io
import json
import math
import statistics
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

ROLES = ["アサルト", "ディフェンダー", "サポート", "オペレーター", "ジャマー"]
OBJ = ["コアへ", "守る", "自陣サブ", "敵サブ", "付く", "退く", "橋"]


def binom_band(n, lo_p=0.02, hi_p=0.98):
    """五分（p = 0.5）のとき、勝ち数がこの帯に入る確率が約 96% になる帯"""
    cdf = 0.0
    lo = hi = None
    for k in range(n + 1):
        cdf += math.comb(n, k) * 0.5 ** n
        if lo is None and cdf > lo_p:
            lo = k
        if hi is None and cdf >= hi_p:
            hi = k
    return lo, hi


def main():
    files = [a for a in sys.argv[1:] if not a.startswith("--") and a not in ("A", "B")]
    if not files:
        print(__doc__)
        return 2
    rows = []
    for f in files:
        for l in io.open(f, encoding="utf-8"):
            l = l.strip()
            if l:
                rows.append(json.loads(l))
    fails = [r for r in rows if "fail" in r]
    ok = [r for r in rows if "fail" not in r]
    n = len(ok)
    print("[BOT-STATS] %s ｜ 試合 %d（落ちた %d）" % (", ".join(files), len(rows), len(fails)))
    for r in fails:
        print("   🔴 落ちた: 種 %s 編成 %s ｜ %s" % (r.get("seed_arg"), r.get("comp_arg"), r.get("fail")))
    if n == 0:
        return 1
    wa = sum(1 for r in ok if r.get("winner") == 0)
    wb = sum(1 for r in ok if r.get("winner") == 1)
    dr = n - wa - wb
    lo, hi = binom_band(n)
    diffs = [abs(r["scoreA"] - r["scoreB"]) for r in ok]
    whys = {}
    for r in ok:
        whys[r.get("why", "?")] = whys.get(r.get("why", "?"), 0) + 1
    print("  勝ち: A（青）%d・B（赤）%d・引き分け %d ｜ 五分のときの 96%% の帯 = %d〜%d" % (wa, wb, dr, lo, hi))
    print("  終わり方: %s" % "・".join("%s %d" % (k, v) for k, v in sorted(whys.items(), key=lambda x: -x[1])))
    print("  点: A の中央値 %.0f・B の中央値 %.0f・点差の中央値 %.0f（最大 %.0f）" % (
        statistics.median(r["scoreA"] for r in ok), statistics.median(r["scoreB"] for r in ok), statistics.median(diffs), max(diffs)))
    # 側と役を分ける
    for c in (0, 1):
        sub = [r for r in ok if r.get("comp") == c]
        if sub:
            a = sum(1 for r in sub if r.get("winner") == 0)
            print("  編成 %d（A = %s / B = %s）: %d 試合・A の勝ち %d・B の勝ち %d" % (
                c, "A·D·S·O" if c == 0 else "A·D·S·J", "A·D·S·J" if c == 0 else "A·D·S·O", len(sub), a, sum(1 for r in sub if r.get("winner") == 1)))
    o_side = sum(1 for r in ok if (r.get("comp") == 0 and r.get("winner") == 0) or (r.get("comp") == 1 and r.get("winner") == 1))
    j_side = sum(1 for r in ok if (r.get("comp") == 0 and r.get("winner") == 1) or (r.get("comp") == 1 and r.get("winner") == 0))
    print("  役の偏り: オペレーターの居る側の勝ち %d・ジャマーの居る側の勝ち %d ｜ 側の偏り: A %d・B %d" % (o_side, j_side, wa, wb))
    # 役ごとの平均
    per = {}
    for r in ok:
        for b in r.get("bots", []):
            per.setdefault(b["role"], []).append(b)
    print("  役ごとの 1 試合の平均: 撃破 / アシスト / 被撃破 / 与ダメ / 回復 / 制圧の秒")
    for role in sorted(per):
        L = per[role]
        m = lambda k: statistics.mean(b.get(k, 0) for b in L)   # noqa: E731
        print("    %-7s %5.1f / %5.1f / %5.1f / %6.0f / %5.0f / %4.0f（%d 機）" % (ROLES[role], m("k"), m("a"), m("d"), m("dmg"), m("heal"), m("cap"), len(L)))
    shots = sum(r.get("shots", 0) for r in ok)
    hits = sum(r.get("hits", 0) for r in ok)
    kills = [r.get("killsA", 0) + r.get("killsB", 0) for r in ok]
    print("  弾: 撃った %d・当たった %d（%.0f%%）｜ 1 試合の撃破 中央値 %.0f（最小 %d・最大 %d）" % (shots, hits, 100.0 * hits / max(shots, 1), statistics.median(kills), min(kills), max(kills)))
    # 動けない時間・行った所・目的
    idle = [b.get("idle", 0.0) for r in ok for b in r.get("bots", [])]
    alive = [b.get("alive", 1.0) for r in ok for b in r.get("bots", [])]
    stuck = sum(b.get("stuck", 0) for r in ok for b in r.get("bots", []))
    nopath = sum(b.get("nopath", 0) for r in ok for b in r.get("bots", []))
    idle_pct = [100.0 * i / max(al, 1.0) for i, al in zip(idle, alive)]
    blocked = [b.get("blocked", 0.0) for r in ok for b in r.get("bots", [])]
    print("  動けない: 1 機の最大 %.1f 秒（生きていた秒の %.1f%%）・中央値 %.1f 秒 ｜ 後退して取り直した回数 %d・道が無かった回数 %d ｜ 別に数えた足止め（15 m の内に壁）: 最大 %.1f 秒・中央値 %.1f 秒" % (
        max(idle), max(idle_pct), statistics.median(idle), stuck, nopath, max(blocked), statistics.median(blocked)))
    # スキルの使用（役ごと = Q・E・F・飛行）: 15 個のどれも 1 試合に 1 回以上か（K3 の下見）
    use = {}
    zero_matches = 0
    for r in ok:
        per_match = {}
        for b in r.get("bots", []):
            for k in ("useq", "usee", "usef"):
                per_match[(b["role"], k)] = per_match.get((b["role"], k), 0) + int(b.get(k, 0))
                use[(b["role"], k)] = use.get((b["role"], k), 0) + int(b.get(k, 0))
            use[(b["role"], "fly")] = use.get((b["role"], "fly"), 0) + int(b.get("fly", 0))
        if any(v == 0 for v in per_match.values()):
            zero_matches += 1
    if use:
        print("  スキルの使用（1 試合の平均・役ごと Q / E / F）: %s ｜ 飛行 %.1f 回 ｜ 15 個のどれかが 0 回だった試合 %d / %d" % (
            "・".join("%s %.0f / %.0f / %.0f" % (ROLES[ro], use.get((ro, "useq"), 0) / float(n), use.get((ro, "usee"), 0) / float(n), use.get((ro, "usef"), 0) / float(n)) for ro in range(5)),
            use.get((3, "fly"), 0) / float(n), zero_matches, n))
    vis = [0, 0, 0, 0]
    for r in ok:
        m = 0
        for b in r.get("bots", []):
            m |= int(b.get("visit", 0))
        for i in range(4):
            vis[i] += 1 if (m & (1 << i)) else 0
    print("  行った所（試合の数）: コアの内部 %d / %d・自陣のサブ %d・敵のサブ %d・橋の上 %d" % (vis[0], n, vis[1], vis[2], vis[3]))
    tot = [0.0] * 7
    for r in ok:
        for b in r.get("bots", []):
            for i, v in enumerate(b.get("obj", [])[:7]):
                tot[i] += v
    s = sum(tot) or 1.0
    print("  目的の秒の割合: %s" % "・".join("%s %.0f%%" % (OBJ[i], 100.0 * tot[i] / s) for i in range(7)))
    # 目的を使い分ける = 7 つのそれぞれが「その試合で、全機の合計 5 秒以上 使われた」試合の数（秒の割合では測らない: 自陣のサブは 1 試合に 1 回・約 20 秒で済む仕事 = 割合は 1%）
    obj_m = [0] * 7
    for r in ok:
        per = [0.0] * 7
        for b in r.get("bots", []):
            for i, v in enumerate(b.get("obj", [])[:7]):
                per[i] += v
        for i in range(7):
            obj_m[i] += 1 if per[i] >= 5.0 else 0
    print("  目的が使われた試合（全機の合計 5 秒以上）: %s" % "・".join("%s %d" % (OBJ[i], obj_m[i]) for i in range(7)))
    walls = [r.get("wall_sec", 0) for r in rows]
    print("  回した時間: 1 試合の中央値 %.0f 秒（合計 %.1f 分）" % (statistics.median(walls), sum(walls) / 60.0))
    rc = 0
    if "--k4" in sys.argv:
        chk = [
            (len(fails) == 0, "K1・K2 落ちた試合 0", "%d" % len(fails)),
            (dr <= max(1, n // 10), "K2 決着（引き分けは 1 割まで）", "引き分け %d" % dr),
            (statistics.median(diffs) <= 200, "K2 点差の中央値 ≤ 200", "%.0f" % statistics.median(diffs)),
            (lo <= wa <= hi, "K4 青の勝ちが五分の帯（%d〜%d）の内" % (lo, hi), "%d" % wa),
            (max(idle_pct) <= 5.0, "K4 動けない時間（1 機の最大）が生きていた秒の 5% 以下", "%.1f%%" % max(idle_pct)),
            (vis[0] == n and vis[1] >= n * 0.9 and vis[3] >= n * 0.5, "K4 コア（全試合）・自陣のサブ（9 割）・橋（半分以上）へ行く", "%d / %d / %d" % (vis[0], vis[1], vis[3])),
            (all(m * 2 >= n for m in obj_m), "K4 目的を使い分ける（7 つとも、半分以上の試合で使われる）", "・".join("%d" % m for m in obj_m)),
            (vis[2] >= max(1, n // 4), "K4 敵のサブへ着く（4 分の 1 以上の試合）", "%d / %d" % (vis[2], n)),
        ]
        for okk, name, got in chk:
            print("  %s %s ｜ %s" % ("✅" if okk else "❌", name, got))
        rc = 0 if all(c[0] for c in chk) else 1
        print("[BOT-STATS] %s K2・K4 の線 %d / %d" % ("✅" if rc == 0 else "❌", sum(1 for c in chk if c[0]), len(chk)))
    if "--expect-strong" in sys.argv:
        side = sys.argv[sys.argv.index("--expect-strong") + 1]
        w = wb if side == "B" else wa
        okk = w >= math.ceil(n * 0.8)
        print("  %s 陰性対照（強い側 = %s が 8 割以上勝つ）｜ %d / %d" % ("✅" if okk else "❌", side, w, n))
        rc = rc or (0 if okk else 1)
    return rc


if __name__ == "__main__":
    sys.exit(main())
