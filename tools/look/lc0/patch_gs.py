# -*- coding: utf-8 -*-
# 機体の影: 調べたら元から落としていなかった（CC = C-2 / PRISMFALL = D-3）。
# 既定 0 = 機体の部品は影を落とさない（落とす設定の部品が後から付いても外す）+ 証人の行
# 1 = 本体だけ落とす（落とした場合の重さを測るための対照。製品の既定ではない）
import io, sys
p = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearLookLB.cpp"
s = io.open(p, encoding="utf-8").read()
a = s.index("static int32 GXGearGearShadow = 0;")
b = s.index("	if (Map.Num() > 256)", a)
new = '''static int32 GXGearGearShadow = 0;
static FAutoConsoleVariableRef CVarXGearGearShadow(TEXT("xgear.GearShadow"), GXGearGearShadow,
	TEXT("機体（全モード・自機と bot）の影: 0 = 落とさない（既定・Ric 2026-11-13。本体は C-2 / D-3 から落としていない = 後から付く部品も外す）/ 1 = 本体だけ落とす（落とした場合の重さを測る対照）"));

void XGearLookLB::TickGearShadow(AActor* Pawn)
{
	if (!Pawn) { return; }
	struct FSt { int32 Applied = -99; double NextScan = 0.0; };
	static TMap<TWeakObjectPtr<AActor>, FSt> Map;
	static int32 Logged = 0;
	const double Now = FPlatformTime::Seconds();
	FSt& St = Map.FindOrAdd(Pawn);
	if (St.Applied == GXGearGearShadow && Now < St.NextScan) { return; }
	St.NextScan = Now + 0.5;
	const bool bBodyOn = GXGearGearShadow != 0;
	static const FName NameBody(TEXT("Body"));
	int32 NPrim = 0, NWas = 0, NChanged = 0;
	TInlineComponentArray<UPrimitiveComponent*> Comps(Pawn);
	for (UPrimitiveComponent* C : Comps)
	{
		if (!C) { continue; }
		++NPrim;
		const bool bWant = bBodyOn && C->GetFName() == NameBody;   // 1 のときも本体だけ（発光の板・刃の印は落とさないまま）
		if (C->CastShadow) { ++NWas; }
		if (bool(C->CastShadow) != bWant) { C->SetCastShadow(bWant); ++NChanged; }
	}
	if (St.Applied != GXGearGearShadow)
	{
		St.Applied = GXGearGearShadow;
		if (Logged++ < 40) { UE_LOG(LogTemp, Warning, TEXT("[LB-GEARSHADOW] %s: 描く部品 %d 個・影を落とす設定だった物 %d 個・切り替えた物 %d 個 → %s（xgear.GearShadow %d）"), *Pawn->GetName(), NPrim, NWas, NChanged, bBodyOn ? TEXT("本体だけ落とす（対照）") : TEXT("落とさない"), GXGearGearShadow); }
	}
	else if (NChanged > 0)
	{
		UE_LOG(LogTemp, Warning, TEXT("[LB-GEARSHADOW] %s: 後から付いた部品 %d 個の影を切り替えた（xgear.GearShadow %d）"), *Pawn->GetName(), NChanged, GXGearGearShadow);
	}
'''
s = s[:a] + new + s[b:]
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok", len(new))
