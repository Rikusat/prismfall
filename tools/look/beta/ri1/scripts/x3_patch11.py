# -*- coding: utf-8 -*-
"""RI1 段 1: 批評 第 1 ラウンド（tools/look/beta/ri1/CRIT_s1_r1.md）の指摘の直し = 第 2 ラウンドの版
  スローフィールド: ① 溜めの輪（6 m → 0.4 m へ集まる）を材で描く（前の輪は自機の下に隠れた）② 広がる先に走る白い線 ③ 板 = 出た時は小さく（見本 = 0.30 秒に板はほぼ無い）・明るさを 3 段に散らす
                    ④ 範囲の縁の線を太く ⑤ 板の上で瞬く光（地の層 = 粒が画素で見えなかった分を材で）⑥ 杭 = 面の明暗を強く・白飛びを下げる・面を薄く（後ろの機体が透ける）
  回復の弾: ⑦ 糸とロックの角 = 新しい材 Thread（暗い縁つきの塗りの帯 = 前の帯は光の重ねで、明るい背景に沈み赤い床で橙に見えた）・角の印はカメラからの距離で大きさを保つ
            ⑧ 当たった後 = ほどける傘を濃く・輪を太く 3 本・足元から広がる輪・味方に残る光（1.3 秒）⑨ 傘の色を黄緑へ寄せる"""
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
    # ③ 板
    ('''    " float sc = (0.55 + 0.45 * k) * (1.0 - 0.5 * F.eo(ek, 0.0));"''',
     '''    " float sc = (0.22 + 0.78 * k) * (1.0 - 0.5 * F.eo(ek, 0.0));"'''),
    ('''    " float3 col = lerp(" + ICE_D + " * dk, " + ICE_L + ", 0.30 + 0.20 * hb + 0.50 * bright) * Col.rgb * CK;"''',
     '''    " float lv = floor(hb * 3.0) * 0.5;"                                                                  # 板ごとの明るさ 3 段（暗い水色・中・白）
    " float3 col = lerp(" + ICE_D + " * dk, " + ICE_L + ", saturate(0.10 + 0.55 * lv + 0.50 * bright)) * Col.rgb * CK;"'''),
    # ④ 縁の線
    ('''    " float rl = (1.0 - smoothstep(0.10, 0.20, abs(dd0 - rf))) * rk;"''', '''    " float rl = (1.0 - smoothstep(0.16, 0.30, abs(dd0 - rf))) * rk;"'''),
    ('''    " float rg = (1.0 - smoothstep(0.0, 0.75, abs(dd0 - rf))) * rk * 0.38 * step(dd0, rf + 0.75);"''',
     '''    " float rg = (1.0 - smoothstep(0.0, 0.85, abs(dd0 - rf))) * rk * 0.55 * step(dd0, rf + 0.85);"'''),
    # ①②⑤
    ('''    " return float4(col, al * Col.a * P2);"
)
# ---- 氷の杭''',
     '''    " float fw0 = min(fwidth(dd0), 0.5); float live = step(P1, 0.0);"
    " float fl = (1.0 - smoothstep(0.10 + fw0, 0.32 + fw0 * 2.0, abs(dd0 - g * rf))) * step(0.25, P0) * saturate((1.55 - P0) / 0.25) * live;"   # 広がる先に走る白い線
    " float xc = saturate(P0 / 0.25); float rcg = 0.4 + 6.0 * (1.0 - xc * xc * xc);"
    " float cl = (1.0 - smoothstep(0.06 + fw0, 0.20 + fw0 * 2.0, abs(dd0 - rcg))) * step(P0, 0.25) * (0.35 + 0.65 * xc) * live * step(0.0, Rim.a - 0.5);"   # 溜めの輪（6 m → 0.4 m・加速）
    " col = lerp(col, " + WHITE + " * WK, fl * step(0.0, Rim.a - 0.5)); col = lerp(col, " + ICE_GLOW + " * 2.2, cl);"
    " al = max(al, max(fl * 0.95 * step(0.0, Rim.a - 0.5), cl * 0.9));"
    " float2 sq = p / 0.42 + P3 * 5.1; float2 si = floor(sq); float sh = F.h2(si + 1.3);"
    " float2 sd = frac(sq) - 0.5 - (float2(F.h2(si + 7.7), F.h2(si + 2.9)) - 0.5) * 0.55;"
    " float tw = pow(saturate(sin(Tm * (1.4 + 2.2 * sh) + sh * 40.0)), 14.0);"
    " float star = max((1.0 - smoothstep(0.0, 0.035, min(abs(sd.x), abs(sd.y)))) * (1.0 - smoothstep(0.04, 0.24, length(sd))), 1.0 - smoothstep(0.02, 0.07, length(sd)));"
    " float spk = star * tw * step(0.70, sh) * step(dd0, g * rf * 0.97) * saturate((P0 - 0.9) / 0.4) * live * step(0.0, Rim.a - 0.5);"   # 板の上で瞬く光（地の層）
    " col = lerp(col, " + WHITE + " * WK, spk); al = max(al, spk * 0.95);"
    " return float4(col, al * Col.a * P2);"
)
# ---- 氷の杭'''),
    # ⑥ 杭
    ('''    " float3 shd = lerp(" + ICE_D + ", " + ICE_L + ", 0.20 + 0.80 * lb);"''',
     '''    " float3 shd = lerp(" + ICE_D + " * 0.85, " + ICE_L + ", pow(lb, 1.6));"'''),
    ('''    " col = col * (0.82 + 0.30 * fnd) + " + WHITE + " * (fres * 0.75);"''',
     '''    " col = col * (0.62 + 0.55 * fnd) + " + WHITE + " * (fres * 0.75);"'''),
    ('''    " float al = max(0.84 + 0.12 * fres, edge * 0.96) * (1.0 - ek * ek * ek) * step(0.0, age);"''',
     '''    " float al = max(0.60 + 0.25 * fres, edge * 0.96) * (1.0 - ek * ek * ek) * step(0.0, age);"'''),
    ('''code=sub(ICE_SPIKE, SK=1.75)''', '''code=sub(ICE_SPIKE, SK=1.30)'''),
    # ⑨ 傘の色
    ('''    " float3 lime = Col.rgb; float3 dk = lime * 0.40;"''', '''    " float3 lime = Col.rgb; float3 dk = lime * 0.55;"'''),
    ('''    " float3 cFace = lerp(lime * 0.95, lime * 2.9 + " + WHITE + " * 1.3, P1);"''',
     '''    " float3 cFace = lerp(lime * 1.25, lime * 2.9 + " + WHITE + " * 1.3, P1);"'''),
    ('''    " col = lerp(col, lime * 0.22, sil * 0.85);"''', '''    " col = lerp(col, lime * 0.30, sil * 0.70);"'''),
    # ⑦ 新しい材 Thread
    ('''MATS.update({
    "Ribbon3": dict(code=RIBBON3, inputs=["UV"], team=False, usage="ribbon"),''',
     '''# ---- 塗りの帯（SM_X2_Ribbon・カメラへ向く）: 暗い縁つきの色の帯 = 明るい背景でも赤い床でも同じ色に読める（光の重ねの帯 Beam は沈んだ = 批評 r1）
#      P0 = 長さ cm（未使用）/ P1 = 1 で両端を細く薄く / P2 = 芯の明るさ / P3 = 0（押し出しの弧 cm）
THREAD = (
    "float v = abs((UV.y - 0.5) * 2.0);"
    " float core = 1.0 - smoothstep(0.30, 0.62, v);"
    " float body = 1.0 - smoothstep(0.80, 1.0, v);"
    " float ends = lerp(1.0, saturate(UV.x / 0.08) * saturate((1.0 - UV.x) / 0.30), saturate(P1));"
    " float3 col = lerp(Col.rgb * 0.22, Col.rgb * max(P2, 0.1), core);"
    " return float4(col, body * ends * Col.a);"
)
MATS.update({
    "Thread": dict(code=THREAD, inputs=["UV"], params=dict(P4), vparams=dict(COLP), wpo=BEAM_WPO, wpo_inputs=["Lp", "Ox", "Oy", "Cp", "Wp"], team=False, usage="mesh", nf=(60.0, 140.0)),
    "Ribbon3": dict(code=RIBBON3, inputs=["UV"], team=False, usage="ribbon"),'''),
])

