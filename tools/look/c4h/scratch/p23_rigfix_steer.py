# -*- coding: utf-8 -*-
# C-4H 段 2 p23: 1 本目（g_a9_1）の外れ 8 行の直し
#   ① エイムのリグ: 同じフレームに押しと離し → キーが残る（段 9 の B・段 10 の Shift と D）= キーの状態をフレームに 1 回だけ入れる作りへ
#   ② 実キーのリグ: 自由アングルの行が壁に押し付けられた 0.08 m/s で通っていた（空振りの合格）= 道の始めへ置き直し・速さの下限・壁 0・向きの変化
#   ③ 設計の直し: なめらかに戻る間も舵を止めていた = 離した後 最大 0.6 秒 A / D が効かない → 舵は離した時に返し、カメラだけが戻る
import io, os
from patchlib import rd, wr, rep

HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------- GameMode header ----------------
s, crlf, P = rd("XGearCCGameMode.h")
s = rep(s, "\tbool AimOn[3] = { false, false, false }, AimOff[3] = { false, false, false };\n",
        "\tbool AimOn[3] = { false, false, false }, AimOff[3] = { false, false, false };\n"
        "\tint32 AimWall0 = 0; float AimRetRate = 0.f; bool AimRetDuring = false;   // 🔴 段 2 p23: 走る段の壁・離した直後の舵の利き\n", name="h1")
s = rep(s, "\tint32 KeyFL0[3] = { -1, -1, -1 }, KeyFLTog0 = 0, KeyFLRet0 = 0, KeyFLNum0 = 0;",
        "\tfloat KeyYaw0 = 0.f; int32 KeyWall0 = 0;   // 🔴 段 2 p23: 段の始めの向き・壁（自由アングルの行の証人）\n"
        "\tint32 KeyFL0[3] = { -1, -1, -1 }, KeyFLTog0 = 0, KeyFLRet0 = 0, KeyFLNum0 = 0;", name="h2")
wr(P, s, crlf)

# ---------------- GameMode cpp ----------------
s, crlf, P = rd("XGearCCGameMode.cpp")
i0 = s.index("void AXGearCCGameMode::TickAimRig(float Dt, AXGearCCPawn* P, const FXGearCCSpawn& S0)\n")
i1 = s.index("void AXGearCCGameMode::TickKeyRig(float Dt, AXGearCCPawn* P, const FXGearCCSpawn& S0)\n")
s = s[:i0] + io.open(os.path.join(HERE, "p23_aimrig.cpp.txt"), encoding="utf-8").read() + s[i1:]

s = rep(s, "\tstruct FStep { const TCHAR* Name; FKey K0; FKey K1; float Hold; float Settle; int32 Check; int32 EdgeIdx; FKey K2 = EKeys::Invalid; };",
        "\tstruct FStep { const TCHAR* Name; FKey K0; FKey K1; float Hold; float Settle; int32 Check; int32 EdgeIdx; FKey K2 = EKeys::Invalid; bool bPlace = false; };\n"
        "\t// bPlace = 段の始めに裏道の始め（北向き・止まっている）へ置き直す。🔴 段 2 p23: 置き直さずに走る段を足したら東の壁に当たり、自由アングルの行が 0.08 m/s で通った", name="k1")
s = rep(s, '''		{ TEXT("Alt では止まらない（W + Alt）"), EKeys::W,   EKeys::LeftAlt, 1.6f, 0.f,  CHK_FWD,     -1 },''',
        '''		{ TEXT("Alt では止まらない（W + Alt・道の始めへ置き直してから）"), EKeys::W, EKeys::LeftAlt, 2.4f, 0.f, CHK_FWD, -1, EKeys::Invalid, true },''', name="k2")
s = rep(s, '''		KeyFLTog0 = FreeLookToggle(); KeyFLRet0 = FreeLookReturn(); KeyFLNum0 = FreeLookNums();
	}''', '''		KeyFLTog0 = FreeLookToggle(); KeyFLRet0 = FreeLookReturn(); KeyFLNum0 = FreeLookNums();
		if (S.bPlace)
		{
			const float KSx = (S0.P.X <= 0.f) ? 1.f : -1.f;
			P->PlaceAt(FVector2D(S0.P.X + KSx * 28.f, -60.f * KSx), 90.f * KSx);
		}
		KeyYaw0 = P->MapYawDeg(); KeyWall0 = P->Move->WallHits;
	}''', name="k3")
