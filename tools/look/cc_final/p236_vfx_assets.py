# -*- coding: utf-8 -*-
"""p236 — docs/93 P1 の素材 3 つを UE の中で作る（Ric 2026-11-23・docs/78 §5p-4「VFX は UE で全て実装・外の素材は使わない」）:
   ① 機体が割れた部品 = ロールごとの機体のメッシュ（元のモデル）の三角形を 7 つの種へ分けたメッシュ（切らない = 殻の板・翼・先端の形が残る・軽い写し = Nanite でない）
        /Game/XGear/VFX/SM_CC_Part_<ROLE>_<k>・重心を原点に・ソケット MechOrigin = 機体の原点（組み直せる）
   ② 爆発のコマ送りの絵 = 8 × 8 コマ（1 コマ 128 px）を式から焼く（R = 芯の熱・G = 炎と煙の体・B = 縁の光・A = 不透明度）= T_CC_VfxBoom
   ③ 弾の尾の絵 = 64 × 256（幅 × 長さ・むらのある柔らかい帯・R = 白い芯・G = 帯・A = 不透明度）= T_CC_VfxTail
   どれもエディタのビルドの C++（UXGearCCVfxBuild::BuildAssets）が作る = content の工程 22 が呼ぶ（資産は git に入れない）。
   py -3 -X utf8 tools/look/cc_final/p236_vfx_assets.py"""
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
            raise SystemExit("anchor %d in %s: %s" % (s.count(a), os.path.basename(path), a[:100]))
        s = s.replace(a, b)
    open(path, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))


