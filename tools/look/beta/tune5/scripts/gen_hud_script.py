# -*- coding: utf-8 -*-
"""試合中の HUD の部品（Ric 2026-12-10）の前と後を、同じランの中で撮る台本を作る（xgear.CCRoleScriptFile の形 = 「試合の秒 命令」）。

  py -3 -X utf8 tools/look/beta/tune5/scripts/gen_hud_script.py > tools/look/beta/tune5/scripts/t5_hud.txt

1 つの組 = 敵の役を替える → 自機がその役で敵を撃つ（当てた 2 秒 = 体力の棒が出る）→ 前（xgear.CCHudMatchParts 0）・後（1）・絵だけ逆（xgear.CCHudTeamArt 2）を 0.3 秒おきに撮る。
枚の名前 = hm_<場面>_<a_before | b_after | c_inv>（Saved/Screenshots/XGearAuto/）。近い敵 = 自機の前 14 m / 遠い敵 = 前 62 m。
"""
ROLES = ("assault", "defender", "support", "operator", "jammer")
L = ["# 試合中の HUD の部品の前と後（Ric 2026-12-10・tools/look/beta/tune5/scripts/gen_hud_script.py の生成物）",
     "0.8 xgear.CCVfxDo me:-57.36:-81.92:55",
     "1.0 xgear.CCVfxDo foe:14:-3",
     "1.1 xgear.CCVfxDo ally:11:7"]


def trio(t, name):
    return ["%.2f xgear.CCHudMatchParts 0" % t,
            "%.2f xgear.CCVfxDo png:hm_%s_a_before" % (t + 0.15, name),
            "%.2f xgear.CCHudMatchParts 1" % (t + 0.30),
            "%.2f xgear.CCVfxDo png:hm_%s_b_after" % (t + 0.45, name),
            "%.2f xgear.CCHudTeamArt 2" % (t + 0.60),
            "%.2f xgear.CCVfxDo png:hm_%s_c_inv" % (t + 0.75, name),
            "%.2f xgear.CCHudTeamArt 0" % (t + 0.90)]


# 当てる前（体力の棒が出ていない = 印だけ）
L += trio(2.2, "near_nobar")
t = 4.0
for r, nm in enumerate(ROLES):
    L += ["%.2f xgear.CCVfxDo me:-57.36:-81.92:55" % t,
          "%.2f xgear.CCVfxDo foe:14:-3" % (t + 0.05),
          "%.2f xgear.CCVfxDo foefire:%d:ally:0.05" % (t + 0.15, r),     # 敵の役を替える（味方へ 1 発だけ）
          "%.2f xgear.CCVfxDo fire:%d:foe:0.5" % (t + 0.9, r)]            # 自機の役を替えて敵を撃つ
    L += trio(t + 1.9, "near_%d%s" % (r, nm))
    t += 4.0
# 遠い敵 = 前 45 m・左 4 m（敵 = ジャマー）と前 62 m・右 5 m（敵 = ディフェンダー）。自機はアサルト（遠くまで届く）。コアの印（画面の真ん中の上）と重ならない所へ
for r, nm, dm, rt in ((4, "jammer", 45, -4), (1, "defender", 62, 5)):   # 🔴 左 8 m・右 10 m は別の段の上に載って見通しが切れた（前の印も出ない）= 同じ床の上へ
    L += ["%.2f xgear.CCVfxDo me:-57.36:-81.92:55" % t,
          "%.2f xgear.CCVfxDo foe:%d:%d" % (t + 0.05, dm, rt),
          "%.2f xgear.CCVfxDo foefire:%d:ally:0.05" % (t + 0.15, r),
          "%.2f xgear.CCVfxDo fire:0:foe:0.9" % (t + 0.9)]
    L += trio(t + 2.3, "far%d_%d%s" % (dm, r, nm))
    t += 4.5
# 照準の中心の確かめ用（狙いを上へ 28° = 自機の船体が照準の周りに入らない・敵は左へ外す・撃つのは役を替えるための 1 発だけ）
L += ["%.2f xgear.CCVfxDo me:-57.36:-81.92:55" % t, "%.2f xgear.CCVfxDo foe:14:-14" % (t + 0.05), "%.2f xgear.CCVfxDo aimpitch:28" % (t + 0.1)]
t += 0.5
for r, nm in enumerate(ROLES):
    L += ["%.2f xgear.CCVfxDo fire:%d:fwd:0.02" % (t, r)]
    L += trio(t + 3.0, "cen_%d%s" % (r, nm))   # 🔴 撃ってから 3 秒待つ（ジャマーの遅い弾が 1.3 秒後も照準の近くに写り、はみ出しの測りに 8〜12 画素の偽の差を出した）
    t += 4.3
# 口で前へ戻るか（同じランの A-B-A）= 前（0）→ 後（1）→ 前（0）。狙いは上のまま・撃たない
L += ["%.2f xgear.CCHudMatchParts 0" % (t + 1.5), "%.2f xgear.CCVfxDo png:hm_aba_1_before" % (t + 1.65),
      "%.2f xgear.CCHudMatchParts 1" % (t + 1.8), "%.2f xgear.CCVfxDo png:hm_aba_2_after" % (t + 1.95),
      "%.2f xgear.CCHudMatchParts 0" % (t + 2.1), "%.2f xgear.CCVfxDo png:hm_aba_3_before" % (t + 2.25),
      "%.2f xgear.CCHudMatchParts 1" % (t + 2.4), "%.2f xgear.CCVfxDo aimpitch:-3" % (t + 2.6)]
print("\n".join(L))
