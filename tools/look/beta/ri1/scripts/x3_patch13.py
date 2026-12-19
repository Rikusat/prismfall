# -*- coding: utf-8 -*-
"""RI1 段 1: 批評 第 2 ラウンド（tools/look/beta/ri1/CRIT_s1_r2.md）の指摘の直し = 第 3 ラウンドの版
  スローフィールド: ① 広がる先 = 細い 1 本の線へ（太い白のベタ帯だった）・先の板の白さを下げる ② 溜めの輪を細く・出の瞬間から見える濃さへ ③ 杭 = 面を濃く戻す（透けすぎた）・根元を白く・出を 約 0.1 秒早く
                    ④ 板 = 濃く・夜の明るさを下げる・継ぎ目を走る光 ⑤ 瞬く光を大きく多く
  回復の弾: ⑥ 糸を細く・先へ薄く・長く ⑦ ロックの角 = 機体に合わせた決まった大きさ・4 つ同じ太さ・床に埋まらない高さ ⑧ 当たりの輪 = 塗りの輪（新しい材 ThreadFlat = 橙に見えない）・機体の上の高さ・残る光ともやを小さく薄く
            ⑨ 出てすぐの弾を小さく（印と字に重なった）"""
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
    # ① 広がる先
    ('''    " float fl = (1.0 - smoothstep(0.10 + fw0, 0.32 + fw0 * 2.0, abs(dd0 - g * rf))) * step(0.25, P0) * saturate((1.55 - P0) / 0.25) * live;"''',
     '''    " float fl = (1.0 - smoothstep(0.03 + fw0 * 0.5, 0.12 + fw0 * 1.5, abs(dd0 - g * rf))) * step(0.25, P0) * saturate((1.55 - P0) / 0.25) * live;"'''),
    ('''    " float al = saturate((va * (1.0 + 0.7 * bright) + shim) * thin + bright * 0.62) * body;"''',
     '''    " float al = saturate((va * (1.0 + 0.5 * bright) + shim) * thin + bright * 0.30) * body;"'''),
    ('''    " col = col + " + WHITE + " * (bright * 1.7 * body);"''', '''    " col = col + " + WHITE + " * (bright * 0.8 * body);"'''),
    ('''    " col = lerp(col, " + WHITE + " * WK, fl * step(0.0, Rim.a - 0.5)); col = lerp(col, " + ICE_GLOW + " * 2.2, cl);"''',
     '''    " col = lerp(col, " + ICE_L + " * 1.7, fl * step(0.0, Rim.a - 0.5)); col = lerp(col, " + ICE_GLOW + " * 2.2, cl);"'''),
    # ② 溜めの輪
    ('''    " float cl = (1.0 - smoothstep(0.06 + fw0, 0.20 + fw0 * 2.0, abs(dd0 - rcg))) * step(P0, 0.25) * (0.35 + 0.65 * xc) * live * step(0.0, Rim.a - 0.5);"''',
     '''    " float cl = (1.0 - smoothstep(0.03 + fw0 * 0.5, 0.10 + fw0 * 1.5, abs(dd0 - rcg))) * step(P0, 0.25) * (0.75 + 0.25 * xc) * live * step(0.0, Rim.a - 0.5);"'''),
    # ④ 板
    ('''    " float va = lerp(0.64, 0.93, h); float dk = lerp(0.52, 1.18, hb);"''', '''    " float va = lerp(0.72, 0.95, h); float dk = lerp(0.52, 1.18, hb);"'''),
    ('''    " col = lerp(col, " + WHITE + " * WK, saturate(seam * 0.72 + bevel * 0.18 + ca * 0.22));"''',
     '''    " float run = pow(saturate(sin(Tm * 1.8 - dd0 * 0.8 + h * 2.0)), 3.0);"                                # 継ぎ目を外へ走る光
    " col = lerp(col, " + WHITE + " * WK, saturate(seam * (0.55 + 0.40 * run) + bevel * 0.18 + ca * 0.22));"'''),
    ('''"IcePlate": dict(code=sub(ICE_PLATE, CK=1.45, WK=2.3, RK=2.6)''', '''"IcePlate": dict(code=sub(ICE_PLATE, CK=1.25, WK=2.1, RK=2.6)'''),
    # ⑤ 瞬く光
    ('''    " float2 sq = p / 0.42 + P3 * 5.1; float2 si = floor(sq); float sh = F.h2(si + 1.3);"''',
     '''    " float2 sq = p / 0.60 + P3 * 5.1; float2 si = floor(sq); float sh = F.h2(si + 1.3);"'''),
    ('''    " float star = max((1.0 - smoothstep(0.0, 0.035, min(abs(sd.x), abs(sd.y)))) * (1.0 - smoothstep(0.04, 0.24, length(sd))), 1.0 - smoothstep(0.02, 0.07, length(sd)));"''',
     '''    " float star = max((1.0 - smoothstep(0.0, 0.045, min(abs(sd.x), abs(sd.y)))) * (1.0 - smoothstep(0.06, 0.36, length(sd))), 1.0 - smoothstep(0.03, 0.10, length(sd)));"'''),
    ('''    " float spk = star * tw * step(0.70, sh) * step(dd0, g * rf * 0.97)''', '''    " float spk = star * tw * step(0.55, sh) * step(dd0, g * rf * 0.97)'''),
    # ③ 杭
    ('''    "float hf = UV.x; float rs = UV.y; float te = UV2.y; float fr = UV3.x; float fnd = UV3.y;"''',
     '''    "float hf = UV.x; float rs = UV.y; float te = 0.34 + (UV2.y - 0.42) * 0.85; float fr = UV3.x; float fnd = UV3.y;"'''),
    ('''    "float3 w = float3(UV1.x, UV1.y, UV2.x); float te = UV2.y; float fr = UV3.x; float rs = UV.y;"''',
     '''    "float3 w = float3(UV1.x, UV1.y, UV2.x); float te = 0.34 + (UV2.y - 0.42) * 0.85; float fr = UV3.x; float rs = UV.y;"'''),
    ('''    " float al = max(0.60 + 0.25 * fres, edge * 0.96) * (1.0 - ek * ek * ek) * step(0.0, age);"''',
     '''    " float al = max(0.76 + 0.18 * fres, edge * 0.96) * (1.0 - ek * ek * ek) * step(0.0, age);"'''),
    ('''    " float3 col = lerp(" + ICE_GLOW + " * 1.35, shd, smoothstep(0.0, 0.34, hf));"''',
     '''    " float3 col = lerp(" + ICE_GLOW + " * 1.35, shd, smoothstep(0.0, 0.34, hf));"
    " col = lerp(" + WHITE + " * 1.25, col, smoothstep(0.0, 0.10, hf));"'''),
    # ⑧ 塗りの輪
    ('''MATS.update({
    "Thread": dict(code=THREAD,''',
     '''MATS.update({
    "ThreadFlat": dict(code=THREAD, inputs=["UV"], params=dict(P4), vparams=dict(COLP), team=False, usage="mesh", nf=(60.0, 140.0)),   # 押し出し無し = 輪の網（UV.y = 内 0 → 外 1）に塗る
    "Thread": dict(code=THREAD,'''),
])

