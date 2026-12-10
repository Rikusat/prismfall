# -*- coding: utf-8 -*-
# docs/78 §5z-29 段 2（Ric 2026-12-10）: 試合の外の画面（タイトル・試合の用意・設定・ロール選択・リザルト）にだけ fps の上限を付ける。
#   口 xgear.CCMenuFps（既定 60・0 = 付けない = 前の作り）。試合の中・確認部屋・導線の外は今のまま（上限なし）。
#   手元の HUD からだけ呼ぶ（描かないサーバーには HUD が無い + 中でも確かめる）。入る前の t.MaxFPS を覚えて、試合へ入る時に戻す（引数やコンソールの値を潰さない・優先度は変えない）。
#   証人の行 = [CC-FLOW] fps の上限: 付けた / 戻した（効いている t.MaxFPS の値つき）→ 導線のゲートが見る（付けたまま試合に入る不具合は盤面のゲートでは見つからない）。
import io
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches"))
import tp  # noqa: E402

h = tp.load("XGearCCFlow.h")
h = tp.ins_after(h, "	bool LeaveConfirm();", [
    "void TickMenuFps(class UWorld* W);   // 🔴 docs/78 §5z-29: 試合の外の画面だけ fps の上限（xgear.CCMenuFps・手元の HUD が毎フレーム呼ぶ）",
])
tp.save("XGearCCFlow.h", h)

c = tp.load("XGearCCFlow.cpp")
c = tp.rep(c, '#include "HAL/IConsoleManager.h"', '#include "HAL/IConsoleManager.h"' + tp.NL + '#include "Engine/World.h"')
c = c.rstrip(tp.NL) + tp.NL + tp.NL + tp.NL.join([
    "// ════ 🔴 docs/78 §5z-29 段 2（Ric 2026-12-10）: 試合の外の画面にだけ fps の上限 ════",
    "//   タイトルなどは世界を描かず約 660 fps で回りっぱなしだった（GPU と CPU の 1 コアを使い切る）。試合の中（Live）・導線の外（確認部屋・リグ）は上限を付けない。",
    "static int32 GXGearCCMenuFps = 60;",
    "static FAutoConsoleVariableRef CVarXGearCCMenuFps(TEXT(\"xgear.CCMenuFps\"), GXGearCCMenuFps,",
    "	TEXT(\"CC docs/78 §5z-29: 試合の外の画面（タイトル・試合の用意・設定・ロール選択・リザルト）の fps の上限。既定 60・0 = 付けない（前の作り = 上限なし）。試合の中は変えない\"));",
    "namespace",
    "{",
    "	bool bGMenuFpsOn = false;      // いま上限を付けている",
    "	float GMenuFpsPrev = 0.f;      // 付ける前の t.MaxFPS（試合へ入る時に戻す値）",
    "	float GMenuFpsSet = 0.f;       // 付けた値",
    "}",
    "void XGearCCFlow::TickMenuFps(UWorld* W)",
    "{",
    "	if (!W || W->GetNetMode() == NM_DedicatedServer) { return; }   // 描かないサーバーでは触らない",
    "	IConsoleVariable* Cv = IConsoleManager::Get().FindConsoleVariable(TEXT(\"t.MaxFPS\"));",
    "	if (!Cv) { return; }",
    "	const bool bWant = GXGearCCMenuFps > 0 && IsMenu();",
    "	if (bWant)",
    "	{",
    "		if (!bGMenuFpsOn) { GMenuFpsPrev = Cv->GetFloat(); }",
    "		// 前から低い上限が入っていれば、それより上げない",
    "		const float Want = (GMenuFpsPrev > 0.f) ? FMath::Min(GMenuFpsPrev, float(GXGearCCMenuFps)) : float(GXGearCCMenuFps);",
    "		if (!bGMenuFpsOn || FMath::Abs(GMenuFpsSet - Want) > 0.01f)",
    "		{",
    "			Cv->SetWithCurrentPriority(Want);",
    "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-FLOW] fps の上限: 付けた %.0f（試合の外 = %s・口 xgear.CCMenuFps %d・前の t.MaxFPS %.0f）→ 効いている t.MaxFPS %.0f\"),",
    "			       Want, StageName(GStage), GXGearCCMenuFps, GMenuFpsPrev, Cv->GetFloat());",
    "			bGMenuFpsOn = true; GMenuFpsSet = Want;",
    "		}",
    "	}",
    "	else if (bGMenuFpsOn)",
    "	{",
    "		Cv->SetWithCurrentPriority(GMenuFpsPrev);",
    "		UE_LOG(LogTemp, Warning, TEXT(\"[CC-FLOW] fps の上限: 戻した %.0f（%s へ = 試合の中・導線の外は上限を付けない）→ 効いている t.MaxFPS %.0f\"), GMenuFpsPrev, StageName(GStage), Cv->GetFloat());",
    "		bGMenuFpsOn = false; GMenuFpsSet = 0.f;",
    "	}",
    "}",
]) + tp.NL
tp.save("XGearCCFlow.cpp", c)

