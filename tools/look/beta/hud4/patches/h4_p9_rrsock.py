# -*- coding: utf-8 -*-
"""HUD4 段 A の直し 5（比べの画 A4 = 倒された場面）: 見本（hud4_role_logo_v1_team_check の下の段）は復帰の輪の上のひし形の台の線も倒した敵のチームの色（docs/94 §2.16 の表）。
   ゲームは台の線が白のままだった → 輪の絵を「輪」（H4_respawn_ring_ring）と「台 + 小さな三角」（H4_respawn_ring_sock）に分けた（xgear_ui_prep_h4.py）= 台だけ倒した敵の色（白 15 % 混ぜ）・相手なし = 白"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "\t\t\t\tH4Part(TEXT(\"respawn_ring\"), H4I_respawn_ring, Cx - H4_RR_Ring[0] * S4, Cy - H4_RR_Ring[1] * S4, S4, 1.f, 1.f, false, true);",
        "\t\t\t\tconst float Rx = Cx - H4_RR_Ring[0] * S4, Ry = Cy - H4_RR_Ring[1] * S4, Rw = H4W[H4I_respawn_ring] * S4, Rh = H4H[H4I_respawn_ring] * S4;\n"
        "\t\t\t\tH4Glass(TEXT(\"respawn_ring\"), H4I_respawn_ring, Rx, Ry, Rw, Rh, 1.f, -1.f, -1.f, false, true);\n"
        "\t\t\t\tH4Lines(TEXT(\"respawn_ring_ring\"), H4I_respawn_ring_ring, Rx, Ry, Rw, Rh, FLinearColor::White, -1.f, -1.f, false, true);\n"
        "\t\t\t\t// 台（角だけのひし形 + 小さな三角）= 倒した敵のチームの色（白 15 % 混ぜ = ロゴと同じ数）・相手が居ない（落下など）= 白\n"
        "\t\t\t\tconst bool bKs = LookKillerRole >= 0 && LookKillerTeam >= 0 && LookKillerTeam != Mine;\n"
        "\t\t\t\tconst FLinearColor Ksc = bKs ? Lift(XGearCCCfg::TeamColor(LookKillerTeam, Mine), 0.15f) : FLinearColor::White;\n"
        "\t\t\t\tH4Lines(TEXT(\"respawn_ring_sock\"), H4I_respawn_ring_sock, Rx, Ry, Rw, Rh, Ksc, -1.f, -1.f, false, true);")
save(L, s)
commit()
print("OK rrsock")
