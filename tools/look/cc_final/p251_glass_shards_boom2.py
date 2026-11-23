# -*- coding: utf-8 -*-
"""p251 — C（VFX）の続き（Ric 2026-11-23・docs/78 §5q-3）:
   1. 「破片は薄くして透明感を出したほうが良い」→ 破片 = 薄い結晶のかけら（新しいメッシュ SM_CC_VfxShard2 = 厚さ 5 cm の剥片・12 面）+ 半透明の材 M_CC_Vfx_ShardGlass_<A|F>
      （面の中 = 透けたチームの色 / 縁 = 濃い色の線 / 光る面 = 白いきらめき）。白い盤面の前 = 濃い色の縁と透けた色の体で沈まない・暗い所 = 体が光る。
      当てる所 = 既定の版（xgear.CCFxP1 7）の残骸 7 個・撃破と当たりの粒（Kill2・Hit2_*）と、素材つきの版（23）の欠片 4 個・Kill3・Hit3_*。
      口 = xgear.CCFxShard 1（既定）/ 0 = 前の六角柱の不透明の破片。前の資産（SM_CC_VfxShard・ShardMesh の材・NS_CC_Kill2 など）は消さない = 0 で前と同じ物を読む。
   2. 「爆発は白い盤面で白い芯が沈む」→ 素材つきの版（16 の位）の爆発の絵を作り変える = 火と煙の塊（白い芯）→ 結晶が砕ける衝撃の輪
      （切り子の多角形の輪が広がる・内側は濃いチームの色の切り子の面が割れて消える・輪の外の縁だけ細く白い）= 白い盤面でも濃い色で読める。
      新しい絵 T_CC_VfxBoom2 + 材 Boom2（同じ名前で作り直して保存すると落ちる = 新しい名前）。前の絵 T_CC_VfxBoom は消さない（使わない）。
   content の工程 22 = v27。
   py -3 -X utf8 tools/look/cc_final/p251_glass_shards_boom2.py"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def edit(path, pairs):
    raw = open(path, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in pairs:
        if s.count(a) != 1:
            raise SystemExit("anchor %d in %s: %s" % (s.count(a), os.path.basename(path), a[:90]))
        s = s.replace(a, b)
    open(path, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))


# ---------------------------------------------------------------- content 22（材）
SHARD_GLASS = '''
SHARD_GLASS_HLSL = (
    # p251（Ric 2026-11-23「破片は薄くして透明感」）: N = 法線（世界）・V = カメラへの向き・UV.x = 剥片の縁 0 → 中 1・Team。
    #   面の中 = 透けたチームの色（不透明度 0.30）/ 縁 = 濃い色の線（0.85）= 白い盤面の前で沈まない / 斜めの面 = 色が濃く光る / 光る向きの面 = 白いきらめき
    "float3 t3 = Team * Team * Team; float3 sat = t3 / max(max(t3.r, t3.g), max(t3.b, 0.001));"
    " float3 n = normalize(N); float ndv = abs(dot(n, normalize(V))); float fres = pow(1.0 - ndv, 2.2);"
    " float edge = 1.0 - smoothstep(0.0, 0.24, UV.x);"
    " float3 L = normalize(float3(-0.55, 0.60, 0.40)); float g = pow(abs(dot(n, L)), 14.0);"
    " float3 deep = sat * 0.55 + float3(0.06, 0.01, 0.16);"
    " float3 body = sat * 2.2;"
    " float3 col = lerp(body, deep, edge * 0.85) + sat * (3.0 * fres) + float3(1.0, 1.0, 1.0) * (6.0 * g);"
    " float a = saturate(0.30 + 0.55 * edge + 0.40 * fres + g);"
    " return float4(col, a);")


def make_mat_shard_glass(team, mpc):
    """p251: 薄い結晶のかけら（半透明・光を受けない・両面）= メッシュの粒と残骸の部品の両方で使う"""
    name = f"M_CC_Vfx_ShardGlass_{team}"
    path = f"{DIR}/{name}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = at.create_asset(name, DIR, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    nw = ex(m, unreal.MaterialExpressionVertexNormalWS, -1300, 0)
    cv = ex(m, unreal.MaterialExpressionCameraVectorWS, -1300, 120)
    tc = ex(m, unreal.MaterialExpressionTextureCoordinate, -1300, 240)
    tm = team_node(m, team, mpc, -1500, 400)
    cu = custom(m, SHARD_GLASS_HLSL, unreal.CustomMaterialOutputType.CMOT_FLOAT4, ["N", "V", "UV", "Team"], -900, 100, "CCVfxShardGlass")
    link(nw, "", cu, "N", name)
    link(cv, "", cu, "V", name)
    link(tc, "", cu, "UV", name)
    link(tm, "", cu, "Team", name)
    rgb = ex(m, unreal.MaterialExpressionComponentMask, -600, 40)
    rgb.set_editor_property("r", True); rgb.set_editor_property("g", True); rgb.set_editor_property("b", True); rgb.set_editor_property("a", False)
    link(cu, "", rgb, "", name)
    al = ex(m, unreal.MaterialExpressionComponentMask, -600, 220)
    al.set_editor_property("r", False); al.set_editor_property("g", False); al.set_editor_property("b", False); al.set_editor_property("a", True)
    link(cu, "", al, "", name)
    if not mel.connect_material_property(expk(m, rgb), "", unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError(f"🔴 {name}: 発光の出力がつながらない")
    if not mel.connect_material_property(al, "", unreal.MaterialProperty.MP_OPACITY):
        raise RuntimeError(f"🔴 {name}: 不透明度の出力がつながらない")
    mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_NIAGARA_MESH_PARTICLES)
    mel.recompile_material(m)
    eal.save_asset(path)
    return path


def make_mat_ghost(team, mpc):'''

edit(os.path.join(REPO, "tools", "ue", "22_build_cc_vfx.py"), [
    ('VER = "v26"   # v26 = ', 'VER = "v27"   # v27 = p251（薄い半透明の破片 ShardGlass + SM_CC_VfxShard2・爆発の絵 Boom2 = 衝撃の輪）/ v26 = '),
    ("\n\ndef make_mat_ghost(team, mpc):", "\n" + SHARD_GLASS),
    ('P2_GB = {"Boom": 3.0, "TracerS2": 2.4}\nP2_GC = {"Boom": 11.0, "TracerS2": 6.5}\nP2_TEX = {"Boom": "T_CC_VfxBoom", "TracerS2": "T_CC_VfxTail"}\n',
     '# p251: Boom2 = 衝撃の輪の絵（R = 輪の外の縁の細い白・G = 切り子の面と輪の体・B = 割れ目の線・A = 不透明度）。式は Boom と同じ・濃い色を強く・白を弱く\n'
     'P2_HLSL["Boom2"] = P2_HLSL["Boom"].replace("sat * 0.22 + float3(0.02, 0.005, 0.05)", "sat * 0.34 + float3(0.03, 0.005, 0.08)")\n'
     'P2_GB = {"Boom": 3.0, "TracerS2": 2.4, "Boom2": 2.6}\nP2_GC = {"Boom": 11.0, "TracerS2": 6.5, "Boom2": 8.0}\nP2_TEX = {"Boom": "T_CC_VfxBoom", "TracerS2": "T_CC_VfxTail", "Boom2": "T_CC_VfxBoom2"}\n'),
    ('    if shape == "Boom":\n        names += ["Rt", "Pp"]\n', '    if shape in ("Boom", "Boom2"):\n        names += ["Rt", "Pp"]\n'),
    ('    if shape == "Boom":\n        link(ex(m, unreal.MaterialExpressionParticleRelativeTime', '    if shape in ("Boom", "Boom2"):\n        link(ex(m, unreal.MaterialExpressionParticleRelativeTime'),
    ('    mats += [make_mat_p2(shape, team, mpc) for shape in ("Boom", "TracerS2") for team in ("A", "F")]   # p237\n',
     '    mats += [make_mat_p2(shape, team, mpc) for shape in ("Boom", "TracerS2", "Boom2") for team in ("A", "F")]   # p237・p251\n'
     '    mats += [make_mat_shard_glass(team, mpc) for team in ("A", "F")]   # p251\n'),
])

# ---------------------------------------------------------------- 組む道具（C++）
MESH2 = r'''
// p251（Ric 2026-11-23「破片は薄くして透明感」）: 薄い結晶のかけら = 剥片（長さ 100・幅 23・厚さ 5 cm・縁は厚さ 0 の刃・表と裏に稜が 1 つずつ = 12 面）。
//   UV.x = 縁 0 → 稜 1（材が縁の線を引く）・UV.y = 長さの向き。新しい名前の資産（前の SM_CC_VfxShard は消さない = xgear.CCFxShard 0 で読む）
static bool XGearBuildShardMesh2(FString& Line)
{
	const FString Name = TEXT("SM_CC_VfxShard2");
	if (UStaticMesh* Old = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/XGear/VFX/SM_CC_VfxShard2.SM_CC_VfxShard2"), nullptr, LOAD_NoWarn | LOAD_Quiet))
	{
		if (Old->GetNumTriangles(0) == 12)
		{
			const FBoxSphereBounds Bo = Old->GetBounds();
			Line = FString::Printf(TEXT("✅ SM_CC_VfxShard2: 面 12・外形 %.0f × %.0f × %.0f cm（在る物を使った = 建て直さない）"), Bo.BoxExtent.X * 2.f, Bo.BoxExtent.Y * 2.f, Bo.BoxExtent.Z * 2.f);
			return true;
		}
		Line = TEXT("🔴 SM_CC_VfxShard2: 在る物の面の数が 12 でない（古い物を消してから作り直す）");
		return false;
	}
	UPackage* Pkg = CreatePackage(*(FString(TEXT("/Game/XGear/VFX/")) + Name));
	UStaticMesh* SM = NewObject<UStaticMesh>(Pkg, *Name, RF_Public | RF_Standalone | RF_Transactional);
	FMeshDescription MD;
	FStaticMeshAttributes At(MD);
	At.Register();
	// 0〜5 = 縁（X = 幅・Z = 長さ・Y = 0）: 先 → 右肩 → 右腰 → 折れた根 → 左腰 → 左肩 / 6 = 表の稜 / 7 = 裏の稜
	const FVector3f P[8] = { FVector3f(1.f, 0.f, 54.f), FVector3f(12.f, 0.f, 18.f), FVector3f(9.f, 0.f, -30.f), FVector3f(-2.f, 0.f, -46.f), FVector3f(-11.f, 0.f, -22.f), FVector3f(-8.f, 0.f, 24.f),
	                         FVector3f(1.5f, 2.6f, 4.f), FVector3f(-1.f, -2.4f, -2.f) };
	TVertexAttributesRef<FVector3f> Pos = At.GetVertexPositions();
	TVertexInstanceAttributesRef<FVector3f> Nr = At.GetVertexInstanceNormals();
	TVertexInstanceAttributesRef<FVector2f> Uv = At.GetVertexInstanceUVs();
	const FPolygonGroupID PG = MD.CreatePolygonGroup();
	At.GetPolygonGroupMaterialSlotNames()[PG] = TEXT("Shard");
	int32 NTri = 0;
	auto Tri = [&](int32 a, int32 b, int32 c, const FVector3f& Out)
	{
		FVector3f N = FVector3f::CrossProduct(P[b] - P[a], P[c] - P[a]).GetSafeNormal();
		int32 Idx[3] = { a, b, c };
		if (FVector3f::DotProduct(N, Out) < 0.f) { N = -N; }
		else { Idx[1] = c; Idx[2] = b; }   // 表 = 時計回り（UE）
		TArray<FVertexInstanceID> Ids;
		for (int32 k = 0; k < 3; ++k)
		{
			const FVertexID V = MD.CreateVertex();
			Pos[V] = P[Idx[k]];
			const FVertexInstanceID I = MD.CreateVertexInstance(V);
			Nr[I] = N;
			Uv.Set(I, 0, FVector2f(Idx[k] >= 6 ? 1.f : 0.f, (P[Idx[k]].Z + 46.f) / 100.f));
			Ids.Add(I);
		}
		MD.CreatePolygon(PG, Ids);
		++NTri;
	};
	for (int32 k = 0; k < 6; ++k)
	{
		Tri(6, k, (k + 1) % 6, FVector3f(0.f, 1.f, 0.f));    // 表
		Tri(7, (k + 1) % 6, k, FVector3f(0.f, -1.f, 0.f));   // 裏
	}
	SM->GetStaticMaterials().Add(FStaticMaterial(UMaterial::GetDefaultMaterial(MD_Surface), TEXT("Shard")));
	UStaticMesh::FBuildMeshDescriptionsParams Par;
	Par.bBuildSimpleCollision = false;
	Par.bFastBuild = false;
	TArray<const FMeshDescription*> Arr;
	Arr.Add(&MD);
	const bool bOk = SM->BuildFromMeshDescriptions(Arr, Par);
	SM->bGenerateMeshDistanceField = false;
	FAssetRegistryModule::AssetCreated(SM);
	Pkg->MarkPackageDirty();
	const FBoxSphereBounds B = SM->GetBounds();
	Line = FString::Printf(TEXT("%s SM_CC_VfxShard2: 面 %d・外形 %.0f × %.0f × %.0f cm（薄い剥片）"), bOk ? TEXT("✅") : TEXT("🔴"), NTri, B.BoxExtent.X * 2.f, B.BoxExtent.Y * 2.f, B.BoxExtent.Z * 2.f);
	return bOk && NTri == 12;
}

// ════ p236（docs/93 P1 の素材 3 つ・Ric 2026-11-23 = UE の中で作る・外の素材は使わない）════
'''

BOOM2 = r'''
	// ②' p251: 衝撃の輪の絵（8 × 8・1 コマ 128 px）= 結晶が砕ける: 切り子の多角形の輪が広がる・内側の切り子の面（濃い色）が割れ目の線を残して消える・輪の外の縁だけ細く白い。
	//    R = 輪の外の縁（白）・G = 輪と切り子の面の体・B = 割れ目の線・A = 不透明度。火と煙の塊（白い芯）は白い盤面で沈んだ = 濃い色の面と線で読ませる
	bool XgBuildBoom2(FString& Line)
	{
		const int32 N = 8, Cell = 128, W = N * Cell;
		const float Nf = 11.f, TwoPi = 6.2831853f;
		TArray<FColor> Px;
		Px.SetNumUninitialized(W * W);
		double SumA = 0.0;
		int32 NEdge = 0;
		for (int32 Fi = 0; Fi < N * N; ++Fi)
		{
			const float F = float(Fi) / float(N * N - 1);
			const float R = FMath::Lerp(0.10f, 0.74f, 1.f - FMath::Pow(1.f - F, 2.4f));
			const float Fo = 1.f - XgSs(0.58f, 1.f, F);
			const int32 Ox = (Fi % N) * Cell, Oy = (Fi / N) * Cell;
			for (int32 Y = 0; Y < Cell; ++Y)
			{
				for (int32 X = 0; X < Cell; ++X)
				{
					const float U = (float(X) + 0.5f) / float(Cell) * 2.f - 1.f, V = (float(Y) + 0.5f) / float(Cell) * 2.f - 1.f;
					const float Rr = FMath::Sqrt(U * U + V * V);
					const float Af = (FMath::Atan2(V, U) / TwoPi + 0.5f) * Nf;
					const float Kf = FMath::Min(FMath::FloorToFloat(Af), Nf - 1.f);
					const float Fk = Af - Kf;
					const float H1 = XgH2(Kf * 3.17f + 1.3f, 7.7f), H2v = XgH2(Kf * 5.91f + 4.1f, 2.9f);
					const float Poly = Rr * FMath::Cos((Fk - 0.5f) * TwoPi / Nf) / FMath::Cos(PI / Nf);   // 多角形の半径（辺がまっすぐ）
					const float Rk = R * (0.80f + 0.30f * H1);                                             // 面ごとに輪の半径が違う = 欠けた輪
					const float Wd = FMath::Lerp(0.085f, 0.024f, F) * (0.7f + 0.6f * H2v);
					const float Ring = 1.f - XgSs(Wd * 0.5f, Wd, FMath::Abs(Poly - Rk));
					const float Lead = 1.f - XgSs(0.f, Wd * 0.40f, FMath::Abs(Poly - (Rk + Wd * 0.55f)));
					const float In = 1.f - XgSs(Rk - Wd, Rk, Poly);                                        // 輪の内側
					const float Hollow = FMath::Lerp(1.f, XgSs(0.25f, 0.95f, Poly / FMath::Max(Rk, 0.01f)), XgSs(0.05f, 0.5f, F));   // 進むほど真ん中が抜ける
					const float Body = In * FMath::Pow(1.f - F, 1.7f) * (0.30f + 0.70f * H2v) * Hollow;
					const float ArcLen = FMath::Min(Fk, 1.f - Fk) * Rr * (TwoPi / Nf);                   // 面の境までの長さ（絵の単位）
					const float Crack = (1.f - XgSs(0.f, 0.030f, ArcLen)) * In * FMath::Pow(1.f - F, 1.1f) * XgSs(0.04f, 0.14f, Rr);
					const float Frame = 1.f - XgSs(0.80f, 0.98f, FMath::Max(FMath::Abs(U), FMath::Abs(V)));   // コマの縁は必ず 0
					const float A = FMath::Max(FMath::Max(Ring * 0.92f, Body * 0.85f), FMath::Max(Crack * 0.9f, Lead)) * Fo * Frame;
					FColor& P = Px[(Oy + Y) * W + (Ox + X)];
					P.R = uint8(FMath::Clamp(Lead * (1.f - F * 0.5f) * Fo * Frame, 0.f, 1.f) * 255.f);
					P.G = uint8(FMath::Clamp((Body + 0.55f * Ring) * Frame, 0.f, 1.f) * 255.f);
					P.B = uint8(FMath::Clamp(FMath::Max(Crack, Ring * 0.5f) * Fo * Frame, 0.f, 1.f) * 255.f);
					P.A = uint8(FMath::Clamp(A, 0.f, 1.f) * 255.f);
					SumA += A;
					if ((X == 0 || Y == 0 || X == Cell - 1 || Y == Cell - 1) && P.A > 2) { ++NEdge; }
				}
			}
		}
		UTexture2D* T = XgMakeTex(TEXT("T_CC_VfxBoom2"), W, W, Px);
		const float Mean = float(SumA / double(W * W));
		const bool bOk = T != nullptr && Mean > 0.01f && Mean < 0.5f && NEdge == 0;
		Line = FString::Printf(TEXT("%s T_CC_VfxBoom2: %d × %d（8 × 8 コマ・衝撃の輪）・不透明度の平均 %.3f（0.01〜0.5 の内か）・コマの縁に残った画素 %d（0 が要る）"), bOk ? TEXT("✅") : TEXT("🔴"), W, W, Mean, NEdge);
		return bOk;
	}

	// ② 爆発のコマ送りの絵（8 × 8・1 コマ 128 px）'''

edit(os.path.join(X, "XGearCCVfxBuild.cpp"), [
    ("\tstruct FEm { FString Template, Mat; TArray<FOv> Ov; float PivotV = -1.f; };",
     "\tstruct FEm { FString Template, Mat; TArray<FOv> Ov; float PivotV = -1.f; FString Mesh; };   // Mesh = メッシュの粒の形（空 = SM_CC_VfxShard）"),
    ("\tFEm BoomT(float Size, float Life) { FEm E = Flash(Size, Life); E.Mat = TEXT(\"Boom\"); return E; }",
     "\tFEm BoomT(float Size, float Life) { FEm E = Flash(Size, Life); E.Mat = TEXT(\"Boom2\"); return E; }   // p251: 火と煙の塊（Boom）→ 衝撃の輪（Boom2）"),
    ("\t\tAdd(TEXT(\"Cast\"), { Flash(280.f, 0.14f), Sparks(10, 0.15f, 0.30f, 500.f, 1300.f, 170.f, 6.f, 26.f, 10.f, 50.f, 0.f) });\n\t\treturn T;\n",
     "\t\tAdd(TEXT(\"Cast\"), { Flash(280.f, 0.14f), Sparks(10, 0.15f, 0.30f, 500.f, 1300.f, 170.f, 6.f, 26.f, 10.f, 50.f, 0.f) });\n"
     "\t\t// ---- p251（Ric 2026-11-23「破片は薄くして透明感」）: メッシュの欠片を薄い半透明の剥片へ ----\n"
     "\t\t//   既定の版の撃破と当たり（Kill2・Hit2_*）= 写し Kill2g・Hit2g_*（xgear.CCFxShard 1 で読む・前の物は消さない）/ 素材つきの版（Kill3・Hit3_*）= その場で替える（候補の版）\n"
     "\t\t{\n"
     "\t\t\tauto Glass = [](FSysDef& D) { for (FEm& E : D.Ems) { if (E.Mat == TEXT(\"ShardMesh\")) { E.Mat = TEXT(\"ShardGlass\"); E.Mesh = TEXT(\"SM_CC_VfxShard2\"); } } };\n"
     "\t\t\tTArray<FSysDef> More;\n"
     "\t\t\tfor (FSysDef& D : T)\n"
     "\t\t\t{\n"
     "\t\t\t\tif (D.Name == TEXT(\"Kill3\") || D.Name.StartsWith(TEXT(\"Hit3_\"))) { Glass(D); }\n"
     "\t\t\t\telse if (D.Name == TEXT(\"Kill2\") || D.Name.StartsWith(TEXT(\"Hit2_\")))\n"
     "\t\t\t\t{\n"
     "\t\t\t\t\tFSysDef G = D;\n"
     "\t\t\t\t\tG.Name = D.Name.Replace(TEXT(\"Kill2\"), TEXT(\"Kill2g\")).Replace(TEXT(\"Hit2_\"), TEXT(\"Hit2g_\"));\n"
     "\t\t\t\t\tGlass(G);\n"
     "\t\t\t\t\tMore.Add(MoveTemp(G));\n"
     "\t\t\t\t}\n"
     "\t\t\t}\n"
     "\t\t\tT.Append(MoveTemp(More));\n"
     "\t\t}\n"
     "\t\treturn T;\n"),
    ("\t\t\t\t\tUStaticMesh* Sm = LoadObject<UStaticMesh>(nullptr, TEXT(\"/Game/XGear/VFX/SM_CC_VfxShard.SM_CC_VfxShard\"));\n"
     "\t\t\t\t\tif (!Sm) { Line = FString::Printf(TEXT(\"🔴 %s: 欠片のメッシュ SM_CC_VfxShard が無い\"), *Name); return false; }\n",
     "\t\t\t\t\tconst FString MeshName = E.Mesh.IsEmpty() ? FString(TEXT(\"SM_CC_VfxShard\")) : E.Mesh;   // p251\n"
     "\t\t\t\t\tUStaticMesh* Sm = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT(\"/Game/XGear/VFX/%s.%s\"), *MeshName, *MeshName));\n"
     "\t\t\t\t\tif (!Sm) { Line = FString::Printf(TEXT(\"🔴 %s: 欠片のメッシュ %s が無い\"), *Name, *MeshName); return false; }\n"),
    ("\n// ════ p236（docs/93 P1 の素材 3 つ・Ric 2026-11-23 = UE の中で作る・外の素材は使わない）════\n", MESH2),
    ("\n\t// ② 爆発のコマ送りの絵（8 × 8・1 コマ 128 px）", BOOM2),
    ("\tconst bool b1 = XgBuildBoom(L1);\n\tconst bool b2 = XgBuildTail(L2);\n\tRep += L1 + TEXT(\"\\n\") + L2 + TEXT(\"\\n\");\n",
     "\tconst bool b1 = XgBuildBoom(L1);\n\tconst bool b2 = XgBuildTail(L2);\n\tRep += L1 + TEXT(\"\\n\") + L2 + TEXT(\"\\n\");\n"
     "\t{\n\t\tFString L3;\n\t\tif (!XgBuildBoom2(L3)) { ++Ng; }   // p251\n\t\tRep += L3 + TEXT(\"\\n\");\n\t}\n"),
    ("\t\tconst bool bOk = XGearBuildShardMesh(Line);\n\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-VFXB] %s\"), *Line);\n\t\tRep += Line + TEXT(\"\\n\");\n\t\tif (!bOk) { ++NNg; }\n\t}\n",
     "\t\tconst bool bOk = XGearBuildShardMesh(Line);\n\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-VFXB] %s\"), *Line);\n\t\tRep += Line + TEXT(\"\\n\");\n\t\tif (!bOk) { ++NNg; }\n\t}\n"
     "\t{\n\t\tFString Line;   // p251: 薄い剥片\n\t\tconst bool bOk = XGearBuildShardMesh2(Line);\n\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-VFXB] %s\"), *Line);\n\t\tRep += Line + TEXT(\"\\n\");\n\t\tif (!bOk) { ++NNg; }\n\t}\n"),
])

# ---------------------------------------------------------------- 実行時
edit(os.path.join(X, "XGearCCCfg.h"), [
    ("\tint32 FxP1();", "\tint32 FxShard();                    // p251: 破片の形（xgear.CCFxShard・1 = 既定 = 薄い半透明の剥片 / 0 = 前の六角柱の不透明の破片）\n\tint32 FxP1();"),
])
edit(os.path.join(X, "XGearCCCfg.cpp"), [
    ("int32 FxP1() { return GXGearCCFxP1; }",
     "static int32 GXGearCCFxShard = 1;\n"
     "static FAutoConsoleVariableRef CVarXGearCCFxShard(TEXT(\"xgear.CCFxShard\"), GXGearCCFxShard,\n"
     "\tTEXT(\"CC p251（Ric 2026-11-23「破片は薄くして透明感」）: 破片の形。1 = 既定 = 薄い半透明の剥片（SM_CC_VfxShard2 + ShardGlass）/ 0 = 前 = 六角柱の不透明の破片\"));\n"
     "int32 FxShard() { return GXGearCCFxShard; }\n"
     "int32 FxP1() { return GXGearCCFxP1; }"),
])
edit(os.path.join(X, "XGearCCVfx.cpp"), [
    ("\tconst TCHAR* HitKey = ((XGearCCCfg::FxP1() & 18) == 18) ? TEXT(\"Hit3\") : (XGearCCCfg::FxP1() & 2) ? TEXT(\"Hit2\") : TEXT(\"Hit\");",
     "\tconst TCHAR* HitKey = ((XGearCCCfg::FxP1() & 18) == 18) ? TEXT(\"Hit3\") : (XGearCCCfg::FxP1() & 2) ? (XGearCCCfg::FxShard() != 0 ? TEXT(\"Hit2g\") : TEXT(\"Hit2\")) : TEXT(\"Hit\");   // p251: 薄い剥片の写し"),
    ("UNiagaraSystem* S = Load(GameP(((XGearCCCfg::FxP1() & 17) == 17) ? TEXT(\"Kill3\") : (XGearCCCfg::FxP1() & 1) ? TEXT(\"Kill2\") : TEXT(\"Kill\"), VictimTeam, LocalTeam),",
     "UNiagaraSystem* S = Load(GameP(((XGearCCCfg::FxP1() & 17) == 17) ? TEXT(\"Kill3\") : (XGearCCCfg::FxP1() & 1) ? (XGearCCCfg::FxShard() != 0 ? TEXT(\"Kill2g\") : TEXT(\"Kill2\")) : TEXT(\"Kill\"), VictimTeam, LocalTeam),"),
    ("\t                                TEXT(\"Kill\"), TEXT(\"Kill2\"), TEXT(\"Field_Canopy\"), TEXT(\"Cast\"),\n",
     "\t                                TEXT(\"Kill\"), TEXT(\"Field_Canopy\"), TEXT(\"Cast\"),\n"),
    ("\t                                TEXT(\"Hit2_Pulse\"), TEXT(\"Hit2_Heavy\"), TEXT(\"Hit2_Needle\"), TEXT(\"Hit2_Dart\"), TEXT(\"Hit2_Arc\") };   // p248: 素材つきの版（Kill3・Hit3・Tracer3）は PreloadP3 へ\n"
     "\tfor (const TCHAR* Nm : Team2) { for (int32 t = 0; t < 2; ++t) { if (Load(GameP(Nm, t, 0), TEXT(\"\"))) { ++N; } } }\n",
     "\t                                };   // p248: 素材つきの版（Kill3・Hit3・Tracer3）は PreloadP3 へ / p251: 撃破と当たり（Kill2・Hit2_*）= 破片の形で読む物が違う（下）\n"
     "\tfor (const TCHAR* Nm : Team2) { for (int32 t = 0; t < 2; ++t) { if (Load(GameP(Nm, t, 0), TEXT(\"\"))) { ++N; } } }\n"
     "\t{\n"
     "\t\t// p251: 使う方だけ読む（薄い剥片の写し = Kill2g・Hit2g_* / 前 = Kill2・Hit2_*）。部屋で口を切り替えた時は、最初に使う瞬間に読む\n"
     "\t\tconst bool bG = XGearCCCfg::FxShard() != 0;\n"
     "\t\tstatic const TCHAR* Wk[] = { TEXT(\"Pulse\"), TEXT(\"Heavy\"), TEXT(\"Needle\"), TEXT(\"Dart\"), TEXT(\"Arc\") };\n"
     "\t\tfor (int32 t = 0; t < 2; ++t)\n"
     "\t\t{\n"
     "\t\t\tif (Load(GameP(bG ? TEXT(\"Kill2g\") : TEXT(\"Kill2\"), t, 0), TEXT(\"\"))) { ++N; }\n"
     "\t\t\tfor (const TCHAR* K : Wk) { if (Load(GameP(*FString::Printf(TEXT(\"%s_%s\"), bG ? TEXT(\"Hit2g\") : TEXT(\"Hit2\"), K), t, 0), TEXT(\"\"))) { ++N; } }\n"
     "\t\t}\n"
     "\t}\n"),
])
edit(os.path.join(X, "XGearCCCombatView.h"), [
    ("\tUPROPERTY() TObjectPtr<UMaterialInterface> WreckMatF;\n",
     "\tUPROPERTY() TObjectPtr<UMaterialInterface> WreckMatF;\n"
     "\t// p251: 薄い半透明の剥片（xgear.CCFxShard 1）\n"
     "\tUPROPERTY() TObjectPtr<UStaticMesh> WreckMesh2;\n"
     "\tUPROPERTY() TObjectPtr<UMaterialInterface> WreckGlassA;\n"
     "\tUPROPERTY() TObjectPtr<UMaterialInterface> WreckGlassF;\n"),
])
edit(os.path.join(X, "XGearCCCombatView.cpp"), [
    ("\t\tUMaterialInterface* Wm[5] = { WreckMatA.Get(), WreckMatF.Get(), GhostMat.Get(), GhostMatF.Get(), WhiteMat.Get() };\n"
     "\t\tfor (int32 k = 0; k < 5 && WreckMesh; ++k)\n",
     "\t\tUMaterialInterface* Wm[7] = { WreckMatA.Get(), WreckMatF.Get(), GhostMat.Get(), GhostMatF.Get(), WhiteMat.Get(), WreckGlassA.Get(), WreckGlassF.Get() };   // p251: 剥片の材も用意させる\n"
     "\t\tfor (int32 k = 0; k < 7 && WreckMesh; ++k)\n"),
    ("\t\tWreckMatF = LoadObject<UMaterialInterface>(nullptr, TEXT(\"/Game/XGear/VFX/M_CC_Vfx_ShardMesh_F.M_CC_Vfx_ShardMesh_F\"), nullptr, LOAD_NoWarn | LOAD_Quiet);\n",
     "\t\tWreckMatF = LoadObject<UMaterialInterface>(nullptr, TEXT(\"/Game/XGear/VFX/M_CC_Vfx_ShardMesh_F.M_CC_Vfx_ShardMesh_F\"), nullptr, LOAD_NoWarn | LOAD_Quiet);\n"
     "\t\t// p251: 薄い半透明の剥片（content 22 v27）。無ければ前の破片で出す（名指しする）\n"
     "\t\tWreckMesh2 = LoadObject<UStaticMesh>(nullptr, TEXT(\"/Game/XGear/VFX/SM_CC_VfxShard2.SM_CC_VfxShard2\"), nullptr, LOAD_NoWarn | LOAD_Quiet);\n"
     "\t\tWreckGlassA = LoadObject<UMaterialInterface>(nullptr, TEXT(\"/Game/XGear/VFX/M_CC_Vfx_ShardGlass_A.M_CC_Vfx_ShardGlass_A\"), nullptr, LOAD_NoWarn | LOAD_Quiet);\n"
     "\t\tWreckGlassF = LoadObject<UMaterialInterface>(nullptr, TEXT(\"/Game/XGear/VFX/M_CC_Vfx_ShardGlass_F.M_CC_Vfx_ShardGlass_F\"), nullptr, LOAD_NoWarn | LOAD_Quiet);\n"
     "\t\tif (!WreckMesh2 || !WreckGlassA || !WreckGlassF) { UE_LOG(LogTemp, Error, TEXT(\"[CC-VFX] 🔴 薄い剥片の資産が無い（メッシュ %d・材 %d / %d）= 前の破片で出す・content の工程 22 を回す\"), WreckMesh2 ? 1 : 0, WreckGlassA ? 1 : 0, WreckGlassF ? 1 : 0); }\n"),
    ("\t\t\tC->SetStaticMesh(WreckMesh);\n\t\t\tC->SetOverlayMaterial(nullptr);\n\t\t\tC->SetMaterial(0, Victim->Team == LocalTeam ? WreckMatA.Get() : WreckMatF.Get());\n",
     "\t\t\tconst bool bGlass = XGearCCCfg::FxShard() != 0 && WreckMesh2 && WreckGlassA && WreckGlassF;   // p251: 薄い半透明の剥片\n"
     "\t\t\tC->SetStaticMesh(bGlass ? WreckMesh2.Get() : WreckMesh.Get());\n"
     "\t\t\tC->SetOverlayMaterial(nullptr);\n"
     "\t\t\tC->SetMaterial(0, bGlass ? (Victim->Team == LocalTeam ? WreckGlassA.Get() : WreckGlassF.Get()) : (Victim->Team == LocalTeam ? WreckMatA.Get() : WreckMatF.Get()));\n"),
])
print("p251 ok")
