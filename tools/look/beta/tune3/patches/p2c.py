# -*- coding: utf-8 -*-
# tune3 段 2: 防弾ドームの稲妻と切り替えの強さを、材の欄 Q3〜Q6 として C++ から配る（材を建て直さずに合わせられる）。確かめの口 xgear.CCFxDomeQ（出荷の版には無い）
import tp

n = "XGearCCFx2.cpp"
s = tp.load(n)
s = tp.rep(s, "float GFxDomePh = -1.f, GFxDomeBolt = -1.f; int32 GFxDomeHit = 0;",
           "float GFxDomePh = -1.f, GFxDomeBolt = -1.f; int32 GFxDomeHit = 0; FString GFxDomeQ;\n"
           "\tFAutoConsoleVariableRef CVarFxDomeQ(TEXT(\"xgear.CCFxDomeQ\"), GFxDomeQ, TEXT(\"CC 確かめ（tune3）: 防弾ドームの材の欄を置く = 稲妻の筋の太さ/稲妻の濃さ/切り替えで細くする量/稲妻の出る面のしきい（/ 区切り・空 = 既定）\"), ECVF_Cheat);")
s = tp.rep(s, "float DomePhHold() { return GFxDomePh; }",
           "float DomePhHold() { return GFxDomePh; }\n"
           "void DomeQ(float Out[4]) { if (GFxDomeQ.IsEmpty()) { return; } TArray<FString> Ps; GFxDomeQ.ParseIntoArray(Ps, TEXT(\"/\"), true); for (int32 i = 0; i < 4 && i < Ps.Num(); ++i) { Out[i] = FCString::Atof(*Ps[i]); } }")
s = tp.rep(s, "float DomePhHold() { return -1.f; }", "float DomePhHold() { return -1.f; }\nvoid DomeQ(float Out[4]) { }")
tp.save(n, s)
n = "XGearCCFx2.h"
s = tp.load(n)
s = tp.ins_after(s, "float DomePhHold(); float DomeBoltHold(); bool DomeHitHold();", ["void DomeQ(float Out[4]);         // 確かめ用: ドームの材の欄 Q3〜Q6 の上書き（出荷の版では何もしない）"])
tp.save(n, s)
n = "XGearCCCombatView7.cpp"
s = tp.load(n)
s = tp.rep(s, "\t\t\t\tMd->SetScalarParameterValue(TEXT(\"Q2\"), XGearCCFx2::DomeBoltHold());\n",
           "\t\t\t\tMd->SetScalarParameterValue(TEXT(\"Q2\"), XGearCCFx2::DomeBoltHold());\n"
           "\t\t\t\t{\n"
           "\t\t\t\t\t// 稲妻の筋の太さ・稲妻の濃さ・切り替えで細くする量・稲妻の出る面のしきい（数はここ = 材を建て直さずに合わせられる）\n"
           "\t\t\t\t\tfloat Dq[4] = { Tune::DomeBoltWidth, Tune::DomeBoltGain, Tune::DomeSwapThin, Tune::DomeBoltArea };\n"
           "\t\t\t\t\tXGearCCFx2::DomeQ(Dq);\n"
           "\t\t\t\t\tMd->SetScalarParameterValue(TEXT(\"Q3\"), Dq[0]); Md->SetScalarParameterValue(TEXT(\"Q4\"), Dq[1]); Md->SetScalarParameterValue(TEXT(\"Q5\"), Dq[2]); Md->SetScalarParameterValue(TEXT(\"Q6\"), Dq[3]);\n"
           "\t\t\t\t}\n")
tp.save(n, s)
n = "XGearCCTuning.h"
s = tp.load(n)
s = tp.ins_after(s, "constexpr float PanelShortBleedMps2 = 40.f;", [
    "// 🔴 tune3（docs/78 §5z-20）: 防弾ドームの見えの数（材の欄 Q3〜Q6・見えだけ）",
    "constexpr float DomeBoltWidth = 0.03f, DomeBoltGain = 2.2f, DomeSwapThin = 0.35f, DomeBoltArea = 0.14f;   // 稲妻の筋の太さ・濃さ / 柄の切り替えで細くする量 / 稲妻の出る幅（周りのうち ± これ = 0.14 で約 3 割）",
])
tp.save(n, s)
tp.commit()
print("p2c OK")
