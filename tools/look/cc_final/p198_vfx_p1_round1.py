# -*- coding: utf-8 -*-
"""p198 — docs/93 P1（VFX）1 ラウンド目: ① 倒れる絵 ② 弾の筋（どちらも見えだけ・xgear.CCFxP1 のビット 1・2・既定 0 = 前の見え）。
   ① 倒れる絵（ビット 1）: 倒れた瞬間 → 倒れた姿の白い写し 0.12 秒（機体は今までどおりその場で隠す = 位置は動かない）
        → Niagara「Kill2」（半透明の光条と筋 = 白い結晶の前でも色が残る + 3D の結晶の欠片のメッシュの粒 + 昇る欠片 + 上へ抜ける筋）
        → 床に残る残骸 7 個（当たり無し・影無し・重力と 1 回の跳ね返り・2.6〜3.2 秒で縮んで消える。床が無い所 = 落ちて 1.4 秒で消える）
      敵の位置を教える物 = 既存の門（XGearCCVfx::KillPawn = FoeSeen を倒れた瞬間に 1 回）の内側で出す。
   ② 弾の筋（ビット 2）: 弾ごとに Niagara の帯（LocationBasedRibbon）= 白い芯 + チームの色の濃い帯。部品は自分で返す（ManualRelease）。
      見せ弾の手続きメッシュの四角は、帯が出ている弾では短い頭だけにする。
   資産 = content の工程 22（材 StreakT・FlareT・Tracer・ShardMesh・White と、欠片のメッシュ SM_CC_VfxShard・効果 Kill2・Tracer_*）。
   py -3 -X utf8 tools/look/cc_final/p198_vfx_p1_round1.py"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def rep(s, a, b, name):
    if s.count(a) != 1:
        raise SystemExit("anchor %d in %s: %s" % (s.count(a), name, a[:90]))
    return s.replace(a, b)


def main():
    jobs = []

    def cpp(name, pairs, base=X):
        p = os.path.join(base, name)
        raw = open(p, "rb").read()
        crlf = b"\r\n" in raw
        s = raw.decode("utf-8").replace("\r\n", "\n")
        for a, b in pairs:
            s = rep(s, a, b, name)
        jobs.append((p, crlf, s))

    # ── ビルドの依存（エディタだけ = 欠片のメッシュを作る）
    cpp("XGear5.Build.cs", [
        ('PrivateDependencyModuleNames.AddRange(new string[] { "NiagaraEditor", "NiagaraCore", "UnrealEd" });',
         'PrivateDependencyModuleNames.AddRange(new string[] { "NiagaraEditor", "NiagaraCore", "UnrealEd", "MeshDescription", "StaticMeshDescription" });   // docs/93 P1: 欠片のメッシュ（SM_CC_VfxShard）を作る'),
    ], base=os.path.dirname(X))

    # ── 組む道具
    cpp("XGearCCVfxBuild.cpp", [
        ('#include "NiagaraRibbonRendererProperties.h"\n',
         '#include "NiagaraRibbonRendererProperties.h"\n#include "NiagaraMeshRendererProperties.h"   // docs/93 P1: メッシュの粒（結晶の欠片）\n'
         '#include "Engine/StaticMesh.h"\n#include "Materials/Material.h"\n#include "MeshDescription.h"\n#include "StaticMeshAttributes.h"\n'),
        ("\tTArray<FSysDef> Table()\n\t{\n",
         "\t// ════ docs/93 P1: 半透明の筋・光条（白い結晶の前でもチームの色が残る）・メッシュの欠片・弾の帯 ════\n"
         "\tFEm SparksT(int32 N, float L0, float L1, float V0, float V1, float Cone, float W0, float H0, float W1, float H1, float Gz)\n"
         "\t{\n\t\tFEm E = Sparks(N, L0, L1, V0, V1, Cone, W0, H0, W1, H1, Gz); E.Mat = TEXT(\"StreakT\"); return E;\n\t}\n"
         "\tFEm FlashT(float Size, float Life) { FEm E = Flash(Size, Life); E.Mat = TEXT(\"FlareT\"); return E; }\n"
         "\t// メッシュの欠片 = UpwardMeshBurst（重力・回転つき）+ 欠片のメッシュ SM_CC_VfxShard + 材「ShardMesh」（不透明・光を受けない）\n"
         "\tFEm MeshShards(int32 N, float L0, float L1, float V0, float V1, float Cone, float S0, float S1, float Gz, float Drag)\n"
         "\t{\n"
         "\t\tFEm E; E.Template = TEXT(\"UpwardMeshBurst\"); E.Mat = TEXT(\"ShardMesh\");\n"
         "\t\tE.Ov = { OI(TEXT(\"SpawnBurst_Instantaneous.Spawn Count\"), N), OF(TEXT(\"InitializeParticle.Lifetime Min\"), L0), OF(TEXT(\"InitializeParticle.Lifetime Max\"), L1),\n"
         "\t\t         OF(TEXT(\"RandomRangeFloat.Minimum\"), V0), OF(TEXT(\"RandomRangeFloat.Maximum\"), V1), OF(TEXT(\"AddVelocity.Cone Angle\"), Cone),\n"
         "\t\t         OF(TEXT(\"InitializeParticle.Mesh Uniform Scale Min\"), S0), OF(TEXT(\"InitializeParticle.Mesh Uniform Scale Max\"), S1),\n"
         "\t\t         O3(TEXT(\"GravityForce.Gravity\"), 0.f, 0.f, Gz), OF(TEXT(\"Drag.Drag\"), Drag), OF(TEXT(\"EmitterState.Loop Duration\"), L1 + 0.05f),\n"
         "\t\t         OF(TEXT(\"SolveForcesAndVelocity.Speed Limit\"), 6000.f) };\n"
         "\t\treturn E;\n"
         "\t}\n"
         "\t// 弾の帯 = LocationBasedRibbon（部品が動いた道に帯が残る）+ 材「Tracer」。幅 cm・尾の長さ = 弾の速さ × Life\n"
         "\tFEm Ribbon(float WidthCm, float Life)\n"
         "\t{\n"
         "\t\tFEm E; E.Template = TEXT(\"LocationBasedRibbon\"); E.Mat = TEXT(\"Tracer\");\n"
         "\t\tE.Ov = { OF(TEXT(\"InitializeParticle.Ribbon Width\"), WidthCm), OF(TEXT(\"InitializeParticle.Lifetime\"), Life), OF(TEXT(\"EmitterState.Loop Duration\"), 8.f) };\n"
         "\t\treturn E;\n"
         "\t}\n\n"
         "\tTArray<FSysDef> Table()\n\t{\n"),
        ("\t\t// ---- 状態 4 つ（docs/92 §2 の色・機体の上に 0.4 秒ごとに出す）----\n",
         "\t\t// ---- docs/93 P1 ①: 倒れる絵（xgear.CCFxP1 のビット 1）= 半透明の光条と筋 + 3D の欠片 + 昇る欠片 + 上へ抜ける筋 ----\n"
         "\t\tAdd(TEXT(\"Kill2\"),      { FlashT(1100.f, 0.18f), SparksT(34, 0.30f, 0.70f, 1400.f, 3800.f, 170.f, 22.f, 80.f, 44.f, 190.f, -500.f),\n"
         "\t\t                          MeshShards(26, 1.1f, 2.0f, 500.f, 1500.f, 75.f, 0.22f, 0.62f, -980.f, 0.6f),\n"
         "\t\t                          Shards(16, 1.2f, 2.2f, 80.f, 260.f, 30.f, 70.f, 120.f, 70.f),\n"
         "\t\t                          SparksT(10, 0.50f, 0.95f, 1600.f, 4200.f, 6.f, 28.f, 260.f, 44.f, 520.f, 0.f) });\n"
         "\t\t// ---- docs/93 P1 ②: 弾の筋（ビット 2・docs/92 §6.2 の撃ち分け）= 幅 cm・尾の秒 ----\n"
         "\t\tAdd(TEXT(\"Tracer_Pulse\"),  { Ribbon(36.f, 0.050f) });\n"
         "\t\tAdd(TEXT(\"Tracer_Heavy\"),  { Ribbon(64.f, 0.120f) });\n"
         "\t\tAdd(TEXT(\"Tracer_Needle\"), { Ribbon(16.f, 0.100f) });\n"
         "\t\tAdd(TEXT(\"Tracer_Dart\"),   { Ribbon(28.f, 0.300f) });\n"
         "\t\tAdd(TEXT(\"Tracer_Arc\"),    { Ribbon(18.f, 0.035f) });\n"
         "\t\t// ---- 状態 4 つ（docs/92 §2 の色・機体の上に 0.4 秒ごとに出す）----\n"),
        ("\t\t\t\telse if (UNiagaraRibbonRendererProperties* Rb = Cast<UNiagaraRibbonRendererProperties>(R)) { Rb->Material = Mat; ++NR; }\n",
         "\t\t\t\telse if (UNiagaraRibbonRendererProperties* Rb = Cast<UNiagaraRibbonRendererProperties>(R))\n"
         "\t\t\t\t{\n"
         "\t\t\t\t\tRb->Material = Mat;\n"
         "\t\t\t\t\tRb->UV0Settings.bEnablePerParticleUOverride = false;\n"
         "\t\t\t\t\tRb->UV0Settings.DistributionMode = ENiagaraRibbonUVDistributionMode::ScaledUniformly;   // 帯の全長で U = 0 → 1（材が両端を細く薄くする）\n"
         "\t\t\t\t\t++NR;\n"
         "\t\t\t\t}\n"
         "\t\t\t\telse if (UNiagaraMeshRendererProperties* Mr = Cast<UNiagaraMeshRendererProperties>(R))\n"
         "\t\t\t\t{\n"
         "\t\t\t\t\tUStaticMesh* Sm = LoadObject<UStaticMesh>(nullptr, TEXT(\"/Game/XGear/VFX/SM_CC_VfxShard.SM_CC_VfxShard\"));\n"
         "\t\t\t\t\tif (!Sm) { Line = FString::Printf(TEXT(\"🔴 %s: 欠片のメッシュ SM_CC_VfxShard が無い\"), *Name); return false; }\n"
         "\t\t\t\t\tif (Mr->Meshes.Num() == 0) { Mr->Meshes.AddDefaulted(); }\n"
         "\t\t\t\t\tMr->Meshes[0].Mesh = Sm;\n"
         "\t\t\t\t\tMr->bOverrideMaterials = true;\n"
         "\t\t\t\t\tMr->OverrideMaterials.SetNum(1);\n"
         "\t\t\t\t\tMr->OverrideMaterials[0].ExplicitMat = Mat;\n"
         "\t\t\t\t\t++NR;\n"
         "\t\t\t\t}\n"),
        ("FString UXGearCCVfxBuild::BuildAll()\n{\n\tint32 NOk = 0, NNg = 0;\n\tFString Rep;\n",
         "// docs/93 P1: 結晶の欠片のメッシュ（細長い八面体・8 面・面ごとに頂点を分ける = 面が平らに光る）。長さ 100 cm（Z）・幅 34 × 22 cm\n"
         "static bool XGearBuildShardMesh(FString& Line)\n"
         "{\n"
         "\tconst FString Name = TEXT(\"SM_CC_VfxShard\");\n"
         "\tUPackage* Pkg = CreatePackage(*(FString(TEXT(\"/Game/XGear/VFX/\")) + Name));\n"
         "\tUStaticMesh* SM = NewObject<UStaticMesh>(Pkg, *Name, RF_Public | RF_Standalone | RF_Transactional);\n"
         "\tFMeshDescription MD;\n"
         "\tFStaticMeshAttributes At(MD);\n"
         "\tAt.Register();\n"
         "\tconst FVector3f P[6] = { FVector3f(0.f, 0.f, 50.f), FVector3f(0.f, 0.f, -50.f), FVector3f(17.f, 3.f, 8.f), FVector3f(-4.f, 11.f, -6.f), FVector3f(-17.f, -2.f, 4.f), FVector3f(3.f, -11.f, -10.f) };\n"
         "\tTVertexAttributesRef<FVector3f> Pos = At.GetVertexPositions();\n"
         "\tTVertexInstanceAttributesRef<FVector3f> Nr = At.GetVertexInstanceNormals();\n"
         "\tTVertexInstanceAttributesRef<FVector2f> Uv = At.GetVertexInstanceUVs();\n"
         "\tconst FPolygonGroupID PG = MD.CreatePolygonGroup();\n"
         "\tAt.GetPolygonGroupMaterialSlotNames()[PG] = TEXT(\"Shard\");\n"
         "\tint32 NTri = 0;\n"
         "\tauto Tri = [&](int32 a, int32 b, int32 c)\n"
         "\t{\n"
         "\t\tFVector3f N = FVector3f::CrossProduct(P[b] - P[a], P[c] - P[a]).GetSafeNormal();\n"
         "\t\tconst FVector3f Ctr = (P[a] + P[b] + P[c]) / 3.f;\n"
         "\t\tint32 Idx[3] = { a, b, c };\n"
         "\t\tif (FVector3f::DotProduct(N, Ctr) < 0.f) { N = -N; }\n"
         "\t\telse { Idx[1] = c; Idx[2] = b; }   // 表 = 時計回り（UE）\n"
         "\t\tTArray<FVertexInstanceID> Ids;\n"
         "\t\tfor (int32 k = 0; k < 3; ++k)\n"
         "\t\t{\n"
         "\t\t\tconst FVertexID V = MD.CreateVertex();\n"
         "\t\t\tPos[V] = P[Idx[k]];\n"
         "\t\t\tconst FVertexInstanceID I = MD.CreateVertexInstance(V);\n"
         "\t\t\tNr[I] = N;\n"
         "\t\t\tUv.Set(I, 0, FVector2f(k == 1 ? 1.f : 0.f, k == 2 ? 1.f : 0.f));\n"
         "\t\t\tIds.Add(I);\n"
         "\t\t}\n"
         "\t\tMD.CreatePolygon(PG, Ids);\n"
         "\t\t++NTri;\n"
         "\t};\n"
         "\tfor (int32 k = 0; k < 4; ++k) { const int32 a = 2 + k, b = 2 + (k + 1) % 4; Tri(0, a, b); Tri(1, b, a); }\n"
         "\tSM->GetStaticMaterials().Add(FStaticMaterial(UMaterial::GetDefaultMaterial(MD_Surface), TEXT(\"Shard\")));\n"
         "\tUStaticMesh::FBuildMeshDescriptionsParams Par;\n"
         "\tPar.bBuildSimpleCollision = false;\n"
         "\tPar.bFastBuild = false;\n"
         "\tTArray<const FMeshDescription*> Arr;\n"
         "\tArr.Add(&MD);\n"
         "\tconst bool bOk = SM->BuildFromMeshDescriptions(Arr, Par);\n"
         "\tSM->bGenerateMeshDistanceField = false;\n"
         "\tFAssetRegistryModule::AssetCreated(SM);\n"
         "\tPkg->MarkPackageDirty();\n"
         "\tconst FBoxSphereBounds B = SM->GetBounds();\n"
         "\tLine = FString::Printf(TEXT(\"%s SM_CC_VfxShard: 面 %d・外形 %.0f × %.0f × %.0f cm\"), bOk ? TEXT(\"✅\") : TEXT(\"🔴\"), NTri, B.BoxExtent.X * 2.f, B.BoxExtent.Y * 2.f, B.BoxExtent.Z * 2.f);\n"
         "\treturn bOk && NTri == 8;\n"
         "}\n\n"
         "FString UXGearCCVfxBuild::BuildAll()\n{\n\tint32 NOk = 0, NNg = 0;\n\tFString Rep;\n"
         "\t{\n"
         "\t\tFString Line;\n"
         "\t\tconst bool bOk = XGearBuildShardMesh(Line);\n"
         "\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-VFXB] %s\"), *Line);\n"
         "\t\tRep += Line + TEXT(\"\\n\");\n"
         "\t\tif (!bOk) { ++NNg; }\n"
         "\t}\n"),
    ])

    # ── 実行時: 効果の層
    cpp("XGearCCVfx.h", [
        ("\tvoid StageTick(class UWorld* W, float Dt);",
         "\t// docs/93 P1 ②: 弾の帯（xgear.CCFxP1 のビット 2）。部品は呼んだ側が毎フレーム動かし、消えたら TracerEnd で返す（描かない所・資産なし = nullptr）\n"
         "\tclass UNiagaraComponent* TracerBegin(class UWorld* W, const FVector& Pos, const FVector& Dir, int32 Team, int32 LocalTeam, int32 Weapon);\n"
         "\tvoid TracerEnd(class UWorld* W, class UNiagaraComponent* C);\n"
         "\tvoid NoteWreck(bool bFloor, int32 NChunks, bool bGhost);   // docs/93 P1 ①: 残骸と白い写しを出した数（[CC-VFX] P1 の行）\n"
         "\tvoid StageTick(class UWorld* W, float Dt);"),
    ])
    cpp("XGearCCVfx.cpp", [
        ('#include "XGearCCGameState.h"\n',
         '#include "XGearCCGameState.h"\n#include "XGearCCCombatView.h"   // docs/93 P1: 残骸と白い写し（見せ弾の器が持つ）\n'),
        ("\tfloat LastLog = -99.f, LastMpc = -99.f;\n",
         "\tfloat LastLog = -99.f, LastMpc = -99.f;\n"
         "\t// docs/93 P1 の計器\n"
         "\tint32 NTracerFx = 0, NTracerEnd = 0, NTracerRel = 0, NWreck = 0, NWreckFloor = 0, NWreckChunks = 0, NGhost = 0;\n"
         "\tstruct FRetire { TWeakObjectPtr<UNiagaraComponent> C; float At = 0.f; };\n"
         "\tTArray<FRetire> Retire;\n"),
        ("void Kill(UWorld* W, const FVector& Pos, int32 VictimTeam, int32 LocalTeam)\n{\n\tif (!On(W)) { return; }\n\tUNiagaraSystem* S = Load(GameP(TEXT(\"Kill\"), VictimTeam, LocalTeam),",
         "void Kill(UWorld* W, const FVector& Pos, int32 VictimTeam, int32 LocalTeam)\n{\n\tif (!On(W)) { return; }\n\tUNiagaraSystem* S = Load(GameP((XGearCCCfg::FxP1() & 1) ? TEXT(\"Kill2\") : TEXT(\"Kill\"), VictimTeam, LocalTeam),"),
        ("void Status(UWorld* W, const FVector& Pos, int32 Kind)\n{\n",
         "UNiagaraComponent* TracerBegin(UWorld* W, const FVector& Pos, const FVector& Dir, int32 Team, int32 LocalTeam, int32 Weapon)\n"
         "{\n"
         "\tif (!On(W) || (XGearCCCfg::FxP1() & 2) == 0) { return nullptr; }\n"
         "\tUNiagaraSystem* S = Load(GameP(*FString::Printf(TEXT(\"Tracer_%s\"), WeaponKey(Weapon)), Team, LocalTeam), TEXT(\"\"));\n"
         "\tif (!S) { return nullptr; }\n"
         "\tPushTeamColors(W);\n"
         "\t// 🔴 毎フレーム動かす部品 = 自分で返す（AutoRelease だと、効果が終わった後に別の効果へ使い回された部品を動かす事になる）\n"
         "\tUNiagaraComponent* C = UNiagaraFunctionLibrary::SpawnSystemAtLocation(W, S, Pos, Dir.Rotation(), FVector(1.f), /*bAutoDestroy=*/false, /*bAutoActivate=*/true, ENCPoolMethod::ManualRelease, /*bPreCullCheck=*/true);\n"
         "\tif (!C) { ++NNull; return nullptr; }\n"
         "\t++NTracerFx;\n"
         "\treturn C;\n"
         "}\n\n"
         "void TracerEnd(UWorld* W, UNiagaraComponent* C)\n"
         "{\n"
         "\tif (!C || !W) { return; }\n"
         "\tC->Deactivate();   // 新しい粒を止める（残った帯は寿命で消える）\n"
         "\tFRetire R; R.C = C; R.At = W->GetTimeSeconds() + 0.6f;\n"
         "\tRetire.Add(R);\n"
         "\t++NTracerEnd;\n"
         "}\n\n"
         "void NoteWreck(bool bFloor, int32 NChunks, bool bGhost)\n"
         "{\n"
         "\t++NWreck; if (bFloor) { ++NWreckFloor; } NWreckChunks += NChunks; if (bGhost) { ++NGhost; }\n"
         "}\n\n"
         "void Status(UWorld* W, const FVector& Pos, int32 Kind)\n{\n"),
        ("void LogStat(const UWorld* W, float EveryS)\n{\n\tif (!W || !On(W)) { return; }\n\tconst float T = W->GetTimeSeconds();\n",
         "void LogStat(const UWorld* W, float EveryS)\n{\n\tif (!W || !On(W)) { return; }\n\tconst float T = W->GetTimeSeconds();\n"
         "\t// docs/93 P1 ②: 止めた弾の帯の部品を、帯が消えた頃に置き場へ返す（毎フレーム）\n"
         "\tfor (int32 i = Retire.Num() - 1; i >= 0; --i)\n"
         "\t{\n"
         "\t\tif (!Retire[i].C.IsValid()) { Retire.RemoveAtSwap(i); continue; }\n"
         "\t\tif (T >= Retire[i].At) { Retire[i].C->ReleaseToPool(); ++NTracerRel; Retire.RemoveAtSwap(i); }\n"
         "\t}\n"),
        ("\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-VFX] 出した: 砲口 %d・当たり %d・撃破 %d・",
         "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-VFX] P1（xgear.CCFxP1 %d）: 弾の帯 出した %d・止めた %d・返した %d（返すのを待っている %d）｜ 残骸 %d 回（床あり %d・欠片 %d 個）・白い写し %d\"),\n"
         "\t       XGearCCCfg::FxP1(), NTracerFx, NTracerEnd, NTracerRel, Retire.Num(), NWreck, NWreckFloor, NWreckChunks, NGhost);\n"
         "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-VFX] 出した: 砲口 %d・当たり %d・撃破 %d・"),
        ("\tKill(W, Victim->GetActorLocation(), Victim->Team, LocalTeam);\n}\n",
         "\tKill(W, Victim->GetActorLocation(), Victim->Team, LocalTeam);\n"
         "\t// docs/93 P1 ①: 倒れた姿の白い写しと、床に残る残骸（上の見通しの門の内側 = 見通しの無い敵の位置を教えない）\n"
         "\tif (XGearCCCfg::FxP1() & 1) { if (AXGearCCCombatView* CV = AXGearCCCombatView::Get(W)) { CV->AddWreck(Victim, LocalTeam); } }\n"
         "}\n"),
    ])

    # ── 実行時: 見せ弾の器（弾の帯の部品・残骸・白い写し）
    cpp("XGearCCCombatView.h", [
        ("class UMaterialInstanceDynamic;\n",
         "class UMaterialInstanceDynamic;\nclass UMaterialInterface;\nclass UNiagaraComponent;\nclass UStaticMesh;\nclass UStaticMeshComponent;\n"),
        ("\tint64 LocalShots = 0, LocalHits = 0;",
         "\tvoid AddWreck(const AXGearCCPawn* Victim, int32 LocalTeam);   // docs/93 P1 ①: 倒れた姿の白い写し + 床に残る残骸（見えだけ・当たり無し・影無し）\n"
         "\tint64 LocalShots = 0, LocalHits = 0;"),
        ("\tstruct FTracer { FVector Pos = FVector::ZeroVector, Dir = FVector::ForwardVector, Dir0 = FVector::ForwardVector; float Travel = 0.f; int32 Weapon = 0, Team = 0; bool bLocalOwn = false; TWeakObjectPtr<AXGearCCPawn> Shooter; };",
         "\tstruct FTracer { FVector Pos = FVector::ZeroVector, Dir = FVector::ForwardVector, Dir0 = FVector::ForwardVector; float Travel = 0.f; int32 Weapon = 0, Team = 0; bool bLocalOwn = false; TWeakObjectPtr<AXGearCCPawn> Shooter;\n"
         "\t                 TWeakObjectPtr<UNiagaraComponent> Fx; };   // Fx = docs/93 P1 ②: 弾の帯（Niagara・この器が動かして返す）"),
        ("\tbool bHadGeom = false;\n",
         "\tbool bHadGeom = false;\n"
         "\t// ---- docs/93 P1 ①: 残骸（欠片 7 個 × 最大 4 機ぶん）と白い写し。部品は使い回す ----\n"
         "\tstruct FChunk { int32 Comp = -1; FVector Pos = FVector::ZeroVector, Vel = FVector::ZeroVector; FRotator Rot = FRotator::ZeroRotator, Spin = FRotator::ZeroRotator;\n"
         "\t                float T = 0.f, Life = 3.f, Scale = 0.5f, FloorZ = 0.f; bool bFloor = false, bRest = false; };\n"
         "\tTArray<FChunk> Chunks;\n"
         "\tUPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> ChunkPool;\n"
         "\tstruct FGhost { int32 Comp = -1; float T = 0.f; FVector Scale0 = FVector::OneVector; };\n"
         "\tTArray<FGhost> Ghosts;\n"
         "\tUPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> GhostPool;\n"
         "\tUPROPERTY() TObjectPtr<UStaticMesh> WreckMesh;\n"
         "\tUPROPERTY() TObjectPtr<UMaterialInterface> WreckMatA;\n"
         "\tUPROPERTY() TObjectPtr<UMaterialInterface> WreckMatF;\n"
         "\tUPROPERTY() TObjectPtr<UMaterialInterface> GhostMat;\n"
         "\tbool bWreckLoaded = false;\n"
         "\tUStaticMeshComponent* TakeComp(TArray<TObjectPtr<UStaticMeshComponent>>& Pool, int32& OutIdx, int32 Max);\n"
         "\tvoid TickWreck(float Dt);\n"),
    ])
    cpp("XGearCCCombatView.cpp", [
        ('#include "Materials/MaterialInstanceDynamic.h"\n',
         '#include "Materials/MaterialInstanceDynamic.h"\n#include "Components/StaticMeshComponent.h"   // docs/93 P1: 残骸・白い写し\n#include "Engine/StaticMesh.h"\n#include "NiagaraComponent.h"                // docs/93 P1: 弾の帯\n'),
        ("\t\tT.Shooter = Shooter;\n\t\tTracers.Add(T);\n",
         "\t\tT.Shooter = Shooter;\n"
         "\t\tT.Fx = XGearCCVfx::TracerBegin(GetWorld(), T.Pos, T.Dir, T.Team, XGearCCCfg::LocalTeam(GetWorld()), WI);   // docs/93 P1 ②（口が切 = nullptr）\n"
         "\t\tTracers.Add(T);\n"),
        ("\tSuper::Tick(DeltaSeconds);\n\tUWorld* W = GetWorld();\n\tif (!W) { return; }\n",
         "\tSuper::Tick(DeltaSeconds);\n\tUWorld* W = GetWorld();\n\tif (!W) { return; }\n\tTickWreck(DeltaSeconds);   // docs/93 P1 ①\n"),
        ("\t\t\tFlashes.Add(Fc);\n\t\t\tTracers.RemoveAtSwap(i);\n\t\t\tcontinue;\n",
         "\t\t\tFlashes.Add(Fc);\n\t\t\tif (T.Fx.IsValid()) { T.Fx->SetWorldLocation(B2); XGearCCVfx::TracerEnd(W, T.Fx.Get()); }\n\t\t\tTracers.RemoveAtSwap(i);\n\t\t\tcontinue;\n"),
        ("\t\t\tFlashes.Add(F);\n\t\t\tbGone = true;\n",
         "\t\t\tFlashes.Add(F);\n\t\t\tif (T.Fx.IsValid()) { T.Fx->SetWorldLocation(Hit.ImpactPoint); }\n\t\t\tbGone = true;\n"),
        ("\t\t\tT.Pos = B;\n\t\t\tT.Travel += Step / 100.f;\n",
         "\t\t\tT.Pos = B;\n\t\t\tif (T.Fx.IsValid()) { T.Fx->SetWorldLocation(B); }   // docs/93 P1 ②: 帯は部品が動いた道に残る\n\t\t\tT.Travel += Step / 100.f;\n"),
        ("\t\tif (bGone) { Tracers.RemoveAtSwap(i); }\n",
         "\t\tif (bGone) { if (T.Fx.IsValid()) { XGearCCVfx::TracerEnd(W, T.Fx.Get()); } Tracers.RemoveAtSwap(i); }\n"),
        ("\t\tconst float Len = FMath::Min(Wp.SpeedMps * 100.f * Wp.TracerSec, FMath::Max(T.Travel * 100.f, 30.f));\n",
         "\t\tfloat Len = FMath::Min(Wp.SpeedMps * 100.f * Wp.TracerSec, FMath::Max(T.Travel * 100.f, 30.f));\n"
         "\t\tif (T.Fx.IsValid()) { Len = FMath::Min(Len, 110.f); }   // docs/93 P1 ②: 帯が出ている弾 = 四角は短い頭だけ\n"),
    ])
    # 残骸と白い写しの本体（ファイルの末尾へ）
    p = os.path.join(X, "XGearCCCombatView.cpp")
    for i, (jp, crlf, s) in enumerate(jobs):
        if jp == p:
            s = s.rstrip("\n") + '''

// ════ docs/93 P1 ①（倒れる絵）: 倒れた姿の白い写し + 床に残る残骸。見えだけ（当たり無し・影無し・規則に触れない） ════
//   出す所 = XGearCCVfx::KillPawn の見通しの門の内側（倒れた瞬間に 1 回）。機体そのものは今までどおりその場で隠れる。
UStaticMeshComponent* AXGearCCCombatView::TakeComp(TArray<TObjectPtr<UStaticMeshComponent>>& Pool, int32& OutIdx, int32 Max)
{
	for (int32 i = 0; i < Pool.Num(); ++i) { if (Pool[i] && !Pool[i]->IsVisible()) { OutIdx = i; return Pool[i]; } }
	if (Pool.Num() >= Max) { OutIdx = -1; return nullptr; }
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
	C->SetupAttachment(GetRootComponent());
	C->SetUsingAbsoluteLocation(true);
	C->SetUsingAbsoluteRotation(true);
	C->SetUsingAbsoluteScale(true);
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetCastShadow(false);
	C->SetGenerateOverlapEvents(false);
	C->SetCanEverAffectNavigation(false);
	C->SetVisibility(false);
	C->RegisterComponent();
	OutIdx = Pool.Add(C);
	return C;
}

void AXGearCCCombatView::AddWreck(const AXGearCCPawn* Victim, int32 LocalTeam)
{
	UWorld* W = GetWorld();
	if (!W || !Victim) { return; }
	if (!bWreckLoaded)
	{
		bWreckLoaded = true;
		WreckMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/XGear/VFX/SM_CC_VfxShard.SM_CC_VfxShard"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		WreckMatA = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/VFX/M_CC_Vfx_ShardMesh_A.M_CC_Vfx_ShardMesh_A"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		WreckMatF = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/VFX/M_CC_Vfx_ShardMesh_F.M_CC_Vfx_ShardMesh_F"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		GhostMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/VFX/M_CC_VfxWhite.M_CC_VfxWhite"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		if (!WreckMesh || !WreckMatA || !WreckMatF || !GhostMat)
		{
			UE_LOG(LogTemp, Error, TEXT("[CC-VFX] 🔴 残骸の資産が無い（メッシュ %d・材 味方 %d・材 相手 %d・白 %d）= content の工程 22 を回す"), WreckMesh ? 1 : 0, WreckMatA ? 1 : 0, WreckMatF ? 1 : 0, GhostMat ? 1 : 0);
		}
	}
	const FVector Ctr = Victim->GetActorLocation();
	// 床 = 真下へ 4 m（動かない物だけ）。無い（空洞の上・飛行中・橋の葉の上）= 落ちて消える枝
	FCollisionObjectQueryParams Obj;
	Obj.AddObjectTypesToQuery(ECC_WorldStatic);
	FHitResult Fh;
	const bool bFloor = W->LineTraceSingleByObjectType(Fh, Ctr + FVector(0.f, 0.f, 60.f), Ctr - FVector(0.f, 0.f, 400.f), Obj, FCollisionQueryParams(SCENE_QUERY_STAT(XGearCCWreck), false));
	const float FloorZ = bFloor ? float(Fh.ImpactPoint.Z) : 0.f;
	// 白い写し（倒れた瞬間の姿・0.12 秒）
	bool bGhost = false;
	if (GhostMat && Victim->Body && Victim->Body->GetStaticMesh())
	{
		int32 Gi = -1;
		if (UStaticMeshComponent* G = TakeComp(GhostPool, Gi, 6))
		{
			G->SetStaticMesh(Victim->Body->GetStaticMesh());
			for (int32 m = 0; m < G->GetNumMaterials(); ++m) { G->SetMaterial(m, GhostMat); }
			const FTransform Bt = Victim->Body->GetComponentTransform();
			G->SetWorldTransform(Bt);
			G->SetVisibility(true);
			FGhost Gh; Gh.Comp = Gi; Gh.T = 0.f; Gh.Scale0 = Bt.GetScale3D();
			Ghosts.Add(Gh);
			bGhost = true;
		}
	}
	// 残骸 7 個（見えだけの乱数 = 規則にも記録の行にも触れない）
	int32 NChunks = 0;
	if (WreckMesh && WreckMatA && WreckMatF)
	{
		FRandomStream Rs(int32(GetTypeHash(Victim->GetName()) ^ uint32(W->GetTimeSeconds() * 977.f)));
		for (int32 k = 0; k < 7; ++k)
		{
			int32 Ci = -1;
			UStaticMeshComponent* C = TakeComp(ChunkPool, Ci, 28);
			if (!C) { break; }
			C->SetStaticMesh(WreckMesh);
			C->SetMaterial(0, Victim->Team == LocalTeam ? WreckMatA.Get() : WreckMatF.Get());
			FChunk Ck;
			Ck.Comp = Ci;
			const float Ang = (float(k) + Rs.FRandRange(-0.35f, 0.35f)) * (2.f * PI / 7.f);
			const FVector Out(FMath::Cos(Ang), FMath::Sin(Ang), 0.f);
			Ck.Pos = Ctr + Out * Rs.FRandRange(30.f, 90.f) + FVector(0.f, 0.f, Rs.FRandRange(10.f, 60.f));
			Ck.Vel = Out * Rs.FRandRange(260.f, 680.f) + FVector(0.f, 0.f, Rs.FRandRange(280.f, 640.f));
			Ck.Rot = FRotator(Rs.FRandRange(0.f, 360.f), Rs.FRandRange(0.f, 360.f), Rs.FRandRange(0.f, 360.f));
			Ck.Spin = FRotator(Rs.FRandRange(-520.f, 520.f), Rs.FRandRange(-360.f, 360.f), Rs.FRandRange(-520.f, 520.f));
			Ck.Scale = Rs.FRandRange(0.45f, 0.95f);
			Ck.Life = bFloor ? Rs.FRandRange(2.6f, 3.2f) : 1.4f;
			Ck.bFloor = bFloor; Ck.FloorZ = FloorZ;
			C->SetWorldLocationAndRotation(Ck.Pos, Ck.Rot);
			C->SetWorldScale3D(FVector(Ck.Scale));
			C->SetVisibility(true);
			Chunks.Add(Ck);
			++NChunks;
		}
	}
	XGearCCVfx::NoteWreck(bFloor, NChunks, bGhost);
}

void AXGearCCCombatView::TickWreck(float Dt)
{
	for (int32 i = Ghosts.Num() - 1; i >= 0; --i)
	{
		FGhost& G = Ghosts[i];
		UStaticMeshComponent* C = GhostPool.IsValidIndex(G.Comp) ? GhostPool[G.Comp].Get() : nullptr;
		G.T += Dt;
		if (!C || G.T >= 0.12f) { if (C) { C->SetVisibility(false); } Ghosts.RemoveAtSwap(i); continue; }
		C->SetWorldScale3D(G.Scale0 * (1.f + 0.10f * (G.T / 0.12f)));   // 0.12 秒で 10% ふくらむ
	}
	for (int32 i = Chunks.Num() - 1; i >= 0; --i)
	{
		FChunk& K = Chunks[i];
		UStaticMeshComponent* C = ChunkPool.IsValidIndex(K.Comp) ? ChunkPool[K.Comp].Get() : nullptr;
		K.T += Dt;
		if (!C || K.T >= K.Life) { if (C) { C->SetVisibility(false); } Chunks.RemoveAtSwap(i); continue; }
		const float Half = 11.f * K.Scale;   // 寝た欠片の半分の厚み
		if (!K.bRest)
		{
			K.Vel.Z -= 980.f * Dt;
			K.Pos += K.Vel * Dt;
			K.Rot += K.Spin * Dt;
			if (K.bFloor && K.Pos.Z <= K.FloorZ + Half)
			{
				K.Pos.Z = K.FloorZ + Half;
				if (K.Vel.Z < -140.f) { K.Vel.Z = -K.Vel.Z * 0.26f; K.Vel.X *= 0.55f; K.Vel.Y *= 0.55f; K.Spin = K.Spin * 0.45f; }   // 1 回 跳ねる
				else
				{
					K.Vel.Z = 0.f;
					const float Fr = FMath::Max(0.f, 1.f - 7.f * Dt);
					K.Vel.X *= Fr; K.Vel.Y *= Fr;
					K.Rot.Pitch = FMath::FInterpTo(K.Rot.Pitch, 90.f, Dt, 14.f);   // 寝かせる（長い軸を床へ）
					K.Spin = FRotator::ZeroRotator;
					if (K.Vel.Size2D() < 12.f) { K.bRest = true; K.Rot.Pitch = 90.f; }
				}
			}
		}
		const float Fade = FMath::Clamp((K.Life - K.T) / 0.45f, 0.f, 1.f);   // 終わりの 0.45 秒で縮んで消える
		C->SetWorldLocationAndRotation(K.Pos, K.Rot);
		C->SetWorldScale3D(FVector(K.Scale * Fade));
	}
}
'''
            jobs[i] = (jp, crlf, s + "\n")
    for p2, crlf, s in jobs:
        if crlf:
            s = s.replace("\n", "\r\n")
        open(p2, "wb").write(s.encode("utf-8"))
        print("ok", os.path.basename(p2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
