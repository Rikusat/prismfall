# -*- coding: utf-8 -*-
# p264: 見え 4（§5u）= XGearCCHUD.cpp（知らせの種類・機体の上の札・コアの方向・撃破の字・機首・自由アングル・撃破の列・重さの段）+ GameMode（撮る口 3）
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
# ---- 重さの段: 「4b0」= 見え 4 でぼかさない
("""			if (IConsoleVariable* Cv = IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCHudLook"))) { Cv->Set(FCString::Atoi(*Vals[Idx]), ECVF_SetByConsole); }""",
 """			// 🔴 β P2（§5u-1 ぼかしの重さ）: 「4b0」= 見え 4 でぼかさない / 「4」= ぼかす（既定）
			FString Lk = Vals[Idx], Bl = TEXT("1");
			int32 Bi = INDEX_NONE;
			if (Lk.FindChar(TEXT('b'), Bi)) { Bl = Lk.Mid(Bi + 1); Lk = Lk.Left(Bi); }
			if (IConsoleVariable* Cv = IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCHudLook"))) { Cv->Set(FCString::Atoi(*Lk), ECVF_SetByConsole); }
			if (IConsoleVariable* Cb = IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCHudBlur"))) { Cb->Set(FCString::Atoi(*Bl), ECVF_SetByConsole); }"""),
("""				UE_LOG(LogTemp, Warning, TEXT("[CC-HUD-SEQ-MS] 段 %d 見え %s ｜ フレーム %d・%.2f 秒 ｜ frame_ms %.3f・game_ms %.3f・render_ms %.3f・gpu_ms %.3f ｜ 33 ms 超 %d"),
				       SeqIdx, *Vals[SeqIdx], AccN, AccSec, AccSec / AccN * 1000.0, AccGame / AccN, AccRender / AccN, AccGpu / AccN, AccH33);""",
 """				UE_LOG(LogTemp, Warning, TEXT("[CC-HUD-SEQ-MS] 段 %d 見え %s ｜ フレーム %d・%.2f 秒 ｜ frame_ms %.3f・game_ms %.3f・render_ms %.3f・gpu_ms %.3f ｜ 33 ms 超 %d ｜ ガラスの板 %d・ぼかし %d"),
				       SeqIdx, *Vals[SeqIdx], AccN, AccSec, AccSec / AccN * 1000.0, AccGame / AccN, AccRender / AccN, AccGpu / AccN, AccH33, HudW ? HudW->NumGlass() : -1, HudW ? HudW->NumBlur() : -1);"""),
# ---- 知らせの種類（§5u-3 = 見え 4 は印で描く。字と [CC-EVENT] の行は前のまま）
("""				auto Push = [&](const FString& Sx)
				{
					EventQ.Add(TPair<FString, float>(Sx, 2.5f));""",
 """				auto Push = [&](const FString& Sx, int32 Kd, int32 Va, int32 Vb)
				{
					EventQ.Add(TPair<FString, float>(Sx, 2.5f));
					EventK.Add(FIntVector(Kd, Va, Vb));   // 🔴 β P2（§5u-3）: 見え 4 は種類から印で描く（字と [CC-EVENT] の行は前のまま）"""),
("""						Push(GSm->CoreOwner < 0 ? FString(TEXT("コアが中立に戻った")) : (GSm->CoreOwner == Mine ? FString(TEXT("コアを取った")) : FString(TEXT("コアを取られた"))));""",
 """						Push(GSm->CoreOwner < 0 ? FString(TEXT("コアが中立に戻った")) : (GSm->CoreOwner == Mine ? FString(TEXT("コアを取った")) : FString(TEXT("コアを取られた"))), 1, GSm->CoreOwner, 0);"""),
("""							Push(FString::Printf(TEXT("サブ拠点 %d を%s"), k + 1, SubNow[k] == Mine ? TEXT("取った") : TEXT("取られた")));""",
 """							Push(FString::Printf(TEXT("サブ拠点 %d を%s"), k + 1, SubNow[k] == Mine ? TEXT("取った") : TEXT("取られた")), 2, k, SubNow[k]);"""),
