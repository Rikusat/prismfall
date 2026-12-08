# -*- coding: utf-8 -*-
# tune3 段 2（docs/78 §5z-20）: 見え。口 = xgear.CCFxTune3（1 = 既定 / 0 = tune1 の見え）・xgear.CCFxPanelLook（加速パネルの見えの案 0 前 / 1 案 A / 2 案 B）
#   防弾ドーム: 材の欄 Q0（口）・Q1（区画の年齢 = 柄の進みと稲妻の時刻）・Q2（稲妻の時刻を止める = 確かめ用）を配る。当たった所の白い光 = 前からの「手元の見せ弾が面で止まった点」（Hit0〜3）を材が読む
#   加速パネル（味方の物だけ強く）: 案 A = 面の視認性の段（縁を太く・前と後ろの縁・明るく）+ 辺の線を太く + 矢を大きく / 案 B = 案 A + 四隅の留めの結晶を「立ち上がる光の柱」に替える（部品の数は同じ）
#   確かめ用（出荷の版には無い）: xgear.CCFxDomePh（柄の進みを止める 秒）・xgear.CCFxDomeBolt（稲妻の時刻を止める 秒）・xgear.CCFxDomeHit（1 = カメラの側の面に当たりを置き続ける）
#   🔴 見えだけ: 読むのは配られた区画と手元の時刻とカメラだけ。規則・当たり・複製に触らない
import tp

n = "XGearCCFx2.cpp"
s = tp.load(n)
s = tp.ins_after(s, "FAutoConsoleVariableRef CVarFxTuneLook(TEXT(\"xgear.CCFxTune\"), GFxTuneLook,", [
    "// 🔴 tune3（docs/78 §5z-20・Ric 2026-12-09）: 防弾ドームの柄 3 種の切り替え・稲妻・当たった所の白い光 / 加速パネルの視認性",
    "int32 GFxTune3 = 1;",
    "FAutoConsoleVariableRef CVarFxTune3(TEXT(\"xgear.CCFxTune3\"), GFxTune3, TEXT(\"CC docs/78 §5z-20（tune3）: 1 = 防弾ドームの柄 3 種の切り替え + 稲妻 + 当たった所の白い光・加速パネルの視認性（既定）/ 0 = tune1 の見え\"));",
    "int32 GFxPanelLook = 2;",
    "FAutoConsoleVariableRef CVarFxPanelLook(TEXT(\"xgear.CCFxPanelLook\"), GFxPanelLook, TEXT(\"CC docs/78 §5z-20（tune3）: 加速パネル（味方の物）の見えの案。0 = 前 / 1 = 案 A（縁を太く明るく・前と後ろの縁・矢を大きく）/ 2 = 案 B（案 A + 四隅に立ち上がる光の柱）。xgear.CCFxTune3 が入の時だけ\"));",
    "#if !UE_BUILD_SHIPPING",
    "float GFxDomePh = -1.f, GFxDomeBolt = -1.f; int32 GFxDomeHit = 0;",
    "FAutoConsoleVariableRef CVarFxDomePh(TEXT(\"xgear.CCFxDomePh\"), GFxDomePh, TEXT(\"CC 確かめ（tune3）: 防弾ドームの柄の進みをこの秒で止める（-1 = 切）。2.3 秒で 1 柄・最後の 0.5 秒が切り替え\"), ECVF_Cheat);",
    "FAutoConsoleVariableRef CVarFxDomeBolt(TEXT(\"xgear.CCFxDomeBolt\"), GFxDomeBolt, TEXT(\"CC 確かめ（tune3）: 防弾ドームの稲妻の時刻をこの秒で止める（-1 = 切）。1.9 秒の周期の頭 0.3 秒に走る\"), ECVF_Cheat);",
    "FAutoConsoleVariableRef CVarFxDomeHit(TEXT(\"xgear.CCFxDomeHit\"), GFxDomeHit, TEXT(\"CC 確かめ（tune3）: 1 = 防弾ドームのカメラの側の面に、当たりを置き続ける（白い光を止めて撮る）\"), ECVF_Cheat);",
    "#endif",
], rel=-1)
s = tp.ins_after(s, "bool TuneLook(const UWorld* W) { return GFxTuneLook != 0 && Gap(W); }", [
    "bool Tune3Look(const UWorld* W) { return GFxTune3 != 0 && TuneLook(W); }",
    "int32 PanelLook(const UWorld* W) { return Tune3Look(W) ? FMath::Clamp(GFxPanelLook, 0, 2) : 0; }",
    "#if !UE_BUILD_SHIPPING",
    "float DomePhHold() { return GFxDomePh; }",
    "float DomeBoltHold() { return GFxDomeBolt; }",
    "bool DomeHitHold() { return GFxDomeHit != 0; }",
    "#else",
    "float DomePhHold() { return -1.f; }",
    "float DomeBoltHold() { return -1.f; }",
    "bool DomeHitHold() { return false; }",
    "#endif",
])
tp.save(n, s)
n = "XGearCCFx2.h"
s = tp.load(n)
s = tp.ins_after(s, "bool TuneLook(const UWorld* W);", [
    "bool Tune3Look(const UWorld* W);  // 🔴 tune3（docs/78 §5z-20）: xgear.CCFxTune3（ドームの柄の切り替え・稲妻・当たりの光・加速パネルの視認性・0 = tune1 の見え）",
    "int32 PanelLook(const UWorld* W); // 加速パネルの見えの案（0 前 / 1 案 A / 2 案 B）",
    "float DomePhHold(); float DomeBoltHold(); bool DomeHitHold();   // 確かめ用（出荷の版では切）",
])
tp.save(n, s)

