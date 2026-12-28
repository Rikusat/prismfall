#include "XGearCCVfxBuild.h"

#if WITH_EDITOR
#include "NiagaraEditorUtilities.h"
#include "NiagaraEmitter.h"
#include "NiagaraEmitterHandle.h"
#include "NiagaraRendererProperties.h"
#include "NiagaraScript.h"
#include "NiagaraSystem.h"
#include "NiagaraSystemFactoryNew.h"
#include "NiagaraTypes.h"
#include "NiagaraSpriteRendererProperties.h"
#include "NiagaraRibbonRendererProperties.h"
#include "NiagaraMeshRendererProperties.h"   // docs/93 P1: メッシュの粒（結晶の欠片）
#include "Engine/StaticMesh.h"
#include "Materials/Material.h"
#include "MeshDescription.h"
#include "StaticMeshAttributes.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "Materials/MaterialInterface.h"
#include "UObject/Package.h"
#include "Engine/StaticMeshSocket.h"   // p236: 部品の機体の原点
#include "Engine/Texture2D.h"          // p236: 焼いた絵
#include "Modules/ModuleManager.h"
#include "AssetCompilingManager.h"   // p236d: 資産のコンパイルを流し切る
#include "RenderingThread.h"          // p236d: 描画の命令を流し切る
#include "XGearCCTuning.h"             // p236: ロールの表
#include "XGearCCFx2.h"               // VFX の外しの回: 仮の見えへ写し替える系の名前の表（描く側と同じ 1 つの表）
#include "NiagaraScriptSource.h"       // P1 VFX 第 1 段: 雛形の部品（大きさ・色を年齢で変える）を切る
#include "NiagaraGraph.h"
#include "NiagaraNodeFunctionCall.h"
#include "ViewModels/Stack/NiagaraStackGraphUtilities.h"

namespace
{
	const TCHAR* TemplateEmitters[] = {
		TEXT("DirectionalBurst"), TEXT("OmnidirectionalBurst"), TEXT("SimpleSpriteBurst"), TEXT("ConfettiBurst"), TEXT("UpwardMeshBurst"),
		TEXT("StaticBeam"), TEXT("DynamicBeam"), TEXT("LocationBasedRibbon"), TEXT("Fountain"), TEXT("HangingParticulates"), TEXT("SingleLoopingParticle"), TEXT("Minimal"),
	};

	UNiagaraEmitter* LoadTemplate(const TCHAR* Name)
	{
		return LoadObject<UNiagaraEmitter>(nullptr, *FString::Printf(TEXT("/Niagara/DefaultAssets/Templates/Emitters/%s.%s"), Name, Name));
	}

	FString ValueOf(const FNiagaraParameterStore& S, const FNiagaraVariable& V)
	{
		const FNiagaraTypeDefinition& T = V.GetType();
		if (T == FNiagaraTypeDefinition::GetFloatDef()) { return FString::Printf(TEXT("%g"), S.GetParameterValue<float>(V)); }
		if (T == FNiagaraTypeDefinition::GetIntDef()) { return FString::Printf(TEXT("%d"), S.GetParameterValue<int32>(V)); }
		if (T == FNiagaraTypeDefinition::GetBoolDef()) { return S.GetParameterValue<FNiagaraBool>(V).GetValue() ? TEXT("true") : TEXT("false"); }
		if (T == FNiagaraTypeDefinition::GetVec2Def()) { const FVector2f X = S.GetParameterValue<FVector2f>(V); return FString::Printf(TEXT("(%g, %g)"), X.X, X.Y); }
		if (T == FNiagaraTypeDefinition::GetVec3Def()) { const FVector3f X = S.GetParameterValue<FVector3f>(V); return FString::Printf(TEXT("(%g, %g, %g)"), X.X, X.Y, X.Z); }
		if (T == FNiagaraTypeDefinition::GetColorDef()) { const FLinearColor X = S.GetParameterValue<FLinearColor>(V); return FString::Printf(TEXT("(%g, %g, %g, %g)"), X.R, X.G, X.B, X.A); }
		return FString::Printf(TEXT("<%s・%d B>"), *T.GetName(), T.GetSize());
	}

	int32 DumpStore(const TCHAR* Em, const TCHAR* Where, const FNiagaraParameterStore& S)
	{
		TArray<FNiagaraVariable> Ps;
		S.GetParameters(Ps);
		for (const FNiagaraVariable& V : Ps)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-VFXB] %s ｜ %s ｜ %s ｜ %s ｜ %s"), Em, Where, *V.GetName().ToString(), *V.GetType().GetName(), *ValueOf(S, V));
		}
		return Ps.Num();
	}
}

int32 UXGearCCVfxBuild::Dump()
{
	int32 N = 0;
	for (const TCHAR* Name : TemplateEmitters)
	{
		UNiagaraEmitter* Em = LoadTemplate(Name);
		if (!Em) { UE_LOG(LogTemp, Error, TEXT("[CC-VFXB] 🔴 雛形が無い: %s"), Name); continue; }
		UNiagaraSystem* Sys = NewObject<UNiagaraSystem>(GetTransientPackage(), NAME_None, RF_Transient);
		UNiagaraSystemFactoryNew::InitializeSystem(Sys, true);
		FNiagaraEditorUtilities::AddEmitterToSystem(*Sys, *Em, Em->GetExposedVersion().VersionGuid);
		for (FNiagaraEmitterHandle& Hd : Sys->GetEmitterHandles())
		{
			FVersionedNiagaraEmitterData* D = Hd.GetEmitterData();
			if (!D) { continue; }
			UE_LOG(LogTemp, Warning, TEXT("[CC-VFXB] %s ｜ エミッタ ｜ 名前 %s ｜ SimTarget %d ｜ 描き手 %d"), Name, *Hd.GetName().ToString(), int32(D->SimTarget), D->GetRenderers().Num());
			++N;
			if (D->SpawnScriptProps.Script) { N += DumpStore(Name, TEXT("粒の生まれ"), D->SpawnScriptProps.Script->RapidIterationParameters); }
			if (D->UpdateScriptProps.Script) { N += DumpStore(Name, TEXT("粒の更新"), D->UpdateScriptProps.Script->RapidIterationParameters); }
			for (UNiagaraRendererProperties* R : D->GetRenderers())
			{
				if (!R) { continue; }
				UE_LOG(LogTemp, Warning, TEXT("[CC-VFXB] %s ｜ 描き手 ｜ %s"), Name, *R->GetClass()->GetName());
				for (TFieldIterator<FProperty> It(R->GetClass()); It; ++It)
				{
					FString Val;
					It->ExportText_InContainer(0, Val, R, R, R, PPF_None);
					if (Val.Len() > 120) { Val = Val.Left(120) + TEXT("…"); }
					UE_LOG(LogTemp, Warning, TEXT("[CC-VFXB] %s ｜ 描き手の欄 ｜ %s.%s ｜ %s"), Name, *R->GetClass()->GetName(), *It->GetName(), *Val);
					++N;
				}
			}
		}
		if (Sys->GetSystemSpawnScript()) { N += DumpStore(Name, TEXT("系の生まれ"), Sys->GetSystemSpawnScript()->RapidIterationParameters); }
		if (Sys->GetSystemUpdateScript()) { N += DumpStore(Name, TEXT("系の更新"), Sys->GetSystemUpdateScript()->RapidIterationParameters); }
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC-VFXB] 出した行 %d"), N);
	return N;
}

// ════ 組む（段 b・c）: 表 → /Game/XGear/VFX/NS_CC_<名前>_<A|F> ════
//   1 つの効果 = 雛形のエミッタを何本か足して、欄（Constants.<エミッタ名>.<モジュール>.<入力>）を書き、描き手の材を替える。
//   🔴 欄が 1 つも当たらなかった書き込みは失敗にする（黙って雛形のままにしない）。
namespace
{
	struct FOv { FString Key; int32 Type = 0; float A = 0.f, B = 0.f, C = 0.f, D = 0.f; };   // Type: 0 小数 / 1 整数 / 2 2 成分 / 3 3 成分 / 4 色
	FOv OF(const TCHAR* K, float A) { FOv O; O.Key = K; O.Type = 0; O.A = A; return O; }
	FOv OI(const TCHAR* K, int32 A) { FOv O; O.Key = K; O.Type = 1; O.A = float(A); return O; }
	FOv O2(const TCHAR* K, float A, float B) { FOv O; O.Key = K; O.Type = 2; O.A = A; O.B = B; return O; }
	FOv O3(const TCHAR* K, float A, float B, float C) { FOv O; O.Key = K; O.Type = 3; O.A = A; O.B = B; O.C = C; return O; }
	struct FEm { FString Template, Mat; TArray<FOv> Ov; float PivotV = -1.f; FString Mesh; int32 Face = 0; FVector MeshScale = FVector::ZeroVector; bool bLocal = false; TArray<FString> Off; };   // Off = 切る部品の名前（雛形の「年齢で縮む・薄れる」を外す = 動きは材の中で持つ）   // Face 1 = 面に沿う板（決まった向き）・MeshScale ≠ 0 = メッシュの粒の倍率（P1 VFX 第 1 段）
	FString GXgDir = TEXT("/Game/XGear/VFX/"), GXgSysPre = TEXT("NS_CC_"), GXgMatPre = TEXT("M_CC_Vfx_");   // P1 VFX 第 1 段: 第 2 の表（BuildSet2）の間だけ /Game/XGear/VFX2・NS_X1_・M_X1_   // Mesh = メッシュの粒の形（空 = SM_CC_VfxShard）   // PivotV ≥ 0 = 粒の絵の軸（長さの向きの 0〜1）= 弾の筋を粒の後ろへ伸ばす
	struct FSysDef { FString Name; TArray<FEm> Ems; bool bNeutral = false; FLinearColor Col = FLinearColor::White; };   // bNeutral = チームの色を掛けない（粒の色 Col を書く）

	// 筋（火花）= DirectionalBurst + 材「筋」
	FEm Sparks(int32 N, float L0, float L1, float V0, float V1, float Cone, float W0, float H0, float W1, float H1, float Gz)
	{
		FEm E; E.Template = TEXT("DirectionalBurst"); E.Mat = TEXT("Streak");
		E.Ov = { OI(TEXT("SpawnBurst_Instantaneous.Spawn Count"), N), OF(TEXT("InitializeParticle.Lifetime Min"), L0), OF(TEXT("InitializeParticle.Lifetime Max"), L1),
		         OF(TEXT("RandomRangeFloat001.Minimum"), V0), OF(TEXT("RandomRangeFloat001.Maximum"), V1), OF(TEXT("AddVelocity.Cone Angle"), Cone),
		         O2(TEXT("InitializeParticle.Sprite Size Min"), W0, H0), O2(TEXT("InitializeParticle.Sprite Size Max"), W1, H1),
		         O3(TEXT("GravityForce.Gravity"), 0.f, 0.f, Gz), OF(TEXT("EmitterState.Loop Duration"), L1 + 0.05f),
		         OF(TEXT("SolveForcesAndVelocity.Speed Limit"), 6000.f) };   // 雛形の上限 1000 cm/s では筋が伸びない
		return E;
	}
	// 光条（1 枚の光）= SimpleSpriteBurst + 材「光条」
	FEm Flash(float Size, float Life)
	{
		FEm E; E.Template = TEXT("SimpleSpriteBurst"); E.Mat = TEXT("Flare");
		E.Ov = { OF(TEXT("InitializeParticle.Uniform Sprite Size"), Size), OF(TEXT("InitializeParticle.Lifetime"), Life), OF(TEXT("EmitterState.Loop Duration"), Life + 0.05f) };
		return E;
	}
	// 欠片 = OmnidirectionalBurst + 材「欠片」
	FEm Shards(int32 N, float L0, float L1, float V0, float V1, float S0, float S1, float R, float Gz)
	{
		FEm E; E.Template = TEXT("OmnidirectionalBurst"); E.Mat = TEXT("Shard");
		E.Ov = { OI(TEXT("SpawnBurst_Instantaneous.Spawn Count"), N), OF(TEXT("InitializeParticle.Lifetime Min"), L0), OF(TEXT("InitializeParticle.Lifetime Max"), L1),
		         OF(TEXT("RandomRangeFloat.Minimum"), V0), OF(TEXT("RandomRangeFloat.Maximum"), V1),
		         OF(TEXT("InitializeParticle.Uniform Sprite Size Min"), S0), OF(TEXT("InitializeParticle.Uniform Sprite Size Max"), S1),
		         OF(TEXT("ShapeLocation.Sphere Radius"), R), O3(TEXT("GravityForce.Gravity"), 0.f, 0.f, Gz), OF(TEXT("EmitterState.Loop Duration"), L1 + 0.05f) };
		return E;
	}

	// ════ docs/93 P1: 半透明の筋・光条（白い結晶の前でもチームの色が残る）・メッシュの欠片・弾の帯 ════
	FEm SparksT(int32 N, float L0, float L1, float V0, float V1, float Cone, float W0, float H0, float W1, float H1, float Gz)
	{
		FEm E = Sparks(N, L0, L1, V0, V1, Cone, W0, H0, W1, H1, Gz); E.Mat = TEXT("StreakT"); return E;
	}
	FEm FlashT(float Size, float Life) { FEm E = Flash(Size, Life); E.Mat = TEXT("FlareT"); return E; }
	// メッシュの欠片 = UpwardMeshBurst（重力・回転つき）+ 欠片のメッシュ SM_CC_VfxShard + 材「ShardMesh」（不透明・光を受けない）
	FEm MeshShards(int32 N, float L0, float L1, float V0, float V1, float Cone, float S0, float S1, float Gz, float Drag)
	{
		FEm E; E.Template = TEXT("UpwardMeshBurst"); E.Mat = TEXT("ShardMesh");
		E.Ov = { OI(TEXT("SpawnBurst_Instantaneous.Spawn Count"), N), OF(TEXT("InitializeParticle.Lifetime Min"), L0), OF(TEXT("InitializeParticle.Lifetime Max"), L1),
		         OF(TEXT("RandomRangeFloat.Minimum"), V0), OF(TEXT("RandomRangeFloat.Maximum"), V1), OF(TEXT("AddVelocity.Cone Angle"), Cone),
		         OF(TEXT("InitializeParticle.Mesh Uniform Scale Min"), S0), OF(TEXT("InitializeParticle.Mesh Uniform Scale Max"), S1),
		         O3(TEXT("AddVelocity.Cone Axis"), 1.f, 0.f, 0.f),   // 吹き出す軸 = 効果の前（撃破 = 上・当たり = 面の法線・砲口 = 撃つ向き）
		         O3(TEXT("GravityForce.Gravity"), 0.f, 0.f, Gz), OF(TEXT("Drag.Drag"), Drag), OF(TEXT("EmitterState.Loop Duration"), L1 + 0.05f),
		         OF(TEXT("SolveForcesAndVelocity.Speed Limit"), 6000.f) };
		return E;
	}
	// 弾の帯 = LocationBasedRibbon（部品が動いた道に帯が残る）+ 材「Tracer」。幅 cm・尾の長さ = 弾の速さ × Life
	float GXGearTracerPivotV = 0.f;   // 絵の軸: 0 か 1 = 粒の位置が絵の端（どちらが頭かは枚で確かめた値を書く）
	// 弾の筋（速度に沿って伸びる粒 1 つ）= DirectionalBurst + 材「TracerS」。弾と同じ速さで自分で飛ぶ（部品を毎フレーム動かさない）
	//   長さ・幅 = 画に出る大きさ cm（雛形は速い粒を 幅 × 1.2・長さ × 3.3 へ伸ばす = その分を割って入れる）
	FEm TracerSprite(float SpeedCmS, float Life, float WidthCm, float LenCm)
	{
		FEm E; E.Template = TEXT("DirectionalBurst"); E.Mat = TEXT("TracerS");
		E.Ov = { OI(TEXT("SpawnBurst_Instantaneous.Spawn Count"), 1), OF(TEXT("InitializeParticle.Lifetime Min"), Life), OF(TEXT("InitializeParticle.Lifetime Max"), Life),
		         OF(TEXT("RandomRangeFloat001.Minimum"), SpeedCmS), OF(TEXT("RandomRangeFloat001.Maximum"), SpeedCmS), OF(TEXT("AddVelocity.Cone Angle"), 0.01f),
		         OF(TEXT("AddVelocity.Speed Falloff From Cone Axis"), 0.f),
		         O2(TEXT("InitializeParticle.Sprite Size Min"), WidthCm / 1.2f, LenCm / 3.3f), O2(TEXT("InitializeParticle.Sprite Size Max"), WidthCm / 1.2f, LenCm / 3.3f),
		         O3(TEXT("GravityForce.Gravity"), 0.f, 0.f, 0.f), OF(TEXT("EmitterState.Loop Duration"), Life + 0.05f),
		         OF(TEXT("SolveForcesAndVelocity.Speed Limit"), 40000.f) };
		E.PivotV = GXGearTracerPivotV;   // p208: 尾は粒の後ろへ（撃った直後は尾が砲口に付いている = 誰が撃ったかが機体と結び付く）
		return E;
	}
	// p237: 爆発のコマ送りの絵（1 枚の粒・粒の年齢でコマが進む）/ 尾の絵の弾の筋
	FEm BoomT(float Size, float Life) { FEm E = Flash(Size, Life); E.Mat = TEXT("Boom2"); return E; }   // p251: 火と煙の塊（Boom）→ 衝撃の輪（Boom2）
	FEm TracerSprite2(float SpeedCmS, float Life, float WidthCm, float LenCm) { FEm E = TracerSprite(SpeedCmS, Life, WidthCm, LenCm); E.Mat = TEXT("TracerS2"); return E; }
	// 🔴 RI1 段 1: リボンが組めるかの試し（前の回 p200 = 「1 本も描かれなかった」・その時は材にリボンの使い道の旗が無く、出し手も動かしていなかった）
	FEm Ribbon3Probe()
	{
		FEm E; E.Template = TEXT("LocationBasedRibbon"); E.Mat = TEXT("Ribbon3@N");
		E.Ov = { OF(TEXT("InitializeParticle.Ribbon Width"), 16.f), OF(TEXT("InitializeParticle.Lifetime"), 0.6f), OF(TEXT("EmitterState.Loop Duration"), 8.f) };
		return E;
	}
	[[maybe_unused]] FEm Ribbon(float WidthCm, float Life)   // 🔴 p200: この雛形の帯は 1 本も描かれなかった（記録として残す・表では使わない）
	{
		FEm E; E.Template = TEXT("LocationBasedRibbon"); E.Mat = TEXT("Tracer");
		E.Ov = { OF(TEXT("InitializeParticle.Ribbon Width"), WidthCm), OF(TEXT("InitializeParticle.Lifetime"), Life), OF(TEXT("EmitterState.Loop Duration"), 8.f) };
		return E;
	}

