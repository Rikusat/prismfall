# -*- coding: utf-8 -*-
# 台本 28 の続き: 段 1 で「真下へ掃くと遮蔽の当たりだけの箱（COVER・CCK_COLLIDE_ONLY）で止まる・床の読みには写らない」と出た →
#   走査（自動で選ぶ着地の点の柱に機体を止める物が在る数）+ 止まる点 2 つへ実際に自動の着地（8 秒の止まりを 2 回 見る）
import io
R = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear" + "\\"
p = R + "XGearCCRules.cpp"
s = io.open(p, encoding="utf-8", newline="").read()
a = s.index("		if (TestStep == 1 && T >= 6.f)\n		{\n			++TestStep;\n			PlaceFlying(Bm - DirM * 20.f, 100.f);")
b = s.index("		return true;\n	}\n	return false;\n}\n")
NEW = r'''		static TArray<FVector2D> Bad28;   // 止まる着地の点（盤面）
		auto ColumnBlock = [&](const FVector2D& ArrW, float FromZ, float FloorZ, FHitResult& Out) -> bool
		{
			// 降りる柱（今の高さ → 床 + 浮き + 半高）を機体の当たりで掃く。着く高さより 6 cm 以上 上で止まれば「止まる」
			const float EndZ = FloorZ + M->HoverCm() + M->HalfHeightCm;
			if (!HullSweep(FVector(ArrW.X, ArrW.Y, FromZ), FVector(ArrW.X, ArrW.Y, EndZ), 0.f, Out)) { return false; }
			return Out.Location.Z > EndZ + 6.f;
		};
		if (TestStep == 1 && T >= 6.f)
		{
			++TestStep;
			O->SetDrive(0.f, 0.f, true);
			Bad28.Reset();
			int32 NStart = 0, NFound = 0, NBlock = 0, NClear = 0, NClearBlock = 0;
			TMap<FString, int32> Who, WhoC;
			for (int32 ix = -22; ix <= 22; ++ix) { for (int32 iy = -20; iy <= 20; ++iy)
			{
				const FVector2D Mp(float(ix) * 10.f, float(iy) * 10.f);
				FVector From = UXGearCCBoard::MapToWorld(Mp, 4000.f);
				float Zf = 0.f;
				if (!M->FlyFloorBelow(From, 0.f, Zf)) { continue; }   // 下に床の在る出発点だけ
				From.Z = Zf + Skill::FlyHeightM * 100.f + M->HoverCm() + M->HalfHeightCm;
				++NStart;
				// 手で降りる（右クリック）: その場が「降りてよい床」なら、その柱
				float Zc = 0.f;
				if (M->FlyClearAt(From, 0.f, Zc))
				{
					++NClear;
					FHitResult Hc;
					if (ColumnBlock(FVector2D(From.X, From.Y), float(From.Z), Zc, Hc)) { ++NClearBlock; WhoC.FindOrAdd(Desc(Hc).Left(Desc(Hc).Find(TEXT("・当たった点")))) += 1; }
				}
				// 自動の着地: 選んだ点の 1 m 手前（到着の許し）の柱
				FVector2D Pt;
				if (!M->FlyFindLanding(From, Pt)) { continue; }
				++NFound;
				const FVector2D To(Pt.X - From.X, Pt.Y - From.Y);
				const float Dl = float(To.Size());
				const FVector2D Arr = (Dl > 100.f) ? Pt - To / Dl * 100.f : FVector2D(From.X, From.Y);
				float Za = 0.f;
				if (!M->FlyFloorBelow(FVector(Arr.X, Arr.Y, From.Z), 0.f, Za)) { continue; }
				FHitResult Hb;
				if (ColumnBlock(Arr, float(From.Z), Za, Hb))
				{
					++NBlock;
					Who.FindOrAdd(Desc(Hb).Left(Desc(Hb).Find(TEXT("・当たった点")))) += 1;
					if (Bad28.Num() < 2) { Bad28.Add(UXGearCCBoard::WorldToMap(FVector(Pt.X, Pt.Y, 0.f))); Bad28.Add(Mp); }   // 着地の点・出発点
				}
			} }
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 28 走査: 床の上の出発点 %d（盤面 10 m 刻み・飛ぶ高さ）→ 自動の着地の点が見つかった %d・着く位置の柱で機体が止まる %d %s ｜ その場が「降りてよい床」 %d・その柱で止まる %d %s"), T,
			       NStart, NFound, NBlock, (NBlock == 0 && NFound > 0) ? TEXT("✅") : TEXT("🔴"), NClear, NClearBlock, (NClearBlock == 0 && NClear > 0) ? TEXT("✅") : TEXT("🔴"));
			for (const TPair<FString, int32>& Kv : Who) { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] 　自動の着地を止める物: %s ｜ %d 点"), *Kv.Key, Kv.Value); }
			for (const TPair<FString, int32>& Kv : WhoC) { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] 　手の降下を止める物: %s ｜ %d 点"), *Kv.Key, Kv.Value); }
			if (Bad28.Num() >= 2) { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] 　最初の 1 つ: 出発 盤面 (%.1f, %.1f) → 着地の点 (%.1f, %.1f)"), Bad28[1].X, Bad28[1].Y, Bad28[0].X, Bad28[0].Y); }
		}
		// 段 3・4（8 秒 / 26 秒）= 走査が見つけた出発点から、EN 切れ・猶予を使った後の姿で置く → 運動が自分で着地の点を選んで降りる（台本は点を入れない）。2 回
		if ((TestStep == 2 && T >= 8.f) || (TestStep == 4 && T >= 26.f))
		{
			++TestStep;
			if (Bad28.Num() >= 2)
			{
				const FVector2D St = (TestStep == 3) ? Bad28[1] : (Bad28[1] + FVector2D(0.6f, -0.4f));   // 2 回目は出発点を少しずらす
				PlaceFlying(St, 0.f);
				M->bFlyGraced = true; M->FlyGraceT = 0.05f;
				St28 = -1; bStuckLogged = false; Pos1s = O->GetActorLocation(); Pos1sT = T; EnOutT = T;
				TestStartCm = FVector(float(M->FlyAutoGiveUps), float(M->FlyLands), T);
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 28 再現 %d: 盤面 (%.1f, %.1f) の飛ぶ高さに EN 0・猶予を使った後の姿で置いた（着地の点は運動が自分で選ぶ）"), T, (TestStep == 3) ? 1 : 2, St.X, St.Y);
			}
			else { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 28 再現 %d: 走査で止まる点が 0 = 置かない"), T, (TestStep == 3) ? 1 : 2); }
		}
		if (TestStep == 3 || TestStep == 5)
		{
			O->SetDrive(1.f, 0.f, false);   // 🔴 Ric のログと同じ = 前へ入れたまま（自動の着地の間は運動が入力を捨てる）
			const FVector2D Mp = O->MapXY();
			const int32 Code = (M->bFlying ? 1 : 0) | (M->bAutoLand ? 2 : 0) | (M->bFlyDesc ? 4 : 0) | (M->FlyGraceT > 0.f ? 8 : 0) | (M->bDropping ? 16 : 0) | (M->bFallSupported ? 32 : 0);
			if (Code != St28)
			{
				St28 = Code;
				const FVector2D Ld = UXGearCCBoard::WorldToMap(FVector(M->LandXCm, M->LandYCm, 0.f));
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 28 状態: 飛行 %d・自動 %d・降下 %d・猶予 %.2f・落下 %d・支え %d ｜ 盤面 (%.1f, %.1f)・基準の床からの高さ %.2f m・速さ %.1f ｜ 着地の点 (%.1f, %.1f) まで %.1f m ｜ 降りた %d・自動で探した %d・やめた %d・戻した %d"), T,
				       M->bFlying ? 1 : 0, M->bAutoLand ? 1 : 0, M->bFlyDesc ? 1 : 0, M->FlyGraceT, M->bDropping ? 1 : 0, M->bFallSupported ? 1 : 0, Mp.X, Mp.Y, (float(O->GetActorLocation().Z) - M->FlyBaseZCm) / 100.f, M->FwdSpeedMps,
				       Ld.X, Ld.Y, float(FVector2D::Distance(Ld, Mp)), M->FlyLands, M->FlyAutoFinds, M->FlyAutoGiveUps, M->FlyUnstucks);
			}
			if (T - Pos1sT >= 1.f)
			{
				const FVector Lc = O->GetActorLocation();
				const float Mv = float(FVector::Dist(Lc, Pos1s));
				if (M->bFlying && M->bAutoLand && Mv < 20.f)
				{
					FHitResult Hv;
					const bool bV = HullSweep(Lc, FVector(Lc.X, Lc.Y, M->FlyBaseZCm + M->HoverCm() + M->HalfHeightCm), O->GetActorRotation().Yaw, Hv);
					UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 28 🔴 止まっている（1 秒で動いた %.2f m・入力 前へ 1.00・降下 %d・自動の秒 %.1f・基準の床からの高さ %.2f m）｜ 真下へ掃く: %s"), T, Mv / 100.f, M->bFlyDesc ? 1 : 0, M->FlyAutoT,
					       (float(Lc.Z) - M->FlyBaseZCm) / 100.f, bV ? *Desc(Hv) : TEXT("当たらない"));
					bStuckLogged = true;
				}
				Pos1s = Lc; Pos1sT = T;
			}
			if (T >= TestStartCm.Z + 16.f)
			{
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 28 再現 %d の結果: 飛行 %d・盤面 (%.1f, %.1f)・降りた +%d・やめた +%d・止まりの行 %d %s"), T, (TestStep == 3) ? 1 : 2, M->bFlying ? 1 : 0, Mp.X, Mp.Y,
				       M->FlyLands - int32(TestStartCm.Y), M->FlyAutoGiveUps - int32(TestStartCm.X), bStuckLogged ? 1 : 0,
				       (!M->bFlying && M->FlyAutoGiveUps == int32(TestStartCm.X) && !bStuckLogged) ? TEXT("✅ 止まらずに降りた") : TEXT("🔴 止まった（再現）"));
				++TestStep;
			}
		}
'''
s = s[:a] + NEW + s[b:]
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok")
