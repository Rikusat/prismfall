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

int32 UXGearCCVfxBuild::BuildAll(FString& Report)
{
	Report = TEXT("未実装（段 b）");
	return 0;
}

#else   // 焼いたビルド = 空

int32 UXGearCCVfxBuild::Dump() { return 0; }
int32 UXGearCCVfxBuild::BuildAll(FString& Report) { Report = TEXT("エディタのビルドではない"); return 0; }

#endif
