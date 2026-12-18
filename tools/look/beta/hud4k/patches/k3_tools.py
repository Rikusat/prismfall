# -*- coding: utf-8 -*-
"""HUD4k: 撮りの台本（基準の道具・ロールの組）に「撮るコマのずらしの番号をそろえる口」を既定で入れる。
  使い方: py -3 -X utf8 k3_tools.py
"""
import io

R = "C:/Users/佐藤　陸/prismfall/prismfall/"


def load(p):
    s = io.open(p, encoding="utf-8", newline="").read()
    crlf = "\r\n" in s
    return (s.replace("\r\n", "\n") if crlf else s), crlf


def save(p, s, crlf):
    io.open(p, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if crlf else s)


def rep(s, a, b):
    assert s.count(a) == 1, (s.count(a), a[:80])
    return s.replace(a, b)


p = R + "tools/xgear_cc_hudfreeze.py"
s, crlf = load(p)
assert "JITTER" not in s
s = rep(s, 'BANNER_OVERRIDE = []\n',
        'BANNER_OVERRIDE = []\n'
        '# 🔴 HUD4k（Ric 2026-12-19・docs/78 §5z-57・REPORT_hud4k.md §3）: 撮る口 17 が撮るコマの「ずらしの番号」をそろえる値（xgear.CCShotJitter = 輪郭の処理 TSR の番号・xgear.CCShotJitterDF = 距離場の陰の番号）。\n'
        '#    時間を止めた同じ瞬間でも、TSR は 17 コマ・距離場の陰は 4 コマで一巡する「画素の中のずらし」を持つ = 68 コマで一巡する 68 通りの枚が出る。そのうちの一部で、遠くの縁の細い線が暗い帯になる\n'
        '#    （昼の場面 = 画面の (928〜1018, 416〜427)・最大 −25 階調・600 画素 = 画素の基準が時々 ❌ になった元）。項目は 4 コマおき = 1 本のランの陰の番号は 1 つ・TSR の番号は項目ごとに 4 ずつ進む。\n'
        '#    値 = build_k2 で TSR 1〜10 × 陰 0〜3 の 40 通りを 2 本のランで撮り、帯のへこみが無い行（陰 1）の、40 通りの真ん中の枚にいちばん近い組（TSR 3）。None = そろえない（前の作り）。--jitter "K,M" で上書き（-1 = そろえない）\n'
        'JITTER = (3, 1)\n'
        'JITTER_OVERRIDE = []\n')
s = rep(s, '    if EXTRA:\n        bobs += ", " + ", ".join(EXTRA)\n',
        '    jit = JITTER_OVERRIDE[0] if JITTER_OVERRIDE else JITTER\n'
        '    if jit is not None:\n'
        '        bobs += ", xgear.CCShotJitter %d, xgear.CCShotJitterDF %d" % (jit[0], jit[1])\n'
        '    if EXTRA:\n        bobs += ", " + ", ".join(EXTRA)\n')
s = rep(s, '    ap.add_argument("--extra", action="append", default=[],',
        '    ap.add_argument("--jitter", help="撮る口 17 のずらしの番号（TSR,陰 = 例 3,1）を上書き（-1 = そろえない = HUD4k の前の作り）")\n'
        '    ap.add_argument("--extra", action="append", default=[],')
s = rep(s, '    EXTRA.extend(a.extra)\n',
        '    if a.jitter is not None:\n'
        '        JITTER_OVERRIDE.append(None if a.jitter.strip() == "-1" else tuple(int(v) for v in a.jitter.split(",")))\n'
        '    EXTRA.extend(a.extra)\n')
save(p, s, crlf)

p = R + "tools/net/xgear_probe_allow.py"
s, crlf = load(p)
assert "CCShotJitter" not in s
s = rep(s, '    b += ", xgear.CCShotBannerAge %s" % ROLE_BANNER_T\n',
        '    b += ", xgear.CCShotBannerAge %s" % ROLE_BANNER_T\n'
        '    # 🔴 HUD4k: ロールの組も、撮るコマのずらしの番号をそろえる（基準の道具と同じ値 = tools/xgear_cc_hudfreeze.py の JITTER）\n'
        '    b += ", xgear.CCShotJitter %d, xgear.CCShotJitterDF %d" % ROLE_JITTER\n')
s = rep(s, 'ROLE_BANNER_T = 1.0143\n', 'ROLE_BANNER_T = 1.0143\nROLE_JITTER = (3, 1)   # 🔴 HUD4k: tools/xgear_cc_hudfreeze.py の JITTER と同じ値\n')
save(p, s, crlf)
print("ok")
