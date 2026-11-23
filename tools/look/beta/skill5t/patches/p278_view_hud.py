# -*- coding: utf-8 -*-
"""p278: docs/78 §5t 見え（仮 = 磨きは Fable）と HUD = 追い風の道・バリアの板・進む壁の下見を出さない・透明の敵の名札・4 枠目（右クリック）・ディフェンダーの EN。
   py -3 -X utf8 p278_view_hud.py（もう一度回しても同じ）"""
import io, os
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "ue", "cpp_src", "XGear")


def patch(name, pairs):
    p = os.path.join(SRC, name)
    s = io.open(p, encoding="utf-8").read()
    for old, new in pairs:
        if s.count(new) == 1 and s.count(old) == 0:
            continue
        assert s.count(old) == 1, (name, s.count(old), old[:100])
        s = s.replace(old, new)
    io.open(p, "w", encoding="utf-8", newline="").write(s)


patch("XGearCCCombatView.cpp", [(
'''	const bool bWallPreview = MeV && MeV->Move && MeV->RoleIdx == 1 && MeV->Move->bSkillQ && !MeV->bDead;''',
'''	const bool bWallPreview = MeV && MeV->Move && MeV->RoleIdx == 1 && MeV->Move->bSkillQ && !MeV->bDead && !(GSv && (GSv->Rule5t & 4) != 0);   // 🔴 §5t: 進む壁 = 下見は無い（押すと進む）'''
), (
'''	if (WallsV.Num() > 0) { bSkillGeom = true; }''',
'''	if (WallsV.Num() > 0) { bSkillGeom = true; }
	// 🔴 docs/78 §5t: ディフェンダーのバリアの板（全員に見える欄 AltBits・AltYaw8 = 隠れている機体〔透明・倒れた〕には描かない）
	TArray<const AXGearCCPawn*> BarrierV;
	for (TActorIterator<AXGearCCPawn> Bt(W); Bt; ++Bt) { if ((Bt->AltBits & 2) != 0 && !Bt->bDead && !Bt->IsHidden()) { BarrierV.Add(*Bt); } }
	if (BarrierV.Num() > 0) { bSkillGeom = true; }'''
), (
'''				C.A = 0.45f;   // 薄い帯（手前の機体を隠さない）''',
'''				C.A = 0.45f;   // 薄い帯（手前の機体を隠さない）
				if (Fd.Kind == 6)
				{
					// 🔴 docs/78 §5t: 追い風の道（仮の見え = 磨きは Fable）= 長方形の縁 + 進む向きへ流れる山形。置いた側の色・効き始める前は薄い
					const bool bLive = GSv->Now() >= Fd.StartTime;
					FLinearColor Cr = FLinearColor(Tcf.R * 0.55f + 0.45f, Tcf.G * 0.55f + 0.45f, Tcf.B * 0.55f + 0.45f, 1.f) * (bLive ? 7.f : 3.f);
					Cr.A = bLive ? 0.75f : 0.35f;
					const float Yr = FMath::DegreesToRadians(Fd.Yaw);
					const FVector Dw(FMath::Cos(Yr), FMath::Sin(Yr), 0.f), Pw(-Dw.Y, Dw.X, 0.f);
					const FVector S0 = FVector(Fd.Pos) - FVector(0.f, 0.f, 30.f);
					const float Lr = Fd.Len * 100.f, Hw = Fd.R * 100.f;
					const FVector UpR(0.f, 0.f, 8.f);
					Quad(S0 + Pw * Hw, S0 + Pw * Hw + Dw * Lr, UpR, Cr, Cr);
					Quad(S0 - Pw * Hw, S0 - Pw * Hw + Dw * Lr, UpR, Cr, Cr);
					Quad(S0 - Pw * Hw, S0 + Pw * Hw, UpR, Cr, Cr);
					Quad(S0 - Pw * Hw + Dw * Lr, S0 + Pw * Hw + Dw * Lr, UpR, Cr, Cr);
					const float Ph = FMath::Frac(W->GetTimeSeconds() * 1.5f);
					for (float A = 200.f * Ph; A < Lr - 150.f; A += 400.f)
					{
						const FVector Tip = S0 + Dw * (A + 150.f);
						Quad(S0 + Dw * A + Pw * (Hw * 0.55f), Tip, UpR, Cr, Cr);
						Quad(S0 + Dw * A - Pw * (Hw * 0.55f), Tip, UpR, Cr, Cr);
					}
					continue;
				}'''
), (
'''	// ════ p252: スキルごとの効果の、時間で消える物''',
'''	// ════ 🔴 docs/78 §5t: ディフェンダーのバリア（仮の見え = 磨きは Fable）= 照準の向きの前に立つ六角の板（チームの色の縁 + 薄い面）════
	for (const AXGearCCPawn* Bp : BarrierV)
	{
		const float Yaw = float(Bp->AltYaw8) * 360.f / 256.f;
		const FVector Fw = FRotator(0.f, Yaw, 0.f).Vector(), Rt(-Fw.Y, Fw.X, 0.f), UpB(0.f, 0.f, 1.f);
		const FVector C0 = Bp->GetActorLocation() + Fw * (Alt::BarrierAheadM * 100.f) + FVector(0.f, 0.f, 30.f);
		const float Hw = Alt::BarrierWM * 50.f, Hh = Alt::BarrierHM * 50.f;
		const FLinearColor Tb = XGearCCCfg::TeamColor(Bp->Team, LocalTeam);
		FLinearColor Face = FLinearColor(Tb.R * 0.6f + 0.4f, Tb.G * 0.6f + 0.4f, Tb.B * 0.6f + 0.4f, 1.f) * 2.5f;
		Face.A = 0.18f;
		FLinearColor Edge = FLinearColor(Tb.R * 0.5f + 0.5f, Tb.G * 0.5f + 0.5f, Tb.B * 0.5f + 0.5f, 1.f) * 9.f;
		Edge.A = 0.85f;
		// 面 = 真ん中の四角 + 左右の三角（六角）
		Quad(C0 - UpB * Hh, C0 + UpB * Hh, Rt * (Hw * 0.55f), Face, Face);
		QuadT(C0 - Rt * (Hw * 0.55f), C0 - Rt * Hw, UpB * Hh, FVector::ZeroVector, Face, Face);
		QuadT(C0 + Rt * (Hw * 0.55f), C0 + Rt * Hw, UpB * Hh, FVector::ZeroVector, Face, Face);
		// 縁 = 六角の 6 辺
		const FVector Pt[6] = { C0 - Rt * Hw, C0 - Rt * (Hw * 0.55f) + UpB * Hh, C0 + Rt * (Hw * 0.55f) + UpB * Hh, C0 + Rt * Hw, C0 + Rt * (Hw * 0.55f) - UpB * Hh, C0 - Rt * (Hw * 0.55f) - UpB * Hh };
		for (int32 k = 0; k < 6; ++k)
		{
			const FVector& Pa = Pt[k];
			const FVector& Pb = Pt[(k + 1) % 6];
			const FVector Sd = FVector::CrossProduct(Fw, (Pb - Pa).GetSafeNormal()).GetSafeNormal() * 4.f;
			Quad(Pa, Pb, Sd, Edge, Edge);
		}
	}
	// ════ p252: スキルごとの効果の、時間で消える物'''
)])

