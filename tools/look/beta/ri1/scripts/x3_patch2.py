# -*- coding: utf-8 -*-
"""RI1 段 1: X3 の 2 回目の書き込み
  ① 氷の杭の面の縁の白い線（頂点の色 = 三角形の重心の座標・四角の対角線は出さない）+ 板と杭を明るく（最初の撮り a2 = 見本より暗く薄かった）
  ② 副と地の層の Niagara（もや・かけら・昇る粒・砕け・クラゲの欠片と当たり）= 技の抜けの回と同じ表（Gp_ の名前）+ 色の材 2 色（氷・黄緑）
  ③ リボンが組めるかの試し（雛形 LocationBasedRibbon + リボンの使い道の旗を立てた材 + 動く出し手）"""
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


# ---- 網: 杭の面に縁の印（頂点の色）----
patch(R + r"\tools\vfx\x2_meshes.py", [
    ('''       UV0 = (高さの割合 0 根元〜1 先, 杭ごとの乱数) / UV1 = 矢の x・y cm / UV2 = (矢の z cm, 突き出す時刻 秒) / UV3 = (中心からの割合 0〜1, 面ごとの乱数)
''',
     '''       UV0 = (高さの割合 0 根元〜1 先, 杭ごとの乱数) / UV1 = 矢の x・y cm / UV2 = (矢の z cm, 突き出す時刻 秒) / UV3 = (中心からの割合 0〜1, 面ごとの乱数)
       頂点の色 RGB = 三角形の重心の座標（頂点で 1・向かいの辺で 0）= 材が面の縁の白い線を描く。四角を割った対角線は、向かいの頂点の成分を 3 頂点とも 1 にして出さない
'''),
    ('''        def face(pts):
            A, B, C = pts[0][0], pts[1][0], pts[2][0]
            nrm = _n(_cross(_sub(B, A), _sub(C, A)))
            cen = ((A[0] + B[0] + C[0]) / 3 - u * 100.0, (A[1] + B[1] + C[1]) / 3 - v * 100.0)
            if nrm[0] * cen[0] + nrm[1] * cen[1] < 0:   # 外向きにそろえる
                nrm = (-nrm[0], -nrm[1], -nrm[2]); pts = [pts[0], pts[2], pts[1]]
            fr = rng.random()
            ids = [m.vert(p, nrm, (w[2] / hh, rs), (w[0], w[1]), (w[2], te), (frac, fr)) for (p, w) in pts]
            m.tri(ids[0], ids[1], ids[2])

        for k in range(n):
            b0, b1 = at(k, 0.0, br), at(k + 1, 0.0, br)
            s0, s1 = at(k, ysh, br * 0.80), at(k + 1, ysh, br * 0.80)
            face([b0, b1, s1]); face([b0, s1, s0]); face([s0, s1, apex])''',
     '''        def face(pts, hide=None):
            A, B, C = pts[0][0], pts[1][0], pts[2][0]
            nrm = _n(_cross(_sub(B, A), _sub(C, A)))
            cen = ((A[0] + B[0] + C[0]) / 3 - u * 100.0, (A[1] + B[1] + C[1]) / 3 - v * 100.0)
            if nrm[0] * cen[0] + nrm[1] * cen[1] < 0:   # 外向きにそろえる
                nrm = (-nrm[0], -nrm[1], -nrm[2]); pts = [pts[0], pts[2], pts[1]]
            fr = rng.random()
            hi = pts.index(hide) if hide is not None else -1   # 対角線の向かいの頂点
            ids = []
            for i, (p, w) in enumerate(pts):
                col = [1.0 if (j == i or j == hi) else 0.0 for j in range(3)] + [1.0]
                ids.append(m.vert(p, nrm, (w[2] / hh, rs), (w[0], w[1]), (w[2], te), (frac, fr), tuple(col)))
            m.tri(ids[0], ids[1], ids[2])

        for k in range(n):
            b0, b1 = at(k, 0.0, br), at(k + 1, 0.0, br)
            s0, s1 = at(k, ysh, br * 0.80), at(k + 1, ysh, br * 0.80)
            face([b0, b1, s1], hide=b1); face([b0, s1, s0], hide=s0); face([s0, s1, apex])'''),
])

