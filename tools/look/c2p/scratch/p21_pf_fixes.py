# -*- coding: utf-8 -*-
# PRISMFALL の 2 つの直し（Ric 2026-11-15「巣の光の呼び出しを止める・bot は動きで避ける」= REPORT_LC_1 §1.3 の案 A と案 C）
#   A. 巣の光を毎フレーム動かそうとする呼び出しを止める（光は「動かせる」設定でない = 元から動いていない・警告 2.8 万〜4.4 万行 / ラン・0.8 → 5.1ms）
#      xgear.NestLightMove 1 = 前の呼び出し（陰性対照）
#   C. bot は動きで避ける: 同じ物に押し付けられ続けたら（古い移動の道の掃引が BotAvoidPressSec 秒 続けて止められた）、当たった面に沿う向き + 面から離れる向きへ
#      BotAvoidHoldSec 秒 切り替える（入力の向きだけ・物理は不変）。xgear.BotAvoid 0 = 前（陰性対照）
import io
R = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear"


def sub(rel, old, new, count=1):
    p = R + "\\" + rel
    s = io.open(p, encoding="utf-8", newline="").read()
    assert s.count(old) == count, (rel, old[:70], s.count(old))
    io.open(p, "w", encoding="utf-8", newline="").write(s.replace(old, new))
    print("ok", rel, "|", old[:50].replace("\n", " ").replace("\t", " "))


# ---- A. 巣の光 ----
F = "XGearF1GameMode.cpp"
sub(F,
    "\t\t\t\tif (AActor* L = NestLightA[i].Get())\n\t\t\t\t{\n"
    "\t\t\t\t\tXGEAR_GT_SCOPE(\"F1GameMode.TickNests.MoveLight\");\n"
    "\t\t\t\t\tL->SetActorLocation(FVector(W->PatrolCenter.X, W->PatrolCenter.Y,\n"
    "\t\t\t\t\t                            L->GetActorLocation().Z));\n"
    "\t\t\t\t}\n",
    "\t\t\t\t// 🔴 C-2P（Ric 2026-11-15「巣の光の呼び出しを止める」= REPORT_LC_1 §1.3 の案 A）: 巣の光は「動かせる」設定でない =\n"
    "\t\t\t\t//    この呼び出しは毎フレーム失敗して警告を出すだけだった（PIE: Mobility … has to be 'Movable' = 1 ランに 2.8 万〜4.4 万行・0.8 → 5.1ms）。\n"
    "\t\t\t\t//    光は元から動いていない = 止めても画は同じ。xgear.NestLightMove 1 = 前の呼び出し（陰性対照）\n"
    "\t\t\t\tif (AActor* L = NestLightA[i].Get())\n\t\t\t\t{\n"
    "\t\t\t\t\tif (XGearNestLightMoveOn())\n\t\t\t\t\t{\n"
    "\t\t\t\t\t\tXGEAR_GT_SCOPE(\"F1GameMode.TickNests.MoveLight\");\n"
    "\t\t\t\t\t\tL->SetActorLocation(FVector(W->PatrolCenter.X, W->PatrolCenter.Y,\n"
    "\t\t\t\t\t\t                            L->GetActorLocation().Z));\n"
    "\t\t\t\t\t}\n"
    "\t\t\t\t\telse\n\t\t\t\t\t{\n"
    "\t\t\t\t\t\t++NestLightSkipN;\n"
    "\t\t\t\t\t}\n"
    "\t\t\t\t}\n")
sub(F,
    "\t\t\tAnnounce(1, TEXT(\"巣がひとつになった\"));\n",
    "\t\t\tAnnounce(1, TEXT(\"巣がひとつになった\"));\n"
    "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[NEST] 巣の光: 動かす呼び出しを %d 回 止めた（xgear.NestLightMove %d・光は建てた位置のまま = 元から動いていない）\"),\n"
    "\t\t\t       NestLightSkipN, XGearNestLightMoveOn() ? 1 : 0);\n")
# cvar と数（ファイルの頭の include の後ろに置く = 最初の static の前）
p = R + "\\" + F
s = io.open(p, encoding="utf-8", newline="").read()
key = "void AXGearF1GameMode::"
i0 = s.index(key)
j0 = s.rfind("\n\n", 0, i0)
ins = ("\n\n// 🔴 C-2P（PRISMFALL の直し A）: 巣の光を動かす呼び出し。0 = 止める（既定）/ 1 = 前の呼び出し（毎フレーム失敗して警告を出す = 陰性対照）\n"
       "static int32 GXGearNestLightMove = 0;\n"
       "static FAutoConsoleVariableRef CVarXGearNestLightMove(TEXT(\"xgear.NestLightMove\"), GXGearNestLightMove,\n"
       "\tTEXT(\"PRISMFALL 巣の収斂: 巣の光を巣の中心へ動かす呼び出し。0 = 止める（既定・光は動かせる設定でない = 元から動いていない）/ 1 = 前の呼び出し（警告が出る = 陰性対照）\"));\n"
       "static int32 NestLightSkipN = 0;\n"
       "static bool XGearNestLightMoveOn() { return GXGearNestLightMove != 0; }")
