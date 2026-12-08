# -*- coding: utf-8 -*-
# tune3 追記 1: 台本 61 の直し 2 = 橋は軸の拠点（配置ファイルの bridge の site）の床へ置く（橋の線の下は谷 = 落ちた）・コアの中の味方はコアの中の場面の間だけ置く（始めから置くと制圧のアナウンスが測る窓に入った）
import tp

n = "XGearCCRules.cpp"
s = tp.load(n)
s = tp.sub_line(s, "case 21: B[0] = Bot(1, false); B[1] = Bot(2, true);",
    "if (B[1]) { float Zb = 0.f; if (B[1]->InteriorFloorZM(Zb)) { B[1]->PlaceAtLevel(FVector2D(10.f, 6.f), 0.f, Zb); } else { B[1]->PlaceAt(FVector2D(10.f, 6.f), 0.f); } B[1]->Move->PanCdT = 0.f; }",
    "if (B[1]) { B[1]->PlaceAt(FVector2D(-150.f, 60.f), 0.f); B[1]->Move->PanCdT = 0.f; }")
s = tp.rep(s, "\tbOk = XGearCCSoundAmb::NearestPoint(K61 - 1, From, Pw);\n",
    "\tbOk = XGearCCSoundAmb::NearestPoint(K61 - 1, From, Pw);\n"
    "\tif (const UXGearCCBoard* Brd = (K61 == 2) ? UXGearCCBoard::Get(GetWorld()) : nullptr)\n"
    "\t{\n"
    "\t\t// 橋 = 軸の拠点（配置ファイルの bridge の site）の床。橋の線の下は谷 = 点の真下に床が無い\n"
    "\t\tfloat Bd = 1.e12f;\n"
    "\t\tfor (const FXGearCCSite& St : Brd->Sites) { if (St.Kind != TEXT(\"bridge\")) { continue; } const FVector Sw = UXGearCCBoard::MapToWorld(St.P); const float D = float(FVector::DistSquared2D(Sw, From)); if (D < Bd) { Bd = D; Pw = FVector(Sw.X, Sw.Y, 150.f); bOk = true; } }\n"
    "\t}\n")
s = tp.sub_line(s, "else if (K61 == 4) { Nm = TEXT(\"コアの中（0, 0）\");", "Hu->PlaceAt(FVector2D(0.f, 0.f), 0.f); } }",
    "Hu->PlaceAt(FVector2D(0.f, 0.f), 0.f); } if (B[1]) { if (Hu->InteriorFloorZM(ZF)) { B[1]->PlaceAtLevel(FVector2D(10.f, 6.f), 0.f, ZF); } else { B[1]->PlaceAt(FVector2D(10.f, 6.f), 0.f); } } }")
s = tp.sub_line(s, "else { Nm = TEXT(\"コアの外（45, 0）\"); Hu->PlaceAt(FVector2D(45.f, 0.f), 0.f); }", "Hu->PlaceAt(FVector2D(45.f, 0.f), 0.f); }", "Hu->PlaceAt(FVector2D(45.f, 0.f), 0.f); if (B[1]) { B[1]->PlaceAt(FVector2D(-150.f, 60.f), 0.f); } }")
s = tp.sub_line(s, "Press(B[1], 0, 31.0f);", "Press(B[1], 0, 31.0f);", "Press(B[1], 0, 30.5f);")
tp.save(n, s)
tp.commit()
print("p_amb4 OK")
