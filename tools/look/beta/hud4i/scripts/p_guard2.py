# -*- coding: utf-8 -*-
"""HUD4i: 梱包の守りに、測る版と配る版の置き場を足す（Ric 2026-12-18 の依頼の 0）。"""
import io
P = "C:/Users/佐藤　陸/prismfall/prismfall/tools/ue/pkg_guard.py"
s = io.open(P, encoding="utf-8", newline="").read()
crlf = "\r\n" in s
if crlf:
    s = s.replace("\r\n", "\n")
def rep(s, a, b):
    assert s.count(a) == 1, (s.count(a), a[:50])
    return s.replace(a, b)
s = rep(s, '    (r"C:\xgear_tools\pkg1\stage_loose", "p8 の固いリンクの写し（load1\\stage と中身を共有する）"),\n',
        '    (r"C:\xgear_tools\pkg1\stage_loose", "p8 の固いリンクの写し（load1\\stage と中身を共有する）"),\n'
        '    (r"C:\xgear_tools\pkg1\stage", "PKG1 の測る版（梱包 m6・計器つき）= Ric が合格した版・Ric の PC の外へ出さない（HUD4i の依頼の 0）"),\n'
        '    (r"C:\xgear_tools\pkg1\stage_dist", "PKG1 の配る版（d6・測る版と中身を固いリンクで共有する）= Ric が確認部屋で合格した版（HUD4i の依頼の 0）"),\n')
s = rep(s, '        r"C:\xgear_tools\pkg1\stage_loose", "/c/xgear_tools/pkg1/stage_loose/Windows", \'"C:\\xgear_tools\\load1\\stage"\',\n',
        '        r"C:\xgear_tools\pkg1\stage_loose", "/c/xgear_tools/pkg1/stage_loose/Windows", \'"C:\\xgear_tools\\load1\\stage"\',\n'
        '        r"C:\xgear_tools\pkg1\stage", "/c/xgear_tools/pkg1/stage/Windows", r"C:\xgear_tools\pkg1\stage_dist", "C:/xgear_tools/pkg1/STAGE_DIST/", r"C:\xgear_tools\pkg1",\n')
s = rep(s, '    good = [r"C:\xgear_tools\pkg1\stage", r"C:\xgear_tools\pkg1\stage_dist", r"C:\xgear_tools\pkg_ship",',
        '    good = [r"C:\xgear_tools\hud4i\stage", r"C:\xgear_tools\hud4i\stage_dist", r"C:\xgear_tools\pkg1\stage2", r"C:\xgear_tools\pkg1\stage_dist2", r"C:\xgear_tools\pkg_ship",')
if crlf:
    s = s.replace("\n", "\r\n")
io.open(P, "w", encoding="utf-8", newline="").write(s)
print("ok")
