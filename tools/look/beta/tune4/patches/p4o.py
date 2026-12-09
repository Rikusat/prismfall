# -*- coding: utf-8 -*-
# tune4 の 3 つ目の追記（Ric 2026-12-09 23:30〜23:55・docs/78 §5z-27 予定）: 右クリックの音 = C++。1 回だけ当てる台本（heredoc を使わない）
#   🔴 同じ種を守る: USTRUCT・UCLASS・UENUM・UFUNCTION を足さない。網に新しく配る値は無い（届いている欄 = AltBits・AltOn〔持ち主だけ〕・BeamAlly・Move の飛行の状態 だけを読む）
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import load, save, commit, rep, ins_after, ins_before, sub_line  # noqa: E402

# ==== XGearCCSoundRole.cpp ====
n = "XGearCCSoundRole.cpp"
s = load(n)
s = rep(s, "\t\tDeQWall, DeEDeploy, DeEHum, DeEEnter, DeFSlam, DeFHit,\n\t\tCount",
        "\t\tDeQWall, DeEDeploy, DeEHum, DeEEnter, DeFSlam, DeFHit,\n"
        "\t\tAsScope, DeBarrier, DeBlock, OpLift, OpFlight, OpMark, OpLand, JaInvis, SuHeal,   // 🔴 3 つ目の追記（docs/78 §5z-27）: 右クリック\n"
        "\t\tCount")
s = ins_after(s, '{ TEXT("XGEAR_sfx_defender_F_heavy_damage_2_M"), 0.880f, 6.f, 50.f, EId::Slowed, 0.f, 0.f, TEXT("ディフェンダー F 受けた機体の位置") },', [
    "// 🔴 3 つ目の追記（docs/78 §5z-27）: 右クリック 9 本（S = ステレオのまま = 耳元のスコープ・自分の周りの回復のループ）。倍率 = tools/audio/xgear_role_gain.py（スコープ 2.25 → 頭打ち 2.0 = 前より 1.0 dB 小さい）",
    '{ TEXT("XGEAR_sfx_assault_RMB_scope_deploy_4_S"), 2.000f, 0.f, 0.f, EId::ScopeIn, 0.f, 0.f, TEXT("アサルト 右クリック スコープを開いた（耳元）") },',
    '{ TEXT("XGEAR_sfx_defender_RMB_barrier_deploy_4_M"), 0.540f, 0.f, 0.f, EId::BarrierOn, 0.f, 0.f, TEXT("ディフェンダー 右クリック バリアを張った") },',
    '{ TEXT("XGEAR_sfx_defender_RMB_barrier_block_4_M"), 0.508f, 6.f, 50.f, EId::HitSurface, 0.f, 0.f, TEXT("ディフェンダー 右クリック バリアが弾を止めた") },',
    '{ TEXT("XGEAR_sfx_operator_RMB_lift_4_M"), 0.764f, 0.f, 0.f, EId::FlyUp, 0.f, 0.f, TEXT("オペレーター 右クリック 飛んで上がり始めた") },',
    '{ TEXT("XGEAR_sfx_operator_RMB_flight_loop_3_M"), 0.374f, 0.f, 0.f, EId::FlyLoop, 0.f, 0.f, TEXT("オペレーター 右クリック 飛んでいる間（ループ）") },',
    '{ TEXT("XGEAR_sfx_operator_RMB_point_mark_2_M"), 0.826f, 0.f, 0.f, EId::FlyLow, 0.f, 0.f, TEXT("オペレーター 右クリック 着地の点を指した") },',
    '{ TEXT("XGEAR_sfx_operator_RMB_land_1_M"), 1.046f, 0.f, 0.f, EId::FlyDown, 0.f, 0.f, TEXT("オペレーター 右クリック 着地した") },',
    '{ TEXT("XGEAR_sfx_jammer_RMB_invisible_loop_4_M"), 0.150f, 3.f, 30.f, EId::CloakOn, 0.f, 0.f, TEXT("ジャマー 右クリック インビジブルの間（ループ）") },',
    '{ TEXT("XGEAR_sfx_support_RMB_heal_spring_loop_3_S"), 0.436f, 0.f, 0.f, EId::BeamRepair, 0.f, 0.f, TEXT("サポート 右クリック 回復ビームの間（本人と回復される味方・ループ）") },',
])
s = rep(s, "\t\t{ EId::Canopy, ER::DeEDeploy, ER::DeEDeploy }, { EId::AnchorField, ER::DeFSlam, ER::DeFSlam },\n\t};",
        "\t\t{ EId::Canopy, ER::DeEDeploy, ER::DeEDeploy }, { EId::AnchorField, ER::DeFSlam, ER::DeFSlam },\n"
        "\t\t{ EId::ScopeIn, ER::AsScope, ER::AsScope }, { EId::BarrierOn, ER::DeBarrier, ER::DeBarrier }, { EId::FlyUp, ER::OpLift, ER::OpLift }, { EId::FlyDown, ER::OpLand, ER::OpLand },   // 🔴 右クリック\n"
        "\t};")
