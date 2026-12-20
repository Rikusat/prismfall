# -*- coding: utf-8 -*-
"""RI1 段 1c: 重さの測り直しのまとめ（UE なし・ログを読むだけ）。
  見つけた事（2026-12-21）: 実時間の測り（40 秒 × 9 段）の「最後の B」は実秒 280〜320 = 試合の 280 秒の橋の床の印と 300 秒の終盤の始まりに重なっていた
    = 段 1・1b・1c の「粒込み」の平均は、どれもこの段を含んで大きく出ていた。止めた姿（20 秒 × 13 段 = 260 秒まで）は重なっていない。
  決まり: B の段を使うのは、B と両隣の A（切）の 3 つとも、終盤の最初の知らせ（[CC-EVENT] t=280 か 相 = 終盤）より前に終わっている時だけ。隣の A が 1 つしか無い B は使わない。
  段 1c の測り直し（wl4・wl5）= 試合 900 秒・終盤 880 秒・28.5 秒（場 3 回ぶん）× 15 段・先頭の 1 段は捨て・最後の切の段も記録に残す・順を逆にした 2 本。
使い方: py -3 -X utf8 weight_clean.py   （表を出す → data/weight_s1c_clean.txt）"""
import io
import re
import statistics as st
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
PAT = re.compile(r"^\[[0-9.]+-(\d+)\.(\d+)\.(\d+):(\d+)\].*\[CC-HUD-SEQ-MS\] 段 (\d+) 見え (\S+) ｜ フレーム (\d+)・([\d.]+) 秒 ｜ frame_ms ([\d.]+)・game_ms ([\d.]+)・render_ms ([\d.]+)・gpu_ms ([\d.]+)")
EV = re.compile(r"^\[[0-9.]+-(\d+)\.(\d+)\.(\d+):(\d+)\].*(\[CC-EVENT\] t=280|相 = 終盤)")
T = "C:/xgear_tools/"
RUNS = [   # (段, ログ, {口の値: 物})
    ("段 1", "ri1s1/shot_wl3", {"1": "場・粒込み", "2": "弾・粒込み"}), ("段 1", "ri1s1/shot_wl4", {"1": "場・粒込み", "2": "弾・粒込み"}),
    ("段 1", "ri1s1/shot_wp3", {"1|5.0": "場・材だけ 続く間", "1|1.0": "場・材だけ 出", "2|1.4": "弾・材だけ"}), ("段 1", "ri1s1/shot_wp4", {"1|5.0": "場・材だけ 続く間", "1|1.0": "場・材だけ 出", "2|1.4": "弾・材だけ"}),
    ("段 1b", "ri1s1b/shot_wl1", {"1": "場・粒込み", "2": "弾・粒込み"}), ("段 1b", "ri1s1b/shot_wl2", {"1": "場・粒込み", "2": "弾・粒込み"}),
    ("段 1b", "ri1s1b/shot_wp1", {"1|5.0": "場・材だけ 続く間", "1|1.0": "場・材だけ 出", "2|1.4": "弾・材だけ"}), ("段 1b", "ri1s1b/shot_wp2", {"1|5.0": "場・材だけ 続く間", "1|1.0": "場・材だけ 出", "2|1.4": "弾・材だけ"}),
    ("段 1c のラン", "ri1s1c/shot_wl1", {"1|0": "段 1c 場・粒込み", "1|2": "段 1b 場・粒込み", "2|0": "段 1c 弾・粒込み", "2|2": "段 1b 弾・粒込み"}),
    ("段 1c のラン", "ri1s1c/shot_wl2", {"1|0": "段 1c 場・粒込み", "1|2": "段 1b 場・粒込み", "2|0": "段 1c 弾・粒込み", "2|2": "段 1b 弾・粒込み"}),
    ("段 1c のラン", "ri1s1c/shot_wl3", {"1|0": "段 1c 場・粒込み", "1|2": "段 1c 場・粒なし"}),
    ("段 1c のラン", "ri1s1c/shot_wl4", {"1|0|0": "段 1c 場・粒込み", "1|2|0": "段 1c 場・粒なし", "1|0|2": "段 1b 場・粒込み"}),
    ("段 1c のラン", "ri1s1c/shot_wl5", {"1|0|0": "段 1c 場・粒込み", "1|2|0": "段 1c 場・粒なし", "1|0|2": "段 1b 場・粒込み"}),
    ("段 1c のラン", "ri1s1c/shot_wp1", {"1|5.0|0": "段 1c 場・材だけ 続く間", "1|1.5|0": "段 1c 場・材だけ 出", "1|5.0|2": "段 1b 場・材だけ 続く間", "2|1.4|0": "段 1c 弾・材だけ", "2|1.4|2": "段 1b 弾・材だけ"}),
    ("段 1c のラン", "ri1s1c/shot_wp2", {"1|5.0|0": "段 1c 場・材だけ 続く間", "1|1.5|0": "段 1c 場・材だけ 出", "1|5.0|2": "段 1b 場・材だけ 続く間", "2|1.4|0": "段 1c 弾・材だけ", "2|1.4|2": "段 1b 弾・材だけ"}),
]


