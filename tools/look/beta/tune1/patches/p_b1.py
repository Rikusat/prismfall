# -*- coding: utf-8 -*-
# 段 1 ビルド 1: 配線だけ（xgear.CCTune・Rule5t を 16 ビットへ）+ 診断の台本 28（着地の再現）・29（結晶の輪の走査）。振る舞いは変えない。
import io
R = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear" + "\\"
def load(n): return io.open(R + n, encoding="utf-8", newline="").read()
def save(n, s): io.open(R + n, "w", encoding="utf-8", newline="").write(s)
def rep(s, a, b, cnt=1):
    assert s.count(a) == cnt, (a[:70], s.count(a))
    return s.replace(a, b)

# ---- Cfg ----
s = load("XGearCCCfg.cpp")
s = rep(s, "static FString GXGearCC5tP;\n",
"""// 🔴 docs/78 §5z-15・§5z-16（Ric 2026-12-07）: 機体とスキルの調整の口（サーバー）。0 = 今の仕様（同じ種の試合が前の基準と文字まで同じ）
//    1 ディフェンダーの重散弾 / 2 アサルトの威力 / 4 低空飛行と着地 / 8 衛星攻撃 / 16 ジャマーの分身 / 32 サポートの付け替えと加速パネル / 64 bot が使う
static int32 GXGearCCTune = 0;
static FAutoConsoleVariableRef CVarXGearCCTune(TEXT("xgear.CCTune"), GXGearCCTune,
	TEXT("CC docs/78 §5z-15: 機体とスキルの調整（サーバー・ビットの和）。1 = ディフェンダーの主射撃を重散弾に / 2 = アサルトの主射撃の威力 35 → 32 / 4 = オペレーターの低空飛行と着地の直し / 8 = オペレーターの奥の手 = 衛星攻撃 / 16 = ジャマーの分身（真似る・自律で撃つ）と奥の手の間の主射撃の止め / 32 = サポートの鍵の付け替えと加速パネル / 64 = bot が新しい仕組みを使う。0 = 前の仕様"));
static FString GXGearCC5tP;
""".replace("\n", "\r\n") if "\r\n" in s else None or """// 🔴 docs/78 §5z-15・§5z-16（Ric 2026-12-07）: 機体とスキルの調整の口（サーバー）。0 = 今の仕様（同じ種の試合が前の基準と文字まで同じ）
//    1 ディフェンダーの重散弾 / 2 アサルトの威力 / 4 低空飛行と着地 / 8 衛星攻撃 / 16 ジャマーの分身 / 32 サポートの付け替えと加速パネル / 64 bot が使う
static int32 GXGearCCTune = 0;
static FAutoConsoleVariableRef CVarXGearCCTune(TEXT("xgear.CCTune"), GXGearCCTune,
	TEXT("CC docs/78 §5z-15: 機体とスキルの調整（サーバー・ビットの和）。1 = ディフェンダーの主射撃を重散弾に / 2 = アサルトの主射撃の威力 35 → 32 / 4 = オペレーターの低空飛行と着地の直し / 8 = オペレーターの奥の手 = 衛星攻撃 / 16 = ジャマーの分身（真似る・自律で撃つ）と奥の手の間の主射撃の止め / 32 = サポートの鍵の付け替えと加速パネル / 64 = bot が新しい仕組みを使う。0 = 前の仕様"));
static FString GXGearCC5tP;
""")
s = rep(s, "int32 Skill5t() { return GXGearCC5t; }", "int32 Skill5t() { return GXGearCC5t; }\nint32 Tune() { return GXGearCCTune; }")
save("XGearCCCfg.cpp", s)

s = load("XGearCCCfg.h")
s = rep(s, "	float AltP(const TCHAR* Key, float Def);", "	int32 Tune();                       // 🔴 docs/78 §5z-15: xgear.CCTune（機体とスキルの調整のビット・0 = 前の仕様）\n	float AltP(const TCHAR* Key, float Def);")
save("XGearCCCfg.h", s)

