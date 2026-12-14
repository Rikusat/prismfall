# -*- coding: utf-8 -*-
"""HUD4 段 A の直し 3: すりガラスのぼかしの既定 = 2（1 枚 = post buffer）。測った（ms_a2 = bot なし・自機も止めた場面・12 秒の窓 × 3 巡の 2・3 巡目）:
   GPU = HUD3 7.84 / HUD4 ぼかしなし 7.86 / HUD4 1 枚 7.99（+0.15）/ HUD4 板ごと 8.27（+0.43）ms。
   post buffer が使えない（設定か post RT が無い）時は板ごとへ落ちる（名指しの行 1 回）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

C = "XGearCCCfg.cpp"
c = load(C)
c = rep(c, "static int32 GXGearCCHud4Blur = 1;\n", "static int32 GXGearCCHud4Blur = 2;   // 🔴 測った（ms_a2）: GPU +0.15 ms（1 枚）/ +0.43 ms（板ごと）= 1 枚を既定\n")
c = rep(c, "TEXT(\"CC HUD4: すりガラスの後ろのぼかし。1 = 板ごと（Slate のぼかしを板の内の箱に 1 つずつ）/ 2 = 1 枚",
        "TEXT(\"CC HUD4: すりガラスの後ろのぼかし。既定 2。1 = 板ごと（Slate のぼかしを板の内の箱に 1 つずつ・GPU +0.43 ms）/ 2 = 1 枚（GPU +0.15 ms）")
save(C, c)

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "\tfloat GH4Scale = 1.f;    // 🔴 HUD4: 見本 1672 × 941 の 1 画素 = 画面の画素（画面の高さ ÷ 941）\n",
        "\tfloat GH4Scale = 1.f;    // 🔴 HUD4: 見本 1672 × 941 の 1 画素 = 画面の画素（画面の高さ ÷ 941）\n"
        "\tbool GH4PostOk = true;   // 🔴 HUD4: post buffer が使える（設定と post RT が在る）= 無ければ板ごとのぼかしへ落ちる\n")
s = rep(s, "\t\tconst int32 Mode = XGearCCCfg::Hud4Blur();\n",
        "\t\tconst int32 Mode = (XGearCCCfg::Hud4Blur() == 2 && !GH4PostOk) ? 1 : XGearCCCfg::Hud4Blur();   // post buffer が使えない = 板ごと\n")
s = rep(s, """	const bool bWant = XGearCCCfg::Hud4Live() && XGearCCCfg::Hud4Blur() == 2;
	static IConsoleVariable* CvCopy = IConsoleManager::Get().FindConsoleVariable(TEXT("Slate.CopyBackbufferToSlatePostRenderTargets"));
	if (bWant)
	{""", """	const bool bWant = XGearCCCfg::Hud4Live() && XGearCCCfg::Hud4Blur() == 2 && GH4PostOk;
	static IConsoleVariable* CvCopy = IConsoleManager::Get().FindConsoleVariable(TEXT("Slate.CopyBackbufferToSlatePostRenderTargets"));
	if (bWant)
	{
		{
			// 使えるか（1 回だけ）: 設定・写しの cvar・post RT（/Engine/EngineResources/SlatePost0_RT）
			static int32 GChk = -1;
			if (GChk < 0)
			{
				USlateRHIRendererSettings* Rs0 = USlateRHIRendererSettings::GetMutable();
				const bool bRt = Rs0 && Rs0->LoadGetPostBufferRT(ESlatePostRT::ESlatePostRT_0) != nullptr;
				GChk = (Rs0 && CvCopy && bRt) ? 1 : 0;
				if (GChk == 0) { UE_LOG(LogTemp, Error, TEXT("[CC-HUD4] 🔴 post buffer が使えない（設定 %d・cvar %d・post RT %d）→ すりガラスのぼかしは板ごと（xgear.CCHud4Blur 1 と同じ）"), Rs0 ? 1 : 0, CvCopy ? 1 : 0, bRt ? 1 : 0); }
			}
			if (GChk == 0) { GH4PostOk = false; return; }
		}""")
save(L, s)
commit()
print("OK blur2")
