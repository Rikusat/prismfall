# -*- coding: utf-8 -*-
"""C-4H 段 4（可動橋の見えの監査の磨き 1 回目）: 腕と重りが葉と一緒に動く（docs/81 §2-E.1 の組 B・組 W）+ 腕の内の端から葉へ吊りの索。
走れる面・当たりは触らない（腕・重り・索はどれも当たり無し）。xgear.CCBridgeLook 0 で磨く前（腕と重りは倒れた姿の向きで固定）へ戻る。
資産の腕が隠れているとき（xgear.CCKitAsset 29323511 = 組み込み前）は索を出さない = 組み込み前の画素は変わらない。"""
import io
import os

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
EXT = os.path.join(REPO, r"tools\ue\cpp_src\XGear\XGearCCExt.cpp")
TUN = os.path.join(REPO, r"tools\ue\cpp_src\XGear\XGearCCTuning.h")


def sub(s, old, new, n=1):
    c = s.count(old)
    assert c == n, (c, old[:80])
    return s.replace(old, new)


# ---------------------------------------------------------------- チューニング
t = io.open(TUN, encoding="utf-8").read()
t = sub(t, """	// ---- 計測リグ ----
	constexpr float RigLookaheadM = 9.f;""", """	// ---- 🔴 C-4H 段 4: 可動橋の腕・重り・吊りの索（docs/81 §2-E.1 の組 B・組 W・可動橋の見えの監査の磨き）----
	//   腕の支点 = 資産の塔の頂の中心・腕の向きと内の端 = 資産の腕の向きと外形・葉の留め点 = 葉の当たりの面へ線を引いて読む（設計の数を二重に持たない）
	namespace BridgeLook
	{
		constexpr float ArmSwingDeg = 36.f;     // 葉が倒れた姿 → 立った姿で腕が回る角（置いた姿 −12° → +24°）。設計（ext0）の立った姿 72° は重りが塔の面へ 1.6m 入る = 55° より大きくしない
		constexpr float CableDiaM   = 0.30f;    // 吊りの索の太さ（設計の鎖の箱 0.36m の内）
		constexpr float AttachOutM  = 0.05f;    // 葉の留め点 = 葉の横の面から外へ（索が葉の幅の内へ入らない）
		constexpr float AttachDownM = 0.80f;    // 葉の留め点 = 床板の上面から下へ（床板の厚み 1.6m の真ん中）
	}

	// ---- 計測リグ ----
	constexpr float RigLookaheadM = 9.f;""")
io.open(TUN, "w", encoding="utf-8", newline="\n").write(t)

# ---------------------------------------------------------------- 本体
s = io.open(EXT, encoding="utf-8").read()

# 0) include
s = sub(s, """#include "Engine/CollisionProfile.h"
""", """#include "Engine/CollisionProfile.h"
#include "Materials/MaterialInterface.h"
""")

# 1) cvar
s = sub(s, """static int32 GXGearCCPlaceholder = 1;
static FAutoConsoleVariableRef CVarXGearCCPlaceholder(""", """static int32 GXGearCCBridgeLook = 3;   // 🔴 C-4H 段 4: 可動橋の見えの監査の磨き（docs/81 §2-E.1 の組 B・組 W）
static FAutoConsoleVariableRef CVarXGearCCBridgeLook(TEXT("xgear.CCBridgeLook"), GXGearCCBridgeLook,
	TEXT("CC 可動橋の腕と索（C-4H 段 4・見えだけ・当たり無し）: ビット 1 = 天秤の腕と釣り合い重りが葉と一緒に動く（倒れた姿 −12° → 立った姿 +24°）/ "
	     "2 = 腕の内の端から葉の横の面へ吊りの索 / 3 = 両方（既定）/ 0 = 磨く前（腕と重りは倒れた姿の向きで固定・索なし）。"
	     "資産の腕が隠れているとき（xgear.CCKitAsset 29323511 = 組み込み前）は索を出さない"));
static int32 GXGearCCPlaceholder = 1;
static FAutoConsoleVariableRef CVarXGearCCPlaceholder(""")