# ---------------------------------------------------------------- HUD: 透明の敵の名札（印が無ければ描かない）
patch("XGearCCHUD.cpp", [(
'''					const bool bMarked = !bAlly && TsH && GsH && TsH->IsMarked(Ot, GsH->Now());''',
'''					const bool bMarked = !bAlly && TsH && GsH && TsH->IsMarked(Ot, GsH->Now());
					if (!bAlly && Ot->IsCloaked() && !bMarked) { continue; }   // 🔴 docs/78 §5t: 透明の敵 = 名札も HP の棒も出さない（スキャンの印だけ見える）'''
)])

# ---------------------------------------------------------------- HUD の見え 5: 4 枠目（右クリック）・ディフェンダーの EN
patch("XGearCCHUDLook.cpp", [(
'''	// スキルの印（線の幾何・docs/92 §1）: 中心 (Cx, Cy)・半径 R の内に描く
	void SkillGlyph(UCanvas* C, int32 Role, int32 Slot, float Cx, float Cy, float R, const FLinearColor& Col, float Th)''',
'''	// 🔴 docs/78 §5t: 右クリックの技の線の印（部品 U46〜U50 が届くまで）: アサルト = 照準の輪と十字 / ディフェンダー = 六角の板 / サポート = 進む山形の道 / オペレーター = 飛行 / ジャマー = 破線の輪郭
	void AltGlyph(int32 Role, float Cx, float Cy, float R, const FLinearColor& Col, float Th)
	{
		auto Seg = [&](float X0, float Y0, float X1, float Y1) { LLine(nullptr, Cx + X0 * R, Cy + Y0 * R, Cx + X1 * R, Cy + Y1 * R, Col, Th); };
		switch (FMath::Clamp(Role, 0, 4))
		{
		case 0: { for (int32 k = 0; k < 16; ++k) { const float A0 = UE_TWO_PI * float(k) / 16.f, A1 = UE_TWO_PI * float(k + 1) / 16.f; Seg(FMath::Cos(A0) * 0.75f, FMath::Sin(A0) * 0.75f, FMath::Cos(A1) * 0.75f, FMath::Sin(A1) * 0.75f); }
		          Seg(-1.f, 0.f, -0.35f, 0.f); Seg(0.35f, 0.f, 1.f, 0.f); Seg(0.f, -1.f, 0.f, -0.35f); Seg(0.f, 0.35f, 0.f, 1.f); break; }
		case 1: Seg(-0.9f, 0.f, -0.5f, -0.8f); Seg(-0.5f, -0.8f, 0.5f, -0.8f); Seg(0.5f, -0.8f, 0.9f, 0.f); Seg(0.9f, 0.f, 0.5f, 0.8f); Seg(0.5f, 0.8f, -0.5f, 0.8f); Seg(-0.5f, 0.8f, -0.9f, 0.f); break;
		case 2: Seg(-0.9f, -0.75f, 0.9f, -0.75f); Seg(-0.9f, 0.75f, 0.9f, 0.75f); Seg(-0.7f, -0.4f, -0.2f, 0.f); Seg(-0.2f, 0.f, -0.7f, 0.4f); Seg(0.1f, -0.4f, 0.6f, 0.f); Seg(0.6f, 0.f, 0.1f, 0.4f); break;
		case 3: Seg(-0.9f, 0.1f, 0.f, -0.7f); Seg(0.f, -0.7f, 0.9f, 0.1f); Seg(-0.9f, 0.8f, 0.f, 0.f); Seg(0.f, 0.f, 0.9f, 0.8f); break;
		default: { for (int32 k = 0; k < 12; k += 2) { const float A0 = UE_TWO_PI * float(k) / 12.f, A1 = UE_TWO_PI * float(k + 1) / 12.f; Seg(FMath::Cos(A0) * 0.85f, FMath::Sin(A0) * 0.85f, FMath::Cos(A1) * 0.85f, FMath::Sin(A1) * 0.85f); }
		           Seg(-0.3f, -0.3f, 0.3f, 0.3f); break; }
		}
	}
	// 右クリックのキーの札の印 = マウスの輪郭 + 右のボタンを塗る（キーの字の代わり）
	void MouseGlyph(float Cx, float Cy, float R, const FLinearColor& Col, float Th)
	{
		auto Seg = [&](float X0, float Y0, float X1, float Y1) { LLine(nullptr, Cx + X0 * R, Cy + Y0 * R, Cx + X1 * R, Cy + Y1 * R, Col, Th); };
		Seg(-0.6f, -0.3f, -0.6f, 0.55f); Seg(0.6f, -0.3f, 0.6f, 0.55f); Seg(-0.6f, 0.55f, -0.3f, 0.95f); Seg(-0.3f, 0.95f, 0.3f, 0.95f); Seg(0.3f, 0.95f, 0.6f, 0.55f);
		Seg(-0.6f, -0.3f, -0.3f, -0.95f); Seg(-0.3f, -0.95f, 0.3f, -0.95f); Seg(0.3f, -0.95f, 0.6f, -0.3f); Seg(-0.6f, -0.3f, 0.6f, -0.3f); Seg(0.f, -0.95f, 0.f, -0.3f);
		for (int32 k = 0; k < 4; ++k) { const float Y = -0.85f + 0.14f * float(k); Seg(0.08f, Y, 0.5f, Y); }   // 右のボタン = 塗る
	}
	// スキルの印（線の幾何・docs/92 §1）: 中心 (Cx, Cy)・半径 R の内に描く
	void SkillGlyph(UCanvas* C, int32 Role, int32 Slot, float Cx, float Cy, float R, const FLinearColor& Col, float Th)'''
), (
'''		static const TCHAR* Keys[3] = { TEXT("Q"), TEXT("E"), TEXT("F") };
		const float S = H * (G5 ? 0.080f : 0.100f), Pitch = W * (G5 ? 0.078f : 0.112f), Ys = H * (G5 ? 0.855f : 0.824f);   // 最初の版（0.088）は小さく画面の下で散って見えた / 🔴 見え 5 = お手本の 4 枠の幅（横 0.302〜0.534）に 3 枠
		const int32 Ri = FMath::Clamp(int32(Me->RoleIdx), 0, 4);
		for (int32 k = 0; k < 3; ++k)
		{
			const float Xc = G5 ? W * 0.340f + float(k) * Pitch : W * 0.5f + float(k - 1) * Pitch, Xs = Xc - S * 0.5f;''',
'''		static const TCHAR* Keys[3] = { TEXT("Q"), TEXT("E"), TEXT("F") };
		const AXGearCCGameState* G5t = AXGearCCGameState::Get(GetWorld());
		const bool bAlt5 = G5t && (G5t->Rule5t & 1) != 0;   // 🔴 docs/78 §5t: 右クリックの技 = 4 枠目（お手本の 4 枠の幅 = 横 0.302〜0.534）
		const int32 NSl = bAlt5 ? 4 : 3;
		const float S = H * (G5 ? 0.080f : 0.100f), Pitch = W * (G5 ? (bAlt5 ? 0.058f : 0.078f) : (bAlt5 ? 0.096f : 0.112f)), Ys = H * (G5 ? 0.855f : 0.824f);   // 最初の版（0.088）は小さく画面の下で散って見えた / 🔴 見え 5 = お手本の 4 枠の幅（横 0.302〜0.534）に 3 枠 → §5t で 4 枠
		const int32 Ri = FMath::Clamp(int32(Me->RoleIdx), 0, 4);
		for (int32 k = 0; k < NSl; ++k)
		{
			const float Xc = G5 ? (bAlt5 ? W * 0.331f : W * 0.340f) + float(k) * Pitch : W * 0.5f + (float(k) - 0.5f * float(NSl - 1)) * Pitch, Xs = Xc - S * 0.5f;
			if (k == 3)
			{
				// ---- 🔴 docs/78 §5t: 4 枠目 = 右クリックの技（使える = 明るい / 効いている = 光が回る / ジャマーの攻撃を受けた 3 秒 = 残り秒 / EN の足りない道 = 暗い）----
				const bool bOn = Me->NetSkill.AltOn != 0 || (Ri == 3 && Me->Move && Me->Move->bFlying);
				const float LockS = (Ri == 4) ? FMath::Max(0.f, Me->NetSkill.AltLockUntil - Now) : 0.f;
				const float EnNow = (Ri == 3 && Me->Move) ? Me->Move->FlyEN : float(Me->NetSkill.EN);
				const bool bReadyA = !Me->bDead && (Me->StatusBits & 5) == 0 && LockS <= 0.05f && (Ri == 2 ? (EnNow >= Alt::RoadEnCost && Me->NetSkill.AltReady <= Now) : EnNow > 1.f);
				const FString ArtA = FString::Printf(TEXT("U%d"), Ri == 3 ? 46 : (Ri == 0 ? 47 : (Ri == 1 ? 48 : (Ri == 2 ? 49 : 50))));
				const bool bArtA = HasPart(*ArtA);
				const float SweepA = bOn ? FMath::Fmod(Rt, 1.2f) / 1.2f * 1.6f - 0.3f : -1.f;
				LSkill(Xs, Ys, S, bArtA ? FName(*ArtA) : NAME_None, bReadyA ? 0.f : FMath::Clamp(1.f - EnNow / 100.f, 0.f, 1.f), bReadyA ? 1.f : 0.f, 0.f, bReadyA ? 0.f : 0.55f, SweepA, 0.f);
				if (!bArtA) { AltGlyph(Ri, Xc, Ys + S * 0.5f, S * 0.27f, bOn ? FLinearColor(1.f, 0.95f, 0.75f) : (bReadyA ? FLinearColor(0.92f, 0.97f, 1.f) : FLinearColor(0.55f, 0.6f, 0.68f)), H / 450.f); }
				if (LockS > 0.05f)
				{
					const FString Ls = FString::Printf(TEXT("%.1f"), LockS);
					const float Sw = Sb * 1.55f, Tw = LTextW(Canvas, F, Ls, Sw), Tht = LTextH(Canvas, F, Sw);
					LTile(Canvas, Xc - Tw * 0.5f - W * 0.004f, Ys + S * 0.5f - Tht * 0.5f, Tw + W * 0.008f, Tht, FLinearColor(0.f, 0.f, 0.02f, 0.45f));
					LText(Canvas, F, Xc, Ys + S * 0.5f - Tht * 0.5f, Ls, FLinearColor(1.f, 0.66f, 0.90f), Sw, 1);
				}
				const float Kw = H * (G5 ? 0.026f : 0.030f), Ky = G5 ? Ys + S + H * 0.004f : Ys + S - Kw * 0.40f;
				LGlass(Xc - Kw * 0.5f, Ky, Kw, Kw, Kw * 0.22f, bReadyA ? FLinearColor(0.85f, 0.95f, 1.f, 0.95f) : FLinearColor(0.60f, 0.66f, 0.78f, 0.45f), 0.80f, false);
				MouseGlyph(Xc, Ky + Kw * 0.5f, Kw * 0.36f, bReadyA ? FLinearColor::White : FLinearColor(0.62f, 0.66f, 0.74f), 1.4f);
				continue;
			}'''
), (
'''		const int32 Meter = Me->RoleIdx == 1 ? int32(Me->NetSkill.Charges) : (Me->RoleIdx == 3 && Me->Move ? int32(Me->Move->FlyEN) : int32(Me->NetSkill.EN));
		const float MeterK = Me->RoleIdx == 1 ? float(Meter) / 2.f : float(Meter) / 100.f;
		const float Cyr = H * 0.929f;
		if (Me->RoleIdx == 1) { GlyphWall(Gx, Cyr, H * 0.0075f, FLinearColor(0.80f, 0.90f, 1.f, 1.f), 1.6f); }''',
'''		const AXGearCCGameState* G5e = AXGearCCGameState::Get(GetWorld());
		const bool bDefEn = (Me->RoleIdx == 1) && G5e && (G5e->Rule5t & 1) != 0;   // 🔴 docs/78 §5t: ディフェンダーも EN を使う（バリア）= 棒は EN・壁の回数は Q の枠の札「×N」
		const int32 Meter = (Me->RoleIdx == 1 && !bDefEn) ? int32(Me->NetSkill.Charges) : (Me->RoleIdx == 3 && Me->Move ? int32(Me->Move->FlyEN) : int32(Me->NetSkill.EN));
		const float MeterK = (Me->RoleIdx == 1 && !bDefEn) ? float(Meter) / 2.f : float(Meter) / 100.f;
		const float Cyr = H * 0.929f;
		if (Me->RoleIdx == 1 && !bDefEn) { GlyphWall(Gx, Cyr, H * 0.0075f, FLinearColor(0.80f, 0.90f, 1.f, 1.f), 1.6f); }'''
)])
print("p278 ok")