# ---- GameState ----
s = load("XGearCCGameState.h")
s = rep(s, "UPROPERTY(Replicated) uint8 Rule5t = 0;", "UPROPERTY(Replicated) uint16 Rule5t = 0;")
assert "TuneBits" not in s
i = s.index("UPROPERTY(Replicated) uint16 Rule5t = 0;")
j = s.index("\n", i)
s = s[:j] + "\n	// 🔴 docs/78 §5z-15: 上の 8 ビット = サーバーの xgear.CCTune（1 重散弾 / 2 アサルトの威力 / 4 低空飛行 / 8 衛星攻撃 / 16 ジャマーの分身 / 32 サポートの付け替えと加速パネル / 64 bot）。下の 8 ビット = xgear.CC5t\n	uint8 TuneBits() const { return uint8(Rule5t >> 8); }" + s[j:]
save("XGearCCGameState.h", s)

# ---- Rules.h ----
s = load("XGearCCRules.h")
s = rep(s, "	int32 R5t = 0;                                   // xgear.CC5t（この回りの値・GameState::Rule5t へ写す）",
        "	int32 R5t = 0;                                   // xgear.CC5t（この回りの値・GameState::Rule5t へ写す）\n	int32 RTune = 0;                                 // 🔴 docs/78 §5z-15: xgear.CCTune（この回りの値・GameState::Rule5t の上の 8 ビットへ写す）")
s = rep(s, "	int32 Bits5t() const { return R5t; }", "	int32 Bits5t() const { return R5t; }\n	int32 BitsTune() const { return RTune; }")
save("XGearCCRules.h", s)

# ---- Skills.cpp ----
s = load("XGearCCSkills.cpp")
s = rep(s, "	if (GS && GS->Rule5t != uint8(R5t)) { GS->Rule5t = uint8(R5t); }",
        "	RTune = XGearCCCfg::Tune() & 255;   // 🔴 docs/78 §5z-15\n	{ const uint16 R16 = uint16((R5t & 255) | ((RTune & 255) << 8)); if (GS && GS->Rule5t != R16) { GS->Rule5t = R16; } }")
save("XGearCCSkills.cpp", s)

# ---- Pawn.cpp ----
s = load("XGearCCPawn.cpp")
s = rep(s, "	const uint8 R5 = GSa ? GSa->Rule5t : 0;", "	const uint8 R5 = GSa ? uint8(GSa->Rule5t & 255) : 0;")
save("XGearCCPawn.cpp", s)

# ---- Bot ----
s = load("XGearCCBot.h")
s = rep(s, "		uint8 Bits5t = 0;                       // 🔴 docs/78 §5t: 規則のビット（全員に配られた GameState::Rule5t）",
        "		uint8 Bits5t = 0;                       // 🔴 docs/78 §5t: 規則のビット（全員に配られた GameState::Rule5t の下の 8 ビット）\n		uint8 BitsTune = 0;                     // 🔴 docs/78 §5z-15: 機体とスキルの調整のビット（同じ欄の上の 8 ビット = xgear.CCTune）")
save("XGearCCBot.h", s)
s = load("XGearCCBotEye.cpp")
s = rep(s, "	Out.Bits5t = GS->Rule5t;", "	Out.Bits5t = uint8(GS->Rule5t & 255); Out.BitsTune = GS->TuneBits();")
save("XGearCCBotEye.cpp", s)

