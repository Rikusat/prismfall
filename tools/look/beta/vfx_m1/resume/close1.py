# -*- coding: utf-8 -*-
"""VFX を締める回（docs/78 §5z-12）: のけぞりと沈みの倍率の口・合図のフレームに数字を足す・撃った向きと揺れの記録・撮る組"""
import io, sys
sys.stdout.reconfigure(encoding="utf-8")
R = "C:/Users/佐藤　陸/prismfall/prismfall/"


def rep(s, a, b, n=1):
    assert s.count(a) == n, (s.count(a), a[:100])
    return s.replace(a, b)


p = R + "tools/ue/cpp_src/XGear/XGearCCFx2.cpp"
s = io.open(p, encoding="utf-8").read()
a = "\tfloat GFeelShake = 1.f;\n"
b = ('\tfloat GFeelPoseK = 1.f;\n'
     '\tFAutoConsoleVariableRef CVarFeelPoseK(TEXT("xgear.CCFeelPoseK"), GFeelPoseK, TEXT("CC 手触り: 被弾ののけぞりと沈みの倍率（見えだけ・当たりの箱と位置とカメラは動かない）。1.0 = 前の回（重い 1 発の山 7°・10 cm・上限 10°・16 cm）/ 1.5 = 中 / 2.0 = 強。山の高さと上限の両方に掛かる。撃った反動には掛からない"));\n'
     '\tint32 GFeelLog = 0;\n'
     '\tFAutoConsoleVariableRef CVarFeelLog(TEXT("xgear.CCFeelLog"), GFeelLog, TEXT("CC 手触りの計器: 1 = のけぞり 1 回ごとの行（[CC-FEEL] のけぞり）と、手元の弾の向きと画面の揺れの行（[CC-AIM]）を出す（既定 0）"));\n')
s = rep(s, a, b + a)
# 上限 = 倍率つき
s = rep(s, "\tconst float PoseMaxDeg = 10.f, PoseMaxSinkCm = 16.f;   // r1: 6°・12 cm は 12 m 先で見えなかった\n",
        "\tconst float PoseMaxDeg0 = 10.f, PoseMaxSinkCm0 = 16.f;   // r1: 6°・12 cm は 12 m 先で見えなかった\n"
        "\tfloat PoseKNow() { return FMath::Clamp(GFeelPoseK, 0.f, 3.f); }\n"
        "\t#define PoseMaxDeg (PoseMaxDeg0 * FMath::Max(PoseKNow(), 1.f))\n"
        "\t#define PoseMaxSinkCm (PoseMaxSinkCm0 * FMath::Max(PoseKNow(), 1.f))\n"
        "\tFRotator LastShakeRot = FRotator::ZeroRotator;   // 最後のフレームでカメラの見えに足した揺れ（[CC-AIM] の証人）\n")
# のけぞりの山 = 倍率つき + 1 回ごとの行
a = "\tconst float A = FMath::Lerp(1.4f, 7.0f, FMath::Clamp(W01, 0.f, 1.f));\n"
s = rep(s, a, "\tconst float A = FMath::Lerp(1.4f, 7.0f, FMath::Clamp(W01, 0.f, 1.f)) * PoseKNow();\n")
a = "\tconst float Sk = FMath::Lerp(1.8f, 10.f, FMath::Clamp(W01, 0.f, 1.f));\n"
s = rep(s, a, "\tconst float Sk = FMath::Lerp(1.8f, 10.f, FMath::Clamp(W01, 0.f, 1.f)) * PoseKNow();\n"
        "\tif (GFeelLog != 0) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-FEEL] のけぞり 1 回: 山 %.1f°・沈み %.1f cm（倍率 %.2f・重さ %.2f・上限 %.0f°・%.0f cm）%s・フレーム %llu\"), A, Sk, PoseKNow(), W01, PoseMaxDeg, PoseMaxSinkCm, (Victim->IsLocallyControlled() && Victim->IsPlayerControlled()) ? TEXT(\"自機\") : TEXT(\"ほかの機体\"), (unsigned long long)GFrameCounter); }\n")
