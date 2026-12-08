# -*- coding: utf-8 -*-
# tune3 追記 1: 環境音の確かめの台本 61（場 → 島の縁 → 可動橋 → サブ拠点の結晶 → コアの中 → コアの外・6 秒ずつ）。
#   コアの外の bot がコアへ撃ち続ける = コアの中に居る間、外から届く一発の音が削られるか（証人 = [CC-AMB] の「外の一発を削った」）。
import tp

n = "XGearCCRules.cpp"
s = tp.load(n)
s = tp.ins_after(s, '#include "XGearCCExt.h"', ['#include "XGearCCSoundAmb.h"   // 台本 61（環境音の確かめ）= 場所の音の点を読むだけ'], nth=0)
s = tp.rep(s, "(GXGearCCRuleTest >= 55 && GXGearCCRuleTest <= 60)) && InPlay())", "(GXGearCCRuleTest >= 55 && GXGearCCRuleTest <= 61)) && InPlay())")
s = tp.ins_after(s, "case 20: B[0] = Bot(2, true); if (B[0]) { B[0]->PlaceAt(FVector2D(104.f, 0.f), 0.f);", [
    "case 21: B[0] = Bot(-1, false); if (B[0]) { B[0]->PlaceAt(FVector2D(45.f, 12.f), 180.f); } Hu->PlaceAt(FVector2D(60.f, 0.f), 0.f); break;   // 台本 61: 環境音の聴く順（外の bot = コアの外から撃つ役）",
])
s = tp.ins_after(s, "case 17: case 18: case 19: case 20: Press(B[0], 0, 5.0f);", [
    "case 21:",
    "{",
    "\t// 台本 61: 場 → 島の縁 → 可動橋 → サブ拠点の結晶 → コアの中 → コアの外（6 秒ずつ）。場所の音の点は環境音の部品が置いた物を読む",
    "\tstatic const float At61[6] = { 4.f, 10.f, 16.f, 22.f, 28.f, 34.f };",
    "\tconst int32 K61 = TestStep - 1;",
    "\tif (K61 >= 0 && K61 < 6 && T >= At61[K61])",
    "\t{",
    "\t\t++TestStep;",
    "\t\tFVector Pw = FVector::ZeroVector;",
    "\t\tconst FVector From = Hu->GetActorLocation();",
    "\t\tconst TCHAR* Nm = TEXT(\"場（60, 0）\");",
    "\t\tbool bOk = true;",
    "\t\tif (K61 == 0) { Hu->PlaceAt(FVector2D(60.f, 0.f), 0.f); }",
    "\t\telse if (K61 <= 3)",
    "\t\t{",
    "\t\t\tNm = (K61 == 1) ? TEXT(\"島の縁\") : ((K61 == 2) ? TEXT(\"可動橋\") : TEXT(\"サブ拠点の結晶\"));",
    "\t\t\tbOk = XGearCCSoundAmb::NearestPoint(K61 - 1, From, Pw);",
    "\t\t\tif (bOk) { Hu->PlaceAt(UXGearCCBoard::WorldToMap(Pw) + ((K61 == 3) ? FVector2D(5.f, 0.f) : FVector2D::ZeroVector), 0.f); }",
    "\t\t}",
    "\t\telse if (K61 == 4) { Nm = TEXT(\"コアの中（0, 0）\"); float ZF = 0.f; if (Hu->InteriorFloorZM(ZF)) { Hu->PlaceAtLevel(FVector2D(0.f, 0.f), 0.f, ZF); } else { Hu->PlaceAt(FVector2D(0.f, 0.f), 0.f); } }",
    "\t\telse { Nm = TEXT(\"コアの外（45, 0）\"); Hu->PlaceAt(FVector2D(45.f, 0.f), 0.f); }",
    "\t\tconst FVector2D Mh = UXGearCCBoard::WorldToMap(Hu->GetActorLocation());",
    "\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 台本 61: %d = %s へ置いた（盤面 %.1f, %.1f・高さ %.1f m）%s\"), T, K61, Nm, Mh.X, Mh.Y, float(Hu->GetActorLocation().Z) / 100.f, bOk ? TEXT(\"\") : TEXT(\" 🔴 場所の音の点が無い（置き終わっていない）\"));",
    "\t}",
    "\tif (B[0] && B[0]->Move)",
    "\t{",
    "\t\tB[0]->Move->bFire = (T >= 26.f && T < 40.f);",
    "\t\tconst FRotator Rf = (UXGearCCBoard::MapToWorld(FVector2D(0.f, 0.f), float(B[0]->GetActorLocation().Z)) - B[0]->GetActorLocation()).Rotation();",
    "\t\tB[0]->Move->FireYawDeg = float(Rf.Yaw); B[0]->Move->FirePitchDeg = 0.f;",
    "\t}",
    "\tbreak;",
    "}",
])
tp.save(n, s)
tp.commit()
print("p_amb2 OK")