# 2) 構造体
s = sub(s, """	struct FBridge
	{
		FString Name, Team;""", """	// 🔴 C-4H 段 4: 天秤の腕 1 本（塔 1 本の上）= 腕の節 3・釣り合い重り 1・吊りの索 1
	struct FArm
	{
		int32 Side = 0;                          // 軸の向き（AxisUE）の側 −1 / +1
		FVector Pv = FVector::ZeroVector;        // 支点 = 塔の頂の中心（資産の塔の外形から）
		FVector InEnd0 = FVector::ZeroVector;    // 腕の内の端（置いた姿 = 倒れた姿）
		FVector Att0 = FVector::ZeroVector;      // 葉の留め点（倒れた姿の座標 = 葉のアクタの中の座標）
		bool bAtt = false;
		TArray<TWeakObjectPtr<AActor>> Beam;
		TArray<FTransform> Beam0;
		TWeakObjectPtr<AActor> Cw;
		FTransform Cw0;
		FVector Hang0 = FVector::ZeroVector;     // 重りの吊りの点（輪の頂 = 腕の下面）
		TWeakObjectPtr<AStaticMeshActor> Cable;
		bool bMoved = false;
		int32 CableVis = -1;
	};
	struct FBridge
	{
		FString Name, Team;""")
s = sub(s, """		float AppliedAngle = -999.f;
		int32 AppliedVis = -1;
	};""", """		float AppliedAngle = -999.f;
		int32 AppliedVis = -1;
		TArray<FArm> Arms;                 // 🔴 C-4H 段 4
		float ArmApplied = -999.f;
		int32 ArmLookApplied = -1;
	};""")

