# -*- coding: utf-8 -*-
# tune3 段 2: 撮る場面を 2 つ足す = 台本 59（敵の加速パネルを 25 m 横から = 味方だけの見えが敵の物に出ない事）・台本 60（味方のパネルの手前 5 m = 乗る人の目）
import tp

n = "XGearCCRules.cpp"
s = tp.load(n)
s = tp.rep(s, "(GXGearCCRuleTest >= 55 && GXGearCCRuleTest <= 58)) && InPlay())", "(GXGearCCRuleTest >= 55 && GXGearCCRuleTest <= 60)) && InPlay())")
s = tp.ins_after(s, "case 18: B[0] = Bot(2, true); if (B[0]) { B[0]->PlaceAt(FVector2D(104.f, 0.f), 0.f);", [
    "case 19: B[0] = Bot(2, false); if (B[0]) { B[0]->PlaceAt(FVector2D(104.f, 0.f), 0.f); B[0]->Move->PanCdT = 0.f; } Hu->PlaceAt(FVector2D(104.f, -25.f), 90.f); break;   // 台本 59: 敵のパネル（味方だけの見えは出ない）",
    "case 20: B[0] = Bot(2, true); if (B[0]) { B[0]->PlaceAt(FVector2D(104.f, 0.f), 0.f); B[0]->Move->PanCdT = 0.f; } Hu->PlaceAt(FVector2D(97.f, 0.f), 0.f); break;   // 台本 60: 味方のパネルの手前（乗る人の目 = 柱と縁が前を塞がないか）",
])
s = tp.rep(s, "case 17: case 18: Press(B[0], 0, 5.0f);", "case 17: case 18: case 19: case 20: Press(B[0], 0, 5.0f);")
tp.save(n, s)
tp.commit()
print("p2e OK")