	TArray<FSysDef> Table()
	{
		TArray<FSysDef> T;
		auto Add = [&](const TCHAR* Name, TArray<FEm> Ems) { FSysDef D; D.Name = Name; D.Ems = MoveTemp(Ems); T.Add(MoveTemp(D)); };
		// ---- 砲口（docs/92 §6.2）: 光条 + 前へ出る筋。武器ごとに 本数・長さ・開きを変える（試合の距離 10〜60 m で読める大きさ）----
		Add(TEXT("Muzzle_Pulse"),  { Flash(170.f, 0.09f), Sparks(5, 0.07f, 0.14f, 1400.f, 2800.f, 12.f, 9.0f, 30.f, 15.0f, 60.f, 0.f) });
		Add(TEXT("Muzzle_Heavy"),  { Flash(420.f, 0.14f), Sparks(14, 0.12f, 0.26f, 1200.f, 3000.f, 26.f, 15.0f, 45.f, 27.0f, 110.f, 0.f), Shards(6, 0.35f, 0.60f, 300.f, 700.f, 12.f, 24.f, 20.f, -700.f) });
		Add(TEXT("Muzzle_Needle"), { Flash(110.f, 0.07f), Sparks(2, 0.06f, 0.10f, 3200.f, 4600.f, 3.f, 6.0f, 80.f, 9.0f, 130.f, 0.f) });
		Add(TEXT("Muzzle_Dart"),   { Flash(150.f, 0.10f), Sparks(3, 0.12f, 0.20f, 700.f, 1300.f, 42.f, 9.0f, 22.f, 15.0f, 40.f, 0.f) });
		Add(TEXT("Muzzle_Arc"),    { Flash(280.f, 0.10f), Sparks(14, 0.07f, 0.16f, 1600.f, 3400.f, 36.f, 9.0f, 28.f, 15.0f, 60.f, 0.f) });
		// ---- 当たり ----
		Add(TEXT("Hit_Pulse"),  { Flash(200.f, 0.10f), Sparks(10, 0.18f, 0.36f, 700.f, 1900.f, 60.f, 9.0f, 28.f, 18.0f, 70.f, -700.f), Shards(3, 0.35f, 0.60f, 250.f, 600.f, 10.f, 20.f, 10.f, -800.f) });
		Add(TEXT("Hit_Heavy"),  { Flash(640.f, 0.16f), Sparks(30, 0.28f, 0.60f, 1000.f, 3200.f, 85.f, 15.0f, 45.f, 27.0f, 120.f, -600.f), Shards(22, 0.60f, 1.00f, 500.f, 1400.f, 16.f, 38.f, 40.f, -800.f) });
		Add(TEXT("Hit_Needle"), { Flash(130.f, 0.08f), Sparks(3, 0.12f, 0.20f, 1100.f, 2200.f, 18.f, 6.0f, 55.f, 9.0f, 95.f, 0.f) });
		Add(TEXT("Hit_Dart"),   { Flash(180.f, 0.10f), Sparks(5, 0.14f, 0.28f, 600.f, 1500.f, 70.f, 9.0f, 22.f, 15.0f, 46.f, -500.f), Shards(8, 0.35f, 0.60f, 300.f, 800.f, 10.f, 22.f, 14.f, -800.f) });
		Add(TEXT("Hit_Arc"),    { Flash(150.f, 0.08f), Sparks(8, 0.14f, 0.28f, 1000.f, 2600.f, 75.f, 9.0f, 22.f, 15.0f, 50.f, -800.f) });
		// ---- 撃破 = 砕ける ----
		Add(TEXT("Kill"),       { Flash(950.f, 0.20f), Sparks(36, 0.35f, 0.80f, 1200.f, 3600.f, 170.f, 15.0f, 50.f, 30.0f, 140.f, -500.f), Shards(40, 0.70f, 1.40f, 600.f, 1900.f, 22.f, 60.f, 80.f, -800.f),
		                          Sparks(16, 0.50f, 0.90f, 1600.f, 4200.f, 6.f, 22.f, 220.f, 36.f, 460.f, 0.f) });   // 上へ抜ける長い光の筋（遠くからも・物陰からも見える）
		// ---- docs/93 P1 ①: 倒れる絵（xgear.CCFxP1 のビット 1）= 半透明の光条と筋 + 3D の欠片 + 昇る欠片 + 上へ抜ける筋 ----
		Add(TEXT("Kill2"),      { FlashT(700.f, 0.16f), SparksT(18, 0.28f, 0.70f, 1200.f, 3400.f, 140.f, 14.f, 24.f, 44.f, 110.f, -600.f),   // 筋 = 長短をつける・散る角を狭める（r1 = 同じ太さの棒が画面の 1/3）
		                          MeshShards(22, 1.1f, 2.0f, 500.f, 1500.f, 75.f, 0.45f, 1.10f, -980.f, 0.6f),
		                          MeshShards(12, 1.6f, 2.8f, 60.f, 260.f, 70.f, 0.16f, 0.34f, -140.f, 1.4f),   // ゆっくり漂う小さい欠片（余韻）
		                          SparksT(3, 0.50f, 0.95f, 1600.f, 4200.f, 4.f, 40.f, 120.f, 70.f, 240.f, 0.f),
		                          SparksT(10, 1.40f, 2.60f, 80.f, 320.f, 60.f, 10.f, 6.f, 18.f, 12.f, 160.f) });   // ゆっくり昇る小さい火の粉（r3 = 1.6 秒後に残る光が無い）   // 上へ抜ける筋 = 少なく太く先細り（r2 = 細い線は安い・消え際の光条は丸いぼけに見えた = やめた）
		// ---- docs/93 P1 ②: 弾の筋（ビット 2・docs/92 §6.2 の撃ち分け）= 幅 cm・尾の秒 ----
		//   速さ = XGearCCTuning の主射撃の表（m/s × 100）・寿命 = 射程 ÷ 速さ × 1.6（飛んでいる間は薄れ切らない・止まったら部品ごと消す）
		Add(TEXT("Tracer_Pulse"),  { TracerSprite(17000.f, 1.04f, 26.f, 460.f) });    // 短く明るい・間が詰まる（r1 = 太く長く味方を隠した → 細く短く）
		Add(TEXT("Tracer_Heavy"),  { TracerSprite(11000.f, 1.31f, 42.f, 460.f) });    // 太い 1 発
		Add(TEXT("Tracer_Needle"), { TracerSprite(19000.f, 0.84f, 16.f, 900.f) });   // 髪の毛ほどの長い線
		Add(TEXT("Tracer_Dart"),   { TracerSprite(9000.f, 0.14f, 24.f, 640.f) });     // 誘導ダート = 曲がる → 0.07 秒ごとに今の向きで出し直す（寿命は短い）
		Add(TEXT("Tracer_Arc"),    { TracerSprite(22000.f, 0.33f, 28.f, 150.f) });    // 短い火花の筋（6 粒）
		// ---- docs/93 P1 ②: 砲口と当たり（ビット 2）= 半透明の光条と筋 + メッシュの欠片（輪郭だけの菱形の粒をやめる）----
		Add(TEXT("Muzzle2_Pulse"),  { FlashT(76.f, 0.08f), SparksT(3, 0.05f, 0.10f, 1400.f, 2400.f, 10.f, 8.f, 12.f, 12.f, 26.f, 0.f) });
		Add(TEXT("Muzzle2_Heavy"),  { FlashT(130.f, 0.12f), SparksT(6, 0.08f, 0.18f, 1200.f, 2600.f, 20.f, 10.f, 16.f, 18.f, 40.f, 0.f), MeshShards(3, 0.40f, 0.70f, 300.f, 700.f, 40.f, 0.06f, 0.12f, -980.f, 0.6f) });
		Add(TEXT("Muzzle2_Needle"), { FlashT(50.f, 0.07f), SparksT(2, 0.05f, 0.09f, 2400.f, 3600.f, 3.f, 6.f, 20.f, 8.f, 40.f, 0.f) });
		Add(TEXT("Muzzle2_Dart"),   { FlashT(64.f, 0.09f), SparksT(3, 0.08f, 0.14f, 700.f, 1300.f, 36.f, 8.f, 12.f, 12.f, 26.f, 0.f) });
		Add(TEXT("Muzzle2_Arc"),    { FlashT(120.f, 0.09f), SparksT(6, 0.05f, 0.12f, 1600.f, 3000.f, 30.f, 8.f, 12.f, 12.f, 28.f, 0.f) });
		// 近い砲口（カメラから 12 m より近い = 自機を後ろから見る）= 小さい光条 + 前へ出る短い筋だけ（r2・r3 = 照準の所の「棘の星」）
		Add(TEXT("Muzzle2o_Pulse"),  { FlashT(34.f, 0.06f), SparksT(2, 0.05f, 0.09f, 1400.f, 2400.f, 8.f, 6.f, 10.f, 10.f, 22.f, 0.f) });
		Add(TEXT("Muzzle2o_Heavy"),  { FlashT(56.f, 0.08f), SparksT(4, 0.07f, 0.14f, 1200.f, 2600.f, 16.f, 8.f, 14.f, 14.f, 32.f, 0.f) });
		Add(TEXT("Muzzle2o_Needle"), { FlashT(26.f, 0.05f), SparksT(2, 0.05f, 0.08f, 2400.f, 3600.f, 3.f, 5.f, 16.f, 7.f, 32.f, 0.f) });
		Add(TEXT("Muzzle2o_Dart"),   { FlashT(32.f, 0.07f), SparksT(2, 0.07f, 0.12f, 700.f, 1300.f, 30.f, 6.f, 10.f, 10.f, 22.f, 0.f) });
		Add(TEXT("Muzzle2o_Arc"),    { FlashT(52.f, 0.07f), SparksT(4, 0.05f, 0.10f, 1600.f, 3000.f, 26.f, 6.f, 10.f, 10.f, 24.f, 0.f) });
		//   r1 = 閃光が相手の機体を丸ごと隠した → 光条を半分・火花と欠片で「当たった点」を見せる
		Add(TEXT("Hit2_Pulse"),  { FlashT(120.f, 0.08f), SparksT(12, 0.20f, 0.42f, 700.f, 2000.f, 75.f, 12.f, 22.f, 22.f, 60.f, -700.f), MeshShards(6, 0.50f, 0.95f, 250.f, 650.f, 65.f, 0.10f, 0.20f, -980.f, 0.6f) });
		Add(TEXT("Hit2_Heavy"),  { FlashT(320.f, 0.14f), SparksT(24, 0.30f, 0.65f, 1000.f, 3200.f, 85.f, 16.f, 28.f, 36.f, 110.f, -600.f), MeshShards(16, 0.70f, 1.30f, 500.f, 1400.f, 70.f, 0.16f, 0.38f, -980.f, 0.6f) });
		Add(TEXT("Hit2_Needle"), { FlashT(80.f, 0.07f), SparksT(6, 0.14f, 0.26f, 1100.f, 2200.f, 30.f, 8.f, 30.f, 14.f, 70.f, 0.f), MeshShards(3, 0.40f, 0.75f, 250.f, 600.f, 55.f, 0.08f, 0.14f, -980.f, 0.6f) });
		Add(TEXT("Hit2_Dart"),   { FlashT(110.f, 0.09f), SparksT(9, 0.18f, 0.34f, 600.f, 1600.f, 72.f, 12.f, 20.f, 20.f, 54.f, -500.f), MeshShards(6, 0.50f, 0.90f, 300.f, 800.f, 60.f, 0.10f, 0.20f, -980.f, 0.6f) });
		Add(TEXT("Hit2_Arc"),    { FlashT(90.f, 0.07f), SparksT(9, 0.16f, 0.30f, 1000.f, 2600.f, 75.f, 10.f, 18.f, 18.f, 50.f, -800.f), MeshShards(3, 0.40f, 0.70f, 250.f, 600.f, 60.f, 0.08f, 0.14f, -980.f, 0.6f) });
		// ---- p237（xgear.CCFxP1 のビット 16 = 素材つきの版）: 爆発のコマ送りの絵・尾の絵。かけらの粒は減らす（残骸 = 機体の部品が主役）----
		Add(TEXT("Kill3"),      { BoomT(900.f, 0.58f), BoomT(460.f, 0.34f), FlashT(520.f, 0.12f), SparksT(14, 0.28f, 0.70f, 1200.f, 3400.f, 140.f, 14.f, 24.f, 44.f, 110.f, -600.f),
		                          MeshShards(16, 1.1f, 2.0f, 500.f, 1500.f, 75.f, 0.30f, 0.70f, -980.f, 0.6f),
		                          SparksT(3, 0.50f, 0.95f, 1600.f, 4200.f, 4.f, 40.f, 120.f, 70.f, 240.f, 0.f),
		                          SparksT(10, 1.40f, 2.60f, 80.f, 320.f, 60.f, 10.f, 6.f, 18.f, 12.f, 160.f) });
		Add(TEXT("Hit3_Pulse"),  { BoomT(150.f, 0.26f), SparksT(10, 0.20f, 0.42f, 700.f, 2000.f, 75.f, 12.f, 22.f, 22.f, 60.f, -700.f), MeshShards(4, 0.50f, 0.95f, 250.f, 650.f, 65.f, 0.10f, 0.20f, -980.f, 0.6f) });
		Add(TEXT("Hit3_Heavy"),  { BoomT(420.f, 0.42f), FlashT(220.f, 0.10f), SparksT(20, 0.30f, 0.65f, 1000.f, 3200.f, 85.f, 16.f, 28.f, 36.f, 110.f, -600.f), MeshShards(12, 0.70f, 1.30f, 500.f, 1400.f, 70.f, 0.16f, 0.38f, -980.f, 0.6f) });
		Add(TEXT("Hit3_Needle"), { BoomT(90.f, 0.20f), SparksT(6, 0.14f, 0.26f, 1100.f, 2200.f, 30.f, 8.f, 30.f, 14.f, 70.f, 0.f), MeshShards(2, 0.40f, 0.75f, 250.f, 600.f, 55.f, 0.08f, 0.14f, -980.f, 0.6f) });
		Add(TEXT("Hit3_Dart"),   { BoomT(140.f, 0.26f), SparksT(8, 0.18f, 0.34f, 600.f, 1600.f, 72.f, 12.f, 20.f, 20.f, 54.f, -500.f), MeshShards(4, 0.50f, 0.90f, 300.f, 800.f, 60.f, 0.10f, 0.20f, -980.f, 0.6f) });
		Add(TEXT("Hit3_Arc"),    { BoomT(110.f, 0.22f), SparksT(8, 0.16f, 0.30f, 1000.f, 2600.f, 75.f, 10.f, 18.f, 18.f, 50.f, -800.f), MeshShards(2, 0.40f, 0.70f, 250.f, 600.f, 60.f, 0.08f, 0.14f, -980.f, 0.6f) });
		Add(TEXT("Tracer3_Pulse"),  { TracerSprite2(17000.f, 1.04f, 30.f, 480.f) });
		Add(TEXT("Tracer3_Heavy"),  { TracerSprite2(11000.f, 1.31f, 50.f, 500.f) });
		Add(TEXT("Tracer3_Needle"), { TracerSprite2(19000.f, 0.84f, 18.f, 900.f) });
		Add(TEXT("Tracer3_Dart"),   { TracerSprite2(9000.f, 0.14f, 28.f, 640.f) });
		Add(TEXT("Tracer3_Arc"),    { TracerSprite2(22000.f, 0.33f, 32.f, 160.f) });
		// ---- 状態 4 つ（docs/92 §2 の色・機体の上に 0.4 秒ごとに出す）----
		auto AddN = [&](const TCHAR* Name, const FLinearColor& C, TArray<FEm> Ems) { FSysDef D; D.Name = Name; D.Ems = MoveTemp(Ems); D.bNeutral = true; D.Col = C; T.Add(MoveTemp(D)); };
		AddN(TEXT("Status_Stun"),  FLinearColor(1.f, 0.78f, 0.28f), { Flash(150.f, 0.10f), Sparks(6, 0.18f, 0.30f, 300.f, 800.f, 60.f, 6.f, 26.f, 10.f, 50.f, 0.f) });
		AddN(TEXT("Status_Slow"),  FLinearColor(0.55f, 0.85f, 1.0f), { Shards(5, 0.50f, 0.80f, 60.f, 160.f, 10.f, 20.f, 130.f, -900.f) });
		AddN(TEXT("Status_Seal"),  FLinearColor(0.72f, 0.52f, 1.0f), { Flash(220.f, 0.14f), Shards(6, 0.40f, 0.70f, 150.f, 300.f, 10.f, 18.f, 150.f, 0.f) });
		AddN(TEXT("Status_Break"), FLinearColor(1.f, 0.52f, 0.30f), { Shards(7, 0.40f, 0.70f, 250.f, 600.f, 10.f, 22.f, 70.f, -800.f), Sparks(5, 0.15f, 0.30f, 400.f, 900.f, 80.f, 6.f, 22.f, 10.f, 40.f, -500.f) });
		// ---- 区画が出た瞬間（半径 14 m の大きさで作る・実行時に半径で拡大）----
		AddN(TEXT("Field_Heal"),   FLinearColor(0.35f, 0.95f, 0.55f), { Flash(520.f, 0.25f), Shards(26, 0.80f, 1.40f, 200.f, 500.f, 14.f, 30.f, 1300.f, 320.f) });   // 上へ昇る
		AddN(TEXT("Field_Anchor"), FLinearColor(1.f, 0.78f, 0.28f), { Flash(520.f, 0.25f), Shards(26, 0.80f, 1.40f, 100.f, 300.f, 14.f, 30.f, 1500.f, -900.f) });   // 下へ落ちる
		Add(TEXT("Field_Canopy"), { Flash(620.f, 0.25f), Shards(30, 0.60f, 1.00f, 300.f, 700.f, 16.f, 34.f, 850.f, -300.f) });
		// ---- スキルを使った瞬間の光（チームの色）----
		Add(TEXT("Cast"), { Flash(280.f, 0.14f), Sparks(10, 0.15f, 0.30f, 500.f, 1300.f, 170.f, 6.f, 26.f, 10.f, 50.f, 0.f) });
		// ---- p251（Ric 2026-11-23「破片は薄くして透明感」）: メッシュの欠片を薄い半透明の剥片へ ----
		//   既定の版の撃破と当たり（Kill2・Hit2_*）= 写し Kill2g・Hit2g_*（xgear.CCFxShard 1 で読む・前の物は消さない）/ 素材つきの版（Kill3・Hit3_*）= その場で替える（候補の版）
		{
			auto Glass = [](FSysDef& D) { for (FEm& E : D.Ems) { if (E.Mat == TEXT("ShardMesh")) { E.Mat = TEXT("ShardGlass"); E.Mesh = TEXT("SM_CC_VfxShard2"); } } };
			TArray<FSysDef> More;
			for (FSysDef& D : T)
			{
				if (D.Name == TEXT("Kill3") || D.Name.StartsWith(TEXT("Hit3_"))) { Glass(D); }
				else if (D.Name == TEXT("Kill2") || D.Name.StartsWith(TEXT("Hit2_")))
				{
					FSysDef G = D;
					G.Name = D.Name.Replace(TEXT("Kill2"), TEXT("Kill2g")).Replace(TEXT("Hit2_"), TEXT("Hit2g_"));
					Glass(G);
					More.Add(MoveTemp(G));
				}
			}
			T.Append(MoveTemp(More));
		}
		return T;
	}

	int32 SetIn(FNiagaraParameterStore& S, const FString& Full, const FOv& O)
	{
		TArray<FNiagaraVariable> Ps;
		S.GetParameters(Ps);
		int32 N = 0;
		for (const FNiagaraVariable& V : Ps)
		{
			if (V.GetName().ToString() != Full) { continue; }
			const FNiagaraTypeDefinition& T = V.GetType();
			if (T == FNiagaraTypeDefinition::GetFloatDef() && O.Type == 0) { S.SetParameterValue<float>(O.A, V); ++N; }
			else if (T == FNiagaraTypeDefinition::GetIntDef() && O.Type == 1) { S.SetParameterValue<int32>(FMath::RoundToInt(O.A), V); ++N; }
			else if (T == FNiagaraTypeDefinition::GetVec2Def() && O.Type == 2) { S.SetParameterValue<FVector2f>(FVector2f(O.A, O.B), V); ++N; }
			else if (T == FNiagaraTypeDefinition::GetVec3Def() && O.Type == 3) { S.SetParameterValue<FVector3f>(FVector3f(O.A, O.B, O.C), V); ++N; }
			else if (T == FNiagaraTypeDefinition::GetColorDef() && O.Type == 4) { S.SetParameterValue<FLinearColor>(FLinearColor(O.A, O.B, O.C, O.D), V); ++N; }
		}
		return N;
	}

