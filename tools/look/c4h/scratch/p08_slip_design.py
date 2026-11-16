# -*- coding: utf-8 -*-
# C-4H p08: 旋回半径の「設計」= 横すべり込みの閉じた式（軌跡の半径）。組 0 の実測 = 10.89m（無しの式 11.57m）・アイドリング前進 5.16m（無しの式 4.65m = +11%）
from patchlib import rd, wr, rep
import io, os
s, crlf, P = rd("XGearCCMovement.h")
s = rep(s, '''	float BoostFrac() const;       // 0〜1''', '''	float DesignTurnRadiusM(float SpeedMps, float CapMps, float* OutYawRateDeg = nullptr) const;   // 舵いっぱいの定常の旋回の軌跡の半径（横すべり込み）
	float BoostFrac() const;       // 0〜1''')
wr(P, s, crlf)
s, crlf, P = rd("XGearCCMovement.cpp")
s = rep(s, '''float UXGearCCMovement::DesignYawRateDeg(float SpeedMps, bool bBrakeHeld) const
{''', '''float UXGearCCMovement::DesignTurnRadiusM(float SpeedMps, float CapMps, float* OutYawRateDeg) const
{
	// 舵いっぱいの定常の旋回 = 軌跡の半径（合計の速さ ÷ 舵の利き）。向きが先に回り、速度が遅れて付いてくる = 横すべりの定常は ω × 前後の速さ ÷ グリップ。
	// 合計の速さ（前後 + 横）が頭打ち（CapMps）を超えるぶんは前後の速さが落ちる → 前後の速さと舵の利きを繰り返しで解く
	const float G = FMath::Max(Grip(), 0.05f);
	float VF = FMath::Abs(SpeedMps), W = 0.f, VR = 0.f;
	for (int32 i = 0; i < 40; ++i)
	{
		W = FMath::DegreesToRadians(DesignYawRateDeg(VF));
		VR = W * VF / G;
		if (CapMps > 0.f && VF * VF + VR * VR > CapMps * CapMps * 1.0001f)
		{
			VF = 0.5f * (VF + CapMps / FMath::Sqrt(1.f + FMath::Square(W / G)));
		}
		else { break; }
	}
	if (OutYawRateDeg) { *OutYawRateDeg = FMath::RadiansToDegrees(W); }
	return FMath::Sqrt(VF * VF + VR * VR) / FMath::Max(W, 1e-4f);
}

float UXGearCCMovement::DesignYawRateDeg(float SpeedMps, bool bBrakeHeld) const
{''')
wr(P, s, crlf)