s = rep(s, '''		case CHK_LOCK:  bOk = FMath::Abs(W) <= 0.5f && V <= 1.02f * VMax && P->IsFreeLookLocked() && P->Move->bHeadingLock;
		                Got = FString::Printf(TEXT("舵の利き %+.2f°/s（0.5 以内 = 進行方向を固定・D が効かない）・前後の速さ %.2f m/s（最高速 %.2f の 1.02 倍以下 = Shift で加速しない）・自由アングル %s"),
		                                      W, V, VMax, P->FreeLookStateName()); break;''',
        '''		case CHK_LOCK:
		{
			// 🔴 段 2 p23: 速さの下限と壁 0 を足した（壁に押し付けられた 0 m/s では「加速しない」も「舵が効かない」も空振りで通る）
			const float dYaw = FRotator::NormalizeAxis(P->MapYawDeg() - KeyYaw0);
			const int32 Wn = P->Move->WallHits - KeyWall0;
			bOk = FMath::Abs(W) <= 0.5f && FMath::Abs(dYaw) <= 0.5f && V >= 0.8f * VMax && V <= 1.02f * VMax && Wn == 0
			      && P->IsFreeLookLocked() && P->Move->bHeadingLock;
			Got = FString::Printf(TEXT("舵の利き %+.2f°/s・向きの変化 %+.2f°（どちらも 0.5 以内 = 進行方向を固定・D が効かない）・前後の速さ %.2f m/s（最高速 %.2f の 0.8〜1.02 倍 = 走り続けている・Shift で加速しない）・壁 %d 回（0 が条件）・自由アングル %s"),
			                      W, dYaw, V, VMax, Wn, P->FreeLookStateName());
			break;
		}''', name="k4")
wr(P, s, crlf)

# ---------------- Pawn ----------------
s, crlf, P = rd("XGearCCPawn.h")
s = rep(s, "\tbool IsFreeLookLocked() const { return FreeLook != EFreeLook::Off; }",
        "\tbool IsFreeLookLocked() const { return FreeLook == EFreeLook::On; }   // 🔴 段 2 p23: 固定は押している間（入）だけ。戻りの間は舵を返す", name="ph")
wr(P, s, crlf)

s, crlf, P = rd("XGearCCPawn.cpp")
s = rep(s, "	case EFreeLook::Return: return TEXT(\"戻り中（進行方向を固定）\");",
        "	case EFreeLook::Return: return TEXT(\"戻り中（カメラだけ・舵は返した）\");", name="p1")
s = rep(s, "					FreeLook = EFreeLook::Return;  // なめらか = カメラは時定数で戻る・🔴 戻り切るまで舵を渡さない（進行方向の固定を続ける）",
        "					FreeLook = EFreeLook::Return;  // なめらか = カメラだけが時定数で戻る。🔴 舵は離した時に返す（戻り切るまで待たせると、振り向いた後 最大 0.6 秒 A / D が効かない）", name="p2")
s = rep(s, "TEXT(\"[CC-AIM] 自由アングル 戻り切った（%.2f 秒・時定数 %.2f s）= 進行方向の固定を外した\")",
        "TEXT(\"[CC-AIM] 自由アングル 戻り切った（%.2f 秒・時定数 %.2f s）= カメラが船首へ戻った（舵は離した時に返してある）\")", name="p3")
s = rep(s, "	if (Move) { Move->bHeadingLock = (FreeLook != EFreeLook::Off) || bFreeLookWant; }",
        "	if (Move) { Move->bHeadingLock = (FreeLook == EFreeLook::On) || bFreeLookWant; }", name="p4")
s = rep(s, "		St = 0.f;            // 🔴 進行方向を固定 = A / D も照準の舵も効かない（戻り切るまで = 戻りの間も渡さない）",
        "		St = 0.f;            // 🔴 進行方向を固定 = A / D も照準の舵も効かない（押している間だけ。離したらすぐ舵が効く）", name="p5")
wr(P, s, crlf)

# ---------------- HUD ----------------
s, crlf, P = rd("XGearCCHUD.cpp")
s = rep(s, '''			const FString Lab = (Me->FreeLook == AXGearCCPawn::EFreeLook::On) ? FString(TEXT("自由アングル ・ 進行方向を固定")) : FString(TEXT("船首へ戻り中"));''',
        '''			const FString Lab = TEXT("自由アングル ・ 進行方向を固定");   // 🔴 段 2 p23: 固定は押している間だけ = 札も入っている間だけ''', name="u1")
wr(P, s, crlf)
print("ok")
