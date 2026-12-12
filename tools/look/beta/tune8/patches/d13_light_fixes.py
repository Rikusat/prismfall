# -*- coding: utf-8 -*-
# tune8 3 回目: Opus の監査の軽い指摘のうち、文だけで直せる物（1・8）と、§R3-7（メモリの表）の作り直し・GATES の「次から」。C++ は変えない。
#   使い方: py -3 -X utf8 d13_light_fixes.py "<見張りの行>" <メモリの表のファイル>
import io
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
MON = sys.argv[1]
MEM = io.open(sys.argv[2], encoding="utf-8").read().strip()


def rd(rel):
    s = io.open(os.path.join(ROOT, rel), encoding="utf-8", newline="").read()
    return s.replace("\r\n", "\n"), "\r\n" in s


def wr(rel, s, crlf):
    io.open(os.path.join(ROOT, rel), "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if crlf else s)


def rep(s, a, b, cnt=1):
    assert s.count(a) == cnt, (a[:70], s.count(a))
    return s.replace(a, b)


rel = "tools/look/beta/tune8/REPORT_tune8.md"
s, c = rd(rel)
# 軽い 1（と、節の番号の誤り: 区画の証人は R3-6）
s = rep(s, "決まった入力のランで確かめた（R3-5）。bot と網に足した物 0。",
        "決まった入力のランで確かめた（R3-6）。bot の振る舞いと網に足した物 0（XGearCCBots.cpp の記録の関数に、読むだけの行を 1 つ = 監査の軽い 1）。")
# 軽い 8
s = rep(s, "| `xgear.CCProtoBoostFx` | 今のブーストの見え: 1 = Space の間ずっと・2 = 周期の加速の間だけ・0 = 出さない | 1 |",
        "| `xgear.CCProtoBoostFx` | 今のブーストの見え: 1 = Space の間ずっと・2 = 周期の加速の間だけ（組 6〜8 だけ。組 0〜5 で 2 にすると見えが一度も出ない）・0 = 出さない | 1 |")
# §R3-7 の作り直し
h0, h1 = "### R3-7 ", "### R3-8 "
assert s.count(h0) == 1 and s.count(h1) == 1
i, j = s.index(h0), s.index(h1)
assert i < j
body = ("### R3-7 メモリ（UE のジョブ中の最小の空き）\n\n" + MON + "\n\n" + MEM + "\n\n"
        "- ジョブごとの全部の行 = `tools/look/beta/tune8/job_mem_r3.txt`（道具 `scripts/job_mem.py`・種類ごとの表 = `scripts/job_mem_table.py`）。\n\n")
s = s[:i] + body + s[j:]
wr(rel, s, c)

rel = "RUNBOOK_Ric.md"
s, c = rd(rel)
s = rep(s, "= `xgear.CCProtoBoostFx 2`（既定 1 = Space の間ずっと・0 = 出さない）|",
        "= `xgear.CCProtoBoostFx 2`（組 6〜8 だけ・既定 1 = Space の間ずっと・0 = 出さない）|")
wr(rel, s, c)

rel = "tools/look/beta/board/GATES.md"
s, c = rd(rel)
# 前の行の数の訂正（UE が 1 つのジョブの最小は 1,376 MB = 1.4 GB より下だった・UE 2 つの 4 本 = 489〜810 MB）
s = rep(s, "UE を 2 つ起こすゲート（形 A・チームの撃破）は空き 489〜660 MB・コミット 28.4 / 32.7 GB まで行く（UE が 1 つのジョブは 1.4 GB より上）",
        "UE を 2 つ起こすゲート（形 A・チームの撃破）は空き 489〜810 MB・コミット 28.4〜28.7 / 32.7 GB まで行く（4 本とも・UE が 1 つのジョブは最小 1,376 MB = 盤面 B の暗闇固定）")
s = s.rstrip("\n") + """
- 🔴 **2026-12-12 午後（Fable の枠切れ → Opus で続けた）**: 網の監査を Opus の新しい役で取り直した（`tools/look/cc_final/net_audit_tune8_r3_opus.md` = 通す）。🔴 エージェントの役は呼び出しで `model: opus` を明示した（Ric の追記「fable を使わない」・役の決まりのファイルに model の行は無い = 本体を継ぐ形）。
- 🔴 **対照のビルド（1 行を外したビルド）を作る時は、外す差分を patch として先に置く**（監査の軽い 2）= `tools/look/beta/tune8/net_ctl6_zone_removed.patch` の形。ビルドの後に cpp_src を戻すと、外した後の形が git にも作業の場所にも残らない。
- 🔴 **証人のランのログに版の札の行が無い**（監査の軽い 3・docs/56 の類型 D）= 2 本の差が時刻だけだと「同じバイナリを 2 回」の空振りをログで見分けられない。今回はビルドの記録（board/t8_ctl6.txt・t8_r6.txt）で埋めた。次に C++ を触る回で、証人の行にソースのハッシュか版の札を 1 行足す。
- 形 A・チームの撃破のゲートの出力（gate_forma_*.txt・gate_teamkill_*.txt）の頭の UnicodeDecodeError 2 つは前から在る（t7g でも同じ）= 判定はログのファイルから読む = 崩れない（監査の軽い 9）。入口・導線の出力の [EVO-REG] の赤 1 行も前から在る（t6s3 でも同じ・網の外）。
"""
wr(rel, s + "\n", c)
print("d13 ok")
