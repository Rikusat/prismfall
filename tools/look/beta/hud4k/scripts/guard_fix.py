# -*- coding: utf-8 -*-
"""HUD4k 手順 1: 消さない置き場の守りの一覧を直す（PKG1 の 2 つを外し、HUD4j の 3 つを足す）。"""
import io

P = "C:/Users/佐藤　陸/prismfall/prismfall/tools/ue/pkg_guard.py"
s = io.open(P, encoding="utf-8", newline="").read()
crlf = "\r\n" in s
if crlf:
    s = s.replace("\r\n", "\n")


def rep(s, a, b):
    assert s.count(a) == 1, (s.count(a), a[:70])
    return s.replace(a, b)


s = rep(s,
        '    (r"C:\\xgear_tools\\pkg1\\stage", "PKG1 の測る版（梱包 m6・計器つき）= Ric が合格した版・Ric の PC の外へ出さない（HUD4i の依頼の 0）"),\n'
        '    (r"C:\\xgear_tools\\pkg1\\stage_dist", "PKG1 の配る版（d6・測る版と中身を固いリンクで共有する）= Ric が確認部屋で合格した版（HUD4i の依頼の 0）"),\n',
        '    # 🔴 HUD4k（Ric 2026-12-19・docs/78 §5z-57）: PKG1 の stage と stage_dist は Ric の許しで消した = 守りから外した。代わりに、今の基準の梱包（HUD4j）を足した\n'
        '    (r"C:\\xgear_tools\\hud4j\\stage", "HUD4j の測る版（丸ごとの梱包・計器つき・部品 v3.3.1）= ゲート (b) の相手・Ric の PC の外へ出さない"),\n'
        '    (r"C:\\xgear_tools\\hud4j\\stage_dist_full", "HUD4j の配る版（丸ごとの梱包）= Ric が確認部屋で合格した版（BP196）"),\n'
        '    (r"C:\\xgear_tools\\hud4j\\stage_dist", "HUD4j の配る版（測る版と中身を固いリンクで共有する・旗なしの exe）"),\n')
s = rep(s,
        '        r"C:\\xgear_tools\\pkg1\\stage", "/c/xgear_tools/pkg1/stage/Windows", r"C:\\xgear_tools\\pkg1\\stage_dist", "C:/xgear_tools/pkg1/STAGE_DIST/", r"C:\\xgear_tools\\pkg1",\n',
        '        r"C:\\xgear_tools\\pkg1",\n'
        '        r"C:\\xgear_tools\\hud4j\\stage", "/c/xgear_tools/hud4j/stage/Windows", r"C:\\xgear_tools\\hud4j\\stage_dist", "C:/xgear_tools/hud4j/STAGE_DIST_FULL/", r"C:\\xgear_tools\\hud4j",\n')
s = rep(s,
        '    good = [r"C:\\xgear_tools\\hud4i\\stage", r"C:\\xgear_tools\\hud4i\\stage_dist", r"C:\\xgear_tools\\pkg1\\stage2",',
        '    good = [r"C:\\xgear_tools\\hud4i\\stage", r"C:\\xgear_tools\\hud4i\\stage_dist", r"C:\\xgear_tools\\pkg1\\stage", r"C:\\xgear_tools\\pkg1\\stage_dist", r"C:\\xgear_tools\\hud4k\\stage", r"C:\\xgear_tools\\hud4k\\stage_dist", r"C:\\xgear_tools\\hud4j\\stage2", r"C:\\xgear_tools\\pkg1\\stage2",')
io.open(P, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if crlf else s)
print("ok")
