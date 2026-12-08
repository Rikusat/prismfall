# -*- coding: utf-8 -*-
# tune2 ビルド C:
#   ① 置けない所で Q（サポートの加速パネル）を押した時の合図 = 短い音（今ある ui_deny・自機から）+ スキルの枠の小さな揺れ 160 ms（本人だけ・xgear.CCHudDenyFx）
#   ② ジャマーを 1 つ上げる = 分身の撃つ量 + 0.15（通常 0.5 → 0.65・奥の手 0.6 → 0.75）。xgear.CCTuneB のビット 4（既定 3 → 7・xgear.CCTune の 128 が入の時だけ）
#   ③ 戻しの行に「踏み直しの中で進む壁に押された刻み」の証拠（wave=）
#   ④ 試しの口: xgear.CCRigPanelReject（規則が加速パネルを退ける）・xgear.CCRigPlaceHatch（人の機体を落とし口の上へ置く）
import tp

# ───────── XGearCCTuning.h
n = "XGearCCTuning.h"
s = tp.load(n)
s = tp.ins_after(s, "constexpr float CloneUltShotK = 0.6f;", [
    "// 🔴 tune2（docs/78 §5z-19・Ric「ジャマーを 1 つだけ上げて比べる」）: 分身の撃つ量を 1 段上げる = 通常 0.5 → 0.65・奥の手 0.6 → 0.75（本物より弱い、は残す）。xgear.CCTuneB のビット 4",
    "constexpr float CloneShotUp = 0.15f;",
])
tp.save(n, s)

# ───────── XGearCCCfg
n = "XGearCCCfg.cpp"
s = tp.load(n)
s = tp.rep(s, "static int32 GXGearCCTuneB = 3;", "static int32 GXGearCCTuneB = 7;   /* 🔴 tune2: 4 = ジャマーの分身の撃つ量 + 0.15（3 = tune1 の最後の形）*/")
s = tp.rep(s, "1 = 衛星攻撃 v2（予告 2 秒・散らす）/ 2 = 巡回する分身。既定 3\"), ECVF_Cheat);",
           "1 = 衛星攻撃 v2（予告 2 秒・散らす）/ 2 = 巡回する分身 / 4 = ジャマーの分身の撃つ量 + 0.15（tune2）。既定 7\"), ECVF_Cheat);")
