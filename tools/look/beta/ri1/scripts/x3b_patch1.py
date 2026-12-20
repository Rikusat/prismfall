# -*- coding: utf-8 -*-
"""RI1 段 1b: 光の粒が画素で見えない元の名指しの口（開発の版だけ）= xgear.CCRiDemoFx N で、粒の系を 1 種ずつ自機の 5 m 前・1.4 m の高さに 0.25 秒ごとに出す。
   1 = X3Mote（昇る粒）/ 2 = HealMote（合格済みの回復の粒 = 同じ Glint の材の類・対照）/ 3 = X3Frost / 4 = X3Chip / 5 = X3Shatter / 6 = X3JellyShard"""
import io

P = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCCombatView8.cpp"
raw = io.open(P, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in raw else "\n"
s = raw.replace("\r\n", "\n")


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:70], s.count(a))
    s = s.replace(a, b)


rep('''	int32 GRiDemoNeg = 0;''', '''	int32 GRiDemoFx = 0;
	FAutoConsoleVariableRef CVarRiDemoFx(TEXT("xgear.CCRiDemoFx"), GRiDemoFx,
		TEXT("CC RI1 段 1b（開発の版だけ・粒が見えない元の名指し）: 粒の系を 1 種、自機の 5 m 前・1.4 m の高さに 0.25 秒ごとに出す。1 = X3Mote / 2 = HealMote（合格済みの対照）/ 3 = X3Frost / 4 = X3Chip / 5 = X3Shatter / 6 = X3JellyShard。0 = 既定"), ECVF_Cheat);
	int32 GRiDemoNeg = 0;''')
rep('''	const int32 GRiDemoNeg = 0, GRiDemoFoe = 0; const float GRiDemoFwd = 0.f;''', '''	const int32 GRiDemoNeg = 0, GRiDemoFoe = 0, GRiDemoFx = 0; const float GRiDemoFwd = 0.f;''')
rep('''	const bool bAny = GRiDemo != 0 || GRiDemoPin != 0 || GRiDemoLoop != 0 ||''', '''	const bool bAny = GRiDemo != 0 || GRiDemoPin != 0 || GRiDemoLoop != 0 || GRiDemoFx != 0 ||''')
rep('''	if (GRiDemoLoop != 0)
	{''', '''	if (GRiDemoFx != 0 && Me)
	{
		// 粒の名指しの口: 1 種を自機の 5 m 前に出し続ける（出した数は [CC-GAP] の行が数える）
		static float SFxNext = 0.f;
		static const TCHAR* const KFxNames[] = { TEXT(""), TEXT("X3Mote"), TEXT("HealMote"), TEXT("X3Frost"), TEXT("X3Chip"), TEXT("X3Shatter"), TEXT("X3JellyShard") };
		if (Tw < SFxNext - 1.f) { SFxNext = 0.f; }
		if (Tw >= SFxNext && GRiDemoFx >= 1 && GRiDemoFx <= 6)
		{
			SFxNext = Tw + 0.25f;
			const float Side = 120.f * FMath::Sin(Tw * 1.3f);
			XGearCCFx2::GapFx(W, KFxNames[GRiDemoFx], Me->GetActorLocation() + Me->GetActorForwardVector() * 500.f + Me->GetActorRightVector() * Side + FVector(0.f, 0.f, 140.f), FRotator(90.f, 0.f, 0.f), true);
		}
	}
	if (GRiDemoLoop != 0)
	{''')
io.open(P, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
print("ok")
