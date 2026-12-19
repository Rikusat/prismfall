// XGear5 — ゲームのモジュールの入口。docs/93 P0-6: 起動の引数の証人（XGearCvarWitnessRun）を、エンジンの初期化の後に 1 回呼ぶ。
#include "XGear5.h"
#include "Misc/CoreDelegates.h"
#include "Modules/ModuleManager.h"
#include "XGearCCProbe.h"   // 🔴 DIST1: 旗 XGEAR_WITH_PROBE（配る版 = 0 = 口の証人を外す）

#if XGEAR_WITH_PROBE
void XGearCvarWitnessRun();   // XGearPlatform.cpp（引数 -XGearCvarWitness=<ファイル> が無ければ何もしない）
void XGearCvarWitnessLateRun();   // XGearPlatform.cpp（引数 -XGearCvarWitnessLate=<ファイル> が無ければ何もしない = -ExecCmds の道の証人・2026-11-25）
#endif

class FXGear5Module : public FDefaultGameModuleImpl
{
public:
	virtual void StartupModule() override
	{
#if XGEAR_WITH_PROBE   // 🔴 DIST1 [配る版で外した計器] 口の証人
		FCoreDelegates::OnPostEngineInit.AddStatic(&XGearCvarWitnessRun);
		FCoreDelegates::OnPostEngineInit.AddStatic(&XGearCvarWitnessLateRun);
#endif
	}
};

IMPLEMENT_PRIMARY_GAME_MODULE(FXGear5Module, XGear5, "XGear5");

DEFINE_LOG_CATEGORY(LogXGear5)