NEW_CPP = r'''
// ════ p236（docs/93 P1 の素材 3 つ・Ric 2026-11-23 = UE の中で作る・外の素材は使わない）════
namespace
{
	float XgH2(float X, float Y) { const float S = FMath::Sin(X * 127.1f + Y * 311.7f) * 43758.5453f; return S - FMath::FloorToFloat(S); }
	float XgVn(float X, float Y)
	{
		const float Ix = FMath::FloorToFloat(X), Iy = FMath::FloorToFloat(Y);
		float Fx = X - Ix, Fy = Y - Iy;
		Fx = Fx * Fx * (3.f - 2.f * Fx); Fy = Fy * Fy * (3.f - 2.f * Fy);
		return FMath::Lerp(FMath::Lerp(XgH2(Ix, Iy), XgH2(Ix + 1.f, Iy), Fx), FMath::Lerp(XgH2(Ix, Iy + 1.f), XgH2(Ix + 1.f, Iy + 1.f), Fx), Fy);
	}
	float XgFbm(float X, float Y) { return 0.50f * XgVn(X, Y) + 0.27f * XgVn(X * 2.07f + 13.1f, Y * 2.07f + 5.7f) + 0.15f * XgVn(X * 4.3f + 31.7f, Y * 4.3f + 17.3f) + 0.08f * XgVn(X * 8.9f + 3.3f, Y * 8.9f + 41.1f); }
	float XgSs(float A, float B, float X) { const float T = FMath::Clamp((X - A) / (B - A), 0.f, 1.f); return T * T * (3.f - 2.f * T); }

	UTexture2D* XgMakeTex(const TCHAR* Name, int32 W, int32 H, const TArray<FColor>& Px)
	{
		UPackage* Pkg = CreatePackage(*(FString(TEXT("/Game/XGear/VFX/")) + Name));
		UTexture2D* Tex = NewObject<UTexture2D>(Pkg, Name, RF_Public | RF_Standalone | RF_Transactional);
		Tex->Source.Init(W, H, 1, 1, TSF_BGRA8, reinterpret_cast<const uint8*>(Px.GetData()));
		Tex->SRGB = false;
		Tex->CompressionSettings = TC_Default;
		Tex->MipGenSettings = TMGS_FromTextureGroup;
		Tex->LODGroup = TEXTUREGROUP_Effects;
		Tex->AddressX = TA_Clamp;
		Tex->AddressY = TA_Clamp;
		Tex->UpdateResource();
		Tex->PostEditChange();
		FAssetRegistryModule::AssetCreated(Tex);
		Pkg->MarkPackageDirty();
		return Tex;
	}

	// ② 爆発のコマ送りの絵（8 × 8・1 コマ 128 px）: ふくらむ炎の塊 → 穴が開いて煙へ → 消える。R = 芯の熱・G = 体の濃淡・B = 縁の光・A = 不透明度
	bool XgBuildBoom(FString& Line)
	{
		const int32 N = 8, Cell = 128, W = N * Cell;
		TArray<FColor> Px;
		Px.SetNumUninitialized(W * W);
		double SumA = 0.0;
		int32 NEdge = 0;
		for (int32 Fi = 0; Fi < N * N; ++Fi)
		{
			const float F = float(Fi) / float(N * N - 1);
			const float R = FMath::Lerp(0.16f, 0.80f, 1.f - FMath::Pow(1.f - F, 2.6f));
			const int32 Ox = (Fi % N) * Cell, Oy = (Fi / N) * Cell;
			for (int32 Y = 0; Y < Cell; ++Y)
			{
				for (int32 X = 0; X < Cell; ++X)
				{
					const float U = (float(X) + 0.5f) / float(Cell) * 2.f - 1.f, V = (float(Y) + 0.5f) / float(Cell) * 2.f - 1.f;
					const float Rr = FMath::Sqrt(U * U + V * V);
					const float N1 = XgFbm(U * 2.2f + 3.7f, V * 2.2f + 1.9f - F * 0.9f);
					const float N2 = XgFbm(U * 4.6f + 11.3f + F * 0.6f, V * 4.6f + 7.1f - F * 1.5f);
					const float Edge = Rr + (N1 - 0.5f) * 0.55f * (0.45f + F);
					const float Body = XgSs(R, R - 0.30f, Edge);
					const float Ero = XgSs(F * 1.15f - 0.28f, F * 1.15f + 0.18f, N2 + (1.f - Rr) * 0.25f);
					const float Dens = Body * Ero;
					const float Heat = Body * FMath::Pow(1.f - F, 2.2f) * XgSs(R * 0.95f, 0.f, Edge);
					const float Rim = Dens * (1.f - XgSs(0.f, 0.22f, R - Edge)) * (1.f - F * 0.6f);
					const float Frame = 1.f - XgSs(0.80f, 0.98f, FMath::Max(FMath::Abs(U), FMath::Abs(V)));   // コマの縁は必ず 0（隣のコマがにじまない）
					const float A = Dens * (1.f - XgSs(0.55f, 1.f, F)) * Frame;
					FColor& P = Px[(Oy + Y) * W + (Ox + X)];
					P.R = uint8(FMath::Clamp(Heat * Frame, 0.f, 1.f) * 255.f);
					P.G = uint8(FMath::Clamp(Dens * (0.50f + 0.50f * N1) * Frame, 0.f, 1.f) * 255.f);
					P.B = uint8(FMath::Clamp(Rim * Frame, 0.f, 1.f) * 255.f);
					P.A = uint8(FMath::Clamp(A, 0.f, 1.f) * 255.f);
					SumA += A;
					if ((X == 0 || Y == 0 || X == Cell - 1 || Y == Cell - 1) && P.A > 2) { ++NEdge; }
				}
			}
		}
		UTexture2D* T = XgMakeTex(TEXT("T_CC_VfxBoom"), W, W, Px);
		const float Mean = float(SumA / double(W * W));
		const bool bOk = T != nullptr && Mean > 0.03f && Mean < 0.6f && NEdge == 0;
		Line = FString::Printf(TEXT("%s T_CC_VfxBoom: %d × %d（8 × 8 コマ）・不透明度の平均 %.3f（0.03〜0.6 の内か）・コマの縁に残った画素 %d（0 が要る）"), bOk ? TEXT("✅") : TEXT("🔴"), W, W, Mean, NEdge);
		return bOk;
	}

	// ③ 弾の尾の絵（幅 64 × 長さ 256・v 0 = 頭・1 = 尾）: 頭は尖る・尾へ細る・帯にむら・縁は柔らかい。R = 白い芯（頭の側）・G = 帯・A = 不透明度
	bool XgBuildTail(FString& Line)
	{
		const int32 W = 64, H = 256;
		TArray<FColor> Px;
		Px.SetNumUninitialized(W * H);
		double SumA = 0.0;
		int32 NEdge = 0;
		for (int32 Y = 0; Y < H; ++Y)
		{
			const float L = (float(Y) + 0.5f) / float(H);
			const float Tip = XgSs(0.f, 0.16f, L);
			const float Wd = FMath::Max(Tip * FMath::Lerp(1.f, 0.10f, FMath::Pow(FMath::Clamp((L - 0.10f) / 0.90f, 0.f, 1.f), 0.6f)) * (0.80f + 0.20f * XgVn(L * 11.f, 3.3f)), 0.03f);
			const float Fall = FMath::Pow(1.f - L, 0.9f) * (1.f - XgSs(0.90f, 1.f, L));
			for (int32 X = 0; X < W; ++X)
			{
				const float S = ((float(X) + 0.5f) / float(W) * 2.f - 1.f) / 0.86f;   // 幅の端に余白（縁が 0 で終わる）
				const float Vv = FMath::Abs(S) / Wd;
				const float Band = FMath::Exp(-Vv * Vv * 2.6f) * (1.f - XgSs(0.85f, 1.15f, FMath::Abs(S)));
				const float Streak = 0.55f + 0.45f * XgFbm(S * 2.4f + 5.1f, L * 7.f + 1.7f);
				const float Core = FMath::Exp(-FMath::Square(Vv / 0.30f) * 2.6f) * FMath::Pow(1.f - L, 2.2f) * Tip;
				const float A = FMath::Clamp(Band * Streak * Fall * 1.25f, 0.f, 1.f);
				FColor& P = Px[Y * W + X];
				P.R = uint8(FMath::Clamp(Core, 0.f, 1.f) * 255.f);
				P.G = uint8(FMath::Clamp(Band * Streak, 0.f, 1.f) * 255.f);
				P.B = 0;
				P.A = uint8(A * 255.f);
				SumA += A;
				if ((X == 0 || X == W - 1 || Y == 0 || Y == H - 1) && P.A > 2) { ++NEdge; }
			}
		}
		UTexture2D* T = XgMakeTex(TEXT("T_CC_VfxTail"), W, H, Px);
		const float Mean = float(SumA / double(W * H));
		const bool bOk = T != nullptr && Mean > 0.02f && Mean < 0.6f && NEdge == 0;
		Line = FString::Printf(TEXT("%s T_CC_VfxTail: %d × %d・不透明度の平均 %.3f・縁に残った画素 %d（0 が要る）"), bOk ? TEXT("✅") : TEXT("🔴"), W, H, Mean, NEdge);
		return bOk;
	}

	// ① 機体が割れた部品: ロールの機体のメッシュ（/Game/XGear/AI/CC_<ROLE>_01・元のモデルの LOD 0）の三角形を、遠い点から順に選んだ 7 つの種へ近さで分ける
	int32 XgBuildParts(FString& Rep, int32& OutNg)
	{
		const int32 K = 7;
		int32 NMade = 0;
		IAssetRegistry& AR = FModuleManager::LoadModuleChecked<FAssetRegistryModule>(TEXT("AssetRegistry")).Get();
		for (int32 r = 0; r < XGearCC::RoleCount(); ++r)
		{
			const FString Role = XGearCC::Roles[r].Key;
			TArray<FAssetData> Found;
			AR.GetAssetsByPath(FName(*FString::Printf(TEXT("/Game/XGear/AI/CC_%s_01"), *Role)), Found, true);
			UStaticMesh* Src = nullptr;
			for (const FAssetData& A : Found) { if (A.AssetClassPath.GetAssetName() == FName(TEXT("StaticMesh"))) { Src = Cast<UStaticMesh>(A.GetAsset()); break; } }
			const FMeshDescription* MD = Src ? Src->GetMeshDescription(0) : nullptr;
			if (!MD)
			{
				Rep += FString::Printf(TEXT("🔴 部品 %s: 機体のメッシュか元のモデルが無い（/Game/XGear/AI/CC_%s_01）\n"), *Role, *Role);
				++OutNg;
				continue;
			}
			FStaticMeshConstAttributes At(*MD);
			TVertexAttributesConstRef<FVector3f> Pos = At.GetVertexPositions();
			TVertexInstanceAttributesConstRef<FVector3f> Nr = At.GetVertexInstanceNormals();
			TVertexInstanceAttributesConstRef<FVector3f> Tg = At.GetVertexInstanceTangents();
			TVertexInstanceAttributesConstRef<float> Bs = At.GetVertexInstanceBinormalSigns();
			TVertexInstanceAttributesConstRef<FVector2f> Uv = At.GetVertexInstanceUVs();
			const bool bUv = Uv.IsValid() && Uv.GetNumChannels() > 0;
			struct FT { FVector3f P[3], N[3], T[3]; float S[3]; FVector2f U[3]; FVector3f C; int32 Cell = 0; };
			TArray<FT> Tris;
			Tris.Reserve(MD->Triangles().Num());
			FVector3f Mean = FVector3f::ZeroVector;
			for (const FTriangleID Tid : MD->Triangles().GetElementIDs())
			{
				TArrayView<const FVertexInstanceID> Vi = MD->GetTriangleVertexInstances(Tid);
				FT T;
				for (int32 k = 0; k < 3; ++k)
				{
					const FVertexInstanceID I = Vi[k];
					T.P[k] = Pos[MD->GetVertexInstanceVertex(I)];
					T.N[k] = Nr[I];
					T.T[k] = Tg[I];
					T.S[k] = Bs[I];
					T.U[k] = bUv ? Uv.Get(I, 0) : FVector2f::ZeroVector;
				}
				T.C = (T.P[0] + T.P[1] + T.P[2]) / 3.f;
				Mean += T.C;
				Tris.Add(T);
			}
			if (Tris.Num() < K * 4) { Rep += FString::Printf(TEXT("🔴 部品 %s: 三角形が少ない（%d）\n"), *Role, Tris.Num()); ++OutNg; continue; }
			Mean /= float(Tris.Num());
			// 種: 重心からいちばん遠い三角形 → 以後は選んだ種からいちばん遠い三角形（間引いて探す）
			const int32 Step = FMath::Max(1, Tris.Num() / 6000);
			TArray<FVector3f> Seeds;
			{
				int32 Best = 0; float BestD = -1.f;
				for (int32 i = 0; i < Tris.Num(); i += Step) { const float D = FVector3f::DistSquared(Tris[i].C, Mean); if (D > BestD) { BestD = D; Best = i; } }
				Seeds.Add(Tris[Best].C);
				while (Seeds.Num() < K)
				{
					Best = 0; BestD = -1.f;
					for (int32 i = 0; i < Tris.Num(); i += Step)
					{
						float Dm = TNumericLimits<float>::Max();
						for (const FVector3f& Sd : Seeds) { Dm = FMath::Min(Dm, FVector3f::DistSquared(Tris[i].C, Sd)); }
						if (Dm > BestD) { BestD = Dm; Best = i; }
					}
					Seeds.Add(Tris[Best].C);
				}
			}
			TArray<int32> Cnt;
			Cnt.Init(0, K);
			TArray<FVector3f> Ctr;
			Ctr.Init(FVector3f::ZeroVector, K);
			for (FT& T : Tris)
			{
				float Dm = TNumericLimits<float>::Max();
				for (int32 s = 0; s < K; ++s) { const float D = FVector3f::DistSquared(T.C, Seeds[s]); if (D < Dm) { Dm = D; T.Cell = s; } }
				++Cnt[T.Cell];
				Ctr[T.Cell] += T.C;
			}
			int32 NPieces = 0, NTriAll = 0;
			FString Sizes;
			for (int32 s = 0; s < K; ++s)
			{
				if (Cnt[s] == 0) { continue; }
				const FVector3f C0 = Ctr[s] / float(Cnt[s]);
				const FString Name = FString::Printf(TEXT("SM_CC_Part_%s_%d"), *Role, NPieces);
				UPackage* Pkg = CreatePackage(*(FString(TEXT("/Game/XGear/VFX/")) + Name));
				UStaticMesh* SM = NewObject<UStaticMesh>(Pkg, *Name, RF_Public | RF_Standalone | RF_Transactional);
				FMeshDescription Out;
				FStaticMeshAttributes Ao(Out);
				Ao.Register();
				TVertexAttributesRef<FVector3f> OPos = Ao.GetVertexPositions();
				TVertexInstanceAttributesRef<FVector3f> ONr = Ao.GetVertexInstanceNormals();
				TVertexInstanceAttributesRef<FVector3f> OTg = Ao.GetVertexInstanceTangents();
				TVertexInstanceAttributesRef<float> OBs = Ao.GetVertexInstanceBinormalSigns();
				TVertexInstanceAttributesRef<FVector2f> OUv = Ao.GetVertexInstanceUVs();
				const FPolygonGroupID PG = Out.CreatePolygonGroup();
				Ao.GetPolygonGroupMaterialSlotNames()[PG] = TEXT("Part");
				for (const FT& T : Tris)
				{
					if (T.Cell != s) { continue; }
					TArray<FVertexInstanceID> Ids;
					for (int32 k = 0; k < 3; ++k)
					{
						const FVertexID V = Out.CreateVertex();
						OPos[V] = T.P[k] - C0;
						const FVertexInstanceID I = Out.CreateVertexInstance(V);
						ONr[I] = T.N[k];
						OTg[I] = T.T[k];
						OBs[I] = T.S[k];
						OUv.Set(I, 0, T.U[k]);
						Ids.Add(I);
					}
					Out.CreatePolygon(PG, Ids);
				}
				SM->GetStaticMaterials().Add(FStaticMaterial(UMaterial::GetDefaultMaterial(MD_Surface), TEXT("Part")));
				UStaticMesh::FBuildMeshDescriptionsParams Par;
				Par.bBuildSimpleCollision = false;
				Par.bFastBuild = false;
				TArray<const FMeshDescription*> Arr;
				Arr.Add(&Out);
				const bool bOk = SM->BuildFromMeshDescriptions(Arr, Par);
				SM->bGenerateMeshDistanceField = false;
				UStaticMeshSocket* Sk = NewObject<UStaticMeshSocket>(SM);
				Sk->SocketName = TEXT("MechOrigin");
				Sk->RelativeLocation = FVector(-C0.X, -C0.Y, -C0.Z);   // 部品の原点（重心）から見た機体の原点 = 組み直すと元の姿
				SM->AddSocket(Sk);
				FAssetRegistryModule::AssetCreated(SM);
				Pkg->MarkPackageDirty();
				if (!bOk) { ++OutNg; }
				Sizes += FString::Printf(TEXT(" %d"), Cnt[s]);
				NTriAll += Cnt[s];
				++NPieces;
				++NMade;
			}
			Rep += FString::Printf(TEXT("%s 部品 %s: %s（三角形 %d）→ %d 個（三角形の数%s・和 %d = 元と同じか %s）\n"), (NPieces == K && NTriAll == Tris.Num()) ? TEXT("✅") : TEXT("🔴"), *Role, *Src->GetName(), Tris.Num(),
			                       NPieces, *Sizes, NTriAll, NTriAll == Tris.Num() ? TEXT("同じ") : TEXT("違う"));
			if (NPieces != K || NTriAll != Tris.Num()) { ++OutNg; }
		}
		return NMade;
	}
}

FString UXGearCCVfxBuild::BuildAssets()
{
	FString Rep, L1, L2;
	int32 Ng = 0;
	const bool b1 = XgBuildBoom(L1);
	const bool b2 = XgBuildTail(L2);
	Rep += L1 + TEXT("\n") + L2 + TEXT("\n");
	if (!b1) { ++Ng; }
	if (!b2) { ++Ng; }
	const int32 NParts = XgBuildParts(Rep, Ng);
	return FString::Printf(TEXT("%s 素材: 絵 2・部品 %d・落ちた %d\n"), Ng == 0 && NParts > 0 ? TEXT("OK") : TEXT("NG"), NParts, Ng) + Rep;
}

'''

