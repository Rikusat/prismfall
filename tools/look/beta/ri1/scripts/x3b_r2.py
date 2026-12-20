# -*- coding: utf-8 -*-
"""RI1 段 1b 第 2 ラウンドの直し（批評 CRIT_s1b_r1.md §3）
  杭: 網を作り直す（太さ 約 2 倍・束を詰める・出る時刻 0.44〜1.15 秒・切り口を斜めに = 欠片が尖る）/ 材 = 面の色を濃く暗く（床より暗い自チームの色 + 太い白い縁）/ 終わりの灰色のもやをやめる
  弾: 傘の軸を立てる（横顔）・糸は傘の縁から下へ垂れて後ろへ流れる・縁を明るく中を透かす（芯の白い塊をやめる）・当たりで傘が開く + 輪 2 重・床の光を濃い黄緑に・ロックの角の芯を明るく"""
import io
import re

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


# ---- 網: ice_spikes2 を丸ごと差し替える
P = R + r"\tools\vfx\x2_meshes.py"
raw = io.open(P, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in raw else "\n"
s = raw.replace("\r\n", "\n")
i0 = s.index("def ice_spikes2(seed=11):")
i1 = s.index("\n\nJELLY_RINGS = [")
assert s.count("def ice_spikes2(seed=11):") == 1 and i1 > i0
NEW = r'''def ice_spikes2(seed=11):
    """氷の杭の束 v2（RI1 段 1b・1 つの網・描画 1 回）= コアの結晶の作りを移した物（tools/look/beta/ri1/RESEARCH_core_crystal.md）:
       六角の柱 + 尖った先・半径は辺ごとに不揃い・先端は軸からずらす / 束 = 大 1 + 中 2 + 小 3 を根元で寄せる（外へ開く・外ほど大きく傾く）+ 小の単独。
       数 = 束 13（大 13・中 26）+ 小 59 = 98 本（設計 §8.7 の上限 = 大 40 + 小 80）。🔴 第 2 ラウンド（批評 r1 = 細い鉛筆に見えた）: 太さ 約 2 倍（大 36〜52 cm・中 22〜32・小 12〜20）・
       高さ = 大 2.0〜2.8 m・中 1.1〜1.7 m・小 0.45〜0.95 m（段 1 の 3.2 m より低い）・出る時刻 = 中心 0.44 秒 → 縁 1.15 秒。
       終わりに砕ける = 1 本を高さで 2〜4 片に分け（切り口は斜め = 欠片が尖る・蓋つき）、材の押し出しが片ごとに外へ飛ばして回す。
       頂点の数（18 個の枠）: UV0 = 根元の中心からの矢 x・y cm / UV1 = (矢 z cm, 突き出す時刻 秒) / UV2 = 軸の向き x・y（単位の矢）/ UV3 = (高さの段 0 根元〜1 肩〜2 先, 片の中心の高さ cm = 軸に沿って)
       頂点の色 = (杭ごとの乱数, 根元の半径 cm ÷ 64, 片ごとの乱数, 面の幅の座標 0〜1〔縁 = 0 と 1〕)。面ごとの乱数は材が法線から作る"""
    rng = random.Random(seed)
    m = Mesh()
    cl = []
    tries = 0
    while len(cl) < 13 and tries < 6000:
        tries += 1
        a = rng.uniform(0, 2 * math.pi)
        d = 14.0 * math.sqrt(rng.uniform(0.04, 0.80))
        rf = 14.0 * ice_lump(a)
        if d < 3.0 or d > rf * 0.87:
            continue
        u, v = d * math.cos(a), d * math.sin(a)
        if any(math.hypot(u - b[0], v - b[1]) < 3.2 for b in cl):
            continue
        if d < 6.0 and sum(1 for b in cl if math.hypot(b[0], b[1]) < 6.0) >= 2:
            continue
        cl.append((u, v))
    spikes = []   # (u, v, 長さ cm, 半径 cm, 傾き rad, 傾く向き rad, 段 0 大 1 中 2 小, 時刻のずれ)
    for (u, v) in cl:
        d = math.hypot(u, v); th = math.atan2(v, u)
        sc = 0.72 if d < 6.0 else 1.0
        rb = rng.uniform(36, 52) * sc
        spikes.append((u, v, rng.uniform(200, 280) * sc, rb, math.radians(rng.uniform(4, 12)), th + rng.uniform(-0.6, 0.6), 0, 0.0))
        a0 = rng.uniform(0, 2 * math.pi)
        for k in range(2):
            a = a0 + math.pi * k + rng.uniform(-0.5, 0.5); rm = rng.uniform(22, 32) * sc
            r = (rb * 0.75 + rm * 0.6) / 100.0   # 大の根元に食い込む（束）
            spikes.append((u + r * math.cos(a), v + r * math.sin(a), rng.uniform(110, 170) * sc, rm, math.radians(rng.uniform(16, 30)), a + rng.uniform(-0.3, 0.3), 1, 0.05))
        for k in range(3):
            a = a0 + 2.09 * k + rng.uniform(-0.6, 0.6); rm = rng.uniform(12, 20) * sc
            r = (rb * 1.05 + rm) / 100.0 + rng.uniform(0.0, 0.18)
            spikes.append((u + r * math.cos(a), v + r * math.sin(a), rng.uniform(45, 95) * sc, rm, math.radians(rng.uniform(28, 46)), a + rng.uniform(-0.3, 0.3), 2, 0.10))
    lone = 0
    while lone < 20 and tries < 12000:
        tries += 1
        a = rng.uniform(0, 2 * math.pi)
        d = 14.0 * math.sqrt(rng.uniform(0.03, 0.84))
        if d < 2.2 or d > 14.0 * ice_lump(a) * 0.92:
            continue
        u, v = d * math.cos(a), d * math.sin(a)
        if any(math.hypot(u - b[0], v - b[1]) < 1.6 for b in cl):
            continue
        spikes.append((u, v, rng.uniform(45, 90), rng.uniform(12, 20), math.radians(rng.uniform(8, 36)), rng.uniform(0, 2 * math.pi), 2, 0.06))
        lone += 1
    n = 6
    for (u, v, hh, br, tilt, tdir, tier, dte) in spikes:
        d = math.hypot(u, v); th = math.atan2(v, u)
        frac = min(d / (14.0 * ice_lump(th)), 1.0)
        te = 0.34 + frac * 0.70 + dte + rng.uniform(0, 0.03)
        rs = rng.random()
        ax = _n((math.sin(tilt) * math.cos(tdir), math.sin(tilt) * math.sin(tdir), math.cos(tilt)))
        ref = (0.0, 0.0, 1.0) if abs(ax[2]) < 0.9 else (1.0, 0.0, 0.0)
        e1 = _n(_cross(ax, ref)); e2 = _cross(ax, e1)
        rot = rng.uniform(0, 2 * math.pi / n)
        rad = [1.0 + 0.24 * rng.uniform(-1.0, 1.0) for _ in range(n)]
        ang = [rot + 2 * math.pi * (k + rng.uniform(-0.12, 0.12)) / n for k in range(n)]
        taper = rng.uniform(0.08, 0.32)
        tip = max(rng.uniform(0.24, 0.42), min(0.6, 2.2 * br * (1.0 - taper) / hh))
        ysh = hh * (1.0 - tip)                                   # 肩（先細りの始まり）までの長さ（軸に沿って）
        if tier == 0:
            cuts = [0.0, ysh * rng.uniform(0.28, 0.36), ysh * rng.uniform(0.60, 0.70), ysh]
        elif tier == 1:
            cuts = [0.0, ysh * rng.uniform(0.42, 0.55), ysh]
        else:
            cuts = [0.0, ysh]
        # 切り口の傾き（根元と肩は平ら・間の切り口は斜め = 砕けた片の端が尖る）
        slope = [0.0] + [rng.uniform(0.45, 0.95) * rng.choice((-1.0, 1.0)) for _ in range(len(cuts) - 2)] + [0.0]
        sph = [rng.uniform(0, 2 * math.pi) for _ in cuts]
        off1, off2 = rng.uniform(-0.30, 0.30) * br, rng.uniform(-0.30, 0.30) * br
        B = (u * 100.0, v * 100.0, 0.0)

        def cut_y(k, j):
            return cuts[j] + slope[j] * br * rad[k % n] * math.cos(ang[k % n] - sph[j])

        def cut_pt(k, j):
            """切り口 j の輪の k 番目の頂点 = (根元の中心からの矢, 軸に沿った長さ cm)"""
            y = cut_y(k, j)
            rr = br * rad[k % n] * (1.0 - taper * (min(max(y, 0.0), ysh) / max(ysh, 1e-6)))
            c, sn = math.cos(ang[k % n]), math.sin(ang[k % n])
            return tuple(ax[i] * y + rr * (c * e1[i] + sn * e2[i]) for i in range(3)), y

        apex = tuple(ax[i] * hh + off1 * e1[i] + off2 * e2[i] for i in range(3))

        def vtx(w, nrm, he, hs, sr, uu):
            p = (B[0] + w[0], B[1] + w[1], B[2] + w[2])
            return m.vert(p, nrm, (w[0], w[1]), (w[2], te), (ax[0], ax[1]), (he, hs), (rs, min(br / 64.0, 1.0), sr, uu))

        def tri(ws, hes, hs, sr, uus, cen):
            A, Bq, C = ws
            nrm = _n(_cross(_sub(Bq, A), _sub(C, A)))
            mid = tuple((A[i] + Bq[i] + C[i]) / 3.0 - cen[i] for i in range(3))
            order = (0, 1, 2)
            if nrm[0] * mid[0] + nrm[1] * mid[1] + nrm[2] * mid[2] < 0:
                nrm = (-nrm[0], -nrm[1], -nrm[2]); order = (0, 2, 1)
            ids = [vtx(ws[i], nrm, hes[i], hs, sr, uus[i]) for i in order]
            m.tri(ids[0], ids[1], ids[2])

        nseg = len(cuts) - 1
        for sgi in range(nseg):
            hs = (cuts[sgi] + cuts[sgi + 1]) * 0.5; sr = rng.random()
            cen = tuple(ax[i] * hs for i in range(3))
            for k in range(n):
                (a0_, ya0), (a1_, ya1) = cut_pt(k, sgi), cut_pt(k + 1, sgi)
                (b0_, yb0), (b1_, yb1) = cut_pt(k, sgi + 1), cut_pt(k + 1, sgi + 1)
                tri((a0_, a1_, b1_), (ya0 / ysh, ya1 / ysh, yb1 / ysh), hs, sr, (0.0, 1.0, 1.0), cen)
                tri((a0_, b1_, b0_), (ya0 / ysh, yb1 / ysh, yb0 / ysh), hs, sr, (0.0, 1.0, 0.0), cen)
            # 切り口の蓋（砕けた時に中が空に見えない）: 上の面（最後の片は先端が塞ぐ）と下の面（根元は床の下 = 要らない）
            c0, c1 = tuple(ax[i] * cuts[sgi] for i in range(3)), tuple(ax[i] * cuts[sgi + 1] for i in range(3))
            h0, h1 = cuts[sgi] / ysh, cuts[sgi + 1] / ysh
            for k in range(n):
                if sgi > 0:
                    tri((c0, cut_pt(k + 1, sgi)[0], cut_pt(k, sgi)[0]), (h0, h0, h0), hs, sr, (0.5, 0.5, 0.5), cen)
                if sgi < nseg - 1:
                    tri((c1, cut_pt(k, sgi + 1)[0], cut_pt(k + 1, sgi + 1)[0]), (h1, h1, h1), hs, sr, (0.5, 0.5, 0.5), cen)
        # 先端の片（肩 → 先）: 高さの段 = 1（肩）→ 2（先）。面の幅の座標 = 肩で 0 と 1・先で 0.5
        hs = ysh + (hh - ysh) * 0.4; sr = rng.random()
        cen = tuple(ax[i] * hs for i in range(3))
        csh = tuple(ax[i] * ysh for i in range(3))
        for k in range(n):
            tri((cut_pt(k, nseg)[0], cut_pt(k + 1, nseg)[0], apex), (1.0, 1.0, 2.0), hs, sr, (0.0, 1.0, 0.5), cen)
            tri((csh, cut_pt(k + 1, nseg)[0], cut_pt(k, nseg)[0]), (1.0, 1.0, 1.0), hs, sr, (0.5, 0.5, 0.5), cen)
    return m
'''
s = s[:i0] + NEW.rstrip("\n") + s[i1:]
io.open(P, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
print("✅ 網 ice_spikes2 を差し替えた")

# ---- 材
patch(R + r"\tools\vfx\x2_shaders.py", [
    # 杭: 出る時刻の幅を網に合わせる（0.34 + 割合 × 0.70）・面の色を濃く暗く・縁を太く・濃さを上げる
    ('''    " float fr = saturate((te - 0.34) / 0.56);"''', '''    " float fr = saturate((te - 0.34) / 0.70);"'''),
    ('''    " float edge = 1.0 - smoothstep(0.0, fwidth(de) * 1.5 + 0.03, de);"                                 # 稜線（面取りの照り）''',
     '''    " float edge = 1.0 - smoothstep(0.0, fwidth(de) * 2.0 + 0.055, de);"                                # 稜線（面取りの照り・第 2 ラウンド = 太く）'''),
    ('''" float3 body = team * lerp(0.26, 1.10, smoothstep(0.30, 1.05, ei)) * (0.55 + 0.80 * fh);"''', '''" float3 body = team * lerp(0.14, 0.90, smoothstep(0.30, 1.05, ei)) * (0.45 + 0.95 * fh);"'''),
    ('''" float al = max(lerp(0.72, 0.94, saturate(fres + core * 0.6 + root * 0.6)), edge * 0.97)''', '''" float al = max(lerp(0.80, 0.96, saturate(fres + core * 0.6 + root * 0.6)), edge * 0.97)'''),
    # 弾: 縁を明るく・中を透かす（にじみは残す）・床の光を濃い黄緑に
    ('''" float3 col = lime * lerp(1.05, 1.9, inner) + " + WHITE + " * (0.10 * fr + 0.70 * inner * inner);"''', '''" float3 col = lime * lerp(1.05, 1.5, inner) + " + WHITE + " * (0.30 * fr * fr + 0.25 * inner * inner);"'''),
    ('''" float al = lerp(0.14, 0.40, inner) + fr * lerp(0.90, 0.45, inner) + edge * lerp(0.30, 0.30, inner) + scan;"''', '''" float al = lerp(0.10, 0.22, inner) + fr * lerp(0.95, 0.60, inner) + edge * lerp(0.26, 0.26, inner) + scan;"'''),
    ('''" al = lerp(al, pow(saturate(hv), 1.8) * 0.55, flo); col = lerp(col, lime * 1.35, flo);"''', '''" al = lerp(al, pow(saturate(hv), 1.5) * 0.85, flo); col = lerp(col, lime * 0.95, flo);"'''),
    ('''"MistI": dict(code=sub(FB_DUST, DCOL=v3(0.78, 0.93, 1.0), DOP=0.42)''', '''"MistI": dict(code=sub(FB_DUST, DCOL=v3(0.86, 0.97, 1.0), DOP=0.26)'''),
])

# ---- Niagara: 終わりの灰色のもやをやめる（欠片ときらめきだけ）
patch(X + "XGearCCVfxBuild.cpp", [
    ('''{ Cry(TEXT("CrystalI@N"), 1, 8, 0.50f, 0.80f, 180.f, 560.f, 80.f, 0.20f, 0.42f, -1200.f, 0.5f), X1Puff(TEXT("MistI@N"), 1, 160.f, 240.f, 0.5f, 0.8f, 60.f, 30.f, 90.f, 30.f) });''',
     '''{ Cry(TEXT("CrystalI@N"), 1, 8, 0.50f, 0.80f, 180.f, 560.f, 80.f, 0.20f, 0.42f, -1200.f, 0.5f), X1Puff(TEXT("GlintI@N"), 4, 50.f, 90.f, 0.5f, 0.8f, 80.f, 40.f, 140.f, -120.f) });'''),
])

# ---- C++: 弾
patch(X + "XGearCCCombatView8.cpp", [
    # ロックの角の芯を明るく
    ('''FLinearColor(Lime.R, Lime.G, Lime.B, FMath::Min(1.f, Al * 2.5f)), Len, 0.f, 1.0f, 0.f);
	};
	auto LineH''', '''FLinearColor(Lime.R, Lime.G, Lime.B, FMath::Min(1.f, Al * 2.5f)), Len, 0.f, 1.7f, 0.f);
	};
	auto LineH'''),
    # 傘の軸を立てる（横顔 = 傘が上・口が下）
    ('''	const FQuat Q0 = FRotationMatrix::MakeFromZ(Dir).ToQuat();
	const float FloorZ = H.FloorZ;''',
     '''	// 🔴 第 2 ラウンド（批評 r1 = 真後ろから見て同心円の的に見えた）: 傘の軸を立てる = 進む向きへ 約 30° 傾いた上向き（横顔が見える = 傘が上・口が下・糸が下へ垂れて後ろへ流れる）
	const FVector Axis = (Up * 0.86f + Dir * 0.50f).GetSafeNormal();
	const FQuat Q0 = FRotationMatrix::MakeFromZ(Axis).ToQuat();
	const float FloorZ = H.FloorZ;'''),
    # 入れ子: 芯の白い塊をやめ、内の 1 枚だけ（軸に沿って少し上）
    ('''			X2Draw(XK(Obj, 2), TEXT("JellyCap"), TEXT("Jelly2_N"), FTransform(Q0 * FQuat(FVector::UpVector, -Spin * 1.7f + 0.6f), Pos + Dir * (Sz * HtK * 10.f), S3 * 0.64f), Lime, Open, 0.5f, 1.f, 0.f);
			X2Draw(XK(Obj, 3), TEXT("JellyCap"), TEXT("Jelly2_N"), FTransform(Q0 * FQuat(FVector::UpVector, Spin * 2.3f + 1.9f), Pos + Dir * (Sz * HtK * 18.f), S3 * 0.34f), Lime, Open, 1.f, 1.f, 0.f);''',
     '''			X2Draw(XK(Obj, 2), TEXT("JellyCap"), TEXT("Jelly2_N"), FTransform(Q0 * FQuat(FVector::UpVector, -Spin * 1.7f + 0.6f), Pos + Axis * (Sz * HtK * 12.f), S3 * 0.62f), Lime, Open, 0.6f, 0.85f, 0.f);'''),
    ('''FTransform(Q0, Pos - Dir * (Sz * 25.f), FVector(Sz * 1.6f)), Lime, 1.f, 2.f, 0.85f + 0.15f * C, 0.f);''', '''FTransform(Q0, Pos - Axis * (Sz * 20.f), FVector(Sz * 1.55f)), Lime, 1.f, 2.f, 0.85f + 0.15f * C, 0.f);'''),
    # 糸: 傘の縁から下へ垂れ、過ぎた道のぶん後ろへ流れる（遅れた拍でしなる）
    ('''				const float Back = Sz * (30.f + 46.f * float(s + 1));
				const float Fl = (1.f - 0.20f * float(s + 1)) * (1.15f - 0.55f * Cs);
				const float Sw = FMath::Sin(Tw * 5.f + float(k) * 1.7f + float(s) * 1.1f) * (8.f + 10.f * float(s)) * (0.5f + 0.8f * (1.f - Cs)) * Sz;
				const FVector B = Past(Back) + Rd * (RimR * Fl) + Tg * Sw;
				LineH(XK(Obj, 20 + k * 4 + s), A, B, 1.0f - 0.15f * float(s), (12.f - 2.2f * float(s)) * Sz, (s == 3) ? 1.f : 0.f);''',
     '''				const float Back = Sz * (22.f + 30.f * float(s + 1));
				const float Fl = (1.f - 0.17f * float(s + 1)) * (1.15f - 0.55f * Cs);
				const float Sw = FMath::Sin(Tw * 5.f + float(k) * 1.7f + float(s) * 1.1f) * (8.f + 10.f * float(s)) * (0.5f + 0.8f * (1.f - Cs)) * Sz;
				const float Drop = Sz * (34.f + 40.f * float(s)) * float(s + 1) * (0.75f + 0.45f * Cs);   // 傘の口から下へ垂れる長さ（縮む時に伸びる = 水を押し出す）
				const FVector B = Pos + (Past(Back) - Pos) + Rd * (RimR * Fl) - Axis * Drop + Tg * Sw;
				LineH(XK(Obj, 20 + k * 4 + s), A, B, 1.0f - 0.15f * float(s), (12.f - 2.2f * float(s)) * Sz, (s == 3) ? 1.f : 0.f);'''),
    # 当たり: 傘が開いて相手にかぶさる（軸は真上）・輪 2 重
    ('''			X2Draw(XK(Obj, 1), TEXT("JellyCap"), TEXT("Jelly2_N"), FTransform(Q0, P3 - Up * (120.f * XEo(Un)), FVector(S * 1.25f, S * 1.25f, S * 0.62f)), Lime, 1.f, 0.f, 1.f - Un, XEi(Un));
			X2Draw(XK(Obj, 3), TEXT("JellyCap"), TEXT("Jelly2_N"), FTransform(Q0, P3, FVector(SzH * 0.36f * (1.f + 2.2f * XEo(Un)))), Lime, 1.f, 1.f, 1.f - Un, Un);''',
     '''			X2Draw(XK(Obj, 1), TEXT("JellyCap"), TEXT("Jelly2_N"), FTransform(FQuat::Identity, P3 - Up * (150.f * XEo(Un)), FVector(S * 1.55f, S * 1.55f, S * 0.70f)), Lime, 1.f, 0.f, 1.f - Un * Un, XEi(Un));'''),
    ('''		for (int32 r = 0; r < (bNeg ? 0 : 3); ++r)
		{
			const float Xr = FMath::Clamp((HitAge - 0.16f * float(r)) / 0.85f, 0.f, 1.f);
			if (Xr <= 0.f || Xr >= 1.f) { continue; }
			X2Draw(XK(Obj, 14 + r), TEXT("RingMid"), TEXT("HoloFlat_N"), FTransform(FRotator::ZeroRotator, To + Up * (-60.f + 210.f * XEo(Xr)), FVector(2.2f - 0.5f * Xr)),''',
     '''		for (int32 r = 0; r < (bNeg ? 0 : 4); ++r)
		{
			// 輪 2 重 × 2 組（機体を下から上へ通る・組の中は 0.07 秒ずらす）
			const float Xr = FMath::Clamp((HitAge - 0.22f * float(r / 2) - 0.07f * float(r % 2)) / 0.80f, 0.f, 1.f);
			if (Xr <= 0.f || Xr >= 1.f) { continue; }
			X2Draw(XK(Obj, 14 + r), TEXT("RingThin"), TEXT("HoloFlat_N"), FTransform(FRotator::ZeroRotator, To + Up * (-70.f + 230.f * XEo(Xr)), FVector((2.1f + 0.35f * float(r % 2)) * (1.f - 0.18f * Xr))),'''),
])
print("ok")