s = rep(s, "\t\t{ EId::CloakOn, ER::JaCloak, ER::JaCloak }, { EId::CloakOff, ER::JaCloak, ER::JaCloak },",
        "\t\t{ EId::CloakOn, ER::JaCloak, ER::JaInvis }, { EId::CloakOff, ER::JaCloak, ER::JaInvis },   // 🔴 3 つ目の追記: 透明 = 右クリック（インビジブル）と F（ミラージュ）の 2 本")
s = rep(s, "\t\t{ EId::WallPush, ER::DeQWall, ER::DeQWall },\n\t};",
        "\t\t{ EId::WallPush, ER::DeQWall, ER::DeQWall },\n"
        "\t\t{ EId::BeamRepair, ER::SuHeal, ER::SuHeal },   // 🔴 右クリック: リペアビームの一発 = 当てている間のループが代わり\n"
        "\t};")
s = rep(s, "&& k != int32(ER::DeEHum) && k != int32(ER::DeEEnter) && k != int32(ER::DeFHit));",
        "&& k != int32(ER::DeEHum) && k != int32(ER::DeEEnter) && k != int32(ER::DeFHit)\n"
        "\t\t\t\t                       && k != int32(ER::DeBlock) && k != int32(ER::OpFlight) && k != int32(ER::OpMark) && k != int32(ER::JaInvis) && k != int32(ER::SuHeal));")
# 状態・口
s = rep(s, "\tint32 GXGearCCRoleTest = 0;",
        "\t// 🔴 3 つ目の追記（docs/78 §5z-27）: 右クリックのインビジブルの間の音を敵に聞かせる距離・大きさ（相手には小さめ = 透明の意味を壊さない・上限はコードで固定・チートの口）\n"
        "\tfloat GXGearCCRoleInvisFoeDb = -18.f;\n"
        "\tFAutoConsoleVariableRef CVarRoleInvisFoeDb(TEXT(\"xgear.CCRoleInvisFoeDb\"), GXGearCCRoleInvisFoeDb, TEXT(\"CC docs/78 §5z-27: 右クリックのインビジブルの間の音を敵が聞く時の差 dB（既定 −18・−18 より大きくできない）\"), ECVF_Cheat);\n"
        "\tfloat GXGearCCRoleInvisFoeM = 8.f;\n"
        "\tFAutoConsoleVariableRef CVarRoleInvisFoeM(TEXT(\"xgear.CCRoleInvisFoeM\"), GXGearCCRoleInvisFoeM, TEXT(\"CC docs/78 §5z-27: 右クリックのインビジブルの間の音が敵に届く距離 m（既定 8・8 より長くできない）\"), ECVF_Cheat);\n"
        "\tfloat GXGearCCRoleBlockGap = 0.25f;\n"
        "\tFAutoConsoleVariableRef CVarRoleBlockGap(TEXT(\"xgear.CCRoleBlockGap\"), GXGearCCRoleBlockGap, TEXT(\"CC docs/78 §5z-27: バリアが弾を止めた音の、同じバリアの間 秒（既定 0.25 = 連射でも 1 秒に 4 回まで）\"));\n"
        "\tint32 GXGearCCRoleBlockMax = 2;\n"
        "\tFAutoConsoleVariableRef CVarRoleBlockMax(TEXT(\"xgear.CCRoleBlockMax\"), GXGearCCRoleBlockMax, TEXT(\"CC docs/78 §5z-27: バリアが弾を止めた音を 0.5 秒の内に鳴らし始める数の上限（全部のバリア・既定 2）\"));\n"
        "\tfloat GXGearCCRoleLiftGap = 2.5f;\n"
        "\tFAutoConsoleVariableRef CVarRoleLiftGap(TEXT(\"xgear.CCRoleLiftGap\"), GXGearCCRoleLiftGap, TEXT(\"CC docs/78 §5z-27: 上昇の音を鳴らし直さない秒（既定 2.5・Ric「上昇の音が何度も鳴り直さないように」）\"));\n"
        "\tint32 GXGearCCRoleTest = 0;")
