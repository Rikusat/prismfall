# -*- coding: utf-8 -*-
"""PKG1: 監査 pkg1b の直しのうち、C++ でない物（計器の記録を読む道具・docs/86 の文・梱包の台本の既定の出す所）"""
import io


def edit(p, pairs):
    s = io.open(p, encoding="utf-8", newline="").read()
    crlf = "\r\n" in s
    if crlf:
        s = s.replace("\r\n", "\n")
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:50])
        s = s.replace(a, b)
    if crlf:
        s = s.replace("\n", "\r\n")
    io.open(p, "w", encoding="utf-8", newline="").write(s)
    print("ok", p[-40:])


R = "C:/Users/佐藤　陸/prismfall/prismfall/"
edit(R + "tools/net/xgear_pkg_probe.py", [
    ('BAD_WORDS = ("退けた", "口が無い", "無い（口でも命令でもない")', 'BAD_WORDS = ("退けた", "表の外", "口が無い", "無い（口でも命令でもない")')])
edit(R + "docs/86_CC_Network_Design.md", [
    ("見通しの門・規則・配る物を変える口は表に入れない。",
     "監査 破-1 が名指しした 17 個（Cheat の印の付いた見通しの門・規則・配る物の口）は表に入れない。"
     "表に在る規則の口（`xgear.CCMatch`・`CCMatchSec`・`CCRole`・`CCTeamColor` など）は Cheat の印の無い口 = 前から ini でも置ける口で、読むのは権限の側だけ（監査 `net_audit_pkg1b.md` 破 A-2）。"
     "表の Cheat の印の口は 5 個（`xgear.Shell`・`CCShotPair`〔製品の版は 0 と 17 だけ〕・`CCShotList`・`CCShotBobT`・`CCHudMock`）。"
     "🔴 `xgear.CCFxSet 0`（前の VFX の道・印なし）の機体への当たりの効果には、透明の門と見通しの門を足した（破 A-1・`xgear.CCVfxOldHitGate`）。")])
edit("C:/xgear_tools/pkg1/scripts/pkg_ship.sh", [
    (r'STAGE="${2:-C:\\xgear_tools\\pkg1\\stage}"',
     "# 🔴 監査 pkg1b（問い b）: 測る版と配る版を同じ置き場へ出さない = 既定の出す所を旗で分ける（測る版 = stage / 配る版 = stage_dist）\n"
     r"""if [ "${XGEAR_PROBE:-0}" = "1" ]; then DEF='C:\xgear_tools\pkg1\stage'; else DEF='C:\xgear_tools\pkg1\stage_dist'; fi""" + "\n"
     'STAGE="${2:-$DEF}"')])
