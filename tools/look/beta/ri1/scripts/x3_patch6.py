# -*- coding: utf-8 -*-
"""RI1 段 1: 批評の陰性対照の口 xgear.CCRiDemoNeg（開発の版だけ）= 層を抜いた版（主だけ）。批評役が層を見ているかの確かめに使う（docs/93 §3 の 3）"""
import io

P = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCCombatView8.cpp"
raw = io.open(P, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in raw else "\n"
s = raw.replace("\r\n", "\n")


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:70], s.count(a))
    s = s.replace(a, b)


rep('''#else
	const int32 GRiDemo = 0, GRiDemoPin = 0, GRiDemoLoop = 0;''',
    '''	int32 GRiDemoNeg = 0;
	FAutoConsoleVariableRef CVarRiDemoNeg(TEXT("xgear.CCRiDemoNeg"), GRiDemoNeg,
		TEXT("CC RI1 段 1（開発の版だけ・批評の陰性対照）: 1 = 層を抜いた版（スローフィールド = 氷の板だけ・杭と輪と縁の線と粒なし / 回復の弾 = 外の殻だけ・入れ子と糸と角の印と粒なし）。0 = 既定"), ECVF_Cheat);
#else
	const int32 GRiDemoNeg = 0;
	const int32 GRiDemo = 0, GRiDemoPin = 0, GRiDemoLoop = 0;''')
rep('''	if (bLive)
	{
		// 副と地の層（Niagara・時間で進む本物だけ）。''', '''	const bool bNeg = GRiDemoNeg != 0;
	if (bLive && !bNeg)
	{
		// 副と地の層（Niagara・時間で進む本物だけ）。''')
rep('''	// 溜め（0〜0.25 秒）: 輪が足元へ集まる（半径 3.2 → 0.3 m・加速）
	if (Age < 0.25f)''', '''	// 溜め（0〜0.25 秒）: 輪が足元へ集まる（半径 3.2 → 0.3 m・加速）
	if (bNeg) { }
	else if (Age < 0.25f)''')
rep('''		M->SetVectorParameterValue(TEXT("Rim"), FLinearColor(Tc0.R, Tc0.G, Tc0.B, 1.f));''', '''		M->SetVectorParameterValue(TEXT("Rim"), FLinearColor(Tc0.R, Tc0.G, Tc0.B, bNeg ? 0.f : 1.f));''')
rep('''	if (Age > 0.40f)
	{''', '''	if (Age > 0.40f && !bNeg)
	{''')
rep('''	const float LockAge = Tt + H.LockSec;
	if (LockAge >= 0.f && HitAge < 0.35f)''', '''	const float LockAge = Tt + H.LockSec;
	const bool bNeg = GRiDemoNeg != 0;
	if (LockAge >= 0.f && HitAge < 0.35f && !bNeg)''')
rep('''		X2Draw(XK(Obj, 2), TEXT("JellyCap"), TEXT("Jelly_N"), FTransform(Q0 * FQuat(FVector::UpVector, -Spin * 1.7f + 0.6f),''', '''		if (!bNeg) { X2Draw(XK(Obj, 2), TEXT("JellyCap"), TEXT("Jelly_N"), FTransform(Q0 * FQuat(FVector::UpVector, -Spin * 1.7f + 0.6f),''')
rep('''Pos + Dir * (Sz * 14.f), FVector(Sz * 0.36f)), Lime, Open, 1.f, 1.f, 0.f);''', '''Pos + Dir * (Sz * 14.f), FVector(Sz * 0.36f)), Lime, Open, 1.f, 1.f, 0.f); }''')
rep('''		if (bLive && Tw >= H.NextShard)''', '''		if (bLive && !bNeg && Tw >= H.NextShard)''')
rep('''		for (int32 k = 0; k < 5; ++k)
		{
			const float An = 2.f * PI * float(k) / 5.f + Spin;''', '''		for (int32 k = 0; k < (bNeg ? 0 : 5); ++k)
		{
			const float An = 2.f * PI * float(k) / 5.f + Spin;''')
rep('''		if (bLive && !H.bHitFx) {''', '''		if (bLive && !bNeg && !H.bHitFx) {''')
rep('''		for (int32 r = 0; r < 2; ++r)
		{
			const float Xr''', '''		for (int32 r = 0; r < (bNeg ? 0 : 2); ++r)
		{
			const float Xr''')
io.open(P, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
print("ok")
