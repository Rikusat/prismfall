# -*- coding: utf-8 -*-
# C-2P 段 1: CC の移動 = 落とし口（床が 1 刻みで大きく下がる所）は重力で落ちる（前 = 1 刻みで下の床へ置き直す）
import io
R = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear"


def sub(fn, old, new, count=1):
    p = R + "\\" + fn
    s = io.open(p, encoding="utf-8", newline="").read()
    assert s.count(old) == count, (fn, old[:70], s.count(old))
    io.open(p, "w", encoding="utf-8", newline="").write(s.replace(old, new))
    print("ok", fn, "|", old[:50].replace("\n", " "))


sub("XGearCCMovement.h",
    "\tfloat FallVz = 0.f;            // 床が無いときの落下の速さ cm/s\n",
    "\tfloat FallVz = 0.f;            // 床が無いときの落下の速さ cm/s\n"
    "\t// 🔴 C-2P（可動橋の落とし口）: 床が 1 刻みで大きく下がる所 = 重力で落ちる（xgear.CCFall 1）。落ち始めから着地までを 1 回の「降下」に数える\n"
    "\tbool bDropping = false;        // いま降下の途中\n"
    "\tint32 DropCount = 0;           // 降下した回数（着地で 1）\n"
    "\tfloat DropStartZCm = 0.f;      // 降下を始めた高さ\n"
    "\tfloat LastDropM = 0.f;         // 直近の降下の高さ m\n"
    "\tfloat LastDropSec = 0.f;       // 直近の降下の秒\n"
    "\tfloat DropT = 0.f;\n")
sub("XGearCCMovement.cpp",
    "static float CCStepMaxCm() { return (GXGearCCStepMax >= 0.f ? GXGearCCStepMax : 0.6f) * M2Cm; }\n",
    "static float CCStepMaxCm() { return (GXGearCCStepMax >= 0.f ? GXGearCCStepMax : 0.6f) * M2Cm; }\n"
    "// 🔴 C-2P（Ric 2026-11-15・docs/83 D6 = 落とし口と鎖の筒）: 足元の床が今の高さより CCFallMin m より下 = 1 刻みで置き直さず、重力で落ちる。\n"
    "//    坂（7.9°）の 1 刻みの下がりは 3.5cm = 掛からない。0 = 前の作り（下 50m の内の床へ 1 刻みで置き直す）\n"
    "static int32 GXGearCCFall = 1;\n"
    "static FAutoConsoleVariableRef CVarXGearCCFall(TEXT(\"xgear.CCFall\"), GXGearCCFall,\n"
    "\tTEXT(\"CC 床: 1 = 足元の床が今より xgear.CCFallMin m 以上 下のとき重力で落ちる（既定・落とし口）/ 0 = 前の作り（1 刻みで下の床へ置き直す）\"));\n"
    "static float GXGearCCFallMin = 1.0f;\n"
    "static FAutoConsoleVariableRef CVarXGearCCFallMin(TEXT(\"xgear.CCFallMin\"), GXGearCCFallMin, TEXT(\"CC 床: 落下に切り替わる段差 m（既定 1.0）\"));\n")
sub("XGearCCMovement.cpp",
    "\t\tif (F.NHit > 0)\n\t\t{\n\t\t\tWantZ = F.Z + HoverCm() + HalfHeightCm;\n\t\t\tFloorNormalW = F.N;\n\t\t\tFloorZCm = F.Z;\n\t\t\tFallVz = 0.f;\n\t\t}\n",
    "\t\tif (F.NHit > 0)\n\t\t{\n"
    "\t\t\tconst float TargetZ = F.Z + HoverCm() + HalfHeightCm;\n"
    "\t\t\tFloorNormalW = F.N;\n\t\t\tFloorZCm = F.Z;\n"
    "\t\t\tif (GXGearCCFall != 0 && TargetZ < Cur.Z - FMath::Max(GXGearCCFallMin, 0.2f) * M2Cm)\n"
    "\t\t\t{\n"
    "\t\t\t\t// 🔴 C-2P: 床が大きく下 = 重力で落ちる（水平の速さはそのまま = 鎖の筒の壁が止める）。着地 = 床 + 浮き に届いた刻み\n"
    "\t\t\t\tif (!bDropping) { bDropping = true; DropStartZCm = Cur.Z; DropT = 0.f; }\n"
    "\t\t\t\tDropT += Dt;\n"
    "\t\t\t\tFallVz -= 980.f * Dt;\n"
    "\t\t\t\tWantZ = FMath::Max(Cur.Z + FallVz * Dt, TargetZ);\n"
    "\t\t\t\tFloorNormalW = FVector::UpVector;\n"
    "\t\t\t}\n"
    "\t\t\telse\n"
    "\t\t\t{\n"
    "\t\t\t\tif (bDropping)\n"
    "\t\t\t\t{\n"
    "\t\t\t\t\tbDropping = false;\n"
    "\t\t\t\t\t++DropCount;\n"
    "\t\t\t\t\tLastDropM = (DropStartZCm - TargetZ) / M2Cm;\n"
    "\t\t\t\t\tLastDropSec = DropT;\n"
    "\t\t\t\t}\n"
    "\t\t\t\tWantZ = TargetZ;\n"
    "\t\t\t\tFallVz = 0.f;\n"
    "\t\t\t}\n"
    "\t\t}\n")
