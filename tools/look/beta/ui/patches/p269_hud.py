# -*- coding: utf-8 -*-
# p269: HUD の本体（世界の印の区間・コアの距離の字・当たりの数の寄せ・照準の輪）+ 撮るリグ（前後の見えを CFG・撮る間は時間を止める・HUD なし 2 枚・帯の動きのコマ・UI の面積を枚の名前で）
import os

X = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear"


def edit(p, pairs):
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in pairs:
        assert s.count(a) == 1, (os.path.basename(p), s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))


H = os.path.join(X, "XGearCCHUD.cpp")
edit(H, [
("""			// 🔴 仮のチームの印（docs/89 §6）: 機体の頭上に菱形（相対色）+ HP の棒。敵は見通しが在るときだけ（壁越しに位置を漏らさない）""",
 """			LookWorldMark(true);   // 🔴 §5v-2: ここから世界に付く印（UI の面積の計器が定位置と分ける）
			// 🔴 仮のチームの印（docs/89 §6）: 機体の頭上に菱形（相対色）+ HP の棒。敵は見通しが在るときだけ（壁越しに位置を漏らさない）"""),
("""			// 照準（画面の中央）と当たりの印（サーバーから届いた当たり = ClientHit）
			if (!Me->bDead)""",
 """			LookWorldMark(false);   // 🔴 §5v-2: 世界に付く印はここまで
			// 照準（画面の中央）と当たりの印（サーバーから届いた当たり = ClientHit）
			if (!Me->bDead)"""),
("""						LookTextAt(Mx, My + H * 0.020f, FString::Printf(TEXT("%d m"), FMath::RoundToInt(CoreDistM)), Mc, 1.15f * H / 900.f, 1);""",
 """						LookTextAt(Mx, My + H * 0.020f, FString::Printf(TEXT("%d m"), FMath::RoundToInt(CoreDistM)), LookIsGlass5() ? FLinearColor(0.95f, 0.97f, 1.f, 1.f) : Mc, 1.15f * H / 900.f, 1);   // 見え 5 = 距離の字は白（批評役: 赤の字が桃の結晶に溶ける）・色は印が持つ"""),
("""								LookTextAt(Sp.X + R * 1.8f, Sp.Y - R * 1.2f, FString::Printf(TEXT("%d"), FMath::RoundToInt(Me->HitNum)), FLinearColor(1.f, 0.93f, 0.5f, FMath::Min(1.f, Me->HitNumT * 2.f)), 2.4f * H / 900.f, 0);""",
 """								const FString HsN = FString::Printf(TEXT("%d"), FMath::RoundToInt(Me->HitNum));
								float XhN = Sp.X + R * 1.8f;
								if (LookIsGlass5()) { XhN = FMath::Min(XhN, W * 0.994f - LookTextW(HsN, 2.4f * H / 900.f)); }   // 🔴 §5v-3: 画面の右の端で切れない
								LookTextAt(XhN, Sp.Y - R * 1.2f, HsN, FLinearColor(1.f, 0.93f, 0.5f, FMath::Min(1.f, Me->HitNumT * 2.f)), 2.4f * H / 900.f, 0);"""),
("""		for (int32 i = 0; i < 4; ++i) { Seg(Cx + D4[i][0], Cy + D4[i][1], Cx + D4[i][2], Cy + D4[i][3], Sh, Th + 2.f); }
		for (int32 i = 0; i < 4; ++i) { Seg(Cx + D4[i][0], Cy + D4[i][1], Cx + D4[i][2], Cy + D4[i][3], Ret, Th); }""",
 """		if (LookIsGlass5())
		{
			// 🔴 見え 5（お手本の照準）= 細い輪 + 外へ 4 本の短い線（真ん中は空ける）。位置は画面の中心のまま（狙いの決まり = 動かさない）
			const float Rr = H * 0.016f, T0 = H * 0.020f, T1 = H * 0.028f;
			for (int32 Pass = 0; Pass < 2; ++Pass)
			{
				const FLinearColor Cc = Pass == 0 ? Sh : Ret;
				const float Tt = Pass == 0 ? Th + 2.f : Th;
				for (int32 k = 0; k < 24; ++k)
				{
					const float A0 = UE_TWO_PI * float(k) / 24.f, A1 = UE_TWO_PI * float(k + 1) / 24.f;
					Seg(Cx + FMath::Cos(A0) * Rr, Cy + FMath::Sin(A0) * Rr, Cx + FMath::Cos(A1) * Rr, Cy + FMath::Sin(A1) * Rr, Cc, Tt);
				}
				Seg(Cx - T1, Cy, Cx - T0, Cy, Cc, Tt); Seg(Cx + T0, Cy, Cx + T1, Cy, Cc, Tt); Seg(Cx, Cy - T1, Cx, Cy - T0, Cc, Tt); Seg(Cx, Cy + T0, Cx, Cy + T1, Cc, Tt);
			}
		}
		else
		{
		for (int32 i = 0; i < 4; ++i) { Seg(Cx + D4[i][0], Cy + D4[i][1], Cx + D4[i][2], Cy + D4[i][3], Sh, Th + 2.f); }
		for (int32 i = 0; i < 4; ++i) { Seg(Cx + D4[i][0], Cy + D4[i][1], Cx + D4[i][2], Cy + D4[i][3], Ret, Th); }
		}"""),
])