patch(X + "XGearCCCombatView8.cpp", [
    ('''	const FLinearColor Lime = FLinearColor::FromSRGBColor(FColor(178, 255, 72));   // #B2FF48（Ric）
''',
     '''	const FLinearColor Lime = FLinearColor::FromSRGBColor(FColor(178, 255, 72));   // #B2FF48（Ric）
	// 塗りの帯（材 Thread = 暗い縁つき・明るい背景でも沈まない）: 糸とロックの角の印に使う
	auto Line = [&](uint64 Key, const FVector& A, const FVector& B, float Al, float Wd, float Taper)
	{
		const FVector D = B - A; const float Len = float(D.Size());
		if (Len < 4.f) { return; }
		X2Draw(Key, TEXT("Ribbon"), TEXT("Thread_N"), FTransform(D.Rotation(), A, FVector(Len / 100.f, Wd / 100.f, 1.f)), FLinearColor(Lime.R, Lime.G, Lime.B, Al), Len, Taper, 1.5f, 0.f);
	};
'''),
    ('''	if (HitAge > 0.95f) { return false; }''', '''	if (HitAge > 1.35f) { return false; }'''),
    ('''		const float Hx = 250.f + 150.f * (1.f - X), Hy = 140.f + 90.f * (1.f - X), Lg = 75.f, Wd = (LockAge >= 0.25f) ? 9.f + 6.f * Flash : 6.f;''',
     '''		const float Kd = FMath::Clamp(float(FVector::Dist(CamP, To)) / 1500.f, 0.7f, 3.f);   // カメラから遠い相手でも印の大きさと線の太さを保つ
		const float Hx = (250.f + 150.f * (1.f - X)) * FMath::Max(Kd, 1.f), Hy = (140.f + 90.f * (1.f - X)) * FMath::Max(Kd, 1.f), Lg = 95.f * Kd, Wd = ((LockAge >= 0.25f) ? 13.f + 9.f * Flash : 10.f) * Kd;'''),
    ('''			DrawX2Beam(XK(Obj, 40 + c * 2), Cn, Cn - Rt * (Sx * Lg), FLinearColor(Lime.R, Lime.G, Lime.B, Al), Wd, 0.f, 1.f, 0.f, 0.5f);
			DrawX2Beam(XK(Obj, 41 + c * 2), Cn, Cn - Uv * (Sy * Lg), FLinearColor(Lime.R, Lime.G, Lime.B, Al), Wd, 0.f, 1.f, 0.f, 0.5f);''',
     '''			Line(XK(Obj, 40 + c * 2), Cn + Rt * (Sx * Wd * 0.5f), Cn - Rt * (Sx * Lg), Al, Wd, 0.f);
			Line(XK(Obj, 41 + c * 2), Cn + Uv * (Sy * Wd * 0.5f), Cn - Uv * (Sy * Lg), Al, Wd, 0.f);'''),
    ('''				const float Back = Sz * (26.f + 36.f * float(s + 1));   // 傘の大きさに比べた道のり（糸の長さ = 傘の約 1.3 倍・撮り d1 = 2 倍は真っ直ぐな線に見えた）''',
     '''				const float Back = Sz * (34.f + 50.f * float(s + 1));   // 傘の大きさに比べた道のり（糸の長さ = 傘の約 1.8 倍 = 進む向きの後ろへ流れる）'''),
    ('''				DrawX2Beam(XK(Obj, 20 + k * 3 + s), A, B, FLinearColor(Lime.R, Lime.G, Lime.B, 0.85f - 0.22f * float(s)), 9.f - 2.2f * float(s), 0.f, 1.f, 0.f, 0.6f);''',
     '''				Line(XK(Obj, 20 + k * 3 + s), A, B, 0.95f - 0.20f * float(s), (15.f - 3.5f * float(s)) * Sz, (s == 2) ? 1.f : 0.f);'''),
    ('''		const float Un = FMath::Clamp(HitAge / 0.5f, 0.f, 1.f);
		if (Un < 1.f)
		{
			X2Draw(XK(Obj, 1), TEXT("JellyCap"), TEXT("Jelly_N"), FTransform(Q0, P3 - Up * (60.f * Un * Un), FVector(Sz * (1.f + 0.9f * XEo(Un)))), Lime, 1.f, 0.f, 0.75f * (1.f - Un), XEi(Un));   // 味方の機体を覆わない（撮り e2）''',
     '''		const float Un = FMath::Clamp(HitAge / 0.6f, 0.f, 1.f);
		if (!bNeg)
		{
			// 味方に残る光（1.3 秒かけて消える）と、足元から広がる輪（0.7 秒・減速）
			const float Xg = FMath::Clamp(HitAge / 1.3f, 0.f, 1.f);
			X2Draw(XK(Obj, 4), TEXT("JellyCap"), TEXT("Jelly_N"), FTransform(FQuat::Identity, To - Up * 70.f, FVector(1.8f + 0.3f * XEo(Xg))), Lime, 1.f, 1.f, 0.30f * (1.f - Xg) * FMath::Min(1.f, HitAge / 0.12f), 0.f);
			const float Xe = FMath::Clamp(HitAge / 0.7f, 0.f, 1.f);
			if (Xe < 1.f) { X2Draw(XK(Obj, 17), TEXT("RingMid"), TEXT("FloorRing_N"), FTransform(FRotator::ZeroRotator, To - Up * 82.f, FVector(1.2f + 3.2f * XEo(Xe))), FLinearColor(Lime.R, Lime.G, Lime.B, 1.f), 0.f, 0.f, 1.f - Xe, 0.f); }
		}
		if (Un < 1.f)
		{
			X2Draw(XK(Obj, 1), TEXT("JellyCap"), TEXT("Jelly_N"), FTransform(Q0, P3 - Up * (70.f * XEo(Un)), FVector(Sz * (1.f + 1.2f * XEo(Un)))), Lime, 1.f, 0.f, 0.85f * (1.f - Un * Un), XEi(Un));   // 傘が開いて相手にかぶさる'''),
    ('''		for (int32 r = 0; r < (bNeg ? 0 : 2); ++r)
		{
			const float Xr = FMath::Clamp((HitAge - 0.12f * float(r)) / 0.78f, 0.f, 1.f);
			if (Xr <= 0.f || Xr >= 1.f) { continue; }
			X2Draw(XK(Obj, 14 + r), TEXT("RingThin"), TEXT("FloorRing_N"),''',
     '''		for (int32 r = 0; r < (bNeg ? 0 : 3); ++r)
		{
			const float Xr = FMath::Clamp((HitAge - 0.16f * float(r)) / 0.85f, 0.f, 1.f);
			if (Xr <= 0.f || Xr >= 1.f) { continue; }
			X2Draw(XK(Obj, 14 + r), TEXT("RingMid"), TEXT("FloorRing_N"),'''),
])
print("ok")