edit(os.path.join(X, "XGearCCVfxBuild.h"), [
    ("\tUFUNCTION(BlueprintCallable, Category = \"XGear|CC\") static FString BuildAll();",
     "\t// p236: 効果の素材（爆発のコマ送りの絵・弾の尾の絵・機体が割れた部品）を /Game/XGear/VFX に作る。材を作る前に呼ぶ。1 行目 =「OK …」か「NG …」\n"
     "\tUFUNCTION(BlueprintCallable, Category = \"XGear|CC\") static FString BuildAssets();\n"
     "\tUFUNCTION(BlueprintCallable, Category = \"XGear|CC\") static FString BuildAll();"),
])
edit(os.path.join(X, "XGearCCVfxBuild.cpp"), [
    ("#include \"UObject/Package.h\"\n",
     "#include \"UObject/Package.h\"\n"
     "#include \"Engine/StaticMeshSocket.h\"   // p236: 部品の機体の原点\n"
     "#include \"Engine/Texture2D.h\"          // p236: 焼いた絵\n"
     "#include \"Modules/ModuleManager.h\"\n"
     "#include \"XGearCCTuning.h\"             // p236: ロールの表\n"),
    ("FString UXGearCCVfxBuild::BuildAll()\n{\n", NEW_CPP.lstrip("\n") + "FString UXGearCCVfxBuild::BuildAll()\n{\n"),
    ("int32 UXGearCCVfxBuild::Dump() { return 0; }\nFString UXGearCCVfxBuild::BuildAll() { return TEXT(\"NG エディタのビルドではない\"); }\n",
     "int32 UXGearCCVfxBuild::Dump() { return 0; }\nFString UXGearCCVfxBuild::BuildAssets() { return TEXT(\"NG エディタのビルドではない\"); }\nFString UXGearCCVfxBuild::BuildAll() { return TEXT(\"NG エディタのビルドではない\"); }\n"),
])
print("p236 ok")
