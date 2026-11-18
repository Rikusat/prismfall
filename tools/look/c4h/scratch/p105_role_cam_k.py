# -*- coding: utf-8 -*-
"""C-4H 段 9（Ric 2026-11-19 AD の判定「乗っているときの画面の面積をアサルト 0.84 と同じにそろえる・ジャマーも同じ規則で」）:
   ロールごとのカメラのアームの倍率 = 表 XGearCC::RoleCamK（既定 1.00 = 前のまま）+ cvar xgear.CCRoleCamK（A:D:S:O:J・−1 = 表）。
   🔴 ジャマーは倍率（RoleHullK）では大きくできない（半幅の上限 1.60 m = 柵の余白の検査 1.9 m・落とし口 5 m 角）= 当たりを変えずに画面で合わせる口。
   + 凍結の道具の「A に戻す」一覧へ xgear.CCRoleHullK と xgear.CCRoleCamK を足す（段 8 の CCRoleHullK も漏れていた）。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))


def fix(rel, pairs):
    p = os.path.join(REPO, rel)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in pairs:
        c = s.count(old)
        if c != 1:
            raise SystemExit("PATCH FAIL %s expected 1 found %d :: %r" % (rel, c, old[:90]))
        s = s.replace(old, new)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", rel)


fix("tools/ue/cpp_src/XGear/XGearCCTuning.h", [
    ("	inline const float RoleHullK[] = { 0.84f, 0.98f, 0.905f, 1.00f, 1.054f };   // ASSAULT / DEFENDER / SUPPORT / OPERATOR / JAMMER（🔴 C-4H 段 8 = 上の注）\n",
     "	inline const float RoleHullK[] = { 0.84f, 0.98f, 0.905f, 1.00f, 1.054f };   // ASSAULT / DEFENDER / SUPPORT / OPERATOR / JAMMER（🔴 C-4H 段 8 = 上の注）\n"
     "	// 🔴 C-4H 段 9（Ric 2026-11-19 AD の判定「乗っているときの画面の面積を、アサルト 0.84 と同じにそろえる・ジャマーも同じ規則で」）:\n"
     "	//    ロールごとのカメラのアームの倍率（アーム = CamArmK × これ × max(倍率の前の船幅, 0.6 × 船長)）。1 = 前のまま。\n"
     "	//    倍率（RoleHullK）で大きくできない機体（ジャマー = 半幅の上限 1.60 m・落とし口 5 m 角）を、当たりを変えずに画面で合わせる口。部屋で動かす = xgear.CCRoleCamK（A:D:S:O:J）\n"
     "	inline const float RoleCamK[] = { 1.00f, 1.00f, 1.00f, 1.00f, 1.00f };     // ASSAULT / DEFENDER / SUPPORT / OPERATOR / JAMMER\n"),
])

fix("tools/ue/cpp_src/XGear/XGearCCPawn.h", [
    ("	float HullK() const;                             // 🔴 C-4H 段 5: この役割の船体の倍率\n",
     "	float HullK() const;                             // 🔴 C-4H 段 5: この役割の船体の倍率\n"
     "	float CamK() const;                              // 🔴 C-4H 段 9: この役割のカメラのアームの倍率（XGearCC::RoleCamK・xgear.CCRoleCamK）\n"
     "	float AppliedCamK = 1.f;                         // 🔴 C-4H 段 9: いま掛かっているアームの倍率（変わったらカメラを置き直す）\n"),
])

fix("tools/ue/cpp_src/XGear/XGearCCPawn.cpp", [
    ("	return Vals.IsValidIndex(R) ? Vals[R] : -1.f;\n}\n",
     "	return Vals.IsValidIndex(R) ? Vals[R] : -1.f;\n}\n"
     "// 🔴 C-4H 段 9（Ric 2026-11-19）: ロールごとのカメラのアームの倍率の口 = \"A:D:S:O:J\"（−1 か空 = 表 RoleCamK）。乗っているときの画面の大きさを、当たりを変えずに合わせる\n"
     "static FString GXGearCCRoleCamK;\n"
     "static FAutoConsoleVariableRef CVarXGearCCRoleCamK(TEXT(\"xgear.CCRoleCamK\"), GXGearCCRoleCamK,\n"
     "	TEXT(\"CC C-4H 段 9: ロールごとのカメラのアームの倍率 = A:D:S:O:J（−1 = 表 RoleCamK・0.3〜2・1 = 前のまま）。アーム = 1.5 × これ × max(倍率の前の船幅, 0.6 × 船長)。例 -1:-1:-1:-1:0.7\"));\n"
     "static float RoleCamKFromCvar(int32 R)\n"
     "{\n"
     "	static FString Cached = TEXT(\"<init>\");\n"
     "	static TArray<float> Vals;\n"
     "	if (Cached != GXGearCCRoleCamK)\n"
     "	{\n"
     "		Cached = GXGearCCRoleCamK;\n"
     "		Vals.Reset();\n"
     "		TArray<FString> Parts;\n"
     "		static const TCHAR* Delims[] = { TEXT(\":\"), TEXT(\",\"), TEXT(\"/\"), TEXT(\" \") };\n"
     "		Cached.ParseIntoArray(Parts, Delims, 4, true);\n"
     "		for (const FString& S : Parts) { Vals.Add(FCString::Atof(*S)); }\n"
     "	}\n"
     "	return Vals.IsValidIndex(R) ? Vals[R] : -1.f;\n"
     "}\n"),
    ("	return RoleHullK[R];\n}\n",
     "	return RoleHullK[R];\n}\n\n"
     "float AXGearCCPawn::CamK() const\n"
     "{\n"
     "	static_assert(UE_ARRAY_COUNT(RoleCamK) == UE_ARRAY_COUNT(Roles), \"RoleCamK は役割の数だけ（C-4H 段 9）\");\n"
     "	const int32 R = FMath::Clamp(RoleIdx, 0, RoleCount() - 1);\n"
     "	const float KCv = RoleCamKFromCvar(R);   // 🔴 C-4H 段 9: xgear.CCRoleCamK（> 0 のとき）\n"
     "	if (KCv > 0.f) { return FMath::Clamp(KCv, 0.3f, 2.f); }\n"
     "	return RoleCamK[R];\n"
     "}\n"),
    ("	Arm->TargetArmLength = ArmK * FMath::Max(NomHullWidM, 0.6f * NomHullLenM) * M2Cm;   // 🔴 C-4H 段 5: 倍率の前の船体 = 縮めてもアームは前のまま\n",
     "	const float CK = CamK();               // 🔴 C-4H 段 9: ロールのアームの倍率（1 = 前のまま）\n"
     "	AppliedCamK = CK;\n"
     "	Arm->TargetArmLength = ArmK * CK * FMath::Max(NomHullWidM, 0.6f * NomHullLenM) * M2Cm;   // 🔴 C-4H 段 5: 倍率の前の船体 = 縮めてもアームは前のまま\n"),
    ("		       TEXT(\"[CC-CAM] アーム %.2fm（= %.2f × max(船幅 %.2f, 0.6 × 船長 %.2f)・倍率の前の船体）/ 注視点の高さ %.2fm（+ 縮めた箱の分 %.2fm = 床から前と同じ）/ ピッチ %.1f° / 画角 %.1f° / 壁で止まる=%d ｜ 船体の倍率 ×%.3f\"),\n"
     "		       Arm->TargetArmLength / M2Cm, ArmK, NomHullWidM, NomHullLenM, HgtM, PivotLiftCm / M2Cm, Pitch, Fov, GXGearCCCamCollide, AppliedHullK);\n",
     "		       TEXT(\"[CC-CAM] アーム %.2fm（= %.2f × max(船幅 %.2f, 0.6 × 船長 %.2f)・倍率の前の船体）/ 注視点の高さ %.2fm（+ 縮めた箱の分 %.2fm = 床から前と同じ）/ ピッチ %.1f° / 画角 %.1f° / 壁で止まる=%d ｜ 船体の倍率 ×%.3f ｜ ロールのアームの倍率 ×%.3f（%s）\"),\n"
     "		       Arm->TargetArmLength / M2Cm, ArmK * CK, NomHullWidM, NomHullLenM, HgtM, PivotLiftCm / M2Cm, Pitch, Fov, GXGearCCCamCollide, AppliedHullK, CK,\n"
     "		       (RoleCamKFromCvar(FMath::Clamp(RoleIdx, 0, RoleCount() - 1)) > 0.f) ? TEXT(\"xgear.CCRoleCamK\") : TEXT(\"役割の表 RoleCamK\"));\n"),
    ("	if (CamCfgSeen != GXGearCCCamCfgSerial)\n	{\n		ApplyCameraCfg();\n	}\n",
     "	if (CamCfgSeen != GXGearCCCamCfgSerial || !FMath::IsNearlyEqual(CamK(), AppliedCamK, 1e-4f))   // 🔴 C-4H 段 9: ロールのアームの倍率が変わっても置き直す\n	{\n		ApplyCameraCfg();\n	}\n"),
])

fix("tools/xgear_cc_freeze.py", [
    ("         \"|xgear.CCBridge -1|xgear.CCPlaceholder 1|xgear.CCRelic 0\"",
     "         \"|xgear.CCBridge -1|xgear.CCPlaceholder 1|xgear.CCRelic 0|xgear.CCRoleHullK -1:-1:-1:-1:-1|xgear.CCRoleCamK -1:-1:-1:-1:-1\""),
])
print("ok p105")