u = tp.load("XGearCCHUD.cpp")
u = tp.rep(u, "	XGEAR_GT_SCOPE(\"CCHUD.DrawHUD\");" + tp.NL + "	Super::DrawHUD();",
           "	XGEAR_GT_SCOPE(\"CCHUD.DrawHUD\");" + tp.NL + "	Super::DrawHUD();" + tp.NL + "	XGearCCFlow::TickMenuFps(GetWorld());   // 🔴 docs/78 §5z-29 段 2: 試合の外の画面だけ fps の上限（手元だけ）")
tp.save("XGearCCHUD.cpp", u)

# 導線のゲートの行（付けた ≥ 1・戻した ≥ 1・戻した時に効いている値 = 付ける前の値）
P = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "net", "xgear_flow_check.py"))
t = io.open(P, encoding="utf-8", newline="").read()
crlf = "\r\n" in t
t = t.replace("\r\n", "\n")
a = '        R.append((bool(ms), "タイトルの間の重さ（記録）"'
assert t.count(a) == 1
new = ('        # 🔴 docs/78 §5z-29 段 2: 試合の外の画面だけ fps の上限（付けたまま試合に入らない事 = 戻した時に効いている値が付ける前の値）\n'
       '        fon = [re.search(r"\\[CC-FLOW\\] fps の上限: 付けた (\\d+)（試合の外 = \\S+・口 xgear\\.CCMenuFps (\\d+)・前の t\\.MaxFPS (\\d+)）→ 効いている t\\.MaxFPS (\\d+)", l) for l in lines]\n'
       '        fon = [m for m in fon if m]\n'
       '        fof = [re.search(r"\\[CC-FLOW\\] fps の上限: 戻した (\\d+)（.*）→ 効いている t\\.MaxFPS (\\d+)", l) for l in lines]\n'
       '        fof = [m for m in fof if m]\n'
       '        fok = bool(fon) and bool(fof) and all(m.group(1) == m.group(4) for m in fon) and all(m.group(1) == m.group(2) for m in fof) and all(m.group(1) == fon[0].group(3) for m in fof)\n'
       '        R.append((fok, "試合の外の画面だけ fps の上限（付けた → 試合へ入る時に前の値へ戻した）", ("付けた %d 回（%s）・戻した %d 回（効いている t.MaxFPS %s）" % (len(fon), fon[0].group(1), len(fof), fof[0].group(2))) if (fon and fof) else "行が無い（付けた %d・戻した %d）" % (len(fon), len(fof))))\n')
t = t.replace(a, new + a)
tp.commit()
io.open(P, "w", encoding="utf-8", newline="").write(t.replace("\n", "\r\n") if crlf else t)
print("flow check row added")
