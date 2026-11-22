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
	struct FEm { FString Template, Mat; TArray<FOv> Ov; float PivotV = -1.f; };   // PivotV ≥ 0 = 粒の絵の軸（長さの向きの 0〜1）= 弾の筋を粒の後ろへ伸ばす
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
		                          SparksT(3, 0.50f, 0.95f, 900.f, 2200.f, 4.f, 40.f, 120.f, 70.f, 240.f, 0.f),
		                          SparksT(14, 1.40f, 2.80f, 60.f, 260.f, 70.f, 18.f, 14.f, 32.f, 26.f, 140.f) });   // ゆっくり昇る小さい火の粉（r3 = 1.6 秒後に残る光が無い）   // 上へ抜ける筋 = 少なく太く先細り（r2 = 細い線は安い・消え際の光条は丸いぼけに見えた = やめた）
		// ---- docs/93 P1 ②: 弾の筋（ビット 2・docs/92 §6.2 の撃ち分け）= 幅 cm・尾の秒 ----
		//   速さ = XGearCCTuning の主射撃の表（m/s × 100）・寿命 = 射程 ÷ 速さ × 1.6（飛んでいる間は薄れ切らない・止まったら部品ごと消す）
		Add(TEXT("Tracer_Pulse"),  { TracerSprite(17000.f, 1.04f, 26.f, 460.f) });    // 短く明るい・間が詰まる（r1 = 太く長く味方を隠した → 細く短く）
		Add(TEXT("Tracer_Heavy"),  { TracerSprite(11000.f, 1.31f, 42.f, 460.f) });    // 太い 1 発
		Add(TEXT("Tracer_Needle"), { TracerSprite(19000.f, 0.84f, 24.f, 900.f) });   // 髪の毛ほどの長い線
		Add(TEXT("Tracer_Dart"),   { TracerSprite(9000.f, 0.14f, 30.f, 640.f) });     // 誘導ダート = 曲がる → 0.07 秒ごとに今の向きで出し直す（寿命は短い）
		Add(TEXT("Tracer_Arc"),    { TracerSprite(22000.f, 0.33f, 28.f, 150.f) });    // 短い火花の筋（6 粒）
		// ---- docs/93 P1 ②: 砲口と当たり（ビット 2）= 半透明の光条と筋 + メッシュの欠片（輪郭だけの菱形の粒をやめる）----
		Add(TEXT("Muzzle2_Pulse"),  { FlashT(76.f, 0.08f), SparksT(3, 0.05f, 0.10f, 1400.f, 2400.f, 10.f, 8.f, 12.f, 12.f, 26.f, 0.f) });
		Add(TEXT("Muzzle2_Heavy"),  { FlashT(130.f, 0.12f), SparksT(6, 0.08f, 0.18f, 1200.f, 2600.f, 20.f, 10.f, 16.f, 18.f, 40.f, 0.f), MeshShards(3, 0.40f, 0.70f, 300.f, 700.f, 40.f, 0.06f, 0.12f, -980.f, 0.6f) });
		Add(TEXT("Muzzle2_Needle"), { FlashT(50.f, 0.07f), SparksT(2, 0.05f, 0.09f, 2400.f, 3600.f, 3.f, 6.f, 20.f, 8.f, 40.f, 0.f) });
		Add(TEXT("Muzzle2_Dart"),   { FlashT(64.f, 0.09f), SparksT(3, 0.08f, 0.14f, 700.f, 1300.f, 36.f, 8.f, 12.f, 12.f, 26.f, 0.f) });
		Add(TEXT("Muzzle2_Arc"),    { FlashT(120.f, 0.09f), SparksT(6, 0.05f, 0.12f, 1600.f, 3000.f, 30.f, 8.f, 12.f, 12.f, 28.f, 0.f) });
		// 近い砲口（カメラから 12 m より近い = 自機を後ろから見る）= 小さい光条 + 前へ出る短い筋だけ（r2・r3 = 照準の所の「棘の星」）
		Add(TEXT("Muzzle2o_Pulse"),  { FlashT(48.f, 0.07f), SparksT(2, 0.05f, 0.09f, 1400.f, 2400.f, 8.f, 6.f, 10.f, 10.f, 22.f, 0.f) });
		Add(TEXT("Muzzle2o_Heavy"),  { FlashT(74.f, 0.09f), SparksT(4, 0.07f, 0.14f, 1200.f, 2600.f, 16.f, 8.f, 14.f, 14.f, 32.f, 0.f) });
		Add(TEXT("Muzzle2o_Needle"), { FlashT(36.f, 0.06f), SparksT(2, 0.05f, 0.08f, 2400.f, 3600.f, 3.f, 5.f, 16.f, 7.f, 32.f, 0.f) });
		Add(TEXT("Muzzle2o_Dart"),   { FlashT(44.f, 0.08f), SparksT(2, 0.07f, 0.12f, 700.f, 1300.f, 30.f, 6.f, 10.f, 10.f, 22.f, 0.f) });
		Add(TEXT("Muzzle2o_Arc"),    { FlashT(66.f, 0.08f), SparksT(4, 0.05f, 0.10f, 1600.f, 3000.f, 26.f, 6.f, 10.f, 10.f, 24.f, 0.f) });
		//   r1 = 閃光が相手の機体を丸ごと隠した → 光条を半分・火花と欠片で「当たった点」を見せる
		Add(TEXT("Hit2_Pulse"),  { FlashT(170.f, 0.09f), SparksT(12, 0.20f, 0.42f, 700.f, 2000.f, 75.f, 12.f, 22.f, 22.f, 60.f, -700.f), MeshShards(8, 0.50f, 0.95f, 250.f, 650.f, 65.f, 0.16f, 0.32f, -980.f, 0.6f) });
		Add(TEXT("Hit2_Heavy"),  { FlashT(320.f, 0.14f), SparksT(24, 0.30f, 0.65f, 1000.f, 3200.f, 85.f, 16.f, 28.f, 36.f, 110.f, -600.f), MeshShards(16, 0.70f, 1.30f, 500.f, 1400.f, 70.f, 0.22f, 0.50f, -980.f, 0.6f) });
		Add(TEXT("Hit2_Needle"), { FlashT(120.f, 0.08f), SparksT(6, 0.14f, 0.26f, 1100.f, 2200.f, 30.f, 8.f, 30.f, 14.f, 70.f, 0.f), MeshShards(5, 0.40f, 0.75f, 250.f, 600.f, 55.f, 0.14f, 0.26f, -980.f, 0.6f) });
		Add(TEXT("Hit2_Dart"),   { FlashT(150.f, 0.09f), SparksT(9, 0.18f, 0.34f, 600.f, 1600.f, 72.f, 12.f, 20.f, 20.f, 54.f, -500.f), MeshShards(8, 0.50f, 0.90f, 300.f, 800.f, 60.f, 0.16f, 0.30f, -980.f, 0.6f) });
		Add(TEXT("Hit2_Arc"),    { FlashT(110.f, 0.08f), SparksT(9, 0.16f, 0.30f, 1000.f, 2600.f, 75.f, 10.f, 18.f, 18.f, 50.f, -800.f), MeshShards(4, 0.40f, 0.70f, 250.f, 600.f, 60.f, 0.12f, 0.22f, -980.f, 0.6f) });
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
		const FString Name = FString::Printf(TEXT("NS_CC_%s_%s"), *D.Name, Team);
		const FString PkgName = TEXT("/Game/XGear/VFX/") + Name;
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
			const FString MatPath = FString::Printf(TEXT("/Game/XGear/VFX/M_CC_Vfx_%s_%s.M_CC_Vfx_%s_%s"), *E.Mat, Team, *E.Mat, Team);
			UMaterialInterface* Mat = LoadObject<UMaterialInterface>(nullptr, *MatPath);
			if (!Mat) { Line = FString::Printf(TEXT("🔴 %s: 材が無い %s"), *Name, *MatPath); return false; }
			int32 NR = 0;
			for (UNiagaraRendererProperties* R : Dt->GetRenderers())
			{
				if (UNiagaraSpriteRendererProperties* Sp = Cast<UNiagaraSpriteRendererProperties>(R))
				{
					Sp->Material = Mat;
					if (E.PivotV >= 0.f) { Sp->PivotInUVSpace = FVector2D(0.5, E.PivotV); }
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
					UStaticMesh* Sm = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/XGear/VFX/SM_CC_VfxShard.SM_CC_VfxShard"));
					if (!Sm) { Line = FString::Printf(TEXT("🔴 %s: 欠片のメッシュ SM_CC_VfxShard が無い"), *Name); return false; }
					if (Mr->Meshes.Num() == 0) { Mr->Meshes.AddDefaulted(); }
					Mr->Meshes[0].Mesh = Sm;
					Mr->bOverrideMaterials = true;
					Mr->OverrideMaterials.SetNum(1);
					Mr->OverrideMaterials[0].ExplicitMat = Mat;
					++NR;
				}
			}
			if (NR == 0) { Line = FString::Printf(TEXT("🔴 %s: 材を替える描き手が無い（%s）"), *Name, *E.Template); return false; }
		}
		if (NMiss > 0) { Line = FString::Printf(TEXT("🔴 %s: 欄が当たらない %d 個:%s"), *Name, NMiss, *Miss); return false; }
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
	UPackage* Pkg = CreatePackage(*(FString(TEXT("/Game/XGear/VFX/")) + Name));
	UStaticMesh* SM = NewObject<UStaticMesh>(Pkg, *Name, RF_Public | RF_Standalone | RF_Transactional);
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
	return FString::Printf(TEXT("%s 作った %d・落ちた %d\n"), NNg == 0 && NOk > 0 ? TEXT("OK") : TEXT("NG"), NOk, NNg) + Rep;
}

#else   // 焼いたビルド = 空

int32 UXGearCCVfxBuild::Dump() { return 0; }
FString UXGearCCVfxBuild::BuildAll() { return TEXT("NG エディタのビルドではない"); }

#endif
