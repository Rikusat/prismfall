# -*- coding: utf-8 -*-
# 実験（録ったら戻す = ゲートを通したビルド t5_h2d = コード 3feafe75 と同じへ）: 網の監査 h1b の「まだ判断できない 1 件」= 敵の印・体力の棒・暗い下敷きのはみ出し（U-1）を画素で測るため、
#   印の絵の箱と棒の絵の箱（画面の画素）を毎フレーム記録する口 xgear.CCHudMarkLog（既定 0）。描く物は変えない。
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches"))
import tp  # noqa: E402

NL, T = tp.NL, tp.TAB
s = tp.load("XGearCCHUD.cpp")
s = tp.ins_before(s, "static int32 GXGearCCHudMatchN[4] = { 0, 0, 0, 0 };", [
    "static int32 GXGearCCHudMarkLog = 0;",
    "static FAutoConsoleVariableRef CVarXGearCCHudMarkLog(TEXT(\"xgear.CCHudMarkLog\"), GXGearCCHudMarkLog, TEXT(\"CC 実験（はみ出しの測り）: 1 = 部品の敵の印の絵の箱と棒の絵の箱（画面の画素）を毎フレーム記録する\"), ECVF_Cheat);",
])
s = tp.ins_after(s, "++GXGearCCHudMatchN[1];", [
    "if (GXGearCCHudMarkLog != 0)",
    "{",
    T + "const float TX = float(Sp.X) - Sd * (Bx4[0] + Bx4[2]) * 0.5f / 256.f, TY = ArtCy - Sd * (Bx4[1] + Bx4[3]) * 0.5f / 256.f;",
    T + "const float* Hb = XGearCCHudPartsGen::HB_Box[MkCi];",
    T + "const float* Hc = XGearCCHudPartsGen::HB_Core[MkCi];",
    T + "const float BXm = float(Sp.X) - MkBarS * (Hc[0] + Hc[2]) * 0.5f / 256.f, BYm = MkBarTop - MkBarS * Hc[1] / 256.f;",
    T + "UE_LOG(LogTemp, Warning, TEXT(\"[CC-HUD] 印の箱 t=%.3f 絵 %.1f %.1f %.1f %.1f 棒 %.1f %.1f %.1f %.1f 倍 %.2f 幅 %.1f 距離 %.1f\"), GetWorld()->GetTimeSeconds(),",
    T + T + "TX + Sd * Bx4[0] / 256.f, TY + Sd * Bx4[1] / 256.f, TX + Sd * Bx4[2] / 256.f, TY + Sd * Bx4[3] / 256.f,",
    T + T + "BXm + MkBarS * Hb[0] / 256.f, BYm + MkBarS * Hb[1] / 256.f, BXm + MkBarS * Hb[2] / 256.f, BYm + MkBarS * Hb[3] / 256.f, MkPop, MkW, DistM);",
    "}",
])
tp.save("XGearCCHUD.cpp", s)
tp.commit()
