# -*- coding: utf-8 -*-
# C-4H 段 2 p22: GameMode（自由アングルの設定・確認部屋のキー・実キーのリグ・エイムのリグ）+ HUD + ゲートの表の文
#   キー: 7 = 採用の組 ↔ 前（組 0）/ 8 = 挙動 2 ↔ 3（照準へ舵のまま = Ric が乗っていない「挙動 2 + 照準へ舵」と乗った「挙動 3 + 照準へ舵」を往復）/
#         9 = エイムの組 / 0 = 感度の段 / T = 自由アングルの方式 / Y = 戻り方 / U = 自由アングルの数
import io, os
from patchlib import rd, wr, rep

# ================================================================ GameMode header
s, crlf, P = rd("XGearCCGameMode.h")
s = rep(s, "\tstatic bool RigBoostOn();         // xgear.CCRigBoost（リグの機体がブーストを使う）\n",
        "\tstatic bool RigBoostOn();         // xgear.CCRigBoost（リグの機体がブーストを使う）\n"
        "\t// 🔴 C-4H 段 2（Ric 2026-11-17）: Shift = 自由アングル（進行方向を固定 + 全方向エイム）\n"
        "\tint32 FreeLookToggle() const;     // 0 = 押している間（既定）/ 1 = 切り替え\n"
        "\tint32 FreeLookReturn() const;     // 0 = すぐ / 1 = なめらか（既定）/ 2 = 船体がその向きへ向き直る\n"
        "\tint32 FreeLookNums() const;       // 0 = 保持の組（エイム 2）の数（既定）/ 1 = 今のエイムの組と同じ数\n"
        "\tfloat FreeLookYawLimit() const;   // 左右の範囲（船首から）。180 = 全方向\n"
        "\tfloat FreeLookReturnTau() const;  // なめらかに戻る時定数 s\n"
        "\tconst XGearCC::FAimSet& FreeLookSet() const;\n"
        "\tfloat FreeLookSens() const;\n"
        "\tfloat FreeLookTau() const;\n"
        "\tstatic const TCHAR* FreeLookReturnName(int32 R);\n", name="h1")
s = rep(s, "\tFString AimBad;\n\tvoid AimInject(const FKey& Axis, double Counts, float Dt);\n",
        "\tFString AimBad;\n\tvoid AimInject(const FKey& Axis, double Counts, float Dt);\n"
        "\t// 🔴 C-4H 段 2: エイムのリグの自由アングルの段・照準へ舵の芯の段\n"
        "\tint32 AimSub = 0, AimFlickPass = 0, AimSaved[4] = { -1, -1, -1, -1 }, AimSavedNums = -1;\n"
        "\tdouble AimInjY = 0.0;\n"
        "\tfloat AimHull0b = 0.f, AimRetRel0 = 0.f, AimRetHull = 0.f, AimRel1 = 0.f, AimSnapT = -1.f;\n"
        "\tfloat AimFlickTarget = 0.f, AimFlickOver = 0.f, AimFlickSettle = -1.f, AimFlickEst = 0.f, AimFlickV = 0.f;\n"
        "\tbool AimOn[3] = { false, false, false }, AimOff[3] = { false, false, false };\n", name="h2")
s = rep(s, "\tint32 KeyRide0[4] = { -1, -1, -1, -1 }, KeyHand0 = 0, KeyAim0 = 0, KeySens0 = 0;   // 🔴 C-4H\n",
        "\tint32 KeyRide0[4] = { -1, -1, -1, -1 }, KeyHand0 = 0, KeyAim0 = 0, KeySens0 = 0;   // 🔴 C-4H\n"
        "\tint32 KeyFL0[3] = { -1, -1, -1 }, KeyFLTog0 = 0, KeyFLRet0 = 0, KeyFLNum0 = 0;      // 🔴 C-4H 段 2: 自由アングルの設定（終わりに戻す・キーの効き目）\n", name="h3")
wr(P, s, crlf)