s = tp.ins_after(s, "int32 TuneB() { return GXGearCCTuneB; }", [
    "// 🔴 tune2: 分身の弾の倍率（本物 × これ）。ビットが切 = 前の式と同じ値（+ 0 = 同じ種の一致を崩さない）。数の上書き = xgear.CC5tP CloneShotK= / CloneUltShotK=",
    "float CloneShotKOf(int32 TuneBits, bool bUlt)",
    "{",
    "\tconst float Up = ((TuneBits & 128) != 0 && (GXGearCCTuneB & 4) != 0) ? XGearCC::Tune::CloneShotUp : 0.f;",
    "\tif (Up <= 0.f) { return bUlt ? AltP(TEXT(\"CloneUltShotK\"), XGearCC::Tune::CloneUltShotK) : AltP(TEXT(\"CloneShotK\"), XGearCC::Alt::CloneShotK); }",
    "\treturn bUlt ? AltP(TEXT(\"CloneUltShotK\"), XGearCC::Tune::CloneUltShotK + Up) : AltP(TEXT(\"CloneShotK\"), XGearCC::Alt::CloneShotK + Up);",
    "}",
])
s = tp.ins_after(s, "int32 NetWarmFrames() { return GXGearCCNetWarmFrames; }", [
    "// 🔴 tune2（docs/78 §5z-19）: 置けない所で Q を押した時の HUD の小さな反応（0 = 無し / 1 = 置けない Q だけ = 既定 / 2 = 「使えない」の音が鳴る時は全部）",
    "static int32 GXGearCCHudDenyFx = 1;",
    "static FAutoConsoleVariableRef CVarXGearCCHudDenyFx(TEXT(\"xgear.CCHudDenyFx\"), GXGearCCHudDenyFx, TEXT(\"CC HUD（tune2）: 押せなかった時のスキルの枠の小さな揺れ 160 ms。0 = 無し（音も鳴らさない = 前）/ 1 = 置けない所の Q だけ（既定）/ 2 = 「使えない」の音が鳴る時は全部\"));",
    "int32 HudDenyFx() { return GXGearCCHudDenyFx; }",
    "#if !UE_BUILD_SHIPPING",
    "static int32 GXGearCCRigPanelReject = 0;",
    "static FAutoConsoleVariableRef CVarXGearCCRigPanelReject(TEXT(\"xgear.CCRigPanelReject\"), GXGearCCRigPanelReject, TEXT(\"CC test rig (tune2): 1 = the rules reject every speed-pad placement (witness for the server-side reject cue)\"), ECVF_Cheat);",
    "bool RigPanelReject() { return GXGearCCRigPanelReject != 0; }",
    "static float GXGearCCRigPlaceHatch = 0.f;",
    "static FAutoConsoleVariableRef CVarXGearCCRigPlaceHatch(TEXT(\"xgear.CCRigPlaceHatch\"), GXGearCCRigPlaceHatch, TEXT(\"CC test rig (tune2): every N match seconds (+0.30 s) place player-controlled pawns on drop hatch 0 (0 = off)\"), ECVF_Cheat);",
    "float RigPlaceHatchSec() { return GXGearCCRigPlaceHatch; }",
    "#else",
    "bool RigPanelReject() { return false; }",
    "float RigPlaceHatchSec() { return 0.f; }",
    "#endif",
])
tp.save(n, s)
n = "XGearCCCfg.h"
s = tp.load(n)
s = tp.ins_after(s, "int32 NetWarmFrames();", [
    "float CloneShotKOf(int32 TuneBits, bool bUlt);   // 🔴 tune2: 分身の弾の倍率（xgear.CCTuneB のビット 4 で + 0.15）",
    "int32 HudDenyFx();                  // 🔴 tune2: 置けない Q の合図（xgear.CCHudDenyFx・0 無し / 1 置けない Q だけ / 2 全部）",
    "bool RigPanelReject();              // 試しの口（tune2）",
    "float RigPlaceHatchSec();           // 試しの口（tune2）",
])
tp.save(n, s)

# ───────── 分身の弾の倍率
n = "XGearCCCombat.cpp"
s = tp.load(n)
s = tp.rep(s, "const float K = XGearCCCfg::AltP(TEXT(\"CloneShotK\"), Alt::CloneShotK);", "const float K = XGearCCCfg::CloneShotKOf(RTune, false);   // 🔴 tune2")
s = tp.rep(s, "Pr.DmgK = ((RTune & 16) != 0 && D->bDecoyUlt) ? XGearCCCfg::AltP(TEXT(\"CloneUltShotK\"), Tune::CloneUltShotK) : K;",
           "Pr.DmgK = ((RTune & 16) != 0 && D->bDecoyUlt) ? XGearCCCfg::CloneShotKOf(RTune, true) : K;")
tp.save(n, s)
n = "XGearCCSkills.cpp"
s = tp.load(n)
s = tp.rep(s, "const float K = D->bDecoyUlt ? XGearCCCfg::AltP(TEXT(\"CloneUltShotK\"), Tune::CloneUltShotK) : XGearCCCfg::AltP(TEXT(\"CloneShotK\"), Alt::CloneShotK);",
           "const float K = XGearCCCfg::CloneShotKOf(RTune, D->bDecoyUlt);   // 🔴 tune2")
