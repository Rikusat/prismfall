# -*- coding: utf-8 -*-
"""p176 — content の工程 24（機体のチームの縁の光の材 M_CC_TeamRim）を、CC の列と内容ハッシュの表へ登録する（p166 と一緒）。
   省略の三条件（docs/52 §3）: 入力 = スクリプト自身のハッシュ・成果物 = Materials/M_CC_TeamRim.uasset を検査・silent skip 禁止は ready の作りのまま。
   py -3 -X utf8 tools/look/cc_final/p176_register_24.py"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))


def edit(rel, pairs):
    p = os.path.join(REPO, rel)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in pairs:
        if s.count(a) != 1:
            raise SystemExit("🔴 %s: 錨が %d 個: %s" % (rel, s.count(a), a[:80]))
        s = s.replace(a, b)
    if crlf:
        s = s.replace("\n", "\r\n")
    return p, s


def main():
    jobs = []
    jobs.append(edit("tools/xgear_ready.py", [
        ('              "23_build_cc_ui.py"]             # 🔴 段 6 b（docs/92 §8）: HUD の UI 用の材（切り子の板）\n',
         '              "23_build_cc_ui.py",             # 🔴 段 6 b（docs/92 §8）: HUD の UI 用の材（切り子の板）\n'
         '              "24_build_cc_team_rim.py"]       # 🔴 段 7（docs/92 §6.5）: 機体のチームの縁の光の材（重ね描き）\n'),
    ]))
    jobs.append(edit("tools/xgear_cache.py", [
        ('    "23_build_cc_ui.py": ["tools/ue/23_build_cc_ui.py"],\n',
         '    "23_build_cc_ui.py": ["tools/ue/23_build_cc_ui.py"],\n'
         '    "24_build_cc_team_rim.py": ["tools/ue/24_build_cc_team_rim.py"],   # 段 7: 機体のチームの縁の光の材\n'),
        ('    "23_build_cc_ui.py": ["UI/M_CC_UI_Plate.uasset"],\n',
         '    "23_build_cc_ui.py": ["UI/M_CC_UI_Plate.uasset"],\n'
         '    "24_build_cc_team_rim.py": ["Materials/M_CC_TeamRim.uasset"],\n'),
    ]))
    for p, s in jobs:
        open(p, "wb").write(s.encode("utf-8"))
        print("ok", os.path.basename(p))
    return 0


if __name__ == "__main__":
    sys.exit(main())