# ================================================================ GameMode cpp
s, crlf, P = rd("XGearCCGameMode.cpp")
s = rep(s, "bool AXGearCCGameMode::RigBoostOn() { return GXGearCCRigBoost != 0; }\n",
        "bool AXGearCCGameMode::RigBoostOn() { return GXGearCCRigBoost != 0; }\n"
        "// ---- 🔴 C-4H 段 2（Ric 2026-11-17・docs/78 §5d）: Shift = 自由アングル（進行方向を固定 + 全方向エイム）----\n"
        "static int32 GXGearCCFreeLookToggle = -1;\n"
        "static FAutoConsoleVariableRef CVarXGearCCFreeLookToggle(TEXT(\"xgear.CCFreeLookToggle\"), GXGearCCFreeLookToggle,\n"
        "\tTEXT(\"CC C-4H 段 2: Shift の自由アングルの方式（-1 = 既定 0 / 0 = 押している間 / 1 = 切り替え = 押すたびに入れ替わる）。確認部屋のキー T\"));\n"
        "static int32 GXGearCCFreeLookReturn = -1;\n"
        "static FAutoConsoleVariableRef CVarXGearCCFreeLookReturn(TEXT(\"xgear.CCFreeLookReturn\"), GXGearCCFreeLookReturn,\n"
        "\tTEXT(\"CC C-4H 段 2: 自由アングルを離したとき（-1 = 既定 1 / 0 = すぐ船首へ / 1 = なめらかに船首へ / 2 = 船体がその向きへ向き直る = 照準へ舵）。確認部屋のキー Y\"));\n"
        "static int32 GXGearCCFreeLookNums = -1;\n"
        "static FAutoConsoleVariableRef CVarXGearCCFreeLookNums(TEXT(\"xgear.CCFreeLookNums\"), GXGearCCFreeLookNums,\n"
        "\tTEXT(\"CC C-4H 段 2: 自由アングルの数（-1 = 既定 0 / 0 = 保持の組の数そのまま = 感度 0.060・追従 0.04 s / 1 = 今のエイムの組と同じ数）。確認部屋のキー U\"));\n"
        "static float GXGearCCFreeLookYaw = -1.f;\n"
        "static FAutoConsoleVariableRef CVarXGearCCFreeLookYaw(TEXT(\"xgear.CCFreeLookYaw\"), GXGearCCFreeLookYaw,\n"
        "\tTEXT(\"CC C-4H 段 2: 自由アングルの左右の範囲（船首から）°（-1 = 既定 180 = 全方向 / 150 = 保持の組そのまま）\"));\n"
        "static float GXGearCCFreeLookTau = -1.f;\n"
        "static FAutoConsoleVariableRef CVarXGearCCFreeLookTau(TEXT(\"xgear.CCFreeLookTau\"), GXGearCCFreeLookTau,\n"
        "\tTEXT(\"CC C-4H 段 2: なめらかに戻る時定数 s（-1 = 既定 0.12）\"));\n"
        "int32 AXGearCCGameMode::FreeLookToggle() const { return (GXGearCCFreeLookToggle >= 0) ? FMath::Clamp(GXGearCCFreeLookToggle, 0, 1) : FreeLookToggleDefault; }\n"
        "int32 AXGearCCGameMode::FreeLookReturn() const { return (GXGearCCFreeLookReturn >= 0) ? FMath::Clamp(GXGearCCFreeLookReturn, 0, 2) : FreeLookReturnDefault; }\n"
        "int32 AXGearCCGameMode::FreeLookNums() const { return (GXGearCCFreeLookNums >= 0) ? FMath::Clamp(GXGearCCFreeLookNums, 0, 1) : FreeLookNumsDefault; }\n"
        "float AXGearCCGameMode::FreeLookYawLimit() const { return (GXGearCCFreeLookYaw > 0.f) ? FMath::Clamp(GXGearCCFreeLookYaw, 1.f, 180.f) : FreeLookYawLimitDeg; }\n"
        "float AXGearCCGameMode::FreeLookReturnTau() const { return (GXGearCCFreeLookTau >= 0.f) ? GXGearCCFreeLookTau : XGearCC::FreeLookReturnTauSec; }\n"
        "const FAimSet& AXGearCCGameMode::FreeLookSet() const { return (FreeLookNums() == 1) ? Aim() : AimSets[FMath::Clamp(FreeLookAimSet, 0, AimSetCount() - 1)]; }\n"
        "float AXGearCCGameMode::FreeLookSens() const { return (FreeLookNums() == 1) ? AimSensDeg() : FreeLookSet().SensDeg * AimSensSteps[AimSensStep()]; }\n"
        "float AXGearCCGameMode::FreeLookTau() const { return (FreeLookNums() == 1) ? AimTauSec() : FreeLookSet().FollowTau; }\n"
        "const TCHAR* AXGearCCGameMode::FreeLookReturnName(int32 R) { return (R == 0) ? TEXT(\"すぐ\") : ((R == 2) ? TEXT(\"船体がその向きへ向き直る\") : TEXT(\"なめらか\")); }\n", name="c1")

