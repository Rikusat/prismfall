# -*- coding: utf-8 -*-
"""VFX を締める回 4: 盾と壁の新しい資産が欠けていたら、前の見えへ丸ごと戻る（縁の線も）+ 陰性対照の口"""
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
    ("\tint32 GFeelRigFire = 0;\n", "\tint32 GFxDefMiss = 0;\n\tFAutoConsoleVariableRef CVarFxDefMiss(TEXT(\"xgear.CCFxDefMiss\"), GFxDefMiss, TEXT(\"CC 確かめ用: 1 = ディフェンダーの盾と壁の新しい資産が無いものとして扱う（= 前の見えへ戻る道の陰性対照）。既定 0\"));\n\tint32 GFeelRigFire = 0;\n"),
    ("bool DefMesh(const UWorld* W) { return On2(W, 1) || (GFxDefMesh != 0 && On(W, 1)); }\n",
     "// 締める回: 盾と壁の新しい資産（文字列で読む 11 個）が 1 つでも欠けていたら、盾と壁を前の見えで出す（壁の面と縁の線も前のまま）。\n"
     "//   前は、壁の資産が無いと壁だけ前の箱へ戻り、縁の線は「新しい壁が描く」として描かれなかった（docs/78 §5z-12 の残り 7）\n"
     "static bool X2DefAssetsOk()\n"
     "{\n"
     "\tstatic int32 Ok = -1;\n"
     "\tif (Ok < 0)\n"
     "\t{\n"
     "\t\tint32 Miss = 0; FString First;\n"
     "\t\tauto Chk = [&](const FString& P) { if (!StaticLoadObject(UObject::StaticClass(), nullptr, *P, nullptr, LOAD_NoWarn | LOAD_Quiet)) { if (Miss++ == 0) { First = P; } } };\n"
     "\t\tfor (int32 i = 0; i < 5; ++i) { Chk(FString::Printf(TEXT(\"/Game/XGear/VFX2/SM_X2_Wall_%d.SM_X2_Wall_%d\"), i, i)); }\n"
     "\t\tfor (const TCHAR* N : { TEXT(\"M_X2_CrystalWall_A\"), TEXT(\"M_X2_CrystalWall_F\"), TEXT(\"SM_X2_HexPlate\"), TEXT(\"SM_X2_HexShell\"), TEXT(\"M_X2_HexShell_A\"), TEXT(\"M_X2_HexShell_F\") }) { Chk(FString::Printf(TEXT(\"/Game/XGear/VFX2/%s.%s\"), N, N)); }\n"
     "\t\tOk = (Miss == 0) ? 1 : 0;\n"
     "\t\tif (Miss > 0) { UE_LOG(LogTemp, Error, TEXT(\"[CC-FX2] 🔴 盾と壁の新しい資産が 11 個のうち %d 個 無い（最初 = %s）= 盾と壁を前の見えで出す（壁の縁の線も前のまま）。content の工程 30 を回す・配る版なら pak に /Game/XGear/VFX2 が入っているかを見る\"), Miss, *First); }\n"
     "\t\telse { UE_LOG(LogTemp, Warning, TEXT(\"[CC-FX2] 盾と壁の新しい資産 11 個 = 全部 在る（証人）\")); }\n"
     "\t}\n"
     "\treturn Ok == 1 && GFxDefMiss == 0;\n"
     "}\n"
     "bool DefMesh(const UWorld* W) { return (On2(W, 1) || (GFxDefMesh != 0 && On(W, 1))) && X2DefAssetsOk(); }\n"),
])
edit("tools/look/beta/vfx_s1/run_s1.py", [
    ('|xgear.CCFeelLog 0|xgear.CCFeelRigFire 0|xgear.CCFeelShake 1" % (', '|xgear.CCFeelLog 0|xgear.CCFeelRigFire 0|xgear.CCFxDefMiss 0|xgear.CCFeelShake 1" % ('),
    ("# C-369 の画素の確かめ: 波紋の口", '# 締める回: 盾と壁の新しい資産が無い事にした見え（陰性対照）= 前の見え（s3）と同じ作りに戻るか\nLOOKS["def3x"] = LOOKS["def3"].replace("xgear.CCFxDefMiss 0", "xgear.CCFxDefMiss 1")\n# C-369 の画素の確かめ: 波紋の口'),
])
print("ok")