# ---- 材の式 ----
patch(R + r"\tools\vfx\x2_shaders.py", [
    # 杭: 面の縁の白い線 + 明るく
    ('''    "float hf = UV.x; float rs = UV.y; float te = UV2.y; float fr = UV3.x; float fnd = UV3.y;"
    " float3 n = normalize(N); float ndv = abs(dot(n, normalize(V)));"
    " float fres = pow(1.0 - ndv, 2.2);"''',
     '''    "float hf = UV.x; float rs = UV.y; float te = UV2.y; float fr = UV3.x; float fnd = UV3.y;"
    " float3 n = normalize(N); float ndv = abs(dot(n, normalize(V)));"
    " float fres = pow(1.0 - ndv, 2.2);"
    " float eb = min(Vc.r, min(Vc.g, Vc.b)); float edge = 1.0 - smoothstep(0.0, fwidth(eb) * 1.5 + 0.010, eb);"'''),
    ('''    " float al = (0.80 + 0.14 * fres) * (1.0 - ek * ek * ek) * step(0.0, age);"
    " return float4(col * Col.rgb * SK, saturate(al) * Col.a * P2);"''',
     '''    " col = lerp(col, " + WHITE + " * 1.25, edge * 0.85);"
    " float al = max(0.84 + 0.12 * fres, edge * 0.96) * (1.0 - ek * ek * ek) * step(0.0, age);"
    " return float4(col * Col.rgb * SK, saturate(al) * Col.a * P2);"'''),
    ('''    "IceSpike": dict(code=sub(ICE_SPIKE, SK=1.15), inputs=["UV", "UV2", "UV3", "N", "V"],''',
     '''    "IceSpike": dict(code=sub(ICE_SPIKE, SK=1.75), inputs=["UV", "UV2", "UV3", "N", "V", "Vc"],'''),
    # 板: 明るく・白く（見本 = 明るい水色がかった白い板）
    ('''    " float va = lerp(0.20, 0.64, h); float dk = lerp(0.52, 1.18, hb);"''', '''    " float va = lerp(0.30, 0.72, h); float dk = lerp(0.52, 1.18, hb);"'''),
    ('''    " float3 col = lerp(" + ICE_D + " * dk, " + ICE_L + ", 0.25 + 0.75 * bright) * Col.rgb * CK;"''',
     '''    " float3 col = lerp(" + ICE_D + " * dk, " + ICE_L + ", 0.30 + 0.20 * hb + 0.50 * bright) * Col.rgb * CK;"'''),
    ('''    "IcePlate": dict(code=sub(ICE_PLATE, CK=1.05, WK=1.7, RK=2.4),''', '''    "IcePlate": dict(code=sub(ICE_PLATE, CK=1.45, WK=2.3, RK=2.6),'''),
    # 色の粒の材: 氷（I）・黄緑（L）+ リボンの試しの材
    ('''GAPC = {"H": (0.30, 1.0, 0.45), "P": (0.72, 0.52, 1.0), "B": (0.55, 0.85, 1.0), "R": (1.0, 0.52, 0.30)}''',
     '''GAPC = {"H": (0.30, 1.0, 0.45), "P": (0.72, 0.52, 1.0), "B": (0.55, 0.85, 1.0), "R": (1.0, 0.52, 0.30),
        "I": (0.80, 0.95, 1.0), "L": (0.60, 1.0, 0.18)}   # RI1 段 1（X3）: 氷の白い水色（スローフィールド）・黄緑（回復の弾 #B2FF48 = HP の緑 H と別）。前の 4 つ ='''),
    ('''MATS.update({
    "IcePlate":''',
     '''# ---- リボンが組めるかの試し（Niagara のリボンの描き手・UV = 帯の長さ 0〜1, 幅 0〜1）: 幅の真ん中が明るい黄緑の帯。材にリボンの使い道の旗が要る（usage = "ribbon"）
RIBBON3 = (
    "float w = 1.0 - abs(UV.y * 2.0 - 1.0);"
    " float tail = smoothstep(0.0, 0.25, UV.x) * (1.0 - smoothstep(0.75, 1.0, UV.x));"
    " return float4(float3(0.445, 1.0, 0.065) * (1.2 + 1.6 * w), saturate(w * 1.4) * (0.35 + 0.65 * tail));"
)
MATS.update({
    "Ribbon3": dict(code=RIBBON3, inputs=["UV"], team=False, usage="ribbon"),
    "IcePlate":'''),
])

# ---- content の工程 30: 頂点の色の入力・リボンの使い道の旗 ----
patch(R + r"\tools\ue\30_build_cc_vfx2.py", [
    ('''    if nm == "Op":
        # 技の抜けを埋める回''',
     '''    if nm == "Vc":
        # RI1 段 1（X3）: 頂点の色（4 つ組）。色の出力ピンは ""（"RGB" では黙って繋がらない = 21_build_cc_view_emissive.py の注）・A は "A"
        vc = ex(m, unreal.MaterialExpressionVertexColor, x - 220, y)
        ap = ex(m, unreal.MaterialExpressionAppendVector, x, y)
        link(vc, "", ap, "A", name); link(vc, "A", ap, "B", name)
        return ap
    if nm == "Op":
        # 技の抜けを埋める回'''),
    ('''    if d.get("usage") == "particle":
        for use in (unreal.MaterialUsage.MATUSAGE_NIAGARA_SPRITES, unreal.MaterialUsage.MATUSAGE_NIAGARA_MESH_PARTICLES):
            mel.set_material_usage(m, use)''',
     '''    if d.get("usage") == "particle":
        for use in (unreal.MaterialUsage.MATUSAGE_NIAGARA_SPRITES, unreal.MaterialUsage.MATUSAGE_NIAGARA_MESH_PARTICLES):
            mel.set_material_usage(m, use)
    if d.get("usage") == "ribbon":   # RI1 段 1: Niagara のリボンの描き手（旗が無いと既定の材に落ちる = 前の回は「1 本も描かれなかった」）
        mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_NIAGARA_RIBBONS)'''),
])