s = s[:j0] + ins + s[j0:]
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok", F, "| cvar inserted before", s[i0 + len(ins):i0 + len(ins) + 60].replace("\n", " "))

# ---- C. bot は動きで避ける ----
MH = "XGearMovementComponent.h"
sub(MH,
    "\t// 外部（クラッシュ解決・ダッシュ）からの瞬間速度変化。cm/s\n",
    "\t// 🔴 C-2P（PRISMFALL の直し C）: 古い移動の道（bot）の掃引が続けて止められている秒・最後に当たった面の法線。bot の頭（XGearBotBrain）が読む\n"
    "\tfloat BlockedSec = 0.f;\n"
    "\tfloat BlockClearSec = 0.f;\n"
    "\tFVector BlockNormal = FVector::ZeroVector;\n"
    "\t// 外部（クラッシュ解決・ダッシュ）からの瞬間速度変化。cm/s\n")
MC = "XGearMovementComponent.cpp"
sub(MC,
    "\tif (XGearGT::GOn != 0 && Hit.IsValidBlockingHit()) { XGearGT::NoteHit(TEXT(\"bot\"), Hit); }\n",
    "\tif (XGearGT::GOn != 0 && Hit.IsValidBlockingHit()) { XGearGT::NoteHit(TEXT(\"bot\"), Hit); }\n"
    "\t// 🔴 C-2P: 押し付けられている秒（壁の面 = 法線の上向きが小さい当たりだけ。床・坂は数えない）。0.3 秒 当たらなければ 0 へ\n"
    "\tif (Hit.IsValidBlockingHit() && Hit.Normal.Z < 0.7f)\n\t{\n"
    "\t\tBlockedSec += DeltaTime;\n"
    "\t\tBlockClearSec = 0.f;\n"
    "\t\tBlockNormal = Hit.Normal;\n"
    "\t}\n"
    "\telse\n\t{\n"
    "\t\tBlockClearSec += DeltaTime;\n"
    "\t\tif (BlockClearSec > 0.3f) { BlockedSec = 0.f; }\n"
    "\t}\n")
BH = "XGearBotBrain.h"
sub(BH,
    "\tint32 HumSwitchN = 0;\n",
    "\tint32 HumSwitchN = 0;\n"
    "\t// 🔴 C-2P（PRISMFALL の直し C）: bot は動きで避ける = 同じ物に押し付けられ続けたら、面に沿う向きへ切り替える（入力の向きだけ・物理は不変）\n"
    "\tFVector AvoidDir(class AXGearPawn* P, const FVector& Want, float Dt);\n"
    "\tFVector AvoidVec = FVector::ZeroVector;\n"
    "\tfloat AvoidT = 0.f;\n"
    "\tbool bAvoidFlip = false;\n"
    "\tint32 AvoidN = 0;            // 避けた回数\n"
    "\tdouble AvoidPressSec = 0.0;  // 避ける前に押し付けられていた秒の合計\n")