("""						Push(TEXT("終盤まで 20 秒 — 可動橋が倒れる（床の印の内から離れて）"));""",
 """						Push(TEXT("終盤まで 20 秒 — 可動橋が倒れる（床の印の内から離れて）"), 3, 20, 0);"""),
("""						if (GSm->Phase == EXGearCCPhase::Endgame) { Push(TEXT("終盤 — 橋 → 落とし口 → コアの内部へ降りられる")); }
						if (GSm->Phase == EXGearCCPhase::Overtime) { Push(TEXT("延長")); }""",
 """						if (GSm->Phase == EXGearCCPhase::Endgame) { Push(TEXT("終盤 — 橋 → 落とし口 → コアの内部へ降りられる"), 4, 0, 0); }
						if (GSm->Phase == EXGearCCPhase::Overtime) { Push(TEXT("延長"), 5, 0, 0); }"""),
("""						Push(TEXT("可動橋が倒れる — 下に居ると外へ押し出される"));""",
 """						Push(TEXT("可動橋が倒れる — 下に居ると外へ押し出される"), 6, 0, 0);"""),
("""							Push(t == Mine ? FString(TEXT("味方 あと 100 P")) : FString(TEXT("相手 あと 100 P")));""",
 """							Push(t == Mine ? FString(TEXT("味方 あと 100 P")) : FString(TEXT("相手 あと 100 P")), 7, t, 0);"""),
("""					if (EventQ[0].Value <= 0.f) { EventQ.RemoveAt(0); }
					else if (bV2) { DrawLookEvent(EventQ[0].Key, FMath::Clamp(EventQ[0].Value / 0.4f, 0.f, 1.f)); }""",
 """					if (EventQ[0].Value <= 0.f) { EventQ.RemoveAt(0); if (EventK.Num() > 0) { EventK.RemoveAt(0); } }
					else if (bV2 && LookIsGlass() && EventK.Num() == EventQ.Num()) { DrawGlassEvent(EventK[0].X, EventK[0].Y, EventK[0].Z, FMath::Clamp(EventQ[0].Value / 0.4f, 0.f, 1.f), Mine); }   // 🔴 §5u-3: 印で
					else if (bV2) { DrawLookEvent(EventQ[0].Key, FMath::Clamp(EventQ[0].Value / 0.4f, 0.f, 1.f)); }"""),
# ---- 味方の札（機体の上）: 役の字 → 紋章 + 名前（45 m の内）
("""						if (LookNamePx() > 0.f) { LookNameAt(Xc, YA, NmA, TcA); } else { LookTextAt(Xc, YA, NmA, TcA, 1.7f * H / 1080.f, 1); }""",
 """						if (LookIsGlass()) { LookTagAt(Xc, Yt, Ot->RoleIdx, (DistM > 45.f) ? FString() : Ot->NameTag, TcA); }   // 🔴 §5u-3: 役の字 → 紋章（チームの色）+ 名前（45 m の内だけ）
						else if (LookNamePx() > 0.f) { LookNameAt(Xc, YA, NmA, TcA); } else { LookTextAt(Xc, YA, NmA, TcA, 1.7f * H / 1080.f, 1); }"""),
# ---- 敵の印の上: 役の字 → 紋章
("""						if (LookIsList()) { if (LookNamePx() > 0.f) { LookNameAt(Sp.X, Sp.Y - R - LookNamePx() * 1.45f - H * 0.004f, LookRoleGlyph(Ot->RoleIdx), Tc); }   // p228: 名札の字 = 細い書体・小さく""",
 """						if (LookIsGlass()) { LookTagAt(Sp.X, Sp.Y - R - H * 0.004f, Ot->RoleIdx, FString(), Tc); }   // 🔴 §5u-3: 役の字 → 紋章（相手の色）
						else if (LookIsList()) { if (LookNamePx() > 0.f) { LookNameAt(Sp.X, Sp.Y - R - LookNamePx() * 1.45f - H * 0.004f, LookRoleGlyph(Ot->RoleIdx), Tc); }   // p228: 名札の字 = 細い書体・小さく"""),