s = rep(s, "\tstruct FPrev { uint8 SB = 0; TWeakObjectPtr<AXGearCCPawn> BF; bool bInit = false; };",
        "\tstruct FPrev { uint8 SB = 0; TWeakObjectPtr<AXGearCCPawn> BF; bool bInit = false; bool bCloak = false; int8 CloakKind = 0; double CloakT = -99.0; };   // CloakKind 0 = 右クリック（インビジブル）/ 1 = F（ミラージュ）")
s = rep(s, "\tstruct FPend { double Due; ER R; };",
        "\t// 🔴 3 つ目の追記: 右クリック\n"
        "\tdouble GMirT[2] = { -99.0, -99.0 }; FVector GMirP[2] = { FVector::ZeroVector, FVector::ZeroVector };   // チームごとの最後のミラージュの湧き（世界の出来事が書く）\n"
        "\tTWeakObjectPtr<AXGearCCPawn> GMeRole;\n"
        "\tTMap<TWeakObjectPtr<const AXGearCCPawn>, double> GBlockLast;\n"
        "\tTArray<double> GBlockRecent;\n"
        "\tint32 GBlockSkipGap = 0, GBlockSkipMax = 0, GLiftSkip = 0;\n"
        "\tdouble GLastLiftT = -99.0;\n"
        "\tbool bGAlPrev = false, bGGracePrev = false;\n"
        "\tstruct FPend { double Due; ER R; };")
# ---- 止める口: 上昇の守り ----
s = rep(s, "\tInitRep();\n\tconst int32 M = RoleMode();\n\tif (M == 0 || i < 0 || i >= 256 || GRep[i] < 0) { return false; }",
        "\tInitRep();\n\tconst int32 M = RoleMode();\n"
        "\tif (M == 1 && i == int32(EId::FlyUp) && Have(ER::OpLift))\n"
        "\t{\n"
        "\t\t// 🔴 Ric「建物に近づいて自動で低空になる時に、上昇の音が何度も鳴り直さないようにする」= 上昇の音は前の上昇から xgear.CCRoleLiftGap 秒の内は鳴らさない\n"
        "\t\tconst UXGearCCSfxSynth* S0 = XGearCCSound::Sink();\n"
        "\t\tconst UWorld* W0 = S0 ? S0->GetWorld() : nullptr;\n"
        "\t\tconst double Nw = W0 ? W0->GetTimeSeconds() : 0.0;\n"
        "\t\tif (Nw - GLastLiftT < double(FMath::Max(0.f, GXGearCCRoleLiftGap))) { ++GLiftSkip; return true; }\n"
        "\t\tGLastLiftT = Nw;\n"
        "\t}\n"
        "\tif (M == 0 || i < 0 || i >= 256 || GRep[i] < 0) { return false; }")