# LogHandTable: 自由アングルの行
s = rep(s, '''	       A.RelockDeg, A.RelockIdleSec, A.SteerDeg);
}
''', '''	       A.RelockDeg, A.RelockIdleSec, A.SteerDeg);
	UE_LOG(LogTemp, Warning, TEXT("[CC-HAND] 自由アングル（Shift）: %s ｜ 離したとき %s（時定数 %.2f s）｜ 数 = %s（感度 %.4f °/カウント・追従 %.3f s・上下 × %.2f）｜ 左右 ±%.0f° ｜ 入力 = ブースト Space・ブレーキ B"),
	       FreeLookToggle() == 1 ? TEXT("切り替え") : TEXT("押している間"), FreeLookReturnName(FreeLookReturn()), FreeLookReturnTau(),
	       FreeLookNums() == 1 ? TEXT("今のエイムの組と同じ") : TEXT("保持の組（エイム 2）"), FreeLookSens(), FreeLookTau(), FreeLookSet().PitchK, FreeLookYawLimit());
}
''', name="c2")
s = rep(s, '''		const FString RideKey = FString::Printf(TEXT("%d|%d|%.5f|%.4f|%.3f|%.3f|%.3f|%.3f"), HandIdx(), AimIdx(), AimSensDeg(), AimTauSec(),
		                                        GXGearCCVMax, GXGearCCAcc, GXGearCCOmega0, GXGearCCMobK);''',
        '''		const FString RideKey = FString::Printf(TEXT("%d|%d|%.5f|%.4f|%.3f|%.3f|%.3f|%.3f|%d|%d|%d|%.1f|%.3f"), HandIdx(), AimIdx(), AimSensDeg(), AimTauSec(),
		                                        GXGearCCVMax, GXGearCCAcc, GXGearCCOmega0, GXGearCCMobK,
		                                        FreeLookToggle(), FreeLookReturn(), FreeLookNums(), FreeLookYawLimit(), FreeLookReturnTau());''', name="c3")

# 確認部屋のキー
s = rep(s, '''	static const FKey Keys[] = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six, EKeys::R,
	                             EKeys::Seven, EKeys::Eight, EKeys::Nine, EKeys::Zero };''',
        '''	// 🔴 C-4H 段 2: 7 = 採用の組 ↔ 前（組 0）/ 8 = 挙動 2 ↔ 3 / 9 = エイムの組 / 0 = 感度の段 / T = 自由アングルの方式 / Y = 戻り方 / U = 自由アングルの数
	static const FKey Keys[] = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six, EKeys::R,
	                             EKeys::Seven, EKeys::Eight, EKeys::Nine, EKeys::Zero, EKeys::T, EKeys::Y, EKeys::U };''', name="c4")