def sec(m):
    h, mi, s, ms = (int(x) for x in m.groups()[:4])
    return h * 3600 + mi * 60 + s + ms / 1000.0


def is_a(v):
    return v.split("|")[0] in ("0", "0.0")


clean, every = {}, {}
for stage, run, names in RUNS:
    rows, ev = [], 1e9
    for ln in io.open(T + run + "/ue.log", encoding="utf-8", errors="replace"):
        m = PAT.match(ln)
        if m:
            g = m.groups()
            rows.append((sec(m), int(g[4]), g[5], float(g[8]), float(g[11])))
            continue
        m = EV.match(ln)
        if m and ev == 1e9:
            ev = sec(m)
    print("== %s %s ｜ 段 %d ｜ 終盤の最初の知らせ %s" % (stage, run, len(rows), "無し" if ev == 1e9 else "= 段 %s の途中" % next((r[1] for r in rows if r[0] > ev), "最後の後")))
    for i, r in enumerate(rows):
        if is_a(r[2]):
            continue
        nb = [rows[j] for j in (i - 1, i + 1) if 0 <= j < len(rows) and is_a(rows[j][2])]
        if not nb:
            continue
        d = (r[3] - st.mean(x[3] for x in nb), r[4] - st.mean(x[4] for x in nb))
        dirty = r[0] > ev or any(x[0] > ev for x in nb)
        ok = len(nb) == 2 and not dirty
        k = (stage, names.get(r[2], r[2]))
        every.setdefault(k, []).append(d)
        if ok:
            clean.setdefault(k, []).append(d)
        print("   段 %2d %-22s frame %+.3f・gpu %+.3f ms %s" % (r[1], names.get(r[2], r[2]), d[0], d[1], "" if ok else "← 使わない（" + ("終盤に重なる" if dirty else "") + ("・" if dirty and len(nb) < 2 else "") + ("隣の A が 1 つ" if len(nb) < 2 else "") + "）"))


def f(ds):
    return "n=%d ｜ frame %+.2f（%+.2f〜%+.2f）・gpu %+.2f（%+.2f〜%+.2f）ms" % (len(ds), st.mean(d[0] for d in ds), min(d[0] for d in ds), max(d[0] for d in ds), st.mean(d[1] for d in ds), min(d[1] for d in ds), max(d[1] for d in ds))


print("\n== まとめ（B − 隣の A）")
for k in every:
    print("  %-12s %-22s 汚れを除く: %s" % (k[0], k[1], f(clean[k]) if k in clean else "n=0"))
    print("  %-12s %-22s 全部の段 : %s" % ("", "", f(every[k])))
