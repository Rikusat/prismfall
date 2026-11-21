# -*- coding: utf-8 -*-
"""p179 — docs/90 §1 に、段 7 で決まった読みを足す（Ric の判定 docs/78 §5m と、側の偏りの測り方）。
   py -3 -X utf8 tools/look/cc_final/p179_docs90_stage7.py"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
P = os.path.join(REPO, "docs", "90_CC_Completion_Plan.md")

ADD = """- 🔴 **段 7 で決まった読み（2026-11-21・Ric の判定 docs/78 §5m）**:
  - **K2 の「600 P の決着が 1 回以上」は満たさない = bot の限界として名指しして残す**（§5m-2）。600 P は「圧倒したときの早い決着」として残す。完成の報告の「遊んでから決める物」に入れる。片方を動かさない試合（陰性対照）は 600 P で終わる = 規則は生きている。
  - **数の候補（`xgear.CCBalance`）と争奪の候補（`xgear.CCContestMajorityK`）は既定にしない**（§5m-1・3）。口は残す。役ごとの材料（役の仕事の数・壁が止めた弾・ロールごとの区間 `[CC-BOT-SEG]`）を集めて報告に並べる。
  - **側（青 / 赤）の偏りの測り方**: 20 試合 = 10 組（編成 0 / 1）は、編成の効き（オペレーターの居る側）が勝ちを決める = 側の偏りの証拠として弱い。側は **鏡の編成**（`xgear.CCBotComp 2・3` = 両チーム同じロール）と、ロールを 1 つ抜いた総当たり（両向き）で読む。名指しの口 = `xgear.CCSideSwap`（出撃の側を入れ替える = 色に付くか側に付くか）・`xgear.CCBotSlotFlip`（bot の並びの番号を入れ替える = 個性と回す順）。道具 = `tools/net/xgear_bot_heat.py`・`xgear_bot_sidecmp.py`。
  - **同じ種の試合は独立でない**（bot の個性の乱数が同じ）= 種 2 個 × 20 編成は「40 回」と数えない。側や役の線は、種の数も並べて書く。
  - 段 7 の名指し = bot の個性の乱数の種の作り（足し算の種を線形合同法へそのまま入れると、並びの番号ごとに等差で並ぶ = チームの間で個性が系統的にずれる）→ 種と番号を混ぜる（`xgear.CCBotRngMix 1`）。数 = `tools/look/cc_final/REPORT_stage7.md` §5。
"""


def main():
    raw = open(P, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    if "段 7 で決まった読み" in s:
        print("もう在る")
        return 0
    a = "\n## 2. 段の切り方"
    if s.count(a) != 1:
        raise SystemExit("🔴 錨が %d 個" % s.count(a))
    i = s.index(a)
    s = s[:i].rstrip("\n") + "\n" + ADD + s[i:]
    if crlf:
        s = s.replace("\n", "\r\n")
    open(P, "wb").write(s.encode("utf-8"))
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