# 3) 集める・置く（ApplyBridge の後ろ・無名の名前空間の中）
s = sub(s, """		const bool bChute = bDown && GXGearCCHatchFall == 0;   // 🔴 段 3: 自由落下（1）= 筒を撤去
		for (const TWeakObjectPtr<AActor>& W : Br.Chute)
		{
			if (AActor* A = W.Get()) { A->SetActorHiddenInGame(!bChute); A->SetActorEnableCollision(bChute); }
		}
	}
}
""", """		const bool bChute = bDown && GXGearCCHatchFall == 0;   // 🔴 段 3: 自由落下（1）= 筒を撤去
		for (const TWeakObjectPtr<AActor>& W : Br.Chute)
		{
			if (AActor* A = W.Get()) { A->SetActorHiddenInGame(!bChute); A->SetActorEnableCollision(bChute); }
		}
	}

	FVector ToM(const FVector& V) { return FVector(V.X / M2Cm, -V.Y / M2Cm, V.Z / M2Cm); }   // UE → 盤面の m（ログ用）

	// 🔴 C-4H 段 4: 天秤の腕・釣り合い重りを集め、葉の留め点を葉の当たりの面へ線を引いて読む（倒れた姿の座標）
	void GatherArms(UWorld* W, FBridge& Br)
	{
		Br.Arms.Reset();
		Br.ArmApplied = -999.f;
		Br.ArmLookApplied = -1;
		const FVector Ax = FVector(Br.AxisUE.X, Br.AxisUE.Y, 0.f).GetSafeNormal();
		FVector Out = Br.PivotUE - Br.TipDownUE;
		Out.Z = 0.f;
		Out = (Out - Ax * FVector::DotProduct(Out, Ax)).GetSafeNormal();   // 外向き（軸 → 外環）
		FArm Arm2[2];
		Arm2[0].Side = -1;
		Arm2[1].Side = 1;
		FBox Tw[2] = { FBox(ForceInit), FBox(ForceInit) };
		for (TActorIterator<AStaticMeshActor> It(W); It; ++It)
		{
			AStaticMeshActor* A = *It;
			int32 Kind = -1;
			for (const FName& T : A->Tags)
			{
				const FString TS = T.ToString();
				if (TS == TEXT("CCK_AKEY_CC_TB_TOWER_01")) { Kind = 0; break; }
				if (TS == TEXT("CCK_AKEY_CC_TB_LIFTBEAM_01")) { Kind = 1; break; }
				if (TS == TEXT("CCK_AKEY_CC_TB_COUNTERWEIGHT_01")) { Kind = 2; break; }
			}
			if (Kind < 0) { continue; }
			const FVector D = A->GetActorLocation() - Br.PivotUE;
			if (FVector2D(D.X, D.Y).Size() > 60.f * M2Cm) { continue; }      // ほかの橋の物
			const int32 S = (FVector::DotProduct(D, Ax) >= 0.f) ? 1 : 0;
			FVector O, E;
			A->GetActorBounds(false, O, E);
			if (Kind == 0) { Tw[S] += FBox(O - E, O + E); }
			else if (Kind == 1) { Arm2[S].Beam.Add(A); Arm2[S].Beam0.Add(A->GetActorTransform()); }
			else { Arm2[S].Cw = A; Arm2[S].Cw0 = A->GetActorTransform(); Arm2[S].Hang0 = FVector(O.X, O.Y, O.Z + E.Z); }
		}
		// 葉の当たりのある類（LEAF）= 留め点を読む相手
		UStaticMeshComponent* LeafC = nullptr;
		for (const TWeakObjectPtr<AActor>& LW : Br.Leaf)
		{
			if (AStaticMeshActor* LA = Cast<AStaticMeshActor>(LW.Get()))
			{
				UStaticMeshComponent* C = LA->GetStaticMeshComponent();
				if (C && C->GetCollisionEnabled() != ECollisionEnabled::NoCollision) { LeafC = C; break; }
			}
		}
		for (int32 S = 0; S < 2; ++S)
		{
			FArm& Arm = Arm2[S];
			if (!Tw[S].IsValid || Arm.Beam.Num() == 0)
			{
				UE_LOG(LogTemp, Warning, TEXT("[CC-EXT] 🔴 可動橋 %s の腕（側 %+d）: 塔 %s・腕の節 %d = 腕を動かさない（資産が無い）"), *Br.Name, Arm.Side,
				       Tw[S].IsValid ? TEXT("在る") : TEXT("無い"), Arm.Beam.Num());
				continue;
			}
			Arm.Pv = FVector(Tw[S].GetCenter().X, Tw[S].GetCenter().Y, Tw[S].Max.Z);
			// 腕の芯 = 腕の形の最も長い向き（内向き = 外向きの逆）・内の端 = 節の端の面の中心のうち最も内
			AStaticMeshActor* B0 = Cast<AStaticMeshActor>(Arm.Beam[0].Get());
			UStaticMesh* SM = (B0 && B0->GetStaticMeshComponent()) ? B0->GetStaticMeshComponent()->GetStaticMesh() : nullptr;
			if (!SM) { continue; }
			const FBox LB = SM->GetBoundingBox();
			const FVector Sc = B0->GetActorScale3D();
			const FVector Ext = LB.GetExtent() * Sc;
			const int32 K = (Ext.X >= Ext.Y && Ext.X >= Ext.Z) ? 0 : ((Ext.Y >= Ext.Z) ? 1 : 2);
			const FVector LAx = (K == 0) ? FVector::ForwardVector : ((K == 1) ? FVector::RightVector : FVector::UpVector);
			FVector InDir = B0->GetActorQuat().RotateVector(LAx).GetSafeNormal();
			if (FVector::DotProduct(InDir, -Out) < 0.f) { InDir = -InDir; }
			float Best = -1e9f;
			for (const TWeakObjectPtr<AActor>& BW : Arm.Beam)
			{
				if (AActor* BA = BW.Get())
				{
					for (const float Sg : { -1.f, 1.f })
					{
						const FVector Pl = LB.GetCenter() + LAx * (LB.GetExtent()[K] * Sg);
						const FVector Pw = BA->GetActorTransform().TransformPosition(Pl);
						const float Dd = FVector::DotProduct(Pw - Arm.Pv, InDir);
						if (Dd > Best) { Best = Dd; Arm.InEnd0 = Pw; }
					}
				}
			}
			// 葉の留め点（倒れた姿の座標）: 内の端の真下の葉の芯で床板の上面 → その高さ − 0.8m で横から葉の横の面
			if (LeafC)
			{
				const FTransform LT = LeafC->GetComponentTransform();
				const FVector Cc = FVector(Br.PivotUE.X, Br.PivotUE.Y, 0.f) + (-Out) * FVector::DotProduct(Arm.InEnd0 - Br.PivotUE, -Out);
				FCollisionQueryParams QP(SCENE_QUERY_STAT(XGearCCArm), true);
				FHitResult H1;
				const FVector S1 = FVector(Cc.X, Cc.Y, Br.PivotUE.Z + 60.f * M2Cm), E1 = FVector(Cc.X, Cc.Y, Br.PivotUE.Z - 20.f * M2Cm);
				if (LeafC->LineTraceComponent(H1, LT.TransformPosition(S1), LT.TransformPosition(E1), QP))
				{
					const FVector Top = LT.InverseTransformPosition(H1.ImpactPoint);
					const float Zs = Top.Z - BridgeLook::AttachDownM * M2Cm;
					const float Sg = (S == 1) ? 1.f : -1.f;
					FHitResult H2;
					const FVector S2 = FVector(Cc.X, Cc.Y, Zs) + Ax * Sg * (20.f * M2Cm), E2 = FVector(Cc.X, Cc.Y, Zs);
					if (LeafC->LineTraceComponent(H2, LT.TransformPosition(S2), LT.TransformPosition(E2), QP))
					{
						Arm.Att0 = LT.InverseTransformPosition(H2.ImpactPoint) + Ax * Sg * (BridgeLook::AttachOutM * M2Cm);
						Arm.bAtt = true;
					}
				}
			}
			UE_LOG(LogTemp, Warning, TEXT("[CC-EXT] 可動橋 %s の腕（側 %+d）: 節 %d・重り %s ｜ 支点 (%.2f, %.2f, %.2f)m・腕の内の端 (%.2f, %.2f, %.2f)m（支点から %.2fm）・葉の留め点 %s (%.2f, %.2f, %.2f)m ｜ 振れ %.0f°（xgear.CCBridgeLook %d）"),
			       *Br.Name, Arm.Side, Arm.Beam.Num(), Arm.Cw.IsValid() ? TEXT("在る") : TEXT("🔴 無い"),
			       ToM(Arm.Pv).X, ToM(Arm.Pv).Y, ToM(Arm.Pv).Z, ToM(Arm.InEnd0).X, ToM(Arm.InEnd0).Y, ToM(Arm.InEnd0).Z, Best / M2Cm,
			       Arm.bAtt ? TEXT("✅") : TEXT("🔴 読めない（索を出さない）"), ToM(Arm.Att0).X, ToM(Arm.Att0).Y, ToM(Arm.Att0).Z,
			       BridgeLook::ArmSwingDeg, GXGearCCBridgeLook);
			Br.Arms.Add(Arm);
		}
	}

	UMaterialInterface* GunmetalMat(UWorld* W)
	{
		static TWeakObjectPtr<UMaterialInterface> GMat;
		static TWeakObjectPtr<UWorld> GMatWorld;
		if (GMat.IsValid() && GMatWorld.Get() == W) { return GMat.Get(); }
		GMatWorld = W;
		for (TActorIterator<AStaticMeshActor> It(W); It; ++It)
		{
			for (const FName& T : It->Tags)
			{
				const FString TS = T.ToString();
				if (TS.StartsWith(TEXT("CCK_CLS_")) && TS.EndsWith(TEXT("_GUNMETAL")) && It->GetStaticMeshComponent())
				{
					GMat = It->GetStaticMeshComponent()->GetMaterial(0);
					return GMat.Get();
				}
			}
		}
		return nullptr;
	}

	// 🔴 C-4H 段 4: 腕・重り・索を葉の角へ合わせる（見えだけ・当たり無し）
	void ApplyArms(UWorld* W, FBridge& Br)
	{
		const int32 Look = GXGearCCBridgeLook;
		const float Ang = FMath::Max(Br.Angle, 0.f);
		const bool bDirty = !FMath::IsNearlyEqual(Ang, Br.ArmApplied, 0.0005f) || Look != Br.ArmLookApplied;
		const float Dlt = (Look & 1) ? BridgeLook::ArmSwingDeg * Ang / FMath::Max(Br.UpDeg, 1.f) : 0.f;
		const FQuat R = QuatFor(Br, Dlt);
		const FQuat QL = QuatFor(Br, Ang);
		const FVector LeafLoc = Br.PivotUE - QL.RotateVector(Br.PivotUE);
		int32 NCable = 0;
		for (FArm& Arm : Br.Arms)
		{
			if (bDirty && ((Look & 1) || Arm.bMoved))
			{
				for (int32 i = 0; i < Arm.Beam.Num(); ++i)
				{
					if (AActor* A = Arm.Beam[i].Get())
					{
						if (USceneComponent* RC = A->GetRootComponent()) { if (RC->Mobility != EComponentMobility::Movable) { RC->SetMobility(EComponentMobility::Movable); } }
						const FTransform& T0 = Arm.Beam0[i];
						A->SetActorLocationAndRotation(Arm.Pv + R.RotateVector(T0.GetLocation() - Arm.Pv), R * T0.GetRotation(), false, nullptr, ETeleportType::TeleportPhysics);
					}
				}
				if (AActor* A = Arm.Cw.Get())
				{
					if (USceneComponent* RC = A->GetRootComponent()) { if (RC->Mobility != EComponentMobility::Movable) { RC->SetMobility(EComponentMobility::Movable); } }
					const FVector Hang = Arm.Pv + R.RotateVector(Arm.Hang0 - Arm.Pv);
					A->SetActorLocation(Arm.Cw0.GetLocation() + (Hang - Arm.Hang0), false, nullptr, ETeleportType::TeleportPhysics);
				}
				Arm.bMoved = (Look & 1) != 0;
			}
			// 索 = 腕の内の端（回した後）→ 葉の留め点（葉と一緒に回した後）。資産の腕が隠れているときは出さない
			AActor* B0 = Arm.Beam.Num() > 0 ? Arm.Beam[0].Get() : nullptr;
			const bool bWant = (Look & 2) && Arm.bAtt && B0 && !B0->IsHidden();
			if (bWant && !Arm.Cable.IsValid())
			{
				UStaticMesh* Cyl = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
				if (Cyl)
				{
					FActorSpawnParameters SP;
					SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
					AStaticMeshActor* C = W->SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator, SP);
					if (C)
					{
						UStaticMeshComponent* CC = C->GetStaticMeshComponent();
						CC->SetMobility(EComponentMobility::Movable);
						CC->SetStaticMesh(Cyl);
						CC->SetCollisionEnabled(ECollisionEnabled::NoCollision);
						if (UMaterialInterface* M = GunmetalMat(W)) { CC->SetMaterial(0, M); }
						C->Tags.Add(FName(TEXT("CCK_BRIDGE_CABLE")));
						Arm.Cable = C;
						Arm.CableVis = -1;
					}
				}
			}
			if (AStaticMeshActor* C = Arm.Cable.Get())
			{
				if (bWant && (bDirty || Arm.CableVis != 1))
				{
					const FVector P1 = Arm.Pv + R.RotateVector(Arm.InEnd0 - Arm.Pv);
					const FVector P2 = LeafLoc + QL.RotateVector(Arm.Att0);
					const FVector Dv = P2 - P1;
					const float Len = Dv.Size();
					if (Len > 1.f)
					{
						const float Dia = BridgeLook::CableDiaM * M2Cm / 100.f;
						C->SetActorTransform(FTransform(FRotationMatrix::MakeFromZ(Dv / Len).ToQuat(), (P1 + P2) * 0.5f, FVector(Dia, Dia, Len / 100.f)));
					}
				}
				if ((bWant ? 1 : 0) != Arm.CableVis)
				{
					C->SetActorHiddenInGame(!bWant);
					Arm.CableVis = bWant ? 1 : 0;
				}
				NCable += bWant ? 1 : 0;
			}
		}
		if (Look != Br.ArmLookApplied)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-EXT] 可動橋 %s の磨き xgear.CCBridgeLook %d: 腕と重り = %s・吊りの索 = %s（見えている索 %d / 腕 %d）・葉 %.1f° → 腕 %.1f°"),
			       *Br.Name, Look, (Look & 1) ? TEXT("葉と一緒に動く") : TEXT("倒れた姿の向きで固定"), (Look & 2) ? TEXT("出す") : TEXT("出さない"),
			       NCable, Br.Arms.Num(), Ang, Dlt);
		}
		Br.ArmApplied = Ang;
		Br.ArmLookApplied = Look;
	}
}
""")

# 4) 集める所（葉を集めた後・ログの前）
s = sub(s, """		for (const FBridge& Br : GBridges)
		{
			const FQuat Q = QuatFor(Br, Br.UpDeg);
			const FVector TipUp = Br.PivotUE + Q.RotateVector(Br.TipDownUE - Br.PivotUE);""", """		for (FBridge& Br : GBridges) { GatherArms(W, Br); }   // 🔴 C-4H 段 4: 腕・重り・葉の留め点
		for (const FBridge& Br : GBridges)
		{
			const FQuat Q = QuatFor(Br, Br.UpDeg);
			const FVector TipUp = Br.PivotUE + Q.RotateVector(Br.TipDownUE - Br.PivotUE);""")

# 5) 毎フレーム
s = sub(s, """				Br.Angle = Want;
				Br.AnimT = -1.f;
			}
			ApplyBridge(Br);
		}""", """				Br.Angle = Want;
				Br.AnimT = -1.f;
			}
			ApplyBridge(Br);
			ApplyArms(W, Br);   // 🔴 C-4H 段 4: 腕・重り・吊りの索
		}""")
io.open(EXT, "w", encoding="utf-8", newline="\n").write(s)
print("ok")
