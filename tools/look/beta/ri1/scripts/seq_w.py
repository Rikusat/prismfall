# -*- coding: utf-8 -*-
"""RI1 段 1（重さ）: ログの [CC-HUD-SEQ-MS]（xgear.CCHudSeq の段ごとの平均・段の頭 3 秒は捨ててある）を読み、B の段（口の値が 0 でない段）ごとに、両隣の A の段（口の値 0）の平均との差を出す（UE なし）。
  端の B の段（隣の A が 1 つだけ）は、その 1 つと比べて印を付ける。
使い方: py -3 -X utf8 seq_w.py <ue.log> [<ue.log> …]   （2 本目 = 順を逆にしたラン）"""
import io
import re
import statistics as st
import sys

PAT = re.compile(r"\[CC-HUD-SEQ-MS\] 段 (\d+) 見え (\S+) ｜ フレーム (\d+)・([\d.]+) 秒 ｜ frame_ms ([\d.]+)・game_ms ([\d.]+)・render_ms ([\d.]+)・gpu_ms ([\d.]+)")
allrows = {}
for p in sys.argv[1:]:
    rows = []
    for ln in io.open(p, encoding="utf-8", errors="replace"):
        m = PAT.search(ln)
        if m:
            rows.append((int(m.group(1)), m.group(2), int(m.group(3)), float(m.group(5)), float(m.group(6)), float(m.group(7)), float(m.group(8))))
    print("== %s ｜ 段 %d" % (p[-40:], len(rows)))
    for r in rows:
        print("  段 %2d 口 %-8s フレーム %5d ｜ frame %.3f・game %.3f・render %.3f・gpu %.3f ms" % r)

    def is_a(v):
        return v.split("|")[0] in ("0", "0.0")

    for i, r in enumerate(rows):
        if is_a(r[1]):
            continue
        nb = [rows[j] for j in (i - 1, i + 1) if 0 <= j < len(rows) and is_a(rows[j][1])]
        if not nb:
            continue
        d = [r[k] - st.mean(x[k] for x in nb) for k in (3, 4, 5, 6)]
        mark = "" if len(nb) == 2 else "（隣の A が 1 つ）"
        print("  B 口 %-8s − 隣の A の平均: frame %+.3f・game %+.3f・render %+.3f・gpu %+.3f ms%s" % (r[1], d[0], d[1], d[2], d[3], mark))
        allrows.setdefault(r[1], []).append(d)
    a = [r for r in rows if is_a(r[1])]
    if len(a) >= 2:
        print("  A の段どうしのばらつき（最大 − 最小）: frame %.3f・game %.3f・render %.3f・gpu %.3f ms" % tuple(max(x[k] for x in a) - min(x[k] for x in a) for k in (3, 4, 5, 6)))
print("== まとめ（B − 隣の A・全部のランの平均と幅）")
for v, ds in sorted(allrows.items()):
    print("  口 %-8s n=%d ｜ frame %+.3f（%+.3f〜%+.3f）・game %+.3f・render %+.3f・gpu %+.3f（%+.3f〜%+.3f）ms" % (
        v, len(ds), st.mean(d[0] for d in ds), min(d[0] for d in ds), max(d[0] for d in ds), st.mean(d[1] for d in ds), st.mean(d[2] for d in ds),
        st.mean(d[3] for d in ds), min(d[3] for d in ds), max(d[3] for d in ds)))
