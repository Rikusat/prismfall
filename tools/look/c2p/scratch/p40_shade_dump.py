# -*- coding: utf-8 -*-
# C-2P を閉じる: 光の公平の計器（ProbeShade）に、中州の点を 1 点ずつ書く口を足す（xgear.CCShadeDump 1）
import io
p = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCGameMode.cpp"
s = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"


def rep(a, b, n=1):
    global s
    a = a.replace("\n", nl)
    b = b.replace("\n", nl)
    assert s.count(a) == n, (a[:70], s.count(a))
    s = s.replace(a, b)


rep("""static int32 GXGearCCShade = 0;
""", """static int32 GXGearCCShadeDump = 0;
static FAutoConsoleVariableRef CVarXGearCCShadeDump(TEXT("xgear.CCShadeDump"), GXGearCCShadeDump,
	TEXT("C-2P: 光の公平の計器（xgear.CCShade）が中州の点を 1 点ずつ書く（0 = 書かない / 1 = 書く）= 読みごとに動く点を名指す"), ECVF_Default);
static int32 GXGearCCShade = 0;
""")

rep("""			FHitResult H;
			bool bFound = false, bLeaf = false, bBase = false;
			for (int32 Iter = 0; Iter < 8; ++Iter)
			{
				if (!GetWorld()->LineTraceSingleByChannel(H, MapToWorld(M, ZTop), MapToWorld(M, -3000.f), ECC_Visibility, QP)) { break; }
				FString Cls;
""", """			FHitResult H;
			bool bFound = false, bLeaf = false, bBase = false;
			FString Chain;
			bool bIsle = false;
			if (GXGearCCShadeDump != 0)
			{
				for (const FXGearCCSite& S : Sites) { if (S.Kind == TEXT("sub") && FVector2D::Distance(S.P, M) <= 27.f) { bIsle = true; break; } }
			}
			for (int32 Iter = 0; Iter < 8; ++Iter)
			{
				if (!GetWorld()->LineTraceSingleByChannel(H, MapToWorld(M, ZTop), MapToWorld(M, -3000.f), ECC_Visibility, QP)) { break; }
				if (bIsle)
				{
					Chain += FString::Printf(TEXT(" [%s/%s z %.2f n.z %.2f%s]"), H.GetActor() ? *H.GetActor()->GetName() : TEXT("-"), H.GetComponent() ? *H.GetComponent()->GetName() : TEXT("-"),
					                         H.ImpactPoint.Z / 100.f, H.ImpactNormal.Z, H.bStartPenetrating ? TEXT(" 中から") : TEXT(""));
				}
				FString Cls;
""")

rep("""			if (!bFound) { continue; }
			const float Rr = M.Size();
""", """			if (!bFound)
			{
				if (bIsle && !Chain.IsEmpty())
				{
					UE_LOG(LogTemp, Warning, TEXT("[CC-SHADE] 点 %s (%.0f, %.0f) 走れる面が見つからない ｜ 上から当たった物:%s"), (M.Y < 0.f) ? TEXT("青") : TEXT("赤"), M.X, M.Y, *Chain);
				}
				continue;
			}
			const float Rr = M.Size();
""")

rep("""			++Acc[Reg].N[Side];
			if (bSh) { ++Acc[Reg].Sh[Side]; }
""", """			if (GXGearCCShadeDump != 0 && Reg == 2)
			{
				UE_LOG(LogTemp, Warning, TEXT("[CC-SHADE] 点 %s (%.0f, %.0f) 床 z %.3f n.z %.3f ｜ %s ｜ 太陽の側で当たった物 %s/%s 距離 %.2fm n (%.2f, %.2f, %.2f)%s ｜ 上から当たった物:%s"),
				       Side == 0 ? TEXT("青") : TEXT("赤"), M.X, M.Y, H.ImpactPoint.Z / 100.f, H.ImpactNormal.Z, bSh ? TEXT("影") : TEXT("光"),
				       (bSh && SH.GetActor()) ? *SH.GetActor()->GetName() : TEXT("-"), (bSh && SH.GetComponent()) ? *SH.GetComponent()->GetName() : TEXT("-"),
				       bSh ? SH.Distance / 100.f : 0.f, bSh ? SH.ImpactNormal.X : 0.f, bSh ? SH.ImpactNormal.Y : 0.f, bSh ? SH.ImpactNormal.Z : 0.f,
				       (bSh && SH.bStartPenetrating) ? TEXT(" 中から") : TEXT(""), *Chain);
			}
			++Acc[Reg].N[Side];
			if (bSh) { ++Acc[Reg].Sh[Side]; }
""")
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok p40")
