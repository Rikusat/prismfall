# -*- coding: utf-8 -*-
"""C-4H 段 7（Ric 2026-11-17 docs/78 §5d-2 = CORE CONQUEST は 4 vs 4・計 8 機 / 2026-11-18「前の依頼どおり行ってよい」）:
  ① xgear.CCTeamSize（既定 4 / 5 = 前の 5v5）= 1 チームの機体の数。編成 4 = 各ロール 1 機（A・D・S・O = docs/78 §5d-2 のディレクターの読み）/ 5 = 前の A2 D1 S1 O1。
     出撃点（配置ファイル = 1 チーム 5 つ）は残す = CFG で戻せる。起動の行に teamsize（ゲートが players = 2 × teamsize を確かめる）。
  ② コアの内部の試し（段 15・周回の道 10 本）に 2 回目（段 18）= 周回の道が機体より多いとき残りの周回を走る（坂の周回の 13 と同じ作り）。
     8 機だと段 15 は 10 本のうち 8 本しか走らない = 2 回目が無いと「10 本」と出たまま 2 本が走られない（空振りの合格の型）。"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from patchlib import rd, wr, rep

s, crlf, p = rd("XGearCCGameMode.cpp")
# ① 1 チームの数
s = rep(s, "static int32 GXGearCCDummies = 1;\n",
        "// 🔴 C-4H 段 7（Ric 2026-11-17 docs/78 §5d-2）: CORE CONQUEST は 4 vs 4（計 8 機）= 1 チームの機体の数。5 = 前の 5v5（出撃点は 1 チーム 5 つのまま = 戻せる）\n"
        "static int32 GXGearCCTeamSize = 4;\n"
        "static FAutoConsoleVariableRef CVarXGearCCTeamSize(TEXT(\"xgear.CCTeamSize\"), GXGearCCTeamSize,\n"
        "\tTEXT(\"CC 1 チームの機体の数（C-4H 段 7・docs/78 §5d-2）: 4 = 既定 = 4 対 4（編成 = 各ロール 1 機 A・D・S・O）/ 5 = 前の 5 対 5（A2 D1 S1 O1）。出撃点の数まで。起動のときに読む\"));\n"
        "static int32 GXGearCCDummies = 1;\n", name="cvar teamsize")
s = rep(s, "TEXT(\"CC: 出撃点に残りの機体を置く（1 = 既定 = 10 機の仮配置 / 0 = 自機だけ）。bot は C-3\"));",
        "TEXT(\"CC: 出撃点に残りの機体を置く（1 = 既定 = 4 対 4 = 8 機の仮配置〔xgear.CCTeamSize〕/ 0 = 自機だけ）。bot は C-3\"));", name="dummies text")
old = ("\t// 10 機の仮配置: 出撃点の残りへ機体を置くだけ（動かない・bot は C-3）。編成は標準型 A2 D1 S1 O1（docs/78:61）\n"
       "\tstatic const int32 Comp[] = { 0, 1, 0, 2, 3 };\n"
       "\tint32 IdxInTeam[2] = { 0, 0 };\n"
       "\tfor (const FXGearCCSpawn& S : Spawns)\n"
       "\t{\n"
       "\t\tconst int32 i = IdxInTeam[S.Team]++;\n")
new = ("\t// 仮配置: 出撃点の残りへ機体を置くだけ（動かない・bot は C-3）。🔴 C-4H 段 7: 4 対 4（docs/78 §5d-2）= 1 チーム xgear.CCTeamSize 機・編成 = 各ロール 1 機（A・D・S・O）/ 5 = 前の A2 D1 S1 O1（docs/78:61）\n"
       "\tstatic const int32 Comp5[] = { 0, 1, 0, 2, 3 };\n"
       "\tstatic const int32 Comp4[] = { 0, 1, 2, 3 };\n"
       "\tconst int32 TeamN = FMath::Clamp(GXGearCCTeamSize, 1, 5);\n"
       "\tint32 IdxInTeam[2] = { 0, 0 };\n"
       "\tint32 NSkip = 0;\n"
       "\tfor (const FXGearCCSpawn& S : Spawns)\n"
       "\t{\n"
       "\t\tconst int32 i = IdxInTeam[S.Team]++;\n"
       "\t\tif (i >= TeamN) { ++NSkip; continue; }   // 1 チームの数を超える出撃点 = 置かない（出撃点は残す）\n")
s = rep(s, old, new, name="spawn head")
s = rep(s, "\t\tD->RoleIdx = Comp[i % UE_ARRAY_COUNT(Comp)];\n",
        "\t\tD->RoleIdx = (TeamN == 4) ? Comp4[i % UE_ARRAY_COUNT(Comp4)] : Comp5[i % UE_ARRAY_COUNT(Comp5)];\n", name="spawn comp")
s = rep(s, "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC] 仮配置 %d 機（出撃点 %d − 自機 1）= 動かない機体。bot は C-3\"), Dummies.Num(), Spawns.Num());\n",
        "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC] 仮配置 %d 機（1 チーム %d 機 = %d 対 %d・自機を除く・使わない出撃点 %d / 出撃点 %d）= 動かない機体。編成 = %s。bot は C-3\"),\n"
        "\t       Dummies.Num(), TeamN, TeamN, TeamN, NSkip, Spawns.Num(), TeamN == 4 ? TEXT(\"各ロール 1 機（A・D・S・O）\") : TEXT(\"A2 D1 S1 O1（前）\"));\n", name="spawn log")
# 起動の行に teamsize
s = rep(s, "\t       TEXT(\"[CC] mode=CoreConquest map=%s layout=%s gm=%s pawn=%s players=%d t=%s target=%s shell=%s\")\n",
        "\t       TEXT(\"[CC] mode=CoreConquest map=%s layout=%s gm=%s pawn=%s players=%d teamsize=%d t=%s target=%s shell=%s\")\n", name="boot fmt")
s = rep(s, "\t       *AXGearCCPawn::StaticClass()->GetName(), NPawn, Sec ? **Sec : TEXT(\"?\"), Tgt ? **Tgt : TEXT(\"?\"),\n",
        "\t       *AXGearCCPawn::StaticClass()->GetName(), NPawn, (GXGearCCDummies != 0) ? FMath::Clamp(GXGearCCTeamSize, 1, 5) : 0, Sec ? **Sec : TEXT(\"?\"), Tgt ? **Tgt : TEXT(\"?\"),\n", name="boot args")
# ② コアの内部の 2 回目（段 18）
s = rep(s, "\t\t\telse if (GXGearCCRig == 11) { RigQueue = { 1, 5, 10, 13, 15, 17 }; }",
        "\t\t\telse if (GXGearCCRig == 11) { RigQueue = { 1, 5, 10, 13, 15, 18, 17 }; }   // 🔴 C-4H 段 7: 18 = コアの内部の 2 回目（4 対 4 = 8 機 < 周回 10 本）", name="queue")
s = rep(s, "\tcase 15:  // 🔴 C-4H: コアの内部（10 機・十字の入口の通り抜け + 内部の円）\n\t\tTickSlopeRig(Dt);\n\t\tbreak;\n",
        "\tcase 15:  // 🔴 C-4H: コアの内部（全機・十字の入口の通り抜け + 内部の円）\n\t\tTickSlopeRig(Dt);\n\t\tbreak;\n\n"
        "\tcase 18:  // 🔴 C-4H 段 7: コアの内部の 2 回目（周回の道 10 本 > 機体の数 = 1 回目で走らなかった周回を含む後ろの「機体の数」本）\n\t\tTickSlopeRig(Dt);\n\t\tbreak;\n", name="case 18")
s = rep(s, "\t\tif (RigStep == 15 && !bCoreLoopsOn)\n",
        "\t\tif ((RigStep == 15 || RigStep == 18) && !bCoreLoopsOn)\n", name="core build")
s = rep(s, "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-CORE] 開始: 周回 %d 本（通り抜け 6 + 内部の円 4）・内部の半径 %.0fm・輪の外 %.0fm・回廊の外 %.0fm・内部の床の高さ %.2fm ｜ %.0f 秒 ｜ 挙動の組 %d・リグのブースト %d\"),\n"
           "\t\t\t       Loops.Num(), ZoneRM, SpireRM, PlazaRM, CoreFloorZM, GXGearCCCoreSec, HandIdx(), GXGearCCRigBoost);\n",
        "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-CORE] 開始: 周回 %d 本（通り抜け 6 + 内部の円 4）・内部の半径 %.0fm・輪の外 %.0fm・回廊の外 %.0fm・内部の床の高さ %.2fm ｜ %.0f 秒 ｜ 挙動の組 %d・リグのブースト %d ｜ %d 回目\"),\n"
        "\t\t\t       Loops.Num(), ZoneRM, SpireRM, PlazaRM, CoreFloorZM, GXGearCCCoreSec, HandIdx(), GXGearCCRigBoost, RigStep == 18 ? 2 : 1);\n", name="core start log")
old = ("\t\tif (RigStep == 15) { From = 0; }\n")
new = ("\t\tif (RigStep == 15) { From = 0; }\n"
       "\t\tif (RigStep == 18)\n"
       "\t\t{\n"
       "\t\t\t// 🔴 C-4H 段 7: コアの内部の 2 回目 = 1 回目（周回 0 〜 機体の数 − 1）で走らなかった周回を含む後ろの「機体の数」本\n"
       "\t\t\tif (NL <= SlopePawns.Num())\n"
       "\t\t\t{\n"
       "\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-CORE] 2 回目は走らない: 周回の道 %d 本 ≤ 機体 %d 機（1 回目で全部を走った）\"), NL, SlopePawns.Num());\n"
       "\t\t\t\tLoops = LoopsSaved;\n"
       "\t\t\t\tLoopsSaved.Reset();\n"
       "\t\t\t\tbCoreLoopsOn = false;\n"
       "\t\t\t\tGXGearCCSlopeSec = CoreSecSaved;\n"
       "\t\t\t\tRigNext();\n"
       "\t\t\t\treturn;\n"
       "\t\t\t}\n"
       "\t\t\tFrom = NL - SlopePawns.Num();\n"
       "\t\t}\n")
s = rep(s, old, new, name="core pass2 from")
s = rep(s, "\t\t\tif (RigStep == 15) { P->PlaceAtLevel(A, FMath::RadiansToDegrees(FMath::Atan2(B.Y - A.Y, B.X - A.X)), CoreFloorZM); }\n",
        "\t\t\tif (RigStep == 15 || RigStep == 18) { P->PlaceAtLevel(A, FMath::RadiansToDegrees(FMath::Atan2(B.Y - A.Y, B.X - A.X)), CoreFloorZM); }\n", name="core place")
s = rep(s, "\t\t\tP->bCountFlat = (RigStep == 15);\n", "\t\t\tP->bCountFlat = (RigStep == 15 || RigStep == 18);\n", name="core flat")
s = rep(s, "\t\tif (RigStep == 15)\n\t\t{\n\t\t\tint32 WallSum = 0;\n", "\t\tif (RigStep == 15 || RigStep == 18)\n\t\t{\n\t\t\tint32 WallSum = 0;\n", name="core end")
s = rep(s, "旋回半径 平均 %.1fm / 最小 %.1fm（標本 %d）｜ 周回の道 %d 本 ｜ 挙動の組 %d・リグのブースト %d\"),\n"
           "\t\t\t       RigT, SlopePawns.Num(), Stalls, NStallPawns, Falls, NStuck, NStuckPawns,\n"
           "\t\t\t       SlopePawns.Num() > 0 ? LapsMin : 0.0, SlopePawns.Num() > 0 ? LapsSum / SlopePawns.Num() : 0.0, WallSum,\n"
           "\t\t\t       RampV, AllP10, AllMin, AllRampV.Num(), RN > 0 ? float(RSum / RN) : 0.f, RN > 0 ? RMin : 0.f, RN, Loops.Num(), HandIdx(), GXGearCCRigBoost);\n",
        "旋回半径 平均 %.1fm / 最小 %.1fm（標本 %d）｜ 周回の道 %d 本 ｜ 挙動の組 %d・リグのブースト %d ｜ %d 回目（走った周回 %d 本目から %d 本）\"),\n"
        "\t\t\t       RigT, SlopePawns.Num(), Stalls, NStallPawns, Falls, NStuck, NStuckPawns,\n"
        "\t\t\t       SlopePawns.Num() > 0 ? LapsMin : 0.0, SlopePawns.Num() > 0 ? LapsSum / SlopePawns.Num() : 0.0, WallSum,\n"
        "\t\t\t       RampV, AllP10, AllMin, AllRampV.Num(), RN > 0 ? float(RSum / RN) : 0.f, RN > 0 ? RMin : 0.f, RN, Loops.Num(), HandIdx(), GXGearCCRigBoost,\n"
        "\t\t\t       RigStep == 18 ? 2 : 1, SlopeLoop.Num() > 0 ? SlopeLoop[0] : 0, SlopePawns.Num());\n", name="core summary")
s = rep(s, "TEXT(\"CC 坂の周回（xgear.CCRig 10）の長さ s（既定 180 = Ric の「bot 10 機 3 分」）\"));",
        "TEXT(\"CC 坂の周回（xgear.CCRig 10）の長さ s（既定 180 = Ric の「bot 10 機 3 分」= 2026-11-07・人数は 4 対 4 = 8 機へ訂正 = docs/78 §5d-2）\"));", name="slope sec text")
s = rep(s, "（[PERFW] は 10 機ぶんの負荷を測る）", "（[PERFW] は全機〔4 対 4 = 8 機〕ぶんの負荷を測る）", name="perfw comment")
wr(p, s, crlf)
print("ok p78")