# ---- 新しい口 ----
s = rep(s, "float XGearCCSound::MixHz(float A, float B)",
        "bool XGearCCSound::RoleSilenceLoop(int32 i)\n"
        "{\n"
        "\t// 🔴 3 つ目の追記: 前のループ（オペレーターの飛行 FlyLoop）= 口 1（新しい飛行のループが在る時）・2 で止める\n"
        "\tconst int32 M = RoleMode();\n"
        "\tif (M == 0 || i != int32(EId::FlyLoop)) { return false; }\n"
        "\tif (M == 1 && !Have(ER::OpFlight)) { return false; }\n"
        "\treturn true;\n"
        "}\n"
        "\n"
        "void XGearCCSound::NoteMirage(int32 Team, const FVector& C, double T)\n"
        "{\n"
        "\tconst int32 k = FMath::Clamp(Team, 0, 1);\n"
        "\tGMirT[k] = T; GMirP[k] = C;\n"
        "}\n"
        "\n"
        "void XGearCCSound::RoleBarrierBlock(UWorld* W, const AXGearCCPawn* P, const FVector& At)\n"
        "{\n"
        "\t// 🔴 3 つ目の追記（docs/78 §5z-27）: バリアが弾を止めた = 当たった位置から（見えている弾 = 見えの側の盾の当たりと同じ所で呼ぶ）。同じバリアは xgear.CCRoleBlockGap 秒の間・全部で 0.5 秒に xgear.CCRoleBlockMax 回まで\n"
        "\tif (!W || IsServerW(W) || !P || RoleMode() != 1) { return; }\n"
        "\tUXGearCCSfxSynth* S = XGearCCSound::Sink();\n"
        "\tif (!S) { return; }\n"
        "\tLoadRole(S);\n"
        "\tconst double Now = W->GetTimeSeconds();\n"
        "\tdouble& Last = GBlockLast.FindOrAdd(P, -99.0);\n"
        "\tif (Now - Last < double(FMath::Max(0.f, GXGearCCRoleBlockGap))) { ++GBlockSkipGap; return; }\n"
        "\tint32 Live = 0;\n"
        "\tfor (const double T : GBlockRecent) { if (Now - T < 0.5) { ++Live; } }\n"
        "\tif (Live >= FMath::Max(1, GXGearCCRoleBlockMax)) { ++GBlockSkipMax; return; }\n"
        "\tLast = Now;\n"
        "\tGBlockRecent.Add(Now);\n"
        "\tif (GBlockRecent.Num() > 16) { GBlockRecent.RemoveAt(0); }\n"
        "\tPlayRole(W, S, GMeRole.Get(), ER::DeBlock, &At, nullptr, 1.f, TEXT(\"バリアが弾を止めた\"));\n"
        "}\n"
        "\n"
        "float XGearCCSound::MixHz(float A, float B)")
# ---- TickRole: 自機を覚える・変わり目の記憶を捨てる所に右クリックの分 ----
s = rep(s, "\tLoadRole(S);\n\tconst double T1 = FPlatformTime::Seconds();",
        "\tLoadRole(S);\n\tGMeRole = Me;\n\tconst double T1 = FPlatformTime::Seconds();")
s = rep(s, "\t\tbGMfInit = false; bGUqInit = false; GScanMarkEnd = -1.f; bGFoundDone = true; GWarnNext = -1.0; bGMeZInit = false; bGMembPrev = false;\n\t\treturn;",
        "\t\tbGMfInit = false; bGUqInit = false; GScanMarkEnd = -1.f; bGFoundDone = true; GWarnNext = -1.0; bGMeZInit = false; bGMembPrev = false;\n"
        "\t\tbGAlPrev = false; bGGracePrev = false;   // 🔴 右クリック\n"
        "\t\treturn;")
