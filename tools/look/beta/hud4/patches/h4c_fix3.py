# -*- coding: utf-8 -*-
"""HUD4c の直し 3（build_c2 の枚を測ってから）:
  4. 撮る口 15: 試合の前（準備の 3 秒）から続いている重なりでも 1 回撮る（前 = 世界を初めて見た時の数を「見た」にした = 始まりが無いので撮らなかった = shot_C2f の枚 0）
  2. 輪を回る白い光の強さの口 xgear.CCResp4SweepK（既定 1 = 仕様の白 / 見本の動画の明るさの差 +60〜96 は、動く細い線が動画の圧縮で薄くなった値 = 止まっている白い線は 237 のまま）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

Gm = "XGearCCGameMode.cpp"
m = load(Gm)
m = rep(m, "if (GShotLayerWorld.Get() != GetWorld()) { GShotLayerWorld = GetWorld(); GShotLayerSeen = XGearCCCfg::HudLayerHits(); GShotLayerN = 0; GShotLayerT = -99.f; }",
        "if (GShotLayerWorld.Get() != GetWorld()) { GShotLayerWorld = GetWorld(); GShotLayerSeen = 0; GShotLayerN = 0; GShotLayerT = -99.f; }   // 🔴 HUD4c 直し 3: 試合の前から続く重なりも 1 回撮る")
save(Gm, m)

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "static float GXGearCCResp4BlinkPeriod = 2.0f;\n",
        "static float GXGearCCResp4SweepK = 1.f;\n"
        "static FAutoConsoleVariableRef CVarXGearCCResp4SweepK(TEXT(\"xgear.CCResp4SweepK\"), GXGearCCResp4SweepK, TEXT(\"CC HUD4c 2: 輪を回る白い光の強さの倍率（既定 1 = 仕様の白 = 頭 1.0・尾 0.9〜0.15 / 0.3 前後 = 見本の動画の明るさ〔動く細い線は動画の圧縮で薄くなる〕）\"));\n"
        "static float GXGearCCResp4BlinkPeriod = 2.0f;\n")
s = rep(s, "const float Ik = FMath::Sin(UE_PI * U) * Kr0, Rr = 111.f * K * RingS",
        "const float Ik = FMath::Sin(UE_PI * U) * Kr0 * FMath::Clamp(GXGearCCResp4SweepK, 0.f, 1.f), Rr = 111.f * K * RingS")
save(L, s)
commit()
print("OK h4c fix3")
