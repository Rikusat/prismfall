# -*- coding: utf-8 -*-
# tune3 段 2 の撮る口: 口 11 = 防弾ドーム（切・柄 0 / 切り替えの途中 4 コマ / 柄 1 / 柄 2・稲妻 2 つ・当たりの光）・口 12 = 加速パネル（前・案 A・案 B）
#   時間を止めた同じ瞬間に、確かめの口（xgear.CCFxDomePh ほか）を項目ごとに置いて撮る。撮る場面（台本 55〜58）は時間の伸び縮みに触らない（止めた時間を戻さない）
import tp

n = "XGearCCGameMode.cpp"
s = tp.load(n)
s = tp.rep(s, "else if (ShotStep > 0 && (ShotMode == 7 || ShotMode == 8 || ShotMode == 9 || ShotMode == 10))", "else if (ShotStep > 0 && (ShotMode >= 7 && ShotMode <= 12))")
s = tp.ins_before(s, "const int32 Nb = Items.Num();", [
    "// 🔴 tune3（docs/78 §5z-20）: 口 11 = 防弾ドーム / 口 12 = 加速パネル（味方の物）。同じ瞬間の前と後・切り替えのコマの並び",
    "if (ShotMode == 11)",
    "{",
    "\tstatic const FShotItem T11[] = { { TEXT(\"dm_w0\"), TEXT(\"\") }, { TEXT(\"dm_w1\"), TEXT(\"\") }, { TEXT(\"dm_w2\"), TEXT(\"\") },",
    "\t\t{ TEXT(\"dm_off\"), TEXT(\"xgear.CCFxTune3=0\") },",
    "\t\t{ TEXT(\"dm_p0\"), TEXT(\"xgear.CCFxDomePh=1.0;xgear.CCFxDomeBolt=1.0\") },",
    "\t\t{ TEXT(\"dm_t1\"), TEXT(\"xgear.CCFxDomePh=1.90;xgear.CCFxDomeBolt=1.0\") }, { TEXT(\"dm_t2\"), TEXT(\"xgear.CCFxDomePh=2.00;xgear.CCFxDomeBolt=1.0\") },",
    "\t\t{ TEXT(\"dm_t3\"), TEXT(\"xgear.CCFxDomePh=2.10;xgear.CCFxDomeBolt=1.0\") }, { TEXT(\"dm_t4\"), TEXT(\"xgear.CCFxDomePh=2.20;xgear.CCFxDomeBolt=1.0\") },",
    "\t\t{ TEXT(\"dm_p1\"), TEXT(\"xgear.CCFxDomePh=3.30;xgear.CCFxDomeBolt=1.0\") }, { TEXT(\"dm_p2\"), TEXT(\"xgear.CCFxDomePh=5.60;xgear.CCFxDomeBolt=1.0\") },",
    "\t\t{ TEXT(\"dm_bolt\"), TEXT(\"xgear.CCFxDomePh=1.0;xgear.CCFxDomeBolt=0.12\") }, { TEXT(\"dm_bolt2\"), TEXT(\"xgear.CCFxDomePh=1.0;xgear.CCFxDomeBolt=2.02\") },",
    "\t\t{ TEXT(\"dm_hit\"), TEXT(\"xgear.CCFxDomePh=1.0;xgear.CCFxDomeBolt=1.0;xgear.CCFxDomeHit=1\") },",
    "\t\t{ TEXT(\"dm_p0b\"), TEXT(\"xgear.CCFxDomePh=1.0;xgear.CCFxDomeBolt=1.0\") }, { TEXT(\"dm_off2\"), TEXT(\"xgear.CCFxTune3=0\") } };",
    "\tfor (const FShotItem& It : T11) { Items.Add(TPair<FString, FString>(It.Pre, It.Kv)); }",
    "}",
    "if (ShotMode == 12)",
    "{",
    "\tstatic const FShotItem T12[] = { { TEXT(\"pn_w0\"), TEXT(\"\") }, { TEXT(\"pn_w1\"), TEXT(\"\") }, { TEXT(\"pn_w2\"), TEXT(\"\") },",
    "\t\t{ TEXT(\"pn_0\"), TEXT(\"xgear.CCFxPanelLook=0\") }, { TEXT(\"pn_a\"), TEXT(\"xgear.CCFxPanelLook=1\") }, { TEXT(\"pn_b\"), TEXT(\"xgear.CCFxPanelLook=2\") }, { TEXT(\"pn_0b\"), TEXT(\"xgear.CCFxPanelLook=0\") } };",
    "\tfor (const FShotItem& It : T12) { Items.Add(TPair<FString, FString>(It.Pre, It.Kv)); }",
    "}",
])
tp.save(n, s)

n = "XGearCCRules.cpp"
s = tp.load(n)
s = tp.rep(s, "\t\t\tif (AWorldSettings* Ws = GetWorld()->GetWorldSettings()) { Ws->SetTimeDilation(bSlow ? 0.25f : 1.f); }\n",
           "\t\t\tif (Sc < 15) { if (AWorldSettings* Ws = GetWorld()->GetWorldSettings()) { Ws->SetTimeDilation(bSlow ? 0.25f : 1.f); } }   // 🔴 tune3: 場面 15〜18 は時間の伸び縮みに触らない（撮る口 11・12 が時間を止める）\n")
tp.save(n, s)
tp.commit()
print("p2b OK")