s = rep(s, '''			if (i == 7)
			{
				// 合成の組を 1 → 2 → 3 → 0 → 1 と回す。個別の上書き（8・9）は外す
				const int32 Cur = (GXGearCCRide >= 0) ? GXGearCCRide : HandDefault;
				GXGearCCRide = (Cur + 1) % HandSetCount();
				GXGearCCHand = -1; GXGearCCAim = -1;
			}
			else if (i == 8) { GXGearCCHand = (HandIdx() + 1) % HandSetCount(); }
			else if (i == 9) { GXGearCCAim = (AimIdx() + 1) % AimSetCount(); }
			else { GXGearCCAimSensStep = (AimSensStep() + 1) % int32(UE_ARRAY_COUNT(AimSensSteps)); }
			UE_LOG(LogTemp, Warning, TEXT("[CC-KEY] %s → 挙動の組 %d「%s」/ エイムの組 %d「%s」/ 感度の段 %d（%.4f °/カウント）"),
			       *Keys[i].ToString(), HandIdx(), Hand().Name, AimIdx(), Aim().Name, AimSensStep(), AimSensDeg());
			continue;''', '''			if (i == 7)
			{
				// 🔴 C-4H 段 2: 採用の組（挙動 2 + 照準へ舵 = -1 = 既定）↔ 前（組 0 = C-4H の前）。個別の上書き（8・9）は外す
				GXGearCCRide = (GXGearCCRide == 0) ? -1 : 0;
				GXGearCCHand = -1; GXGearCCAim = -1;
			}
			else if (i == 8) { GXGearCCHand = (HandIdx() == 2) ? 3 : 2; }   // 挙動 2 ↔ 3（Ric は照準へ舵を挙動 3 でしか乗っていない = 比べる）
			else if (i == 9) { GXGearCCAim = (AimIdx() + 1) % AimSetCount(); }
			else if (i == 10) { GXGearCCAimSensStep = (AimSensStep() + 1) % int32(UE_ARRAY_COUNT(AimSensSteps)); }
			else if (i == 11) { GXGearCCFreeLookToggle = (FreeLookToggle() == 1) ? 0 : 1; }
			else if (i == 12) { GXGearCCFreeLookReturn = (FreeLookReturn() + 1) % 3; }
			else { GXGearCCFreeLookNums = (FreeLookNums() == 1) ? 0 : 1; }
			UE_LOG(LogTemp, Warning, TEXT("[CC-KEY] %s → 挙動の組 %d「%s」/ エイムの組 %d「%s」/ 感度の段 %d（%.4f °/カウント）｜ 自由アングル %s・離したとき %s・数 = %s"),
			       *Keys[i].ToString(), HandIdx(), Hand().Name, AimIdx(), Aim().Name, AimSensStep(), AimSensDeg(),
			       FreeLookToggle() == 1 ? TEXT("切り替え") : TEXT("押している間"), FreeLookReturnName(FreeLookReturn()),
			       FreeLookNums() == 1 ? TEXT("今のエイムの組と同じ") : TEXT("保持の組"));
			continue;''', name="c5")

# ---- 実キーのリグ ----
s = rep(s, '''	enum { CHK_STOP, CHK_FWD, CHK_RIGHT, CHK_LEFT, CHK_REV, CHK_HOME, CHK_ROLE, CHK_BLUE1, CHK_BLUE0, CHK_CORE, CHK_ROW_ON, CHK_ROW_OFF,
	       CHK_BOOST, CHK_RIDE, CHK_HAND, CHK_AIM, CHK_SENS };
	struct FStep { const TCHAR* Name; FKey K0; FKey K1; float Hold; float Settle; int32 Check; int32 EdgeIdx; };''',
        '''	enum { CHK_STOP, CHK_FWD, CHK_RIGHT, CHK_LEFT, CHK_REV, CHK_HOME, CHK_ROLE, CHK_BLUE1, CHK_BLUE0, CHK_CORE, CHK_ROW_ON, CHK_ROW_OFF,
	       CHK_BOOST, CHK_RIDE, CHK_HAND, CHK_AIM, CHK_SENS, CHK_LOCK, CHK_FLTOG, CHK_FLRET, CHK_FLNUM };
	struct FStep { const TCHAR* Name; FKey K0; FKey K1; float Hold; float Settle; int32 Check; int32 EdgeIdx; FKey K2 = EKeys::Invalid; };''', name="k1")
