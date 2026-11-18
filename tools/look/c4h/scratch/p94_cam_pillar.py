# -*- coding: utf-8 -*-
"""C-4H 段 8（Ric 2026-11-19 AC 群 ② = A）: カメラだけを止める見えない柱（台座の上面 → 床 + 5.3 m・半径 3.0 m）。
  ・応答 = Camera のチャンネルだけ Block・ほかは全部 Ignore（機体・弾〔Visibility〕・格子の物の種類の問い合わせは素通り）。物の種類 = Destructible（CC は使わない）。
  ・追いカメラのアームの探り = USpringArmComponent の既定の ProbeChannel = ECC_Camera（XGearCCPawn は変えていない・C++ で他に ECC_Camera を使う所は 0）。
  ・樹を出している間だけ有効（xgear.CCSubTree > 0）・xgear.CCCamPillar 0 で切る（docs/70 の作法 = 戻せる）。外環の縁の落下止めと同じく「カメラの例外」だけ（機体が触れる当たりには広げない）。
  ・証人 = [CC-CAMPILLAR]: 起動時と切り替えのたびに、柱を貫く水平の線を 3 つのチャンネルで引いて読み戻す（Camera = 止まる・Visibility = 素通り・Pawn = 素通り。切ったとき = Camera も素通り = 陰性対照）。
  ・前のレリックの教訓: AStaticMeshActor の部品は資産の既定の当たり（bUseDefaultCollision）へ戻りうる = 切ってから応答を決め、線で読み戻す。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
SRC = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


class Patch:
    def __init__(self, name):
        self.p = os.path.join(SRC, name)
        raw = open(self.p, "rb").read()
        self.crlf = b"\r\n" in raw
        self.s = raw.decode("utf-8").replace("\r\n", "\n")

    def rep(self, old, new, n=1):
        c = self.s.count(old)
        if c != n:
            raise SystemExit("PATCH FAIL %s expected %d found %d :: %r" % (os.path.basename(self.p), n, c, old[:100]))
        self.s = self.s.replace(old, new)

    def save(self):
        s = self.s.replace("\n", "\r\n") if self.crlf else self.s
        open(self.p, "wb").write(s.encode("utf-8"))
        print("ok", os.path.basename(self.p))


t = Patch("XGearCCTuning.h")
t.rep("	constexpr int32 SubTreeTierDefault = 3;",
      "	// 🔴 C-4H 段 8（Ric 2026-11-19 AC ② = A）: カメラだけを止める見えない柱 = 台座の上面 → 床 + これ（kit の CLEAR_M = build.json の subtree.clear_m と同じ値）・半径（台座の八角の外接）\n"
      "	constexpr float SubTreeCamPillarTopM = 5.3f;\n"
      "	constexpr float SubTreeCamPillarR    = 3.0f;\n"
      "	constexpr int32 SubTreeTierDefault = 3;")
t.save()

g = Patch("XGearCCGameMode.cpp")
g.rep('static int32 GXGearCCKitSDF = -1;\n',
      '// 🔴 C-4H 段 8（Ric 2026-11-19 AC ② = A）: カメラだけを止める見えない柱（樹を出している間だけ）\n'
      'static int32 GXGearCCCamPillar = 1;\n'
      'static FAutoConsoleVariableRef CVarXGearCCCamPillar(TEXT("xgear.CCCamPillar"), GXGearCCCamPillar,\n'
      '	TEXT("CC サブ拠点の樹の根元の束へ追いカメラが入らないための見えない柱（C-4H 段 8・Ric 2026-11-19）: 1 = 置く（既定・樹を出している間だけ・Camera のチャンネルだけ止める = 機体と弾は素通り）/ 0 = 置かない（前）"));\n'
      'static int32 GXGearCCKitSDF = -1;\n')
# 段の配り直しの鍵に柱を足す
g.rep('	if (LastSubTree != GXGearCCSubTree)   // 🔴 C-4H 段 7: サブ拠点の結晶の樹の段\n'
      '	{\n'
      '		LastSubTree = GXGearCCSubTree;\n'
      '		ApplySubTree();\n'
      '	}\n',
      '	if (LastSubTree != GXGearCCSubTree || LastCamPillar != GXGearCCCamPillar)   // 🔴 C-4H 段 7: サブ拠点の結晶の樹の段 / 段 8: カメラの柱\n'
      '	{\n'
      '		LastSubTree = GXGearCCSubTree;\n'
      '		LastCamPillar = GXGearCCCamPillar;\n'
      '		ApplySubTree();\n'
      '	}\n')
# ApplySubTree の最後で柱を配る
g.rep('	       NBad > 0 ? *FString::Printf(TEXT("・🔴 段の番号が 0〜3 の外 %d 個"), NBad) : TEXT(""));\n}\n',
      '	       NBad > 0 ? *FString::Printf(TEXT("・🔴 段の番号が 0〜3 の外 %d 個"), NBad) : TEXT(""));\n'
      '	ApplyCamPillars();\n'
      '}\n\n'
      'void AXGearCCGameMode::ApplyCamPillars()\n'
      '{\n'
      '	// 🔴 C-4H 段 8（Ric 2026-11-19 AC ② = A）: カメラだけを止める見えない柱。中州（配置の site の sub）ごとに 1 本・最初の 1 回だけ置き、以後は当たりの有効 / 無効だけを配る\n'
      '	UWorld* W = GetWorld();\n'
      '	if (!W) { return; }\n'
      '	if (!bCamPillarsTried)\n'
      '	{\n'
      '		bCamPillarsTried = true;\n'
      '		UStaticMesh* Cyl = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));\n'
      '		if (!Cyl)\n'
      '		{\n'
      '			UE_LOG(LogTemp, Error, TEXT("[CC-CAMPILLAR] 🔴 /Engine/BasicShapes/Cylinder が無い = 柱を置かない"));\n'
      '			return;\n'
      '		}\n'
      '		const FBoxSphereBounds CB = Cyl->GetBounds();\n'
      '		for (const FXGearCCSite& S : Sites)\n'
      '		{\n'
      '			if (S.Kind != TEXT("sub")) { continue; }\n'
      '			// 台座の上面と中州の床 = 線で読む（設計の数を二重に持たない）\n'
      '			FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCCamPillar), false);\n'
      '			for (TActorIterator<AXGearCCPawn> It(W); It; ++It) { Q.AddIgnoredActor(*It); }\n'
      '			FHitResult HT, HF;\n'
      '			const bool bTop = W->LineTraceSingleByChannel(HT, MapToWorld(S.P, 5000.f), MapToWorld(S.P, -1000.f), ECC_Visibility, Q);\n'
      '			const bool bFlr = W->LineTraceSingleByChannel(HF, MapToWorld(S.P + FVector2D(0.f, 8.f), 5000.f), MapToWorld(S.P + FVector2D(0.f, 8.f), -1000.f), ECC_Visibility, Q);\n'
      '			if (!bTop || !bFlr)\n'
      '			{\n'
      '				UE_LOG(LogTemp, Error, TEXT("[CC-CAMPILLAR] 🔴 %s: 台座の上面 / 床が線で読めない（%d / %d）= 柱を置かない"), *S.Name, bTop ? 1 : 0, bFlr ? 1 : 0);\n'
      '				continue;\n'
      '			}\n'
      '			const float TopZ = float(HT.ImpactPoint.Z);\n'
      '			const float FloorZ = float(HF.ImpactPoint.Z);\n'
      '			const float Z1 = FloorZ + XGearCC::SubTreeCamPillarTopM * 100.f;\n'
      '			if (Z1 <= TopZ + 10.f)\n'
      '			{\n'
      '				UE_LOG(LogTemp, Error, TEXT("[CC-CAMPILLAR] 🔴 %s: 床 + %.1f m が台座の上面より下（台座 z %.2f・床 z %.2f）= 柱を置かない"), *S.Name, XGearCC::SubTreeCamPillarTopM, TopZ / 100.f, FloorZ / 100.f);\n'
      '				continue;\n'
      '			}\n'
      '			FActorSpawnParameters SP;\n'
      '			SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;\n'
      '			const FVector Ctr = MapToWorld(S.P, 0.5f * (TopZ + Z1));\n'
      '			AStaticMeshActor* A = W->SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(), Ctr, FRotator::ZeroRotator, SP);\n'
      '			if (!A) { continue; }\n'
      '			UStaticMeshComponent* C = A->GetStaticMeshComponent();\n'
      '			C->SetMobility(EComponentMobility::Movable);\n'
      '			C->SetStaticMesh(Cyl);\n'
      '			C->bUseDefaultCollision = false;   // 🔴 資産の既定の当たり（BlockAll）へ戻らない（前のレリックの教訓）\n'
      '			C->SetCollisionProfileName(UCollisionProfile::CustomCollisionProfileName);\n'
      '			C->SetCollisionObjectType(ECC_Destructible);   // CC は使わない種類 = 格子の物の種類の問い合わせに入らない\n'
      '			C->SetCollisionResponseToAllChannels(ECR_Ignore);\n'
      '			C->SetCollisionResponseToChannel(ECC_Camera, ECR_Block);\n'
      '			C->SetCollisionEnabled(ECollisionEnabled::QueryOnly);\n'
      '			C->SetCastShadow(false);\n'
      '			C->SetVisibility(false);\n'
      '			A->SetActorHiddenInGame(true);\n'
      '			// 円柱の資産（直径・高さ = 境界の 2 倍）→ 半径 R・高さ（台座の上面 → 床 + 5.3 m）\n'
      '			const float Rcm = XGearCC::SubTreeCamPillarR * 100.f;\n'
      '			A->SetActorScale3D(FVector(Rcm / FMath::Max(float(CB.BoxExtent.X), 1.f), Rcm / FMath::Max(float(CB.BoxExtent.Y), 1.f),\n'
      '			                           0.5f * (Z1 - TopZ) / FMath::Max(float(CB.BoxExtent.Z), 1.f)));\n'
      '			A->SetActorLocation(Ctr - FVector(CB.Origin) * A->GetActorScale3D());\n'
      '			A->Tags.Add(FName(TEXT("CC_KIT")));\n'
      '			A->Tags.Add(FName(TEXT("CCK_CAMPILLAR")));\n'
      '			CamPillars.Add(A);\n'
      '			CamPillarSite.Add(S.P);\n'
      '			CamPillarZ.Add(FVector2D(TopZ, Z1));\n'
      '			UE_LOG(LogTemp, Warning, TEXT("[CC-CAMPILLAR] %s: 柱を置いた = 台座の上面 z %.2f m → 床（z %.2f）+ %.1f = z %.2f m・半径 %.1f m（物の種類 Destructible・応答 = Camera だけ Block）"),\n'
      '			       *S.Name, TopZ / 100.f, FloorZ / 100.f, XGearCC::SubTreeCamPillarTopM, Z1 / 100.f, XGearCC::SubTreeCamPillarR);\n'
      '		}\n'
      '	}\n'
      '	const bool bOn = (GXGearCCCamPillar != 0) && (SubTreeEff() > 0);\n'
      '	int32 NOn = 0, NCamHit = 0, NVisHit = 0, NPawnHit = 0;\n'
      '	for (int32 i = 0; i < CamPillars.Num(); ++i)\n'
      '	{\n'
      '		AStaticMeshActor* A = CamPillars[i].Get();\n'
      '		if (!A) { continue; }\n'
      '		UStaticMeshComponent* C = A->GetStaticMeshComponent();\n'
      '		C->SetCollisionEnabled(bOn ? ECollisionEnabled::QueryOnly : ECollisionEnabled::NoCollision);\n'
      '		NOn += bOn ? 1 : 0;\n'
      '		// 読み戻し = 柱の軸を貫く水平の線（台座の上面 + 2 m・柱の外 10 m から外 10 m へ）を 3 つのチャンネルで\n'
      '		const float Zm = FMath::Min(CamPillarZ[i].X + 200.f, 0.5f * (CamPillarZ[i].X + CamPillarZ[i].Y));\n'
      '		const FVector S0 = MapToWorld(CamPillarSite[i] + FVector2D(-10.f, 0.f), Zm), S1 = MapToWorld(CamPillarSite[i] + FVector2D(10.f, 0.f), Zm);\n'
      '		FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCCamPillarProbe), false);\n'
      '		FHitResult H;\n'
      '		auto HitsPillar = [&](ECollisionChannel Ch) { return GetWorld()->LineTraceSingleByChannel(H, S0, S1, Ch, Q) && H.GetActor() == A; };\n'
      '		NCamHit += HitsPillar(ECC_Camera) ? 1 : 0;\n'
      '		NVisHit += HitsPillar(ECC_Visibility) ? 1 : 0;\n'
      '		NPawnHit += HitsPillar(ECC_Pawn) ? 1 : 0;\n'
      '	}\n'
      '	const bool bOk = (CamPillars.Num() == 0) || (bOn ? (NCamHit == CamPillars.Num()) : (NCamHit == 0)) && NVisHit == 0 && NPawnHit == 0;\n'
      '	UE_LOG(LogTemp, Warning, TEXT("[CC-CAMPILLAR] xgear.CCCamPillar %d・樹の段 %d = 柱 %s %d / %d 本 ｜ 柱を貫く線: Camera が柱で止まった %d 本・Visibility（弾・射線）%d 本・Pawn（機体）%d 本 %s"),\n'
      '	       GXGearCCCamPillar, SubTreeEff(), bOn ? TEXT("有効") : TEXT("無効"), NOn, CamPillars.Num(), NCamHit, NVisHit, NPawnHit,\n'
      '	       bOk ? (bOn ? TEXT("✅（カメラだけ止まる）") : TEXT("✅（切った = カメラも素通り）")) : TEXT("🔴 応答が決まりと違う"));\n'
      '}\n')
g.save()

h = Patch("XGearCCGameMode.h")
h.rep('	int32 LastIsleBody = -999;          // 🔴 C-4H 段 7（D-5）: xgear.CCIsleBody\n',
      '	int32 LastIsleBody = -999;          // 🔴 C-4H 段 7（D-5）: xgear.CCIsleBody\n'
      '	void ApplyCamPillars();             // 🔴 C-4H 段 8: カメラだけを止める見えない柱（xgear.CCCamPillar）\n'
      '	int32 LastCamPillar = -999;\n'
      '	bool bCamPillarsTried = false;\n'
      '	TArray<TWeakObjectPtr<class AStaticMeshActor>> CamPillars;\n'
      '	TArray<FVector2D> CamPillarSite;\n'
      '	TArray<FVector2D> CamPillarZ;       // 台座の上面 z・柱の頂 z（cm）\n')
h.save()
print("ok p94")