n = "XGearCCCombatView7.cpp"
s = tp.load(n)
# ---- 防弾ドーム
s = tp.rep(s, "\t\t\t\tGapApplyCanopy(Md, FVector(Fd.Pos));   // 被弾の輪（手元の見せ弾が面で止まった点）\n",
           "\t\t\t\tGapApplyCanopy(Md, FVector(Fd.Pos));   // 被弾の輪（手元の見せ弾が面で止まった点）\n"
           "\t\t\t\t// 🔴 tune3（docs/78 §5z-20）: 柄 3 種の切り替え・稲妻・当たった所の白い光 = 材が描く（Q0 口・Q1 区画の年齢・Q2 稲妻の時刻の止め）\n"
           "\t\t\t\tconst bool bT3 = XGearCCFx2::Tune3Look(W);\n"
           "\t\t\t\tMd->SetScalarParameterValue(TEXT(\"Q0\"), bT3 ? 1.f : 0.f);\n"
           "\t\t\t\tMd->SetScalarParameterValue(TEXT(\"Q1\"), (XGearCCFx2::DomePhHold() >= 0.f) ? XGearCCFx2::DomePhHold() : Age);\n"
           "\t\t\t\tMd->SetScalarParameterValue(TEXT(\"Q2\"), XGearCCFx2::DomeBoltHold());\n"
           "\t\t\t\tif (XGearCCFx2::DomeHitHold()) { const FVector Hp = Ct + (CamP - Ct).GetSafeNormal() * (Rs * 100.f); Md->SetVectorParameterValue(TEXT(\"Hit0\"), FLinearColor(float(Hp.X), float(Hp.Y), float(Hp.Z), W->GetTimeSeconds() - 0.03f)); }   // 確かめ: カメラの側の面に当たりを置き続ける\n"
           "\t\t\t\tif (bT3) { ++NTn3[0]; }\n")
# ---- 加速パネル
s = tp.rep(s, "\t\t\tX2Draw(K0 | 16, TEXT(\"Ribbon\"), TEXT(\"Road_N\"), FTransform(FRotator(0.f, Fd.Yaw, 0.f), Ct - Dp * (Lr * 0.5f) + FVector(0.f, 0.f, 2.f), FVector(Lr / 100.f, Fd.R * 2.f, 1.f)), Cf, Lr, bMine ? (0.5f + 2.3f * Arm) : 0.3f, (bMine ? 1.6f : 0.55f) * K, 0.f);\n",
           "\t\t\t// 🔴 tune3（docs/78 §5z-20・Ric「設置されていることが分かるように視認性を上げてください」）: 案 A = 面の視認性の段 + 辺と矢を強く / 案 B = 案 A + 四隅に立ち上がる光の柱。味方の物だけ（相手の物は薄いまま）\n"
           "\t\t\tconst int32 PLk = bMine ? XGearCCFx2::PanelLook(W) : 0;\n"
           "\t\t\tif (PLk > 0) { ++NTn3[PLk]; }\n"
           "\t\t\tX2Draw(K0 | 16, TEXT(\"Ribbon\"), TEXT(\"Road_N\"), FTransform(FRotator(0.f, Fd.Yaw, 0.f), Ct - Dp * (Lr * 0.5f) + FVector(0.f, 0.f, 2.f), FVector(Lr / 100.f, Fd.R * 2.f, 1.f)), Cf, Lr, bMine ? (0.5f + 2.3f * Arm) : 0.3f, (bMine ? ((PLk > 0) ? 2.6f : 1.6f) : 0.55f) * K, (PLk > 0) ? 1.f : 0.f);\n")
