# -*- coding: utf-8 -*-
# tune8 3 回目: 報告の R5（W + Space の秒）に比べる数を足す・決めることの並びを直す・RUNBOOK に W の加速の口。
#   測った（アサルト・W + Space の助走・25.3 m/s に着く秒）: 2 回目の組 4（Ric が試した形）1.36 秒 / 3 回目の組 7 = 2.61 秒 / 組 7 + xgear.CCProtoAccK 0.25 = 5.01 秒
#   使い方: py -3 -X utf8 d11_report_r5.py <W だけ・既定で 18.75 m/s に着く秒> <W だけ・AccK 0.25 で着く秒> <ランの札>
import io
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
W1, WK, RUN = sys.argv[1], sys.argv[2], sys.argv[3]


def rd(rel):
    s = io.open(os.path.join(ROOT, rel), encoding="utf-8", newline="").read()
    return s.replace("\r\n", "\n"), "\r\n" in s


def wr(rel, s, crlf):
    io.open(os.path.join(ROOT, rel), "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if crlf else s)


rel = "tools/look/beta/tune8/REPORT_tune8.md"
s, c = rd(rel)
ls = s.split("\n")


def one(prefix):
    hit = [i for i, l in enumerate(ls) if l.startswith(prefix)]
    assert len(hit) == 1, (prefix, hit)
    return hit[0]


i5, i7, i6 = one("| R5 |"), one("| R7 |"), one("| R6 |")
assert i5 < i7 < i6 and i6 == i7 + 1 and i7 == i5 + 1, (i5, i7, i6)
r5 = ("| R5 | 🔴 **W + Space を同時に押した時の加速**: 25.3 m/s に着くまで = Ric が試した形（2 回目の組 4・上限なしの跳ね返り）**1.36 秒** → 今回の既定（組 7）**2.61 秒**（アサルト・測った）。"
      "「約 2 秒 → 約 5 秒」は Space だけを押した時の数（2 回目の報告の「約 2 秒」も Space だけの測り）。W を押している間は W の加速（今の操作と同じ 15 m/s²）が通常の最高速まで効くため"
      " | そのまま試し、まだ強ければ `xgear.CCProtoAccK 0.25` | `xgear.CCProtoAccK 0.25` = W + Space でも **5.01 秒**（測った）。🔴 副作用 = W だけの加速も 1/4 になる（W だけで通常の最高速 18.75 m/s まで " + WK + " 秒・既定は " + W1 + " 秒 = 測った）。Space の間だけ W の加速を弱める口は無い = 要れば次の回で足す |")
r6, r7 = ls[i6], ls[i7]
ls[i5], ls[i7], ls[i6] = r5, r6, r7   # 並び = R5・R6・R7
s = "\n".join(ls)
a = "- 🔴 **W + Space を同時に押した時 = 上限に着くまで 2.61 秒（アサルト）・2.56 秒（ジャマー）**"
assert s.count(a) == 1
i = s.index(a)
j = s.index("\n", i)
s = (s[:j] + "\n- 比べる数（アサルト・同じ W + Space の助走・`edges_fast.txt`）: **2 回目の組 4 + 戻る速さの上限なし（Ric が試した形）= 18.75 m/s に 1.05 秒・25.3 に 1.36 秒・28.1 に 2.09 秒** ／ **3 回目の組 7 = 18.75 に 1.05 秒・25.3 に 2.61 秒** ／ 組 7 + `xgear.CCProtoAccK 0.25` = 18.75 に 2.62 秒・25.3 に 5.01 秒（ラン `proto_h_ef4_r0`・`proto_g_ef_r0`・`proto_h_efk_r0`・ビルド t8_r6）。= W + Space では、最初の 1 秒（W の最高速まで）は前と同じで、そこから先が 0.3 秒 → 1.6 秒に伸びた。"
     + "\n- W だけ（止まった所から・平らな直線の上の踏み車・`wonly.txt`・ラン `proto_" + RUN + "`）: 通常の最高速 18.75 m/s に着くまで = 既定 " + W1 + " 秒 ／ `xgear.CCProtoAccK 0.25` " + WK + " 秒。"
     + s[j:])
a = "🔴 W + Space を同時に押すと上限まで約 2.6 秒（「約 5 秒」は Space だけの時 = R5）。"
assert s.count(a) == 1
s = s.replace(a, "🔴 W + Space を同時に押すと上限まで約 2.6 秒（Ric が試した形では 1.4 秒だった・「約 5 秒」は Space だけの時 = R5）。")
a = "- W + Space を同時に押した時の 5 ロールの表（アサルトとジャマーの 2 つだけ）。W + Space でも 5 秒にする口。"
assert s.count(a) == 1
s = s.replace(a, "- W + Space を同時に押した時の 5 ロールの表（アサルトとジャマーの 2 つだけ）。Space の間だけ W の加速を弱める口（今は `xgear.CCProtoAccK` = W だけの時も変わる）。")
a = "| `xgear.CCProtoBaseAcc` | 一定の押す力 = 役の加速 × これ | 0.16 |"
assert s.count(a) == 1
s = s.replace(a, a + "\n| `xgear.CCProtoAccK` | W の加速 = 役の加速 × これ（W だけの時も変わる・0.25 = W + Space で上限まで 5.0 秒・W だけで 18.75 m/s まで " + WK + " 秒）| 1.0 |")
wr(rel, s, c)

rel = "RUNBOOK_Ric.md"
s, c = rd(rel)
a = "上限に着くまでが長すぎる / 短すぎる時 = `xgear.CCProtoBaseAcc`（Space の一定の押す力 = 役の加速 × これ・既定 0.16）。"
assert s.count(a) == 1
s = s.replace(a, a + "🔴 W + Space を同時に押すとまだ強い時 = `xgear.CCProtoAccK 0.25`（W の加速 = 役の加速 × これ・既定 1.0・0.25 で W + Space でも上限まで 5.0 秒・W だけの加速も 1/4 になる = W だけで通常の最高速まで " + WK + " 秒〔既定 " + W1 + " 秒〕）。")
wr(rel, s, c)
print("d11 ok")
