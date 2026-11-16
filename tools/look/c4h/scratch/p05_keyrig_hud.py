# -*- coding: utf-8 -*-
# C-4H p05: 実キーの経路のリグ（Shift = ブースト・7 8 9 0）+ HUD（照準・船首の印・ブーストの計器・組の表示）
from patchlib import rd, wr, rep

s, crlf, P = rd("XGearCCGameMode.cpp")
s = rep(s, '''	enum { CHK_STOP, CHK_FWD, CHK_RIGHT, CHK_LEFT, CHK_REV, CHK_HOME, CHK_ROLE, CHK_BLUE1, CHK_BLUE0, CHK_CORE, CHK_ROW_ON, CHK_ROW_OFF };''',
           '''	enum { CHK_STOP, CHK_FWD, CHK_RIGHT, CHK_LEFT, CHK_REV, CHK_HOME, CHK_ROLE, CHK_BLUE1, CHK_BLUE0, CHK_CORE, CHK_ROW_ON, CHK_ROW_OFF,
	       CHK_BOOST, CHK_RIDE, CHK_HAND, CHK_AIM, CHK_SENS };''', name="k0")
s = rep(s, '''		{ TEXT("後退（S）"),                EKeys::S,        EKeys::Invalid, 2.0f, 0.f,  CHK_REV,     -1 },
		{ TEXT("出撃点へ（R）"),            EKeys::R,        EKeys::Invalid, 0.3f, 0.f,  CHK_HOME,     6 },
''', '''		{ TEXT("後退（S）"),                EKeys::S,        EKeys::Invalid, 2.0f, 0.f,  CHK_REV,     -1 },
		{ TEXT("ブースト（W + Shift）"),    EKeys::W,        EKeys::LeftShift, 1.6f, 0.f, CHK_BOOST,  -1 },   // 🔴 C-4H
		{ TEXT("ブレーキ（Space）2"),       EKeys::SpaceBar, EKeys::Invalid, 2.5f, 0.f,  CHK_STOP,    -1 },
		{ TEXT("出撃点へ（R）"),            EKeys::R,        EKeys::Invalid, 0.3f, 0.f,  CHK_HOME,     6 },
''', name="k1")
s = rep(s, '''		{ TEXT("色見本を片付ける（5）"),    EKeys::Five,     EKeys::Invalid, 0.3f, 0.5f, CHK_ROW_OFF,  4 },
	};
''', '''		{ TEXT("色見本を片付ける（5）"),    EKeys::Five,     EKeys::Invalid, 0.3f, 0.5f, CHK_ROW_OFF,  4 },
		// 🔴 C-4H: 乗り比べのキー（終わりに始めの組へ戻す）
		{ TEXT("乗り比べの組（7）"),        EKeys::Seven,    EKeys::Invalid, 0.3f, 0.3f, CHK_RIDE,     7 },
		{ TEXT("挙動の組（8）"),            EKeys::Eight,    EKeys::Invalid, 0.3f, 0.3f, CHK_HAND,     8 },
		{ TEXT("エイムの組（9）"),          EKeys::Nine,     EKeys::Invalid, 0.3f, 0.3f, CHK_AIM,      9 },
		{ TEXT("エイムの感度（0）"),        EKeys::Zero,     EKeys::Invalid, 0.3f, 0.3f, CHK_SENS,    10 },
	};
''', name="k2")
s = rep(s, '''		KeyStep = 0; KeyOk = 0; KeyNg = 0; KeyT = 0.f; bKeyHeld = false; KeyBad.Reset();
		RigPhase = 1;
''', '''		KeyStep = 0; KeyOk = 0; KeyNg = 0; KeyT = 0.f; bKeyHeld = false; KeyBad.Reset();
		KeyRide0[0] = GXGearCCRide; KeyRide0[1] = GXGearCCHand; KeyRide0[2] = GXGearCCAim; KeyRide0[3] = GXGearCCAimSensStep;   // 🔴 C-4H: 終わりに戻す
		RigPhase = 1;
''', name="k3")
s = rep(s, '''		GXGearCCRole = -1; GXGearCCCoreOwner = -1; GXGearCCBlue = 0;
		if (bColorRow) { GXGearCCColorRow = 0; }
''', '''		GXGearCCRole = -1; GXGearCCCoreOwner = -1; GXGearCCBlue = 0;
		GXGearCCRide = KeyRide0[0]; GXGearCCHand = KeyRide0[1]; GXGearCCAim = KeyRide0[2]; GXGearCCAimSensStep = KeyRide0[3];
		if (bColorRow) { GXGearCCColorRow = 0; }
''', name="k4")
s = rep(s, '''	const FStep& S = Steps[KeyStep];
	KeyT += Dt;
	if (!bKeyHeld && KeyT <= S.Hold)
	{
		bKeyHeld = true;
		KeyEdge0 = (S.EdgeIdx >= 0) ? KeyEdges[S.EdgeIdx] : 0;
		KeyRole0 = P->RoleIdx;
		KeyCore0 = GXGearCCCoreOwner;
	}
	if (KeyT <= S.Hold)
''', '''	FStep S = Steps[KeyStep];
	// 🔴 C-4H: 速い組は押す長さを縮める（裏道の幅 18m の内で終わる = 壁に触れない）。組 0 は前の長さのまま
	if (!P->Move->bLegacy)
	{
		if (S.Check == CHK_FWD) { S.Hold = 1.6f; }
		else if (S.Check == CHK_RIGHT || S.Check == CHK_LEFT) { S.Hold = 0.5f; }
	}
	KeyT += Dt;
	if (!bKeyHeld && KeyT <= S.Hold)
	{
		bKeyHeld = true;
		KeyEdge0 = (S.EdgeIdx >= 0) ? KeyEdges[S.EdgeIdx] : 0;
		KeyRole0 = P->RoleIdx;
		KeyCore0 = GXGearCCCoreOwner;
		KeyHand0 = HandIdx(); KeyAim0 = AimIdx(); KeySens0 = AimSensStep();
	}
	if (KeyT <= S.Hold)
''', name="k5")
s = rep(s, '''		case CHK_STOP:  bOk = FMath::Abs(V) < 0.3f;   Got = FString::Printf(TEXT("前後の速さ %.2f m/s（0.3 未満が条件。入力なしならアイドリング前進で %.1f）"), V, IdleFwdK * VMax); break;
		case CHK_FWD:   bOk = V > 0.8f * VMax;        Got = FString::Printf(TEXT("前後の速さ %.2f m/s（最高速 %.2f の 8 割超が条件。アイドリング前進だけなら %.1f）"), V, VMax, IdleFwdK * VMax); break;
''', '''		case CHK_STOP:  bOk = FMath::Abs(V) < 0.3f;   Got = FString::Printf(TEXT("前後の速さ %.2f m/s（0.3 未満が条件。入力なしならアイドリング前進で %.1f）"), V, Hand().IdleFwdK * VMax); break;
		case CHK_FWD:   bOk = V > 0.8f * VMax;        Got = FString::Printf(TEXT("前後の速さ %.2f m/s（最高速 %.2f の 8 割超が条件。アイドリング前進だけなら %.1f）"), V, VMax, Hand().IdleFwdK * VMax); break;
		case CHK_BOOST: bOk = P->Move->HasBoost() ? (V > 1.1f * VMax && P->Move->BoostStarts > 0) : (V <= 1.02f * VMax);
		                Got = FString::Printf(TEXT("前後の速さ %.2f m/s（%s）・点火 %d 回・計器 %.2f"), V,
		                                      P->Move->HasBoost() ? *FString::Printf(TEXT("最高速 %.2f の 1.1 倍超が条件・ブーストの最高速 %.2f"), VMax, P->Move->BoostVMaxMps)
		                                                          : TEXT("挙動の組 0 = ブースト無し = 最高速を超えないのが条件"),
		                                      P->Move->BoostStarts, P->Move->BoostMeter); break;
''', name="k6")
s = rep(s, '''		case CHK_ROLE:    bEff = P->RoleIdx != KeyRole0;        Got = FString::Printf(TEXT("役割 %s → %s"), Roles[KeyRole0].Key, Roles[P->RoleIdx].Key); break;
''', '''		case CHK_ROLE:    bEff = P->RoleIdx != KeyRole0;        Got = FString::Printf(TEXT("役割 %s → %s"), Roles[KeyRole0].Key, Roles[P->RoleIdx].Key); break;
		case CHK_RIDE:    bEff = HandIdx() != KeyHand0 && AimIdx() != KeyAim0;
		                  Got = FString::Printf(TEXT("挙動の組 %d → %d・エイムの組 %d → %d（両方が変わるのが条件）"), KeyHand0, HandIdx(), KeyAim0, AimIdx()); break;
		case CHK_HAND:    bEff = HandIdx() != KeyHand0 && AimIdx() == KeyAim0;
		                  Got = FString::Printf(TEXT("挙動の組 %d → %d・エイムの組 %d のまま"), KeyHand0, HandIdx(), AimIdx()); break;
		case CHK_AIM:     bEff = AimIdx() != KeyAim0 && HandIdx() == KeyHand0;
		                  Got = FString::Printf(TEXT("エイムの組 %d → %d・挙動の組 %d のまま"), KeyAim0, AimIdx(), HandIdx()); break;
		case CHK_SENS:    bEff = AimSensStep() != KeySens0;
		                  Got = FString::Printf(TEXT("感度の段 %d → %d（%.4f °/カウント）"), KeySens0, AimSensStep(), AimSensDeg()); break;
''', name="k7")
wr(P, s, crlf)