G = os.path.join(X, "XGearCCGameMode.cpp")
edit(G, [
("""#include "XGearCCHUD.h"
""", """#include "XGearCCHUD.h"
#include "Kismet/GameplayStatics.h"   // β P2（§5v）: 撮る間は時間を止める（同じ瞬間の枚）
"""),
("""static int32 GXGearCCShotEvent = 0;""",
 """// 🔴 β P2（§5v）: 撮る口 4 / 5 の前と後の見え（既定 = 4 → 5）・帯の動きのコマ
static int32 GXGearCCShotLookA = 4;
static FAutoConsoleVariableRef CVarXGearCCShotLookA(TEXT("xgear.CCShotLookA"), GXGearCCShotLookA, TEXT("CC の試し: 撮る口 4 / 5 の「前」の見え（既定 4）"), ECVF_Cheat);
static int32 GXGearCCShotLookB = 5;
static FAutoConsoleVariableRef CVarXGearCCShotLookB(TEXT("xgear.CCShotLookB"), GXGearCCShotLookB, TEXT("CC の試し: 撮る口 4 / 5 の「後」の見え（既定 5）"), ECVF_Cheat);
static int32 GXGearCCShotFreeze = 1;
static FAutoConsoleVariableRef CVarXGearCCShotFreeze(TEXT("xgear.CCShotFreeze"), GXGearCCShotFreeze, TEXT("CC の試し: 撮る口 4 / 5 の間は時間を止める（1 = 既定 = 同じ瞬間 / 0 = 止めない = 前の撮り方）"), ECVF_Cheat);
static int32 GXGearCCShotBanner = 0;
static FAutoConsoleVariableRef CVarXGearCCShotBanner(TEXT("xgear.CCShotBanner"), GXGearCCShotBanner, TEXT("CC の試し: 1 = 区切りの帯（開始・終盤・延長）の 3 秒をコマで撮る（bn_<相>_<k>）"), ECVF_Cheat);
static int32 GXGearCCShotEvent = 0;"""),
("""		if (ShotStep > 0 && (GXGearCCShotPair == 4 || GXGearCCShotPair == 5))
		{
			// 🔴 β P2（§5u-4）: 批評の枚（4）/ 動画の枚（5）。見え 4 の書体の組とぼかしは撮る前の値のまま（既定 = 推し）
			const bool bCrit = GXGearCCShotPair == 4;
			switch (ShotStep)
			{
			case 1: ShotPrevCv[0] = GetCv(TEXT("xgear.CCHudLook")); ShotPrevCv[1] = GetCv(TEXT("xgear.CCHudFontSet")); ShotPrevCv[2] = GetCv(TEXT("xgear.CCHud"));
			        SetCv(TEXT("xgear.CCHudLook"), 3); break;
			case 2: break;
			case 3: FlowShot(*(FString(TEXT("n_")) + ShotName)); break;
			case 4: SetCv(TEXT("xgear.CCHudLook"), 4); break;
			case 5: case 6: break;
			case 7: FlowShot(*(FString(TEXT("g_")) + ShotName)); if (!bCrit) { ShotStep = 99; } break;
			case 8: SetCv(TEXT("xgear.CCHudFontSet"), 0); break;             // 崩した版 = 見え 4 のまま前の書体（Roboto + Noto Sans JP）
			case 9: case 10: break;
			case 11: FlowShot(*(FString(TEXT("f_")) + ShotName)); break;
			case 12: SetCv(TEXT("xgear.CCHudFontSet"), ShotPrevCv[1]); SetCv(TEXT("xgear.CCHud"), 0); break;
			case 13: case 14: break;
			case 15: FlowShot(*(FString(TEXT("c_")) + ShotName)); break;   // HUD なし
			default: SetCv(TEXT("xgear.CCHudLook"), ShotPrevCv[0]); SetCv(TEXT("xgear.CCHudFontSet"), ShotPrevCv[1]); SetCv(TEXT("xgear.CCHud"), ShotPrevCv[2]); break;
			}
			ShotStep = (ShotStep >= 16 && ShotStep < 99) ? 0 : (ShotStep == 99 ? 16 : ShotStep + 1);
		}""",
 """		if (ShotStep > 0 && (GXGearCCShotPair == 4 || GXGearCCShotPair == 5))
		{
			// 🔴 β P2（§5u-4・§5v）: 批評の枚（4 = n_ 前・g_ 後・f_ 後 + 前の書体〔崩した版〕・c_ と c2_ HUD なし 2 枚〔画素の差の床〕）/
			//    Ric に出す枚（5 = before_ 前・after_ 後 だけ = 対照の枚を混ぜない）。前と後の見え = xgear.CCShotLookA / B（既定 4 / 5）。
			//    🔴 撮る間は時間を止める（xgear.CCShotFreeze 1）= 枚どうしが同じ瞬間（前は 2 枚の間に効果や状態の秒が動いた）
			const bool bCrit = GXGearCCShotPair == 4;
			static float GPrevDil = 1.f;
			switch (ShotStep)
			{
			case 1: ShotPrevCv[0] = GetCv(TEXT("xgear.CCHudLook")); ShotPrevCv[1] = GetCv(TEXT("xgear.CCHudFontSet")); ShotPrevCv[2] = GetCv(TEXT("xgear.CCHud"));
			        if (GXGearCCShotFreeze != 0) { GPrevDil = UGameplayStatics::GetGlobalTimeDilation(this); UGameplayStatics::SetGlobalTimeDilation(this, 0.0001f); }
			        SetCv(TEXT("xgear.CCHudLook"), GXGearCCShotLookA); break;
			case 2: break;
			case 3: FlowShot(*(FString(bCrit ? TEXT("n_") : TEXT("before_")) + ShotName)); break;
			case 4: SetCv(TEXT("xgear.CCHudLook"), GXGearCCShotLookB); break;
			case 5: case 6: break;
			case 7: FlowShot(*(FString(bCrit ? TEXT("g_") : TEXT("after_")) + ShotName)); if (!bCrit) { ShotStep = 99; } break;
			case 8: SetCv(TEXT("xgear.CCHudFontSet"), 0); break;             // 崩した版 = 後の見えのまま前の書体（Roboto + Noto Sans JP）
			case 9: case 10: break;
			case 11: FlowShot(*(FString(TEXT("f_")) + ShotName)); break;
			case 12: SetCv(TEXT("xgear.CCHudFontSet"), ShotPrevCv[1]); SetCv(TEXT("xgear.CCHud"), 0); break;
			case 13: case 14: break;
			case 15: FlowShot(*(FString(TEXT("c_")) + ShotName)); break;   // HUD なし
			case 16: break;
			case 17: FlowShot(*(FString(TEXT("c2_")) + ShotName)); break;  // HUD なし 2 枚目（時間を止めた 2 枚の差 = 画素の差の床 = 陰性対照）
			default: SetCv(TEXT("xgear.CCHudLook"), ShotPrevCv[0]); SetCv(TEXT("xgear.CCHudFontSet"), ShotPrevCv[1]); SetCv(TEXT("xgear.CCHud"), ShotPrevCv[2]);
			         if (GXGearCCShotFreeze != 0) { UGameplayStatics::SetGlobalTimeDilation(this, FMath::Max(0.0001f, GPrevDil)); } break;
			}
			ShotStep = (ShotStep >= 18 && ShotStep < 99) ? 0 : (ShotStep == 99 ? 18 : ShotStep + 1);
		}"""),
("""	const FString File = FPaths::ProjectSavedDir() / FString::Printf(TEXT("Screenshots/XGearAuto/%s.png"), Name);""",
 """	AXGearCCHUD::RequestAreaLog(Name);   // 🔴 β P2（§5v-2）: この枚のフレームの UI の面積を名前つきで記録
	const FString File = FPaths::ProjectSavedDir() / FString::Printf(TEXT("Screenshots/XGearAuto/%s.png"), Name);"""),
("""	if (GXGearCCHudShot > 0.f && !bHudShotDone)""",
 """	if (GXGearCCShotBanner != 0)
	{
		// 🔴 β P2（§5v-3）: 区切りの帯（開始・終盤・延長）は印と動きで見せる = 1 枚では判定できない → 帯の 3 秒をコマで撮る（帯の歳 0.05〜2.9 秒・9 コマ）
		static uint8 GBnPhase = 255;
		static float GBnT0 = -1.f;
		static int32 GBnK = 0;
		static const float GBnAt[9] = { 0.05f, 0.20f, 0.40f, 0.65f, 0.90f, 1.30f, 1.80f, 2.40f, 2.90f };
		if (const AXGearCCGameState* Gb = AXGearCCGameState::Get(GetWorld()))
		{
			const uint8 Ph = uint8(Gb->Phase);
			const float Tw = GetWorld()->GetTimeSeconds();
			if (GBnPhase != 255 && Ph != GBnPhase && (Gb->Phase == EXGearCCPhase::Playing || Gb->Phase == EXGearCCPhase::Endgame || Gb->Phase == EXGearCCPhase::Overtime)) { GBnT0 = Tw; GBnK = 0; }
			GBnPhase = Ph;
			if (GBnT0 >= 0.f && GBnK < 9 && Tw - GBnT0 >= GBnAt[GBnK])
			{
				const TCHAR* Pn = Gb->Phase == EXGearCCPhase::Playing ? TEXT("start") : (Gb->Phase == EXGearCCPhase::Endgame ? TEXT("endgame") : TEXT("overtime"));
				FlowShot(*FString::Printf(TEXT("bn_%s_%d"), Pn, GBnK));
				if (++GBnK >= 9) { GBnT0 = -1.f; }
			}
		}
	}
	if (GXGearCCHudShot > 0.f && !bHudShotDone)"""),
])
print("ok")