s, crlf, P = rd("XGearCCGameMode.cpp")
s = rep(s, '''		auto Rad = [&](float V) { return V / FMath::Max(FMath::DegreesToRadians(M->DesignYawRateDeg(V)), 1e-4f); };
''', '''		auto Rad = [&](float V) { return M->DesignTurnRadiusM(V, FMath::Max(V, M->VMaxMps)); };   // 横すべり込み（軌跡の半径）
''')
s = rep(s, '''旋回半径（式）: アイドリング前進（%.2f m/s）%.2f / 最高速 %.2f / ブースト %.2f m ｜''', '''旋回半径（式・横すべり込み）: アイドリング前進（%.2f m/s）%.2f / 最高速 %.2f / ブースト %.2f m ｜''')
s = rep(s, '''			RigWT = P->Move->DesignYawRateDeg(RigVT);
			const float Rd = RigVT / FMath::Max(FMath::DegreesToRadians(RigWT), 1e-3f);
''', '''			RigWT = P->Move->DesignYawRateDeg(RigVT);
			RigRT = P->Move->DesignTurnRadiusM(RigVT, FMath::Max(RigVT, P->Move->VMaxMps), &RigWSlip);   // 🔴 設計 = 横すべり込みの軌跡の半径（頭打ち = その点の速さ）
			const float Rd = RigRT;
''')
s = rep(s, '''				       TEXT(" ｜ 設計: 速さ %.2f m/s・舵の利き %.2f°/s・半径 %.2f m ｜ 横すべり %.2f m/s ｜ 壁 %d 回 ｜ 合計の速さ %.3f m/s ｜ 挙動の組 %d"),
				       Roles[RoleI].Key, ModeName[Mode], VFw, Wd, V / FMath::Max(FMath::DegreesToRadians(Wd), 1e-3f), 180.f / FMath::Max(Wd, 1e-3f),
				       RigVT, RigWT, RigVT / FMath::Max(FMath::DegreesToRadians(RigWT), 1e-3f), P->Move->SideSpeedMps,
				       P->Move->WallHits - RigWall0, V, HandIdx());''', '''				       TEXT(" ｜ 設計: 速さ %.2f m/s・舵の利き %.2f°/s・半径 %.2f m（横すべり込みの式。横すべり無しの式 = %.2f m・舵の利き %.2f°/s）｜ 横すべり %.2f m/s ｜ 壁 %d 回 ｜ 合計の速さ %.3f m/s ｜ 挙動の組 %d"),
				       Roles[RoleI].Key, ModeName[Mode], VFw, Wd, V / FMath::Max(FMath::DegreesToRadians(Wd), 1e-3f), 180.f / FMath::Max(Wd, 1e-3f),
				       RigVT, RigWSlip, RigRT, RigVT / FMath::Max(FMath::DegreesToRadians(RigWT), 1e-3f), RigWT, P->Move->SideSpeedMps,
				       P->Move->WallHits - RigWall0, V, HandIdx());''')
wr(P, s, crlf)
s, crlf, P = rd("XGearCCGameMode.h")
s = rep(s, '''	float RigVT = 0.f, RigWT = 0.f, RigYawAcc = 0.f;''', '''	float RigRT = 0.f, RigWSlip = 0.f;                    // 段 3 の設計の半径（横すべり込み）とそのときの舵の利き
	float RigVT = 0.f, RigWT = 0.f, RigYawAcc = 0.f;''')
wr(P, s, crlf)
s, crlf, P = rd("XGearCCHUD.cpp")
s = rep(s, '''		const float Rc = Mv->VMaxMps / FMath::Max(FMath::DegreesToRadians(Mv->DesignYawRateDeg(Mv->VMaxMps)), 1e-4f);
''', '''		const float Rc = Mv->DesignTurnRadiusM(Mv->VMaxMps, Mv->VMaxMps);
''')
wr(P, s, crlf)
# gate: ±10% → 設計は横すべり込み = ±5%
P = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))), "xgear_gate_table.py")
g = io.open(P, encoding="utf-8").read()
g = rep(g, "ok = st_ok and worst <= 0.10 and hits == 0", "ok = st_ok and worst <= tol and hits == 0")
g = rep(g, "    worst = max(abs(float(m.group(3)) / float(m.group(4)) - 1.0) for m in tr)\n    hits = sum(int(m.group(5)) for m in tr)   # 🔴 旋回の間に壁へ触れた回", "    worst = max(abs(float(m.group(3)) / float(m.group(4)) - 1.0) for m in tr)\n    # 設計 = 横すべり込みの式（C-4H のログ）なら ±5%・前のログ（横すべり無しの式 11.57m）は ±10% のまま\n    tol = 0.05 if any('横すべり込みの式' in l for l in lines) else 0.10\n    hits = sum(int(m.group(5)) for m in tr)   # 🔴 旋回の間に壁へ触れた回")
g = rep(g, "旋回半径 v/ω ÷ 設計 m（±10%%・最大のずれ %.1f%%・旋回の間の壁 %d 回 = 0 が条件・%d 行）: %s' % (\n        dy, dsg, worst * 100.0, hits, len(tr),", "旋回半径 v/ω ÷ 設計 m（±%.0f%%・最大のずれ %.1f%%・旋回の間の壁 %d 回 = 0 が条件・%d 行）: %s' % (\n        dy, dsg, tol * 100.0, worst * 100.0, hits, len(tr),")
io.open(P, "w", encoding="utf-8", newline="\n").write(g)
print("ok")
