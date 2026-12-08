# -*- coding: utf-8 -*-
"""段 4 の計器: コアの区域の中（中心から区域の半径の内に居る相手へ）の主射撃のダメージ（役ごと・bot 1 機 1 試合）と、重散弾のコアの中の粒。
   py -3 -X utf8 tools/look/beta/tune1/t1c_core.py <束> [<束>]"""
import json, re, sys
sys.stdout.reconfigure(encoding="utf-8")
NUM = re.compile(r"-?\d+(?:\.\d+)?")
R = ["アサルト", "ディフェンダー", "サポート", "オペレーター", "ジャマー"]
for name in sys.argv[1:]:
    rows = [json.loads(l) for l in open("tools/look/cc_final/s5/%s.jsonl" % name, encoding="utf-8") if l.strip()]
    core = [0.0] * 5; allw = [0.0] * 5; nb = [0] * 5; sg = [0.0, 0.0, 0.0]; bt = [0.0] * 6; nl = 0
    for r in rows:
        for b in r["bots"]: nb[int(b["role"])] += 1
        for l in r.get("tune", []):
            if "コアの区域の中の相手への主射撃" in l:
                v = [float(x) for x in NUM.findall(l.split("= ", 1)[1])]
                nl += 1
                for i in range(5): core[i] += v[i]; allw[i] += v[5 + i]
                sg[0] += v[11]; sg[1] += v[12]; sg[2] += v[13]   # v[10] = 「10 m 未満」の 10
        b = r.get("bot_tune", "")
        if b:
            v = [float(x) for x in NUM.findall(b.split(": ", 1)[1])]
            for i in range(min(6, len(v))): bt[i] += v[i]
    print("== %s（%d 試合・計器の行 %d）" % (name, len(rows), nl))
    print("| 役 | 主射撃のダメージ 全部の場所（bot 1 機 1 試合）| うちコアの区域の中の相手へ | 割合 |")
    print("|---|---:|---:|---:|")
    for i in range(5):
        print("| %s | %.0f | %.0f | %.0f%% |" % (R[i], allw[i] / max(1, nb[i]), core[i] / max(1, nb[i]), 100 * core[i] / max(1.0, allw[i])))
    if sg[0] + sg[1] > 0:
        print("重散弾がコアの中の相手に当てた粒: 10 m 未満 %.0f・その先 %.0f（10 m 未満 = %.0f%%）・ダメージ %.0f（ディフェンダー 1 機 1 試合 %.0f）" % (sg[0], sg[1], 100 * sg[0] / (sg[0] + sg[1]), sg[2], sg[2] / max(1, nb[1])))
    print("bot: 輪から出ようとした回り %.0f・パネルへ寄った回り %.0f・落ち始めた %.0f 回・うち輪から出ようとした直後 1.5 秒の内 %.0f 回" % (bt[0], bt[2], bt[4], bt[5]))