# ---- 透明: 右クリック（インビジブル）と F（ミラージュ）を分ける ----
a0 = s.index("\t\tif (P->IsCloaked())\n\t\t{\n\t\t\tconst uint64 K = KeyOf(ER::JaCloak, P->GetUniqueID());")
a1 = s.index("\t\t\telse { ++GFoeCloakBlocked; }\n\t\t}\n", a0) + len("\t\t\telse { ++GFoeCloakBlocked; }\n\t\t}\n")
s = s[:a0] + (
    "\t\t// 🔴 3 つ目の追記（Ric 2026-12-09 の一問一答）: 透明 = 右クリック（インビジブル = RMB_invisible_loop_4）と F（ミラージュ = cloak_loop_2）。\n"
    "\t\t//    自機 = 持ち主だけの AltOn（右クリック）で分かる / ほか = 透明の入りの 1.0 秒の内に同じチームのミラージュの湧き（25 m の内）が在れば F（網に新しく配る値は無い）\n"
    "\t\tconst bool bCloak = P->IsCloaked();\n"
    "\t\tif (bCloak && !Pr.bCloak) { Pr.CloakKind = 0; Pr.CloakT = Now; }\n"
    "\t\tif (bCloak && !bMe && Pr.CloakKind == 0 && Now - Pr.CloakT < 1.0)\n"
    "\t\t{\n"
    "\t\t\tconst int32 Tk = FMath::Clamp(int32(P->Team), 0, 1);\n"
    "\t\t\tif (FMath::Abs(GMirT[Tk] - Pr.CloakT) < 1.0 && FVector::Dist(GMirP[Tk], Pp) < 2500.f) { Pr.CloakKind = 1; }\n"
    "\t\t}\n"
    "\t\tPr.bCloak = bCloak;\n"
    "\t\tif (bCloak)\n"
    "\t\t{\n"
    "\t\t\tconst bool bF = bMe ? (Me->NetSkill.AltOn == 0) : (Pr.CloakKind == 1);\n"
    "\t\t\tconst ER Rk = bF ? ER::JaCloak : ER::JaInvis;\n"
    "\t\t\tconst uint64 K = KeyOf(Rk, P->GetUniqueID());\n"
    "\t\t\tif (bMe) { Keep(K, Rk, Pp, Root, 1.f, true); }\n"
    "\t\t\telse if (bAlly) { Keep(K, Rk, Pp, Root, DistK(Pp, Lp, GRT[int32(Rk)].NearM, GRT[int32(Rk)].FarM), false); }\n"
    "\t\t\telse if (GXGearCCRoleCloakFoe != 0 && Me && XGearCCVfx::FoeSeen(W, P, Me->Team))\n"
    "\t\t\t{\n"
    "\t\t\t\t// 敵 = 見通しの内だけ・F = 15 m・−12 dB / 右クリック = 8 m・−18 dB（上限はコードで固定）\n"
    "\t\t\t\tconst float FoeM = bF ? FMath::Clamp(GXGearCCRoleCloakFoeM, 2.5f, 15.f) : FMath::Clamp(GXGearCCRoleInvisFoeM, 2.5f, 8.f);\n"
    "\t\t\t\tconst float FoeDb = bF ? FMath::Min(-12.f, GXGearCCRoleCloakFoeDb) : FMath::Min(-18.f, GXGearCCRoleInvisFoeDb);\n"
    "\t\t\t\tconst float Kf = DistK(Pp, Lp, 2.f, FoeM) * FMath::Pow(10.f, FoeDb / 20.f);\n"
    "\t\t\t\tif (Kf > 0.001f) { Keep(K, Rk, Pp, Root, Kf, false); ++GFoeCloakPlayed; }\n"
    "\t\t\t}\n"
    "\t\t\telse { ++GFoeCloakBlocked; }\n"
    "\t\t}\n"
    "\t\t// 🔴 3 つ目の追記: 回復されている本人 = 味方のサポートのリペアビームの相手が自機\n"
    "\t\tif (!bMe && bAlly && P->BeamAlly.Get() == Me && Me && !Me->bDead) { bHealed = true; }\n"
) + s[a1:]
s = rep(s, "\t// ---- 1. 機体ごと: 当てられた相手（サポート E）・アンカーを受けた機体（ディフェンダー F）・E の間・ビームの間・透明の間 ----",
        "\t// ---- 1. 機体ごと: 当てられた相手（サポート E）・アンカーを受けた機体（ディフェンダー F）・E の間・ビームの間・透明の間 ----\n"
        "\tbool bHealed = false;   // 🔴 3 つ目の追記: 回復されている本人")