("""						if (LookIsList()) { const FString NmE = (bAlly && DistM > 45.f) ? FString(LookRoleGlyph(Ot->RoleIdx)) : FString::Printf(TEXT("%s %s"), LookRoleGlyph(Ot->RoleIdx), *Ot->NameTag);""",
 """						if (LookIsGlass()) { LookTagAt(Sp.X, By - Bh * 1.2f, Ot->RoleIdx, (bAlly && DistM <= 45.f) ? Ot->NameTag : FString(), Tc); }   // 🔴 §5u-3: 紋章 + 名前は味方だけ（敵の名前は出さない）
						else if (LookIsList()) { const FString NmE = (bAlly && DistM > 45.f) ? FString(LookRoleGlyph(Ot->RoleIdx)) : FString::Printf(TEXT("%s %s"), LookRoleGlyph(Ot->RoleIdx), *Ot->NameTag);"""),
# ---- コアの方向: 「コア」の字 → コアの印 + 距離の数
("""					const float Rm = H * 0.011f;
					const FLinearColor Md(0.f, 0.f, 0.02f, 0.75f);
					for (int32 Pass = 0; Pass < 2; ++Pass)
					{
						const FLinearColor Cm = Pass == 0 ? Md : Mc;
						const float Tm = Pass == 0 ? 5.f : 2.5f;
						DrawLine(Mx, My - Rm, Mx + Rm, My, Cm, Tm); DrawLine(Mx + Rm, My, Mx, My + Rm, Cm, Tm);
						DrawLine(Mx, My + Rm, Mx - Rm, My, Cm, Tm); DrawLine(Mx - Rm, My, Mx, My - Rm, Cm, Tm);
					}
					LookTextAt(Mx, My + Rm + H * 0.004f, FString::Printf(TEXT("コア %d m"), FMath::RoundToInt(CoreDistM)), Mc, 1.15f * H / 900.f, 1);""",
 """					const float Rm = H * 0.011f;
					const FLinearColor Md(0.f, 0.f, 0.02f, 0.75f);
					if (LookIsGlass() && LookIconAt(Mx, My, H * 0.032f, TEXT("U62"), Mc, 0.85f, 0.95f, false))
					{
						// 🔴 §5u-3: 「コア」の字 → コアの印（持ち主の色）+ 距離の数だけ
						LookTextAt(Mx, My + H * 0.020f, FString::Printf(TEXT("%d m"), FMath::RoundToInt(CoreDistM)), Mc, 1.15f * H / 900.f, 1);
					}
					else
					{
					for (int32 Pass = 0; Pass < 2; ++Pass)
					{
						const FLinearColor Cm = Pass == 0 ? Md : Mc;
						const float Tm = Pass == 0 ? 5.f : 2.5f;
						DrawLine(Mx, My - Rm, Mx + Rm, My, Cm, Tm); DrawLine(Mx + Rm, My, Mx, My + Rm, Cm, Tm);
						DrawLine(Mx, My + Rm, Mx - Rm, My, Cm, Tm); DrawLine(Mx - Rm, My, Mx, My - Rm, Cm, Tm);
					}
					LookTextAt(Mx, My + Rm + H * 0.004f, FString::Printf(TEXT("コア %d m"), FMath::RoundToInt(CoreDistM)), Mc, 1.15f * H / 900.f, 1);
					}"""),
# ---- 世界の撃破の印: 字を出さない（見え 4）
("""							{
								// p183: 字を大きく + 暗い下地（白い結晶の前で読める）
								const FString Ks = FString::Printf(TEXT("撃破  %s"), *Vn);""",
 """							if (!LookIsGlass())   // 🔴 §5u-3: 見え 4 = 砕けた結晶の印だけ（「撃破」の字と名前は出さない）
							{
								// p183: 字を大きく + 暗い下地（白い結晶の前で読める）
								const FString Ks = FString::Printf(TEXT("撃破  %s"), *Vn);"""),
