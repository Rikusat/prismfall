# -*- coding: utf-8 -*-
"""p166 — K10（批評役 5 ラウンドの残り = HUD の外の物）を世界の側で直す 3 つの手。すべて見えだけ（試合の数・判定・複製は変えない）。
   ① F 軸「敵と味方を 1 秒で」: 機体の輪郭をチームの色で光らせる（Body の重ね描き = /Game/XGear/Materials/M_CC_TeamRim・体の材は触らない）。
      自機には付けない・描かないサーバーでは作らない・影分身も本物と同じ（見分けの手掛かりを渡さない）。
      切り替え xgear.CCTeamRim（1 = 既定 / 0 = 前の形）・強さ xgear.CCTeamRimK（1.2）。効果の層 xgear.CCFxLook 2 のときだけ（1・0 = 前の見え）。
   ② B 軸「倒したのが世界に写る」: 倒した相手の位置に「撃破」の印（割れて離れる菱形 + 名前・1.8 秒）。印を出せたフレームは中央下の板を出さない（2 度言わない）。
      画面の外・後ろなら前どおり中央下の板。切り替え xgear.CCHudKillMark（1 = 既定 / 0 = 前の板だけ）。HUD の UMG の版（xgear.CCHudLook 2）だけ。
   ③ G 軸「終盤・決着が世界で区切られる」: カメラの後処理で、終盤・延長 = 少し暖かく・彩度 ×1.08・周辺減光 +0.15 / 決着 = 彩度 ×0.45・周辺減光 +0.25。
      1.5 秒で移る。盤面は読める範囲（CLAUDE.md §2.1 = 計器は狂わせない）。切り替え xgear.CCPhaseGrade（1 = 既定 / 0 = 前の形）。xgear.CCFxLook 2 のときだけ。
   py -3 -X utf8 tools/look/cc_final/p166_k10_world.py"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def load(name):
    p = os.path.join(X, name)
    raw = open(p, "rb").read()
    return p, (b"\r\n" in raw), raw.decode("utf-8").replace("\r\n", "\n")


def rep(s, a, b, name):
    if s.count(a) != 1:
        raise SystemExit("🔴 %s: 錨が %d 個: %s" % (name, s.count(a), a[:100]))
    return s.replace(a, b)


PAWN_CVARS = '''// 🔴 段 7（K10 の F 軸・G 軸）: 見えだけの 2 つの口（試合の数・判定・複製は変えない）
static int32 GXGearCCTeamRim = 1;
static FAutoConsoleVariableRef CVarXGearCCTeamRim(TEXT("xgear.CCTeamRim"), GXGearCCTeamRim,
	TEXT("CC 段 7: 機体の輪郭をチームの色で光らせる（重ね描きの材 M_CC_TeamRim・自機には付けない・xgear.CCFxLook 2 のときだけ）。1 = 既定 / 0 = 前の形"));
static float GXGearCCTeamRimK = 1.2f;
static FAutoConsoleVariableRef CVarXGearCCTeamRimK(TEXT("xgear.CCTeamRimK"), GXGearCCTeamRimK, TEXT("CC 段 7: チームの縁の光の強さ（既定 1.2）"));
static int32 GXGearCCPhaseGrade = 1;
static FAutoConsoleVariableRef CVarXGearCCPhaseGrade(TEXT("xgear.CCPhaseGrade"), GXGearCCPhaseGrade,
	TEXT("CC 段 7: 終盤・延長・決着で画の色を区切る（カメラの後処理・1.5 秒で移る・xgear.CCFxLook 2 のときだけ）。1 = 既定 / 0 = 前の形"));
static UMaterialInterface* XGearCCTeamRimMat()
{
	static TWeakObjectPtr<UMaterialInterface> Cache;
	static bool bTried = false;
	if (!Cache.IsValid() && !bTried)
	{
		bTried = true;
		Cache = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/Materials/M_CC_TeamRim.M_CC_TeamRim"));
		UE_LOG(LogTemp, Warning, TEXT("[CC-LOOK] チームの縁の光の材: %s"), Cache.IsValid() ? TEXT("読めた（/Game/XGear/Materials/M_CC_TeamRim）") : TEXT("🔴 無い = 縁の光は出ない（content の工程 24_build_cc_team_rim.py）"));
	}
	return Cache.Get();
}

static int32 GXGearCCCamCollide = 1;'''

APPLY_RIM = '''	bLookApplied = true;   // 🔴 完成フェーズ 段 1 ④-1: 前は GameMode が居るときだけ真（居ない = 次の Tick で塗り直す）。設定は Cfg = 必ず在る
	// 🔴 段 7（K10 の F 軸）: 輪郭をチームの色で（重ね描き = 体の材は触らない）。自機には付けない・描かないサーバーでは作らない・影分身も同じ
	bTeamRimOn = WantTeamRim();
	if (Body && GetNetMode() != NM_DedicatedServer)
	{
		UMaterialInterface* Rim = bTeamRimOn ? XGearCCTeamRimMat() : nullptr;
		if (Rim)
		{
			if (!TeamRimMID || TeamRimMID->Parent != Rim) { TeamRimMID = UMaterialInstanceDynamic::Create(Rim, this); }
			TeamRimMID->SetVectorParameterValue(TEXT("TeamColor"), Col);
			TeamRimMID->SetScalarParameterValue(TEXT("Intensity"), GXGearCCTeamRimK);
			Body->SetOverlayMaterial(TeamRimMID);
		}
		else
		{
			Body->SetOverlayMaterial(nullptr);
		}
		static int32 RimLogN = 0;
		if (RimLogN < 40) { ++RimLogN; UE_LOG(LogTemp, Warning, TEXT("[CC-LOOK] チームの縁の光 %s: %s（色 %.2f %.2f %.2f）"), *GetName(), (Rim && bTeamRimOn) ? TEXT("付けた") : TEXT("付けない"), Col.R, Col.G, Col.B); }
	}
}

bool AXGearCCPawn::WantTeamRim() const
{
	return GXGearCCTeamRim != 0 && XGearCCCfg::FxLook() >= 2 && !IsLocallyControlled() && GetNetMode() != NM_DedicatedServer;
}
'''

PHASE = '''			XGearLook::ApplyCameraPP(Cam->PostProcessSettings, GetWorld());
			// 🔴 段 7（K10 の G 軸）: 終盤・延長・決着で画の色を区切る（見えだけ・盤面は読める範囲）。上の層が毎回書く値に掛ける = 積み上がらない
			float WantG = 0.f, WantE = 0.f;
			if (GXGearCCPhaseGrade != 0 && XGearCCCfg::FxLook() >= 2)
			{
				if (const AXGearCCGameState* Gp = AXGearCCGameState::Get(GetWorld()))
				{
					if (Gp->Phase == EXGearCCPhase::Endgame || Gp->Phase == EXGearCCPhase::Overtime) { WantG = 1.f; }
					else if (Gp->Phase == EXGearCCPhase::Ended) { WantE = 1.f; }
				}
			}
			PhaseGradeG = FMath::FInterpConstantTo(PhaseGradeG, WantG, DeltaSeconds, 1.f / 1.5f);
			PhaseGradeE = FMath::FInterpConstantTo(PhaseGradeE, WantE, DeltaSeconds, 1.f / 1.5f);
			FPostProcessSettings& Ps = Cam->PostProcessSettings;
			if (PhaseGradeG > 0.001f || PhaseGradeE > 0.001f)
			{
				const float Sat = FMath::Lerp(1.f, 1.08f, PhaseGradeG) * FMath::Lerp(1.f, 0.45f, PhaseGradeE);
				const FVector4 S0 = Ps.bOverride_ColorSaturation ? Ps.ColorSaturation : FVector4(1.f, 1.f, 1.f, 1.f);
				Ps.bOverride_ColorSaturation = true;
				Ps.ColorSaturation = FVector4(S0.X * Sat, S0.Y * Sat, S0.Z * Sat, S0.W);
				const float V0 = Ps.bOverride_VignetteIntensity ? Ps.VignetteIntensity : 0.4f;
				Ps.bOverride_VignetteIntensity = true;
				Ps.VignetteIntensity = V0 + 0.15f * PhaseGradeG + 0.25f * PhaseGradeE;
				Ps.bOverride_WhiteTemp = true;
				Ps.WhiteTemp = 6500.f + 600.f * PhaseGradeG;
			}
			else
			{
				Ps.bOverride_WhiteTemp = false;
			}
			const int32 PhaseNow = WantE > 0.5f ? 2 : (WantG > 0.5f ? 1 : 0);
			if (PhaseNow != PhaseGradeLogged)
			{
				PhaseGradeLogged = PhaseNow;
				UE_LOG(LogTemp, Warning, TEXT("[CC-LOOK] 相の色: %s（xgear.CCPhaseGrade %d・1.5 秒で移る）"), PhaseNow == 2 ? TEXT("決着 = 彩度 ×0.45・周辺減光 +0.25") : (PhaseNow == 1 ? TEXT("終盤 = 少し暖かく・彩度 ×1.08・周辺減光 +0.15") : TEXT("通常")), GXGearCCPhaseGrade);
			}
'''

KILL_MARK = '''			// 🔴 段 7（K10 の B 軸）: 倒した相手の位置に「撃破」の印（割れて離れる菱形 + 名前）。出せたフレームは中央下の板を出さない（2 度言わない）
			bLookKillAnchored = false;
			if (LookIsList() && GXGearCCHudKillMark != 0 && Me->KillFlashT > 0.f)
			{
				if (const AXGearCCGameState* GSk = AXGearCCGameState::Get(GetWorld()))
				{
					FString Vn;
					float Kt = -1.f;
					for (int32 i = GSk->KillFeed.Num() - 1; i >= 0; --i) { if (GSk->KillFeed[i].Killer == Me->NameTag && GSk->Now() - GSk->KillFeed[i].Time < 3.f) { Vn = GSk->KillFeed[i].Victim; Kt = GSk->Now() - GSk->KillFeed[i].Time; break; } }
					if (!Vn.IsEmpty() && Kt >= 0.f && Kt < 1.8f)
					{
						for (TActorIterator<AXGearCCPawn> Ik(GetWorld()); Ik; ++Ik)
						{
							const AXGearCCPawn* Vk = *Ik;
							if (!Vk || Vk == Me || !Vk->bDead || Vk->NameTag != Vn) { continue; }   // 倒れている機体だけ（全員に見える欄）= 分身の真偽の欄は読まない
							// 🔴 Ric の判定 docs/78 §5m-4: 見通しのある時だけ（状態の効果・撃破の効果と同じ物差し）。見通しが無ければ前どおり中央下の板
							if (Vk->Team != Me->Team && GXGearCCHudKillMarkLos != 0 && !XGearCCVfx::FoeSeen(GetWorld(), Vk, Me->Team)) { if (Kt < LookKillMarkLastKt) { ++LookKillMarkHiddenN; } LookKillMarkLastKt = Kt; break; }
							const FVector Sk = Project(Vk->GetActorLocation() + FVector(0.f, 0.f, 60.f));
							if (Sk.Z <= 0.f || Sk.X < W * 0.04f || Sk.X > W * 0.96f || Sk.Y < H * 0.08f || Sk.Y > H * 0.92f) { break; }
							const float Life = FMath::Clamp(Kt / 1.8f, 0.f, 1.f);
							const float Ak = 1.f - Life * Life;
							const float Pop = FMath::Min(1.f, Kt / 0.25f);
							const float Rk = H * (0.020f + 0.012f * Pop);
							const float Gk = Rk * 0.45f * Pop;   // 4 つの辺が外へ離れる（切り子が砕ける形 = docs/92 §6.3）
							const FLinearColor Kc(1.f, 0.72f, 0.45f, Ak), Kd(0.f, 0.f, 0.02f, 0.75f * Ak);
							for (int32 Pass = 0; Pass < 2; ++Pass)
							{
								const FLinearColor Cc = Pass == 0 ? Kd : Kc;
								const float Th = Pass == 0 ? 6.f : 3.f;
								DrawLine(Sk.X + Gk, Sk.Y - Rk - Gk, Sk.X + Rk + Gk, Sk.Y - Gk, Cc, Th);
								DrawLine(Sk.X + Rk + Gk, Sk.Y + Gk, Sk.X + Gk, Sk.Y + Rk + Gk, Cc, Th);
								DrawLine(Sk.X - Gk, Sk.Y + Rk + Gk, Sk.X - Rk - Gk, Sk.Y + Gk, Cc, Th);
								DrawLine(Sk.X - Rk - Gk, Sk.Y - Gk, Sk.X - Gk, Sk.Y - Rk - Gk, Cc, Th);
							}
							LookTextAt(Sk.X, Sk.Y - Rk - Gk - H * 0.045f, FString::Printf(TEXT("撃破  %s"), *Vn), Kc, 1.5f * H / 900.f, 1);
							bLookKillAnchored = true;
							if (Kt < LookKillMarkLastKt) { ++LookKillAnchoredN; UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] 撃破の印を相手の位置に出した（%s・画面 %.0f, %.0f・累計 %d・見通しが無くて板にした %d）"), *Vn, Sk.X, Sk.Y, LookKillAnchoredN, LookKillMarkHiddenN); }
							LookKillMarkLastKt = Kt;
							break;
						}
					}
					else
					{
						LookKillMarkLastKt = 99.f;
					}
				}
			}
			// 照準（画面の中央）と当たりの印（サーバーから届いた当たり = ClientHit）
			if (!Me->bDead)
			{
				const float Cx = W * 0.5f, Cy = H * 0.5f, Lr = H * 0.012f;'''


def main():
    jobs = []
    # ① ③ 機体
    p, crlf, s = load("XGearCCPawn.cpp")
    if "GXGearCCTeamRim" in s:
        print("もう当たっている")
        return 0
    n = "Pawn.cpp"
    s = rep(s, "static int32 GXGearCCCamCollide = 1;", PAWN_CVARS, n)
    if "Materials/MaterialInstanceDynamic.h" not in s:
        s = rep(s, "#include \"EngineUtils.h\"\n", "#include \"EngineUtils.h\"\n#include \"Materials/MaterialInstanceDynamic.h\"   // 段 7: チームの縁の光\n", n)
    s = rep(s, "\tbLookApplied = true;   // 🔴 完成フェーズ 段 1 ④-1: 前は GameMode が居るときだけ真（居ない = 次の Tick で塗り直す）。設定は Cfg = 必ず在る\n}\n", APPLY_RIM, n)
    s = rep(s, "\tTickSlopeStats(DeltaSeconds);\n\tTickFallLog(DeltaSeconds);\n",
            "\tif (bLookApplied && WantTeamRim() != bTeamRimOn) { ApplyTeamLook(); }   // 🔴 段 7: 縁の光の切り替え（xgear.CCTeamRim・CCFxLook）を試合の途中でも効かせる\n"
            "\tTickSlopeStats(DeltaSeconds);\n\tTickFallLog(DeltaSeconds);\n", n)
    s = rep(s, "\t\t\tXGearLook::ApplyCameraPP(Cam->PostProcessSettings, GetWorld());\n", PHASE, n)
    jobs.append((p, crlf, s))

    p, crlf, s = load("XGearCCPawn.h")
    n = "Pawn.h"
    s = rep(s, "\tUPROPERTY() TObjectPtr<UStaticMeshComponent> Body;\n",
            "\tUPROPERTY() TObjectPtr<UStaticMeshComponent> Body;\n"
            "\tUPROPERTY() TObjectPtr<class UMaterialInstanceDynamic> TeamRimMID;   // 段 7: チームの縁の光（重ね描き）\n"
            "\tbool bTeamRimOn = false;\n"
            "\tbool WantTeamRim() const;\n"
            "\tfloat PhaseGradeG = 0.f, PhaseGradeE = 0.f;   // 段 7: 相の色（終盤 / 決着）の効き 0〜1\n"
            "\tint32 PhaseGradeLogged = -1;\n", n)
    jobs.append((p, crlf, s))

    # ② HUD
    p, crlf, s = load("XGearCCHUD.cpp")
    n = "HUD.cpp"
    s = rep(s, "static int32 GXGearCCHudLosHi = 1;",
            "static int32 GXGearCCHudKillMark = 1;\n"
            "static FAutoConsoleVariableRef CVarXGearCCHudKillMark(TEXT(\"xgear.CCHudKillMark\"), GXGearCCHudKillMark,\n"
            "\tTEXT(\"CC 段 7（K10 の B 軸）: 倒した相手の位置に「撃破」の印（UMG の版だけ）。出せたフレームは中央下の板を出さない。1 = 既定 / 0 = 前の板だけ\"));\n"
            "static int32 GXGearCCHudKillMarkLos = 1;\n"
            "static FAutoConsoleVariableRef CVarXGearCCHudKillMarkLos(TEXT(\"xgear.CCHudKillMarkLos\"), GXGearCCHudKillMarkLos,\n"
            "\tTEXT(\"CC 段 7（Ric の判定 §5m-4）: 撃破の印を相手の位置に出すのは見通しのある時だけ。1 = 既定 / 0 = 見通しを見ない（陰性対照）\"));\n"
            "static int32 GXGearCCHudLosHi = 1;", n)
    if "#include \"XGearCCVfx.h\"" not in s:
        s = rep(s, "#include \"XGearCCHUD.h\"\n", "#include \"XGearCCHUD.h\"\n#include \"XGearCCVfx.h\"   // 段 7: 見通しの物差し（FoeSeen）\n", n)
    s = rep(s, "\t\t\t// 照準（画面の中央）と当たりの印（サーバーから届いた当たり = ClientHit）\n\t\t\tif (!Me->bDead)\n\t\t\t{\n\t\t\t\tconst float Cx = W * 0.5f, Cy = H * 0.5f, Lr = H * 0.012f;", KILL_MARK, n)
    s = rep(s, "\t\t\t\t\t\tif (LookIsList())\n\t\t\t\t\t\t{\n\t\t\t\t\t\t\tconst float Wk2 = LookTextW(Kn, Sk);",
            "\t\t\t\t\t\tif (LookIsList() && bLookKillAnchored) { }   // 🔴 段 7: 相手の位置に出した（2 度言わない）\n"
            "\t\t\t\t\t\telse if (LookIsList())\n\t\t\t\t\t\t{\n\t\t\t\t\t\t\tconst float Wk2 = LookTextW(Kn, Sk);", n)
    jobs.append((p, crlf, s))

    p, crlf, s = load("XGearCCHUD.h")
    s = rep(s, "\tbool bLookHitAtTarget = false;",
            "\tbool bLookKillAnchored = false;     // 段 7: このフレーム、撃破の印を相手の位置に出した\n"
            "\tint32 LookKillAnchoredN = 0, LookKillMarkHiddenN = 0;\n"
            "\tfloat LookKillMarkLastKt = 99.f;\n"
            "\tbool bLookHitAtTarget = false;", "HUD.h")
    jobs.append((p, crlf, s))

    for p, crlf, s in jobs:
        if crlf:
            s = s.replace("\n", "\r\n")
        open(p, "wb").write(s.encode("utf-8"))
        print("ok", os.path.basename(p))
    return 0


if __name__ == "__main__":
    sys.exit(main())
