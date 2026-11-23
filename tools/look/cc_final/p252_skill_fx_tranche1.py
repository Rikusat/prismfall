# -*- coding: utf-8 -*-
"""p252 — C（VFX）の続き: スキルごとの効果の 1 回目のまとまり（xgear.CCFxP1 のビット 8・既定は切 = 批評のラウンドの前）+ 撮るリグにスキルを起こす命令。
   今の見えの地図 = tools/look/beta/vfx/skill_map.md。足すのは手元の見えだけ（複製・口・規則は足さない = クライアントが今 受け取っている物だけを読む）。
   1. ブレードラッシュ（今 = 世界に何も無い）: 機体の位置の差から速さを読み（0.12 秒の窓・45 m/s 超）、突進の道に刃の形の残光（床と平行 + 縦の 2 枚・脇の速度の線）を 0.6 秒。
   2. サテライトレイの着弾（今 = 絵が無い）: 前触れの区画（種類 4）の終わりの時刻を越えた瞬間に 1 回 = 縦の光の柱（0.55 秒で細く消える）+ 床の多角形の輪 + 割れ目の線 + 当たりの欠片。
   3. リコンスキャン（今 = 世界に何も無い）: 味方にだけ届く印（HP つき = スキャンの印）が増えた瞬間に、味方のオペレーターから広がる細い輪（0.8 秒・目盛りつき）。敵の画面には出ない（印が届かない）。
   4. ゲートインパクト / ジャミングパルス（今 = 同じ輪）: 描き分ける。衝撃 = 多角形の 2 重の輪が広がる + 外へ走る割れ目 / ジャミング = 封印の紫の破線の輪（揺らぐ）。
   5. 結晶の天蓋: 骨 3 本 → 経線 6 本 + 緯線 2 本 = 格子の網。
   6. リペアビーム: 出し手の足元の緑の輪 + 相手の上の「＋」（docs/89 §4.3 の見え）。
   7. スタンビーム: まっすぐな帯 → 稲妻の折れ線（麻痺で振れが大きい）。
   8. 結晶の壁: 節ごとに切り子の線（Λ 形の稜と頂の山）。箱の大きさは変えない（見た目 = 判定）。
   リグ: xgear.CCVfxDo skill:<q|e|f|alt>[:<役 0〜4>[:<押す秒>]] = 自機の入力の欄を rig が押す（製品の入力の道）。起こす前に再使用・奥の手・EN を満たす（リグだけ・GameMode = サーバーの側）。
   py -3 -X utf8 tools/look/cc_final/p252_skill_fx_tranche1.py"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")

DETECT = r'''	if (WallsV.Num() > 0) { bSkillGeom = true; }
	// ════ p252: スキルごとの効果（xgear.CCFxP1 のビット 8）。読むのは、このクライアントが今 受け取っている物だけ（機体の位置・区画・味方の印）════
	const bool bSk8 = (XGearCCCfg::FxP1() & 8) != 0 && XGearCCVfx::On(W);
	if (bSk8)
	{
		// ① ブレードラッシュ: 位置の差から速さを読む（0.12 秒の窓 = 30 /s で届く他機の姿でも 1 フレームの跳ねで誤らない）
		for (int32 Ti = 0; Ti < 2; ++Ti)
		{
			for (AActor* E : TeamActors[Ti])
			{
				const AXGearCCPawn* P = Cast<AXGearCCPawn>(E);
				if (!P || P->RoleIdx != 0) { continue; }
				FRushWin& Rw = RushWin.FindOrAdd(P);
				const FVector NowP = P->GetActorLocation();
				Rw.Cool = FMath::Max(0.f, Rw.Cool - DeltaSeconds);
				if (!Rw.bInit || P->bDead) { Rw.bInit = true; Rw.P0 = NowP; Rw.T = 0.f; continue; }
				Rw.T += DeltaSeconds;
				if (Rw.T >= 0.12f)
				{
					const float DistM = float(FVector::Dist2D(Rw.P0, NowP)) / 100.f;
					const float Spd = DistM / Rw.T;
					if (Spd > 45.f && DistM < 14.f && Rw.Cool <= 0.f)   // 突進 = 63 m/s（22 m ÷ 0.35 秒）。14 m 超の跳び = 置き直し・復帰
					{
						FSkillFx Fx; Fx.Kind = 1; Fx.Pos = Rw.P0; Fx.Pos2 = NowP; Fx.Team = P->Team; Fx.Dur = 0.60f; Fx.Pawn = P;
						SkillFx.Add(Fx);
						Rw.Cool = 1.5f;
						UE_LOG(LogTemp, Warning, TEXT("[CC-SKFX] ブレードラッシュの残光: %s（チーム %d）・窓の速さ %.0f m/s（線 45）"), *P->GetName(), P->Team, Spd);
					}
					Rw.P0 = NowP; Rw.T = 0.f;
				}
			}
		}
		// ③ リコンスキャン: 味方にだけ届く印のうち HP つき（= スキャンの印）の終わりの時刻が伸びた = 今 かけた
		const AXGearCCTeamState* Ts8 = AXGearCCTeamState::Get(W, LocalTeamEarly);
		if (Ts8 && GSv)
		{
			float MaxEnd = 0.f;
			for (const FXGearCCMark& M : Ts8->Marks) { if (M.TargetHP >= 0) { MaxEnd = FMath::Max(MaxEnd, M.EndTime); } }
			if (MaxEnd > ScanMarkEnd + 1.5f && MaxEnd - GSv->Now() > Skill::ScanSec - 1.0f)
			{
				for (AActor* E : TeamActors[FMath::Clamp(LocalTeamEarly, 0, 1)])
				{
					const AXGearCCPawn* P = Cast<AXGearCCPawn>(E);
					if (!P || P->RoleIdx != 3 || P->bDead || P->bIsDecoy) { continue; }
					FSkillFx Fx; Fx.Kind = 2; Fx.Pos = P->GetActorLocation(); Fx.Team = P->Team; Fx.Dur = 0.80f; Fx.R = Skill::ScanRM;
					SkillFx.Add(Fx);
					UE_LOG(LogTemp, Warning, TEXT("[CC-SKFX] リコンスキャンの輪: %s から r %.0f m（味方の印の終わり %.1f → %.1f）"), *P->GetName(), Skill::ScanRM, ScanMarkEnd, MaxEnd);
					break;
				}
			}
			ScanMarkEnd = FMath::Max(ScanMarkEnd, MaxEnd);
		}
		// ② サテライトレイ: 前触れの区画を覚え、終わりの時刻を越えた瞬間に 1 回（区画が配列から消える刻みに依らない）
		if (GSv)
		{
			for (const FXGearCCField& Fd : GSv->Fields)
			{
				if (Fd.Kind != 4 || GSv->Now() >= Fd.EndTime) { continue; }
				const uint32 Key = HashCombine(GetTypeHash(FVector(Fd.Pos)), GetTypeHash(Fd.EndTime));
				if (!RayPending.Contains(Key)) { FSkillFx Fx; Fx.Kind = 3; Fx.Pos = FVector(Fd.Pos); Fx.Team = int32(Fd.Team); Fx.Dur = 0.55f; Fx.R = Fd.R; Fx.T = Fd.EndTime; RayPending.Add(Key, Fx); }
			}
			for (auto It = RayPending.CreateIterator(); It; ++It)
			{
				const float EndT = It.Value().T;
				if (GSv->Now() < EndT) { continue; }
				if (GSv->Now() - EndT < 0.5f)
				{
					FSkillFx Fx = It.Value(); Fx.T = 0.f;
					SkillFx.Add(Fx);
					XGearCCVfx::Hit(W, Fx.Pos, FVector::UpVector, Fx.Team, LocalTeamEarly, 1, false, Fx.R);   // 当たりの欠片（重い弾の当たりの系 = 新しい資産なし）
					UE_LOG(LogTemp, Warning, TEXT("[CC-SKFX] サテライトレイの着弾: (%.0f, %.0f) r %.1f m（終わりの時刻から %.2f 秒）"), Fx.Pos.X, Fx.Pos.Y, Fx.R, GSv->Now() - EndT);
				}
				It.RemoveCurrent();
			}
		}
	}
	else if (SkillFx.Num() > 0 || RayPending.Num() > 0) { SkillFx.Reset(); RayPending.Reset(); }
	for (int32 i = SkillFx.Num() - 1; i >= 0; --i)
	{
		FSkillFx& Fx = SkillFx[i];
		Fx.T += DeltaSeconds;
		if (Fx.Kind == 1 && Fx.T < 0.40f && Fx.Pawn.IsValid() && !Fx.Pawn->bDead) { Fx.Pos2 = Fx.Pawn->GetActorLocation(); }   // 突進の間は先が機体に付く
		if (Fx.T >= Fx.Dur) { SkillFx.RemoveAtSwap(i); }
	}
	if (SkillFx.Num() > 0) { bSkillGeom = true; }
'''

DRAW = r'''	// ════ p252: スキルごとの効果の、時間で消える物（突進の残光・スキャンの輪・サテライトレイの着弾）と、壁の切り子の線 ════
	if (bSk8)
	{
		const FVector UpV = FVector::UpVector;
		for (const FSkillFx& Fx : SkillFx)
		{
			const float K = FMath::Clamp(Fx.T / FMath::Max(Fx.Dur, 0.01f), 0.f, 1.f);
			const FLinearColor Tc = XGearCCCfg::TeamColor(Fx.Team, LocalTeam);
			if (Fx.Kind == 1)
			{
				const FVector A0 = Fx.Pos + FVector(0.f, 0.f, 55.f), B0 = Fx.Pos2 + FVector(0.f, 0.f, 55.f);
				if (FVector::DistSquared(A0, B0) < FMath::Square(80.f)) { continue; }
				const FVector Ax = (B0 - A0).GetSafeNormal();
				const FVector RtV = FVector::CrossProduct(UpV, Ax).GetSafeNormal();
				FLinearColor Cm = FLinearColor(Tc.R * 0.7f + 0.3f, Tc.G * 0.7f + 0.3f, Tc.B * 0.7f + 0.3f, 1.f) * (11.f * (1.f - K));
				Cm.A = 0.85f * (1.f - K);
				const FLinearColor C0(Cm.R * 0.15f, Cm.G * 0.15f, Cm.B * 0.15f, 0.f);
				QuadT(A0, B0, RtV * 4.f, RtV * 46.f, C0, Cm);    // 床と平行の刃（機体の側が太い）
				QuadT(A0, B0, UpV * 2.f, UpV * 34.f, C0, Cm);    // 縦の刃
				for (int32 s = -1; s <= 1; s += 2)
				{
					const FLinearColor Cs(Cm.R * 0.55f, Cm.G * 0.55f, Cm.B * 0.55f, Cm.A * 0.7f);
					Quad(A0 + RtV * (float(s) * 88.f) + Ax * 140.f, B0 + RtV * (float(s) * 88.f) - Ax * 70.f, UpV * 3.f, C0, Cs);   // 脇の速度の線
				}
			}
			else if (Fx.Kind == 2)
			{
				const float Ke = 1.f - FMath::Square(1.f - K);
				const float Rr = Fx.R * 100.f * Ke;
				const FVector Ct = Fx.Pos - FVector(0.f, 0.f, 30.f);
				FLinearColor Cr = FLinearColor(Tc.R * 0.5f + 0.5f, Tc.G * 0.5f + 0.5f, Tc.B * 0.5f + 0.5f, 1.f) * (7.f * (1.f - K));
				Cr.A = 0.75f * (1.f - K);
				FVector Pv = Ct + FVector(Rr, 0.f, 0.f);
				for (int32 k = 1; k <= 72; ++k)
				{
					const float A = 6.2831853f * float(k) / 72.f;
					const FVector Dn(FMath::Cos(A), FMath::Sin(A), 0.f);
					const FVector Cu = Ct + Dn * Rr;
					Quad(Pv, Cu, FVector(0.f, 0.f, 9.f), Cr, Cr);
					if (k % 6 == 0) { const FVector Sd = FVector::CrossProduct(Dn, UpV) * 6.f; Quad(Ct + Dn * (Rr - 320.f), Cu, Sd, Cr, Cr); }   // 目盛り（30° ごと・内へ 3.2 m）
					Pv = Cu;
				}
			}
			else if (Fx.Kind == 3)
			{
				const FVector Ct = Fx.Pos - FVector(0.f, 0.f, 30.f);
				const float Fd1 = 1.f - K;
				FLinearColor Cr = FLinearColor(1.f, 0.28f, 0.18f, 1.f) * (20.f * Fd1);
				Cr.A = 0.9f * Fd1;
				FLinearColor Cw = FLinearColor(1.f, 0.92f, 0.82f, 1.f) * (26.f * Fd1);
				Cw.A = Fd1;
				const FVector U0 = Ct + FVector(0.f, 0.f, 20.f), U1 = Ct + FVector(0.f, 0.f, 6000.f);
				const FVector SdU = FVector::CrossProduct(UpV, (CamP - U0).GetSafeNormal()).GetSafeNormal() * (Fx.R * 100.f * 0.34f * Fd1 + 6.f);
				QuadT(U0, U1, SdU, SdU * 0.25f, Cr, FLinearColor(Cr.R * 0.3f, Cr.G * 0.3f, Cr.B * 0.3f, Cr.A * 0.4f));   // 光の柱（細くなって消える）
				QuadT(U0, U1, SdU * 0.30f, SdU * 0.08f, Cw, FLinearColor(Cw.R * 0.3f, Cw.G * 0.3f, Cw.B * 0.3f, Cw.A * 0.4f));   // 白い芯
				const float Rr = Fx.R * 100.f * (0.55f + 0.65f * (1.f - FMath::Square(1.f - K)));
				for (int32 k = 0; k < 16; ++k)
				{
					const float A0 = 6.2831853f * float(k) / 16.f, A1 = 6.2831853f * float(k + 1) / 16.f;
					const FVector D0(FMath::Cos(A0), FMath::Sin(A0), 0.f), D1(FMath::Cos(A1), FMath::Sin(A1), 0.f);
					Quad(Ct + D0 * Rr, Ct + D1 * Rr, FVector(0.f, 0.f, 6.f + 20.f * Fd1), Cr, Cr);   // 床の多角形の輪
					if (k % 2 == 0) { const FVector Sd = FVector::CrossProduct(D0, UpV) * 7.f; QuadT(Ct + D0 * (Rr * 0.35f), Ct + D0 * Rr, Sd * 0.3f, Sd, FLinearColor(Cr.R * 0.3f, Cr.G * 0.3f, Cr.B * 0.3f, Cr.A * 0.5f), Cr); }   // 割れ目
				}
			}
		}
		// ⑧ 結晶の壁: 節ごとの切り子の線（表と裏に Λ 形の稜 + 頂の山）。箱の大きさは変えない
		if (WallsV.Num() > 0)
		{
			const AXGearCCGameState* GSw8 = AXGearCCGameState::Get(W);
			const float Now8 = GSw8 ? GSw8->Now() : W->GetTimeSeconds();
			for (const AXGearCCWall* Wl : WallsV)
			{
				const float Gk = FMath::Clamp((Now8 - (Wl->SolidTime - Skill::WallGrowSec)) / FMath::Max(Skill::WallGrowSec, 0.01f), 0.f, 1.f);
				if (Gk <= 0.02f) { continue; }
				const FLinearColor Tw = XGearCCCfg::TeamColor(Wl->Team, LocalTeam);
				const FLinearColor Cf = FLinearColor(Tw.R * 0.6f + 0.4f, Tw.G * 0.6f + 0.4f, Tw.B * 0.6f + 0.4f, 1.f) * 4.5f;
				const float Yr = FMath::DegreesToRadians(float(Wl->GetActorRotation().Yaw));
				const FVector Rt2(-FMath::Sin(Yr), FMath::Cos(Yr), 0.f), Fw2(FMath::Cos(Yr), FMath::Sin(Yr), 0.f);
				const FVector Hw = Rt2 * (Skill::WallNodeWM * 50.f), Ht = Fw2 * (Skill::WallThickM * 50.f), Uh(0.f, 0.f, Skill::WallHeightM * 100.f * Gk);
				auto LineF = [&](const FVector& La, const FVector& Lb)
				{
					const FVector Sd = FVector::CrossProduct((Lb - La).GetSafeNormal(), (CamP - Lb).GetSafeNormal()).GetSafeNormal() * 3.5f;
					Quad(La, Lb, Sd, Cf, Cf);
				};
				for (int32 i = 0; i < AXGearCCWall::NodeN; ++i)
				{
					if ((Wl->Mask & (1 << i)) == 0) { continue; }
					const FVector Cn = Wl->GetActorLocation() + AXGearCCWall::NodeOffsetCm(i, float(Wl->GetActorRotation().Yaw)) + FVector(0.f, 0.f, 4.f);
					const float Sh = ((i * 37) % 5 - 2) * 0.09f;   // 節ごとに稜の位置をずらす（同じ形の並びにしない）
					for (int32 s = -1; s <= 1; s += 2)
					{
						const FVector Fo = Ht * float(s) * 1.02f;
						const FVector BL = Cn - Hw + Fo, BR = Cn + Hw + Fo;
						const FVector Apex = Cn + Hw * Sh + Fo + Uh * 0.985f;
						const FVector MidP = Cn + Hw * (Sh * 0.5f) + Fo + Uh * 0.55f;
						LineF(BL + Uh * 0.18f, MidP); LineF(BR + Uh * 0.30f, MidP); LineF(MidP, Apex);   // Λ 形の稜
						LineF(BL + Uh * 0.80f, Apex); LineF(BR + Uh * 0.72f, Apex);                   // 頂の山
					}
				}
			}
		}
	}
	// 🔴 段 4 波 2: 結晶の壁の縁（置いた側の色の線）。'''

RING5 = r'''				if (bSk8 && Fd.Kind == 5)
				{
					// p252 ④: ゲートインパクト（r 14 m）とジャミングパルス（r 16 m）を描き分ける。区画の長さ 0.45 秒の中で広がる
					const bool bPulse = FMath::IsNearlyEqual(Fd.R, Skill::PulseRM, 0.5f);
					const float K5 = FMath::Clamp(1.f - (Fd.EndTime - GSv->Now()) / 0.45f, 0.f, 1.f);
					const float Rr = Fd.R * 100.f * (0.25f + 0.75f * (1.f - FMath::Square(1.f - K5)));
					FLinearColor Cc = bPulse ? FLinearColor(0.72f, 0.52f, 1.f, 1.f) * 11.f : C;   // ジャミング = 封印の紫
					Cc.A = 0.9f * (1.f - 0.5f * K5);
					const FLinearColor Cd(Cc.R * 0.35f, Cc.G * 0.35f, Cc.B * 0.35f, Cc.A * 0.6f);
					const int32 Ns = bPulse ? 44 : 14;
					const float Tj = FMath::FloorToFloat(W->GetTimeSeconds() * 30.f);
					for (int32 k = 0; k < Ns; ++k)
					{
						if (bPulse && (k % 2) == 1) { continue; }   // 破線
						const float A0 = 6.2831853f * float(k) / float(Ns), A1 = 6.2831853f * float(k + 1) / float(Ns);
						const FVector D0(FMath::Cos(A0), FMath::Sin(A0), 0.f), D1(FMath::Cos(A1), FMath::Sin(A1), 0.f);
						const float Jit = bPulse ? 1.f + 0.05f * (FMath::Frac(FMath::Sin(float(k) * 12.9898f + Tj * 78.233f) * 43758.5f) - 0.5f) : 1.f;   // ジャミング = 揺らぐ
						Quad(Ct + D0 * (Rr * Jit), Ct + D1 * (Rr * Jit), FVector(0.f, 0.f, bPulse ? 10.f : 18.f), Cc, Cc);
						if (!bPulse)
						{
							Quad(Ct + D0 * (Rr * 0.80f), Ct + D1 * (Rr * 0.80f), FVector(0.f, 0.f, 6.f), Cd, Cd);   // 内の輪
							const FVector Sd = FVector::CrossProduct(D0, FVector::UpVector) * 6.f;
							QuadT(Ct + D0 * (Rr * 0.50f), Ct + D0 * Rr, Sd * 0.25f, Sd, Cd, Cc);                    // 外へ走る割れ目
						}
						else if ((k % 4) == 0)
						{
							const FVector Sd = FVector::CrossProduct(D0, FVector::UpVector) * 5.f;
							QuadT(Ct + D0 * (Rr * Jit), Ct + D0 * (Rr * 0.86f), Sd, Sd * 0.2f, Cc, Cd);             // 内へ向くとげ
						}
					}
					continue;
				}
				if (bSk8 && Fd.Kind == 3)
				{
					// p252 ⑤: 天蓋 = 格子の網（経線を 3 本 足して 6 本・緯線 2 本）
					for (int32 m = 0; m < 3; ++m)
					{
						const float Az = 3.14159265f * (float(m) + 0.5f) / 3.f;
						const FVector Hd(FMath::Cos(Az), FMath::Sin(Az), 0.f);
						FVector Pv = Ct + Hd * (Fd.R * 100.f);
						for (int32 k = 1; k <= 16; ++k)
						{
							const float El = 3.14159265f * float(k) / 16.f;
							const FVector Cu = Ct + Hd * (FMath::Cos(El) * Fd.R * 100.f) + FVector(0.f, 0.f, FMath::Sin(El) * Fd.R * 100.f);
							const FVector Sd = FVector::CrossProduct((Cu - Pv).GetSafeNormal(), (CamP - Cu).GetSafeNormal()).GetSafeNormal() * 6.f;
							Quad(Pv, Cu, Sd, C, C);
							Pv = Cu;
						}
					}
					for (int32 l = 1; l <= 2; ++l)
					{
						const float El = FMath::DegreesToRadians(30.f * float(l));
						const float Rl = FMath::Cos(El) * Fd.R * 100.f, Zl = FMath::Sin(El) * Fd.R * 100.f;
						FVector Pv = Ct + FVector(Rl, 0.f, Zl);
						for (int32 k = 1; k <= 36; ++k)
						{
							const float A = 6.2831853f * float(k) / 36.f;
							const FVector Cu = Ct + FVector(FMath::Cos(A) * Rl, FMath::Sin(A) * Rl, Zl);
							const FVector Sd = FVector::CrossProduct((Cu - Pv).GetSafeNormal(), (CamP - Cu).GetSafeNormal()).GetSafeNormal() * 6.f;
							Quad(Pv, Cu, Sd, C, C);
							Pv = Cu;
						}
					}
				}
				FVector Prev = Ct + FVector(Fd.R * 100.f, 0.f, 0.f);
'''

REPAIR = r'''					const FLinearColor G = FLinearColor(0.15f, 1.f, 0.35f, 1.f) * (9.f + 3.f * FMath::Sin(Tm * 9.f));
					if (bSk8)
					{
						// p252 ⑥: 出し手の足元の緑の輪 + 相手の上の「＋」（docs/89 §4.3）
						FLinearColor Gr(G.R * 0.55f, G.G * 0.55f, G.B * 0.55f, 0.6f);
						const FVector Cf0 = P->GetActorLocation() - FVector(0.f, 0.f, 30.f);
						FVector Pr = Cf0 + FVector(160.f, 0.f, 0.f);
						for (int32 k = 1; k <= 24; ++k)
						{
							const float Ang = 6.2831853f * float(k) / 24.f;
							const FVector Cu = Cf0 + FVector(FMath::Cos(Ang), FMath::Sin(Ang), 0.f) * 160.f;
							Quad(Pr, Cu, FVector(0.f, 0.f, 8.f), Gr, Gr);
							Pr = Cu;
						}
						const FVector CamRt = FRotationMatrix(CamR).GetUnitAxis(EAxis::Y), CamUp = FRotationMatrix(CamR).GetUnitAxis(EAxis::Z);
						const FVector Pc = A->GetActorLocation() + FVector(0.f, 0.f, 200.f + 10.f * FMath::Sin(Tm * 4.f));
						Quad(Pc - CamRt * 24.f, Pc + CamRt * 24.f, CamUp * 6.f, G, G);
						Quad(Pc - CamUp * 24.f, Pc + CamUp * 24.f, CamRt * 6.f, G, G);
					}
'''

STUN = r'''					if (bSk8)
					{
						// p252 ⑦: 稲妻の折れ線（麻痺で振れが大きい・1/24 秒ごとに形が変わる）
						const FVector Dn = P2 - P0;
						const FVector Perp = Side.GetSafeNormal();
						const int32 Nz = FMath::Clamp(int32(Dn.Size() / 180.0), 4, 14);
						const float Tz = FMath::FloorToFloat(Tm * 24.f);
						FVector Pz = P0;
						for (int32 k = 1; k <= Nz; ++k)
						{
							const float J = (k == Nz) ? 0.f : (FMath::Frac(FMath::Sin(float(k) * 12.9898f + Tz * 78.233f) * 43758.5f) - 0.5f) * 2.f * (bStunned ? 34.f : 20.f);
							const FVector Cu = P0 + Dn * (float(k) / float(Nz)) + Perp * J;
							Quad(Pz, Cu, Side, Am, Am);
							Pz = Cu;
						}
					}
					else { Quad(P0, P2, Side, Am, Am); }
'''

EDITS = [
    (os.path.join(X, "XGearCCCombatView.cpp"), [
        ("\tif (WallsV.Num() > 0) { bSkillGeom = true; }\n", DETECT),
        ("\t// 🔴 段 4 波 2: 結晶の壁の縁（置いた側の色の線）。", DRAW),
        ("\t\t\t\tFVector Prev = Ct + FVector(Fd.R * 100.f, 0.f, 0.f);\n", RING5),
        ("\t\t\t\t\tconst FLinearColor G = FLinearColor(0.15f, 1.f, 0.35f, 1.f) * (9.f + 3.f * FMath::Sin(Tm * 9.f));\n", REPAIR),
        ("\t\t\t\t\tQuad(P0, P2, Side, Am, Am);\n", STUN),
    ]),
    (os.path.join(X, "XGearCCCombatView.h"), [
        ("\tTArray<FGhost> Ghosts;\n",
         "\tTArray<FGhost> Ghosts;\n"
         "\t// p252: スキルごとの効果（xgear.CCFxP1 のビット 8）の、時間で消える物。手元の見えだけ（複製しない）\n"
         "\tstruct FSkillFx { int32 Kind = 0; FVector Pos = FVector::ZeroVector, Pos2 = FVector::ZeroVector; int32 Team = 0; float T = 0.f, Dur = 0.5f, R = 0.f; TWeakObjectPtr<const AXGearCCPawn> Pawn; };   // Kind 1 突進の残光 / 2 スキャンの輪 / 3 サテライトレイの着弾\n"
         "\tTArray<FSkillFx> SkillFx;\n"
         "\tstruct FRushWin { FVector P0 = FVector::ZeroVector; float T = 0.f, Cool = 0.f; bool bInit = false; };\n"
         "\tTMap<TWeakObjectPtr<const AXGearCCPawn>, FRushWin> RushWin;   // 突進を位置の差から読む窓（0.12 秒）\n"
         "\tTMap<uint32, FSkillFx> RayPending;                            // サテライトレイの前触れ（T = 終わりの時刻）\n"
         "\tfloat ScanMarkEnd = 0.f;                                      // 味方の印（HP つき）の終わりの時刻の最大\n"),
    ]),
    (os.path.join(X, "XGearCCPawn.h"), [
        ("\tbool bRigDriven = false;\n",
         "\tbool bRigDriven = false;\n"
         "\tint32 RigSkillMask = 0;          // p252: 撮るリグ（xgear.CCVfxDo skill:…）が押すスキルの鍵（1 Q / 2 E / 4 F / 8 右クリック）。複製しない\n"
         "\tfloat RigSkillUntil = -1.f;      //        押し終わる世界の時刻\n"),
    ]),
    (os.path.join(X, "XGearCCPawn.cpp"), [
        ("\tMove->FireYawDeg = R.Yaw;\n\tMove->FirePitchDeg = R.Pitch;\n",
         "#if !UE_BUILD_SHIPPING\n"
         "\tif (RigSkillUntil > GetWorld()->GetTimeSeconds())\n"
         "\t{\n"
         "\t\t// p252: 撮るリグがスキルの鍵を押す（製品の入力の道 = 入力の欄を書くだけ）\n"
         "\t\tif (RigSkillMask & 1) { Move->bSkillQ = true; }\n"
         "\t\tif (RigSkillMask & 2) { Move->bSkillE = true; }\n"
         "\t\tif (RigSkillMask & 4) { Move->bSkillF = true; }\n"
         "\t\tif (RigSkillMask & 8) { Move->bSkillAlt = true; }\n"
         "\t}\n"
         "#endif\n"
         "\tMove->FireYawDeg = R.Yaw;\n\tMove->FirePitchDeg = R.Pitch;\n"),
    ]),
    (os.path.join(X, "XGearCCGameMode.cpp"), [
        ("\tif (!Rules) { UE_LOG(LogTemp, Error, TEXT(\"[CC-VFX] 🔴 リグ xgear.CCVfxDo: 規則が無い（xgear.CCMatch 1 と一緒に回す）= 倒す・起こすは効かない\")); }\n",
         "\tif (What.StartsWith(TEXT(\"skill:\")))\n"
         "\t{\n"
         "\t\t// p252: スキルを起こす = 自機の入力の欄をリグが押す（製品の入力の道）。skill:<q|e|f|alt>[:<役 0〜4>[:<押す秒>]]\n"
         "\t\t//   起こす前に、再使用・奥の手・EN を満たす（リグだけ = 効果の枚を撮るため。規則の数は変えない）\n"
         "\t\tTArray<FString> Fd;\n"
         "\t\tWhat.ParseIntoArray(Fd, TEXT(\":\"), true);\n"
         "\t\tconst FString Kq = Fd.IsValidIndex(1) ? Fd[1].ToLower() : FString(TEXT(\"q\"));\n"
         "\t\tif (Fd.IsValidIndex(2)) { const int32 Rr = FMath::Clamp(FCString::Atoi(*Fd[2]), 0, XGearCC::RoleCount() - 1); if (Rr != Me->RoleIdx) { Me->ApplyRole(Rr); } }\n"
         "\t\tMe->Sk = FXGearCCSkillState();\n"
         "\t\tMe->Sk.Ult = 100.f;\n"
         "\t\tMe->Sk.EN = 100.f;\n"
         "\t\tif (Me->Move) { Me->Move->DashCdT = 0.f; }\n"
         "\t\tMe->RigSkillMask = (Kq == TEXT(\"q\")) ? 1 : (Kq == TEXT(\"e\")) ? 2 : (Kq == TEXT(\"f\")) ? 4 : 8;\n"
         "\t\tMe->RigSkillUntil = GetWorld()->GetTimeSeconds() + (Fd.IsValidIndex(3) ? FCString::Atof(*Fd[3]) : 0.30f);\n"
         "\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-VFX] リグ skill: 鍵 %s・役 %d・%.2f 秒 押す（再使用・奥の手・EN を満たした）\"), *Kq, Me->RoleIdx, Me->RigSkillUntil - GetWorld()->GetTimeSeconds());\n"
         "\t}\n"
         "\tif (!Rules) { UE_LOG(LogTemp, Error, TEXT(\"[CC-VFX] 🔴 リグ xgear.CCVfxDo: 規則が無い（xgear.CCMatch 1 と一緒に回す）= 倒す・起こすは効かない\")); }\n"),
    ]),
]

# 先に全部の錨を確かめる（途中で止まって半分だけ当たる事を避ける）
loaded = []
for path, pairs in EDITS:
    raw = open(path, "rb").read()
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, _b in pairs:
        if s.count(a) != 1:
            raise SystemExit("anchor %d in %s: %s" % (s.count(a), os.path.basename(path), a[:90]))
    loaded.append((path, b"\r\n" in raw, s, pairs))
for path, crlf, s, pairs in loaded:
    for a, b in pairs:
        s = s.replace(a, b)
    open(path, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))
print("p252 ok")