s = tp.rep(s, "\t\t\t\tX2Draw(K0 | uint64(20 + c), TEXT(\"Crystal_0\"), bMine ? TEXT(\"CrystalS_N\") : TEXT(\"CrystalD_N\"), FTransform(FRotator(90.f, Fd.Yaw + 45.f + 90.f * float(c), 0.f), Cn + FVector(0.f, 0.f, bMine ? 70.f : 28.f), FVector(bMine ? 1.9f : 0.7f, 1.2f, 1.2f) * InK), Cp);\n",
           "\t\t\t\tif (PLk == 2) { X2Draw(K0 | uint64(20 + c), TEXT(\"Tube\"), TEXT(\"Column_N\"), FTransform(R0, Cn, FVector(0.55f, 0.55f, 5.0f * InK)), FLinearColor(Tc.R * 2.6f, Tc.G * 2.6f, Tc.B * 2.6f, 1.f), 3.f, 1.4f, (1.0f + 0.8f * Arm) * K, 0.f); }   // 案 B: 立ち上がる光の柱（高さ 5 m・チームの色を強く = 遠くの霞の中でも色が残る・近くでは材が消える = 乗っている時に視界を塞がない）\n"
           "\t\t\t\telse\n"
           "\t\t\t\tX2Draw(K0 | uint64(20 + c), TEXT(\"Crystal_0\"), bMine ? TEXT(\"CrystalS_N\") : TEXT(\"CrystalD_N\"), FTransform(FRotator(90.f, Fd.Yaw + 45.f + 90.f * float(c), 0.f), Cn + FVector(0.f, 0.f, bMine ? 70.f : 28.f), FVector(bMine ? 1.9f : 0.7f, 1.2f, 1.2f) * InK), Cp);\n")
s = tp.rep(s, "FLinearColor(Cp.R, Cp.G, Cp.B, 0.85f * K), 14.f, 2.f, 1.f, 0.f, 0.4f); }",
           "(PLk > 0) ? FLinearColor(Cp.R * 2.2f, Cp.G * 2.2f, Cp.B * 2.2f, K) : FLinearColor(Cp.R, Cp.G, Cp.B, 0.85f * K), (PLk > 0) ? 34.f : 14.f, 2.f, 1.f, 0.f, 0.4f); }")
s = tp.rep(s, "FVector(1.8f, 1.9f, 1.9f) * (0.35f + 0.65f * Fa) * InK), FLinearColor(Cf.R, Cf.G, Cf.B, 0.95f));",
           "FVector(1.8f, 1.9f, 1.9f) * (0.35f + 0.65f * Fa) * InK * ((PLk > 0) ? 1.35f : 1.f)), FLinearColor(Cf.R, Cf.G, Cf.B, 0.95f));")
tp.save(n, s)

n = "XGearCCCombatView.h"
s = tp.load(n)
s = tp.ins_before(s, "void GapApplyCanopy(UMaterialInstanceDynamic* Md, const FVector& Center);", [
    "int32 NTn3[3] = { 0, 0, 0 };   // 🔴 tune3: 描いた回り（0 = ドームの新しい見え / 1 = 加速パネル 案 A / 2 = 案 B）= 証人",
])
tp.save(n, s)

n = "XGearCCCombatView6.cpp"
s = tp.load(n)
i = s.index("UE_LOG(LogTemp, Warning, TEXT(\"[CC-TUNEFX] 段 2 の見え（xgear.CCFxTune 1）描いた回り:")
ls = s.rfind(tp.NL, 0, i) + 1
ind = s[ls:i]
s = s[:ls] + ind + "UE_LOG(LogTemp, Warning, TEXT(\"[CC-TUNEFX] tune3 の見え（xgear.CCFxTune3 %d・加速パネルの案 %d）描いた回り: ドームの柄の切り替え + 稲妻 + 当たりの光 %d・加速パネル 案 A %d・案 B %d\"), XGearCCFx2::Tune3Look(GetWorld()) ? 1 : 0, XGearCCFx2::PanelLook(GetWorld()), NTn3[0], NTn3[1], NTn3[2]);" + tp.NL + s[ls:]
tp.save(n, s)

