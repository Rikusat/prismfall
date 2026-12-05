# -*- coding: utf-8 -*-
"""VFX を締める回 3: 試し用の口（実の入力の道で撃ち続ける）・合図の計器を人が操る手元の機体だけに"""
import io, sys
sys.stdout.reconfigure(encoding="utf-8")
R = "C:/Users/佐藤　陸/prismfall/prismfall/"
def edit(rel, pairs):
    p = R + rel
    s = io.open(p, encoding="utf-8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (s.count(a), a[:90])
        s = s.replace(a, b)
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)
edit("tools/ue/cpp_src/XGear/XGearCCFx2.cpp", [
    ("\tint32 GFeelKillSnd = 1;\n", "\tint32 GFeelRigFire = 0;\n\tFAutoConsoleVariableRef CVarFeelRigFire(TEXT(\"xgear.CCFeelRigFire\"), GFeelRigFire, TEXT(\"CC 試し用（基準 M8）: 1 = 手元の自機が、実の入力の道（カメラの中心の線 → 砲口からの向き）で主射撃を押し続ける（既定 0・製品では使わない）\"));\n\tint32 GFeelKillSnd = 1;\n"),
    ("bool KillSndAtNotice() { return GFeelKillSnd != 0; }\n", "bool KillSndAtNotice() { return GFeelKillSnd != 0; }\nbool RigFire() { return GFeelRigFire != 0; }\n"),
    ("\tMark(TEXT(\"hit\"), TEXT(\"mark\"));\n\tif (bKill) { Mark(TEXT(\"kill\"), TEXT(\"mark\")); }\n\tconst int32 B = Bits(W);\n",
     "\tconst bool bMineC = Me->IsLocallyControlled() && Me->IsPlayerControlled();\n\tif (bMineC) { Mark(TEXT(\"hit\"), TEXT(\"mark\")); if (bKill) { Mark(TEXT(\"kill\"), TEXT(\"mark\")); } }   // 締める回: 計器は人が操る手元の機体の知らせだけ（1 台の試合では bot の知らせもこの機械で走る = 前は bot の当たりも印に数えていた）\n\tconst int32 B = Bits(W);\n"),
])
edit("tools/ue/cpp_src/XGear/XGearCCFx2.h", [
    ("\tbool KillSndAtNotice();", "\tbool RigFire();   // xgear.CCFeelRigFire（試し用: 実の入力の道で主射撃を押し続ける）\n\tbool KillSndAtNotice();"),
])
edit("tools/ue/cpp_src/XGear/XGearCCPawn.cpp", [
    ("\tXGearCCFeel::Mark(TEXT(\"hit\"), TEXT(\"num\"));", "\tif (IsLocallyControlled() && IsPlayerControlled()) { XGearCCFeel::Mark(TEXT(\"hit\"), TEXT(\"num\")); }"),
    ("\tconst FVector From = Hull->GetComponentLocation() + FVector(0.f, 0.f, 30.f);\n\tconst FRotator R = (Target - From).GetSafeNormal().Rotation();\n\tMove->bFire = bWant && !bDead;\n",
     "\tif (XGearCCFeel::RigFire()) { bWant = true; }   // 試し用（基準 M8）: 狙いは上のカメラの中心の線のまま = 実の入力の道\n\tconst FVector From = Hull->GetComponentLocation() + FVector(0.f, 0.f, 30.f);\n\tconst FRotator R = (Target - From).GetSafeNormal().Rotation();\n\tMove->bFire = bWant && !bDead;\n"),
])
edit("tools/look/beta/vfx_s1/run_s1.py", [
    ('"xgear.CCFeelShake %s|xgear.CCFeelLog 1|" % _v + D + "foefire:1:me"', '"xgear.CCFeelShake %s|xgear.CCFeelLog 1|xgear.CCFeelRigFire 1|" % _v + D + "foefire:1:me"'),
    ('|xgear.CCFeelLog 0|xgear.CCFeelShake 1" % (', '|xgear.CCFeelLog 0|xgear.CCFeelRigFire 0|xgear.CCFeelShake 1" % ('),
    ("# 揺れと撃つ向き（基準 M8）: 自機は撃ち続ける（--force-attack 1）", "# 揺れと撃つ向き（基準 M8）: 自機は実の入力の道で撃ち続ける（xgear.CCFeelRigFire 1。🔴 --force-attack は PRISMFALL の口 = CC では撃たない）"),
])
print("ok")