# ---- 自機だけ: 回復のループ・飛行のループ・着地の点 ----
s = rep(s, "\t\tconst uint8 Mf = Me->NetSkill.MisfireSeq;",
        "\t\t// 🔴 3 つ目の追記: 回復ビーム（右クリック）= 回復している本人と、回復されている味方の本人の両方（それぞれ自機の周り・入り 0.05 秒 = 素早く・出て 0.25 秒で消える）\n"
        "\t\tconst AXGearCCPawn* Ba = Me->BeamAlly.Get();\n"
        "\t\tif ((Ba && !Ba->bDead) || bHealed) { Keep(KeyOf(ER::SuHeal, 0), ER::SuHeal, MeP, MeRoot, 1.f, true, false, 0.05f, 0.25f); }\n"
        "\t\t// 🔴 3 つ目の追記: オペレーターの右クリック = 飛んでいる間のループ（自機の位置）・着地の点を指した（飛行の猶予の間に指した瞬間 = 自動の降下が入った）\n"
        "\t\tif (Me->RoleIdx == 3 && Me->Move)\n"
        "\t\t{\n"
        "\t\t\tif (Me->Move->bFlying) { Keep(KeyOf(ER::OpFlight, 0), ER::OpFlight, MeP, MeRoot, 1.f, true, false, 0.15f, 0.30f); }\n"
        "\t\t\tconst bool bAl = Me->Move->bAutoLand && Me->Move->bFlying;\n"
        "\t\t\tif (bAl && !bGAlPrev && bGGracePrev) { PlayRole(W, S, Me, ER::OpMark, nullptr, MeRoot, 1.f, TEXT(\"着地の点を指した\")); }\n"
        "\t\t\tbGAlPrev = bAl;\n"
        "\t\t\tbGGracePrev = Me->Move->FlyGraceT > 0.f;\n"
        "\t\t}\n"
        "\t\tconst uint8 Mf = Me->NetSkill.MisfireSeq;")
# ---- ループを始める所: 回復のループは高さを ±1% ずらす（長く当てても同じ 5 秒の繰り返しに聞こえにくい・始める位置はもともと乱数）----
s = rep(s, "\t\t\t\tF.AC = AC;\n\t\t\t\tF.bSpawned = true;",
        "\t\t\t\tif (AC && F.R == ER::SuHeal) { AC->SetPitchMultiplier(1.f + (XGearCCSound::Rand01() * 2.f - 1.f) * 0.01f); }   // 🔴 3 つ目の追記: 繋ぎ直すたびに高さ ±1%（始める位置は乱数）\n"
        "\t\t\t\tF.AC = AC;\n\t\t\t\tF.bSpawned = true;")
# ---- 30 秒の行 ----
s = rep(s, "・札に出ないビット 4 だけ %d フレーム ｜ 透明の音", "・札に出ないビット 4 だけ %d フレーム・上昇を鳴らし直さなかった %d・バリアの音を間で %d・数で %d 見送った ｜ 透明の音")
s = rep(s, "GFoeDroneBlocked, GBit4Only, GFoeCloakPlayed", "GFoeDroneBlocked, GBit4Only, GLiftSkip, GBlockSkipGap, GBlockSkipMax, GFoeCloakPlayed")
save(n, s)

# ==== XGearCCSound.h ====
n = "XGearCCSound.h"
s = load(n)
s = ins_after(s, "bool IsImp(EId Id);                // 大事な音（名前の表）", [
    "bool RoleSilenceLoop(int32 i);     // 🔴 3 つ目の追記: 前のループ（飛行）を止めるか",
    "void NoteMirage(int32 Team, const FVector& C, double T);   // 世界の出来事: ミラージュの湧き（透明を右クリックと F に分ける）",
    "void RoleBarrierBlock(UWorld* W, const AXGearCCPawn* P, const FVector& At);   // 見えの側: バリアが弾を止めた（当たった位置）",
])
save(n, s)