# ---- Niagara の表（技の抜けの回と同じ決まり = Gp_ の名前・@N = 中立の色の材）----
patch(X + "XGearCCVfxBuild.cpp", [
    ('''		Add(TEXT("Gp_LandMote"),   { X1Puff(TEXT("Glint"), 2, 12.f, 20.f, 0.6f, 0.9f, 150.f, 10.f, 40.f, 90.f) });
''',
     '''		Add(TEXT("Gp_LandMote"),   { X1Puff(TEXT("Glint"), 2, 12.f, 20.f, 0.6f, 0.9f, 150.f, 10.f, 40.f, 90.f) });
		// 🔴 RI1 段 1（X3・docs/96 §6.5・§6.6・設計 tools/look/beta/ri1/DESIGN_ri1.md §8.4・§8.5）: スローフィールドと回復の弾の副と地の層。色 = 氷（I）・黄緑（L）= 中立の色の材（縁の線だけがチームの色 = 材 IcePlate の側）
		Add(TEXT("Gp_X3Frost"),    { X1Puff(TEXT("FbDust@N"), 2, 110.f, 190.f, 0.45f, 0.70f, 90.f, 30.f, 90.f, 40.f), X1Puff(TEXT("GlintI@N"), 2, 10.f, 18.f, 0.35f, 0.55f, 80.f, 30.f, 80.f, 60.f, 0.03f) });   // 広がる先の白いもや
		Add(TEXT("Gp_X3Chip"),     { Cry(TEXT("CrystalI@N"), 0, 4, 0.30f, 0.45f, 140.f, 360.f, 70.f, 0.05f, 0.12f, -1500.f, 0.4f), X1Puff(TEXT("GlintI@N"), 2, 8.f, 14.f, 0.25f, 0.40f, 30.f, 40.f, 120.f, -200.f) });   // 杭の根元から飛ぶ小さなかけら
		Add(TEXT("Gp_X3Mote"),     { X1Puff(TEXT("GlintI@N"), 2, 8.f, 15.f, 1.0f, 1.5f, 90.f, 20.f, 50.f, 70.f) });   // 場が続く間に昇る光の粒
		Add(TEXT("Gp_X3Shatter"),  { Cry(TEXT("CrystalI@N"), 1, 5, 0.40f, 0.70f, 180.f, 560.f, 80.f, 0.10f, 0.22f, -1200.f, 0.5f), X1Puff(TEXT("FbDust@N"), 1, 120.f, 200.f, 0.5f, 0.8f, 60.f, 30.f, 90.f, 30.f) });   // 終わり: 板と杭が砕けて持ち上がる
		Add(TEXT("Gp_X3JellyShard"), { Cry(TEXT("CrystalL@N"), 0, 2, 0.40f, 0.60f, 20.f, 90.f, 180.f, 0.035f, 0.075f, -160.f, 1.5f), X1Puff(TEXT("GlintL@N"), 1, 7.f, 12.f, 0.40f, 0.60f, 10.f, 10.f, 30.f, -30.f) });   // 傘の縁からちぎれて後ろへ流れる薄い欠片
		Add(TEXT("Gp_X3JellyHit"), { Cry(TEXT("CrystalL@N"), 0, 10, 0.40f, 0.70f, 150.f, 520.f, 180.f, 0.05f, 0.12f, -900.f, 0.8f), X1Puff(TEXT("GlintL@N"), 8, 12.f, 24.f, 0.5f, 0.9f, 60.f, 40.f, 140.f, -220.f, 0.03f) });   // 当たる: 傘がほどけて、光のかけらが味方へ降る
		Add(TEXT("Gp_X3Ribbon"),   { Ribbon3Probe() });   // リボンが組めるかの試し（動く出し手に付ける・材 Ribbon3 = リボンの使い道の旗つき）
'''),
    ('''	[[maybe_unused]] FEm Ribbon(float WidthCm, float Life)''',
     '''	// 🔴 RI1 段 1: リボンが組めるかの試し（前の回 p200 = 「1 本も描かれなかった」・その時は材にリボンの使い道の旗が無く、出し手も動かしていなかった）
	FEm Ribbon3Probe()
	{
		FEm E; E.Template = TEXT("LocationBasedRibbon"); E.Mat = TEXT("Ribbon3@N");
		E.Ov = { OF(TEXT("InitializeParticle.Ribbon Width"), 16.f), OF(TEXT("InitializeParticle.Lifetime"), 0.6f), OF(TEXT("EmitterState.Loop Duration"), 8.f) };
		return E;
	}
	[[maybe_unused]] FEm Ribbon(float WidthCm, float Life)'''),
])
print("ok")
