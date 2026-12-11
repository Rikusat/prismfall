# -*- coding: utf-8 -*-
# tune7 段 B の直し 2（ラン proto_d1 の場面 I = 外環の縁へ斜めに Space を押し続ける）: 跳ね返り → 0.45 秒 押さない → 押す → 5〜6 m/s で当たる → また跳ね返る、が 1 秒ごとに続いた。
#   補助 8（既定 入）: 続けて跳ね返るほど、跳ね返る当たりの下限を上げる（下限 ×（1 + 熱）・熱 = 跳ね返るたびに +1・1.5 秒で 1 減る）= 2〜3 回で沿って滑る応答へ落ち着く。
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

T = tp.TAB
s = tp.load("XGearCCMovement.h")
s = tp.rep(s, "int32 Assist = 7;          // 補助のビット: 1 跳ね返った直後は押さない / 2 滑りすぎの抑え / 4 跳ね返った直後は舵の利き × 1.5",
           "int32 Assist = 15;         // 補助のビット: 1 跳ね返った直後は押さない / 2 滑りすぎの抑え / 4 跳ね返った直後は舵の利き × 1.5 / 8 続けて跳ね返るほど下限を上げる（押し付けたまま跳ね続けない）")
s = tp.rep(s, "float ProtoBounceT = 0.f, ProtoReturnT = 0.f;       // 跳ね返りの後の窓・Shift を離した後の窓（残り秒）",
           "float ProtoBounceT = 0.f, ProtoReturnT = 0.f;       // 跳ね返りの後の窓・Shift を離した後の窓（残り秒）" + tp.NL + T + "float ProtoBounceHeat = 0.f;                         // 補助 8: 続けて跳ね返った熱（跳ね返るたびに +1・1.5 秒で 1 減る）")
tp.save("XGearCCMovement.h", s)
s = tp.load("XGearCCMovement.cpp")
s = tp.rep(s, T + "ProtoReturnT = FMath::Max(0.f, ProtoReturnT - Dt);" + tp.NL + T + "const bool bBounceWin = ProtoBounceT > 0.f;",
           T + "ProtoReturnT = FMath::Max(0.f, ProtoReturnT - Dt);" + tp.NL + T + "ProtoBounceHeat = FMath::Max(0.f, ProtoBounceHeat - Dt / 1.5f);" + tp.NL + T + "const bool bBounceWin = ProtoBounceT > 0.f;")
s = tp.rep(s, T + "if (!bProtoBoost || Into >= -Proto.BounceMinMps * M2Cm || bDropping || bFlying) { return false; }",
           T + "const float MinMps = Proto.BounceMinMps * (((Proto.Assist & 8) != 0) ? (1.f + ProtoBounceHeat) : 1.f);   // 補助 8: 続けて跳ね返るほど下限が上がる" + tp.NL
           + T + "if (!bProtoBoost || Into >= -MinMps * M2Cm || bDropping || bFlying) { return false; }")
s = tp.rep(s, T + "ProtoBounceT = FMath::Max(0.f, Proto.BounceCutS);" + tp.NL + T + "ProtoLastBounceMps = -Into * E / M2Cm;",
           T + "ProtoBounceT = FMath::Max(0.f, Proto.BounceCutS);" + tp.NL + T + "ProtoBounceHeat += 1.f;" + tp.NL + T + "ProtoLastBounceMps = -Into * E / M2Cm;")
tp.save("XGearCCMovement.cpp", s)
s = tp.load("XGearCCPawn.cpp")
s = tp.rep(s, 'TEXT("CC 試作: 補助のビット（−1 = 組 = 7）: 1 跳ね返った直後 0.45 秒は押さない / 2 滑りすぎの抑え / 4 跳ね返った直後は舵の利き × 1.5")',
           'TEXT("CC 試作: 補助のビット（−1 = 組 = 15）: 1 跳ね返った直後 0.45 秒は押さない / 2 滑りすぎの抑え / 4 跳ね返った直後は舵の利き × 1.5 / 8 続けて跳ね返るほど下限を上げる（押し付けたまま跳ね続けない）")')
s = tp.rep(s, "{ TEXT(\"おとなしい\"), 1.2f, 0.70f, 1.0f, 14.f, 1.05f, 3.0f, 1.0f, 0.35f, 1.0f, 1.0f, 8.f, 10.f, 7 },", "{ TEXT(\"おとなしい\"), 1.2f, 0.70f, 1.0f, 14.f, 1.05f, 3.0f, 1.0f, 0.35f, 1.0f, 1.0f, 8.f, 10.f, 15 },")
s = tp.rep(s, "{ TEXT(\"既定\"),       1.5f, 0.70f, 1.0f, 16.f, 1.15f, 1.2f, 1.0f, 0.55f, 1.0f, 1.0f, 12.f, 8.f, 7 },", "{ TEXT(\"既定\"),       1.5f, 0.70f, 1.0f, 16.f, 1.15f, 1.2f, 1.0f, 0.55f, 1.0f, 1.0f, 12.f, 8.f, 15 },")
s = tp.rep(s, "{ TEXT(\"強い\"),       2.0f, 0.75f, 1.2f, 20.f, 1.30f, 0.4f, 1.0f, 0.75f, 1.3f, 1.0f, 18.f, 6.f, 7 } };", "{ TEXT(\"強い\"),       2.0f, 0.75f, 1.2f, 20.f, 1.30f, 0.4f, 1.0f, 0.75f, 1.3f, 1.0f, 18.f, 6.f, 15 } };")
tp.save("XGearCCPawn.cpp", s)
tp.commit()
print("b4 ok")