# ---- Rules.cpp ----
s = load("XGearCCRules.cpp")
s = rep(s, "	R5t = XGearCCCfg::Skill5t() & 255;   // 🔴 docs/78 §5t\n", "	R5t = XGearCCCfg::Skill5t() & 255;   // 🔴 docs/78 §5t\n	RTune = XGearCCCfg::Tune() & 255;    // 🔴 docs/78 §5z-15\n")
TEST = r'''	if ((GXGearCCRuleTest == 28 || GXGearCCRuleTest == 29) && InPlay())
	{
		// 🔴 docs/78 §5z-16 段 1 の診断（直す前に再現・振る舞いは変えない）
		//   台本 28 = 着地の硬直の再現: Ric の 12-07 のログで、飛んでいたオペレーターが盤面 (−112.3, −98.5) で入力ありのまま 8 秒動かなかった所。
		//     段 1: その点の飛ぶ高さから、機体の当たりを 5° 刻みに水平へ 40 m・真下へ掃いて、止める物の名前と類を出す（床の読みも出す）
		//     段 2〜: 手前から飛んで来て（向き = ログの 149°）その点で EN を切らす。変種 = xgear.CCRuleTestSide（0 = 何も押さない / 1 = EN 切れの 0.3 秒後に中州の中心の床を指して右クリック / 2 = 北 12 m の床を指す）
		//     状態（飛行・自動・降下・猶予・落下・支え）が変わるたびに 1 行・自動の着地で 1 秒 動かなければ、行く先と真下へ掃いて止めた物を出す
		//   台本 29 = コアの結晶の輪の走査: 機体の当たりを r 44 → 26 m へ水平に、1° 刻み × 高さの組で掃く。地上の高さで開く角度の帯 = 入口 4 つ（計器の証人）・床 + 4〜5 m で開く帯 = すき間
		AXGearCCPawn* O = nullptr;
		for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (!P->IsPlayerControlled() && P->Team == 0 && P->RoleIdx == 3) { O = P; break; } } }
		UPrimitiveComponent* Pc = (O && O->Move) ? Cast<UPrimitiveComponent>(O->Move->UpdatedComponent) : nullptr;
		if (!O || !O->Move || !Pc)
		{
			if (TestSlot != -7) { TestSlot = -7; UE_LOG(LogTemp, Error, TEXT("[CC-SKILL] 🔴 台本 %d: A のオペレーターが居ない = 何も測っていない"), GXGearCCRuleTest); }
			return;
		}
		const float T = GS->Elapsed();
		UXGearCCMovement* M = O->Move;
		UWorld* Wd = GetWorld();
		auto Desc = [](const FHitResult& H) -> FString
		{
			const AActor* A = H.GetActor();
			FString Tg;
			if (A) { int32 n = 0; for (const FName& N : A->Tags) { const FString S = N.ToString(); if (S.StartsWith(TEXT("CC"))) { Tg += (n ? TEXT(",") : TEXT("")) + S; if (++n >= 4) { break; } } } }
			const UPrimitiveComponent* C = H.GetComponent();
			return FString::Printf(TEXT("%s〔%s〕/%s・種類 %d・印 %s・当たった点 z %.2f m"), A ? *A->GetName() : TEXT("?"), A ? *A->GetClass()->GetName() : TEXT("?"), C ? *C->GetName() : TEXT("?"),
			                       C ? int32(C->GetCollisionObjectType()) : -1, Tg.IsEmpty() ? TEXT("—") : *Tg, float(H.ImpactPoint.Z) / 100.f);
		};
		auto HullSweep = [&](const FVector& A, const FVector& B, float WorldYaw, FHitResult& Out) -> bool
		{
			TArray<FHitResult> Hits;
			FComponentQueryParams Q(SCENE_QUERY_STAT(XGearCCTest28), O);
			Wd->ComponentSweepMulti(Hits, Pc, A, B, FQuat(FRotator(0.f, WorldYaw, 0.f)), Q);
			float Best = 2.f; bool bAny = false;
			for (const FHitResult& H : Hits) { if (H.bBlockingHit && H.Time < Best) { Best = H.Time; Out = H; bAny = true; } }
			return bAny;
		};
		if (GXGearCCRuleTest == 29)
		{
			O->SetDrive(0.f, 0.f, true); M->bSkillAlt = false;
			if (TestStep == 0 && T >= 3.f)
			{
				++TestStep;
				static const float Zs[] = { -5.35f, -4.0f, -3.0f, -2.0f, -1.4f, -0.85f, -0.3f, 0.5f, 1.5f, 2.5f, 3.2f, 3.8f, 4.5f, 5.5f, 7.0f, 9.0f };
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 29: コアの結晶の輪を掃く（機体の当たり 半 %.2f × %.2f × %.2f m・r 44 → 26 m・1° 刻み・高さ %d 通り = 機体の中心の世界の高さ）"), T, M->HalfLenCm / 100.f, M->HalfWidCm / 100.f, M->HalfHeightCm / 100.f, int32(UE_ARRAY_COUNT(Zs)));
				for (const float Zm : Zs)
				{
					bool Open[360]; int32 NOpen = 0, NStart = 0;
					for (int32 k = 0; k < 360; ++k)
					{
						const float A = FMath::DegreesToRadians(float(k));
						const FVector P0 = UXGearCCBoard::MapToWorld(FVector2D(44.f * FMath::Cos(A), 44.f * FMath::Sin(A)), Zm * 100.f);
						const FVector P1 = UXGearCCBoard::MapToWorld(FVector2D(26.f * FMath::Cos(A), 26.f * FMath::Sin(A)), Zm * 100.f);
						FHitResult H;
						const bool bHit = HullSweep(P0, P1, float((P1 - P0).Rotation().Yaw), H);
						if (bHit && H.bStartPenetrating) { ++NStart; }
						Open[k] = !bHit;
						if (Open[k]) { ++NOpen; }
					}
					FString Spans; int32 NSpan = 0;
					if (NOpen == 360) { Spans = TEXT("全周"); NSpan = 1; }
					else
					{
						int32 k0 = 0; while (k0 < 360 && Open[k0]) { ++k0; }   // 閉じている所から始める（帯が 0° をまたいでも 1 つに数える）
						for (int32 i = 0; i < 360; )
						{
							const int32 k = (k0 + i) % 360;
							if (!Open[k]) { ++i; continue; }
							int32 Len = 0; while (Len < 360 && Open[(k + Len) % 360]) { ++Len; }
							++NSpan;
							if (NSpan <= 14) { Spans += FString::Printf(TEXT("%s%d〜%d°"), Spans.IsEmpty() ? TEXT("") : TEXT("・"), k, (k + Len - 1) % 360); }
							i += Len;
						}
					}
					UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] 台本 29 高さ z %.2f m: 開いている %d°・帯 %d 個（%s）・始点が物の中 %d°"), Zm, NOpen, NSpan, Spans.IsEmpty() ? TEXT("なし") : *Spans, NStart);
				}
			}
			return;
		}
		// ---- 台本 28 ----
		const FVector2D Bm(-112.3f, -98.5f);
		const int32 Var = FMath::Clamp(FMath::RoundToInt(GXGearCCRuleTestSide), 0, 2);   // 既定の −90 は 0 と読む
		const float YawM = 149.f;
		const FVector2D DirM(FMath::Cos(FMath::DegreesToRadians(YawM)), FMath::Sin(FMath::DegreesToRadians(YawM)));
		auto PlaceFlying = [&](const FVector2D& Mp, float En)
		{
			O->PlaceAt(Mp, YawM);
			FVector L = O->GetActorLocation();
			const float FloorZ = float(L.Z) - M->HoverCm() - M->HalfHeightCm;
			L.Z += Skill::FlyHeightM * 100.f;
			O->SetActorLocation(L, false, nullptr, ETeleportType::TeleportPhysics);
			M->bFlying = true; M->bAutoLand = false; M->bFlyDesc = false; M->bFlyGraced = false; M->FlyGraceT = 0.f; M->FlyAutoT = 0.f; M->bDropping = false; M->bFallSupported = false;
			M->FlyBaseZCm = FloorZ; M->FlyEN = En;
			return FloorZ;
		};
		static int32 St28 = -1; static FVector Pos1s = FVector::ZeroVector; static float Pos1sT = 0.f, EnOutT = -1.f; static bool bStuckLogged = false;
		M->bSkillAlt = false;
		if (TestStep == 0 && T >= 3.f)
		{
			++TestStep;
			O->SetDrive(0.f, 0.f, true);
			const float Fz = PlaceFlying(Bm, 100.f);
			const FVector L = O->GetActorLocation();
			float Zf = 0.f, Zc = 0.f;
			const bool bAny = M->FlyFloorBelow(L, O->GetActorRotation().Yaw, Zf), bClear = M->FlyClearAt(L, O->GetActorRotation().Yaw, Zc);
			FHitResult Hd; FCollisionQueryParams Qd(SCENE_QUERY_STAT(XGearCCTest28d), false, O);
			const bool bLine = Wd->LineTraceSingleByChannel(Hd, L, L - FVector(0.f, 0.f, 5000.f), ECC_Visibility, Qd);
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 28 段 1: 盤面 (%.1f, %.1f) の飛ぶ高さに置いた（置いた床 z %.2f m・機体 z %.2f m）｜ 飛行の床の読み = 下に床 %d（z %.2f m）・降りてよい床 %d ｜ 真下の線: %s"), T,
			       Bm.X, Bm.Y, Fz / 100.f, float(L.Z) / 100.f, bAny ? 1 : 0, Zf / 100.f, bClear ? 1 : 0, bLine ? *Desc(Hd) : TEXT("何にも当たらない"));
			FHitResult Hv;
			if (HullSweep(L, FVector(L.X, L.Y, Fz + M->HoverCm() + M->HalfHeightCm), O->GetActorRotation().Yaw, Hv)) { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] 台本 28 段 1 真下へ掃く: 止まった（高さ %.2f m で）= %s"), float(Hv.Location.Z) / 100.f, *Desc(Hv)); }
			else { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] 台本 28 段 1 真下へ掃く: 床まで何にも当たらない")); }
			TMap<FString, FVector2D> Who;   // 物 → (数, いちばん近い距離 m)
			TMap<FString, FString> WhoDeg;
			int32 NBlock = 0;
			for (int32 k = 0; k < 72; ++k)
			{
				const float A = FMath::DegreesToRadians(float(k) * 5.f);
				const FVector2D To = Bm + FVector2D(FMath::Cos(A), FMath::Sin(A)) * 40.f;
				const FVector P1 = UXGearCCBoard::MapToWorld(To, float(L.Z));
				FHitResult H;
				if (!HullSweep(L, P1, float((P1 - L).Rotation().Yaw), H)) { continue; }
				++NBlock;
				const FString Key = Desc(H).Left(Desc(H).Find(TEXT("・当たった点")));
				FVector2D& V = Who.FindOrAdd(Key, FVector2D(0.f, 1e9f));
				V.X += 1.f; V.Y = FMath::Min(V.Y, double(H.Time * 40.f));
				FString& Dg = WhoDeg.FindOrAdd(Key); if (Dg.Len() < 60) { Dg += FString::Printf(TEXT("%s%d"), Dg.IsEmpty() ? TEXT("") : TEXT(" "), k * 5); }
			}
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] 台本 28 段 1 水平へ掃く（飛ぶ高さ・5° 刻み 72 本・各 40 m）: 止められた %d 本・止めた物 %d 種"), NBlock, Who.Num());
			for (const TPair<FString, FVector2D>& Kv : Who) { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] 　止めた物: %s ｜ %d 本・いちばん近い %.1f m・向き（盤面の角）%s"), *Kv.Key, int32(Kv.Value.X), float(Kv.Value.Y), *WhoDeg[Kv.Key]); }
		}
		if (TestStep == 1 && T >= 6.f)
		{
			++TestStep;
			PlaceFlying(Bm - DirM * 20.f, 100.f);
			St28 = -1; EnOutT = -1.f; bStuckLogged = false; Pos1s = O->GetActorLocation(); Pos1sT = T;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 28 段 2（変種 %d）: 手前 20 m から飛んで来る（向き %.0f°・前へ全開）→ 点で EN を切らす"), T, Var, YawM);
		}
		if (TestStep == 2)
		{
			O->SetDrive(1.f, 0.f, false);
			const FVector2D Mp = O->MapXY();
			if (EnOutT < 0.f)
			{
				M->FlyEN = 100.f;
				if (FVector2D::DotProduct(Mp - Bm, DirM) >= -7.5f) { M->FlyEN = 0.f; EnOutT = T; UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 28: EN を 0 にした（盤面 %.1f, %.1f・速さ %.1f m/s）"), T, Mp.X, Mp.Y, M->FwdSpeedMps); }   // 止まるまでの 7 m ぶん手前で切る
			}
			else if (Var >= 1 && T >= EnOutT + 0.3f && T < EnOutT + 0.4f)
			{
				const FVector2D AimM = (Var == 1) ? FVector2D(-125.9f, -101.95f) : (Mp + FVector2D(0.f, 12.f));
				const FVector Pd = UXGearCCBoard::MapToWorld(AimM, M->FlyBaseZCm);
				const FRotator Ra = (Pd - (O->GetActorLocation() + FVector(0.f, 0.f, 30.f))).Rotation();
				M->FireYawDeg = Ra.Yaw; M->FirePitchDeg = Ra.Pitch;
				M->bSkillAlt = true;
			}
			const int32 Code = (M->bFlying ? 1 : 0) | (M->bAutoLand ? 2 : 0) | (M->bFlyDesc ? 4 : 0) | (M->FlyGraceT > 0.f ? 8 : 0) | (M->bDropping ? 16 : 0) | (M->bFallSupported ? 32 : 0);
			if (Code != St28)
			{
				St28 = Code;
				const FVector2D Ld = UXGearCCBoard::WorldToMap(FVector(M->LandXCm, M->LandYCm, 0.f));
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 28 状態: 飛行 %d・自動 %d・降下 %d・猶予 %.2f・落下 %d・支え %d ｜ 盤面 (%.1f, %.1f)・基準の床からの高さ %.2f m・速さ %.1f ｜ 着地の点 (%.1f, %.1f) まで %.1f m ｜ 始めた %d・降りた %d・指した %d・自動で探した %d・やめた %d・戻した %d"), T,
				       M->bFlying ? 1 : 0, M->bAutoLand ? 1 : 0, M->bFlyDesc ? 1 : 0, M->FlyGraceT, M->bDropping ? 1 : 0, M->bFallSupported ? 1 : 0, Mp.X, Mp.Y, (float(O->GetActorLocation().Z) - M->FlyBaseZCm) / 100.f, M->FwdSpeedMps,
				       Ld.X, Ld.Y, float(FVector2D::Distance(Ld, Mp)), M->FlyStarts, M->FlyLands, M->FlyDesignates, M->FlyAutoFinds, M->FlyAutoGiveUps, M->FlyUnstucks);
			}
			if (T - Pos1sT >= 1.f)
			{
				const FVector Lc = O->GetActorLocation();
				const float Mv = float(FVector::Dist(Lc, Pos1s));
				if (EnOutT >= 0.f && M->bFlying && M->bAutoLand && Mv < 20.f && !bStuckLogged)
				{
					bStuckLogged = true;
					FHitResult Hh, Hv;
					const FVector To(M->LandXCm - Lc.X, M->LandYCm - Lc.Y, 0.f);
					const bool bH = To.Size2D() > 1.f && HullSweep(Lc, Lc + To.GetSafeNormal2D() * FMath::Min(float(To.Size2D()), 600.f), O->GetActorRotation().Yaw, Hh);
					const bool bV = HullSweep(Lc, FVector(Lc.X, Lc.Y, M->FlyBaseZCm + M->HoverCm() + M->HalfHeightCm), O->GetActorRotation().Yaw, Hv);
					UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 28 🔴 自動の着地で 1 秒 動いていない（動いた %.2f m・降下 %d・自動の秒 %.1f）｜ 行く先へ掃く: %s ｜ 真下へ掃く: %s"), T, Mv / 100.f, M->bFlyDesc ? 1 : 0, M->FlyAutoT,
					       bH ? *Desc(Hh) : TEXT("当たらない"), bV ? *Desc(Hv) : TEXT("当たらない"));
				}
				Pos1s = Lc; Pos1sT = T;
			}
			if (T >= 30.f)
			{
				++TestStep;
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 28 結果（変種 %d）: 飛行 %d・盤面 (%.1f, %.1f)・降りた %d・やめた %d・戻した %d・止まりの行 %d %s"), T, Var, M->bFlying ? 1 : 0, Mp.X, Mp.Y, M->FlyLands, M->FlyAutoGiveUps, M->FlyUnstucks, bStuckLogged ? 1 : 0,
				       (!M->bFlying && M->FlyLands >= 1 && M->FlyAutoGiveUps == 0 && !bStuckLogged) ? TEXT("✅ 止まらずに降りた") : TEXT("🔴 止まった・降りていない"));
			}
		}
		return;
	}
'''
s = rep(s, "	if (GXGearCCRuleTest == 8 && InPlay())\n", TEST + "	if (GXGearCCRuleTest == 8 && InPlay())\n")
if '#include "Components/PrimitiveComponent.h"' not in s:
    s = rep(s, '#include "Engine/World.h"\n', '#include "Engine/World.h"\n#include "Components/PrimitiveComponent.h"\n')
save("XGearCCRules.cpp", s)
print("ok")
