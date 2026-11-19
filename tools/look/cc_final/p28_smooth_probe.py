# -*- coding: utf-8 -*-
"""段 2: 「60 /s との比べ」（Ric 2026-11-19 の監査 3）の計器 = 見えの位置のなめらかさ（xgear.CCSmooth 1・既定 切）。
   自機の見えの根（VisRoot = 直前 2 つの刻みの間を補間した位置）が 1 フレームに動いた距離と、「運動の速さ × フレームの時間」の差。
   5 秒ごとに [CC-SMOOTH]: フレームの数・差の二乗平均（cm と、1 フレームの移動に対する %）・最大。走っている間（5 m/s 以上）だけ数える。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def fix(name, pairs):
    p = os.path.join(X, name)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in pairs:
        c = s.count(old)
        if c != 1:
            raise SystemExit("PATCH FAIL %s expected 1 found %d :: %r" % (name, c, old[:80]))
        s = s.replace(old, new)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", name)


fix("XGearCCSimStat.h", [
    ("	int32 NetAutoLoop();", "	bool SmoothOn();                     // xgear.CCSmooth（1 = 自機の見えの位置のなめらかさを [CC-SMOOTH] に出す）\n	int32 NetAutoLoop();"),
])
fix("XGearCCSimStat.cpp", [
    ("int32 XGearCCSimStat::NetAutoLoop() { return GXGearCCNetAuto; }\n",
     "int32 XGearCCSimStat::NetAutoLoop() { return GXGearCCNetAuto; }\n"
     "static int32 GXGearCCSmooth = 0;\n"
     "static FAutoConsoleVariableRef CVarXGearCCSmooth(TEXT(\"xgear.CCSmooth\"), GXGearCCSmooth,\n"
     "	TEXT(\"CC 計器（完成フェーズ 段 2）: 1 = 自機の見えの位置が 1 フレームに動いた距離と「運動の速さ × フレームの時間」の差を 5 秒ごとに [CC-SMOOTH]。既定 0\"));\n"
     "bool XGearCCSimStat::SmoothOn() { return GXGearCCSmooth != 0; }\n"),
])
fix("XGearCCPawn.h", [
    ("	int32 AutoSeg = -1;\n", "	int32 AutoSeg = -1;\n	// xgear.CCSmooth: 見えの位置のなめらかさ\n	FVector SmoothPrev = FVector::ZeroVector;\n	bool bSmoothPrev = false;\n	int32 SmoothN = 0;\n	double SmoothSq = 0.0, SmoothRelSq = 0.0;\n	float SmoothMax = 0.f, SmoothT = 0.f;\n"),
])
fix("XGearCCPawn.cpp", [
    ("	XGearLookLB::TickGearShadow(this);   // 🔴 Ric 2026-11-13: 機体は影を落とさない\n",
     "	if (XGearCCSimStat::SmoothOn() && IsLocallyControlled() && VisRoot && Move && DeltaSeconds > 1e-5f)\n"
     "	{\n"
     "		// 🔴 段 2 の計器: 見えの位置が 1 フレームに動いた距離 −（運動の速さ × フレームの時間）\n"
     "		const FVector Vp = VisRoot->GetComponentLocation();\n"
     "		const float Sp = float(Move->Velocity.Size2D());\n"
     "		if (bSmoothPrev && Sp >= 500.f)\n"
     "		{\n"
     "			const float D = float(FVector::Dist2D(Vp, SmoothPrev));\n"
     "			const float Ex = Sp * DeltaSeconds;\n"
     "			const float E = D - Ex;\n"
     "			++SmoothN;\n"
     "			SmoothSq += double(E) * E;\n"
     "			SmoothRelSq += double(E / Ex) * (E / Ex);\n"
     "			SmoothMax = FMath::Max(SmoothMax, FMath::Abs(E));\n"
     "		}\n"
     "		SmoothPrev = Vp;\n"
     "		bSmoothPrev = true;\n"
     "		SmoothT += DeltaSeconds;\n"
     "		if (SmoothT >= 5.f)\n"
     "		{\n"
     "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-SMOOTH] %s ｜ 刻み %.0f /s ｜ フレーム %d（%.0f fps）｜ 見えの移動 − 速さ × 時間: 二乗平均 %.3f cm（1 フレームの移動の %.2f%%）・最大 %.2f cm\"),\n"
     "			       *GetName(), UXGearCCMovement::SimHz(), SmoothN, float(SmoothN) / SmoothT, SmoothN > 0 ? FMath::Sqrt(SmoothSq / SmoothN) : 0.0,\n"
     "			       SmoothN > 0 ? 100.0 * FMath::Sqrt(SmoothRelSq / SmoothN) : 0.0, SmoothMax);\n"
     "			SmoothN = 0; SmoothSq = 0.0; SmoothRelSq = 0.0; SmoothMax = 0.f; SmoothT = 0.f;\n"
     "		}\n"
     "	}\n"
     "	XGearLookLB::TickGearShadow(this);   // 🔴 Ric 2026-11-13: 機体は影を落とさない\n"),
])
print("ok p28")