	bool BuildOne(const FSysDef& D, const TCHAR* Team, FString& Line)
	{
		const FString Name = FString::Printf(TEXT("%s%s_%s"), *GXgSysPre, *D.Name, Team);
		const FString PkgName = GXgDir + Name;
		UPackage* Pkg = CreatePackage(*PkgName);
		UNiagaraSystem* Sys = NewObject<UNiagaraSystem>(Pkg, *Name, RF_Public | RF_Standalone | RF_Transactional);
		UNiagaraSystemFactoryNew::InitializeSystem(Sys, true);
		int32 NSet = 0, NMiss = 0;
		FString Miss;
		for (const FEm& E : D.Ems)
		{
			UNiagaraEmitter* Tm = LoadTemplate(*E.Template);
			if (!Tm) { Line = FString::Printf(TEXT("🔴 %s: 雛形 %s が無い"), *Name, *E.Template); return false; }
			const FGuid Id = FNiagaraEditorUtilities::AddEmitterToSystem(*Sys, *Tm, Tm->GetExposedVersion().VersionGuid);
			FNiagaraEmitterHandle* Hd = nullptr;
			for (FNiagaraEmitterHandle& H : Sys->GetEmitterHandles()) { if (H.GetId() == Id) { Hd = &H; } }
			FVersionedNiagaraEmitterData* Dt = Hd ? Hd->GetEmitterData() : nullptr;
			if (!Dt) { Line = FString::Printf(TEXT("🔴 %s: エミッタ %s を足せない"), *Name, *E.Template); return false; }
			// docs/93 P1 ②: 弾の帯 = 世界の座標に粒を残す（部品に付いて動くと、帯の長さが 0 になる）
			if (E.Template == TEXT("LocationBasedRibbon"))
			{
				UE_LOG(LogTemp, Warning, TEXT("[CC-VFXB] %s: 帯のエミッタの座標 = %s → 世界"), *Name, Dt->bLocalSpace ? TEXT("部品（局所）") : TEXT("世界"));
				Dt->bLocalSpace = false;
			}
			if (E.bLocal) { Dt->bLocalSpace = true; }   // P1 VFX 第 1 段: 砲口の光 = 撃った機体と一緒に動く
			if (E.Off.Num() > 0)
			{
				// 雛形の部品を切る（下見 c2: 雛形は板を年齢で縮めていた = 閃光が小さく・等速に縮んだ）。名前は雛形ごとに 1 回ログへ出す
				int32 NOff = 0;
				FString Names;
				if (UNiagaraScriptSource* Src = Cast<UNiagaraScriptSource>(Dt->GraphSource))
				{
					if (Src->NodeGraph)
					{
						TArray<UNiagaraNodeFunctionCall*> Fns;
						Src->NodeGraph->GetNodesOfClass<UNiagaraNodeFunctionCall>(Fns);
						for (UNiagaraNodeFunctionCall* Fn : Fns)
						{
							if (!Fn) { continue; }
							const FString Nm = Fn->GetFunctionName();
							Names += TEXT(" ") + Nm;
							if (E.Off.Contains(Nm)) { FNiagaraStackGraphUtilities::SetModuleIsEnabled(*Fn, false); ++NOff; }
						}
					}
				}
				static TSet<FString> Logged;
				if (!Logged.Contains(E.Template)) { Logged.Add(E.Template); UE_LOG(LogTemp, Warning, TEXT("[CC-VFXB] 雛形 %s の部品:%s"), *E.Template, *Names); }
				if (NOff == 0) { Line = FString::Printf(TEXT("🔴 %s: 切る部品が 1 つも当たらない（%s・在る部品:%s）"), *Name, *E.Template, *Names); return false; }
			}
			const FString Pre = TEXT("Constants.") + Hd->GetName().ToString() + TEXT(".");
			TArray<UNiagaraScript*> Scripts = { Dt->SpawnScriptProps.Script, Dt->UpdateScriptProps.Script, Dt->EmitterSpawnScriptProps.Script, Dt->EmitterUpdateScriptProps.Script,
			                                    Sys->GetSystemSpawnScript(), Sys->GetSystemUpdateScript() };
			TArray<FOv> Ovs = E.Ov;
			if (D.bNeutral) { FOv Oc; Oc.Key = TEXT("InitializeParticle.Color"); Oc.Type = 4; Oc.A = D.Col.R; Oc.B = D.Col.G; Oc.C = D.Col.B; Oc.D = 1.f; Ovs.Add(Oc); }   // 中立の色 = 粒の色を書く
			for (const FOv& O : Ovs)
			{
				int32 N = 0;
				for (UNiagaraScript* Sc : Scripts) { if (Sc) { N += SetIn(Sc->RapidIterationParameters, Pre + O.Key, O); } }
				if (N > 0) { ++NSet; } else { ++NMiss; Miss += FString::Printf(TEXT(" %s%s"), *Pre, *O.Key); }
			}
			// 描き手の材（/Game/XGear/VFX/M_CC_Vfx_<形>_<A|F>）
			// P1 VFX 第 1 段: "名前@N" = 中立の材・"#フルの名前" = 前の置き場の材（チームの後ろだけ足す）
			FString MatBase = E.Mat; const TCHAR* MatTeam = Team; FString MatDir = GXgDir, MatPre = GXgMatPre;
			if (MatBase.EndsWith(TEXT("@N"))) { MatBase.LeftChopInline(2); MatTeam = TEXT("N"); }
			if (MatBase.StartsWith(TEXT("^"))) { MatBase.RightChopInline(1); MatPre = TEXT("M_X1_"); }   // 素材の回: "^名前" = 前の回の材（/Game/XGear/VFX2/M_X1_<名前>）をそのまま使う
			if (MatBase.StartsWith(TEXT("#"))) { MatBase.RightChopInline(1); MatDir = TEXT("/Game/XGear/VFX/"); MatPre = TEXT(""); if (FCString::Strcmp(MatTeam, TEXT("N")) == 0) { MatTeam = TEXT("A"); } }
			const FString MatName = FString::Printf(TEXT("%s%s_%s"), *MatPre, *MatBase, MatTeam);
			const FString MatPath = MatDir + MatName + TEXT(".") + MatName;
			UMaterialInterface* Mat = LoadObject<UMaterialInterface>(nullptr, *MatPath);
			if (!Mat) { Line = FString::Printf(TEXT("🔴 %s: 材が無い %s"), *Name, *MatPath); return false; }
			int32 NR = 0;
			for (UNiagaraRendererProperties* R : Dt->GetRenderers())
			{
				if (UNiagaraSpriteRendererProperties* Sp = Cast<UNiagaraSpriteRendererProperties>(R))
				{
					Sp->Material = Mat;
					if (E.PivotV >= 0.f) { Sp->PivotInUVSpace = FVector2D(0.5, E.PivotV); }
					if (E.Face == 1) { Sp->FacingMode = ENiagaraSpriteFacingMode::CustomFacingVector; Sp->Alignment = ENiagaraSpriteAlignment::CustomAlignment; }
					if (E.Face == 3) { Sp->FacingMode = ENiagaraSpriteFacingMode::FaceCamera; Sp->Alignment = ENiagaraSpriteAlignment::Unaligned; }   // 弾の頭: 飛ぶ向きへ寝かせない（カメラへ向く板のまま飛ぶ）
					++NR;
				}
				else if (UNiagaraRibbonRendererProperties* Rb = Cast<UNiagaraRibbonRendererProperties>(R))
				{
					Rb->Material = Mat;
					Rb->UV0Settings.bEnablePerParticleUOverride = false;
					Rb->UV0Settings.DistributionMode = ENiagaraRibbonUVDistributionMode::ScaledUniformly;   // 帯の全長で U = 0 → 1（材が両端を細く薄くする）
					++NR;
				}
				else if (UNiagaraMeshRendererProperties* Mr = Cast<UNiagaraMeshRendererProperties>(R))
				{
					const FString MeshName = E.Mesh.IsEmpty() ? FString(TEXT("SM_CC_VfxShard")) : E.Mesh;   // p251
					UStaticMesh* Sm = LoadObject<UStaticMesh>(nullptr, *(GXgDir + MeshName + TEXT(".") + MeshName), nullptr, LOAD_NoWarn | LOAD_Quiet);
					if (!Sm) { Sm = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/XGear/VFX/%s.%s"), *MeshName, *MeshName)); }
					if (!Sm) { Line = FString::Printf(TEXT("🔴 %s: 欠片のメッシュ %s が無い"), *Name, *MeshName); return false; }
					if (Mr->Meshes.Num() == 0) { Mr->Meshes.AddDefaulted(); }
					Mr->Meshes[0].Mesh = Sm;
					Mr->Meshes[0].Scale = !E.MeshScale.IsZero() ? E.MeshScale : (E.Mesh.IsEmpty() ? FVector(1.0, 1.0, 1.0) : FVector(1.5, 1.0, 1.0));   // p251b: 薄い剥片 = 幅を 1.5 倍（34 cm）
					if (E.Face == 2) { Mr->FacingMode = ENiagaraMeshFacingMode::Velocity; }
					Mr->bOverrideMaterials = true;
					Mr->OverrideMaterials.SetNum(1);
					Mr->OverrideMaterials[0].ExplicitMat = Mat;
					++NR;
				}
			}
			if (NR == 0) { Line = FString::Printf(TEXT("🔴 %s: 材を替える描き手が無い（%s）"), *Name, *E.Template); return false; }
		}
		if (NMiss > 0) { Line = FString::Printf(TEXT("🔴 %s: 欄が当たらない %d 個:%s"), *Name, NMiss, *Miss); return false; }
		if ((GXgSysPre == TEXT("NS_X1_") || GXgSysPre == TEXT("NS_X2_")) && !Name.Contains(TEXT("Tracer_")))
		{
			// 🔴 固定の境界: 面に貼る板（輪・跡・波紋）は粒が 1 つで、境界が面のすぐ上の点になる = 面に隠れたと判定されて描かれない回が在った（r2: 同じ版の 2 本の撮影で、壁の波紋が片方だけ写らなかった）
			const float Rb = (Name.Contains(TEXT("Kill_")) || Name.Contains(TEXT("Break_"))) ? 1800.f : 1200.f;
			Sys->bFixedBounds = true;
			// 場の効果（Fd_）= 拠点の結晶の陰から上へ伸びる = 境界を広く・高く（陰に入った根元だけで丸ごと消されない）
			if (Name.Contains(TEXT("Fd_"))) { Sys->SetFixedBounds(FBox(FVector(-9000.f, -9000.f, -500.f), FVector(9000.f, 9000.f, 30000.f))); }
			else { Sys->SetFixedBounds(FBox(FVector(-Rb), FVector(Rb))); }
		}
		Sys->RequestCompile(true);
		Sys->WaitForCompilationComplete(true, false);
		const bool bOk = Sys->IsValid();
		FAssetRegistryModule::AssetCreated(Sys);
		Pkg->MarkPackageDirty();
		Line = FString::Printf(TEXT("%s %s: エミッタ %d・書いた欄 %d・コンパイル %s"), bOk ? TEXT("✅") : TEXT("🔴"), *Name, D.Ems.Num(), NSet, bOk ? TEXT("通った") : TEXT("落ちた"));
		return bOk;
	}
}

// docs/93 P1: 結晶の欠片のメッシュ（六角柱のかけら = 片方は尖った先・片方は斜めに折れた面・22 面・面ごとに頂点を分ける = 面が平らに光る）。長さ 100 cm（Z）・幅 33 × 22 cm
static bool XGearBuildShardMesh(FString& Line)
{
	const FString Name = TEXT("SM_CC_VfxShard");
	// p236d: 形が変わらない資産 = 在って面の数が合っていれば建て直さない（建て直して保存する時に、描画の資源の放し忘れで落ちた）
	if (UStaticMesh* Old = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/XGear/VFX/SM_CC_VfxShard.SM_CC_VfxShard"), nullptr, LOAD_NoWarn | LOAD_Quiet))
	{
		if (Old->GetNumTriangles(0) == 22)
		{
			const FBoxSphereBounds Bo = Old->GetBounds();
			Line = FString::Printf(TEXT("✅ SM_CC_VfxShard: 面 22・外形 %.0f × %.0f × %.0f cm（在る物を使った = 建て直さない）"), Bo.BoxExtent.X * 2.f, Bo.BoxExtent.Y * 2.f, Bo.BoxExtent.Z * 2.f);
			return true;
		}
	}
	UPackage* Pkg = CreatePackage(*(FString(TEXT("/Game/XGear/VFX/")) + Name));
	UStaticMesh* SM = FindObject<UStaticMesh>(Pkg, *Name);   // p236c: 在る物は描画の資源を放して待ってから建て直す（上から作り直すと落ちた）
	if (SM) { SM->ReleaseResources(); SM->ReleaseResourcesFence.Wait(); SM->GetStaticMaterials().Reset(); }
	else { SM = NewObject<UStaticMesh>(Pkg, *Name, RF_Public | RF_Standalone | RF_Transactional); }
	FMeshDescription MD;
	FStaticMeshAttributes At(MD);
	At.Register();
	// r1 = 「切り紙の菱形」→ 六角の両錐（12 面・帯の高さと半径を不ぞろいに）= どの向きから見ても面が 3 つ以上見える
	// r3 = 細長い両錐は、どの向きでも菱形の輪郭 = 切り紙に見えた → 六角柱のかけら（0〜5 = 先の側の輪・6〜11 = 折れた側の輪〔斜め〕・12 = 先）
	const FVector3f P[13] = { FVector3f(17.f, 0.f, 22.f), FVector3f(8.f, 11.f, 26.f), FVector3f(-9.f, 10.f, 20.f), FVector3f(-16.f, -1.f, 24.f), FVector3f(-8.f, -11.f, 18.f), FVector3f(9.f, -10.f, 23.f),
	                          FVector3f(15.f, 0.f, -34.f), FVector3f(7.f, 10.f, -30.f), FVector3f(-8.f, 9.f, -38.f), FVector3f(-14.f, -1.f, -46.f), FVector3f(-7.f, -10.f, -50.f), FVector3f(8.f, -9.f, -42.f),
	                          FVector3f(3.f, -2.f, 50.f) };
	TVertexAttributesRef<FVector3f> Pos = At.GetVertexPositions();
	TVertexInstanceAttributesRef<FVector3f> Nr = At.GetVertexInstanceNormals();
	TVertexInstanceAttributesRef<FVector2f> Uv = At.GetVertexInstanceUVs();
	const FPolygonGroupID PG = MD.CreatePolygonGroup();
	At.GetPolygonGroupMaterialSlotNames()[PG] = TEXT("Shard");
	int32 NTri = 0;
	auto Tri = [&](int32 a, int32 b, int32 c)
	{
		FVector3f N = FVector3f::CrossProduct(P[b] - P[a], P[c] - P[a]).GetSafeNormal();
		const FVector3f Ctr = (P[a] + P[b] + P[c]) / 3.f;
		int32 Idx[3] = { a, b, c };
		if (FVector3f::DotProduct(N, Ctr) < 0.f) { N = -N; }
		else { Idx[1] = c; Idx[2] = b; }   // 表 = 時計回り（UE）
		TArray<FVertexInstanceID> Ids;
		for (int32 k = 0; k < 3; ++k)
		{
			const FVertexID V = MD.CreateVertex();
			Pos[V] = P[Idx[k]];
			const FVertexInstanceID I = MD.CreateVertexInstance(V);
			Nr[I] = N;
			Uv.Set(I, 0, FVector2f(k == 1 ? 1.f : 0.f, k == 2 ? 1.f : 0.f));
			Ids.Add(I);
		}
		MD.CreatePolygon(PG, Ids);
		++NTri;
	};
	for (int32 k = 0; k < 6; ++k)
	{
		const int32 t0 = k, t1 = (k + 1) % 6, b0 = 6 + k, b1 = 6 + (k + 1) % 6;
		Tri(b0, b1, t1); Tri(b0, t1, t0);   // 柱の側面
		Tri(12, t0, t1);                    // 先
	}
	for (int32 k = 1; k < 5; ++k) { Tri(6, 6 + k, 7 + k); }   // 折れた面（斜め）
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
	Line = FString::Printf(TEXT("%s SM_CC_VfxShard: 面 %d・外形 %.0f × %.0f × %.0f cm"), bOk ? TEXT("✅") : TEXT("🔴"), NTri, B.BoxExtent.X * 2.f, B.BoxExtent.Y * 2.f, B.BoxExtent.Z * 2.f);
	return bOk && NTri == 22;
}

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

	int32 GXgTexReused = 0, GXgTexStale = 0;
	UTexture2D* XgMakeTex(const TCHAR* Name, int32 W, int32 H, const TArray<FColor>& Px)
	{
		// p242: 在る絵の元の画素が同じなら触らない（同じ名前で作り直して保存すると落ちた）。違えば作らずに返す = 工程の側が古い絵を消してから作り直す
		const FString Path = FString::Printf(TEXT("/Game/XGear/VFX/%s.%s"), Name, Name);
		if (UTexture2D* Old = LoadObject<UTexture2D>(nullptr, *Path, nullptr, LOAD_NoWarn | LOAD_Quiet))
		{
			TArray64<uint8> OldPx;
			const int64 Bytes = int64(W) * int64(H) * 4;
			const bool bSame = Old->Source.IsValid() && Old->Source.GetSizeX() == W && Old->Source.GetSizeY() == H && Old->Source.GetFormat() == TSF_BGRA8
			                   && Old->Source.GetMipData(OldPx, 0) && OldPx.Num() == Bytes && FMemory::Memcmp(OldPx.GetData(), Px.GetData(), Bytes) == 0;
			if (bSame) { ++GXgTexReused; return Old; }
			++GXgTexStale;
			return nullptr;
		}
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

	// ②' p251: 衝撃の輪の絵（8 × 8・1 コマ 128 px）= 結晶が砕ける: 切り子の多角形の輪が広がる・内側の切り子の面（濃い色）が割れ目の線を残して消える・輪の外の縁だけ細く白い。
	//    R = 輪の外の縁（白）・G = 輪と切り子の面の体・B = 割れ目の線・A = 不透明度。火と煙の塊（白い芯）は白い盤面で沈んだ = 濃い色の面と線で読ませる
	bool XgBuildBoom2(FString& Line)
	{
		const int32 N = 8, Cell = 128, W = N * Cell;
		const float Nf = 13.f, TwoPi = 6.2831853f;   // p251b: 11 → 13 面
		TArray<FColor> Px;
		Px.SetNumUninitialized(W * W);
		double SumA = 0.0;
		int32 NEdge = 0;
		for (int32 Fi = 0; Fi < N * N; ++Fi)
		{
			const float F = float(Fi) / float(N * N - 1);
			const float R = FMath::Lerp(0.10f, 0.74f, 1.f - FMath::Pow(1.f - F, 2.4f));
			const float Fo = 1.f - XgSs(0.72f, 1.f, F);   // p251b: 消え始めを遅く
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
					const float Rk = R * (0.62f + 0.62f * H1);                                             // p251b: 面ごとの半径の差を大きく = とげのある星形（前 0.80〜1.10 = 箱に見えた）
					const float Wd = FMath::Lerp(0.110f, 0.045f, F) * (0.7f + 0.6f * H2v);   // p251b: 輪を太く
					const float Ring = 1.f - XgSs(Wd * 0.5f, Wd, FMath::Abs(Poly - Rk));
					const float Lead = 1.f - XgSs(0.f, Wd * 0.40f, FMath::Abs(Poly - (Rk + Wd * 0.55f)));
					const float In = 1.f - XgSs(Rk - Wd, Rk, Poly);                                        // 輪の内側
					const float Hollow = FMath::Lerp(1.f, XgSs(0.25f, 0.95f, Poly / FMath::Max(Rk, 0.01f)), XgSs(0.0f, 0.28f, F));   // 進むほど真ん中が抜ける（p251b: 早く）
					const float Body = In * FMath::Pow(1.f - F, 1.7f) * (0.18f + 0.50f * H2v) * Hollow;   // p251b: 塗りを薄く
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
				const float A = FMath::Clamp(Band * Streak * Fall * 1.25f, 0.f, 1.f) * XgSs(0.f, 0.03f, L);   // p236b: 頭の先は 0 から立ち上げる（縁に画素を残さない）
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
			// p241: 在る部品 7 個の三角形の和が元と同じ = 建て直さない（在る物を同じ名前で建て直して保存すると落ちた）
			{
				int32 NOld = 0, TriOld = 0;
				for (int32 s = 0; s < K; ++s)
				{
					const FString Pn = FString::Printf(TEXT("/Game/XGear/VFX/SM_CC_Part_%s_%d.SM_CC_Part_%s_%d"), *Role, s, *Role, s);
					if (UStaticMesh* Old = LoadObject<UStaticMesh>(nullptr, *Pn, nullptr, LOAD_NoWarn | LOAD_Quiet)) { ++NOld; TriOld += Old->GetNumTriangles(0); }
				}
				if (NOld == K && TriOld == Tris.Num())
				{
					Rep += FString::Printf(TEXT("✅ 部品 %s: 在る %d 個を使った（三角形の和 %d = 元 %s と同じ・建て直さない）\n"), *Role, K, TriOld, *Src->GetName());
					NMade += K;
					continue;
				}
				if (NOld > 0)
				{
					Rep += FString::Printf(TEXT("🔴 部品 %s: 古い部品を消してから（在る %d 個・三角形の和 %d ≠ 元 %d）\n"), *Role, NOld, TriOld, Tris.Num());
					++OutNg;
					continue;
				}
			}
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
				UStaticMesh* SM = FindObject<UStaticMesh>(Pkg, *Name);   // p236c: 在る物は描画の資源を放して待ってから建て直す
				if (SM) { SM->ReleaseResources(); SM->ReleaseResourcesFence.Wait(); SM->GetStaticMaterials().Reset(); SM->Sockets.Reset(); }
				else { SM = NewObject<UStaticMesh>(Pkg, *Name, RF_Public | RF_Standalone | RF_Transactional); }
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
	GXgTexReused = 0; GXgTexStale = 0;
	const bool b1 = XgBuildBoom(L1);
	const bool b2 = XgBuildTail(L2);
	Rep += L1 + TEXT("\n") + L2 + TEXT("\n");
	{
		FString L3;
		if (!XgBuildBoom2(L3)) { ++Ng; }   // p251
		Rep += L3 + TEXT("\n");
	}
	Rep += FString::Printf(TEXT("%s 絵: 在る物をそのまま使った %d 枚・%s\n"), GXgTexStale == 0 ? TEXT("✅") : TEXT("🔴"), GXgTexReused,
	                       GXgTexStale == 0 ? TEXT("作り直しが要る 0 枚") : *FString::Printf(TEXT("古い絵を消してから（画素が違う %d 枚）"), GXgTexStale));
	if (!b1) { ++Ng; }
	if (!b2) { ++Ng; }
	const int32 NParts = XgBuildParts(Rep, Ng);
	FAssetCompilingManager::Get().FinishAllCompilation();   // p236d
	FlushRenderingCommands();
	return FString::Printf(TEXT("%s 素材: 絵 2・部品 %d・落ちた %d\n"), Ng == 0 && NParts > 0 ? TEXT("OK") : TEXT("NG"), NParts, Ng) + Rep;
}

FString UXGearCCVfxBuild::BuildAll()
{
	int32 NOk = 0, NNg = 0;
	FString Rep;
	{
		FString Line;
		const bool bOk = XGearBuildShardMesh(Line);
		UE_LOG(LogTemp, Warning, TEXT("[CC-VFXB] %s"), *Line);
		Rep += Line + TEXT("\n");
		if (!bOk) { ++NNg; }
	}
	{
		FString Line;   // p251: 薄い剥片
		const bool bOk = XGearBuildShardMesh2(Line);
		UE_LOG(LogTemp, Warning, TEXT("[CC-VFXB] %s"), *Line);
		Rep += Line + TEXT("\n");
		if (!bOk) { ++NNg; }
	}
	for (const FSysDef& D : Table())
	{
		TArray<const TCHAR*> Teams;
		if (D.bNeutral) { Teams.Add(TEXT("N")); } else { Teams.Add(TEXT("A")); Teams.Add(TEXT("F")); }
		for (const TCHAR* Team : Teams)
		{
			FString Line;
			const bool bOk = BuildOne(D, Team, Line);
			UE_LOG(LogTemp, Warning, TEXT("[CC-VFXB] %s"), *Line);
			Rep += Line + TEXT("\n");
			bOk ? ++NOk : ++NNg;
		}
	}
	FAssetCompilingManager::Get().FinishAllCompilation();   // p236d: 保存の前に流し切る
	FlushRenderingCommands();
	return FString::Printf(TEXT("%s 作った %d・落ちた %d\n"), NNg == 0 && NOk > 0 ? TEXT("OK") : TEXT("NG"), NOk, NNg) + Rep;
}


// ════ P1 VFX 第 1 段（docs/78 §5z-8・§5z-9・Ric 2026-12-03）: 第 2 の表 = /Game/XGear/VFX2 の NS_X1_*（前の表 /Game/XGear/VFX は触らない）════
//   動きの曲線は材の中（粒の年齢）で持つ = ここは「いつ・どこへ・何枚」だけ。材 = tools/vfx/x1_shaders.py → tools/ue/30_build_cc_vfx2.py。
//   材の名前の後ろの "@N" = 中立の材（チームの色を読まない）。"#" で始まる材 = 前の置き場の材をそのまま使う（フルの名前）。
namespace
{
	FEm X1Stagger(FEm E, float Delay, float Prob = 1.f)
	{
		if (Delay > 0.f) { E.Ov.Add(OF(TEXT("SpawnBurst_Instantaneous.Spawn Time"), Delay)); for (FOv& O : E.Ov) { if (O.Key == TEXT("EmitterState.Loop Duration")) { O.A += Delay; } } }
		if (Prob < 1.f) { E.Ov.Add(OF(TEXT("SpawnBurst_Instantaneous.Spawn Probability"), Prob)); }
		return E;
	}
	// 止まった板（カメラへ向く・粒ごとに回る）= OmnidirectionalBurst を速さ 0 で使う
	FEm X1Card(const TCHAR* Mat, int32 N, float S0, float S1, float L0, float L1, float Rad = 0.f, float Delay = 0.f, float Prob = 1.f)
	{
		FEm E; E.Template = TEXT("OmnidirectionalBurst"); E.Mat = Mat;
		E.Ov = { OI(TEXT("SpawnBurst_Instantaneous.Spawn Count"), N), OF(TEXT("InitializeParticle.Lifetime Min"), L0), OF(TEXT("InitializeParticle.Lifetime Max"), L1),
		         OF(TEXT("RandomRangeFloat.Minimum"), 0.f), OF(TEXT("RandomRangeFloat.Maximum"), 0.f),
		         OF(TEXT("InitializeParticle.Uniform Sprite Size Min"), S0), OF(TEXT("InitializeParticle.Uniform Sprite Size Max"), S1),
		         OF(TEXT("ShapeLocation.Sphere Radius"), Rad), O3(TEXT("GravityForce.Gravity"), 0.f, 0.f, 0.f), OF(TEXT("EmitterState.Loop Duration"), L1 + 0.05f) };
		E.Off = { TEXT("ScaleSpriteSize"), TEXT("ScaleColor") };
		return X1Stagger(E, Delay, Prob);
	}
	// ゆっくり動く板（塵）= 同じ雛形に速さと上向きの力
	FEm X1Puff(const TCHAR* Mat, int32 N, float S0, float S1, float L0, float L1, float Rad, float V0, float V1, float Gz, float Delay = 0.f)
	{
		FEm E = X1Card(Mat, N, S0, S1, L0, L1, Rad);
		for (FOv& O : E.Ov) { if (O.Key == TEXT("RandomRangeFloat.Minimum")) { O.A = V0; } else if (O.Key == TEXT("RandomRangeFloat.Maximum")) { O.A = V1; } else if (O.Key == TEXT("GravityForce.Gravity")) { O.C = Gz; } }
		return X1Stagger(E, Delay);
	}
	FEm X1Sparks(const TCHAR* Mat, int32 N, float L0, float L1, float V0, float V1, float Cone, float W0, float H0, float W1, float H1, float Gz, float Delay = 0.f)
	{
		FEm E = Sparks(N, L0, L1, V0, V1, Cone, W0, H0, W1, H1, Gz); E.Mat = Mat;
		E.Off = { TEXT("ScaleSpriteSize"), TEXT("ScaleColor") };
		E.Ov.Add(O2(TEXT("ScaleSpriteSizeBySpeed.Max Scale Factor"), 1.1f, 2.0f));   // 雛形は速い粒を長さ 3.3 倍まで伸ばす = 同じ太さの長い棒になった（コマ送り zk）
		return X1Stagger(E, Delay);
	}
	// 砲口の光の舌（速度に沿う板・砲口から前へ伸びる = 絵の軸を粒の位置に）。速さは向きを決めるためだけ = 大きさは速さで変えない
	FEm X1Tongue(const TCHAR* Mat, int32 N, float Life, float Cone, float W, float Len, float Delay = 0.f)
	{
		FEm E; E.Template = TEXT("DirectionalBurst"); E.Mat = Mat;
		E.Ov = { OI(TEXT("SpawnBurst_Instantaneous.Spawn Count"), N), OF(TEXT("InitializeParticle.Lifetime Min"), Life * 0.85f), OF(TEXT("InitializeParticle.Lifetime Max"), Life),
		         OF(TEXT("RandomRangeFloat001.Minimum"), 60.f), OF(TEXT("RandomRangeFloat001.Maximum"), 60.f), OF(TEXT("AddVelocity.Cone Angle"), FMath::Max(Cone, 0.01f)),
		         OF(TEXT("AddVelocity.Speed Falloff From Cone Axis"), 0.f),
		         O2(TEXT("InitializeParticle.Sprite Size Min"), W * 0.85f, Len * 0.80f), O2(TEXT("InitializeParticle.Sprite Size Max"), W, Len),
		         O2(TEXT("ScaleSpriteSizeBySpeed.Min Scale Factor"), 1.f, 1.f), O2(TEXT("ScaleSpriteSizeBySpeed.Max Scale Factor"), 1.f, 1.f),
		         O3(TEXT("GravityForce.Gravity"), 0.f, 0.f, 0.f), OF(TEXT("EmitterState.Loop Duration"), Life + 0.05f) };
		E.PivotV = 1.f;
		E.Off = { TEXT("ScaleSpriteSize"), TEXT("ScaleColor"), TEXT("ScaleSpriteSizeBySpeed") };
		return X1Stagger(E, Delay);
	}
	// 面に沿う板（メッシュの粒 1 枚・効果の前の軸 = 面の法線）= 光の跡・衝撃の輪・波紋
	FEm X1Quad(const TCHAR* Mat, float SizeCm, float Life, float Delay = 0.f, float LiftCm = 3.f)
	{
		FEm E; E.Template = TEXT("UpwardMeshBurst"); E.Mat = Mat; E.Mesh = TEXT("SM_X1_Quad"); E.MeshScale = FVector(1.0, 1.0, 1.0);
		E.bLocal = true;   // 部品の座標 = 板の向きが効果の向き（面の法線）に付く（世界の座標だと板が立ったままだった = 下見 p1）
		E.Off = { TEXT("ScaleMeshSize"), TEXT("ScaleColor"), TEXT("UpdateMeshOrientation"), TEXT("InitialMeshOrientation") };   // 下見 c5: 雛形の「最初の向き」は粒ごとに乱数 = 同じ見本が撮るたびに寝たり立ったりした
		E.Face = 2;   // 板の +X を粒の速度の向き（= 効果の前の軸 = 面の法線）へ。下見 c3: 部品の座標にしただけでは板が立ったままだった
		E.Ov = { OI(TEXT("SpawnBurst_Instantaneous.Spawn Count"), 1), OF(TEXT("InitializeParticle.Lifetime Min"), Life), OF(TEXT("InitializeParticle.Lifetime Max"), Life),
		         OF(TEXT("RandomRangeFloat.Minimum"), 4.f), OF(TEXT("RandomRangeFloat.Maximum"), 4.f), OF(TEXT("AddVelocity.Cone Angle"), 0.01f),   // 速さ 4 cm/s = 板の向きを決めるためだけ（下）
		         OF(TEXT("InitializeParticle.Mesh Uniform Scale Min"), SizeCm / 100.f), OF(TEXT("InitializeParticle.Mesh Uniform Scale Max"), SizeCm / 100.f),
		         O3(TEXT("InitializeParticle.Position Offset"), LiftCm, 0.f, 0.f),
		         O3(TEXT("AddVelocity.Cone Axis"), 1.f, 0.f, 0.f), O3(TEXT("GravityForce.Gravity"), 0.f, 0.f, 0.f), OF(TEXT("Drag.Drag"), 0.f),
		         O3(TEXT("RandomRangeVector.Minimum"), 0.f, 0.f, 0.f), O3(TEXT("RandomRangeVector.Maximum"), 0.f, 0.f, 0.f),
		         O3(TEXT("InitialMeshOrientation.Rotation"), 0.f, 0.f, 0.f), OF(TEXT("UpdateMeshOrientation.Rotation Rate"), 0.f),
		         OF(TEXT("EmitterState.Loop Duration"), Life + 0.05f) };
		return X1Stagger(E, Delay);
	}
	FEm X1Mesh(const TCHAR* Mat, const TCHAR* Mesh, const FVector& Sc, int32 N, float L0, float L1, float V0, float V1, float Cone, float S0, float S1, float Gz, float Drag, float Delay = 0.f)
	{
		FEm E = MeshShards(N, L0, L1, V0, V1, Cone, S0, S1, Gz, Drag); E.Mat = Mat; E.Mesh = Mesh; E.MeshScale = Sc;
		return X1Stagger(E, Delay);
	}
	FEm X1Tracer(const TCHAR* Mat, float SpeedCmS, float Life, float WidthCm, float LenCm) { FEm E = TracerSprite(SpeedCmS, Life, WidthCm, LenCm); E.Mat = Mat; return E; }
	// 弾の頭（カメラへ向く板・弾と同じ速さで飛ぶ）。幅 × 高さ cm
	FEm X1Head(const TCHAR* Mat, float SpeedCmS, float Life, float WCm, float HCm) { FEm E = TracerSprite(SpeedCmS, Life, WCm, HCm); E.Mat = Mat; E.Face = 3; E.PivotV = 0.5f; return E; }

	TArray<FSysDef> Table2()
	{
		TArray<FSysDef> T;
		auto Add = [&](const TCHAR* Name, TArray<FEm> Ems) { FSysDef D; D.Name = Name; D.Ems = MoveTemp(Ems); T.Add(MoveTemp(D)); };
		const FVector ChipSc(1.5, 1.2, 0.55), SlivSc(1.5, 1.0, 1.0), KSliv(2.7, 0.62, 1.0);   // KSliv = 撃破と割れた壁の剥片（細長い = 楕円の円盤に見えない・r1）
		const TCHAR* GlassT = TEXT("#M_CC_Vfx_ShardGlass");   // チームの色の薄い剥片（前の置き場の材）
		// ---- 技術の下見（最初のビルド）: 面に沿う板 2 通り・年齢で動く材・帯 ----
		Add(TEXT("Probe_Quad"),  { X1Quad(TEXT("RingH"), 300.f, 1.2f), X1Quad(TEXT("MarkStone@N"), 200.f, 1.2f, 0.f, 6.f) });
		{ FSysDef D; D.Name = TEXT("Probe_Face"); FEm E = X1Card(TEXT("RingH"), 1, 300.f, 300.f, 1.2f, 1.2f); E.Face = 1; D.Ems = { E }; T.Add(MoveTemp(D)); }
		{ FSysDef D; D.Name = TEXT("Probe_Q2"); D.Ems = { X1Quad(TEXT("RingH"), 300.f, 1.2f, 0.03f) }; T.Add(MoveTemp(D)); }   // 速度の向き + 遅れ
		{ FSysDef D; D.Name = TEXT("Probe_Q3"); FEm E = X1Quad(TEXT("RingH"), 300.f, 1.2f); E.Face = 0; D.Ems = { E }; T.Add(MoveTemp(D)); }   // 既定の向き・遅れなし
		{ FSysDef D; D.Name = TEXT("Probe_Q4"); FEm E = X1Quad(TEXT("RingH"), 300.f, 1.2f, 0.03f); E.Face = 0; D.Ems = { E }; T.Add(MoveTemp(D)); }   // 既定の向き + 遅れ
		{ FSysDef D; D.Name = TEXT("Probe_QuadI"); FEm E = X1Quad(TEXT("RingH"), 300.f, 1.2f); E.Face = 0; E.Off.Add(TEXT("InitialMeshOrientation")); D.Ems = { E }; T.Add(MoveTemp(D)); }   // 比べ: 向きの部品を切って既定の向き
		Add(TEXT("Probe_Card"),  { X1Card(TEXT("BurstH"), 1, 300.f, 300.f, 1.2f, 1.2f), X1Puff(TEXT("DustStone@N"), 3, 160.f, 260.f, 1.2f, 1.2f, 60.f, 20.f, 60.f, 30.f) });
		Add(TEXT("Probe_Dir"),   { X1Tongue(TEXT("Tongue"), 3, 1.2f, 25.f, 60.f, 240.f), X1Sparks(TEXT("Spark"), 8, 0.8f, 1.2f, 300.f, 900.f, 50.f, 10.f, 40.f, 16.f, 90.f, -300.f) });
		// ---- 発射の光（100〜180 ms）: 舌 + 小さい十字 + 火花。武器ごとに本数・長さ・開き ----
		auto Muz = [&](const TCHAR* Name, float K)
		{
			const FString P = Name;
			Add(*(P + TEXT("Pulse")),  { X1Tongue(TEXT("Tongue"), 2, 0.11f, 7.f, 26.f * K, 120.f * K), X1Tongue(TEXT("Tongue"), 2, 0.10f, 82.f, 16.f * K, 70.f * K, 0.01f), X1Card(TEXT("BurstMz"), 1, 78.f, 92.f, 0.08f, 0.09f), X1Sparks(TEXT("Spark"), 2, 0.06f, 0.11f, 1400.f, 2400.f, 9.f, 6.f, 14.f * K, 9.f, 28.f * K, 0.f, 0.02f) });
			Add(*(P + TEXT("Heavy")),  { X1Tongue(TEXT("Tongue"), 1, 0.16f, 0.f, 78.f * K, 250.f * K), X1Tongue(TEXT("Tongue"), 6, 0.14f, 84.f, 40.f * K, 170.f * K, 0.02f), X1Card(TEXT("BurstMz"), 1, 132.f, 152.f, 0.10f, 0.11f),
			                             X1Sparks(TEXT("Spark"), 7, 0.10f, 0.22f, 1200.f, 2800.f, 22.f, 9.f, 20.f * K, 14.f, 48.f * K, 0.f, 0.03f), X1Puff(TEXT("DustDark@N"), 2, 70.f * K, 110.f * K, 0.30f, 0.40f, 12.f, 40.f, 110.f, 20.f, 0.04f) });
			Add(*(P + TEXT("Needle")), { X1Tongue(TEXT("Tongue"), 1, 0.10f, 0.f, 15.f * K, 210.f * K), X1Card(TEXT("BurstMz"), 1, 56.f, 66.f, 0.08f, 0.08f) });
			Add(*(P + TEXT("Dart")),   { X1Tongue(TEXT("Tongue"), 3, 0.13f, 20.f, 22.f * K, 86.f * K), X1Tongue(TEXT("Tongue"), 2, 0.11f, 82.f, 16.f * K, 64.f * K, 0.01f), X1Card(TEXT("BurstMz"), 1, 70.f, 84.f, 0.08f, 0.09f), X1Sparks(TEXT("Spark"), 3, 0.08f, 0.14f, 700.f, 1300.f, 34.f, 6.f, 12.f * K, 9.f, 24.f * K, 0.f, 0.02f) });
			Add(*(P + TEXT("Arc")),    { X1Tongue(TEXT("Tongue"), 7, 0.11f, 60.f, 20.f * K, 96.f * K), X1Card(TEXT("BurstMz"), 1, 90.f, 106.f, 0.08f, 0.09f), X1Sparks(TEXT("Spark"), 6, 0.06f, 0.13f, 1600.f, 3000.f, 30.f, 6.f, 12.f * K, 9.f, 26.f * K, 0.f, 0.02f) });
		};
		Muz(TEXT("Muzzle_"), 1.f);
		Muz(TEXT("MuzzleO_"), 0.8f);   // カメラから 12 m より近い砲口（自機を後ろから見る）= 半分
		for (FSysDef& D : T) { if (D.Name.StartsWith(TEXT("Muzzle"))) { for (FEm& E : D.Ems) { E.bLocal = true; } } }
		Muz(TEXT("MuzzleW_"), 0.8f);   // 比べ: 世界の座標のまま（部品の座標の版が描かれない = r2 の下見）
		// ---- 弾の姿（速さ = 主射撃の表・寿命 = 射程 ÷ 速さ × 1.6）----
		Add(TEXT("Tracer_Pulse"),  { X1Tracer(TEXT("TrPulse"), 17000.f, 1.04f, 30.f, 560.f), X1Head(TEXT("TrHead"), 17000.f, 1.04f, 30.f, 46.f) });
		Add(TEXT("Tracer_Heavy"),  { X1Tracer(TEXT("TrHeavy"), 11000.f, 1.31f, 52.f, 760.f), X1Head(TEXT("TrHeadW"), 11000.f, 1.31f, 70.f, 88.f) });
		Add(TEXT("Tracer_Needle"), { X1Tracer(TEXT("TrNeedle"), 19000.f, 0.84f, 22.f, 900.f), X1Head(TEXT("TrHead"), 19000.f, 0.84f, 18.f, 34.f) });
		Add(TEXT("Tracer_Dart"),   { X1Tracer(TEXT("TrDart"), 9000.f, 0.14f, 46.f, 460.f), X1Head(TEXT("TrHead"), 9000.f, 0.14f, 34.f, 50.f) });
		Add(TEXT("Tracer_Arc"),    { X1Tracer(TEXT("TrArc"), 22000.f, 0.33f, 46.f, 240.f) });
		// ---- 着弾: 面（石・結晶・機体・守りの面）× 重さ（S = ニードルと散弾の 1 粒・L = パルス砲とダート・H = 重砲）----
		//   主 = 閃光（チームの色・80〜150 ms）/ 副 = 火花・欠片・塵（面の素材の色）/ 地 = 面に貼る光の跡・漂う塵
		Add(TEXT("Hit_Stone_S"), { X1Card(TEXT("BurstL"), 1, 58.f, 72.f, 0.10f, 0.11f), X1Sparks(TEXT("SparkW@N"), 3, 0.14f, 0.26f, 600.f, 1500.f, 60.f, 5.f, 18.f, 8.f, 40.f, -900.f, 0.02f), X1Mesh(TEXT("Chip@N"), TEXT("SM_CC_VfxShard"), ChipSc, 2, 0.40f, 0.70f, 250.f, 600.f, 55.f, 0.05f, 0.10f, -2400.f, 0.22f, 0.02f), X1Quad(TEXT("MarkStone@N"), 64.f, 0.50f) });
		Add(TEXT("Hit_Stone_L"), { X1Card(TEXT("BurstL"), 1, 100.f, 126.f, 0.13f, 0.14f), X1Sparks(TEXT("SparkW@N"), 7, 0.18f, 0.34f, 600.f, 1700.f, 65.f, 5.f, 26.f, 9.f, 60.f, -900.f, 0.02f),
		                           X1Sparks(TEXT("Spark"), 4, 0.14f, 0.26f, 800.f, 1900.f, 50.f, 6.f, 22.f, 10.f, 50.f, -500.f, 0.02f),
		                           X1Mesh(TEXT("Chip@N"), TEXT("SM_CC_VfxShard"), ChipSc, 4, 0.50f, 0.90f, 250.f, 650.f, 60.f, 0.05f, 0.11f, -2400.f, 0.22f, 0.03f),
		                           X1Quad(TEXT("MarkStone@N"), 124.f, 0.75f), X1Puff(TEXT("DustStone@N"), 2, 90.f, 150.f, 0.55f, 0.80f, 16.f, 20.f, 70.f, 40.f, 0.03f) });
		Add(TEXT("Hit_Stone_H"), { X1Card(TEXT("BurstH"), 1, 330.f, 380.f, 0.16f, 0.17f), X1Quad(TEXT("RingH"), 470.f, 0.30f, 0.f, 5.f),
		                           X1Sparks(TEXT("SparkW@N"), 16, 0.28f, 0.60f, 900.f, 3000.f, 80.f, 8.f, 36.f, 14.f, 100.f, -700.f, 0.02f), X1Sparks(TEXT("Spark"), 10, 0.22f, 0.46f, 1000.f, 2800.f, 70.f, 8.f, 30.f, 14.f, 80.f, -400.f, 0.03f),
		                           X1Mesh(TEXT("Chip@N"), TEXT("SM_CC_VfxShard"), ChipSc, 14, 0.70f, 1.30f, 450.f, 1300.f, 70.f, 0.14f, 0.34f, -2400.f, 0.22f, 0.04f),
		                           X1Quad(TEXT("MarkStone@N"), 330.f, 1.00f), X1Puff(TEXT("DustStone@N"), 3, 180.f, 300.f, 0.80f, 1.20f, 60.f, 40.f, 130.f, 60.f, 0.05f) });
		Add(TEXT("Hit_Crys_S"),  { X1Card(TEXT("BurstL"), 1, 54.f, 66.f, 0.09f, 0.10f), X1Sparks(TEXT("SparkC@N"), 3, 0.12f, 0.22f, 700.f, 1700.f, 55.f, 5.f, 18.f, 8.f, 40.f, -600.f, 0.02f), X1Quad(TEXT("MarkCrys@N"), 70.f, 0.45f) });
		Add(TEXT("Hit_Crys_L"),  { X1Card(TEXT("BurstL"), 1, 92.f, 116.f, 0.12f, 0.13f), X1Card(TEXT("BurstC@N"), 2, 60.f, 110.f, 0.14f, 0.20f, 26.f, 0.02f),
		                           X1Sparks(TEXT("SparkC@N"), 6, 0.14f, 0.28f, 800.f, 2000.f, 60.f, 5.f, 24.f, 9.f, 56.f, -600.f, 0.02f),
		                           X1Mesh(TEXT("Sliver@N"), TEXT("SM_CC_VfxShard2"), SlivSc, 6, 0.40f, 0.75f, 350.f, 900.f, 65.f, 0.07f, 0.16f, -2400.f, 0.18f, 0.02f),
		                           X1Quad(TEXT("MarkCrys@N"), 130.f, 0.65f) });
		Add(TEXT("Hit_Crys_H"),  { X1Card(TEXT("BurstH"), 1, 310.f, 350.f, 0.15f, 0.16f), X1Quad(TEXT("RingH"), 470.f, 0.28f, 0.f, 5.f), X1Card(TEXT("BurstC@N"), 5, 120.f, 240.f, 0.16f, 0.26f, 110.f, 0.02f),
		                           X1Sparks(TEXT("SparkC@N"), 14, 0.20f, 0.44f, 1000.f, 3000.f, 75.f, 7.f, 32.f, 12.f, 90.f, -500.f, 0.02f), X1Sparks(TEXT("Spark"), 8, 0.20f, 0.40f, 1000.f, 2800.f, 70.f, 8.f, 30.f, 14.f, 80.f, -400.f, 0.03f),
		                           X1Mesh(TEXT("Sliver@N"), TEXT("SM_CC_VfxShard2"), SlivSc, 16, 0.60f, 1.10f, 500.f, 1500.f, 70.f, 0.10f, 0.26f, -2400.f, 0.18f, 0.03f),
		                           X1Quad(TEXT("MarkCrys@N"), 330.f, 0.90f) });
		Add(TEXT("Hit_Hull_S"),  { X1Card(TEXT("BurstHull"), 1, 92.f, 132.f, 0.10f, 0.11f, 9.f), X1Sparks(TEXT("SparkW@N"), 4, 0.12f, 0.24f, 900.f, 2200.f, 60.f, 5.f, 20.f, 8.f, 46.f, -700.f, 0.02f) });
		Add(TEXT("Hit_Hull_L"),  { X1Card(TEXT("BurstHull"), 1, 136.f, 190.f, 0.12f, 0.13f, 11.f), X1Sparks(TEXT("SparkW@N"), 9, 0.16f, 0.32f, 900.f, 2400.f, 70.f, 6.f, 26.f, 10.f, 64.f, -700.f, 0.02f),
		                           X1Sparks(TEXT("Spark"), 4, 0.14f, 0.26f, 800.f, 2000.f, 50.f, 6.f, 22.f, 10.f, 50.f, -400.f, 0.03f),
		                           X1Mesh(TEXT("ChipM@N"), TEXT("SM_CC_VfxShard"), ChipSc, 3, 0.45f, 0.80f, 300.f, 800.f, 60.f, 0.04f, 0.09f, -2400.f, 0.22f, 0.03f) });
		Add(TEXT("Hit_Hull_H"),  { X1Card(TEXT("BurstH"), 1, 250.f, 280.f, 0.14f, 0.15f), X1Card(TEXT("BurstHull"), 1, 100.f, 150.f, 0.11f, 0.14f, 50.f, 0.04f),
		                           X1Mesh(TEXT("Shard"), TEXT("SM_X1_Shard"), FVector(1.0, 1.0, 1.0), 7, 0.30f, 0.55f, 400.f, 1100.f, 75.f, 0.16f, 0.40f, -1500.f, 0.9f, 0.02f),
		                           X1Sparks(TEXT("SparkW@N"), 10, 0.16f, 0.34f, 800.f, 2000.f, 85.f, 5.f, 26.f, 8.f, 70.f, -900.f, 0.02f), X1Sparks(TEXT("Spark"), 14, 0.18f, 0.38f, 900.f, 2200.f, 75.f, 7.f, 28.f, 12.f, 74.f, -700.f, 0.03f),
		                           X1Mesh(TEXT("ChipM@N"), TEXT("SM_CC_VfxShard"), ChipSc, 8, 0.60f, 1.10f, 450.f, 1300.f, 70.f, 0.06f, 0.15f, -2400.f, 0.22f, 0.04f),
		                           X1Card(TEXT("BurstC@N"), 2, 50.f, 90.f, 0.14f, 0.20f, 60.f, 0.10f, 0.8f) });
		// 守りの面（ディフェンダーの壁・天蓋・バリア）: 閃光は撃った側の色・波紋は守りの面の持ち主の色（別の効果で出す）
		Add(TEXT("Hit_Shield_S"), { X1Card(TEXT("BurstL"), 1, 50.f, 62.f, 0.09f, 0.10f), X1Sparks(TEXT("Spark"), 2, 0.10f, 0.18f, 600.f, 1400.f, 70.f, 5.f, 16.f, 8.f, 34.f, 0.f, 0.02f) });
		Add(TEXT("Hit_Shield_L"), { X1Card(TEXT("BurstL"), 1, 84.f, 104.f, 0.11f, 0.12f), X1Sparks(TEXT("Spark"), 5, 0.12f, 0.24f, 700.f, 1700.f, 75.f, 6.f, 20.f, 9.f, 46.f, 0.f, 0.02f) });
		Add(TEXT("Hit_Shield_H"), { X1Card(TEXT("BurstH"), 1, 280.f, 320.f, 0.14f, 0.15f), X1Sparks(TEXT("Spark"), 14, 0.18f, 0.40f, 900.f, 2600.f, 80.f, 8.f, 30.f, 13.f, 80.f, 0.f, 0.02f) });
		Add(TEXT("Ripple_S"), { X1Quad(TEXT("Ripple"), 130.f, 0.26f, 0.f, 4.f) });
		Add(TEXT("Ripple_L"), { X1Quad(TEXT("Ripple"), 200.f, 0.30f, 0.f, 4.f) });
		Add(TEXT("Ripple_H"), { X1Quad(TEXT("Ripple"), 380.f, 0.36f, 0.f, 4.f) });
		// ---- 撃破（600〜1200 ms の見せ場）: 砕ける瞬間（C++ が溜めの 60 ms の後に出す）→ 余韻 ----
		Add(TEXT("Kill_Burst"), { X1Card(TEXT("BurstK"), 1, 980.f, 1060.f, 0.30f, 0.32f), X1Card(TEXT("BurstC@N"), 5, 60.f, 130.f, 0.16f, 0.26f, 170.f, 0.30f, 0.8f), X1Card(TEXT("BurstC@N"), 3, 50.f, 100.f, 0.16f, 0.24f, 150.f, 0.55f, 0.8f),
		                          X1Puff(TEXT("DustDark@N"), 2, 160.f, 240.f, 0.90f, 1.30f, 80.f, 30.f, 90.f, 110.f, 0.30f),
		                          X1Card(TEXT("BurstL"), 4, 50.f, 110.f, 0.20f, 0.34f, 150.f, 0.42f, 0.85f), X1Card(TEXT("BurstL"), 3, 40.f, 90.f, 0.20f, 0.30f, 130.f, 0.70f, 0.85f),
		                          X1Sparks(TEXT("Spark"), 14, 0.22f, 0.55f, 900.f, 2600.f, 150.f, 9.f, 18.f, 20.f, 64.f, -700.f, 0.02f), X1Sparks(TEXT("SparkW@N"), 10, 0.20f, 0.46f, 800.f, 2400.f, 150.f, 7.f, 18.f, 13.f, 54.f, -900.f, 0.03f),
		                          X1Mesh(TEXT("Shard"), TEXT("SM_X1_Shard"), FVector(1.0, 1.0, 1.0), 26, 0.6f, 1.0f, 500.f, 1500.f, 80.f, 0.40f, 1.05f, -1500.f, 0.9f, 0.02f),
		                          X1Mesh(TEXT("ChipM@N"), TEXT("SM_CC_VfxShard"), ChipSc, 8, 0.9f, 1.5f, 450.f, 1300.f, 75.f, 0.10f, 0.24f, -2400.f, 0.22f, 0.04f),
		                          X1Puff(TEXT("DustDark@N"), 3, 300.f, 480.f, 0.90f, 1.40f, 110.f, 40.f, 140.f, 70.f, 0.06f),
		                          X1Sparks(TEXT("Spark"), 16, 0.80f, 1.40f, 90.f, 320.f, 70.f, 9.f, 26.f, 15.f, 46.f, 170.f, 0.16f),
		                          X1Quad(TEXT("MarkTeam"), 520.f, 1.20f, 0.f) });
		Add(TEXT("Kill_Charge"), { X1Card(TEXT("Charge"), 1, 400.f, 430.f, 0.09f, 0.09f) });   // 溜め（90 ms）: 光の刃が中心へ吸い込まれる
		// ---- 割れた（重い一撃）: ディフェンダーの壁の節・天蓋 = 持ち主の色の結晶が砕ける ----
		Add(TEXT("Break_Wall"),   { X1Card(TEXT("BurstH"), 1, 300.f, 340.f, 0.16f, 0.17f), X1Card(TEXT("BurstC@N"), 3, 140.f, 260.f, 0.16f, 0.24f, 90.f, 0.02f),
		                             X1Mesh(TEXT("Shard"), TEXT("SM_X1_Shard"), FVector(1.0, 1.0, 1.0), 22, 0.6f, 1.0f, 500.f, 1500.f, 85.f, 0.45f, 1.10f, -1500.f, 0.9f, 0.02f),
		                             X1Sparks(TEXT("SparkC@N"), 14, 0.20f, 0.44f, 1000.f, 3000.f, 85.f, 7.f, 32.f, 12.f, 90.f, -500.f, 0.02f),
		                             X1Mesh(TEXT("Shard"), TEXT("SM_X1_Shard"), FVector(1.0, 1.0, 1.0), 12, 0.5f, 0.9f, 250.f, 800.f, 88.f, 0.25f, 0.60f, -1500.f, 0.9f, 0.06f) });
		Add(TEXT("Break_Canopy"), { X1Card(TEXT("BurstK"), 1, 700.f, 760.f, 0.24f, 0.26f), X1Quad(TEXT("RingK"), 1860.f, 0.60f, 0.f, 8.f),
		                             X1Mesh(TEXT("Shard"), TEXT("SM_X1_Shard"), FVector(1.0, 1.0, 1.0), 36, 0.7f, 1.2f, 700.f, 2000.f, 88.f, 0.50f, 1.30f, -1500.f, 0.9f, 0.02f),
		                             X1Sparks(TEXT("Spark"), 20, 0.26f, 0.60f, 1200.f, 3400.f, 88.f, 10.f, 30.f, 22.f, 110.f, -500.f, 0.02f),
		                             X1Puff(TEXT("DustStone@N"), 4, 300.f, 460.f, 0.90f, 1.30f, 300.f, 30.f, 110.f, 40.f, 0.05f) });
		// ════ 第 2 段: スキルと奥の手（出した瞬間・docs/78 §5z-9）。形の言葉は第 1 段と同じ（刃の閃光・割れる輪・六角の波・薄い欠片）。半径は規則の数（XGearCCTuning.h）に合わせて作る ════
		const FVector Sh1(1.0, 1.0, 1.0);
		// 区画（床に貼る板 = 効果の前の軸が上）
		Add(TEXT("Sk_Heal"),    { X1Card(TEXT("Charge"), 1, 240.f, 260.f, 0.08f, 0.08f), X1Quad(TEXT("RingT"), 2800.f, 0.55f, 0.07f, 6.f), X1Tongue(TEXT("TongueS"), 7, 0.40f, 14.f, 34.f, 420.f, 0.04f), X1Card(TEXT("BurstC@N"), 10, 60.f, 130.f, 0.22f, 0.40f, 1100.f, 0.06f, 0.9f), X1Card(TEXT("BurstL"), 1, 260.f, 300.f, 0.16f, 0.18f) });   // リカバリーフィールド（半径 14 m）
		Add(TEXT("Sk_Anchor"),  { X1Card(TEXT("Charge"), 1, 280.f, 300.f, 0.08f, 0.08f), X1Quad(TEXT("RingT"), 3200.f, 0.50f, 0.07f, 6.f), X1Tongue(TEXT("TongueS"), 9, 0.34f, 26.f, 64.f, 560.f, 0.08f), X1Card(TEXT("BurstS"), 1, 300.f, 340.f, 0.16f, 0.18f, 0.f, 0.07f),
		                          X1Mesh(TEXT("Shard"), TEXT("SM_X1_Shard"), Sh1, 14, 0.5f, 0.9f, 300.f, 900.f, 30.f, 0.40f, 0.90f, -2400.f, 0.3f, 0.03f) });   // アンカーフィールド（16 m）= 杭が刺さる
		Add(TEXT("Sk_Canopy"),  { X1Card(TEXT("Charge"), 1, 260.f, 280.f, 0.08f, 0.08f), X1Tongue(TEXT("TongueS"), 10, 0.30f, 76.f, 44.f, 300.f, 0.04f), X1Quad(TEXT("RingT"), 1800.f, 0.45f, 0.04f, 6.f), X1Card(TEXT("BurstC@N"), 6, 80.f, 160.f, 0.18f, 0.30f, 700.f, 0.05f, 0.9f) });   // 結晶の天蓋（9 m）
		Add(TEXT("Sk_Ray_Mark"), { X1Quad(TEXT("RingT"), 1500.f, 0.60f, 0.f, 6.f), X1Quad(TEXT("RingT"), 1500.f, 0.50f, 0.95f, 6.f) });   // サテライトレイの前触れ（7 m・1.5 秒の溜めの頭と終わり際の吸い込み）
		Add(TEXT("Sk_Ray_Strike"), { X1Tongue(TEXT("TongueS"), 1, 0.30f, 0.f, 260.f, 5200.f), X1Tongue(TEXT("TongueS"), 3, 0.24f, 3.f, 90.f, 3600.f, 0.03f), X1Tongue(TEXT("TongueS"), 10, 0.26f, 66.f, 70.f, 600.f, 0.03f), X1Card(TEXT("BurstS"), 1, 460.f, 520.f, 0.24f, 0.26f),
		                             X1Quad(TEXT("RingT"), 1700.f, 0.45f, 0.02f, 6.f), X1Quad(TEXT("MarkStone@N"), 520.f, 1.60f, 0.f),
		                             X1Mesh(TEXT("Shard"), TEXT("SM_X1_Shard"), Sh1, 32, 0.45f, 0.8f, 700.f, 2200.f, 80.f, 0.35f, 0.85f, -1500.f, 0.9f, 0.03f),
		                             X1Mesh(TEXT("Chip@N"), TEXT("SM_CC_VfxShard"), ChipSc, 16, 0.7f, 1.3f, 500.f, 1500.f, 70.f, 0.16f, 0.36f, -2400.f, 0.22f, 0.04f),
		                             X1Sparks(TEXT("Spark"), 20, 0.24f, 0.56f, 1000.f, 3000.f, 80.f, 9.f, 30.f, 18.f, 90.f, -600.f, 0.02f), X1Puff(TEXT("DustStone@N"), 4, 260.f, 420.f, 0.90f, 1.30f, 200.f, 30.f, 120.f, 60.f, 0.06f),
		                             X1Card(TEXT("BurstL"), 5, 60.f, 130.f, 0.20f, 0.34f, 420.f, 0.45f, 0.85f) });
		Add(TEXT("Sk_Impact"),  { X1Card(TEXT("Charge"), 1, 300.f, 320.f, 0.08f, 0.08f), X1Tongue(TEXT("TongueS"), 14, 0.28f, 78.f, 60.f, 380.f, 0.07f), X1Quad(TEXT("RingT"), 2800.f, 0.48f, 0.07f, 6.f), X1Card(TEXT("BurstS"), 1, 340.f, 380.f, 0.20f, 0.22f, 0.f, 0.07f),
		                          X1Mesh(TEXT("Shard"), TEXT("SM_X1_Shard"), Sh1, 30, 0.35f, 0.65f, 900.f, 2400.f, 84.f, 0.30f, 0.75f, -1500.f, 0.9f, 0.08f),
		                          X1Sparks(TEXT("Spark"), 22, 0.22f, 0.50f, 1200.f, 3200.f, 88.f, 9.f, 28.f, 18.f, 90.f, -500.f, 0.08f), X1Puff(TEXT("DustStone@N"), 5, 240.f, 380.f, 0.80f, 1.20f, 500.f, 30.f, 110.f, 50.f, 0.10f) });   // ゲートインパクト（14 m）
		Add(TEXT("Sk_Pulse"),   { X1Card(TEXT("Charge"), 1, 240.f, 260.f, 0.08f, 0.08f), X1Sparks(TEXT("Spark"), 26, 0.20f, 0.45f, 1800.f, 4200.f, 88.f, 6.f, 40.f, 10.f, 120.f, 0.f, 0.08f), X1Quad(TEXT("RingT"), 3200.f, 0.55f, 0.08f, 6.f), X1Quad(TEXT("RingT"), 1700.f, 0.45f, 0.18f, 6.f), X1Card(TEXT("BurstS"), 1, 260.f, 300.f, 0.14f, 0.16f, 0.f, 0.07f), X1Sparks(TEXT("SparkC@N"), 16, 0.18f, 0.40f, 1200.f, 3200.f, 88.f, 6.f, 30.f, 10.f, 80.f, 0.f, 0.02f) });   // ジャミングパルス（16 m）
		Add(TEXT("Sk_Road"),    { X1Sparks(TEXT("Spark"), 30, 0.30f, 0.62f, 3600.f, 7200.f, 7.f, 10.f, 60.f, 20.f, 240.f, 0.f, 0.02f), X1Card(TEXT("BurstS"), 1, 240.f, 280.f, 0.14f, 0.16f) });   // 道（長さ 32 m）= 筋が道の向きへ走る
		// 壁（効果の前の軸 = 壁の向き）: 床から結晶が突き上がる
		Add(TEXT("Sk_Wall"),    { X1Tongue(TEXT("TongueS"), 8, 0.30f, 24.f, 84.f, 540.f, 0.36f), X1Card(TEXT("BurstC@N"), 5, 120.f, 240.f, 0.18f, 0.28f, 500.f, 0.36f, 0.9f), X1Card(TEXT("BurstS"), 1, 420.f, 460.f, 0.18f, 0.20f, 0.f, 0.36f),
		                          X1Mesh(TEXT("Shard"), TEXT("SM_X1_Shard"), Sh1, 18, 0.5f, 0.9f, 500.f, 1500.f, 86.f, 0.35f, 0.90f, -1500.f, 0.9f, 0.38f),
		                          X1Sparks(TEXT("SparkC@N"), 12, 0.16f, 0.36f, 300.f, 900.f, 88.f, 5.f, 20.f, 9.f, 50.f, 0.f, 0.02f) });   // 0〜0.36 秒 = 床に細かい火花（溜め）→ 突き上がる
		// 機体に付く物（カメラへ向く板が主）
		Add(TEXT("Sk_Barrier"), { X1Card(TEXT("BurstL"), 1, 200.f, 230.f, 0.12f, 0.14f), X1Sparks(TEXT("Spark"), 8, 0.12f, 0.26f, 500.f, 1400.f, 88.f, 5.f, 18.f, 9.f, 44.f, 0.f, 0.02f) });
		Add(TEXT("Sk_Cloak"),   { X1Quad(TEXT("RingS"), 460.f, 0.30f, 0.f, 60.f), X1Card(TEXT("BurstC@N"), 5, 40.f, 110.f, 0.14f, 0.26f, 90.f, 0.f, 0.9f), X1Mesh(TEXT("Sliver@N"), TEXT("SM_CC_VfxShard2"), SlivSc, 8, 0.30f, 0.55f, 200.f, 600.f, 180.f, 0.06f, 0.14f, -600.f, 0.5f, 0.02f) });
		Add(TEXT("Sk_Break"),   { X1Card(TEXT("BurstHull"), 1, 200.f, 230.f, 0.12f, 0.14f), X1Mesh(TEXT("ChipM@N"), TEXT("SM_CC_VfxShard"), ChipSc, 9, 0.5f, 0.9f, 350.f, 1000.f, 180.f, 0.06f, 0.14f, -2400.f, 0.22f, 0.03f),
		                          X1Sparks(TEXT("SparkW@N"), 10, 0.16f, 0.34f, 800.f, 2000.f, 180.f, 5.f, 24.f, 8.f, 60.f, -900.f, 0.02f) });   // アーマーブレイクが付いた = 装甲が欠ける
		Add(TEXT("Sk_Stun"),    { X1Card(TEXT("BurstL"), 1, 170.f, 200.f, 0.12f, 0.14f), X1Sparks(TEXT("SparkW@N"), 12, 0.10f, 0.22f, 900.f, 2400.f, 180.f, 4.f, 30.f, 6.f, 90.f, 0.f, 0.02f) });
		Add(TEXT("Sk_Seal"),    { X1Card(TEXT("BurstL"), 1, 150.f, 180.f, 0.12f, 0.14f), X1Card(TEXT("BurstC@N"), 3, 50.f, 100.f, 0.14f, 0.22f, 70.f, 0.04f, 0.9f) });
		Add(TEXT("Sk_Beam"),    { X1Tongue(TEXT("Tongue"), 2, 0.16f, 5.f, 40.f, 420.f), X1Card(TEXT("BurstMz"), 1, 120.f, 140.f, 0.10f, 0.11f) });
		Add(TEXT("Sk_Fly_Up"),  { X1Quad(TEXT("RingS"), 620.f, 0.36f, 0.f, 6.f), X1Puff(TEXT("DustStone@N"), 6, 140.f, 260.f, 0.60f, 0.90f, 160.f, 60.f, 200.f, -60.f), X1Sparks(TEXT("Spark"), 14, 0.16f, 0.34f, 500.f, 1500.f, 80.f, 6.f, 22.f, 10.f, 54.f, -900.f, 0.02f), X1Puff(TEXT("DustStone@N"), 3, 160.f, 260.f, 0.60f, 0.90f, 120.f, 30.f, 100.f, 40.f, 0.03f) });
		Add(TEXT("Sk_Fly_Land"), { X1Quad(TEXT("RingS"), 760.f, 0.36f, 0.f, 6.f), X1Tongue(TEXT("TongueS"), 8, 0.22f, 72.f, 44.f, 320.f), X1Quad(TEXT("MarkStone@N"), 300.f, 0.90f, 0.f), X1Mesh(TEXT("Chip@N"), TEXT("SM_CC_VfxShard"), ChipSc, 8, 0.5f, 0.9f, 300.f, 900.f, 75.f, 0.10f, 0.24f, -2400.f, 0.22f, 0.02f),
		                           X1Puff(TEXT("DustStone@N"), 4, 200.f, 320.f, 0.70f, 1.10f, 160.f, 30.f, 100.f, 40.f, 0.03f) });
		Add(TEXT("Sk_Dash"),    { X1Card(TEXT("BurstS"), 1, 260.f, 300.f, 0.12f, 0.14f), X1Tongue(TEXT("TongueS"), 7, 0.32f, 14.f, 46.f, 760.f), X1Sparks(TEXT("Spark"), 14, 0.16f, 0.32f, 1400.f, 3200.f, 9.f, 6.f, 40.f, 10.f, 110.f, 0.f, 0.f), X1Mesh(TEXT("Shard"), TEXT("SM_X1_Shard"), Sh1, 10, 0.35f, 0.6f, 600.f, 1600.f, 30.f, 0.30f, 0.70f, -1500.f, 0.9f, 0.02f) });   // ブレードラッシュ = 出だしの所から進む向きへ刃の筋
		Add(TEXT("Sk_Drone"),   { X1Quad(TEXT("RingS"), 440.f, 0.28f, 0.f, 0.f), X1Sparks(TEXT("Spark"), 6, 0.10f, 0.20f, 500.f, 1200.f, 180.f, 5.f, 14.f, 8.f, 30.f, 0.f, 0.02f) });
		Add(TEXT("Sk_Drone_Bite"), { X1Card(TEXT("BurstS"), 1, 170.f, 200.f, 0.12f, 0.14f), X1Tongue(TEXT("TongueS"), 6, 0.18f, 70.f, 24.f, 240.f), X1Sparks(TEXT("SparkW@N"), 8, 0.12f, 0.26f, 700.f, 1800.f, 85.f, 5.f, 20.f, 8.f, 50.f, -900.f, 0.02f) });
		Add(TEXT("Sk_Split"),   { X1Card(TEXT("BurstC@N"), 4, 90.f, 180.f, 0.14f, 0.24f, 120.f), X1Quad(TEXT("RingS"), 620.f, 0.32f, 0.f, 6.f), X1Mesh(TEXT("Shard"), TEXT("SM_X1_Shard"), Sh1, 22, 0.35f, 0.6f, 300.f, 900.f, 180.f, 0.25f, 0.60f, -1500.f, 0.9f, 0.02f) });   // 分身が現れた（本物にも分身にも同じ物を出す = 見分けにならない）
		// 区画が続く間の脈（0.9 秒ごとに 1 回・半径の内に小さい光が立つ）
		Add(TEXT("Sk_Zone_Heal"),   { X1Puff(TEXT("BurstS"), 16, 70.f, 150.f, 0.8f, 1.3f, 1200.f, 80.f, 200.f, 140.f), X1Quad(TEXT("RingT"), 2800.f, 0.50f, 0.f, 6.f) });
		Add(TEXT("Sk_Zone_Anchor"), { X1Tongue(TEXT("TongueS"), 5, 0.26f, 20.f, 40.f, 300.f), X1Puff(TEXT("BurstS"), 16, 70.f, 150.f, 0.8f, 1.2f, 1400.f, 40.f, 120.f, -320.f), X1Quad(TEXT("RingT"), 3200.f, 0.50f, 0.f, 6.f) });
		Add(TEXT("Sk_Zone_Canopy"), { X1Card(TEXT("BurstC@N"), 5, 50.f, 110.f, 0.22f, 0.36f, 700.f, 0.f, 0.9f), X1Quad(TEXT("RingT"), 1800.f, 0.50f, 0.f, 6.f) });
		Add(TEXT("Sk_Wall_End"), { X1Mesh(TEXT("Shard"), TEXT("SM_X1_Shard"), Sh1, 34, 0.6f, 1.1f, 200.f, 800.f, 180.f, 0.80f, 1.70f, -1500.f, 0.9f), X1Card(TEXT("BurstS"), 1, 560.f, 620.f, 0.20f, 0.22f), X1Card(TEXT("BurstC@N"), 8, 160.f, 340.f, 0.22f, 0.38f, 500.f),
		                           X1Puff(TEXT("DustStone@N"), 8, 300.f, 600.f, 0.9f, 1.4f, 400.f, 20.f, 80.f, -40.f) });   // 壁が時間で消える = 崩れて落ちる（ぷつりと消えない）
		// ════ 第 3 段（場）: 制圧・得点・橋・復帰と出撃・決着・場の息づかい。チームの色 = 持ち主・勝った側が読める物だけ / 場そのものの光 = 琥珀と石の色（@N）════
		//   🔴 この塊は 1 つだけ（前の版の行を残さない）。差し替える時は「この見出しの行 〜 Sk_Pop の行の前」を丸ごと書き直す（i < j を確かめる・名前の行が 1 つだけかを数える）。
		//      2026-12-04: 差し替えの台本が前の塊を後ろに残して 4 つ重ねていた = 後勝ちで最初の版の大きさが使われ、大きさの直しが 3 回 効いていなかった。
		//   材 = TongueF・BurstF・RingF（チームの色の濃い版・上限 1.3）。刃の板 = 幅 × 長さ（cm）。見える刃は、幅の 8 割・長さは出てから 3 割の時刻に最大 → 2 割へ縮む。
		// -- 拠点の所（床の高さから立つ）--
		Add(TEXT("Fd_Capture"), { X1Card(TEXT("Charge"), 1, 900.f, 1000.f, 0.12f, 0.12f), X1Tongue(TEXT("TongueF"), 1, 0.90f, 0.f, 800.f, 12000.f, 0.12f), X1Tongue(TEXT("TongueF"), 18, 0.66f, 26.f, 320.f, 4200.f, 0.12f),
		                          X1Tongue(TEXT("TongueF"), 12, 0.50f, 70.f, 220.f, 2000.f, 0.20f), X1Quad(TEXT("RingF"), 6000.f, 0.70f, 0.12f, 6.f),
		                          X1Mesh(TEXT("Shard"), TEXT("SM_X1_Shard"), Sh1, 30, 0.6f, 1.1f, 900.f, 2600.f, 60.f, 1.00f, 2.20f, -1500.f, 0.9f, 0.14f),
		                          X1Puff(TEXT("BurstF"), 26, 140.f, 320.f, 1.2f, 2.0f, 1600.f, 200.f, 600.f, 180.f, 0.30f) });   // 拠点を取った（持ち主の色・高い光の刃 + 刃の冠 + 輪 + 欠片 + 長く残る粒 = 余韻）
		Add(TEXT("Fd_Lost"),    { X1Tongue(TEXT("TongueG@N"), 1, 0.70f, 0.f, 400.f, 7000.f), X1Tongue(TEXT("TongueG@N"), 14, 0.52f, 70.f, 150.f, 1500.f), X1Quad(TEXT("RingG@N"), 6400.f, 0.65f, 0.f, 6.f),
		                          X1Puff(TEXT("DustStone@N"), 10, 360.f, 760.f, 0.9f, 1.5f, 900.f, 80.f, 240.f, 60.f) });   // 中立に戻った（琥珀）
		Add(TEXT("Fd_CapTick"), { X1Quad(TEXT("RingF"), 2600.f, 0.50f, 0.f, 6.f), X1Puff(TEXT("BurstF"), 8, 120.f, 260.f, 0.7f, 1.1f, 700.f, 300.f, 800.f, 240.f) });   // 制圧が進んでいる（進むほど間が詰まる）
		Add(TEXT("Fd_Contest"), { X1Sparks(TEXT("SparkW@N"), 20, 0.30f, 0.60f, 1400.f, 3600.f, 70.f, 14.f, 110.f, 24.f, 260.f, -900.f), X1Card(TEXT("BurstC@N"), 4, 200.f, 380.f, 0.16f, 0.26f, 400.f) });   // 争っている
		Add(TEXT("Fd_Score"),   { X1Tongue(TEXT("TongueF"), 1, 0.55f, 0.f, 600.f, 8000.f), X1Puff(TEXT("BurstF"), 10, 160.f, 340.f, 0.8f, 1.2f, 900.f, 500.f, 1200.f, 400.f) });   // 得点の節目（コアの細い光の刃が 1 回）
		Add(TEXT("Fd_Lead"),    { X1Card(TEXT("Charge"), 1, 800.f, 900.f, 0.10f, 0.10f), X1Tongue(TEXT("TongueF"), 1, 0.80f, 0.f, 600.f, 12000.f, 0.10f), X1Quad(TEXT("RingF"), 6000.f, 0.60f, 0.10f, 6.f),
		                          X1Puff(TEXT("BurstF"), 24, 160.f, 340.f, 0.9f, 1.4f, 1200.f, 400.f, 1000.f, 300.f, 0.10f) });   // リードが入れ替わった（得点の節目より太く長い + 輪）
		Add(TEXT("Fd_End"),     { X1Card(TEXT("Charge"), 1, 1600.f, 1800.f, 0.16f, 0.16f), X1Tongue(TEXT("TongueF"), 1, 1.20f, 0.f, 2000.f, 30000.f, 0.16f), X1Tongue(TEXT("TongueF"), 22, 0.95f, 36.f, 520.f, 6400.f, 0.22f),
		                          X1Tongue(TEXT("TongueF"), 16, 0.75f, 74.f, 340.f, 3200.f, 0.34f), X1Quad(TEXT("RingF"), 9000.f, 1.00f, 0.16f, 6.f), X1Quad(TEXT("RingF"), 6000.f, 0.90f, 0.38f, 6.f),
		                          X1Mesh(TEXT("Shard"), TEXT("SM_X1_Shard"), Sh1, 60, 0.8f, 1.4f, 1200.f, 4200.f, 70.f, 1.40f, 3.00f, -1500.f, 0.9f, 0.22f),
		                          X1Puff(TEXT("BurstF"), 50, 200.f, 480.f, 1.6f, 2.4f, 3000.f, 200.f, 700.f, 160.f, 0.40f) });   // 決着（勝った側の色・溜め → 一気 → 長く残る粒 = 余韻）
		// -- 拠点の区画の床（中に居る人の周り）--
		Add(TEXT("Fd_Zone"),    { X1Puff(TEXT("BurstF"), 34, 90.f, 210.f, 0.9f, 1.5f, 1700.f, 300.f, 800.f, 220.f), X1Puff(TEXT("BurstF"), 20, 60.f, 140.f, 0.7f, 1.2f, 900.f, 400.f, 1000.f, 260.f, 0.10f),
		                          X1Quad(TEXT("RingF"), 4200.f, 0.70f, 0.f, 6.f) });   // 拠点を取った（床から昇る粒・持ち主の色）
		Add(TEXT("Fd_ZoneTick"), { X1Puff(TEXT("BurstF"), 9, 60.f, 130.f, 0.7f, 1.1f, 1500.f, 200.f, 500.f, 160.f) });   // 制圧が進んでいる（床の粒）
		Add(TEXT("Fd_ZoneLost"), { X1Puff(TEXT("BurstG@N"), 26, 80.f, 180.f, 0.9f, 1.4f, 1700.f, 60.f, 200.f, -260.f), X1Puff(TEXT("DustStone@N"), 8, 300.f, 600.f, 0.9f, 1.4f, 1400.f, 40.f, 120.f, 20.f) });   // 中立に戻った（琥珀の粒が沈む）
		Add(TEXT("Fd_Breath"),  { X1Quad(TEXT("RingG@N"), 5200.f, 1.80f, 0.f, 6.f), X1Puff(TEXT("BurstG@N"), 14, 120.f, 280.f, 2.0f, 3.2f, 1500.f, 30.f, 110.f, 40.f) });   // 場の息づかい（拠点のゆっくりした脈 = 琥珀の輪が 1.8 秒かけて広がる + 昇る粒）
		// -- 橋 --
		Add(TEXT("Fd_Bridge_Land"), { X1Puff(TEXT("DustHeavy@N"), 16, 600.f, 1300.f, 1.1f, 1.9f, 700.f, 120.f, 420.f, 60.f), X1Puff(TEXT("DustDark@N"), 10, 500.f, 1000.f, 1.0f, 1.6f, 600.f, 80.f, 300.f, 40.f, 0.05f),
		                              X1Sparks(TEXT("SparkW@N"), 30, 0.35f, 0.70f, 900.f, 2600.f, 80.f, 16.f, 120.f, 28.f, 300.f, -1400.f), X1Card(TEXT("BurstC@N"), 3, 300.f, 600.f, 0.14f, 0.22f, 200.f),
		                              X1Mesh(TEXT("Chip@N"), TEXT("SM_CC_VfxShard"), ChipSc, 22, 0.8f, 1.4f, 500.f, 1500.f, 70.f, 0.50f, 1.20f, -2400.f, 0.22f, 0.02f), X1Quad(TEXT("MarkStone@N"), 1200.f, 2.00f, 0.f, 10.f) });   // 橋が倒れ切った（濃い塵が長く残る・火花・石のかけら・床の跡）
		Add(TEXT("Fd_Bridge_Creak"), { X1Puff(TEXT("DustHeavy@N"), 8, 300.f, 620.f, 0.9f, 1.4f, 300.f, 10.f, 60.f, -300.f), X1Sparks(TEXT("SparkW@N"), 12, 0.30f, 0.55f, 200.f, 800.f, 40.f, 12.f, 80.f, 20.f, 180.f, -1200.f),
		                               X1Mesh(TEXT("Chip@N"), TEXT("SM_CC_VfxShard"), ChipSc, 5, 0.6f, 1.0f, 100.f, 400.f, 180.f, 0.25f, 0.60f, -2400.f, 0.22f) });   // 倒れている間の軋み（塵・火花・落ちるかけら）
		// -- 機体 --
		Add(TEXT("Fd_Respawn"), { X1Quad(TEXT("RingF"), 1700.f, 0.50f, 0.f, 6.f), X1Quad(TEXT("RingF"), 1000.f, 0.40f, 0.10f, 6.f), X1Tongue(TEXT("TongueF"), 1, 0.60f, 0.f, 300.f, 4500.f),
		                          X1Mesh(TEXT("Shard"), TEXT("SM_X1_Shard"), Sh1, 16, 0.5f, 0.8f, 400.f, 1100.f, 70.f, 0.50f, 1.10f, -1500.f, 0.9f, 0.04f),
		                          X1Puff(TEXT("BurstF"), 14, 60.f, 140.f, 0.8f, 1.3f, 500.f, 200.f, 600.f, 200.f, 0.10f) });   // 復帰・出撃（光の刃 + 輪 + 欠片 + 昇る粒）
		// -- 自分の近く（カメラの前 16〜20 m の床）= 拠点が遠い・見えない時にも、場の出来事が自分の周りで分かる。照準にかぶる札と短線の輪は置かない --
		Add(TEXT("Fd_NearScore"), { X1Puff(TEXT("BurstF"), 16, 70.f, 150.f, 0.9f, 1.4f, 900.f, 300.f, 700.f, 240.f), X1Quad(TEXT("RingF"), 1700.f, 0.60f, 0.f, 6.f) });   // 得点の節目（昇る粒が 1 回）
		Add(TEXT("Fd_NearLead"),  { X1Quad(TEXT("RingF"), 2400.f, 0.70f, 0.f, 6.f), X1Quad(TEXT("RingF"), 1600.f, 0.60f, 0.16f, 6.f), X1Puff(TEXT("BurstF"), 32, 90.f, 200.f, 1.0f, 1.5f, 1100.f, 400.f, 900.f, 260.f, 0.06f),
		                            X1Mesh(TEXT("Shard"), TEXT("SM_X1_Shard"), Sh1, 18, 0.7f, 1.1f, 400.f, 1200.f, 80.f, 0.40f, 0.90f, -1500.f, 0.9f, 0.08f) });   // リードが入れ替わった（輪 2 つ + 粒 + 欠片）
		Add(TEXT("Fd_NearCap"),   { X1Quad(TEXT("RingF"), 1800.f, 0.60f, 0.f, 6.f), X1Puff(TEXT("BurstF"), 22, 80.f, 170.f, 0.9f, 1.4f, 1000.f, 300.f, 800.f, 240.f) });   // 遠くの拠点が取られた・取った（持ち主の色の粒が昇る）
		Add(TEXT("Fd_NearLost"),  { X1Quad(TEXT("RingG@N"), 1800.f, 0.60f, 0.f, 6.f), X1Puff(TEXT("BurstG@N"), 22, 80.f, 170.f, 0.9f, 1.4f, 1000.f, 60.f, 200.f, -260.f) });   // 遠くの拠点が中立に戻った（琥珀の粒が沈む）
		Add(TEXT("Fd_ZoneEnd"), { X1Puff(TEXT("BurstF"), 44, 110.f, 260.f, 1.4f, 2.2f, 1300.f, 300.f, 900.f, 220.f, 0.16f), X1Tongue(TEXT("TongueF"), 14, 0.85f, 66.f, 110.f, 1100.f, 0.18f),
		                          X1Quad(TEXT("RingF"), 2600.f, 0.90f, 0.16f, 6.f), X1Quad(TEXT("RingF"), 1800.f, 0.80f, 0.40f, 6.f), X1Mesh(TEXT("Shard"), TEXT("SM_X1_Shard"), Sh1, 30, 0.8f, 1.3f, 500.f, 1500.f, 80.f, 0.50f, 1.10f, -1500.f, 0.9f, 0.20f) });   // 決着（自分の周り・低く外向き・長く残る粒）
		Add(TEXT("Fd_Mote"),    { X1Puff(TEXT("BurstG@N"), 14, 60.f, 150.f, 2.5f, 4.0f, 1100.f, 20.f, 80.f, 36.f) });   // 場の息づかい（拠点の近くで、自分の周りに漂う琥珀の粒）
		Add(TEXT("Sk_Pop"),     { X1Card(TEXT("BurstC@N"), 4, 80.f, 170.f, 0.14f, 0.24f, 60.f, 0.f, 0.9f), X1Mesh(TEXT("Shard"), TEXT("SM_X1_Shard"), Sh1, 14, 0.45f, 0.8f, 350.f, 1000.f, 180.f, 0.30f, 0.80f, -1500.f, 0.9f, 0.02f) });   // 影分身が割れた（倒れずに消えた機体）
		// ---- わざと崩した版（批評の物差し用・xgear.CCFxNeg 1）= 主の層だけ（副と地を抜く）。緩急は材の表の Lin = 1 で等速になる ----
		{
			TArray<FSysDef> More;
			for (const FSysDef& D : T)
			{
				if (D.Name.StartsWith(TEXT("Probe_")) || D.Name.StartsWith(TEXT("Tracer_")) || D.Ems.Num() < 2) { continue; }
				FSysDef G = D; G.Name = D.Name + TEXT("_Neg"); G.Ems.SetNum(1);
				More.Add(MoveTemp(G));
			}
			T.Append(MoveTemp(More));
		}
		return T;
	}

	// 面に沿う板（100 × 100 cm・法線 = +X・UV 0〜1）
	bool XgBuildFlat(FString& Line, const TCHAR* InName, const FVector3f* P)
	{
		const FString Name = InName;
		const FString Path = FString(TEXT("/Game/XGear/VFX2/")) + Name;
		if (UStaticMesh* Old = LoadObject<UStaticMesh>(nullptr, *(Path + TEXT(".") + Name), nullptr, LOAD_NoWarn | LOAD_Quiet))
		{
			if (Old->GetNumTriangles(0) == 2) { Line = FString::Printf(TEXT("✅ %s: 面 2（在る物を使った = 建て直さない）"), *Name); return true; }
		}
		UPackage* Pkg = CreatePackage(*Path);
		UStaticMesh* SM = NewObject<UStaticMesh>(Pkg, *Name, RF_Public | RF_Standalone | RF_Transactional);
		FMeshDescription MD;
		FStaticMeshAttributes At(MD);
		At.Register();
		TVertexAttributesRef<FVector3f> Pos = At.GetVertexPositions();
		TVertexInstanceAttributesRef<FVector3f> Nr = At.GetVertexInstanceNormals();
		TVertexInstanceAttributesRef<FVector2f> Uv = At.GetVertexInstanceUVs();
		const FPolygonGroupID PG = MD.CreatePolygonGroup();
		At.GetPolygonGroupMaterialSlotNames()[PG] = TEXT("Quad");
		const FVector2f U[4] = { FVector2f(0.f, 1.f), FVector2f(1.f, 1.f), FVector2f(1.f, 0.f), FVector2f(0.f, 0.f) };
		auto Tri = [&](int32 a, int32 b, int32 c)
		{
			TArray<FVertexInstanceID> Ids;
			for (int32 i : { a, b, c })
			{
				const FVertexID V = MD.CreateVertex();
				Pos[V] = P[i];
				const FVertexInstanceID I = MD.CreateVertexInstance(V);
				Nr[I] = FVector3f(1.f, 0.f, 0.f);
				Uv.Set(I, 0, U[i]);
				Ids.Add(I);
			}
			MD.CreatePolygon(PG, Ids);
		};
		Tri(0, 2, 1); Tri(0, 3, 2);
		SM->GetStaticMaterials().Add(FStaticMaterial(UMaterial::GetDefaultMaterial(MD_Surface), TEXT("Quad")));
		UStaticMesh::FBuildMeshDescriptionsParams Par;
		Par.bBuildSimpleCollision = false;
		Par.bFastBuild = false;
		TArray<const FMeshDescription*> Arr;
		Arr.Add(&MD);
		const bool bOk = SM->BuildFromMeshDescriptions(Arr, Par);
		SM->bGenerateMeshDistanceField = false;
		FAssetRegistryModule::AssetCreated(SM);
		Pkg->MarkPackageDirty();
		Line = FString::Printf(TEXT("%s %s: 面 %d"), bOk ? TEXT("✅") : TEXT("🔴"), *Name, SM->GetNumTriangles(0));
		return bOk;
	}
	bool XgBuildQuad(FString& Line)
	{
		const FVector3f P[4] = { FVector3f(0.f, -50.f, -50.f), FVector3f(0.f, 50.f, -50.f), FVector3f(0.f, 50.f, 50.f), FVector3f(0.f, -50.f, 50.f) };
		return XgBuildFlat(Line, TEXT("SM_X1_Quad"), P);
	}
	// 薄い三角の欠片（細長い不ぞろいの四辺形 = 鋭い剥片・長さ 100 cm・幅 約 26 cm・両面は材で）
	bool XgBuildShard(FString& Line)
	{
		const FVector3f P[4] = { FVector3f(0.f, -9.f, -50.f), FVector3f(0.f, 15.f, -14.f), FVector3f(0.f, 3.f, 50.f), FVector3f(0.f, -11.f, 6.f) };
		return XgBuildFlat(Line, TEXT("SM_X1_Shard"), P);
	}
}

// ════ 🔴 VFX の外しの回（docs/96 §6.22・docs/78 §5z-79・Rb 2026-12-28）: 菱形・とがった結晶・三角と四辺形の薄い板を含む系の「代わりの系」= <名前>_Pl ════
//   手で書き写さず、在る行から機械で写し替える = 数・寿命・飛ぶ道のり・角・重力・遅れは、作りから前と同じ。前の系は消さない（口 xgear.CCFxPlain 0 で戻る）。
//   欠片の網 → 短い光の筋 / 先のとがった星の閃光（Burst*）・刃の絵のコマ（FbBurst）→ 丸い閃光（PlFlash）/ 花びらの形の光の舌（Tongue*）→ 両端の丸い線（PlStreak）/ くさびの火花（Spark*）→ 幅のそろった短い筋（PlSpark）
//   角のある板の並ぶ輪（Ring*）→ 切れ目の無い細い輪（PlRing）/ 内を向く三角の溜め（Charge）→ 締まる輪（PlCharge）/ 十字の光の粒（Glint）→ 丸い粒（Dot）/ 三角の欠け（BurstC）の層 = 外す / 弾の菱形の先と尾 → 丸い先
namespace
{
	const FOv* XgOv(const FEm& E, const TCHAR* K) { for (const FOv& O : E.Ov) { if (O.Key == K) { return &O; } } return nullptr; }
	float XgOvA(const FEm& E, const TCHAR* K, float Def) { const FOv* O = XgOv(E, K); return O ? O->A : Def; }
	void XgScale2(FEm& E, const TCHAR* K, float S) { for (FOv& O : E.Ov) { if (O.Key == K) { O.A *= S; O.B *= S; } } }

	// 1 つの層を写し替える。戻り = 0 そのまま（床の跡・波紋・塵・石と機体の欠け・電弧の尾）/ 1 替えた / 2 この層は外す
	int32 XgPlainEm(FEm& E, const FString& Sys)
	{
		const bool bGp = Sys.StartsWith(TEXT("Gp_"));   // 第 3 の表 = 新しい絵（前の回の組に在る）は印 ^ を付けて読む
		const int32 N0 = FMath::RoundToInt(XgOvA(E, TEXT("SpawnBurst_Instantaneous.Spawn Count"), 1.f));
		const float Cone0 = XgOvA(E, TEXT("AddVelocity.Cone Angle"), 0.f);
		if (E.Mesh == TEXT("SM_X1_Shard") || E.Mesh == TEXT("SM_CC_VfxShard2") || E.Mesh.StartsWith(TEXT("SM_X2_Crystal_")))
		{
			const float L0 = XgOvA(E, TEXT("InitializeParticle.Lifetime Min"), 0.f), L1 = XgOvA(E, TEXT("InitializeParticle.Lifetime Max"), 0.f);
			const float V0 = XgOvA(E, TEXT("RandomRangeFloat.Minimum"), 0.f), V1 = XgOvA(E, TEXT("RandomRangeFloat.Maximum"), 0.f);
			const float S0 = XgOvA(E, TEXT("InitializeParticle.Mesh Uniform Scale Min"), 0.f), S1 = XgOvA(E, TEXT("InitializeParticle.Mesh Uniform Scale Max"), 0.f);
			const float Dr = XgOvA(E, TEXT("Drag.Drag"), 0.f), Dl = XgOvA(E, TEXT("SpawnBurst_Instantaneous.Spawn Time"), 0.f);
			const FOv* G = XgOv(E, TEXT("GravityForce.Gravity"));
			if (!XgOv(E, TEXT("SpawnBurst_Instantaneous.Spawn Count")) || N0 <= 0 || L1 <= 0.f || S1 <= 0.f) { return 0; }   // 欄の名前が変わった = 写し替えられない（呼ぶ側が 🔴 にする）
			// 筋は空気の抵抗を持たない = 同じ道のりを飛ぶ速さへ直す（広がりの大きさを前と同じに）
			const float Tm = 0.5f * (L0 + L1), Kd = (Dr * Tm > 0.01f) ? (1.f - FMath::Exp(-Dr * Tm)) / (Dr * Tm) : 1.f;
			// チームの色の板・結晶 → チームの色の筋 / 中立の剥片・色つきの結晶 → 白〜薄い菫の筋
			FString M = E.Mat.EndsWith(TEXT("@N")) ? TEXT("PlSparkC@N") : TEXT("PlSpark");
			if (bGp) { M = TEXT("^") + M; }
			// 直し 1 回目（批評役 r1「散る物が見えない・壊れた事が見えない」）: ドローンが壊れる・透明が解ける = 主役の筋なので太く長く
			const float Zw = (Sys == TEXT("Gp_DronePop")) ? 1.8f : ((Sys == TEXT("Gp_CloakBreak")) ? 1.5f : 1.f), Zl = (Sys == TEXT("Gp_DronePop")) ? 3.0f : ((Sys == TEXT("Gp_CloakBreak")) ? 2.2f : 1.f);
			E = X1Sparks(*M, N0, L0, L1, V0 * Kd, V1 * Kd, Cone0, FMath::Max(3.5f, 12.f * S0) * Zw, FMath::Max(16.f, 60.f * S0) * Zl, FMath::Max(5.f, 12.f * S1) * Zw, FMath::Max(24.f, 60.f * S1) * Zl, G ? G->C : 0.f, Dl);
			return 1;
		}
		const bool bX1 = E.Mat.StartsWith(TEXT("^"));
		const FString Mb = bX1 ? E.Mat.RightChop(1) : E.Mat;
		auto To = [&](const TCHAR* Nm) { E.Mat = ((bX1 || bGp) ? FString(TEXT("^")) : FString()) + Nm; return 1; };
		auto Len = [&](float S) { for (FOv& O : E.Ov) { if (O.Key == TEXT("InitializeParticle.Sprite Size Min") || O.Key == TEXT("InitializeParticle.Sprite Size Max")) { O.B *= S; } } };   // 筋の長さだけ
		auto Wid = [&](float S) { for (FOv& O : E.Ov) { if (O.Key == TEXT("InitializeParticle.Sprite Size Min") || O.Key == TEXT("InitializeParticle.Sprite Size Max")) { O.A *= S; } } };   // 筋の太さだけ
		auto Card = [&](float S) { XgScale2(E, TEXT("InitializeParticle.Uniform Sprite Size Min"), S); XgScale2(E, TEXT("InitializeParticle.Uniform Sprite Size Max"), S); };
		// 三角の欠けの層 = 飾り（主の閃光・輪・筋が残る）→ 外す。影分身が割れた所だけは主の光が無くなる = 丸い閃光に替える
		if (Mb == TEXT("BurstC@N"))
		{
			if (Sys == TEXT("Sk_Pop")) { E = X1Card(TEXT("PlFlash"), 1, 120.f, 140.f, 0.15f, 0.17f); return 1; }
			if (Sys == TEXT("Gp_CloakBreak")) { E = X1Card(TEXT("^DotC@N"), 1, 90.f, 110.f, 0.14f, 0.18f); return 1; }   // 直し 1 回目: 透明が解けた瞬間の丸い光
			return 2;
		}
		if (Sys == TEXT("Kill_Burst") && Mb == TEXT("BurstL")) { return 2; }                                                  // 撃破 = 閃光 + 筋 + 塵 + 床の跡 + 機体の残骸だけ（後から弾ける小さな星は出さない）
		if (Mb == TEXT("Tongue") && Sys.StartsWith(TEXT("Muzzle")) && Cone0 > 80.f) { return 2; }                            // 砲口 = 丸い閃光 + 前へ走る短い筋（横へ開く刃 = 十字の星に見えた）
		if (Mb == TEXT("FbBurst")) { Card(Sys == TEXT("Gp_DronePop") ? 0.95f : 0.45f); return To(TEXT("PlFlash")); }   // 星は面の大半が空・丸は全部が面 = 同じ径だと大きく光る → 径を半分ほどに
		if (Mb == TEXT("Charge")) { Card(0.80f); return To(TEXT("PlCharge")); }
		if (Mb == TEXT("BurstG@N")) { Card(0.24f); return To(TEXT("PlDotG@N")); }                                           // 琥珀の昇る粒・沈む粒
		if (Mb.StartsWith(TEXT("Burst")))
		{
			if (Sys == TEXT("Sk_Zone_Heal")) { E = X1Puff(TEXT("PlDotH@N"), 28, 13.f, 27.f, 1.1f, 1.7f, 1200.f, 8.f, 30.f, 320.f); return 1; }   // 回復フィールドの昇る粒 = 回復の緑の丸い粒（湧く所は C++ が床の近くの薄い円盤につぶす = XGearCCFx2::Skill）
			if (Mb == TEXT("BurstF")) { Card(N0 > 1 ? 0.22f : 0.45f); return To(N0 > 1 ? TEXT("PlDotF") : TEXT("PlFlashS")); }   // 場の昇る粒（チームの色）
			if (N0 > 1) { Card(0.30f); return To(TEXT("Dot")); }                                                              // 散らばる小さな星 → 丸い粒
			Card(Mb == TEXT("BurstK") ? (Sys == TEXT("Kill_Burst") ? 0.60f : 0.38f) : 0.45f);   // 撃破 = 直径 約 6 m（前の星は約 10 m）。0.38 では 12 m 先の撃破が淡く読めなかった
			return To(Mb == TEXT("BurstS") ? TEXT("PlFlashS") : (Mb == TEXT("BurstK") ? TEXT("PlFlashK") : TEXT("PlFlash")));   // K = 大きい閃光（撃破・天蓋が割れる）は、床と機体に近い所で溶ける（床との境で水平に切れて見えた）
		}
		if (Mb == TEXT("Tongue")) { return To(TEXT("PlStreakM")); }
		// 1 本 = 柱（床まで届く）/ 4 本より多い = 扇に開く筋（根元を消す・長さも 7 割）
		if (Mb == TEXT("TongueS") || Mb == TEXT("TongueF")) { if (N0 >= 4) { Len(0.70f); return To(TEXT("PlStreakR")); } Wid(1.9f); return To(TEXT("PlStreak")); }
		if (Mb == TEXT("TongueG@N")) { if (N0 >= 4) { Len(0.70f); return To(TEXT("PlStreakGR@N")); } Wid(1.9f); return To(TEXT("PlStreakG@N")); }
		// 飛ぶ火花 = 短い筋（前のくさびは先が細く消える絵 = 同じ長さの線は長い棒に見える）。ジャミングパルスの 26 本は、画面いっぱいの棒の束になった = 数も長さも減らす
		if (Mb.StartsWith(TEXT("Spark")))
		{
			Len(Sys == TEXT("Sk_Pulse") ? 0.22f : 0.62f);
			if (Sys == TEXT("Sk_Pulse")) { for (FOv& O : E.Ov) { if (O.Key == TEXT("SpawnBurst_Instantaneous.Spawn Count")) { O.A = FMath::Min(O.A, 12.f); } } }
			return To(Mb == TEXT("Spark") ? TEXT("PlSpark") : (Mb == TEXT("SparkC@N") ? TEXT("PlSparkC@N") : TEXT("PlSparkW@N")));
		}
		if (Mb == TEXT("RingG@N")) { return To(TEXT("PlRingG@N")); }
		if (Mb == TEXT("RingH") || Mb == TEXT("RingK") || Mb == TEXT("RingF") || Mb == TEXT("RingS") || Mb == TEXT("RingT")) { return To(TEXT("PlRing")); }
		if (Mb == TEXT("Glint") && Sys == TEXT("Gp_DronePop")) { E = X1Puff(TEXT("FbDustD@N"), 3, 70.f, 120.f, 0.50f, 0.80f, 25.f, 30.f, 90.f, -160.f, 0.02f); return 1; }   // 直し 1 回目: 壊れた煙 3 つ（前の光の粒 6 つの代わり）
		if (Mb == TEXT("Glint")) { Card(0.45f); return To(TEXT("Dot")); }
		if (Mb == TEXT("GlintG@N")) { Card(0.45f); return To(TEXT("PlDotG@N")); }
		// 弾: 尾は同じ板の大きさ・先は丸い粒（面積を前の菱形とそろえた）
		static const TCHAR* const Tl[4][2] = { { TEXT("TrPulse"), TEXT("TrPulseR") }, { TEXT("TrHeavy"), TEXT("TrHeavyR") }, { TEXT("TrNeedle"), TEXT("TrNeedleR") }, { TEXT("TrDart"), TEXT("TrDartR") } };
		for (const auto& P : Tl) { if (Mb == P[0]) { return To(P[1]); } }
		if (Mb == TEXT("TrHead") || Mb == TEXT("TrHeadW"))
		{
			const bool bW = Mb == TEXT("TrHeadW");
			for (FOv& O : E.Ov)
			{
				if (O.Key != TEXT("InitializeParticle.Sprite Size Min") && O.Key != TEXT("InitializeParticle.Sprite Size Max")) { continue; }
				const float Wc = O.A * 1.2f, Hc = O.B * 3.3f, Sd = FMath::Sqrt(Wc * Hc) * (bW ? 0.624f : 0.512f);   // 1.2・3.3 = 雛形が速い粒を伸ばす倍率（TracerSprite と同じ）
				O.A = Sd / 1.2f; O.B = Sd / 3.3f;
			}
			return To(bW ? TEXT("TrHeadWR") : TEXT("TrHeadR"));
		}
		return 0;
	}

	// 名前の表の系を写し替えて、表の後ろに足す。bSet3 = 第 3 の表（Gp_ だけ）。名前が無い・替える所が無い = 🔴
	void XgAppendPlain(TArray<FSysDef>& T, bool bSet3, FString& Rep, int32& NNg)
	{
		TArray<FSysDef> More;
		TSet<FString> Named;
		for (const TCHAR* Nm : XGearCCFx2::PlainNames())
		{
			if ((FCString::Strncmp(Nm, TEXT("Gp_"), 3) == 0) != bSet3) { continue; }
			Named.Add(Nm);
			const FSysDef* D0 = T.FindByPredicate([&](const FSysDef& D) { return D.Name == Nm; });
			int32 NCh = 0, NDr = 0;
			if (D0)
			{
				FSysDef G = *D0; G.Name = D0->Name + TEXT("_Pl");
				TArray<FEm> Keep;
				for (FEm& E : G.Ems) { const int32 R = XgPlainEm(E, D0->Name); if (R > 0) { ++NCh; } if (R == 2) { ++NDr; } else { Keep.Add(E); } }
				G.Ems = MoveTemp(Keep);
				if (G.Ems.Num() == 0) { NCh = 0; }   // 層が 1 つも残らない = 見えが消える → 🔴
				if (NCh > 0) { More.Add(MoveTemp(G)); }
			}
			const FString Line = FString::Printf(TEXT("%s 仮の見え %s_Pl: 写し替えた層 %d / %d（うち外した層 %d）"), NCh > 0 ? TEXT("✅") : TEXT("🔴"), Nm, NCh, D0 ? D0->Ems.Num() : 0, NDr);
			UE_LOG(LogTemp, Warning, TEXT("[CC-VFXB] %s"), *Line);
			Rep += Line + TEXT("\n");
			if (NCh == 0) { ++NNg; }
		}
		// 表に残る「外す元を含むが、代わりを持たない系」= 既定の試合で通らない物の一覧（消さずに書き出すだけ）
		FString Left;
		for (const FSysDef& D : T)
		{
			if (Named.Contains(D.Name) || D.Name.EndsWith(TEXT("_Neg")) || D.Name.StartsWith(TEXT("Probe_"))) { continue; }
			FSysDef G = D; int32 NCh = 0;
			for (FEm& E : G.Ems) { if (XgPlainEm(E, D.Name) > 0) { ++NCh; } }
			if (NCh > 0) { Left += TEXT(" ") + D.Name; }
		}
		const FString LineL = FString::Printf(TEXT("（%s）外す元を含むが代わりを持たない系 = 既定の試合で通らない物:%s"), bSet3 ? TEXT("第 3 の表") : TEXT("第 2 の表"), Left.IsEmpty() ? TEXT(" 無し") : *Left);
		UE_LOG(LogTemp, Warning, TEXT("[CC-VFXB] %s"), *LineL);
		Rep += LineL + TEXT("\n");
		T.Append(MoveTemp(More));
	}
	// 環境の口 XG_PL_ONLY=1 = 仮の見えの系（_Pl）だけを作る（在る資産は 1 つも作り直さない）
	bool XgPlOnly() { return FPlatformMisc::GetEnvironmentVariable(TEXT("XG_PL_ONLY")) == TEXT("1"); }
}

FString UXGearCCVfxBuild::BuildSet2()
{
	int32 NOk = 0, NNg = 0;
	FString Rep;
	GXgDir = TEXT("/Game/XGear/VFX2/"); GXgSysPre = TEXT("NS_X1_"); GXgMatPre = TEXT("M_X1_");
	if (!XgPlOnly())
	{
		FString Line;
		const bool bOk = XgBuildQuad(Line);
		UE_LOG(LogTemp, Warning, TEXT("[CC-VFXB] %s"), *Line);
		Rep += Line + TEXT("\n");
		if (!bOk) { ++NNg; }
		FString Line2;
		const bool bOk2 = XgBuildShard(Line2);
		UE_LOG(LogTemp, Warning, TEXT("[CC-VFXB] %s"), *Line2);
		Rep += Line2 + TEXT("\n");
		if (!bOk2) { ++NNg; }
	}
	TArray<FSysDef> Tb2 = Table2();
	XgAppendPlain(Tb2, false, Rep, NNg);
	if (XgPlOnly()) { Tb2.RemoveAll([](const FSysDef& D) { return !D.Name.EndsWith(TEXT("_Pl")); }); }
	for (const FSysDef& D : Tb2)
	{
		bool bTeamMat = false;
		for (const FEm& E : D.Ems) { if (!E.Mat.EndsWith(TEXT("@N"))) { bTeamMat = true; } }
		TArray<const TCHAR*> Teams;
		if (bTeamMat) { Teams.Add(TEXT("A")); Teams.Add(TEXT("F")); } else { Teams.Add(TEXT("N")); }
		for (const TCHAR* Team : Teams)
		{
			FString Line;
			const bool bOk = BuildOne(D, Team, Line);
			UE_LOG(LogTemp, Warning, TEXT("[CC-VFXB] %s"), *Line);
			Rep += Line + TEXT("\n");
			bOk ? ++NOk : ++NNg;
		}
	}
	GXgDir = TEXT("/Game/XGear/VFX/"); GXgSysPre = TEXT("NS_CC_"); GXgMatPre = TEXT("M_CC_Vfx_");
	FAssetCompilingManager::Get().FinishAllCompilation();
	FlushRenderingCommands();
	return FString::Printf(TEXT("%s 作った %d・落ちた %d\n"), NNg == 0 && NOk > 0 ? TEXT("OK") : TEXT("NG"), NOk, NNg) + Rep;
}


// ════ 素材の回（docs/78 §5z-10・C-371）: 専用のメッシュ・第 3 の表（NS_X2_*）════
FString UXGearCCVfxBuild::BuildMesh(const FString& Name, const TArray<float>& Verts, const TArray<int32>& Tris)
{
	const int32 Stride = 18;
	if (Name.IsEmpty() || Verts.Num() == 0 || Verts.Num() % Stride != 0 || Tris.Num() == 0 || Tris.Num() % 3 != 0)
	{
		return FString::Printf(TEXT("🔴 %s: 数が合わない（頂点の数 %d・番号 %d）"), *Name, Verts.Num(), Tris.Num());
	}
	const int32 NV = Verts.Num() / Stride;
	for (int32 I : Tris) { if (I < 0 || I >= NV) { return FString::Printf(TEXT("🔴 %s: 番号 %d が頂点の数 %d の外"), *Name, I, NV); } }
	const FString Path = FString(TEXT("/Game/XGear/VFX2/")) + Name;
	UStaticMesh* SM = LoadObject<UStaticMesh>(nullptr, *(Path + TEXT(".") + Name), nullptr, LOAD_NoWarn | LOAD_Quiet);
	UPackage* Pkg = CreatePackage(*Path);
	if (!SM) { SM = FindObject<UStaticMesh>(Pkg, *Name); }
	const bool bWas = SM != nullptr;
	if (SM) { SM->ReleaseResources(); SM->ReleaseResourcesFence.Wait(); SM->GetStaticMaterials().Reset(); }   // p236c と同じ: 在る物は描画の資源を放して待ってから建て直す
	else { SM = NewObject<UStaticMesh>(Pkg, *Name, RF_Public | RF_Standalone | RF_Transactional); }
	FMeshDescription MD;
	FStaticMeshAttributes At(MD);
	At.Register();
	TVertexAttributesRef<FVector3f> Pos = At.GetVertexPositions();
	TVertexInstanceAttributesRef<FVector3f> Nr = At.GetVertexInstanceNormals();
	TVertexInstanceAttributesRef<FVector2f> Uv = At.GetVertexInstanceUVs();
	TVertexInstanceAttributesRef<FVector4f> Cl = At.GetVertexInstanceColors();
	Uv.SetNumChannels(4);
	const FPolygonGroupID PG = MD.CreatePolygonGroup();
	At.GetPolygonGroupMaterialSlotNames()[PG] = TEXT("Fx");
	TArray<FVertexID> Vid;
	Vid.Reserve(NV);
	FBox3f Bx(ForceInit);
	for (int32 i = 0; i < NV; ++i)
	{
		const float* F = &Verts[i * Stride];
		const FVertexID V = MD.CreateVertex();
		Pos[V] = FVector3f(F[0], F[1], F[2]);
		Bx += Pos[V];
		Vid.Add(V);
	}
	int32 NTri = 0;
	for (int32 t = 0; t + 2 < Tris.Num(); t += 3)
	{
		TArray<FVertexInstanceID> Ids;
		for (int32 k = 0; k < 3; ++k)
		{
			const int32 vi = Tris[t + k];
			const float* F = &Verts[vi * Stride];
			const FVertexInstanceID I = MD.CreateVertexInstance(Vid[vi]);
			Nr[I] = FVector3f(F[3], F[4], F[5]).GetSafeNormal();
			for (int32 c = 0; c < 4; ++c) { Uv.Set(I, c, FVector2f(F[6 + c * 2], F[7 + c * 2])); }
			Cl[I] = FVector4f(F[14], F[15], F[16], F[17]);
			Ids.Add(I);
		}
		// 面積 0 の三角は入れない
		if (FVector3f::CrossProduct(Pos[Vid[Tris[t + 1]]] - Pos[Vid[Tris[t]]], Pos[Vid[Tris[t + 2]]] - Pos[Vid[Tris[t]]]).SizeSquared() < 1e-8f) { continue; }
		MD.CreatePolygon(PG, Ids);
		++NTri;
	}
	SM->GetStaticMaterials().Add(FStaticMaterial(UMaterial::GetDefaultMaterial(MD_Surface), TEXT("Fx")));
	// 渡した法線と UV をそのまま使う（既定は法線を計算し直し、UV1 にライトマップの UV を作る = 材が読む欄が壊れる）
	SM->SetNumSourceModels(1);
	auto Settings = [&]()
	{
		FMeshBuildSettings& BS = SM->GetSourceModel(0).BuildSettings;
		BS.bRecomputeNormals = false; BS.bRecomputeTangents = true; BS.bGenerateLightmapUVs = false; BS.bRemoveDegenerates = false;
		BS.bUseFullPrecisionUVs = true; BS.bUseHighPrecisionTangentBasis = false;
	};
	Settings();
	UStaticMesh::FBuildMeshDescriptionsParams Par;
	Par.bBuildSimpleCollision = false;
	Par.bFastBuild = false;
	{ UStaticMesh::FBuildMeshDescriptionsLODParams LP; LP.bUseFullPrecisionUVs = true; Par.PerLODOverrides.Add(LP); }
	TArray<const FMeshDescription*> Arr;
	Arr.Add(&MD);
	bool bOk = SM->BuildFromMeshDescriptions(Arr, Par);
	{
		const FMeshBuildSettings& BS = SM->GetSourceModel(0).BuildSettings;
		if (BS.bRecomputeNormals || BS.bGenerateLightmapUVs) { Settings(); SM->Build(true); }   // 建てる間に既定へ戻された = 決まりを入れ直して建て直す
	}
	SM->bGenerateMeshDistanceField = false;
	SM->NeverStream = true;
	if (Name.EndsWith(TEXT("Nn")) != SM->IsNaniteEnabled())   // 名の終わりが Nn の網 = 影だけの軽い網（Nanite で建てる）
	{
		FMeshNaniteSettings Ns = SM->GetNaniteSettings();
		Ns.bEnabled = Name.EndsWith(TEXT("Nn"));
		Ns.FallbackTarget = ENaniteFallbackTarget::PercentTriangles;
		Ns.FallbackPercentTriangles = 1.f;
		SM->SetNaniteSettings(Ns);
		SM->Build(true);
	}
	if (!bWas) { FAssetRegistryModule::AssetCreated(SM); }
	Pkg->MarkPackageDirty();
	const int32 TriOut = SM->GetNumTriangles(0);
	const int32 NUv = SM->GetNumUVChannels(0);
	int32 NCol = 0;
	if (SM->GetRenderData() && SM->GetRenderData()->LODResources.Num() > 0) { NCol = SM->GetRenderData()->LODResources[0].VertexBuffers.ColorVertexBuffer.GetNumVertices(); }
	const FBoxSphereBounds B = SM->GetBounds();
	bOk = bOk && (Name.EndsWith(TEXT("Nn")) ? SM->HasValidNaniteData() : TriOut == NTri) && NUv >= 4;
	return FString::Printf(TEXT("%s %s: 頂点 %d・面 %d（建った面 %d）・UV %d 組・色つき頂点 %d・境界 (%.0f, %.0f, %.0f)〜(%.0f, %.0f, %.0f)%s%s"), bOk ? TEXT("✅") : TEXT("🔴"), *Name, NV, NTri, TriOut, NUv, NCol,
	                       B.Origin.X - B.BoxExtent.X, B.Origin.Y - B.BoxExtent.Y, B.Origin.Z - B.BoxExtent.Z, B.Origin.X + B.BoxExtent.X, B.Origin.Y + B.BoxExtent.Y, B.Origin.Z + B.BoxExtent.Z, bWas ? TEXT("・建て直した") : TEXT(""), SM->HasValidNaniteData() ? TEXT("・Nanite") : TEXT(""));
}

namespace
{
	// 第 3 の表（素材の回）: 絵のコマ送りの粒・専用のメッシュの粒。材 = tools/vfx/x2_shaders.py（名前の頭 M_X2_）・メッシュ = SM_X2_*
	TArray<FSysDef> Table3();
}

FString UXGearCCVfxBuild::BuildSet3()
{
	int32 NOk = 0, NNg = 0;
	FString Rep;
	GXgDir = TEXT("/Game/XGear/VFX2/"); GXgSysPre = TEXT("NS_X2_"); GXgMatPre = TEXT("M_X2_");
	TArray<FSysDef> Tb3 = Table3();
	XgAppendPlain(Tb3, true, Rep, NNg);
	if (XgPlOnly()) { Tb3.RemoveAll([](const FSysDef& D) { return !D.Name.EndsWith(TEXT("_Pl")); }); }
	for (const FSysDef& D : Tb3)
	{
		bool bTeamMat = false;
		for (const FEm& E : D.Ems) { if (!E.Mat.EndsWith(TEXT("@N"))) { bTeamMat = true; } }
		TArray<const TCHAR*> Teams;
		if (bTeamMat) { Teams.Add(TEXT("A")); Teams.Add(TEXT("F")); } else { Teams.Add(TEXT("N")); }
		for (const TCHAR* Team : Teams)
		{
			FString Line;
			const bool bOk = BuildOne(D, Team, Line);
			UE_LOG(LogTemp, Warning, TEXT("[CC-VFXB] %s"), *Line);
			Rep += Line + TEXT("\n");
			bOk ? ++NOk : ++NNg;
		}
	}
	GXgDir = TEXT("/Game/XGear/VFX/"); GXgSysPre = TEXT("NS_CC_"); GXgMatPre = TEXT("M_CC_Vfx_");
	FAssetCompilingManager::Get().FinishAllCompilation();
	FlushRenderingCommands();
	return FString::Printf(TEXT("%s 作った %d・落ちた %d\n"), NNg == 0 ? TEXT("OK") : TEXT("NG"), NOk, NNg) + Rep;
}

namespace
{
	TArray<FSysDef> Table3()
	{
		TArray<FSysDef> T;
		auto Add = [&](const TCHAR* Name, TArray<FEm> Ems) { FSysDef D; D.Name = Name; D.Ems = MoveTemp(Ems); T.Add(MoveTemp(D)); };
		// ---- 技術の下見: コマ送りの粒・結晶の欠片のメッシュ ----
		Add(TEXT("Probe_Burst"), { X1Card(TEXT("FbBurst"), 1, 260.f, 260.f, 0.9f, 0.9f) });
		Add(TEXT("Probe_BurstH"), { X1Card(TEXT("FbBurstH"), 1, 320.f, 320.f, 1.1f, 1.1f) });
		Add(TEXT("Probe_Dust"), { X1Puff(TEXT("FbDust@N"), 3, 180.f, 260.f, 1.4f, 1.8f, 30.f, 20.f, 60.f, 30.f) });
		Add(TEXT("Probe_Shard"), { X1Mesh(TEXT("Crystal"), TEXT("SM_X2_Crystal_0"), FVector(1.0, 1.0, 1.0), 8, 0.9f, 1.4f, 300.f, 700.f, 60.f, 0.5f, 1.1f, -900.f, 0.6f) });
		const FVector ChipSc(1.5, 1.2, 0.55), One(1.0, 1.0, 1.0);
		// 結晶の欠片（細長い両錐・4 種）: 重い側の 2 種（太い）と軽い側の 2 種（細い）を混ぜる
		auto Cry = [&](const TCHAR* Mat, int32 Kind, int32 N, float L0, float L1, float V0, float V1, float Cone, float S0, float S1, float Gz, float Drag, float Delay = 0.f)
		{
			static const TCHAR* Ms[4] = { TEXT("SM_X2_Crystal_0"), TEXT("SM_X2_Crystal_1"), TEXT("SM_X2_Crystal_2"), TEXT("SM_X2_Crystal_3") };
			return X1Mesh(Mat, Ms[Kind & 3], One, N, L0, L1, V0, V1, Cone, S0, S1, Gz, Drag, Delay);
		};
		// ---- 戦いの芯（xgear.CCFxSet ≥ 4）: 着弾 = 面（石・結晶・機体・守りの面）× 重さ（S・L・H）----
		//   主 = 絵のコマ送りの破裂（刃が伸びて、根元から欠けて、欠片になって飛ぶ = 形が年齢で変わる）/ 副 = 結晶の欠片のメッシュ・火花・かけら / 地 = 面の光の跡・コマ送りの塵
		Add(TEXT("Hit_Stone_S"), { X1Card(TEXT("FbBurst"), 1, 84.f, 104.f, 0.16f, 0.18f), X1Sparks(TEXT("^SparkW@N"), 3, 0.14f, 0.26f, 600.f, 1500.f, 60.f, 5.f, 18.f, 8.f, 40.f, -900.f, 0.02f),
		                           X1Mesh(TEXT("^Chip@N"), TEXT("SM_CC_VfxShard"), ChipSc, 2, 0.40f, 0.70f, 250.f, 600.f, 55.f, 0.05f, 0.10f, -2400.f, 0.22f, 0.02f), X1Quad(TEXT("^MarkStone@N"), 64.f, 0.50f),
		                           X1Puff(TEXT("FbDust@N"), 1, 60.f, 90.f, 0.45f, 0.60f, 6.f, 15.f, 50.f, 30.f, 0.02f) });
		Add(TEXT("Hit_Stone_L"), { X1Card(TEXT("FbBurst"), 1, 150.f, 184.f, 0.20f, 0.22f), X1Sparks(TEXT("^SparkW@N"), 7, 0.18f, 0.34f, 600.f, 1700.f, 65.f, 5.f, 26.f, 9.f, 60.f, -900.f, 0.02f),
		                           X1Sparks(TEXT("^Spark"), 4, 0.14f, 0.26f, 800.f, 1900.f, 50.f, 6.f, 22.f, 10.f, 50.f, -500.f, 0.02f),
		                           X1Mesh(TEXT("^Chip@N"), TEXT("SM_CC_VfxShard"), ChipSc, 4, 0.50f, 0.90f, 250.f, 650.f, 60.f, 0.05f, 0.11f, -2400.f, 0.22f, 0.03f),
		                           X1Quad(TEXT("^MarkStone@N"), 124.f, 0.75f), X1Puff(TEXT("FbDust@N"), 2, 110.f, 170.f, 0.70f, 1.00f, 14.f, 20.f, 70.f, 40.f, 0.03f) });
		Add(TEXT("Hit_Stone_H"), { X1Card(TEXT("FbBurstH"), 1, 380.f, 430.f, 0.32f, 0.34f),
		                           X1Sparks(TEXT("^SparkW@N"), 14, 0.22f, 0.44f, 600.f, 1700.f, 82.f, 8.f, 36.f, 14.f, 90.f, -2600.f, 0.02f), X1Sparks(TEXT("^Spark"), 5, 0.16f, 0.30f, 700.f, 1600.f, 78.f, 8.f, 30.f, 14.f, 70.f, -1800.f, 0.03f),
		                           X1Mesh(TEXT("^Chip@N"), TEXT("SM_CC_VfxShard"), ChipSc, 14, 0.70f, 1.30f, 450.f, 1300.f, 70.f, 0.14f, 0.34f, -2400.f, 0.22f, 0.04f),
		                           X1Quad(TEXT("^MarkStone@N"), 330.f, 1.60f), X1Puff(TEXT("FbDust@N"), 3, 160.f, 260.f, 0.80f, 1.20f, 90.f, 40.f, 150.f, 30.f, 0.04f) });
		Add(TEXT("Hit_Crys_S"),  { X1Card(TEXT("FbBurst"), 1, 80.f, 98.f, 0.15f, 0.17f), X1Sparks(TEXT("^SparkC@N"), 3, 0.12f, 0.22f, 700.f, 1700.f, 55.f, 5.f, 18.f, 8.f, 40.f, -600.f, 0.02f),
		                           Cry(TEXT("CrystalN@N"), 0, 2, 0.35f, 0.60f, 300.f, 700.f, 60.f, 0.10f, 0.18f, -2200.f, 0.20f, 0.02f), X1Quad(TEXT("^MarkCrys@N"), 70.f, 0.45f) });
		Add(TEXT("Hit_Crys_L"),  { X1Card(TEXT("FbBurst"), 1, 140.f, 172.f, 0.19f, 0.21f), X1Sparks(TEXT("^SparkC@N"), 6, 0.14f, 0.28f, 800.f, 2000.f, 60.f, 5.f, 24.f, 9.f, 56.f, -600.f, 0.02f),
		                           Cry(TEXT("CrystalN@N"), 1, 4, 0.40f, 0.75f, 350.f, 900.f, 65.f, 0.14f, 0.30f, -2200.f, 0.18f, 0.02f), Cry(TEXT("CrystalN@N"), 2, 2, 0.45f, 0.80f, 300.f, 700.f, 60.f, 0.12f, 0.22f, -2200.f, 0.18f, 0.03f),
		                           X1Quad(TEXT("^MarkCrys@N"), 130.f, 0.65f) });
		Add(TEXT("Hit_Crys_H"),  { X1Card(TEXT("FbBurstH"), 1, 360.f, 410.f, 0.30f, 0.32f),
		                           X1Sparks(TEXT("^SparkC@N"), 14, 0.20f, 0.44f, 1000.f, 3000.f, 75.f, 7.f, 32.f, 12.f, 90.f, -500.f, 0.02f), X1Sparks(TEXT("^Spark"), 8, 0.20f, 0.40f, 1000.f, 2800.f, 70.f, 8.f, 30.f, 14.f, 80.f, -400.f, 0.03f),
		                           Cry(TEXT("CrystalN@N"), 0, 8, 0.60f, 1.10f, 500.f, 1500.f, 70.f, 0.20f, 0.46f, -2200.f, 0.18f, 0.03f), Cry(TEXT("CrystalN@N"), 3, 8, 0.60f, 1.10f, 400.f, 1200.f, 75.f, 0.16f, 0.40f, -2200.f, 0.18f, 0.04f),
		                           X1Quad(TEXT("^MarkCrys@N"), 330.f, 0.90f) });
		Add(TEXT("Hit_Hull_S"),  { X1Card(TEXT("FbBurst"), 1, 96.f, 124.f, 0.14f, 0.16f, 9.f), X1Sparks(TEXT("^Spark"), 5, 0.12f, 0.24f, 900.f, 2200.f, 60.f, 5.f, 20.f, 8.f, 46.f, -700.f, 0.02f), Cry(TEXT("Crystal"), 0, 2, 0.25f, 0.45f, 400.f, 1000.f, 70.f, 0.08f, 0.16f, -1500.f, 0.6f, 0.02f) });
		Add(TEXT("Hit_Hull_L"),  { X1Card(TEXT("FbBurst"), 1, 144.f, 176.f, 0.18f, 0.20f, 11.f), X1Sparks(TEXT("^Spark"), 9, 0.16f, 0.32f, 900.f, 2400.f, 70.f, 6.f, 26.f, 10.f, 64.f, -700.f, 0.02f),
		                           X1Sparks(TEXT("^Spark"), 4, 0.14f, 0.26f, 800.f, 2000.f, 50.f, 6.f, 22.f, 10.f, 50.f, -400.f, 0.03f),
		                           X1Mesh(TEXT("^ChipM@N"), TEXT("SM_CC_VfxShard"), ChipSc, 3, 0.45f, 0.80f, 300.f, 800.f, 60.f, 0.04f, 0.09f, -2400.f, 0.22f, 0.03f) });
		Add(TEXT("Hit_Hull_H"),  { X1Card(TEXT("FbBurstH"), 1, 200.f, 230.f, 0.26f, 0.28f), X1Card(TEXT("FbBurst"), 1, 100.f, 130.f, 0.18f, 0.22f, 50.f, 0.04f),
		                           Cry(TEXT("Crystal"), 1, 7, 0.30f, 0.55f, 400.f, 1100.f, 75.f, 0.18f, 0.42f, -1500.f, 0.9f, 0.02f),
		                           X1Sparks(TEXT("^Spark"), 20, 0.18f, 0.38f, 900.f, 2200.f, 80.f, 7.f, 28.f, 12.f, 74.f, -700.f, 0.03f),
		                           X1Mesh(TEXT("^ChipM@N"), TEXT("SM_CC_VfxShard"), ChipSc, 8, 0.60f, 1.10f, 450.f, 1300.f, 70.f, 0.06f, 0.15f, -2400.f, 0.22f, 0.04f) });
		Add(TEXT("Hit_Shield_S"), { X1Card(TEXT("FbBurst"), 1, 70.f, 88.f, 0.14f, 0.16f), X1Sparks(TEXT("^Spark"), 2, 0.10f, 0.18f, 600.f, 1400.f, 70.f, 5.f, 16.f, 8.f, 34.f, 0.f, 0.02f) });
		Add(TEXT("Hit_Shield_L"), { X1Card(TEXT("FbBurst"), 1, 120.f, 150.f, 0.17f, 0.19f), X1Sparks(TEXT("^Spark"), 5, 0.12f, 0.24f, 700.f, 1700.f, 75.f, 6.f, 20.f, 9.f, 46.f, 0.f, 0.02f),
		                            Cry(TEXT("Crystal"), 0, 2, 0.30f, 0.50f, 300.f, 800.f, 70.f, 0.10f, 0.18f, -1500.f, 0.6f, 0.02f) });
		Add(TEXT("Hit_Shield_H"), { X1Card(TEXT("FbBurstH"), 1, 360.f, 410.f, 0.28f, 0.30f), X1Sparks(TEXT("^Spark"), 14, 0.18f, 0.40f, 900.f, 2600.f, 80.f, 8.f, 30.f, 13.f, 80.f, 0.f, 0.02f),
		                            Cry(TEXT("Crystal"), 1, 8, 0.35f, 0.65f, 400.f, 1200.f, 75.f, 0.14f, 0.32f, -1500.f, 0.6f, 0.02f) });
		// ---- 撃破: 砕ける瞬間（重い破裂 2 枚をずらして）→ 結晶の欠片が飛ぶ → 塵が昇る → 火の粉が残る ----
		Add(TEXT("Kill_Burst"), { X1Card(TEXT("FbBurstH"), 1, 760.f, 840.f, 0.50f, 0.54f), X1Card(TEXT("FbBurstH"), 1, 460.f, 540.f, 0.40f, 0.46f, 40.f, 0.07f),
		                          X1Card(TEXT("^BurstC@N"), 5, 60.f, 130.f, 0.16f, 0.26f, 170.f, 0.30f, 0.8f),
		                          X1Sparks(TEXT("^Spark"), 14, 0.22f, 0.55f, 900.f, 2600.f, 150.f, 9.f, 18.f, 20.f, 64.f, -700.f, 0.02f), X1Sparks(TEXT("^SparkW@N"), 10, 0.20f, 0.46f, 800.f, 2400.f, 150.f, 7.f, 18.f, 13.f, 54.f, -900.f, 0.03f),
		                          Cry(TEXT("Crystal"), 2, 12, 0.7f, 1.1f, 500.f, 1500.f, 80.f, 0.26f, 0.60f, -1500.f, 0.9f, 0.02f), Cry(TEXT("Crystal"), 1, 16, 0.6f, 1.0f, 600.f, 1700.f, 85.f, 0.20f, 0.50f, -1500.f, 0.9f, 0.03f),
		                          X1Mesh(TEXT("^ChipM@N"), TEXT("SM_CC_VfxShard"), ChipSc, 8, 0.9f, 1.5f, 450.f, 1300.f, 75.f, 0.10f, 0.24f, -2400.f, 0.22f, 0.04f),
		                          X1Card(TEXT("FbBurst"), 1, 520.f, 600.f, 0.20f, 0.22f), Cry(TEXT("Crystal"), 0, 26, 0.5f, 0.9f, 700.f, 2200.f, 85.f, 0.08f, 0.20f, -1700.f, 0.7f, 0.02f),
		                          X1Sparks(TEXT("^Spark"), 16, 0.80f, 1.40f, 90.f, 320.f, 70.f, 9.f, 26.f, 15.f, 46.f, 170.f, 0.16f),
		                          X1Quad(TEXT("^MarkTeam"), 520.f, 1.20f, 0.f), X1Puff(TEXT("Glint"), 16, 50.f, 120.f, 0.9f, 1.6f, 220.f, 40.f, 160.f, 60.f, 0.20f),
		                          Cry(TEXT("Crystal"), 0, 8, 1.1f, 1.7f, 120.f, 380.f, 60.f, 0.14f, 0.30f, -60.f, 0.6f, 0.22f) });
		// ---- 割れた（重い一撃）: ディフェンダーの壁の節・天蓋 = 持ち主の色の結晶が砕けて飛ぶ（壁の切り子と同じ欠片）----
		Add(TEXT("Break_Wall"),   { X1Card(TEXT("FbBurstH"), 1, 380.f, 440.f, 0.30f, 0.32f), Cry(TEXT("Crystal"), 2, 12, 0.7f, 1.1f, 500.f, 1500.f, 80.f, 0.60f, 1.30f, -2000.f, 0.3f, 0.02f),
		                            Cry(TEXT("Crystal"), 3, 10, 0.7f, 1.1f, 400.f, 1300.f, 85.f, 0.50f, 1.10f, -2000.f, 0.3f, 0.03f), Cry(TEXT("Crystal"), 0, 14, 0.6f, 1.0f, 600.f, 1900.f, 85.f, 0.25f, 0.60f, -2000.f, 0.3f, 0.02f), X1Puff(TEXT("Glint"), 10, 60.f, 130.f, 0.5f, 0.9f, 200.f, 100.f, 400.f, -200.f, 0.04f),
		                            X1Sparks(TEXT("^Spark"), 12, 0.20f, 0.45f, 800.f, 2400.f, 85.f, 8.f, 26.f, 13.f, 70.f, -500.f, 0.02f) });
		Add(TEXT("Break_Canopy"), { X1Card(TEXT("FbBurstH"), 1, 700.f, 800.f, 0.40f, 0.44f), Cry(TEXT("Crystal"), 2, 16, 0.8f, 1.4f, 500.f, 1700.f, 150.f, 0.50f, 1.40f, -1500.f, 0.6f, 0.02f),
		                            Cry(TEXT("Crystal"), 1, 16, 0.7f, 1.2f, 600.f, 1900.f, 150.f, 0.30f, 0.80f, -1500.f, 0.6f, 0.03f),
		                            X1Sparks(TEXT("^Spark"), 18, 0.24f, 0.55f, 900.f, 2800.f, 150.f, 8.f, 26.f, 14.f, 76.f, -500.f, 0.02f) });
		// ---- 弾の姿（素材の回）: 結晶の矢じり（メッシュ）+ 十字に組んだ尾（筋が後ろへ流れる）。速さと寿命 = 前の回の表と同じ（主射撃の表）----
		//   板の決まり（向きの部品を切る・粒の速度の向きへ = 効果の前の軸）を借りて、速さを弾の速さに。尾 = 幅の倍率を負に（後ろへ伸びる）
		auto Bolt = [&](const TCHAR* Mat, const TCHAR* Mesh, const FVector& Sc, float Speed, float Life)
		{
			FEm E = X1Quad(Mat, 100.f, Life);
			E.Mesh = Mesh; E.MeshScale = Sc;
			for (FOv& O : E.Ov)
			{
				if (O.Key == TEXT("RandomRangeFloat.Minimum") || O.Key == TEXT("RandomRangeFloat.Maximum")) { O.A = Speed; }
				if (O.Key == TEXT("InitializeParticle.Position Offset")) { O.A = 0.f; }
			}
			E.Ov.Add(OF(TEXT("SolveForcesAndVelocity.Speed Limit"), 40000.f));
			return E;
		};
		Add(TEXT("Tracer_Pulse"),  { Bolt(TEXT("Bolt"), TEXT("SM_X2_Bolt_2"), FVector(1.20, 1.4, 1.4), 17000.f, 1.04f), X1Tracer(TEXT("^TrPulse"), 17000.f, 1.04f, 24.f, 560.f) });
		Add(TEXT("Tracer_Heavy"),  { Bolt(TEXT("Bolt"), TEXT("SM_X2_Bolt_2"), FVector(2.20, 2.6, 2.6), 11000.f, 1.31f), X1Tracer(TEXT("^TrHeavy"), 11000.f, 1.31f, 40.f, 760.f) });
		Add(TEXT("Tracer_Needle"), { Bolt(TEXT("Bolt"), TEXT("SM_X2_Bolt_2"), FVector(1.60, 0.8, 0.8), 19000.f, 0.84f), X1Tracer(TEXT("^TrNeedle"), 19000.f, 0.84f, 18.f, 900.f) });
		Add(TEXT("Tracer_Dart"),   { Bolt(TEXT("Bolt"), TEXT("SM_X2_Bolt_2"), FVector(1.00, 1.4, 1.4), 9000.f, 0.14f), X1Tracer(TEXT("^TrDart"), 9000.f, 0.14f, 36.f, 460.f) });
		// ---- 発射の光: 前の回の舌と十字 + 砲口の小さい破裂（コマ送り）。重い砲は塵も ----
		auto Muz = [&](const TCHAR* Name, float K)
		{
			const FString P = Name;
			Add(*(P + TEXT("Pulse")),  { X1Tongue(TEXT("^Tongue"), 2, 0.12f, 7.f, 26.f * K, 120.f * K), X1Tongue(TEXT("^Tongue"), 2, 0.11f, 82.f, 16.f * K, 70.f * K, 0.01f), X1Card(TEXT("FbBurst"), 1, 120.f * K, 140.f * K, 0.12f, 0.13f),
			                             X1Sparks(TEXT("^Spark"), 2, 0.06f, 0.11f, 1400.f, 2400.f, 9.f, 6.f, 14.f * K, 9.f, 28.f * K, 0.f, 0.02f) });
			Add(*(P + TEXT("Heavy")),  { X1Tongue(TEXT("^Tongue"), 1, 0.18f, 0.f, 78.f * K, 250.f * K), X1Tongue(TEXT("^Tongue"), 6, 0.17f, 84.f, 40.f * K, 170.f * K, 0.02f), X1Card(TEXT("FbBurstH"), 1, 270.f * K, 310.f * K, 0.18f, 0.20f), X1Puff(TEXT("Glint"), 5, 40.f * K, 90.f * K, 0.14f, 0.24f, 40.f, 200.f, 700.f, 0.f),
			                             X1Sparks(TEXT("^Spark"), 7, 0.10f, 0.22f, 1200.f, 2800.f, 22.f, 9.f, 20.f * K, 14.f, 48.f * K, 0.f, 0.03f) });
			Add(*(P + TEXT("Needle")), { X1Tongue(TEXT("^Tongue"), 1, 0.10f, 0.f, 15.f * K, 210.f * K), X1Card(TEXT("FbBurst"), 1, 66.f * K, 78.f * K, 0.09f, 0.09f) });
			Add(*(P + TEXT("Dart")),   { X1Tongue(TEXT("^Tongue"), 3, 0.13f, 20.f, 22.f * K, 86.f * K), X1Tongue(TEXT("^Tongue"), 2, 0.11f, 82.f, 16.f * K, 64.f * K, 0.01f), X1Card(TEXT("FbBurst"), 1, 86.f * K, 100.f * K, 0.10f, 0.11f),
			                             X1Sparks(TEXT("^Spark"), 3, 0.08f, 0.14f, 700.f, 1300.f, 34.f, 6.f, 12.f * K, 9.f, 24.f * K, 0.f, 0.02f) });
			Add(*(P + TEXT("Arc")),    { X1Tongue(TEXT("^Tongue"), 7, 0.11f, 60.f, 20.f * K, 96.f * K), X1Card(TEXT("FbBurst"), 1, 110.f * K, 128.f * K, 0.10f, 0.11f),
			                             X1Sparks(TEXT("^Spark"), 6, 0.06f, 0.13f, 1600.f, 3000.f, 30.f, 6.f, 12.f * K, 9.f, 26.f * K, 0.f, 0.02f) });
		};
		Muz(TEXT("Muzzle_"), 1.f);
		Muz(TEXT("MuzzleO_"), 0.8f);
		for (FSysDef& D : T) { if (D.Name.StartsWith(TEXT("Muzzle"))) { for (FEm& E : D.Ems) { E.bLocal = true; } } }
		// ---- スキルと奥の手（xgear.CCFxSet ≥ 5）: 出た瞬間。コマ送りの破裂（濃い色）+ 結晶の欠片のメッシュ + コマ送りの塵。前の回の立つ刃（TongueS）と輪は残す ----
		Add(TEXT("Sk_Impact"),  { X1Card(TEXT("^Charge"), 1, 300.f, 320.f, 0.08f, 0.08f), X1Card(TEXT("FbBurstS"), 1, 250.f, 290.f, 0.24f, 0.26f, 0.f, 0.07f), X1Tongue(TEXT("^TongueS"), 14, 0.28f, 78.f, 60.f, 380.f, 0.07f),
		                          Cry(TEXT("Crystal"), 2, 16, 0.5f, 0.9f, 500.f, 1400.f, 85.f, 0.18f, 0.44f, -1500.f, 0.6f, 0.07f),
		                          X1Puff(TEXT("Glint"), 10, 40.f, 90.f, 0.5f, 0.9f, 400.f, 200.f, 700.f, 0.f, 0.08f), X1Sparks(TEXT("^Spark"), 18, 0.20f, 0.45f, 1200.f, 3200.f, 85.f, 7.f, 30.f, 12.f, 90.f, -300.f, 0.07f) });
		Add(TEXT("Sk_Pulse"),   { X1Card(TEXT("^Charge"), 1, 240.f, 260.f, 0.08f, 0.08f), X1Card(TEXT("FbBurstS"), 1, 380.f, 430.f, 0.24f, 0.26f, 0.f, 0.07f), X1Sparks(TEXT("^Spark"), 26, 0.20f, 0.45f, 1800.f, 4200.f, 88.f, 6.f, 40.f, 10.f, 120.f, 0.f, 0.08f),
		                          X1Quad(TEXT("^RingT"), 3200.f, 0.55f, 0.08f, 6.f), X1Quad(TEXT("^RingT"), 1700.f, 0.45f, 0.18f, 6.f), X1Sparks(TEXT("^SparkC@N"), 16, 0.18f, 0.40f, 1200.f, 3200.f, 88.f, 6.f, 30.f, 10.f, 80.f, 0.f, 0.02f) });
		Add(TEXT("Sk_Ray_Strike"), { X1Tongue(TEXT("^TongueS"), 1, 0.30f, 0.f, 260.f, 5200.f), X1Card(TEXT("FbBurstS"), 1, 760.f, 860.f, 0.36f, 0.38f), X1Tongue(TEXT("^TongueS"), 3, 0.24f, 3.f, 90.f, 3600.f, 0.03f),
		                             X1Tongue(TEXT("^TongueS"), 10, 0.26f, 66.f, 70.f, 600.f, 0.03f), X1Quad(TEXT("^RingT"), 1500.f, 0.50f, 0.f, 6.f),
		                             Cry(TEXT("Crystal"), 2, 14, 0.6f, 1.1f, 600.f, 1800.f, 80.f, 0.20f, 0.46f, -1500.f, 0.6f, 0.03f), Cry(TEXT("Crystal"), 0, 16, 0.5f, 0.9f, 700.f, 2000.f, 85.f, 0.12f, 0.30f, -1500.f, 0.6f, 0.03f),
		                             X1Card(TEXT("FbBurstH"), 1, 420.f, 480.f, 0.20f, 0.22f), X1Puff(TEXT("Glint"), 16, 40.f, 100.f, 0.6f, 1.2f, 500.f, 200.f, 800.f, 0.f, 0.05f), X1Sparks(TEXT("^Spark"), 24, 0.22f, 0.50f, 1400.f, 3800.f, 85.f, 8.f, 34.f, 14.f, 100.f, -400.f, 0.02f) });
		Add(TEXT("Sk_Wall"),    { X1Card(TEXT("FbBurstS"), 1, 440.f, 500.f, 0.22f, 0.24f), Cry(TEXT("Crystal"), 0, 12, 0.5f, 0.9f, 300.f, 900.f, 35.f, 0.20f, 0.55f, -1100.f, 0.5f, 0.02f),
		                          X1Puff(TEXT("FbDust@N"), 6, 160.f, 280.f, 0.8f, 1.2f, 520.f, 30.f, 110.f, 40.f, 0.03f), X1Sparks(TEXT("^Spark"), 14, 0.16f, 0.36f, 600.f, 1800.f, 40.f, 6.f, 24.f, 10.f, 60.f, -300.f, 0.02f) });
		Add(TEXT("Sk_Wall_End"), { X1Card(TEXT("FbBurstS"), 1, 620.f, 700.f, 0.26f, 0.28f), Cry(TEXT("Crystal"), 2, 18, 0.6f, 1.1f, 200.f, 800.f, 180.f, 0.60f, 1.40f, -1500.f, 0.6f), Cry(TEXT("Crystal"), 3, 16, 0.6f, 1.1f, 200.f, 700.f, 180.f, 0.50f, 1.20f, -1500.f, 0.6f, 0.02f),
		                           X1Puff(TEXT("FbDust@N"), 6, 200.f, 340.f, 0.9f, 1.4f, 520.f, 30.f, 120.f, 30.f, 0.04f) });
		Add(TEXT("Sk_Split"),   { X1Card(TEXT("^BurstC@N"), 4, 90.f, 180.f, 0.14f, 0.24f, 120.f), X1Card(TEXT("FbBurst"), 1, 240.f, 280.f, 0.18f, 0.20f), X1Quad(TEXT("^RingS"), 620.f, 0.32f, 0.f, 6.f),
		                          Cry(TEXT("Crystal"), 1, 18, 0.35f, 0.6f, 300.f, 900.f, 180.f, 0.25f, 0.60f, -1500.f, 0.9f, 0.02f) });
		Add(TEXT("Sk_Pop"),     { X1Card(TEXT("FbBurst"), 1, 220.f, 260.f, 0.18f, 0.20f), X1Card(TEXT("^BurstC@N"), 4, 80.f, 170.f, 0.14f, 0.24f, 60.f, 0.f, 0.9f),
		                          Cry(TEXT("Crystal"), 0, 14, 0.45f, 0.8f, 350.f, 1000.f, 180.f, 0.30f, 0.80f, -1500.f, 0.9f, 0.02f) });
		Add(TEXT("Sk_Break"),   { X1Card(TEXT("FbBurst"), 1, 240.f, 280.f, 0.16f, 0.18f), X1Mesh(TEXT("^ChipM@N"), TEXT("SM_CC_VfxShard"), ChipSc, 9, 0.5f, 0.9f, 350.f, 1000.f, 180.f, 0.06f, 0.14f, -2400.f, 0.22f, 0.03f),
		                          Cry(TEXT("Crystal"), 3, 6, 0.4f, 0.7f, 300.f, 900.f, 180.f, 0.14f, 0.30f, -1500.f, 0.6f, 0.02f), X1Sparks(TEXT("^SparkW@N"), 10, 0.14f, 0.30f, 700.f, 2000.f, 180.f, 5.f, 22.f, 8.f, 56.f, -900.f, 0.02f) });
		Add(TEXT("Sk_Dash"),    { X1Card(TEXT("FbBurstS"), 1, 300.f, 350.f, 0.16f, 0.18f), X1Tongue(TEXT("^TongueS"), 7, 0.32f, 14.f, 46.f, 760.f), X1Sparks(TEXT("^Spark"), 14, 0.16f, 0.32f, 1400.f, 3200.f, 9.f, 6.f, 40.f, 10.f, 110.f, 0.f, 0.f),
		                          Cry(TEXT("Crystal"), 1, 10, 0.35f, 0.6f, 600.f, 1600.f, 30.f, 0.30f, 0.70f, -1500.f, 0.9f, 0.02f) });
		Add(TEXT("Sk_Drone_Bite"), { X1Card(TEXT("FbBurst"), 1, 200.f, 240.f, 0.14f, 0.16f), X1Tongue(TEXT("^TongueS"), 6, 0.18f, 70.f, 24.f, 240.f), X1Sparks(TEXT("^SparkW@N"), 8, 0.12f, 0.26f, 700.f, 1800.f, 85.f, 5.f, 20.f, 8.f, 50.f, -900.f, 0.02f) });
		Add(TEXT("Sk_Fly_Up"),  { X1Quad(TEXT("^RingS"), 620.f, 0.36f, 0.f, 6.f), X1Puff(TEXT("FbDust@N"), 8, 160.f, 300.f, 0.7f, 1.1f, 160.f, 60.f, 200.f, -60.f), X1Sparks(TEXT("^Spark"), 14, 0.16f, 0.34f, 500.f, 1500.f, 80.f, 6.f, 22.f, 10.f, 54.f, -900.f, 0.02f) });
		Add(TEXT("Sk_Fly_Land"), { X1Quad(TEXT("^RingS"), 760.f, 0.36f, 0.f, 6.f), X1Tongue(TEXT("^TongueS"), 8, 0.22f, 72.f, 44.f, 320.f), X1Quad(TEXT("^MarkStone@N"), 300.f, 0.90f, 0.f),
		                           X1Mesh(TEXT("^Chip@N"), TEXT("SM_CC_VfxShard"), ChipSc, 8, 0.5f, 0.9f, 300.f, 900.f, 75.f, 0.10f, 0.24f, -2400.f, 0.22f, 0.02f), X1Puff(TEXT("FbDust@N"), 8, 180.f, 320.f, 0.8f, 1.2f, 200.f, 50.f, 160.f, 30.f, 0.03f) });
		// ---- 場（xgear.CCFxSet ≥ 6）: 前の回の場の効果（Fd_*）を写して替える ----
		//   星形の粒（BurstF / BurstG）→ きらめきの絵の粒（Glint / GlintG・大きさ 0.55 倍）/ 面に貼る輪の板（RingF / RingG）= 外す（輪は床の輪のメッシュが描く = XGearCCCombatView5）
		//   そのほかの層（光の刃・塵・火花）= 前の回の材のまま（"^"）。持ち主の色の出来事には、結晶の欠片がゆっくり昇る層を足す
		for (const FSysDef& D0 : Table2())
		{
			if (!D0.Name.StartsWith(TEXT("Fd_")) || D0.Name.EndsWith(TEXT("_Neg"))) { continue; }
			FSysDef D;
			D.Name = D0.Name;
			bool bTeam = false;
			for (const FEm& E0 : D0.Ems)
			{
				FEm E = E0;
				const bool bN = E.Mat.EndsWith(TEXT("@N"));
				const FString Base = bN ? E.Mat.LeftChop(2) : E.Mat;
				if (Base == TEXT("RingF") || Base == TEXT("RingG")) { continue; }
				if (Base == TEXT("BurstF") || Base == TEXT("BurstG"))
				{
					E.Mat = (Base == TEXT("BurstF")) ? TEXT("Glint") : TEXT("GlintG@N");
					for (FOv& O : E.Ov) { if (O.Key.Contains(TEXT("Uniform Sprite Size"))) { O.A *= 0.55f; } }
				}
				else if (!E.Mat.StartsWith(TEXT("#"))) { E.Mat = FString(TEXT("^")) + E.Mat; }
				if (!bN) { bTeam = true; }
				D.Ems.Add(E);
			}
			if (D.Name == TEXT("Fd_Capture") || D.Name == TEXT("Fd_End") || D.Name == TEXT("Fd_Lead") || D.Name == TEXT("Fd_Respawn"))
			{
				const bool bBig = D.Name == TEXT("Fd_End");
				D.Ems.Add(Cry(TEXT("Crystal"), 0, bBig ? 30 : 16, 1.2f, 2.0f, 300.f, 900.f, 40.f, 0.20f, 0.50f, -120.f, 0.5f, 0.12f));
				D.Ems.Add(Cry(TEXT("Crystal"), 3, bBig ? 16 : 8, 1.0f, 1.8f, 400.f, 1100.f, 55.f, 0.16f, 0.36f, -160.f, 0.5f, 0.16f));
			}
			if (D.Name == TEXT("Fd_Lost") || D.Name == TEXT("Fd_ZoneLost")) { D.Ems.Add(Cry(TEXT("CrystalG@N"), 1, 12, 1.0f, 1.6f, 100.f, 400.f, 80.f, 0.16f, 0.40f, -500.f, 0.4f, 0.05f)); }
			if (D.Name == TEXT("Fd_Bridge_Land")) { D.Ems.Add(X1Puff(TEXT("FbDustD@N"), 12, 500.f, 1000.f, 1.2f, 2.0f, 700.f, 100.f, 380.f, 50.f, 0.03f)); }
			if (D.Name == TEXT("Fd_Bridge_Creak")) { D.Ems.Add(X1Puff(TEXT("FbDustD@N"), 5, 240.f, 480.f, 0.9f, 1.4f, 300.f, 10.f, 60.f, -260.f, 0.02f)); }
			if (D.Ems.Num() == 0) { continue; }
			T.Add(MoveTemp(D));
		}
		// ---- 技の VFX の抜けを埋める回（Ric 2026-12-06・tools/look/beta/vfx_m1/gap_design.md）: 頭 Gp_ = XGearCCFx2::GapFx が出す（xgear.CCFxGap 1・効果の版 2 以上）----
		//   効果の前の軸 = 呼ぶ側が決める（上へ = 縦の向き・面の法線・進む向き）。続く状態の物は呼ぶ側が間をおいて何度も出す（1 回 = 小さい束）
		//   色 = docs/92 §2（回復 緑 H・封印 紫 P・減速 水色 B・破甲 橙赤 R・麻痺 琥珀 = 前の回の SparkW / TongueG / GlintG）。誰の技か = チームの色の物（@N の無い名前）
		Add(TEXT("Gp_HealPlus"),   { X1Puff(TEXT("PlusH@N"), 3, 30.f, 46.f, 0.85f, 1.10f, 70.f, 20.f, 60.f, 150.f), X1Puff(TEXT("GlintH@N"), 3, 10.f, 18.f, 0.6f, 0.9f, 90.f, 30.f, 90.f, 120.f, 0.05f) });
		Add(TEXT("Gp_HealMote"),   { X1Puff(TEXT("GlintH@N"), 3, 8.f, 15.f, 0.7f, 1.0f, 30.f, 10.f, 40.f, 80.f) });
		Add(TEXT("Gp_StunSpark"),  { X1Sparks(TEXT("^SparkW@N"), 6, 0.10f, 0.22f, 300.f, 900.f, 70.f, 3.f, 14.f, 5.f, 30.f, -600.f) });
		Add(TEXT("Gp_StunRelease"), { X1Sparks(TEXT("^SparkW@N"), 16, 0.16f, 0.32f, 600.f, 1600.f, 180.f, 4.f, 24.f, 7.f, 40.f, -500.f), X1Tongue(TEXT("^TongueG@N"), 8, 0.22f, 85.f, 26.f, 150.f),
		                              X1Puff(TEXT("GlintG@N"), 5, 12.f, 22.f, 0.5f, 0.8f, 60.f, 40.f, 120.f, 40.f, 0.04f) });
		Add(TEXT("Gp_BreakChip"),  { Cry(TEXT("CrystalR@N"), 0, 3, 0.5f, 0.8f, 80.f, 220.f, 60.f, 0.10f, 0.18f, -1400.f, 0.4f) });
		Add(TEXT("Gp_BreakEmber"), { X1Sparks(TEXT("SparkR@N"), 4, 0.5f, 0.9f, 40.f, 120.f, 40.f, 3.f, 8.f, 5.f, 14.f, 180.f) });
		Add(TEXT("Gp_SlowDrip"),   { X1Sparks(TEXT("SparkB@N"), 4, 0.35f, 0.55f, 60.f, 160.f, 25.f, 3.f, 16.f, 5.f, 28.f, -1600.f), X1Puff(TEXT("GlintB@N"), 2, 8.f, 14.f, 0.4f, 0.6f, 40.f, 10.f, 30.f, -300.f) });
		Add(TEXT("Gp_SealMote"),   { X1Puff(TEXT("GlintP@N"), 4, 10.f, 20.f, 0.7f, 1.1f, 60.f, 10.f, 40.f, -60.f) });
		Add(TEXT("Gp_SkillHit"),   { X1Card(TEXT("FbBurst"), 1, 150.f, 190.f, 0.16f, 0.18f), X1Sparks(TEXT("^Spark"), 10, 0.14f, 0.30f, 700.f, 2000.f, 75.f, 6.f, 22.f, 10.f, 60.f, -700.f, 0.02f),
		                             Cry(TEXT("Crystal"), 1, 5, 0.30f, 0.55f, 400.f, 1100.f, 75.f, 0.12f, 0.30f, -1500.f, 0.6f, 0.02f) });
		Add(TEXT("Gp_DashSpark"),  { X1Sparks(TEXT("^SparkW@N"), 5, 0.10f, 0.20f, 500.f, 1400.f, 35.f, 4.f, 16.f, 6.f, 34.f, -900.f) });
		Add(TEXT("Gp_BreakArm"),   { X1Card(TEXT("^Charge"), 1, 160.f, 180.f, 0.12f, 0.12f), X1Sparks(TEXT("SparkR@N"), 8, 0.14f, 0.26f, 300.f, 800.f, 180.f, 3.f, 12.f, 5.f, 24.f, 0.f, 0.06f) });
		Add(TEXT("Gp_BlastDust"),  { X1Puff(TEXT("FbDust@N"), 6, 120.f, 220.f, 0.6f, 0.9f, 300.f, 60.f, 160.f, 30.f) });
		Add(TEXT("Gp_PushSpark"),  { X1Sparks(TEXT("^SparkW@N"), 6, 0.12f, 0.24f, 400.f, 1200.f, 60.f, 4.f, 18.f, 7.f, 36.f, -900.f), X1Puff(TEXT("FbDust@N"), 1, 90.f, 140.f, 0.5f, 0.7f, 20.f, 20.f, 60.f, 40.f) });
		Add(TEXT("Gp_BeamSnapG"),  { X1Sparks(TEXT("SparkH@N"), 10, 0.14f, 0.28f, 500.f, 1400.f, 180.f, 4.f, 16.f, 6.f, 30.f, -400.f), X1Puff(TEXT("GlintH@N"), 5, 12.f, 24.f, 0.5f, 0.8f, 40.f, 30.f, 90.f, 60.f, 0.03f) });
		Add(TEXT("Gp_BeamSnapA"),  { X1Sparks(TEXT("^SparkW@N"), 10, 0.14f, 0.28f, 500.f, 1400.f, 180.f, 4.f, 16.f, 6.f, 30.f, -400.f), X1Tongue(TEXT("^TongueG@N"), 4, 0.16f, 80.f, 18.f, 110.f) });
		Add(TEXT("Gp_RoadGlint"),  { X1Puff(TEXT("Glint"), 2, 14.f, 24.f, 0.4f, 0.6f, 10.f, 20.f, 60.f, 40.f) });
		Add(TEXT("Gp_RoadEnd"),    { X1Puff(TEXT("Glint"), 10, 14.f, 26.f, 0.6f, 0.9f, 200.f, 40.f, 120.f, 140.f) });
		Add(TEXT("Gp_FlyDust"),    { X1Puff(TEXT("FbDust@N"), 3, 140.f, 240.f, 0.6f, 0.9f, 120.f, 80.f, 200.f, 20.f) });
		Add(TEXT("Gp_DronePop"),   { X1Card(TEXT("FbBurst"), 1, 140.f, 170.f, 0.15f, 0.17f), Cry(TEXT("Crystal"), 2, 8, 0.35f, 0.60f, 300.f, 900.f, 180.f, 0.10f, 0.22f, -1500.f, 0.6f),
		                             X1Puff(TEXT("Glint"), 6, 12.f, 24.f, 0.5f, 0.8f, 30.f, 60.f, 160.f, 30.f, 0.03f) });
		Add(TEXT("Gp_DroneMote"),  { X1Puff(TEXT("Glint"), 1, 10.f, 16.f, 0.35f, 0.50f, 8.f, 10.f, 30.f, -20.f) });
		Add(TEXT("Gp_DroneBite"),  { X1Sparks(TEXT("^SparkW@N"), 3, 0.08f, 0.16f, 300.f, 800.f, 70.f, 3.f, 12.f, 5.f, 22.f, -800.f) });
		Add(TEXT("Gp_CloakBreak"), { X1Card(TEXT("^BurstC@N"), 3, 70.f, 140.f, 0.14f, 0.22f, 60.f), Cry(TEXT("CrystalP@N"), 1, 8, 0.4f, 0.7f, 300.f, 900.f, 180.f, 0.10f, 0.24f, -1500.f, 0.6f) });
		Add(TEXT("Gp_ScanPing"),   { X1Puff(TEXT("Glint"), 3, 18.f, 34.f, 0.4f, 0.6f, 20.f, 30.f, 80.f, 60.f), X1Sparks(TEXT("^SparkC@N"), 4, 0.12f, 0.20f, 300.f, 700.f, 30.f, 3.f, 20.f, 5.f, 40.f, 0.f) });
		Add(TEXT("Gp_LandMote"),   { X1Puff(TEXT("Glint"), 2, 12.f, 20.f, 0.6f, 0.9f, 150.f, 10.f, 40.f, 90.f) });
		// 🔴 RI1 段 1（X3・docs/96 §6.5・§6.6・設計 tools/look/beta/ri1/DESIGN_ri1.md §8.4・§8.5）: スローフィールドと回復の弾の副と地の層。色 = 氷（I）・黄緑（L）= 中立の色の材（縁の線だけがチームの色 = 材 IcePlate の側）
		Add(TEXT("Gp_X3Frost"),    { X1Puff(TEXT("MistI@N"), 2, 170.f, 270.f, 0.55f, 0.90f, 90.f, 30.f, 90.f, 40.f), X1Puff(TEXT("GlintI@N"), 4, 50.f, 90.f, 0.45f, 0.75f, 110.f, 30.f, 110.f, 60.f, 0.03f) });   // 広がる先の白いもや
		Add(TEXT("Gp_X3Chip"),     { Cry(TEXT("CrystalI@N"), 0, 5, 0.40f, 0.60f, 160.f, 400.f, 70.f, 0.14f, 0.30f, -1500.f, 0.4f), X1Puff(TEXT("GlintI@N"), 3, 36.f, 60.f, 0.35f, 0.50f, 30.f, 40.f, 140.f, -200.f) });   // 杭の根元から飛ぶ小さなかけら
		Add(TEXT("Gp_X3Mote"),     { X1Puff(TEXT("GlintI@N"), 3, 70.f, 120.f, 1.8f, 2.6f, 180.f, 60.f, 150.f, 110.f) });   // 場が続く間に昇る光の粒
		Add(TEXT("Gp_X3Shatter"),  { Cry(TEXT("CrystalI@N"), 1, 8, 0.50f, 0.80f, 180.f, 560.f, 80.f, 0.20f, 0.42f, -1200.f, 0.5f), X1Puff(TEXT("GlintI@N"), 4, 50.f, 90.f, 0.5f, 0.8f, 80.f, 40.f, 140.f, -120.f) });   // 終わり: 板と杭が砕けて持ち上がる
		Add(TEXT("Gp_X3JellyShard"), { Cry(TEXT("CrystalL@N"), 0, 3, 0.45f, 0.70f, 20.f, 90.f, 180.f, 0.09f, 0.18f, -160.f, 1.5f), X1Puff(TEXT("GlintL@N"), 2, 36.f, 60.f, 0.50f, 0.80f, 20.f, 10.f, 30.f, -30.f) });   // 傘の縁からちぎれて後ろへ流れる薄い欠片
		Add(TEXT("Gp_X3JellyHit"), { Cry(TEXT("CrystalL@N"), 0, 12, 0.45f, 0.75f, 150.f, 520.f, 180.f, 0.12f, 0.24f, -900.f, 0.8f), X1Puff(TEXT("GlintL@N"), 10, 45.f, 80.f, 0.6f, 1.0f, 70.f, 40.f, 140.f, -220.f, 0.03f) });   // 当たる: 傘がほどけて、光のかけらが味方へ降る
		Add(TEXT("Gp_X3Mist"),     { X1Puff(TEXT("MistI@N"), 2, 240.f, 380.f, 2.4f, 3.4f, 220.f, 15.f, 45.f, 12.f) });   // RI1 段 1b: 場が続く間に板の上を漂う氷のもや（続く 8 秒の動く層）
		Add(TEXT("Gp_X3Ribbon"),   { Ribbon3Probe() });   // リボンが組めるかの試し（動く出し手に付ける・材 Ribbon3 = リボンの使い道の旗つき）
		// 崩した版（批評の物差し）= 最初の層だけ（前の回の表と同じ決まり）
		{
			TArray<FSysDef> More;
			for (const FSysDef& D : T)
			{
				if (D.Name.StartsWith(TEXT("Probe_")) || D.Name.StartsWith(TEXT("Tracer_")) || D.Name.StartsWith(TEXT("Gp_")) || D.Ems.Num() < 2) { continue; }   // Gp_ = 崩した版では出さない（呼ぶ側が止める）
				FSysDef G = D; G.Name = D.Name + TEXT("_Neg"); G.Ems.SetNum(1);
				More.Add(MoveTemp(G));
			}
			T.Append(MoveTemp(More));
		}
		return T;
	}
}

#else   // 焼いたビルド = 空

int32 UXGearCCVfxBuild::Dump() { return 0; }
FString UXGearCCVfxBuild::BuildAssets() { return TEXT("NG エディタのビルドではない"); }
FString UXGearCCVfxBuild::BuildAll() { return TEXT("NG エディタのビルドではない"); }
FString UXGearCCVfxBuild::BuildSet2() { return TEXT("NG エディタのビルドではない"); }
FString UXGearCCVfxBuild::BuildMesh(const FString& Name, const TArray<float>& Verts, const TArray<int32>& Tris) { return TEXT("NG エディタのビルドではない"); }
FString UXGearCCVfxBuild::BuildSet3() { return TEXT("NG エディタのビルドではない"); }

#endif