# ---- 中央下の撃破（相手の位置に出せない時）
("""						FString Kn = TEXT("撃破");
						for (int32 i = GSm->KillFeed.Num() - 1; i >= 0; --i) { if (GSm->KillFeed[i].Killer == Me->NameTag && GSm->Now() - GSm->KillFeed[i].Time < 3.f) { Kn = FString::Printf(TEXT("撃破  %s"), *GSm->KillFeed[i].Victim); break; } }""",
 """						FString Kn = TEXT("撃破"), Kv;
						int32 Kvt = 1 - Me->Team;
						for (int32 i = GSm->KillFeed.Num() - 1; i >= 0; --i) { if (GSm->KillFeed[i].Killer == Me->NameTag && GSm->Now() - GSm->KillFeed[i].Time < 3.f) { Kn = FString::Printf(TEXT("撃破  %s"), *GSm->KillFeed[i].Victim); Kv = GSm->KillFeed[i].Victim; Kvt = GSm->KillFeed[i].VictimTeam; break; } }"""),
("""						if (LookIsList() && bLookKillAnchored) { }   // 🔴 段 7: 相手の位置に出した（2 度言わない）
						else if (LookIsList())""",
 """						if (LookIsList() && bLookKillAnchored) { }   // 🔴 段 7: 相手の位置に出した（2 度言わない）
						else if (LookIsGlass()) { LookKillPopAt(Cx, H * 0.722f, Kv, Kvt, Me->Team); }   // 🔴 §5u-3: 砕けた結晶 + 倒した相手の紋章（字なし）
						else if (LookIsList())"""),
# ---- 機首の字を出さない
("""				if (LookIsList()) { LookTextAt(Nx, Ny + S2 * 1.4f, TEXT("機首"), FLinearColor(0.92f, 0.95f, 1.f, 0.9f), 1.f, 1); }""",
 """				if (LookIsList() && !LookIsGlass()) { LookTextAt(Nx, Ny + S2 * 1.4f, TEXT("機首"), FLinearColor(0.92f, 0.95f, 1.f, 0.9f), 1.f, 1); }   // §5u-3: 見え 4 = 字を消す（山形の印だけ）"""),
# ---- 自由アングル: 字 → 錠の印
("""		if (Me->IsFreeLookLocked())
		{
			const FString Lab = TEXT("自由アングル ・ 進行方向を固定");""",
 """		if (Me->IsFreeLookLocked() && LookIsGlass())
		{
			// 🔴 §5u-3: 「自由アングル・進行方向を固定」の字 → 照準の下の錠の印（入っている間だけ）
			const float Lw = H * 0.016f, Lh = H * 0.012f, Ly = Cy + H * 0.040f, Rr = Lw * 0.32f;
			for (int32 Pass = 0; Pass < 2; ++Pass)
			{
				const FLinearColor Cc = Pass == 0 ? Sh : Ret;
				const float Tt = Pass == 0 ? Th + 2.f : Th;
				Seg(Cx - Lw * 0.5f, Ly, Cx + Lw * 0.5f, Ly, Cc, Tt); Seg(Cx + Lw * 0.5f, Ly, Cx + Lw * 0.5f, Ly + Lh, Cc, Tt);
				Seg(Cx + Lw * 0.5f, Ly + Lh, Cx - Lw * 0.5f, Ly + Lh, Cc, Tt); Seg(Cx - Lw * 0.5f, Ly + Lh, Cx - Lw * 0.5f, Ly, Cc, Tt);
				for (int32 k = 0; k < 6; ++k)
				{
					const float A0 = UE_PI + UE_PI * float(k) / 6.f, A1 = UE_PI + UE_PI * float(k + 1) / 6.f;
					Seg(Cx + FMath::Cos(A0) * Rr, Ly + FMath::Sin(A0) * Rr * 1.3f, Cx + FMath::Cos(A1) * Rr, Ly + FMath::Sin(A1) * Rr * 1.3f, Cc, Tt);
				}
			}
		}
		else if (Me->IsFreeLookLocked())
		{
			const FString Lab = TEXT("自由アングル ・ 進行方向を固定");"""),
