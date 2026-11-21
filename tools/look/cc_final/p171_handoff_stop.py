# -*- coding: utf-8 -*-
"""p171 — HANDOFF の現在地の頭に、段 7 の区切り（2026-11-21 午後）を 1 段足す（詳細は STATE [S7-4]）。
   py -3 -X utf8 tools/look/cc_final/p171_handoff_stop.py"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
P = os.path.join(REPO, "HANDOFF.md")

ADD = """> 🔴 **現在地（2026-11-21 午後 / 完成フェーズ 段 7 の途中で区切った = Ric の指示「Fable 5.2 の新しい会話に替える」）** → **詳細と次の 1 手は `tools/look/c4h/STATE.md` の [S7-4]**
> 済んだ物: 模擬試合の文字の実況（`tools/net/xgear_live.py`・RUNBOOK AH 群）・ロールを 1 つ抜いた総当たり 2 本（`s5/k3_omit`・`s5/k3_bal1`）・K3 の道具 2 つ・分身を本物と同じ刻みで消す・監査 段 7 a（`tools/look/cc_final/net_audit_stage7a.md`）・記録 = `tools/look/cc_final/REPORT_stage7.md`。
> 🔴 当てていない台本: p169（監査 L-2・L-3）・p166（K10 の世界の側の 3 つの手）・p168（docs/92 §6.5）・`tools/ue/24_build_cc_team_rim.py`（未実行・content の工程から外してある）。
> Ric の判定へ回した物: `xgear.CCContestMajorityK` を既定にするか（推し = しない）・候補 bal1 を既定にするか（推し = しない）・撃破の光の筋に見通しの門（推し = 通す）。

"""


def main():
    raw = open(P, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    if "段 7 の途中で区切った" in s:
        print("もう在る")
        return 0
    a = "> 🔴 **現在地（2026-11-21 午前 / 完成フェーズ 段 6 b・6 c"
    if s.count(a) != 1:
        raise SystemExit("🔴 錨が %d 個" % s.count(a))
    s = s.replace(a, ADD + a)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(P, "wb").write(s.encode("utf-8"))
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