s = rep(s, '''		{ TEXT("ブレーキ（Space）"),        EKeys::SpaceBar, EKeys::Invalid, 1.5f, 0.f,  CHK_STOP,    -1 },
		{ TEXT("前進（W）"),                EKeys::W,        EKeys::Invalid, 2.4f, 0.f,  CHK_FWD,     -1 },
		{ TEXT("右へ舵（W + D）"),          EKeys::W,        EKeys::D,       1.0f, 0.f,  CHK_RIGHT,   -1 },
		{ TEXT("左へ舵（W + A）"),          EKeys::W,        EKeys::A,       1.0f, 0.f,  CHK_LEFT,    -1 },
		{ TEXT("ブレーキ（Alt）"),          EKeys::LeftAlt,  EKeys::Invalid, 3.0f, 0.f,  CHK_STOP,    -1 },
		{ TEXT("後退（S）"),                EKeys::S,        EKeys::Invalid, 2.0f, 0.f,  CHK_REV,     -1 },
		{ TEXT("ブースト（W + Shift）"),    EKeys::W,        EKeys::LeftShift, 1.6f, 0.f, CHK_BOOST,  -1 },   // 🔴 C-4H
		{ TEXT("ブレーキ（Space）2"),       EKeys::SpaceBar, EKeys::Invalid, 2.5f, 0.f,  CHK_STOP,    -1 },''',
        '''		// 🔴 C-4H 段 2（Ric 2026-11-17）: ブレーキ = B（前 = Space・Alt）/ ブースト = Space（前 = Shift）/ Shift = 自由アングル。前のキーが効かない事も確かめる
		{ TEXT("ブレーキ（B）"),            EKeys::B,        EKeys::Invalid, 1.5f, 0.f,  CHK_STOP,    -1 },
		{ TEXT("前進（W）"),                EKeys::W,        EKeys::Invalid, 2.4f, 0.f,  CHK_FWD,     -1 },
		{ TEXT("右へ舵（W + D）"),          EKeys::W,        EKeys::D,       1.0f, 0.f,  CHK_RIGHT,   -1 },
		{ TEXT("左へ舵（W + A）"),          EKeys::W,        EKeys::A,       1.0f, 0.f,  CHK_LEFT,    -1 },
		{ TEXT("ブレーキ（B）2"),           EKeys::B,        EKeys::Invalid, 3.0f, 0.f,  CHK_STOP,    -1 },
		{ TEXT("後退（S）"),                EKeys::S,        EKeys::Invalid, 2.0f, 0.f,  CHK_REV,     -1 },
		{ TEXT("ブースト（W + Space）"),    EKeys::W,        EKeys::SpaceBar, 1.6f, 0.f, CHK_BOOST,   -1 },
		{ TEXT("ブレーキ（B）3"),           EKeys::B,        EKeys::Invalid, 2.5f, 0.f,  CHK_STOP,    -1 },
		{ TEXT("Alt では止まらない（W + Alt）"), EKeys::W,   EKeys::LeftAlt, 1.6f, 0.f,  CHK_FWD,     -1 },
		{ TEXT("自由アングル = 進行方向を固定・Shift では加速しない（W + D + Shift）"), EKeys::W, EKeys::D, 0.8f, 0.f, CHK_LOCK, -1, EKeys::LeftShift },
		{ TEXT("ブレーキ（B）4"),           EKeys::B,        EKeys::Invalid, 2.0f, 0.f,  CHK_STOP,    -1 },''', name="k2")
s = rep(s, '''		{ TEXT("エイムの感度（0）"),        EKeys::Zero,     EKeys::Invalid, 0.3f, 0.3f, CHK_SENS,    10 },
	};''', '''		{ TEXT("エイムの感度（0）"),        EKeys::Zero,     EKeys::Invalid, 0.3f, 0.3f, CHK_SENS,    10 },
		{ TEXT("自由アングルの方式（T）"),  EKeys::T,        EKeys::Invalid, 0.3f, 0.3f, CHK_FLTOG,   11 },
		{ TEXT("自由アングルの戻り方（Y）"), EKeys::Y,       EKeys::Invalid, 0.3f, 0.3f, CHK_FLRET,   12 },
		{ TEXT("自由アングルの数（U）"),    EKeys::U,        EKeys::Invalid, 0.3f, 0.3f, CHK_FLNUM,   13 },
	};''', name="k3")
s = rep(s, '''		KeyRide0[0] = GXGearCCRide; KeyRide0[1] = GXGearCCHand; KeyRide0[2] = GXGearCCAim; KeyRide0[3] = GXGearCCAimSensStep;   // 🔴 C-4H: 終わりに戻す''',
        '''		KeyRide0[0] = GXGearCCRide; KeyRide0[1] = GXGearCCHand; KeyRide0[2] = GXGearCCAim; KeyRide0[3] = GXGearCCAimSensStep;   // 🔴 C-4H: 終わりに戻す
		KeyFL0[0] = GXGearCCFreeLookToggle; KeyFL0[1] = GXGearCCFreeLookReturn; KeyFL0[2] = GXGearCCFreeLookNums;''', name="k4")
s = rep(s, '''		GXGearCCRide = KeyRide0[0]; GXGearCCHand = KeyRide0[1]; GXGearCCAim = KeyRide0[2]; GXGearCCAimSensStep = KeyRide0[3];''',
        '''		GXGearCCRide = KeyRide0[0]; GXGearCCHand = KeyRide0[1]; GXGearCCAim = KeyRide0[2]; GXGearCCAimSensStep = KeyRide0[3];
		GXGearCCFreeLookToggle = KeyFL0[0]; GXGearCCFreeLookReturn = KeyFL0[1]; GXGearCCFreeLookNums = KeyFL0[2];''', name="k5")