patch(X + "XGearCCCombatView8.cpp", [
    ('''	if (Age > 0.40f && !bNeg)''', '''	if (Age > 0.32f && !bNeg)'''),
    # ⑦ ロックの角
    ('''		const float Kd = FMath::Clamp(float(FVector::Dist(CamP, To)) / 1500.f, 0.7f, 3.f);   // カメラから遠い相手でも印の大きさと線の太さを保つ
		const float Hx = (250.f + 150.f * (1.f - X)) * FMath::Max(Kd, 1.f), Hy = (140.f + 90.f * (1.f - X)) * FMath::Max(Kd, 1.f), Lg = 95.f * Kd, Wd = ((LockAge >= 0.25f) ? 13.f + 9.f * Flash : 10.f) * Kd;''',
     '''		const float Kd = FMath::Clamp(float(FVector::Dist(CamP, To)) / 1500.f, 0.6f, 2.2f);   // 線の太さと長さだけ、カメラからの距離で保つ（枠の大きさは機体に合わせて決まり）
		const float Hx = 185.f + 120.f * (1.f - X), Hy = 95.f + 70.f * (1.f - X), Lg = 62.f * Kd, Wd = ((LockAge >= 0.25f) ? 6.5f + 5.f * Flash : 5.5f) * Kd;'''),
    ('''			const FVector Cn = To - FVector(0.f, 0.f, 75.f) + Rt * (Sx * Hx) + Uv * (Sy * Hy);   // 印の中心 = 機体の見えの高さ（撮り f1 = 印が上へずれていた）''',
     '''			const FVector Cn = To - FVector(0.f, 0.f, 40.f) + Rt * (Sx * Hx) + Uv * (Sy * Hy);   // 印の中心 = 機体の見えの高さ・下の角が床に埋まらない（批評 r2 = 下の 2 つが点に見えた）'''),
    # ⑥ 糸
    ('''				const float Back = Sz * (34.f + 50.f * float(s + 1));   // 傘の大きさに比べた道のり（糸の長さ = 傘の約 1.8 倍 = 進む向きの後ろへ流れる）''',
     '''				const float Back = Sz * (40.f + 62.f * float(s + 1));   // 傘の大きさに比べた道のり（糸の長さ = 傘の約 2.3 倍 = 進む向きの後ろへ流れる）'''),
    ('''				const float Sw = FMath::Sin(Tw * 7.f + float(k) * 1.7f + float(s) * 0.9f) * (9.f + 11.f * float(s));''',
     '''				const float Sw = FMath::Sin(Tw * 7.f + float(k) * 1.7f + float(s) * 0.9f) * (12.f + 16.f * float(s));'''),
    ('''				Line(XK(Obj, 20 + k * 3 + s), A, B, 0.95f - 0.20f * float(s), (15.f - 3.5f * float(s)) * Sz, (s == 2) ? 1.f : 0.f);''',
     '''				Line(XK(Obj, 20 + k * 3 + s), A, B, 0.85f - 0.25f * float(s), (5.5f - 1.2f * float(s)) * Sz, (s == 2) ? 1.f : 0.f);   // 細く・先へ薄く（批評 r2 = 太い棒に見えた）'''),
    # ⑨ 出てすぐの弾を小さく
    ('''	const float Sz = 0.85f * (1.f - 0.22f * U) * XEo(Tt / 0.15f);''', '''	const float Sz = 0.85f * (0.62f + 0.38f * FMath::Clamp(U / 0.30f, 0.f, 1.f)) * (1.f - 0.22f * U) * XEo(Tt / 0.15f);'''),
    # ⑧ 当たり
    ('''			const float Xg = FMath::Clamp(HitAge / 1.3f, 0.f, 1.f);
			X2Draw(XK(Obj, 4), TEXT("JellyCap"), TEXT("Jelly_N"), FTransform(FQuat::Identity, To - Up * 70.f, FVector(1.8f + 0.3f * XEo(Xg))), Lime, 1.f, 1.f, 0.30f * (1.f - Xg) * FMath::Min(1.f, HitAge / 0.12f), 0.f);''',
     '''			const float Xg = FMath::Clamp(HitAge / 1.0f, 0.f, 1.f);
			X2Draw(XK(Obj, 4), TEXT("JellyCap"), TEXT("Jelly_N"), FTransform(FQuat::Identity, To - Up * 70.f, FVector(1.45f + 0.2f * XEo(Xg))), Lime, 1.f, 1.f, 0.20f * (1.f - Xg) * (1.f - Xg) * FMath::Min(1.f, HitAge / 0.12f), 0.f);'''),
    ('''X2Draw(XK(Obj, 17), TEXT("RingMid"), TEXT("FloorRing_N"), FTransform(FRotator::ZeroRotator, To - Up * 82.f, FVector(1.2f + 3.2f * XEo(Xe))), FLinearColor(Lime.R, Lime.G, Lime.B, 1.f), 0.f, 0.f, 1.f - Xe, 0.f);''',
     '''X2Draw(XK(Obj, 17), TEXT("RingMid"), TEXT("ThreadFlat_N"), FTransform(FRotator::ZeroRotator, To - Up * 78.f, FVector(1.2f + 3.0f * XEo(Xe))), FLinearColor(Lime.R, Lime.G, Lime.B, (1.f - Xe) * 0.9f), 0.f, 0.f, 1.5f, 0.f);'''),
    ('''FVector(Sz * (1.f + 1.2f * XEo(Un)))), Lime, 1.f, 0.f, 0.85f * (1.f - Un * Un), XEi(Un));''',
     '''FVector(Sz * (1.f + 0.8f * XEo(Un)))), Lime, 1.f, 0.f, 0.65f * (1.f - Un), XEi(Un));'''),
    ('''X2Draw(XK(Obj, 14 + r), TEXT("RingMid"), TEXT("FloorRing_N"), FTransform(FRotator::ZeroRotator, To + Up * (-110.f + 230.f * XEo(Xr)), FVector(2.4f - 0.5f * Xr)), FLinearColor(Lime.R, Lime.G, Lime.B, 1.f), 0.f, 0.f, FMath::Sin(Xr * PI), 0.f);''',
     '''X2Draw(XK(Obj, 14 + r), TEXT("RingMid"), TEXT("ThreadFlat_N"), FTransform(FRotator::ZeroRotator, To + Up * (-60.f + 210.f * XEo(Xr)), FVector(2.2f - 0.5f * Xr)), FLinearColor(Lime.R, Lime.G, Lime.B, FMath::Sin(Xr * PI) * 0.9f), 0.f, 0.f, 1.5f, 0.f);'''),
])
print("ok")
