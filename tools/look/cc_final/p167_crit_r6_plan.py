# -*- coding: utf-8 -*-
"""p167 — 批評役 6 ラウンド目の計画を、撮る前・役を起こす前に README へ書く（結果を見てから組や線を動かさない）。
   py -3 -X utf8 tools/look/cc_final/p167_crit_r6_plan.py"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
P = os.path.join(REPO, "tools", "look", "cc_final", "crit", "README.md")

ADD = """
## ラウンド 6（段 7・2026-11-21 午後）の計画 = 撮る前・役を起こす前に書いた

- 何を直したか（HUD の外 = ラウンド 5 の残りの ①②③ へ・p166・すべて見えだけ・cvar で戻せる）:
  ① 機体の輪郭をチームの色で光らせる（重ね描きの材 M_CC_TeamRim・自機には付けない）= `xgear.CCTeamRim`
  ② 倒した相手の位置に「撃破」の印（割れて離れる菱形 + 名前・1.8 秒）・出せたフレームは中央下の板を出さない = `xgear.CCHudKillMark`
  ③ 終盤・延長 = 少し暖かく・彩度 ×1.08・周辺減光 +0.15 / 決着 = 彩度 ×0.45・周辺減光 +0.25（1.5 秒で移る）= `xgear.CCPhaseGrade`
- 枚 = ラウンド 3 からの同じ 14 場面の名前（`crit_sets.py` の SCENES）。今 = 新しいランの `d_`（UMG + Niagara + ①②③）/ 前 = ラウンド 5 のランの `d_`（C:/xgear_tools/crit/r5/run1）/ HUD なし = 新しいランの `c_`。
- 組（割り当ては番号から推せないように 3 つとも変える）: c1 = P 前・Q 今 / c2 = P 今・Q HUD なし / c3 = P 今・Q 前。紙 = `critic_brief_v2.md`（8 軸 + 点検 10 個）。記憶の無い新しい役 3 体・画像は並べた 1 枚（P と Q の 2 枚）。
- 線（K10）: 今の 8 軸の中央値 ≥ 7・5 未満なし。上がり幅はラウンド 5 の 6.0〜6.5 から数える（手を変えた = 世界の側）。陰性対照 = HUD なしが今より低いこと・前の版との差が 3 人で同じ向き。
"""


def main():
    raw = open(P, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    if "## ラウンド 6" in s:
        print("もう在る")
        return 0
    s = s.rstrip("\n") + "\n" + ADD
    if crlf:
        s = s.replace("\n", "\r\n")
    open(P, "wb").write(s.encode("utf-8"))
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