# ==== XGearCCSound.cpp: 前の飛行のループを止める ====
n = "XGearCCSound.cpp"
s = load(n)
s = ins_after(s, "GLoopWant[int32(EId::FlyLoop)] = (bOn && Me && Me->Move && Me->Move->bFlying && !Me->bDead) ? 1.f : 0.f;", [
    "if (XGearCCSound::RoleSilenceLoop(int32(EId::FlyLoop))) { GLoopWant[int32(EId::FlyLoop)] = 0.f; }   // 🔴 3 つ目の追記（docs/78 §5z-27）: 新しい飛行のループが代わり",
])
save(n, s)

# ==== XGearCCSoundWorld.cpp: ミラージュの湧きを知らせる ====
n = "XGearCCSoundWorld.cpp"
s = load(n)
s = ins_after(s, "GMirageCool = Now + 3.0;", [
    "XGearCCSound::NoteMirage(A.Team, C, Now);   // 🔴 3 つ目の追記: 透明を右クリックと F に分ける（ほかの機体）",
])
save(n, s)

# ==== XGearCCCombatView.cpp: バリアが弾を止めた ====
n = "XGearCCCombatView.cpp"
s = load(n)
s = ins_after(s, "if (bShow) { XGearCCFx2::Impact(W, HitPos, HitN, T.Team, Ltv, T.Weapon, Surf, ShTeam, FMath::Min(bMineHit ? 1 : 2, ShCap)); }", [
    "if (bShow && P && Surf == XGearCCFx2::Shield) { XGearCCSound::RoleBarrierBlock(W, P, HitPos); }   // 🔴 3 つ目の追記（docs/78 §5z-27）: バリアが弾を止めた音（当たった位置・見えている弾だけ）",
])
save(n, s)

# ==== XGearCCGameMode.cpp: 撮るリグ allyskill（出荷の版に無い）====
n = "XGearCCGameMode.cpp"
s = load(n)
s = ins_after(s, 'UE_LOG(LogTemp, Warning, TEXT("[CC-VFX] リグ foeskill: 敵 %s・鍵 %s・役 %d・%.2f 秒 押す"), *Foe->GetName(), *Kq, Foe->RoleIdx, Foe->RigSkillUntil - GetWorld()->GetTimeSeconds());', [
    "}",
    'if (What.StartsWith(TEXT("allyskill:")) && Ally)',
    "{",
    "\t// 🔴 tune4 の 3 つ目の追記（右クリックの音の確かめ）: リグの味方の機体にスキルを押させる（回復される側 = 味方のサポートのリペアビームが自機へ）。allyskill:<q|e|f|alt>[:<役 0〜4>[:<押す秒>]]・狙い = 自機",
    "\tTArray<FString> Fa;",
    "\tWhat.ParseIntoArray(Fa, TEXT(\":\"), true);",
    "\tconst FString Ka = Fa.IsValidIndex(1) ? Fa[1].ToLower() : FString(TEXT(\"alt\"));",
    "\tif (Fa.IsValidIndex(2)) { const int32 Ra = FMath::Clamp(FCString::Atoi(*Fa[2]), 0, XGearCC::RoleCount() - 1); if (Ra != Ally->RoleIdx) { Ally->ApplyRole(Ra); if (Rules) { Rules->OnRoleChanged(Ally); } } }",
    "\tAlly->Sk.Ult = 100.f;",
    "\tAlly->Sk.EN = 100.f;",
    "\tAlly->RigAimPt = Me->GetActorLocation() + FVector(0.f, 0.f, 20.f); Ally->bRigAimSkill = true;",
    "\tAlly->RigSkillMask = (Ka == TEXT(\"q\")) ? 1 : (Ka == TEXT(\"e\")) ? 2 : (Ka == TEXT(\"f\")) ? 4 : 8;",
    "\tAlly->RigSkillUntil = GetWorld()->GetTimeSeconds() + (Fa.IsValidIndex(3) ? FCString::Atof(*Fa[3]) : 0.30f);",
    "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-VFX] リグ allyskill: 味方 %s・鍵 %s・役 %d・%.2f 秒 押す\"), *Ally->GetName(), *Ka, Ally->RoleIdx, Ally->RigSkillUntil - GetWorld()->GetTimeSeconds());",
], rel=-1)
save(n, s)
commit()