s, crlf, P = rd("XGearCCGameMode.h")
s = rep(s, '''	int32 KeyEdge0 = 0, KeyRole0 = 0, KeyCore0 = 0;
''', '''	int32 KeyEdge0 = 0, KeyRole0 = 0, KeyCore0 = 0;
	int32 KeyRide0[4] = { -1, -1, -1, -1 }, KeyHand0 = 0, KeyAim0 = 0, KeySens0 = 0;   // 🔴 C-4H
''', name="kh")
wr(P, s, crlf)

# ---------------------------------------------------------------- HUD
s, crlf, P = rd("XGearCCHUD.cpp")
s = rep(s, '''	Put(TEXT("W / S 前後 ・ A / D 舵 ・ Alt か Space ブレーキ ・ Esc ステージ選択へ"), Dim);
	Put(TEXT("1 2 3 青の候補 ・ 4 役割 ・ 5 色見本（出撃点へ戻り、前に並ぶ） ・ 6 コアの灯 ・ R 出撃点へ"), Dim);
''', '''	// 🔴 C-4H: 挙動の組・エイムの組（確認部屋で乗り比べる）
	{
		const UXGearCCMovement* Mv = Me->Move;
		const float Rc = Mv->VMaxMps / FMath::Max(FMath::DegreesToRadians(Mv->DesignYawRateDeg(Mv->VMaxMps)), 1e-4f);
		Put(FString::Printf(TEXT("挙動の組 %s ｜ 最高速 %.1f（ブースト %.1f）m/s ・ 旋回半径 %.1f m（最高速）｜ ブースト %s %3.0f%%"),
		                    GM->Hand().Name, Mv->VMaxMps, Mv->HasBoost() ? Mv->BoostVMaxMps : Mv->VMaxMps, Rc,
		                    Mv->bBoosting ? TEXT("点火") : (Mv->bBoostLock ? TEXT("空（Shift を離す）") : TEXT("　　")), Mv->BoostMeter * 100.f), Txt);
		Put(FString::Printf(TEXT("エイムの組 %s ｜ 感度 %.3f °/カウント（段 %d）・追従 %.2f s ｜ 照準 左右 %+.0f° 上下 %+.0f°%s"),
		                    GM->Aim().Name, GM->AimSensDeg(), GM->AimSensStep(), GM->AimTauSec(), Me->AimYawOffDeg, Me->AimPitchDeg,
		                    (GM->Aim().Mode == 2) ? (Me->bAimNoseLock ? TEXT("（船首に付いている）") : TEXT("（向きを保っている）")) : TEXT("")), Txt);
	}
	Put(TEXT("W / S 前後 ・ A / D 舵 ・ Shift ブースト ・ Alt か Space ブレーキ ・ マウス 照準 ・ 中クリック 照準を船首へ ・ Esc ステージ選択へ"), Dim);
	Put(TEXT("1 2 3 青の候補 ・ 4 役割 ・ 5 色見本（出撃点へ戻り、前に並ぶ） ・ 6 コアの灯 ・ R 出撃点へ"), Dim);
	Put(TEXT("7 乗り比べの組（挙動 + エイム） ・ 8 挙動の組だけ ・ 9 エイムの組だけ ・ 0 エイムの感度の段"), Dim);
''', name="hud1")
s = rep(s, '''	XGearCCExt::DrawLabels(Canvas, GetOwningPlayerController());
''', '''	XGearCCExt::DrawLabels(Canvas, GetOwningPlayerController());
	// ════ 🔴 C-4H: 照準（画面の中心 = カメラの向き）・船首の印・ブーストの計器。製品の表示（エイムの組が 1 以上のとき）════
	//   色 = 中立の冷白（チーム色・金・黄は使わない）。寸法は画面の高さに対する比（絶対 px で持たない = docs/64）
	if (GM->Aim().Mode != 0)
	{
		const FLinearColor Ret(0.92f, 0.95f, 1.0f, 0.85f), Sh(0.f, 0.f, 0.f, 0.55f);
		const float Cx = W * 0.5f, Cy = H * 0.5f, G = H * 0.008f, L = H * 0.014f, Th = FMath::Max(1.f, H / 540.f);
		auto Seg = [&](float X0, float Y0, float X1, float Y1, const FLinearColor& C, float T)
		{
			FCanvasLineItem Ln(FVector2D(X0, Y0), FVector2D(X1, Y1));
			Ln.SetColor(C); Ln.LineThickness = T;
			Canvas->DrawItem(Ln);
		};
		const float D4[4][4] = { { -G - L, 0.f, -G, 0.f }, { G, 0.f, G + L, 0.f }, { 0.f, -G - L, 0.f, -G }, { 0.f, G, 0.f, G + L } };
		for (int32 i = 0; i < 4; ++i) { Seg(Cx + D4[i][0], Cy + D4[i][1], Cx + D4[i][2], Cy + D4[i][3], Sh, Th + 2.f); }
		for (int32 i = 0; i < 4; ++i) { Seg(Cx + D4[i][0], Cy + D4[i][1], Cx + D4[i][2], Cy + D4[i][3], Ret, Th); }
		// 船首の印: 船首の 60m 先の点を画面へ写す（照準と船首がずれているとき、船体がどちらを向いているかが読める）。画面の外 = 端に寄せる
		if (APlayerController* PC = GetOwningPlayerController())
		{
			const FVector Nose = Me->GetActorLocation() + Me->GetActorForwardVector() * 6000.f;
			FVector2D Sp;
			const bool bOn = PC->ProjectWorldLocationToScreen(Nose, Sp, false);
			const float Rel = Me->ViewYawRelDeg();
			float Nx = bOn ? float(Sp.X) : (Rel > 0.f ? 0.f : W);     // 照準が右へずれている = 船首は画面の左
			if (FMath::Abs(Rel) > 100.f) { Nx = (Rel > 0.f) ? 0.f : W; }
			Nx = FMath::Clamp(Nx, W * 0.03f, W * 0.97f);
			const float Ny = H * 0.60f, S2 = H * 0.012f;
			if (FMath::Abs(Rel) > 1.5f)
			{
				Seg(Nx - S2, Ny + S2, Nx, Ny, Sh, Th + 2.f); Seg(Nx, Ny, Nx + S2, Ny + S2, Sh, Th + 2.f);
				Seg(Nx - S2, Ny + S2, Nx, Ny, Ret, Th); Seg(Nx, Ny, Nx + S2, Ny + S2, Ret, Th);
			}
		}
	}
	// ブーストの計器（画面の下・中央）。ブーストのある組だけ
	if (Me->Move && Me->Move->HasBoost())
	{
		const float BW = W * 0.16f, BH = H * 0.010f, BX = W * 0.5f - BW * 0.5f, BY = H * 0.90f;
		FCanvasTileItem Bg(FVector2D(BX - 2.f, BY - 2.f), FVector2D(BW + 4.f, BH + 4.f), FLinearColor(0.f, 0.f, 0.f, 0.45f));
		Bg.BlendMode = SE_BLEND_Translucent;
		Canvas->DrawItem(Bg);
		const bool bLow = Me->Move->BoostMeter < Me->Move->BoostMinStart || Me->Move->bBoostLock;
		FCanvasTileItem Fg(FVector2D(BX, BY), FVector2D(BW * FMath::Clamp(Me->Move->BoostMeter, 0.f, 1.f), BH),
		                   bLow ? FLinearColor(0.55f, 0.58f, 0.64f, 0.9f) : (Me->Move->bBoosting ? FLinearColor(1.f, 1.f, 1.f, 0.95f) : FLinearColor(0.85f, 0.88f, 1.0f, 0.9f)));
		Fg.BlendMode = SE_BLEND_Translucent;
		Canvas->DrawItem(Fg);
		// 点火に要る量の印
		FCanvasLineItem Mk(FVector2D(BX + BW * Me->Move->BoostMinStart, BY - 3.f), FVector2D(BX + BW * Me->Move->BoostMinStart, BY + BH + 3.f));
		Mk.SetColor(FLinearColor(0.f, 0.f, 0.f, 0.8f));
		Canvas->DrawItem(Mk);
	}
''', name="hud2")
if '#include "CanvasItem.h"' not in s:
    s = rep(s, '#include "Engine/Canvas.h"\n', '#include "Engine/Canvas.h"\n#include "CanvasItem.h"\n', name="hud0")
wr(P, s, crlf)
print("ok")