BC = "XGearBotBrain.cpp"
sub(BC,
    "// 操舵フィルタ: 要求方位 Want へ**スプリング+減衰の角速度**で回頭（レート上限つき）。\n",
    "// 🔴 C-2P（PRISMFALL の直し C・Ric 2026-11-15「bot は動きで避ける」= REPORT_LC_1 §1.3 の案 C）\n"
    "//   名指し（L-C 段 C）: bot の古い移動の道の掃引が、三角形そのものを当たりにしている目印の形（LND_GATE_01_ai・cry1・LND_STATUE_PRAY_01）に\n"
    "//   押し付けられ続ける = 機体 9 機で 3.6〜9.0ms。bot の頭には「当たっている」を見る口が無かった（目標へ向き続ける）。\n"
    "//   直し = 掃引が BotAvoidPressSec 秒 続けて止められたら、当たった面に沿う向き（目標に近い側）+ 面から離れる向きへ BotAvoidHoldSec 秒 切り替える。\n"
    "//   目標が面の真向こう（沿う向きが決まらない）なら、避けるたびに左右を入れ替える（凹んだ角から出る）。\n"
    "static int32 GXGearBotAvoid = 1;\n"
    "static FAutoConsoleVariableRef CVarXGearBotAvoid(\n"
    "\tTEXT(\"xgear.BotAvoid\"), GXGearBotAvoid,\n"
    "\tTEXT(\"C-2P: 1 = bot は押し付けられ続けたら面に沿う向きへ避ける（既定）/ 0 = 前（目標へ向き続ける = 陰性対照）\"),\n"
    "\tECVF_Cheat);\n"
    "static float GXGearBotAvoidPressSec = 0.35f;\n"
    "static FAutoConsoleVariableRef CVarXGearBotAvoidPressSec(TEXT(\"xgear.BotAvoidPressSec\"), GXGearBotAvoidPressSec,\n"
    "\tTEXT(\"C-2P: bot が避け始めるまでに押し付けられている秒（既定 0.35）\"), ECVF_Cheat);\n"
    "static float GXGearBotAvoidHoldSec = 0.9f;\n"
    "static FAutoConsoleVariableRef CVarXGearBotAvoidHoldSec(TEXT(\"xgear.BotAvoidHoldSec\"), GXGearBotAvoidHoldSec,\n"
    "\tTEXT(\"C-2P: bot が避ける向きを保つ秒（既定 0.9）\"), ECVF_Cheat);\n"
    "\n"
    "FVector UXGearBotBrain::AvoidDir(AXGearPawn* P, const FVector& Want, float Dt)\n"
    "{\n"
    "\tif (GXGearBotAvoid == 0 || !P)\n\t{\n\t\treturn Want;\n\t}\n"
    "\tif (AvoidT > 0.f)\n\t{\n"
    "\t\tAvoidT -= Dt;\n"
    "\t\treturn AvoidVec;\n"
    "\t}\n"
    "\tUXGearMovementComponent* MC = P->GetXGearMovement();\n"
    "\tif (!MC || MC->BlockedSec < GXGearBotAvoidPressSec)\n\t{\n\t\treturn Want;\n\t}\n"
    "\tconst FVector N = FVector(MC->BlockNormal.X, MC->BlockNormal.Y, 0.f).GetSafeNormal();\n"
    "\tif (N.IsNearlyZero())\n\t{\n\t\treturn Want;\n\t}\n"
    "\tFVector T(-N.Y, N.X, 0.f);\n"
    "\tconst FVector W2 = FVector(Want.X, Want.Y, 0.f).GetSafeNormal();\n"
    "\tconst float Along = FVector::DotProduct(T, W2);\n"
    "\tif (FMath::Abs(Along) < 0.2f)\n\t{\n"
    "\t\t// 目標が面の真向こう = 沿う向きが決まらない → 避けるたびに左右を入れ替える\n"
    "\t\tif (bAvoidFlip) { T = -T; }\n"
    "\t\tbAvoidFlip = !bAvoidFlip;\n"
    "\t}\n"
    "\telse if (Along < 0.f)\n\t{\n"
    "\t\tT = -T;\n"
    "\t}\n"
    "\tAvoidVec = (T * 0.8f + N * 0.6f).GetSafeNormal();\n"
    "\tAvoidT = GXGearBotAvoidHoldSec;\n"
    "\t++AvoidN;\n"
    "\tAvoidPressSec += MC->BlockedSec;\n"
    "\tMC->BlockedSec = 0.f;\n"
    "\treturn AvoidVec;\n"
    "}\n\n"
    "// 操舵フィルタ: 要求方位 Want へ**スプリング+減衰の角速度**で回頭（レート上限つき）。\n")
# HumanizeDir: 生の要求方位の計測の後で、避ける向きへ差し替える
sub(BC,
    "\tHumRawPrevRad = WantRad;\n\tif (!GXGearBotHuman)\n\t{\n\t\treturn Want;   // 対照群 = 即時反応\n\t}\n",
    "\tHumRawPrevRad = WantRad;\n"
    "\t// 🔴 C-2P: 押し付けられ続けたら避ける向きへ（生の要求方位の計測はそのまま = 上で済んでいる）\n"
    "\tconst FVector WantA = AvoidDir(P, Want, Dt);\n"
    "\tif (!GXGearBotHuman)\n\t{\n\t\treturn WantA;   // 対照群 = 即時反応\n\t}\n")
sub(BC,
    "\tif (!bHumInit)\n\t{\n\t\tbHumInit = true;\n\t\tHumHeadingRad = WantRad;\n\t\tHumTurnVel = 0.f;\n\t\treturn Want;\n\t}\n",
    "\tconst float WantARad = FMath::Atan2(WantA.Y, WantA.X);\n"
    "\tif (!bHumInit)\n\t{\n\t\tbHumInit = true;\n\t\tHumHeadingRad = WantARad;\n\t\tHumTurnVel = 0.f;\n\t\treturn WantA;\n\t}\n")
sub(BC,
    "\tconst float Err = FMath::FindDeltaAngleRadians(HumHeadingRad, WantRad);\n",
    "\tconst float Err = FMath::FindDeltaAngleRadians(HumHeadingRad, WantARad);\n")
# 総括の行に、避けた回数
sub(BC,
    "\t\t       HumOutN > 0 ? HumOutAbsSum / HumOutN : 0.0, HumSwitchN, GXGearBotHuman);\n",
    "\t\t       HumOutN > 0 ? HumOutAbsSum / HumOutN : 0.0, HumSwitchN, GXGearBotHuman);\n"
    "\t\tUE_LOG(LogTemp, Warning,\n"
    "\t\t       TEXT(\"[BOT-AVOID] %s: 避けた %d 回（押し付けられていた秒の合計 %.1f・避ける前の平均 %.2f 秒）/ xgear.BotAvoid %d・押し付け %.2f 秒で避ける・保つ %.1f 秒\"),\n"
    "\t\t       *P->GetName(), AvoidN, AvoidPressSec, AvoidN > 0 ? AvoidPressSec / AvoidN : 0.0, GXGearBotAvoid, GXGearBotAvoidPressSec, GXGearBotAvoidHoldSec);\n")
print("all ok")
