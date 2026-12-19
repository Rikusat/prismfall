# -*- coding: utf-8 -*-
"""HUD4l 手順 2（重さ）: クライアントのログの [CC-HUD-SEQ-MS]（xgear.CCHudSeq の段ごとの平均・段の頭 3 秒は捨てる）を、xgear.LAClient の値（0 = 直す前 / 1 = 直した後）ごとにまとめる。
  使い方: py -3 -X utf8 seq_ms.py <client.log> [<client.log> ...]
  出す物: 段ごとの行・値ごとの平均（frame_ms・fps・game・render・gpu）・後 − 前・段ごとのばらつき（同じ値の段の最大 − 最小）"""
import re
import statistics as st
import sys

R = re.compile(r"\[CC-HUD-SEQ-MS\] 段 (\d+) 見え (\S+) ｜ フレーム (\d+)・([0-9.]+) 秒 ｜ frame_ms ([0-9.]+)・game_ms ([0-9.]+)・render_ms ([0-9.]+)・gpu_ms ([0-9.]+) ｜ 33 ms 超 (\d+)")
allv = {}
for p in sys.argv[1:]:
    print("==", p)
    for ln in open(p, encoding="utf-8", errors="replace"):
        m = R.search(ln)
        if not m:
            continue
        k, v, n, sec, fm, gm, rm, gp, h = m.groups()
        print("  段 %2s LAClient %s ｜ %5s フレーム %6.1f 秒 ｜ frame %.3f ms（%.1f fps）・game %.3f・render %.3f・gpu %.3f ｜ 33 ms 超 %s" % (k, v, n, float(sec), float(fm), 1000.0 / float(fm), float(gm), float(rm), float(gp), h))
        allv.setdefault(v, []).append((float(fm), float(gm), float(rm), float(gp), int(n)))
print("== まとめ（段の平均を同じ重みで）")
res = {}
for v, rows in sorted(allv.items()):
    f = [r[0] for r in rows]
    g = [r[3] for r in rows]
    res[v] = (st.mean(f), st.mean(g), st.mean(r[1] for r in rows), st.mean(r[2] for r in rows))
    print("  LAClient %s ｜ 段 %d ｜ frame %.3f ms（%.1f fps・段の幅 %.3f〜%.3f）｜ game %.3f・render %.3f・gpu %.3f ms（段の幅 %.3f〜%.3f）"
          % (v, len(rows), res[v][0], 1000.0 / res[v][0], min(f), max(f), res[v][2], res[v][3], res[v][1], min(g), max(g)))
for v in sorted(res):
    if v == "0" or "0" not in res:
        continue
    a, b = res["0"], res[v]
    print("  LAClient %s − 0（前）= frame %+.3f ms（fps %+.1f）・game %+.3f・render %+.3f・gpu %+.3f ms" % (v, b[0] - a[0], 1000.0 / b[0] - 1000.0 / a[0], b[2] - a[2], b[3] - a[3], b[1] - a[1]))
