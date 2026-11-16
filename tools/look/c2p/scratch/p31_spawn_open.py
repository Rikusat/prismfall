# -*- coding: utf-8 -*-
# C-2P: bot の出撃点の確かめ方を「出撃した後の実際の位置から」に替える（重なりを避けて置かれただけの点は動かさない）
import io
p = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearF1GameMode.cpp"
s = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"
a0 = s.index("		const float Ang0 = 2.f * PI * i / FMath::Max(1, F1RoamBotCount) + 0.5f;")
a1 = s.index("		AXGearPawn* Bot = GetWorld()->SpawnActor<AXGearPawn>(AXGearPawn::StaticClass(), Loc,", a0)
new_head = """		const float Ang0 = 2.f * PI * i / FMath::Max(1, F1RoamBotCount) + 0.5f;
		const FVector Loc = FVector(FMath::Cos(Ang0), FMath::Sin(Ang0), 0.f)
			* F1RoamRadiusM * 0.6f * M2CM + FVector(0.f, 0.f, 150.f);
""".replace("\n", nl)
s = s[:a0] + new_head + s[a1:]

old = """		Bot->ApplyGearScale(V9GearScale);   // v9: 敵機体も ×1.5（動画の同型シルエット）
		UXGearBotBrain* Brain = NewObject<UXGearBotBrain>(Bot, TEXT("RoamBrain"));
		Brain->bChasePlayer = false;   // 追尾圧は Guardian の役割（HUNT は §7 の条件付き接近のみ）
""".replace("\n", nl)
assert s.count(old) == 1, s.count(old)
new = """		Bot->ApplyGearScale(V9GearScale);   // v9: 敵機体も ×1.5（動画の同型シルエット）
		// 🔴 C-2P（PRISMFALL の直し C の 2 つ目の名指し）: 出撃点が、置いた形に囲まれていないかを確かめる。
		//   実測 = bot の 1 機目（XGearPawn_1）の出撃点 (77.8, 43.4)m は cry1（結晶の輪・三角形 196 万枚）の内側 = 当たりの球（半径 1.17m）が
		//   出られない（[BOT-MAP]）。その bot は試合の半分以上で輪の中に居て、めり込みから抜け出す計算を毎フレーム（1 回 3〜5ms）回していた
		//   = 本試合の重いラン（ゲームスレッド 11〜14ms）の正体。
		//   直し = 出撃した実際の位置から 12 方位へ 14m の球の掃引を引き、通るのが 4 本に満たなければ、環の上で角度をずらした点（4 本以上通る所）へ移す。
		//   形・当たり・他の bot の動きは変えていない。出撃は BeginPlay = -ExecCmds の cvar はまだ効いていない → 陰性対照は環境変数 XGEAR_BOT_SPAWN_OPEN=0
		{
			int32 SpawnOpenOn = GXGearBotSpawnOpen;
			{
				const FString Ev = FPlatformMisc::GetEnvironmentVariable(TEXT("XGEAR_BOT_SPAWN_OPEN"));
				if (!Ev.IsEmpty()) { SpawnOpenOn = FCString::Atoi(*Ev); }
			}
			const float Rs = Bot->GetSimpleCollisionRadius();
			FCollisionQueryParams QPo(SCENE_QUERY_STAT(XGearBotSpawnOpen), false, Bot);
			const FCollisionObjectQueryParams Objo(ECC_WorldStatic);
			// 床の上 0.65m + 半径 に球の中心を置き、12 方位へ 14m。返す = 通った本数（その場で重なっていれば -1）
			auto OpenAt = [&](const FVector& XY, float ZFrom) -> int32
			{
				FHitResult Hf;
				const FVector Top(XY.X, XY.Y, ZFrom);
				const float Fz = GetWorld()->LineTraceSingleByObjectType(Hf, Top, Top - FVector(0, 0, 3000.f), Objo, QPo) ? float(Hf.ImpactPoint.Z) : ZFrom - 150.f;
				const FVector C0(XY.X, XY.Y, Fz + 65.f + Rs);
				if (GetWorld()->OverlapAnyTestByObjectType(C0, FQuat::Identity, Objo, FCollisionShape::MakeSphere(Rs), QPo))
				{
					return -1;
				}
				int32 N = 0;
				for (int32 K = 0; K < 12; ++K)
				{
					const FVector Dir = FVector::ForwardVector.RotateAngleAxis(30.f * K, FVector::UpVector);
					FHitResult Hs;
					if (!GetWorld()->SweepSingleByObjectType(Hs, C0, C0 + Dir * 1400.f, FQuat::Identity, Objo, FCollisionShape::MakeSphere(Rs), QPo)) { ++N; }
				}
				return N;
			};
			const FVector Here = Bot->GetActorLocation();
			const int32 OpenN0 = OpenAt(Here, float(Here.Z));
			int32 OpenN = OpenN0;
			float AngUse = Ang0;
			if (SpawnOpenOn != 0 && OpenN0 < 4)
			{
				static const float Offs[] = {0.12f, -0.12f, 0.24f, -0.24f, 0.36f, -0.36f};
				for (int32 K = 0; K < UE_ARRAY_COUNT(Offs); ++K)
				{
					const FVector L2 = FVector(FMath::Cos(Ang0 + Offs[K]), FMath::Sin(Ang0 + Offs[K]), 0.f) * F1RoamRadiusM * 0.6f * M2CM;
					const int32 Nk = OpenAt(L2, 3000.f);
					if (Nk >= 4)
					{
						AngUse = Ang0 + Offs[K];
						OpenN = Nk;
						Bot->SetActorLocation(FVector(L2.X, L2.Y, Here.Z), false, nullptr, ETeleportType::TeleportPhysics);
						break;
					}
				}
			}
			const FVector Fin = Bot->GetActorLocation();
			UE_LOG(LogTemp, Warning, TEXT("[BOT-SPAWN] bot#%d %s 出撃点 (%.1f, %.1f)m ｜ 出撃した所から 14m 通る方位 %d/12（-1 = その場で形に重なる・4 本に満たない = 囲まれている）%s / 確かめる %d（xgear.BotSpawnOpen・環境変数 XGEAR_BOT_SPAWN_OPEN）"),
			       i, *Bot->GetName(), Fin.X / 100.f, Fin.Y / 100.f, OpenN0,
			       OpenN0 >= 4 ? TEXT("= そのまま")
			                   : (SpawnOpenOn == 0 ? TEXT("= 🔴 囲まれている（確かめを切ってある = 前のまま）")
			                                       : (AngUse != Ang0 ? *FString::Printf(TEXT("= 🔴 囲まれていた → 環の上で %+.2f rad（%.1fm）ずらした（そこは %d/12）"), AngUse - Ang0, FMath::Abs(AngUse - Ang0) * F1RoamRadiusM * 0.6f, OpenN)
			                                                         : TEXT("= 🔴 囲まれている・ずらす先が無い（そのまま）"))),
			       SpawnOpenOn);
		}
		UXGearBotBrain* Brain = NewObject<UXGearBotBrain>(Bot, TEXT("RoamBrain"));
		Brain->bChasePlayer = false;   // 追尾圧は Guardian の役割（HUNT は §7 の条件付き接近のみ）
""".replace("\n", nl)
s = s.replace(old, new)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok spawn")
