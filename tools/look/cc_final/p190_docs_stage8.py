# -*- coding: utf-8 -*-
"""p190 — docs/89 §10.1（bot）と docs/92（切り替えの表・§6.5）を、段 7・段 8 の既定に合わせる。
   py -3 -X utf8 tools/look/cc_final/p190_docs_stage8.py"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))


def edit(rel, fn):
    p = os.path.join(REPO, rel)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    s = fn(s)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", rel)


def d89(s):
    if "段 7・段 8 で決まった bot の数" in s:
        return s
    a = "| 6 乱数の種と時計 |"
    if s.count(a) != 1:
        raise SystemExit("docs/89 anchor %d" % s.count(a))
    i = s.index(a)
    j = s.index("\n", i) + 1
    add = ("| 8 段 7・段 8 で決まった bot の数（2026-11-22）| 🔴 上の行の数を次のとおり読み替える。"
           "**強さの段の幅** = `xgear.CCBotLevelGapK`（既定 0.33）= 弱い・強いの数は、普通の数 +（上の表の数 − 普通の数）× 0.33 = 反応 0.35 / 0.30 / 0.27 秒・狙いを回す速さ 180 / 200 / 226 °/s・狙いの揺れ 2.2 / 1.8 / 1.5°・偏差の掛かり 0.77 / 0.85 / 0.90（1 段の差で強い側 8 勝 / 10・点差の中央値 74〜82。1.0 = 上の表のまま = 1 段の差で全勝・点差 150〜330）。"
           "**個性の乱数の種** = 試合の種と並びの番号を 32 ビットで混ぜてから種にする（`xgear.CCBotRngMix 1`。前の作り = 足し算の種 = 並びの番号ごとに乱数が等差で並び、チームの間で個性が系統的にずれた = 赤が勝ちやすい束の原因）。"
           "**巡回の向き** = チームの中の並びの偶奇（`xgear.CCBotPatrolDir 1` = どちらのチームも 2 機ずつ。前の作り = 並びの番号の偶奇 = チームごとに全機同じ向き = 最初のコアの取り合いに片方が 8〜9 割 勝った）。"
           "数と束 = `tools/look/cc_final/REPORT_stage7.md` §5・`REPORT_stage8.md` §5 |\n")
    return s[:j] + add + s[j:]


def d92(s):
    if "xgear.CCHudCoreMark" in s:
        return s
    a = "| `xgear.CCPhaseGrade` | 終盤・決着の画の色（§6.5）: **1 = 既定** / 0 = 前の形。`xgear.CCFxLook 2` のときだけ |\n"
    if s.count(a) != 1:
        raise SystemExit("docs/92 anchor %d" % s.count(a))
    s = s.replace(a, a +
                  "| `xgear.CCHudCoreMark` | コアの方向の印（§6.5）: **1 = 既定** / 0 = 前の形。`xgear.CCHudLook 2` のときだけ |\n"
                  "| `xgear.CCHudKillMarkLos`・`xgear.CCVfxKillLos`・`xgear.CCVfxFoeLos` | 見通しの物差しの陰性対照（1 = 既定 / 0 = 見通しを見ない）。出荷の版では変えられない（ECVF_Cheat）|\n")
    b = "- 起伏（G 軸）: **終盤と決着で画の色を区切る**"
    if s.count(b) != 1:
        raise SystemExit("docs/92 anchor2 %d" % s.count(b))
    s = s.replace(b, "- 次の一手（A 軸・段 8）: **コアの方向の印** = コアの外に居る間、コアの位置（画面の外なら左右の端）に小さい菱形と「コア 120 m」。色 = 持ち主の相対色・争奪は琥珀・中立は白。画面の中央（照準）の近くでは上へずらす。**時計** = 補足の字の 2 倍以上（得点 2.7・時計 2.4・補足 1.05 の比）。\n"
                  "- 撃破の印（段 8 の直し）: 位置と見通しは**倒れた瞬間に 1 回**決めて控える（倒れた機体は当たりが切れて位置が動く = 毎フレーム読むと数フレームで板へ戻った）。線は太く・字は 1.9 倍 + 暗い下地。\n" + b)
    return s


edit("docs/89_CC_Game_Design.md", d89)
edit("docs/92_CC_HUD_VFX_Design_Language.md", d92)
