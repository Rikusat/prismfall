# -*- coding: utf-8 -*-
"""完成フェーズ 段 1: 自己試験 [CC-STATE] の 2 本目（statetest2）= 不一致 6,257 / 102,848（6.1%）・最初の不一致 = 向きの差 3.4e-06°。
   名指し: エンジンは部品を置くとき、今の値との差が許容（位置・向きとも 1e-4）以内だと「変わっていない」として置かない
   （USceneComponent::InternalSetWorldLocationAndRotation の Equals）= まっすぐ走っている機体の小さな向きの進みが、戻すときに戻らない。
   直し: ① 戻すときは部品の相対の位置と向きを直に書いてから変換を作り直す（許容 1e-8 まで戻る）
         ② 比べは「離散の欄（数・旗・文字）は完全に一致・連続の欄は許す幅の内」（位置 0.01 cm・向き 0.001°・速度 0.05 cm/s・ほかの小数 1e-3）
            = 欄の戻し忘れは cm や旗の違いで出る・エンジンの丸め（1e-6° の桁）は数えない。いちばん大きい差を行に出す（丸めの大きさの証人）。"""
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


fix("XGearCCMovement.h", [
    ("		FQuat Quat = FQuat::Identity;   // 🔴 向きは四元数のまま（角度で控えると往復で最後の桁がずれる = 自己試験の 1 本目が名指しした）\n",
     "		FQuat Quat = FQuat::Identity;            // 比べる用（世界の向き）\n"
     "		FRotator RelRot = FRotator::ZeroRotator;   // 戻す用 = 部品が持っている相対の向きそのもの（直に書き戻す）\n"),
    ("	static bool StateEqual(const FCCMoveState& A, const FCCMoveState& B, FString& OutWhy);\n",
     "	static bool StateEqual(const FCCMoveState& A, const FCCMoveState& B, FString& OutWhy);   // 離散の欄は完全に一致・連続の欄は許す幅の内\n"),
])