s = rep(s, '''		KeyHand0 = HandIdx(); KeyAim0 = AimIdx(); KeySens0 = AimSensStep();
	}
	if (KeyT <= S.Hold)
	{
		KeyInject(S.K0, true);                              // 押している間は毎フレーム入れ直す
		if (S.K1 != EKeys::Invalid) { KeyInject(S.K1, true); }
		return;
	}''', '''		KeyHand0 = HandIdx(); KeyAim0 = AimIdx(); KeySens0 = AimSensStep();
		KeyFLTog0 = FreeLookToggle(); KeyFLRet0 = FreeLookReturn(); KeyFLNum0 = FreeLookNums();
	}
	if (KeyT <= S.Hold)
	{
		KeyInject(S.K0, true);                              // 押している間は毎フレーム入れ直す
		if (S.K1 != EKeys::Invalid) { KeyInject(S.K1, true); }
		if (S.K2 != EKeys::Invalid) { KeyInject(S.K2, true); }
		return;
	}''', name="k6")
s = rep(s, '''		case CHK_REV:   bOk = V < -0.5f;              Got = FString::Printf(TEXT("前後の速さ %.2f m/s（後ろ向き = 負が条件）"), V); break;
		default: break;
		}
		KeyInject(S.K0, false);
		if (S.K1 != EKeys::Invalid) { KeyInject(S.K1, false); }''', '''		case CHK_REV:   bOk = V < -0.5f;              Got = FString::Printf(TEXT("前後の速さ %.2f m/s（後ろ向き = 負が条件）"), V); break;
		case CHK_LOCK:  bOk = FMath::Abs(W) <= 0.5f && V <= 1.02f * VMax && P->IsFreeLookLocked() && P->Move->bHeadingLock;
		                Got = FString::Printf(TEXT("舵の利き %+.2f°/s（0.5 以内 = 進行方向を固定・D が効かない）・前後の速さ %.2f m/s（最高速 %.2f の 1.02 倍以下 = Shift で加速しない）・自由アングル %s"),
		                                      W, V, VMax, P->FreeLookStateName()); break;
		default: break;
		}
		KeyInject(S.K0, false);
		if (S.K1 != EKeys::Invalid) { KeyInject(S.K1, false); }
		if (S.K2 != EKeys::Invalid) { KeyInject(S.K2, false); }''', name="k7")
s = rep(s, '''		case CHK_SENS:    bEff = AimSensStep() != KeySens0;
		                  Got = FString::Printf(TEXT("感度の段 %d → %d（%.4f °/カウント）"), KeySens0, AimSensStep(), AimSensDeg()); break;''',
        '''		case CHK_SENS:    bEff = AimSensStep() != KeySens0;
		                  Got = FString::Printf(TEXT("感度の段 %d → %d（%.4f °/カウント）"), KeySens0, AimSensStep(), AimSensDeg()); break;
		case CHK_FLTOG:   bEff = FreeLookToggle() != KeyFLTog0;
		                  Got = FString::Printf(TEXT("自由アングルの方式 %d → %d（0 = 押している間 / 1 = 切り替え）"), KeyFLTog0, FreeLookToggle()); break;
		case CHK_FLRET:   bEff = FreeLookReturn() != KeyFLRet0;
		                  Got = FString::Printf(TEXT("離したとき %d → %d（%s）"), KeyFLRet0, FreeLookReturn(), FreeLookReturnName(FreeLookReturn())); break;
		case CHK_FLNUM:   bEff = FreeLookNums() != KeyFLNum0;
		                  Got = FString::Printf(TEXT("自由アングルの数 %d → %d（感度 %.4f °/カウント）"), KeyFLNum0, FreeLookNums(), FreeLookSens()); break;''', name="k8")

# ---- エイムのリグ: 関数ごと書き直す（B のブレーキ・速さの証人・自由アングルの段・照準へ舵の芯）----
i0 = s.index("void AXGearCCGameMode::TickAimRig(float Dt, AXGearCCPawn* P, const FXGearCCSpawn& S0)\n")
i1 = s.index("void AXGearCCGameMode::TickKeyRig(float Dt, AXGearCCPawn* P, const FXGearCCSpawn& S0)\n")
NEW_AIMRIG = io.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "p22_aimrig.cpp.txt"), encoding="utf-8").read()
s = s[:i0] + NEW_AIMRIG + s[i1:]
wr(P, s, crlf)

