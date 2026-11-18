# -*- coding: utf-8 -*-
"""C-4H 段 7: 凍結の道具（xgear_cc_freeze.py）の既定の状態をサブ拠点の結晶の樹の版へ。
  ① CMD_A のレリック = 2（止めた姿）→ 新しい既定 = 0（置かない）+ 樹 = −1（既定の段）+ 中州の状態の色の見本 = 0（中立）+ 体へ配る = 1（既定）
     （🔴 前の状態が残ると次の框が汚れる = CMD_A は既定へ戻す一覧 = 新しい cvar も全部書く）
  ② --relic N / --subtree N = 戻しの検査の口（前の見え = --subtree 0 --relic 2 で撮ると、2026-11-18 に登録した基準〔build 49 = 樹なし・レリック 2〕と画素が一致するはず）。
  ③ ① 設定値（XGearTuning.h の LB の定数）は cvar を読まない = この直しで ① は変わらない。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
p = os.path.join(REPO, "tools", "xgear_cc_freeze.py")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")


def rep(old, new):
    global s
    c = s.count(old)
    if c != 1:
        raise SystemExit("PATCH FAIL expected 1 found %d :: %r" % (c, old[:90]))
    s = s.replace(old, new)


rep('         "|xgear.CCBridge -1|xgear.CCPlaceholder 1|xgear.CCRelic 2"\n',
    '         "|xgear.CCBridge -1|xgear.CCPlaceholder 1|xgear.CCRelic 0"\n'
    '         # 🔴 C-4H 段 7（Ric 2026-11-18 = サブ拠点は結晶）: レリックの既定 = 0（置かない）・結晶の樹 = −1（既定の段）・中州の状態の色の見本 = 0（中立）・体へ配る = 1（既定）\n'
    '         "|xgear.CCSubTree -1|xgear.CCIsleState 0|xgear.CCIsleBody 1"\n')
rep('def capture_cmd(kitasset=None, hullk=None):\n',
    'def capture_cmd(kitasset=None, hullk=None, relic=None, subtree=None):\n')
rep('        cmd_a = c2\n    extra = (',
    '        cmd_a = c2\n'
    '    # 🔴 C-4H 段 7: --relic / --subtree = 戻しの検査の口（前の見え = --subtree 0 --relic 2 = 2026-11-18 に登録した基準〔build 49〕と同じ状態）\n'
    '    if relic is not None:\n'
    '        c2 = cmd_a.replace("xgear.CCRelic 0", "xgear.CCRelic %d" % relic)\n'
    '        assert relic == 0 or c2 != cmd_a\n'
    '        cmd_a = c2\n'
    '    if subtree is not None:\n'
    '        c2 = cmd_a.replace("xgear.CCSubTree -1", "xgear.CCSubTree %d" % subtree)\n'
    '        assert subtree == -1 or c2 != cmd_a\n'
    '        cmd_a = c2\n'
    '    extra = (')
rep('    ap.add_argument("--hullk", type=float, default=None,',
    '    ap.add_argument("--relic", type=int, default=None, help="--capture: xgear.CCRelic（C-4H 段 7・既定 0 = 置かない / 2 = 止めた姿 = 前の見え）")\n'
    '    ap.add_argument("--subtree", type=int, default=None, help="--capture: xgear.CCSubTree（C-4H 段 7・既定 −1 = 既定の段 / 0 = 樹なし = 前の見え）")\n'
    '    ap.add_argument("--hullk", type=float, default=None,')
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8"))
print("ok p88")
