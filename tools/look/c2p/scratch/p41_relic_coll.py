# -*- coding: utf-8 -*-
# C-2P を閉じる: 宙に浮くレリックの当たりを確かに切る + 光の公平の計器に「レリックに当たった線」と当たりの設定の実測を足す
import io
R = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear" + "\\"


def patch(path, pairs):
    s = io.open(path, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in s else "\n"
    for a, b in pairs:
        a = a.replace("\n", nl)
        b = b.replace("\n", nl)
        assert s.count(a) == 1, (a[:70], s.count(a))
        s = s.replace(a, b)
    io.open(path, "w", encoding="utf-8", newline="").write(s)


patch(R + "XGearCCExt.cpp", [
    ("""#include "HAL/IConsoleManager.h"
""", """#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMisc.h"
#include "Engine/CollisionProfile.h"
"""),
    ("""			C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			C->SetCastShadow(false);
			const FVector Ext = SM->GetBounds().BoxExtent * 2.f;
""", """			C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			C->SetCastShadow(false);
			// 🔴 C-2P を閉じる: AStaticMeshActor の部品は「資産の既定の当たりを使う」（bUseDefaultCollision）が立っている。SetCollisionEnabled だけだと、
			//    部品が登録し直されたときに資産の既定（BlockAll）へ戻る = 「当たり無し」のつもりのレリックが線に当たっていた（光の公平の計器の影の点が回転と上下で動いた正体）。
			//    当たりの名前（NoCollision）で切り、アクターの当たりも切る。前の切り方へ戻す対照 = 環境変数 XGEAR_CC_RELIC_COLL=1
			{
				const FString Ev = FPlatformMisc::GetEnvironmentVariable(TEXT("XGEAR_CC_RELIC_COLL"));
				if (Ev.IsEmpty() || FCString::Atoi(*Ev) == 0)
				{
					C->SetCollisionProfileName(UCollisionProfile::NoCollision_ProfileName);
					A->SetActorEnableCollision(false);
				}
			}
			const FVector Ext = SM->GetBounds().BoxExtent * 2.f;
"""),
    ("""			UE_LOG(LogTemp, Warning, TEXT("[CC-EXT] 宙に浮くレリック %s: 中心 (%.1f, %.1f, %.2f)m・高さ %.1fm（資産の最大辺 %.3fm × %.2f）・当たり無し・影なし"),
			       *R.Name, R.PosUE.X / M2Cm, -R.PosUE.Y / M2Cm, R.PosUE.Z / M2Cm, R.HM, MaxEdgeM, Sc);
""", """			UE_LOG(LogTemp, Warning, TEXT("[CC-EXT] 宙に浮くレリック %s: 中心 (%.1f, %.1f, %.2f)m・高さ %.1fm（資産の最大辺 %.3fm × %.2f）・影なし ｜ 当たりの設定（置いた直後の読み）= 名前 %s・資産の既定を使う %d・アクターの当たり %d（線に当たるかは [CC-SHADE] の「レリックに当たった線」で数える）"),
			       *R.Name, R.PosUE.X / M2Cm, -R.PosUE.Y / M2Cm, R.PosUE.Z / M2Cm, R.HM, MaxEdgeM, Sc,
			       *C->GetCollisionProfileName().ToString(), C->bUseDefaultCollision ? 1 : 0, A->GetActorEnableCollision() ? 1 : 0);
"""),
])

patch(R + "XGearCCGameMode.cpp", [
    ("""	int32 NPts = 0, NUnder = 0;
	for (int32 i = -NX; i < NX; ++i)
	{
		for (int32 j = -NY; j < NY; ++j)
		{
			// 格子の点 = 升の中心""", """	int32 NPts = 0, NUnder = 0, NRelicHit = 0;
	const FName RelicTag(TEXT("CCK_RELIC"));
	for (int32 i = -NX; i < NX; ++i)
	{
		for (int32 j = -NY; j < NY; ++j)
		{
			// 格子の点 = 升の中心"""),
    ("""				if (!GetWorld()->LineTraceSingleByChannel(H, MapToWorld(M, ZTop), MapToWorld(M, -3000.f), ECC_Visibility, QP)) { break; }
				if (bIsle)
""", """				if (!GetWorld()->LineTraceSingleByChannel(H, MapToWorld(M, ZTop), MapToWorld(M, -3000.f), ECC_Visibility, QP)) { break; }
				if (H.GetActor() && H.GetActor()->Tags.Contains(RelicTag)) { ++NRelicHit; }
				if (bIsle)
"""),
    ("""			const bool bSh = GetWorld()->LineTraceSingleByChannel(SH, From, From + ToSun * 300000.f, ECC_Visibility, QP);
""", """			const bool bSh = GetWorld()->LineTraceSingleByChannel(SH, From, From + ToSun * 300000.f, ECC_Visibility, QP);
			if (bSh && SH.GetActor() && SH.GetActor()->Tags.Contains(RelicTag)) { ++NRelicHit; }
"""),
    ("""	float MaxDiff = 0.f;
	for (int32 r = 0; r < UE_ARRAY_COUNT(RegNames); ++r)
	{
		const FAcc& A = Acc[r];
""", """	{
		// 🔴 C-2P を閉じる: レリックは「当たり無し」のはず = 線に当たった回を数える（0 のはず）+ 当たりの設定を今この時点で読む
		FString RelSt;
		int32 NRel = 0;
		for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)
		{
			if (!It->Tags.Contains(RelicTag)) { continue; }
			++NRel;
			const UStaticMeshComponent* RC = It->GetStaticMeshComponent();
			RelSt += FString::Printf(TEXT(" [%s: 名前 %s・問い合わせに応える %d・資産の既定を使う %d・アクターの当たり %d]"), *It->GetName(),
			                         RC ? *RC->GetCollisionProfileName().ToString() : TEXT("-"), (RC && RC->IsQueryCollisionEnabled()) ? 1 : 0,
			                         (RC && RC->bUseDefaultCollision) ? 1 : 0, It->GetActorEnableCollision() ? 1 : 0);
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-SHADE] 宙に浮くレリック %d 個 ｜ レリックに当たった線 %d 本（0 のはず = 当たり無し）｜ 当たりの設定の読み:%s"), NRel, NRelicHit, *RelSt);
	}
	float MaxDiff = 0.f;
	for (int32 r = 0; r < UE_ARRAY_COUNT(RegNames); ++r)
	{
		const FAcc& A = Acc[r];
"""),
])
print("ok p41")