# 揺れの証人
a = "\t\tCam->ClearAdditiveOffset();\n\t\tCam->AddAdditiveOffset(FTransform(Rot, Loc), 0.f);\n"
s = rep(s, a, a + "\t\tLastShakeRot = Rot;\n")
a = "\telse if (bHadOffset) { Cam->ClearAdditiveOffset(); bHadOffset = false; }\n"
s = rep(s, a, "\telse { LastShakeRot = FRotator::ZeroRotator; if (bHadOffset) { Cam->ClearAdditiveOffset(); bHadOffset = false; } }\n")
# 手元の弾の向きの行
a = "void Mark(const TCHAR* Ev, const TCHAR* Ch)\n{\n"
b = ("void AimLog(const UWorld* W, const FVector& Dir)\n{\n"
     "\tif (GFeelLog == 0 || !W) { return; }\n"
     "\tconst FRotator Rd = Dir.Rotation();\n"
     "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-AIM] 手元の弾の向き yaw %.4f pitch %.4f ｜ 画面の揺れ（見えに足した分）yaw %.4f pitch %.4f roll %.4f ｜ 揺れの口 %.2f × 設定 %.2f ｜ フレーム %llu\"),\n"
     "\t       Rd.Yaw, Rd.Pitch, LastShakeRot.Yaw, LastShakeRot.Pitch, LastShakeRot.Roll, GFeelShake, XGearSettings().ShakeAmount, (unsigned long long)GFrameCounter);\n"
     "}\n\n")
s = rep(s, a, b + a)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)

p = R + "tools/ue/cpp_src/XGear/XGearCCFx2.h"
s = io.open(p, encoding="utf-8").read()
a = "\tvoid Mark(const TCHAR* Ev, const TCHAR* Ch);\n"
s = rep(s, a, a + "\tvoid AimLog(const UWorld* W, const FVector& Dir);   // 手元の弾の向きと、そのフレームの画面の揺れ（xgear.CCFeelLog 1 の間だけ・基準 M8 の証人）\n")
io.open(p, "w", encoding="utf-8", newline="\n").write(s)

p = R + "tools/ue/cpp_src/XGear/XGearCCCombatView.cpp"
s = io.open(p, encoding="utf-8").read()
a = "\tif (bSndOwn) { XGearCCFeel::Mark(TEXT(\"shot\"), TEXT(\"sound\")); XGearCCFeel::Mark(TEXT(\"shot\"), TEXT(\"light\")); }"
s = rep(s, a, "\tif (bSndOwn) { XGearCCFeel::Mark(TEXT(\"shot\"), TEXT(\"sound\")); XGearCCFeel::Mark(TEXT(\"shot\"), TEXT(\"light\")); XGearCCFeel::AimLog(GetWorld(), BaseDir); }")
io.open(p, "w", encoding="utf-8", newline="\n").write(s)

p = R + "tools/ue/cpp_src/XGear/XGearCCPawn.cpp"
s = io.open(p, encoding="utf-8").read()
a = "\tHitNum = (HitNumT > 0.f) ? HitNum + Damage : Damage;   // 続けて当てている間は足していく\n"
s = rep(s, a, a + "\tXGearCCFeel::Mark(TEXT(\"hit\"), TEXT(\"num\"));   // C-360: 数字を出したコマ（印・音・機体の光と同じ呼び出し）\n")
io.open(p, "w", encoding="utf-8", newline="\n").write(s)

# 合図の行に数字の欄
p = R + "tools/ue/cpp_src/XGear/XGearCCFx2.cpp"
s = io.open(p, encoding="utf-8").read()
s = rep(s, '\t\tfor (const TCHAR* Ch : { TEXT("mark"), TEXT("light"), TEXT("burst") })\n', '\t\tfor (const TCHAR* Ch : { TEXT("mark"), TEXT("num"), TEXT("light"), TEXT("burst") })\n')
s = rep(s, 'if (FCString::Strcmp(Ch, TEXT("burst")) != 0) { Line +=', 'if (FCString::Strcmp(Ch, TEXT("burst")) != 0 && FCString::Strcmp(Ch, TEXT("num")) != 0) { Line +=')
io.open(p, "w", encoding="utf-8", newline="\n").write(s)

