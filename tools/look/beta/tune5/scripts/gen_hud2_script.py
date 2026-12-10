# -*- coding: utf-8 -*-
"""Ric の追記 2（2026-12-10 20:05）の HUD の前と後を同じランで撮る台本（xgear.CCRoleScriptFile の形）。

  py -3 -X utf8 tools/look/beta/tune5/scripts/gen_hud2_script.py > tools/look/beta/tune5/scripts/t5_hud2.txt

場面 = ① 敵を倒した直後（キルログの行が出ている・自分のパネル）② 役ごとに右クリックを押している間（丸 = 右クリックの残量・右クリックの枠の押し込み）。
組 = 前（追記 2 の口 5 つを 0）・後（1 = 既定）・絵だけ逆（xgear.CCHudTeamArt 2 = 自分が赤チームの時の絵）。枚の名前 = hm_p2_<場面>_<a_before | b_after | c_inv>。
"""
ROLES = ("assault", "defender", "support", "operator", "jammer")
P2 = ("xgear.CCHudSelfMark", "xgear.CCHudFeedMark", "xgear.CCHudFeedLeft", "xgear.CCHudRingAlt", "xgear.CCHudAltPress")
L = ["# Ric の追記 2 の HUD の前と後（tools/look/beta/tune5/scripts/gen_hud2_script.py の生成物）",
     "0.8 xgear.CCVfxDo me:-57.36:-81.92:55",
     "1.0 xgear.CCVfxDo foe:14:-3",
     "1.1 xgear.CCVfxDo ally:11:7"]


def trio(t, name):
    # 🔴 枚の後は 0.45 秒空けてから次の口を替える（撮るフレームが 0.25 秒止まり、試合の時計が跳んで次の行が同じフレームに入る → 箱の行 [CC-HUD-RECT] が次の状態を写した = 網の監査 h2 指摘 1）
    out = ["%.2f %s 0" % (t, c) for c in P2]
    out += ["%.2f xgear.CCVfxDo png:hm_p2_%s_a_before" % (t + 0.15, name)]
    out += ["%.2f %s 1" % (t + 0.60, c) for c in P2]
    out += ["%.2f xgear.CCVfxDo png:hm_p2_%s_b_after" % (t + 0.75, name),
            "%.2f xgear.CCHudTeamArt 2" % (t + 1.20),
            "%.2f xgear.CCVfxDo png:hm_p2_%s_c_inv" % (t + 1.35, name),
            "%.2f xgear.CCHudTeamArt 0" % (t + 1.80)]
    return out


# ① 敵を倒す（HP を 20 にして撃つ）→ キルログの行
L += ["2.00 xgear.CCVfxDo foehp:20", "2.20 xgear.CCVfxDo fire:0:foe:0.5"]
L += trio(2.95, "kill")   # 倒した直後（中央の下の撃破の札は約 2 秒で消える = その間に前と後を撮る）
# 口で前へ戻るか（同じランの A-B-A の 3 枚目）= もう一度 前（0）で撮って 1 へ戻す
L += ["6.20 %s 0" % c for c in P2] + ["6.35 xgear.CCVfxDo png:hm_p2_kill_d_before2"] + ["6.80 %s 1" % c for c in P2]
t = 7.5
# ② 役ごとに右クリックを 3 秒押す → 1.4 秒後に撮る（押している間）
for r, nm in enumerate(ROLES):
    L += ["%.2f xgear.CCVfxDo me:-57.36:-81.92:55" % t,
          "%.2f xgear.CCVfxDo skill:alt:%d:3.2" % (t + 0.2, r)]
    L += trio(t + 1.2, "alt_%d%s" % (r, nm))
    t += 5.0
print("\n".join(L))
