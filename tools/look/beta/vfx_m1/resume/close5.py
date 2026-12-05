# -*- coding: utf-8 -*-
"""VFX を締める回 5: 網の監査（net_audit_vfx_close.md）の軽い指摘 4 つ"""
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
# 1. foehp = 出荷の版に入れない・規則が在る時だけ・MaxHP が在る機体だけ
edit("tools/ue/cpp_src/XGear/XGearCCGameMode.cpp", [
    ("\telse if (What.StartsWith(TEXT(\"foehp:\"))) { if (Foe && !Foe->bDead) { Foe->HP = FMath::Clamp(FCString::Atof(*What.Mid(6)), 1.f, Foe->MaxHP); } }",
     "#if !UE_BUILD_SHIPPING\n\telse if (What.StartsWith(TEXT(\"foehp:\"))) { if (Rules && Foe && !Foe->bDead && Foe->MaxHP > 1.f) { Foe->HP = FMath::Clamp(FCString::Atof(*What.Mid(6)), 1.f, Foe->MaxHP); } }"),
    ("（撃破の知らせの道を通す。killfoe は知らせを通らない）\n", "（撃破の知らせの道を通す。killfoe は知らせを通らない）。監査 軽-1: 出荷の版に入れない\n#endif\n"),
])
# 2. RigFire = 出荷の版では常に偽 / 4. マクロの後始末
p = R + "tools/ue/cpp_src/XGear/XGearCCFx2.cpp"
s = io.open(p, encoding="utf-8").read()
a = "bool RigFire() { return GFeelRigFire != 0; }\n"
assert s.count(a) == 1
s = s.replace(a, "bool RigFire()\n{\n#if UE_BUILD_SHIPPING\n\treturn false;   // 監査 軽-2: 試し用の口は出荷の版では効かない\n#else\n\treturn GFeelRigFire != 0;\n#endif\n}\n")
s = s.rstrip("\n") + "\n\n// 監査 軽-4: まとめてコンパイルする束の後ろのファイルへ漏らさない\n#undef PoseMaxDeg\n#undef PoseMaxSinkCm\n"
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
# 3. 撃破の音の端の場合
edit("tools/ue/cpp_src/XGear/XGearCCHUD.cpp", [
    ("\t\t\tif (SndKillPendT >= 0.f) { SndKillPendT = -1.f; } else { ++SndKillCredit; }   // 数の欄が先に届いていた = その撃破 / まだ = 後から届く数の欄 1 つぶんを鳴らさない\n\t\t\tPlay(EId::Kill); XGearCCFeel::Mark(TEXT(\"kill\"), TEXT(\"sound\"));\n",
     "\t\t\t// 数の欄が先に届いて待っていた = その撃破（今 鳴らす）/ 待ち切れて（0.10 秒）もう鳴らした = 鳴らさない（監査 軽-3: 2 回 鳴らない）/ まだ = 今 鳴らし、後から届く数の欄 1 つぶんを鳴らさない\n"
     "\t\t\tif (SndKillPendT >= 0.f) { SndKillPendT = -1.f; Play(EId::Kill); XGearCCFeel::Mark(TEXT(\"kill\"), TEXT(\"sound\")); }\n"
     "\t\t\telse if (Now - SndKillFallT < 0.60f) { SndKillFallT = -9.f; }\n"
     "\t\t\telse { ++SndKillCredit; Play(EId::Kill); XGearCCFeel::Mark(TEXT(\"kill\"), TEXT(\"sound\")); }\n"),
    ("\t\t\tif (SndKillCredit > 0 && Now - SndKillSeqT < 0.60f) { SndKillCredit = FMath::Max(0, SndKillCredit - KillUp); }\n\t\t\telse if (SndKillPendT < 0.f) { SndKillPendT = Now; }\n",
     "\t\t\tconst int32 Use = (Now - SndKillSeqT < 0.60f) ? FMath::Min(SndKillCredit, KillUp) : 0;   // 監査 軽-3: 知らせで鳴らした分だけ差し引く（同じ時に届いた、知らせの無い撃破は鳴らす）\n"
     "\t\t\tSndKillCredit -= Use;\n"
     "\t\t\tif (KillUp - Use > 0 && SndKillPendT < 0.f) { SndKillPendT = Now; }\n"),
    ("\t\tif (SndKillPendT >= 0.f && Now - SndKillPendT >= 0.10f) { SndKillPendT = -1.f; Play(EId::Kill);", "\t\tif (SndKillPendT >= 0.f && Now - SndKillPendT >= 0.10f) { SndKillPendT = -1.f; SndKillFallT = Now; Play(EId::Kill);"),
])
edit("tools/ue/cpp_src/XGear/XGearCCHUD.h", [
    ("float SndKillSeqT = -9.f, SndKillPendT = -1.f;", "float SndKillSeqT = -9.f, SndKillPendT = -1.f, SndKillFallT = -9.f;"),
])
print("ok")