# 撮る組と口
p = R + "tools/look/beta/vfx_s1/run_s1.py"
s = io.open(p, encoding="utf-8").read()
a = 'SETS["m1a"] = '
b = ('# VFX を締める回: のけぞりと沈みの倍率 3 通り（今 1.0 / 中 1.5 / 強 2.0）× 12 m の重い 1 発・7 m の重い 1 発・7 m で自機が重い 1 発を受ける\n'
     'SETS["flinch"] = []\n'
     'for _i, _k in enumerate(("1.0", "1.5", "2.0")):\n'
     '    _p = "xgear.CCFeelPoseK %s|xgear.CCFeelLog 1|" % _k\n'
     '    SETS["flinch"] += [("f%dh" % _i, _p + D + "fire:1:foe", 0.06, "", 14, 1, "90", 12), ("f%dc" % _i, _p + D + "fire:1:foe", 0.03, "", 14, 1, "90", 7), ("f%du" % _i, _p + D + "foefire:1:me", 0.03, "", 14, 1, "90", 7)]\n'
     '# 合図のフレーム（C-360）: 1 発ずつ離した重い 1 発 6 回 + 連射 1 回 + 撃破 2 回（手元の機体が撃つ = 当たりの知らせが手元に届く道）\n'
     'SETS["sync"] = [("y%d" % _i, "xgear.CCFeelLog 1|" + D + "fire:1:foe", 0.06, "", 4, 6, "90", 12) for _i in range(6)] + [("yp", D + "fire:0:foe:0.60", 0.05, "", 4, 6, "90", 12), ("yk", D + "killfoe", 0.02, "", 4, 6, "90", 12), ("yl", D + "killfoe", 0.02, "", 4, 6, "90", 12)]\n'
     '# 被弾の波紋（C-369）: 壁 1 枚を 60 秒残したまま、場面の命令で波紋の口を 入 → 切 → 入 → 切。盾は場面ごとに張り直す\n'
     'SETS["rip2"] = [("w%d" % _i, "xgear.CCFxRipple %d|" % _r + D + "shot:1:fwd", 0.05, (D + "wall:9:60") if _i == 0 else "", 12, 2, "90", 12) for _i, _r in enumerate((1, 0, 1, 0))] \\\n'
     '             + [("h%d" % _i, "xgear.CCFxRipple %d|" % _r + D + "foeskill:alt:1:3.0|" + D + "fire:1:foe:1.3", 0.05, "", 12, 3, "90", 9) for _i, _r in enumerate((1, 0, 1, 0))]\n'
     '# 揺れと撃つ向き（基準 M8）: 自機は撃ち続ける（--force-attack 1）・相手が重い 1 発を当ててくる。揺れの口 1 → 0 → 1\n'
     'SETS["shake"] = [("k%d" % _i, "xgear.CCFeelShake %s|xgear.CCFeelLog 1|" % _v + D + "foefire:1:me", 0.03, "", 6, 4, "90", 9) for _i, _v in enumerate(("1", "0", "1", "0"))]\n')
s = rep(s, a, b + a)
s = rep(s, '    ap.add_argument("--fixed", type=int, default=0)', '    ap.add_argument("--force-attack", default="0")   # 1 = 自機が撃ち続ける（実の入力の道）\n    ap.add_argument("--fixed", type=int, default=0)')
s = rep(s, '"--shots", "1", "--force-attack", "0", "--exec-extra", extra]', '"--shots", "1", "--force-attack", a.force_attack, "--exec-extra", extra]')
# リグの口は残る = どの版にも既定を書く
a = "# C-369 の画素の確かめ: 波紋の口"
s = rep(s, a, '# 締める回の口（のけぞりの倍率・計器・揺れ）: リグの口は残る = どの版にも既定を書く（場面の命令が後から上書きする）\nfor _k in list(LOOKS):\n    LOOKS[_k] += "|xgear.CCFeelPoseK 1.0|xgear.CCFeelLog 0|xgear.CCFeelShake 1"\n' + a)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("ok")