s = tp.rep(s, "else if (bV2 && bTestPanelReject) { Why = TEXT(\"台本の口\"); }", "else if (bV2 && (bTestPanelReject || XGearCCCfg::RigPanelReject())) { Why = TEXT(\"台本の口\"); }")
s = tp.ins_before(s, "// ---- 試し（台本 12 = 形 A の飛行・空洞の上）: 30 秒ごとに", [
    "// ---- 試しの口（tune2・xgear.CCRigPlaceHatch）: N 秒ごと（+ 0.30 秒）に、人の機体を落とし口 0 の上へ置く = 「置けない所で Q」の手元の合図の証人 ----",
    "if (XGearCCCfg::RigPlaceHatchSec() > 0.f && InPlay() && XGearCCExt::NumHatches() > 0 && GS->Elapsed() >= 0.30f)",
    "{",
    "\tstatic int32 RigHatchPh = -1;",
    "\tconst int32 CycH = FMath::FloorToInt((GS->Elapsed() - 0.30f) / XGearCCCfg::RigPlaceHatchSec());",
    "\tFVector2D Hc = FVector2D::ZeroVector; float HzT = 0.f, HzF = 0.f, HSz = 0.f;",
    "\tif (CycH != RigHatchPh && XGearCCExt::GetHatch(0, Hc, HzT, HzF, HSz))",
    "\t{",
    "\t\tRigHatchPh = CycH;",
    "\t\tfor (TActorIterator<AXGearCCPawn> It(W); It; ++It)",
    "\t\t{",
    "\t\t\tif (!It->IsPlayerControlled() || It->bDead || !It->Move || It->MaxHP <= 0.f) { continue; }",
    "\t\t\tIt->PlaceAt(Hc, 0.f);",
    "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 試しの口: %s を落とし口 %s の上へ置いた（盤面 %.1f, %.1f・xgear.CCRigPlaceHatch）\"), MatchT(), *It->GetName(), *XGearCCExt::HatchName(0), Hc.X, Hc.Y);",
    "\t\t}",
    "\t}",
    "}",
])
tp.save(n, s)

# ───────── 戻しの行: 進む壁の証拠
n = "XGearCCMovement.h"
s = tp.load(n)
s = tp.ins_after(s, "float ClockS = 0.f;                     // 予測の時計（CliDiagClock）", [
    "int32 WavePush = 0;                     // 🔴 tune2: 踏み直しの中で進む壁に押し出された刻み（相手か味方の壁が届いた = サーバーが決めた動き）",
])
tp.save(n, s)
n = "XGearCCMovement.cpp"
s = tp.load(n)
s = tp.ins_after(s, "const int32 CzPush0 = PushSteps;", ["const int64 CzWave0 = WavePushSteps;   // 🔴 tune2"])
s = tp.ins_after(s, "Cz.PushReplay = PushSteps - CzPush0; Cz.Replayed = Rest.Num(); Cz.ShiftCm = OutShiftCm;", ["Cz.WavePush = int32(WavePushSteps - CzWave0);"])
tp.save(n, s)
n = "XGearCCPawn.cpp"
s = tp.load(n)
s = tp.rep(s, " hitch=%.0f/%.2f drop=%d spd=%.2f/%.2f dz=%.1f prev=%u clk=%.2f\"),", " hitch=%.0f/%.2f drop=%d spd=%.2f/%.2f dz=%.1f prev=%u clk=%.2f wave=%d\"),")
s = tp.rep(s, "Cz.HitchMs, Cz.HitchAgeS, Cz.DropIn, Cz.SpdMine, Cz.SpdSrv, Cz.ErrZCm, Cz.PrevSeq, Cz.ClockS);", "Cz.HitchMs, Cz.HitchAgeS, Cz.DropIn, Cz.SpdMine, Cz.SpdSrv, Cz.ErrZCm, Cz.PrevSeq, Cz.ClockS, Cz.WavePush);")
tp.save(n, s)

# ───────── HUD: 置けない Q の合図
n = "XGearCCHUD.h"
s = tp.load(n)
s = tp.ins_after(s, "int32 SndDenyUse[3] = { 0, 0, 0 };", [
    "// 🔴 tune2（docs/78 §5z-19）: 置けない所で Q（サポートの加速パネル）を押した時の合図。手元だけ・1 回の押しに 1 回",
    "float DenyFxAt[3] = { -10.f, -10.f, -10.f };   // スキルの枠の揺れの始まり（世界の時計）",
    "int32 PanChkStage = 0;                          // 0 = 無し / 1 = 手元の運動が受けたかを待つ / 2 = サーバーが置いたかを待つ",
    "float PanChkAt = -1.f, PanChkAt2 = -1.f;",
    "int32 PanChkStarts = 0, PanChkUse = 0, HudPrevPanStarts = 0;",
    "int32 PanQPress = 0, PanDenyLocal = 0, PanDenySrv = 0, PanOk = 0, PanCueLogged = 0;   // 証人",
])
tp.save(n, s)

