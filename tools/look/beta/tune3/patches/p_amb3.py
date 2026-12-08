# -*- coding: utf-8 -*-
# tune3 追記 1: 台本 61 の直し = 橋は軸の点の床へ置く（1 回目は立った葉の天辺 = 高さ 127 m へ置いた）・外の音の証人 = 技（ほかの機体の主射撃は鳴らさない作り = 撃たせても何も数えなかった）
import tp

n = "XGearCCRules.cpp"
s = tp.load(n)
s = tp.sub_line(s, "case 21: B[0] = Bot(-1, false); if (B[0]) { B[0]->PlaceAt(FVector2D(45.f, 12.f), 180.f); } Hu->PlaceAt(FVector2D(60.f, 0.f), 0.f); break;",
    "case 21: B[0] = Bot(-1, false); if (B[0]) { B[0]->PlaceAt(FVector2D(45.f, 12.f), 180.f); } Hu->PlaceAt(FVector2D(60.f, 0.f), 0.f); break;",
    "case 21: B[0] = Bot(1, false); B[1] = Bot(2, true); if (B[0]) { B[0]->PlaceAt(FVector2D(45.f, 12.f), 180.f); B[0]->Sk.CanopyReadyAt = 0.f; } if (B[1]) { float Zb = 0.f; if (B[1]->InteriorFloorZM(Zb)) { B[1]->PlaceAtLevel(FVector2D(10.f, 6.f), 0.f, Zb); } else { B[1]->PlaceAt(FVector2D(10.f, 6.f), 0.f); } B[1]->Move->PanCdT = 0.f; } Hu->PlaceAt(FVector2D(60.f, 0.f), 0.f); break;")
s = tp.sub_line(s, "if (bOk) { Hu->PlaceAt(UXGearCCBoard::WorldToMap(Pw) + ((K61 == 3) ? FVector2D(5.f, 0.f) : FVector2D::ZeroVector), 0.f); }",
    "if (bOk) { Hu->PlaceAt(UXGearCCBoard::WorldToMap(Pw) + ((K61 == 3) ? FVector2D(5.f, 0.f) : FVector2D::ZeroVector), 0.f); }",
    "if (bOk) { Hu->PlaceAtLevel(UXGearCCBoard::WorldToMap(Pw) + ((K61 == 3) ? FVector2D(5.f, 0.f) : FVector2D::ZeroVector), 0.f, float(Pw.Z) / 100.f - 1.5f); }   // 点の高さを手掛かりに床を探す（上から探すと、立った橋の葉の天辺に乗った）")
# 外の bot = コアへ撃つ → 技を使う（コアの外の守り手が 30.0 秒にドーム・コアの中の味方のサポートが 31.0 秒に加速パネル）
i = s.index("\tif (B[0] && B[0]->Move)\n", s.index("// 台本 61: 場 → 島の縁"))
j = s.index("\tbreak;\n", i)
ind = s[s.rfind("\n", 0, i) + 1:i]
s = s[:i] + "\tPress(B[0], 1, 30.0f);   // コアの外（45, 12）の守り手のドーム = 人がコアの中に居る間 = 外から届く音（削る側の証人）\n" + ind + "\tPress(B[1], 0, 31.0f);   // コアの中（10, 6）の味方のサポートの加速パネル = コアの中の音（削らない側の証人）\n" + ind + s[j:]
tp.save(n, s)
tp.commit()
print("p_amb3 OK")
