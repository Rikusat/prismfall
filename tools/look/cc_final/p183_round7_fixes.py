# -*- coding: utf-8 -*-
"""p183 — 批評役 6 ラウンド目の共通の指摘の直し（1 回だけ = STATE [S7-9] の止める線）と、枚の撮り方の直し。
   見えの直し（HUD の UMG の版だけ・見えだけ）:
     ① 時計を大きく（補足の字の 2 倍以上 = 点検 1。3 人とも ×）: 1.9 → 2.4
     ② コアの方向の印（3 人とも A 軸の「下げている物」= どちらへ走るかが読めない）: コアの外に居る間、コアの位置（画面の外なら端）に小さい菱形 +「コア 120 m」。
        色 = 持ち主の相対色・争奪は琥珀・中立は白。切り替え xgear.CCHudCoreMark（1 = 既定 / 0 = 前の形）
     ③ 撃破の印を読める太さに（細い 4 本線と小さい字が白い結晶に沈む）: 線を太く・菱形を大きく・字 1.5 → 1.9 + 暗い下地
   撮り方の直し（リグだけ）:
     ④ 同じ瞬間に「前の見え」（段 7 の世界の側の 3 つ = 縁の光・撃破の印・相の色 を切った版）も撮る = p_<名前>。
        6 ラウンド目は前と今が別の試合の枚 = 場面の違い（敵が写るか）が点に混ざった。
        相の色は 1.5 秒で移る = リグの間だけ即時に切り替える口 xgear.CCPhaseGradeSnap（リグが入れて戻す）
   py -3 -X utf8 tools/look/cc_final/p183_round7_fixes.py"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def rep(s, a, b, name):
    if s.count(a) != 1:
        raise SystemExit("🔴 %s: 錨が %d 個: %s" % (name, s.count(a), a[:100]))
    return s.replace(a, b)


CORE_MARK = '''			// 🔴 p183（批評役 6 ラウンド目・A 軸）: コアの方向の印。コアの外に居る間、コアの位置（画面の外なら端）に小さい菱形と距離
			if (LookIsList() && GXGearCCHudCoreMark != 0 && CCB && !Me->bDead && Me->MaxHP > 0.f)
			{
				const float CoreDistM = float(Me->MapXY().Size());
				if (CoreDistM > CCB->ZoneRM + 4.f)
				{
					float Zc = 0.f;
					if (!Me->InteriorFloorZM(Zc)) { Zc = 0.f; }
					const FVector CoreW = UXGearCCBoard::MapToWorld(FVector2D::ZeroVector, (Zc + 6.f) * 100.f);
					const AXGearCCGameState* GSc = AXGearCCGameState::Get(GetWorld());
					const int32 OwnC = GSc ? int32(GSc->CoreOwner) : -1;
					FLinearColor Mc = (GSc && GSc->bCoreContested) ? FLinearColor(1.f, 0.78f, 0.28f, 1.f) : (OwnC >= 0 ? XGearCCCfg::TeamColor(OwnC, Me->Team) : FLinearColor(0.92f, 0.94f, 1.f, 1.f));
					Mc.A = 0.92f;
					const FVector Sc0 = Project(CoreW);
					float Mx = Sc0.X, My = Sc0.Y;
					if (Sc0.Z > 0.f) { Mx = FMath::Clamp(Mx, W * 0.07f, W * 0.93f); My = FMath::Clamp(My, H * 0.17f, H * 0.78f); }
					else
					{
						// カメラの後ろ = 左右の端へ（カメラの向きに対するコアの向き）
						FVector CamPc = FVector::ZeroVector; FRotator CamRc = FRotator::ZeroRotator;
						if (PlayerOwner) { PlayerOwner->GetPlayerViewPoint(CamPc, CamRc); }
						const float RelYaw = FRotator::NormalizeAxis(float((CoreW - CamPc).GetSafeNormal2D().Rotation().Yaw) - float(CamRc.Yaw));
						Mx = (RelYaw >= 0.f) ? W * 0.93f : W * 0.07f; My = H * 0.50f;
					}
					const float Rm = H * 0.011f;
					const FLinearColor Md(0.f, 0.f, 0.02f, 0.75f);
					for (int32 Pass = 0; Pass < 2; ++Pass)
					{
						const FLinearColor Cm = Pass == 0 ? Md : Mc;
						const float Tm = Pass == 0 ? 5.f : 2.5f;
						DrawLine(Mx, My - Rm, Mx + Rm, My, Cm, Tm); DrawLine(Mx + Rm, My, Mx, My + Rm, Cm, Tm);
						DrawLine(Mx, My + Rm, Mx - Rm, My, Cm, Tm); DrawLine(Mx - Rm, My, Mx, My - Rm, Cm, Tm);
					}
					LookTextAt(Mx, My + Rm + H * 0.004f, FString::Printf(TEXT("コア %d m"), FMath::RoundToInt(CoreDistM)), Mc, 1.15f * H / 900.f, 1);
				}
			}
'''

KILL_ANCHOR = "\t\t\t// 🔴 段 7（K10 の B 軸）: 倒した相手の位置に「撃破」の印"

RIG_OLD_A = '''			case 1: ShotPrevCv[0] = GetCv(TEXT("xgear.CCHudLook")); ShotPrevCv[1] = GetCv(TEXT("xgear.CCFxLook")); ShotPrevCv[2] = GetCv(TEXT("xgear.CCHud"));   // 撮る前の値を控える
'''
RIG_NEW_A = '''			case 1: ShotPrevCv[0] = GetCv(TEXT("xgear.CCHudLook")); ShotPrevCv[1] = GetCv(TEXT("xgear.CCFxLook")); ShotPrevCv[2] = GetCv(TEXT("xgear.CCHud"));   // 撮る前の値を控える
			        ShotPrevCv[3] = GetCv(TEXT("xgear.CCTeamRim")); ShotPrevCv[4] = GetCv(TEXT("xgear.CCHudKillMark")); ShotPrevCv[5] = GetCv(TEXT("xgear.CCPhaseGrade"));
'''
RIG_OLD_B = '''			case 5: SetCv(TEXT("xgear.CCHudLook"), 2); SetCv(TEXT("xgear.CCFxLook"), 2); break;
			case 6: break;                                                  // UMG のウィジェットが一覧を受け取る 1 フレームを待つ
			case 7: FlowShot(*(FString(TEXT("d_")) + ShotName)); break;   // UMG と UI 用の材の版 + Niagara
			case 8: SetCv(TEXT("xgear.CCHud"), 0); break;
			case 9: break;
			case 10: FlowShot(*(FString(TEXT("c_")) + ShotName)); break;  // HUD なし（わざと崩した版）
			default: SetCv(TEXT("xgear.CCHudLook"), ShotPrevCv[0]); SetCv(TEXT("xgear.CCFxLook"), ShotPrevCv[1]); SetCv(TEXT("xgear.CCHud"), ShotPrevCv[2]); break;   // 撮る前の値へ戻す
			}
			ShotStep = ShotStep >= 11 ? 0 : ShotStep + 1;
'''
RIG_NEW_B = '''			case 5: SetCv(TEXT("xgear.CCHudLook"), 2); SetCv(TEXT("xgear.CCFxLook"), 2);
			        // 🔴 p183: 同じ瞬間の「前の見え」= 段 7 の世界の側の 3 つ（縁の光・撃破の印・相の色）を切った版。相の色はリグの間だけ即時に切り替える
			        SetCv(TEXT("xgear.CCPhaseGradeSnap"), 1); SetCv(TEXT("xgear.CCTeamRim"), 0); SetCv(TEXT("xgear.CCHudKillMark"), 0); SetCv(TEXT("xgear.CCPhaseGrade"), 0); break;
			case 6: break;                                                  // UMG のウィジェットが一覧を受け取る・縁の光が外れる 1 フレームを待つ
			case 7: FlowShot(*(FString(TEXT("p_")) + ShotName)); break;   // 前の見え（UMG + Niagara・段 7 の 3 つなし）
			case 8: SetCv(TEXT("xgear.CCTeamRim"), ShotPrevCv[3]); SetCv(TEXT("xgear.CCHudKillMark"), ShotPrevCv[4]); SetCv(TEXT("xgear.CCPhaseGrade"), ShotPrevCv[5]); break;
			case 9: break;                                                  // 縁の光が付く 1 フレーム
			case 10: break;
			case 11: FlowShot(*(FString(TEXT("d_")) + ShotName)); break;  // 今の見え（UMG と UI 用の材の版 + Niagara + 段 7 の 3 つ）
			case 12: SetCv(TEXT("xgear.CCHud"), 0); break;
			case 13: break;
			case 14: FlowShot(*(FString(TEXT("c_")) + ShotName)); break;  // HUD なし（わざと崩した版）
			default: SetCv(TEXT("xgear.CCHudLook"), ShotPrevCv[0]); SetCv(TEXT("xgear.CCFxLook"), ShotPrevCv[1]); SetCv(TEXT("xgear.CCHud"), ShotPrevCv[2]); SetCv(TEXT("xgear.CCPhaseGradeSnap"), 0); break;   // 撮る前の値へ戻す
			}
			ShotStep = ShotStep >= 15 ? 0 : ShotStep + 1;
'''


def main():
    jobs = []

    def cpp(name, pairs):
        p = os.path.join(X, name)
        raw = open(p, "rb").read()
        crlf = b"\r\n" in raw
        s = raw.decode("utf-8").replace("\r\n", "\n")
        for a, b in pairs:
            s = rep(s, a, b, name)
        jobs.append((p, crlf, s))

    cpp("XGearCCHUDLook.cpp", [
        ("ClockC, Sb * 1.9f, 1);", "ClockC, Sb * 2.4f, 1);   // p183: 時計を補足の字（1.05）の 2 倍以上に（批評役 6 ラウンド目・点検 1）"),
    ])
    cpp("XGearCCHUD.cpp", [
        ("static int32 GXGearCCHudKillMarkAny = 0;\n",
         "static int32 GXGearCCHudCoreMark = 1;\n"
         "static FAutoConsoleVariableRef CVarXGearCCHudCoreMark(TEXT(\"xgear.CCHudCoreMark\"), GXGearCCHudCoreMark,\n"
         "\tTEXT(\"CC p183: コアの方向の印（コアの外に居る間・コアの位置か画面の端に小さい菱形と距離・UMG の版だけ）。1 = 既定 / 0 = 前の形\"));\n"
         "static int32 GXGearCCHudKillMarkAny = 0;\n"),
        (KILL_ANCHOR, CORE_MARK + KILL_ANCHOR),
        ("\t\t\t\t\t\t\tconst float Rk = H * (0.020f + 0.012f * Pop);\n", "\t\t\t\t\t\t\tconst float Rk = H * (0.026f + 0.014f * Pop);   // p183: 大きく\n"),
        ("\t\t\t\t\t\t\t\tconst float Th = Pass == 0 ? 6.f : 3.f;\n", "\t\t\t\t\t\t\t\tconst float Th = Pass == 0 ? 9.f : 5.f;   // p183: 太く（白い結晶の前で沈まない）\n"),
        ("\t\t\t\t\t\t\tLookTextAt(Sk.X, Sk.Y - Rk - Gk - H * 0.045f, FString::Printf(TEXT(\"撃破  %s\"), *Vn), Kc, 1.5f * H / 900.f, 1);\n",
         "\t\t\t\t\t\t\t{\n"
         "\t\t\t\t\t\t\t\t// p183: 字を大きく + 暗い下地（白い結晶の前で読める）\n"
         "\t\t\t\t\t\t\t\tconst FString Ks = FString::Printf(TEXT(\"撃破  %s\"), *Vn);\n"
         "\t\t\t\t\t\t\t\tconst float Ss = 1.9f * H / 900.f, Twk = LookTextW(Ks, Ss), Thk = LookTextH(Ss);\n"
         "\t\t\t\t\t\t\t\tconst float Yk = Sk.Y - Rk - Gk - H * 0.064f;\n"
         "\t\t\t\t\t\t\t\tLookTileAt(Sk.X - Twk * 0.5f - H * 0.010f, Yk - H * 0.003f, Twk + H * 0.020f, Thk + H * 0.008f, FLinearColor(0.02f, 0.03f, 0.06f, 0.62f * Ak), true);\n"
         "\t\t\t\t\t\t\t\tLookTextAt(Sk.X, Yk, Ks, Kc, Ss, 1);\n"
         "\t\t\t\t\t\t\t}\n"),
    ])
    cpp("XGearCCPawn.cpp", [
        ("static int32 GXGearCCPhaseGrade = 1;\n",
         "static int32 GXGearCCPhaseGradeSnap = 0;\n"
         "static FAutoConsoleVariableRef CVarXGearCCPhaseGradeSnap(TEXT(\"xgear.CCPhaseGradeSnap\"), GXGearCCPhaseGradeSnap,\n"
         "\tTEXT(\"CC の撮影のリグ: 1 = 相の色を移りなしで即時に切り替える（同じ瞬間を 2 つの見えで撮る）/ 0 = 既定 = 1.5 秒で移る\"));\n"
         "static int32 GXGearCCPhaseGrade = 1;\n"),
        ("\t\t\tPhaseGradeE = FMath::FInterpConstantTo(PhaseGradeE, WantE, DeltaSeconds, 1.f / 1.5f);\n",
         "\t\t\tPhaseGradeE = FMath::FInterpConstantTo(PhaseGradeE, WantE, DeltaSeconds, 1.f / 1.5f);\n"
         "\t\t\tif (GXGearCCPhaseGradeSnap != 0) { PhaseGradeG = WantG; PhaseGradeE = WantE; }   // p183: 撮影のリグ = 即時\n"),
    ])
    cpp("XGearCCGameMode.cpp", [
        (RIG_OLD_A, RIG_NEW_A),
        (RIG_OLD_B, RIG_NEW_B),
    ])
    cpp("XGearCCGameMode.h", [
        ("ShotPrevCv[3] = { 1, 1, 1 }", "ShotPrevCv[6] = { 1, 1, 1, 1, 1, 1 }"),
    ])
    for p, crlf, s in jobs:
        if crlf:
            s = s.replace("\n", "\r\n")
        open(p, "wb").write(s.encode("utf-8"))
        print("ok", os.path.basename(p))
    return 0


if __name__ == "__main__":
    sys.exit(main())
