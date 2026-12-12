# -*- coding: utf-8 -*-
# tune8 の続き（Ric 2026-12-12 15:07 の追記 5）:「画素の基準: 先に撮る道具を今の口(空の時刻・暗闇・コアの輪・カメラの上げ幅の既定)に合わせて固定し、撮り直す。」
#   tools/xgear_cc_freeze.py の撮る状態 A（CMD_A = 撮る前に既定へ戻す一覧・2026-11-19 のまま）に、その後に足した口を足す:
#   - 空の時刻: xgear.CCSkyT 90（昼）に固定。框のリグは時計を止めない = −1（既定 = 試合の時計に従う）だと框ごとに朝・昼・夕焼けが混ざる。
#     昼を選んだ理由（CC の推し）= 前の基準（2026-11-19）は空の流れ（朝 → 昼 → 夕焼け → 夜）を入れる前 = 昼の見えで撮っていた / 昼は軽い雲の量 0 = 撮るたびに動かない。
#     xgear.CCNight 1・xgear.CCNightT -1・xgear.CCMorning 0（既定）= 時刻の固定を邪魔する口を既定へ。
#   - 暗闇: 終盤の暗闇の口を既定へ（xgear.CCDark 1・CCDarkNow 0・CCDarkLevel 1・CCDarkLamp 1・CCDarkBolt 1・CCDarkRigFast 0）= 昼に固定したので暗くはならない。
#   - コアの輪: 既定へ（xgear.CCCoreRing 1・CCRingRed 0・CCRingSplit 0・CCGlowHold -1）。
#   - カメラの上げ幅の既定: xgear.CCCamViewLow 0（H = 前の視点を切る = 焼いた上げ幅で撮る）。
#   一覧の出どころ = tools/look/beta/board/GATES.md の「框のリグの『A に戻す』に足す口」（tune6）と `xgear.CCMorning 0`（m_cap.sh の AX）。
#   戻し方 = この台本の変更を git revert（道具の一覧だけ・ゲームのコードは変えない）。
import io
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
P = os.path.join(ROOT, "tools", "xgear_cc_freeze.py")
s = io.open(P, encoding="utf-8", newline="").read()
NL = "\r\n" if "\r\n" in s else "\n"
a = '         "|xgear.CCBridgeLook 15|xgear.CCAssaultHullK -1")'
assert s.count(a) == 1, s.count(a)
b = ('         "|xgear.CCBridgeLook 15|xgear.CCAssaultHullK -1"' + NL +
     '         # 🔴 tune8（Ric 2026-12-12 15:07 の追記 5）: 撮る道具を今の口に合わせて固定 = 空の時刻（昼 = 90 秒に固定・框のリグは時計を止めない = −1 だと框ごとに時刻が混ざる・' + NL +
     '         #    前の基準〔2026-11-19〕は空の流れの前 = 昼の見えで撮っていた・昼は雲の量 0）・時刻の固定を邪魔する口・終盤の暗闇・コアの輪・カメラの上げ幅の既定（H = 前の視点を切る）' + NL +
     '         "|xgear.CCSkyT 90|xgear.CCNight 1|xgear.CCNightT -1|xgear.CCMorning 0"' + NL +
     '         "|xgear.CCDark 1|xgear.CCDarkNow 0|xgear.CCDarkLevel 1|xgear.CCDarkLamp 1|xgear.CCDarkBolt 1|xgear.CCDarkRigFast 0"' + NL +
     '         "|xgear.CCCoreRing 1|xgear.CCRingRed 0|xgear.CCRingSplit 0|xgear.CCGlowHold -1|xgear.CCCamViewLow 0")')
s = s.replace(a, b)
io.open(P, "w", encoding="utf-8", newline="").write(s)
print("d15 ok")