n = "XGearCCHUD.cpp"
s = tp.load(n)
s = tp.rep(s, "\t\t\t\tif (bDeny) { SndDenyAt[k] = Now + ((!bLocked && Rem > 0.f && Rem < 0.35f) ? 0.35f : 0.15f); SndDenyUse[k] = UseNow[k]; }\n",
           "\t\t\t\tif (bDeny) { SndDenyAt[k] = Now + ((!bLocked && Rem > 0.f && Rem < 0.35f) ? 0.35f : 0.15f); SndDenyUse[k] = UseNow[k]; }\n"
           "\t\t\t\t// 🔴 tune2（docs/78 §5z-19）: サポートの Q = 加速パネル。再使用が明けていて押した = 手元の運動が受けたか（60 ms 後）→ サーバーが置いたか（450 ms 後）を見て、置けなければ合図\n"
           "\t\t\t\telse if (k == 0 && Me->RoleIdx == 2 && bT32s && GsTune && (GsTune->TuneBits() & 128) != 0 && XGearCCCfg::HudDenyFx() != 0)\n"
           "\t\t\t\t{\n"
           "\t\t\t\t\tPanChkStage = 1; PanChkAt = Now + 0.06f; PanChkAt2 = Now + 0.45f; PanChkStarts = HudPrevPanStarts; PanChkUse = UseNow[0]; ++PanQPress;\n"
           "\t\t\t\t}\n")
s = tp.rep(s, "\t\t\t\tif (!bUsed) { Play(EId::UiDeny, 1.f, nullptr, FOld::None()); }\n",
           "\t\t\t\tif (!bUsed) { Play(EId::UiDeny, 1.f, nullptr, FOld::None()); if (XGearCCCfg::HudDenyFx() >= 2) { DenyFxAt[k] = Now; } }\n")
# 押しの後の確かめ（for の後・同じ if の中）
old = "\t\t\t\tSndDenyAt[k] = -1.f;\n\t\t\t}\n\t\t}\n"
new = ("\t\t\t\tSndDenyAt[k] = -1.f;\n\t\t\t}\n\t\t}\n"
       "\t\t// 🔴 tune2: 置けない Q の合図（1 回の押しに 1 回）。音 = 今ある「使えない」の音（自機から）・見え = スキルの枠の揺れ（HUDLook）\n"
       "\t\tif (PanChkStage != 0)\n"
       "\t\t{\n"
       "\t\t\tauto PanCue = [&](bool bLocal)\n"
       "\t\t\t{\n"
       "\t\t\t\tPlay(EId::UiDeny, 1.f, nullptr, FOld::None());\n"
       "\t\t\t\tDenyFxAt[0] = Now;\n"
       "\t\t\t\tif (bLocal) { ++PanDenyLocal; } else { ++PanDenySrv; }\n"
       "\t\t\t\tPanChkStage = 0;\n"
       "\t\t\t\tif (PanCueLogged < 60) { ++PanCueLogged; UE_LOG(LogTemp, Warning, TEXT(\"[CC-HUD] 置けない Q の合図（%s）｜ 累計: 押した %d・合図 手元 %d・サーバー %d・置けた %d\"), bLocal ? TEXT(\"手元の運動が受けなかった = 落とし口の上・橋の倒れる先・宙\") : TEXT(\"サーバーの規則が退けた\"), PanQPress, PanDenyLocal, PanDenySrv, PanOk); }\n"
       "\t\t\t};\n"
       "\t\t\tif (UseNow[0] != PanChkUse)\n"
       "\t\t\t{\n"
       "\t\t\t\t++PanOk; PanChkStage = 0;\n"
       "\t\t\t\tif (PanCueLogged < 60) { ++PanCueLogged; UE_LOG(LogTemp, Warning, TEXT(\"[CC-HUD] Q の加速パネル: 置けた（合図なし）｜ 累計: 押した %d・合図 手元 %d・サーバー %d・置けた %d\"), PanQPress, PanDenyLocal, PanDenySrv, PanOk); }\n"
       "\t\t\t}\n"
       "\t\t\telse if (PanChkStage == 1 && Now >= PanChkAt) { if (Me->Move->PanStarts == PanChkStarts) { PanCue(true); } else { PanChkStage = 2; } }\n"
       "\t\t\telse if (PanChkStage == 2 && Now >= PanChkAt2) { PanCue(false); }\n"
       "\t\t}\n"
       "\t\tHudPrevPanStarts = Me->Move->PanStarts;\n")