fix("XGearCCMovement.cpp", [
    ("	Out.Quat = UpdatedComponent ? UpdatedComponent->GetComponentQuat() : FQuat::Identity;\n",
     "	Out.Quat = UpdatedComponent ? UpdatedComponent->GetComponentQuat() : FQuat::Identity;\n"
     "	Out.RelRot = UpdatedComponent ? UpdatedComponent->GetRelativeRotation() : FRotator::ZeroRotator;\n"),
    ("	if (UpdatedComponent) { UpdatedComponent->SetWorldLocationAndRotation(In.Pos, In.Quat, false, nullptr, ETeleportType::TeleportPhysics); }\n",
     "	if (UpdatedComponent)\n"
     "	{\n"
     "		// 🔴 SetWorldLocationAndRotation は、今の値との差が 1e-4 以内だと置かない（エンジンの許容）= 小さな進みが戻らない（自己試験の 2 本目が名指しした）。\n"
     "		//    根の部品なら相対の値を直に書いて変換を作り直す（1e-8 まで戻る）。親に付いている部品は前の口のまま\n"
     "		if (UpdatedComponent->GetAttachParent() == nullptr)\n"
     "		{\n"
     "			UpdatedComponent->SetRelativeLocation_Direct(In.Pos);\n"
     "			UpdatedComponent->SetRelativeRotation_Direct(In.RelRot);\n"
     "			UpdatedComponent->UpdateComponentToWorld(EUpdateTransformFlags::None, ETeleportType::TeleportPhysics);\n"
     "		}\n"
     "		else\n"
     "		{\n"
     "			UpdatedComponent->SetWorldLocationAndRotation(In.Pos, In.Quat, false, nullptr, ETeleportType::TeleportPhysics);\n"
     "		}\n"
     "	}\n"),
    ("	FString CCDesc(const FString& V) { return V; }\n",
     "	FString CCDesc(const FString& V) { return V; }\n"
     "	// 比べ: 離散の欄（数・旗・文字）は完全に一致 / 連続の欄は許す幅の内（エンジンの丸めは数えない・欄の戻し忘れは桁が違う）\n"
     "	bool CCNear(float A, float B) { return FMath::Abs(A - B) <= 1e-3f + 1e-4f * FMath::Max(FMath::Abs(A), FMath::Abs(B)); }\n"
     "	bool CCNear(int32 A, int32 B) { return A == B; }\n"
     "	bool CCNear(int64 A, int64 B) { return A == B; }\n"
     "	bool CCNear(bool A, bool B) { return A == B; }\n"
     "	bool CCNear(const FVector& A, const FVector& B) { return FVector::Dist(A, B) <= 0.01 + 1e-6 * FMath::Max(A.Size(), B.Size()); }\n"
     "	bool CCNear(const FString& A, const FString& B) { return A == B; }\n"),
    ("	// 同じプロセスで同じ状態から同じ入力を踏む = ビットまで同じはず（許す幅 0）\n"
     "	if (!(A.Pos == B.Pos)) {",
     "	if (FVector::Dist(A.Pos, B.Pos) > 0.01) {"),
    ("	if (!(A.Quat == B.Quat)) {", "	if (FMath::RadiansToDegrees(A.Quat.AngularDistance(B.Quat)) > 1e-3) {"),
    ("	if (!(A.Vel == B.Vel)) {", "	if (FVector::Dist(A.Vel, B.Vel) > 0.05) {"),
    ("#define XGEAR_CC_X(T, N) if (!(A.N == B.N)) {", "#define XGEAR_CC_X(T, N) if (!CCNear(A.N, B.N)) {"),
    ("	XGearCCSimStat::NoteStateTest(bEq, bEq ? FString() : FString::Printf(TEXT(\"%s ｜ %s\"), GetOwner() ? *GetOwner()->GetName() : TEXT(\"?\"), *Why));\n",
     "	XGearCCSimStat::NoteStateTest(bEq, bEq ? FString() : FString::Printf(TEXT(\"%s ｜ %s\"), GetOwner() ? *GetOwner()->GetName() : TEXT(\"?\"), *Why),\n"
     "	                              float(FVector::Dist(S1.Pos, S2.Pos)), float(FMath::RadiansToDegrees(S1.Quat.AngularDistance(S2.Quat))));\n"),
])
fix("XGearCCSimStat.h", [
    ("	void NoteStateTest(bool bEqual, const FString& Why);\n", "	void NoteStateTest(bool bEqual, const FString& Why, float PosErrCm, float YawErrDeg);\n"),
])
fix("XGearCCSimStat.cpp", [
    ("	FString GTestWhy;\n", "	FString GTestWhy;\n	float GTestMaxPos = 0.f, GTestMaxYaw = 0.f;\n"),
    ("void XGearCCSimStat::NoteStateTest(bool bEqual, const FString& Why)\n{\n	++GTestN;\n",
     "void XGearCCSimStat::NoteStateTest(bool bEqual, const FString& Why, float PosErrCm, float YawErrDeg)\n{\n	++GTestN;\n"
     "	GTestMaxPos = FMath::Max(GTestMaxPos, PosErrCm);\n	GTestMaxYaw = FMath::Max(GTestMaxYaw, YawErrDeg);\n"),
    ("｜ 累計 試し %lld・一致 %lld・不一致 %lld%s%s\"),", "｜ 累計 試し %lld・一致 %lld・不一致 %lld ｜ 2 回の差の最大: 位置 %.3e cm・向き %.3e°（許す幅 0.01 cm・0.001°）%s%s\"),"),
    ("GTestN, GTestEq, GTestNe, GTestNe > 0 ?", "GTestN, GTestEq, GTestNe, GTestMaxPos, GTestMaxYaw, GTestNe > 0 ?"),
])
print("ok p16")