# ---- 撃破の列
("""	int32 NFeed = 0;
	for (int32 i = G->KillFeed.Num() - 1; i >= 0 && NFeed < 5; --i)""",
 """	int32 NFeed = 0;
	if (LookIsGlass()) { NFeed = DrawGlassFeed(Me, G); }   // 🔴 §5u-1・§5u-3: ガラスの板 1 枚に「倒した側の紋章 → 砕けた結晶 → 倒された側の紋章」（名前なし）
	else
	for (int32 i = G->KillFeed.Num() - 1; i >= 0 && NFeed < 5; --i)"""),
])

G = os.path.join(X, "XGearCCGameMode.cpp")
edit(G, [
("""	TEXT("CC の試し（批評役に渡す枚）: 1 = 同じ瞬間を見え 0 / 1 / 2 / 3 と HUD なしで撮る（a_ b_ p_ d_ n_ c_）/ 2 = 見え 2 と 3 だけ（d_ n_ = β P2 の動画用）。既定 0"), ECVF_Cheat);""",
 """	TEXT("CC の試し（批評役に渡す枚）: 1 = 同じ瞬間を見え 0 / 1 / 2 / 3 と HUD なしで撮る（a_ b_ p_ d_ n_ c_）/ 2 = 見え 2 と 3 だけ（d_ n_ = β P2 の動画用）/ 3 = 見え 3 と見え 4 の書体の組 1〜3・ぼかし無し（n_ g1_ g2_ g3_ gx_ = §5u）。既定 0"), ECVF_Cheat);"""),
("""		if (ShotStep > 0 && GXGearCCShotPair == 2)
		{""",
 """		if (ShotStep > 0 && GXGearCCShotPair == 3)
		{
			// 🔴 β P2（Ric 2026-11-24・§5u）: 同じ瞬間を 見え 3（前 = Ric の判定の画と同じ見え）・見え 4 の書体の組 1 / 2 / 3・見え 4 のぼかし無し で撮る
			switch (ShotStep)
			{
			case 1: ShotPrevCv[0] = GetCv(TEXT("xgear.CCHudLook")); ShotPrevCv[1] = GetCv(TEXT("xgear.CCHudFontSet")); ShotPrevCv[2] = GetCv(TEXT("xgear.CCHudBlur"));
			        SetCv(TEXT("xgear.CCHudLook"), 3); break;
			case 2: break;
			case 3: FlowShot(*(FString(TEXT("n_")) + ShotName)); break;
			case 4: SetCv(TEXT("xgear.CCHudLook"), 4); SetCv(TEXT("xgear.CCHudFontSet"), 1); SetCv(TEXT("xgear.CCHudBlur"), 1); break;
			case 5: case 6: break;
			case 7: FlowShot(*(FString(TEXT("g1_")) + ShotName)); break;
			case 8: SetCv(TEXT("xgear.CCHudFontSet"), 2); break;
			case 9: case 10: break;
			case 11: FlowShot(*(FString(TEXT("g2_")) + ShotName)); break;
			case 12: SetCv(TEXT("xgear.CCHudFontSet"), 3); break;
			case 13: case 14: break;
			case 15: FlowShot(*(FString(TEXT("g3_")) + ShotName)); break;
			case 16: SetCv(TEXT("xgear.CCHudFontSet"), ShotPrevCv[1]); SetCv(TEXT("xgear.CCHudBlur"), 0); break;
			case 17: case 18: break;
			case 19: FlowShot(*(FString(TEXT("gx_")) + ShotName)); break;
			default: SetCv(TEXT("xgear.CCHudLook"), ShotPrevCv[0]); SetCv(TEXT("xgear.CCHudFontSet"), ShotPrevCv[1]); SetCv(TEXT("xgear.CCHudBlur"), ShotPrevCv[2]); break;
			}
			ShotStep = ShotStep >= 20 ? 0 : ShotStep + 1;
		}
		else if (ShotStep > 0 && GXGearCCShotPair == 2)
		{"""),
])
print("ok")