s = tp.rep(s, old, new)
tp.save(n, s)

n = "XGearCCHUDLook.cpp"
s = tp.load(n)
s = tp.sub_line(s, "const float Xc = G5 ? (bAlt5 ? W * 0.331f : W * 0.340f) + float(k) * Pitch : W * 0.5f + (float(k) - 0.5f * float(NSl - 1)) * Pitch, Xs = Xc - S * 0.5f;",
                "const float Xc = G5 ?", "const float Xc0 = G5 ?")
s = tp.sub_line(s, "const float Xc0 = G5 ? (bAlt5 ? W * 0.331f : W * 0.340f) + float(k) * Pitch : W * 0.5f + (float(k) - 0.5f * float(NSl - 1)) * Pitch, Xs = Xc - S * 0.5f;",
                ", Xs = Xc - S * 0.5f;", ";")
s = tp.ins_after(s, "const float Xc0 = G5 ? (bAlt5 ? W * 0.331f : W * 0.340f) + float(k) * Pitch : W * 0.5f + (float(k) - 0.5f * float(NSl - 1)) * Pitch;", [
    "// 🔴 tune2（docs/78 §5z-19）: 押せなかった枠の小さな揺れ = 160 ms・左右に 2 往復して減速で止まる（位置 + 赤い被せ = 透明度だけで見せない）",
    "float DenyU = -1.f;",
    "if (k < 3 && XGearCCCfg::HudDenyFx() != 0 && GetWorld()) { const float Ago = GetWorld()->GetTimeSeconds() - DenyFxAt[k]; if (Ago >= 0.f && Ago < 0.16f) { DenyU = Ago / 0.16f; } }",
    "const float Xc = Xc0 + ((DenyU >= 0.f) ? S * 0.07f * FMath::Sin(DenyU * 12.566f) * FMath::Square(1.f - DenyU) : 0.f), Xs = Xc - S * 0.5f;",
])
s = tp.ins_after(s, "LSkill(Xs, Ys, S, bArt ? FName(*ArtId) : NAME_None, (!bReady && CdK > 0.f) ? CdK : 0.f, bReady ? 1.f : 0.f, Flash, Dim, Sweep, bUltReady ? 1.f : 0.f);", [
    "if (DenyU >= 0.f) { LTile(Canvas, Xs, Ys, S, S, FLinearColor(1.f, 0.22f, 0.18f, 0.38f * FMath::Square(1.f - DenyU))); }   // 🔴 tune2: 押せなかった",
])
tp.save(n, s)

# 試しの口の直し: 決着の前に倒した人の機体が、延長で復帰しないように、N 秒目から後は生きていれば倒し続ける
n = "XGearCCRules.cpp"
s = tp.load(n)
s = tp.rep(s, "if (GXGearCCRigKillHumanAt > 0.f && !GXGearCCRigKillHumanDone && MatchT() >= GXGearCCRigKillHumanAt)", "if (GXGearCCRigKillHumanAt > 0.f && MatchT() >= GXGearCCRigKillHumanAt)")
tp.save(n, s)
tp.commit()
print("p_c OK")
