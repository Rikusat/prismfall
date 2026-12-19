# -*- coding: utf-8 -*-
"""RI1 段 1: 実時間の撮り c2 を見ての直し（見えを締める回）
  ① 氷の板 = さらに濃く（赤い床の上でまだ桃色）・板の縁と継ぎ目を画素の幅でなめらかに（浅い角度で点線に見えた）
  ② 副と地の粒 = 大きく・多く（10 cm 級の粒は 10 m 先で 1〜4 画素 = 見えなかった）
  ③ 口 xgear.CCRiDemoNeg 2 = 粒だけ抜く（粒が出ている事を、同じランの画素の差で確かめる）"""
import io

R = r"C:\Users\佐藤　陸\prismfall\prismfall"
X = R + r"\tools\ue\cpp_src\XGear" + "\\"


def patch(p, pairs):
    raw = io.open(p, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in raw else "\n"
    s = raw.replace("\r\n", "\n")
    for a, b in pairs:
        assert s.count(a) == 1, (p[-40:], a[:70], s.count(a))
        s = s.replace(a, b)
    io.open(p, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
    print("✅", p[len(R) + 1:], len(pairs))


patch(R + r"\tools\vfx\x2_shaders.py", [
    ('''    " float va = lerp(0.50, 0.88, h); float dk = lerp(0.52, 1.18, hb);"''',
     '''    " float va = lerp(0.64, 0.93, h); float dk = lerp(0.52, 1.18, hb);"'''),
    ('''    " float body = smoothstep(inset, inset + 0.035, e);"
    " float seam = body * (1.0 - smoothstep(0.02, 0.085, e - inset));"''',
     '''    " float fwe = min(fwidth(e), 0.25);"                                                                # 画素 1 つぶんの幅（浅い角度で細い線が点線にならないように、縁と継ぎ目をこの幅だけ広げる）
    " float body = smoothstep(inset - fwe * 0.5, inset + 0.035 + fwe, e);"
    " float seam = body * (1.0 - smoothstep(0.02 + fwe * 0.5, 0.085 + fwe * 1.5, e - inset));"'''),
])

patch(X + "XGearCCVfxBuild.cpp", [
    ('''{ X1Puff(TEXT("FbDust@N"), 2, 110.f, 190.f, 0.45f, 0.70f, 90.f, 30.f, 90.f, 40.f), X1Puff(TEXT("GlintI@N"), 2, 10.f, 18.f, 0.35f, 0.55f, 80.f, 30.f, 80.f, 60.f, 0.03f) });''',
     '''{ X1Puff(TEXT("FbDust@N"), 2, 120.f, 210.f, 0.45f, 0.70f, 90.f, 30.f, 90.f, 40.f), X1Puff(TEXT("GlintI@N"), 4, 18.f, 34.f, 0.40f, 0.65f, 90.f, 30.f, 110.f, 60.f, 0.03f) });'''),
    ('''{ Cry(TEXT("CrystalI@N"), 0, 4, 0.30f, 0.45f, 140.f, 360.f, 70.f, 0.05f, 0.12f, -1500.f, 0.4f), X1Puff(TEXT("GlintI@N"), 2, 8.f, 14.f, 0.25f, 0.40f, 30.f, 40.f, 120.f, -200.f) });''',
     '''{ Cry(TEXT("CrystalI@N"), 0, 5, 0.35f, 0.55f, 160.f, 400.f, 70.f, 0.09f, 0.20f, -1500.f, 0.4f), X1Puff(TEXT("GlintI@N"), 3, 14.f, 24.f, 0.30f, 0.45f, 30.f, 40.f, 140.f, -200.f) });'''),
    ('''{ X1Puff(TEXT("GlintI@N"), 2, 8.f, 15.f, 1.0f, 1.5f, 90.f, 20.f, 50.f, 70.f) });''',
     '''{ X1Puff(TEXT("GlintI@N"), 3, 16.f, 28.f, 1.1f, 1.7f, 90.f, 20.f, 50.f, 80.f) });'''),
    ('''{ Cry(TEXT("CrystalI@N"), 1, 5, 0.40f, 0.70f, 180.f, 560.f, 80.f, 0.10f, 0.22f, -1200.f, 0.5f),''',
     '''{ Cry(TEXT("CrystalI@N"), 1, 6, 0.45f, 0.75f, 180.f, 560.f, 80.f, 0.14f, 0.30f, -1200.f, 0.5f),'''),
    ('''{ Cry(TEXT("CrystalL@N"), 0, 2, 0.40f, 0.60f, 20.f, 90.f, 180.f, 0.035f, 0.075f, -160.f, 1.5f), X1Puff(TEXT("GlintL@N"), 1, 7.f, 12.f, 0.40f, 0.60f, 10.f, 10.f, 30.f, -30.f) });''',
     '''{ Cry(TEXT("CrystalL@N"), 0, 3, 0.45f, 0.70f, 20.f, 90.f, 180.f, 0.06f, 0.12f, -160.f, 1.5f), X1Puff(TEXT("GlintL@N"), 2, 12.f, 20.f, 0.45f, 0.70f, 10.f, 10.f, 30.f, -30.f) });'''),
    ('''{ Cry(TEXT("CrystalL@N"), 0, 10, 0.40f, 0.70f, 150.f, 520.f, 180.f, 0.05f, 0.12f, -900.f, 0.8f), X1Puff(TEXT("GlintL@N"), 8, 12.f, 24.f, 0.5f, 0.9f, 60.f, 40.f, 140.f, -220.f, 0.03f) });''',
     '''{ Cry(TEXT("CrystalL@N"), 0, 12, 0.45f, 0.75f, 150.f, 520.f, 180.f, 0.08f, 0.17f, -900.f, 0.8f), X1Puff(TEXT("GlintL@N"), 10, 18.f, 32.f, 0.5f, 0.9f, 60.f, 40.f, 140.f, -220.f, 0.03f) });'''),
])

patch(X + "XGearCCCombatView8.cpp", [
    ('''	const bool bNeg = GRiDemoNeg != 0;
	if (bLive && !bNeg)
	{
		// 副と地の層（Niagara・時間で進む本物だけ）。''',
     '''	const bool bNeg = (GRiDemoNeg & 1) != 0;   // 1 = 層を全部抜く / 2 = 粒だけ抜く（粒が出ている事を画素の差で確かめる用）
	if (bLive && GRiDemoNeg == 0)
	{
		// 副と地の層（Niagara・時間で進む本物だけ）。'''),
    ('''			F.NextMote = Age + 0.45f;
			for (int32 k = 0; k < 3; ++k)''', '''			F.NextMote = Age + 0.30f;
			for (int32 k = 0; k < 4; ++k)'''),
    ('''	const bool bNeg = GRiDemoNeg != 0;
	if (LockAge >= 0.f && HitAge < 0.35f && !bNeg)''', '''	const bool bNeg = (GRiDemoNeg & 1) != 0;
	if (LockAge >= 0.f && HitAge < 0.35f && !bNeg)'''),
    ('''		if (bLive && !bNeg && Tw >= H.NextShard)''', '''		if (bLive && GRiDemoNeg == 0 && Tw >= H.NextShard)'''),
    ('''		if (bLive && !bNeg && !H.bHitFx) {''', '''		if (bLive && GRiDemoNeg == 0 && !H.bHitFx) {'''),
    ('''1 = 層を抜いた版（スローフィールド = 氷の板だけ・杭と輪と縁の線と粒なし / 回復の弾 = 外の殻だけ・入れ子と糸と角の印と粒なし）。0 = 既定"), ECVF_Cheat);''',
     '''1 = 層を抜いた版（スローフィールド = 氷の板だけ・杭と輪と縁の線と粒なし / 回復の弾 = 外の殻だけ・入れ子と糸と角の印と粒なし）/ 2 = 粒だけ抜く。0 = 既定"), ECVF_Cheat);'''),
])
print("ok")
