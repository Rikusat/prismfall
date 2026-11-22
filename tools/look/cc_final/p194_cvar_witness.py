# -*- coding: utf-8 -*-
"""p194 — docs/93 P0-6: 「出荷の版（Shipping）で試しの口（ECVF_Cheat）が閉じる」の証人。
   起動の引数 -XGearCvarWitness=<ファイル> を付けると、エンジンの初期化の直後に
     ・xgear. で始まる口のうち ECVF_Cheat の物を全部、利用者のコンソールの道（ProcessUserConsoleInput）で 1 つ変えようとし、読み戻す（変わったら元へ戻す）
     ・対照 = ECVF_Cheat でない口 2 つ（xgear.CCTrail・xgear.PFTrail）も同じ道で変える（どの版でも変わるはず = 道が生きている証人）
   を数えて、ファイルへ書いて終わる。開発の版 = 全部変わる（陽性対照）/ 出荷の版 = ECVF_Cheat は 1 つも変わらない・対照は変わる。
   既定（引数なし）では何もしない。py -3 -X utf8 tools/look/cc_final/p194_cvar_witness.py"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def main():
    p = os.path.join(X, "XGearPlatform.cpp")
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    if "XGearCvarWitnessRun" in s:
        raise SystemExit("もう入っている")
    s = s.rstrip("\n") + r'''

// ════ docs/93 P0-6: 出荷の版で試しの口（ECVF_Cheat）が閉じる証人（起動の引数 -XGearCvarWitness=<ファイル>・既定では何もしない）════
#include "HAL/IConsoleManager.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/StringOutputDevice.h"
#include "Misc/Parse.h"

void XGearCvarWitnessRun()
{
	FString Out;
	if (!FParse::Value(FCommandLine::Get(), TEXT("XGearCvarWitness="), Out) || Out.IsEmpty()) { return; }
	IConsoleManager& CM = IConsoleManager::Get();
	TArray<FString> Cheat, Ctrl = { TEXT("xgear.CCTrail"), TEXT("xgear.PFTrail") };
	CM.ForEachConsoleObjectThatStartsWith(FConsoleObjectVisitor::CreateLambda([&](const TCHAR* Name, IConsoleObject* Obj)
	{
		if (Obj && Obj->AsVariable() && Obj->TestFlags(ECVF_Cheat)) { Cheat.Add(Name); }
	}), TEXT("xgear."));
	Cheat.Sort();
	auto Try = [&](const FString& Name, FString& Line) -> int32   // 1 = 変わった / 0 = 変わらない / -1 = 口が無い
	{
		IConsoleVariable* V = CM.FindConsoleVariable(*Name);
		if (!V) { Line = Name + TEXT(" MISSING"); return -1; }
		const FString Before = V->GetString();
		const FString Want = FString::Printf(TEXT("%d"), FCString::Atoi(*Before) + 1);
		FStringOutputDevice Ar;
		CM.ProcessUserConsoleInput(*FString::Printf(TEXT("%s %s"), *Name, *Want), Ar, nullptr);
		const FString After = V->GetString();
		const bool bChanged = (After != Before);
		if (bChanged) { FStringOutputDevice Ar2; CM.ProcessUserConsoleInput(*FString::Printf(TEXT("%s %s"), *Name, *Before), Ar2, nullptr); }
		Line = FString::Printf(TEXT("%s before=%s want=%s after=%s %s enabled=%d"), *Name, *Before, *Want, *After, bChanged ? TEXT("CHANGED") : TEXT("unchanged"), V->IsEnabled() ? 1 : 0);
		return bChanged ? 1 : 0;
	};
	FString Text;
	int32 NCheatChanged = 0, NCtrlChanged = 0;
	for (const FString& N : Cheat) { FString L; if (Try(N, L) == 1) { ++NCheatChanged; } Text += TEXT("cheat ") + L + TEXT("\n"); }
	for (const FString& N : Ctrl) { FString L; if (Try(N, L) == 1) { ++NCtrlChanged; } Text += TEXT("ctrl  ") + L + TEXT("\n"); }
#if UE_BUILD_SHIPPING
	const TCHAR* Cfg = TEXT("Shipping");
#elif UE_BUILD_TEST
	const TCHAR* Cfg = TEXT("Test");
#elif UE_BUILD_DEVELOPMENT
	const TCHAR* Cfg = TEXT("Development");
#else
	const TCHAR* Cfg = TEXT("Debug");
#endif
	const FString Head = FString::Printf(TEXT("[CVAR-WITNESS] config=%s editor=%d disable_cheat_cvars=%d | cheat cvars %d changed %d | control cvars %d changed %d\n"),
	                                     Cfg, WITH_EDITOR ? 1 : 0, DISABLE_CHEAT_CVARS ? 1 : 0, Cheat.Num(), NCheatChanged, Ctrl.Num(), NCtrlChanged);
	FFileHelper::SaveStringToFile(Head + Text, *Out, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	UE_LOG(LogTemp, Warning, TEXT("%s"), *Head);
	FPlatformMisc::RequestExit(false);
}
'''
    s += "\n"
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    # モジュールの入口（前はエンジンの雛形の 1 行だけ = リポジトリの外に在った）
    q = os.path.join(X, "XGear5.cpp")
    open(q, "wb").write('''// XGear5 — ゲームのモジュールの入口。docs/93 P0-6: 起動の引数の証人（XGearCvarWitnessRun）を、エンジンの初期化の後に 1 回呼ぶ。
#include "XGear5.h"
#include "Misc/CoreDelegates.h"
#include "Modules/ModuleManager.h"

void XGearCvarWitnessRun();   // XGearPlatform.cpp（引数 -XGearCvarWitness=<ファイル> が無ければ何もしない）

class FXGear5Module : public FDefaultGameModuleImpl
{
public:
	virtual void StartupModule() override
	{
		FCoreDelegates::OnPostEngineInit.AddStatic(&XGearCvarWitnessRun);
	}
};

IMPLEMENT_PRIMARY_GAME_MODULE(FXGear5Module, XGear5, "XGear5");

DEFINE_LOG_CATEGORY(LogXGear5)
'''.replace("\n", "\r\n").encode("utf-8"))
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