# ================================================================ HUD
s, crlf, P = rd("XGearCCHUD.cpp")
s = rep(s, '''	Put(TEXT("W / S 前後 ・ A / D 舵 ・ Shift ブースト ・ Alt か Space ブレーキ ・ マウス 照準 ・ 中クリック 照準を船首へ ・ Esc ステージ選択へ"), Dim);
	Put(TEXT("1 2 3 青の候補 ・ 4 役割 ・ 5 色見本（出撃点へ戻り、前に並ぶ） ・ 6 コアの灯 ・ R 出撃点へ"), Dim);
	Put(TEXT("7 乗り比べの組（挙動 + エイム） ・ 8 挙動の組だけ ・ 9 エイムの組だけ ・ 0 エイムの感度の段"), Dim);''',
        '''	// 🔴 C-4H 段 2: 自由アングル（Shift）の設定と状態
	Put(FString::Printf(TEXT("自由アングル（Shift）: %s ・ 離したとき %s ・ 数 = %s（感度 %.3f °/カウント）｜ いま %s"),
	                    GM->FreeLookToggle() == 1 ? TEXT("切り替え") : TEXT("押している間"), AXGearCCGameMode::FreeLookReturnName(GM->FreeLookReturn()),
	                    GM->FreeLookNums() == 1 ? TEXT("照準と同じ") : TEXT("保持の組"), GM->FreeLookSens(), Me->FreeLookStateName()), Txt);
	Put(TEXT("W / S 前後 ・ A / D 舵 ・ Space ブースト ・ B ブレーキ ・ Shift 自由アングル（進行方向を固定）・ マウス 照準 ・ 中クリック 照準を船首へ ・ Esc ステージ選択へ"), Dim);
	Put(TEXT("1 2 3 青の候補 ・ 4 役割 ・ 5 色見本（出撃点へ戻り、前に並ぶ） ・ 6 コアの灯 ・ R 出撃点へ"), Dim);
	Put(TEXT("7 採用の組 ↔ 前 ・ 8 挙動 2 ↔ 3 ・ 9 エイムの組 ・ 0 感度の段 ・ T 自由アングルの方式 ・ Y 離したときの戻り方 ・ U 自由アングルの数"), Dim);''', name="u1")
s = rep(s, '''		for (int32 i = 0; i < 4; ++i) { Seg(Cx + D4[i][0], Cy + D4[i][1], Cx + D4[i][2], Cy + D4[i][3], Ret, Th); }''',
        '''		for (int32 i = 0; i < 4; ++i) { Seg(Cx + D4[i][0], Cy + D4[i][1], Cx + D4[i][2], Cy + D4[i][3], Ret, Th); }
		// 🔴 C-4H 段 2: 自由アングルの間 = 照準の下に「進行方向を固定」の札（製品の表示・入っている間だけ）
		if (Me->IsFreeLookLocked())
		{
			const FString Lab = (Me->FreeLook == AXGearCCPawn::EFreeLook::On) ? FString(TEXT("自由アングル ・ 進行方向を固定")) : FString(TEXT("船首へ戻り中"));
			float TW = 0.f, TH = 0.f;
			Canvas->TextSize(F, Lab, TW, TH, Sc, Sc);
			FCanvasTextItem T(FVector2D(Cx - 0.5f * TW, Cy + H * 0.035f), FText::FromString(Lab), F, Ret);
			T.Scale = FVector2D(Sc, Sc);
			T.EnableShadow(FLinearColor(0.f, 0.f, 0.f, 0.85f));
			Canvas->DrawItem(T);
		}''', name="u2")
wr(P, s, crlf)

# ================================================================ gate table text
GP = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))), "xgear_gate_table.py")
g = io.open(GP, encoding="utf-8").read()
g = rep(g, "段（W・S・A・D・Space・Alt・Shift・R・4・2・1・6・5・5・7・8・9・0）%s'",
        "段（B・W・D・A・S・Space・Alt〔止まらない〕・Shift〔進行方向を固定〕・R・4・2・1・6・5・5・7・8・9・0・T・Y・U）%s'", name="g1")
io.open(GP, "w", encoding="utf-8", newline="\n").write(g)
print("ok")
