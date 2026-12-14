# -*- coding: utf-8 -*-
"""HUD4 段 C の直し（撮った枚で見つけた）: 撃破の札が出ない = 札は DrawMatchExtras（DrawLookTop より先）で描かれ、
   上の層の下地（ぼかし・暗い板）と「残す HUD は上の層へ」の印（GH4RespTop）を置く DrawH4Respawn がその後だった = 札は主の一覧 = ぼかしの下に沈んだ。
   → DrawH4Respawn を HUD のフレームの頭（LookFrameBegin の直後）へ移す（DrawLookTop からは外す）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "{ DrawH4Respawn(Me, G); DrawH4Top(Me, G); }", "{ DrawH4Top(Me, G); }")
save(L, s)
H = "XGearCCHUD.cpp"
h = load(H)
h = rep(h, "\tLookFrameBegin(XGearCCCfg::HudLook() >= 2 && (Me->MaxHP > 0.f || bFlowGlass));\n",
        "\tLookFrameBegin(XGearCCCfg::HudLook() >= 2 && (Me->MaxHP > 0.f || bFlowGlass));\n"
        "\tif (XGearCCCfg::Hud4Live() && Me->MaxHP > 0.f && XGearCCCfg::HudLook() != 0)   // 🔴 HUD4 段 C: リスポーン待ちの下地 = 残す HUD（撃破の札 = DrawMatchExtras・上の得点・味方の列・ストア）より先に上の層へ\n"
        "\t{\n"
        "\t\tif (const AXGearCCGameState* GSr = AXGearCCGameState::Get(GetWorld())) { DrawH4Respawn(Me, GSr); }\n"
        "\t}\n")
save(H, h)
commit()
print("OK c2 order")