# ---- 撮る場面: 台本 53〜56（場面 13〜16）
n = "XGearCCRules.cpp"
s = tp.load(n)
s = tp.rep(s, "if (GXGearCCRuleTest >= 40 && GXGearCCRuleTest <= 52 && InPlay())", "if (((GXGearCCRuleTest >= 40 && GXGearCCRuleTest <= 52) || (GXGearCCRuleTest >= 55 && GXGearCCRuleTest <= 58)) && InPlay())")
s = tp.rep(s, "\t\t\tcase 12: B[1] = Bot(-1, false); Hu->PlaceAt(FVector2D(108.f, 0.f), 0.f); if (B[1]) { B[1]->PlaceAt(FVector2D(117.f, 0.f), 180.f); } break;\n",
           "\t\t\tcase 12: B[1] = Bot(-1, false); Hu->PlaceAt(FVector2D(108.f, 0.f), 0.f); if (B[1]) { B[1]->PlaceAt(FVector2D(117.f, 0.f), 180.f); } break;\n"
           "\t\t\t// 🔴 tune3（docs/78 §5z-20）の場面: 15 = 相手のドームを外から・味方のアサルトが撃つ / 16 = 味方のドームを中から・相手のアサルトが外から撃つ / 17 = 味方の加速パネルを 56 m 先から / 18 = 味方の加速パネルを 25 m 先の横から\n"
           "\t\t\tcase 15: B[0] = Bot(1, false); B[1] = Bot(-1, true);   /* 撃つ味方 = 役を選ばない（人が役 0 の時、味方に役 0 がもう 1 機 居ない = 撃つ役が空だった）*/ if (B[0]) { B[0]->PlaceAt(FVector2D(116.f, 0.f), 180.f); B[0]->Sk.CanopyReadyAt = 0.f; } if (B[1]) { B[1]->PlaceAt(FVector2D(104.f, -5.f), 0.f); } Hu->PlaceAt(FVector2D(100.f, 0.f), 0.f); break;   /* 人は盤面 x 100 より東（x 98 の辺りに壁が在る = 96 では壁しか写らなかった）*/\n"
           "\t\t\tcase 16: B[0] = Bot(1, true); B[1] = Bot(0, false); if (B[0]) { B[0]->PlaceAt(FVector2D(116.f, 0.f), 180.f); B[0]->Sk.CanopyReadyAt = 0.f; } if (B[1]) { B[1]->PlaceAt(FVector2D(132.f, -3.f), 180.f); } Hu->PlaceAt(FVector2D(112.f, 2.f), 0.f); break;\n"
           "\t\t\tcase 17: B[0] = Bot(2, true); if (B[0]) { B[0]->PlaceAt(FVector2D(40.f, 0.f), 180.f); B[0]->Move->PanCdT = 0.f; } Hu->PlaceAt(FVector2D(96.f, 0.f), 180.f); break;   /* 56 m 先（人を x 120 に置くと、x 98 の辺りの壁に隠れた）*/\n"
           "\t\t\tcase 18: B[0] = Bot(2, true); if (B[0]) { B[0]->PlaceAt(FVector2D(104.f, 0.f), 0.f); B[0]->Move->PanCdT = 0.f; } Hu->PlaceAt(FVector2D(104.f, -25.f), 90.f); break;\n")
s = tp.rep(s, "\t\t\tcase 11: if (B[0]) { B[0]->Move->bFire = (T >= 5.0f && T < 8.0f); } break;\n",
           "\t\t\tcase 11: if (B[0]) { B[0]->Move->bFire = (T >= 5.0f && T < 8.0f); } break;\n"
           "\t\t\tcase 15: case 16: Press(B[0], 1, 5.0f); if (B[1]) { B[1]->Move->bFire = (T >= 6.5f && T < 13.0f); } break;\n"
           "\t\t\tcase 17: case 18: Press(B[0], 0, 5.0f); if (B[0] && T >= 5.6f && T < 6.4f) { B[0]->SetDrive(1.f, 0.f, false); } break;\n")
tp.save(n, s)
tp.commit()
print("p2 OK")
