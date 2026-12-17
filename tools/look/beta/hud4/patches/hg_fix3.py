# -*- coding: utf-8 -*-
"""HUD4g 直し 3: 外の輪の 12 時の切れ目を閉じる（輪の組を下げたら見えるようになった）。
  測り（build_hg2・1080p・残り 0.74・下げ 48）: 外の輪の 12 時（x 959）だけ明るさ 87（隣 200・地 64）= 1 画素の暗い切れ目。
  原因 = H3Arc の細い線は折れ線 1 本（12 時から時計回り）= 全円の始まりと終わりが同じ点で、Slate の線の端のぼかしが両方から掛かる。
  前は倒した敵の印（ロゴ）が上に重なって隠れていた。全円の細い線の同じ切れ目は地図・作戦会議の丸などにも前から在る（docs/94 §2.25 の 7 = 一覧に書く・直さない）。
  → H3Arc に「閉じる重ね」（画素・既定 0 = 前と同じ点の並び）を足し、外の輪だけ xgear.CCResp4OuterOv（1080p の画素・既定 1）を渡す。下げ 0 の時は渡さない（戻す口 = 前と同じ画素）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep, ins_after  # noqa: E402

L = load("XGearCCHUDLook.cpp")
L = rep(L, "\tvoid H3Arc(float Cx, float Cy, float R, float Frac, const FLinearColor& Col, float Th)\n",
        "\tvoid H3Arc(float Cx, float Cy, float R, float Frac, const FLinearColor& Col, float Th, float CloseOvPx = 0.f)\n")
L = rep(L,
        "\t\tfor (int32 k = 0; k <= N; ++k) { const float A = -UE_HALF_PI + UE_TWO_PI * Frac * float(k) / float(N); Po.Pts.Add(FVector2f(Cx + FMath::Cos(A) * R, Cy + FMath::Sin(A) * R)); }\n",
        "\t\t// 🔴 HUD4g 直し 3: 全円の細い線 = 始まりと終わり（12 時）の端のぼかしが両方から掛かって 1 画素の暗い切れ目になる → CloseOvPx 画素だけ先まで描いて閉じる（既定 0 = 前と同じ点の並び）\n"
        "\t\tconst float Sw = UE_TWO_PI * Frac + ((Frac >= 0.999f && CloseOvPx > 0.f && R > 1.f) ? CloseOvPx / R : 0.f);\n"
        "\t\tfor (int32 k = 0; k <= N; ++k) { const float A = -UE_HALF_PI + Sw * float(k) / float(N); Po.Pts.Add(FVector2f(Cx + FMath::Cos(A) * R, Cy + FMath::Sin(A) * R)); }\n")
L = ins_after(L, "static FAutoConsoleVariableRef CVarXGearCCResp4RingDY(", [
    "static float GXGearCCResp4OuterOv = 1.f;   // 🔴 HUD4g 直し 3",
    "static FAutoConsoleVariableRef CVarXGearCCResp4OuterOv(TEXT(\"xgear.CCResp4OuterOv\"), GXGearCCResp4OuterOv, TEXT(\"CC HUD4g 直し 3: リスポーンの外の輪（細い全円）の 12 時の切れ目を閉じる重ね（1080p の画素・既定 1・0 = 前の切れ目）。下げ 0（xgear.CCResp4RingDY 0）の時は使わない\"));",
])
L = rep(L,
        "\t\tH3Arc(Cx, Cy, (121.f + 23.f * Ko) * K * RingS, 1.f, FLinearColor(0.92f, 0.95f, 1.f, 0.95f * Ko * Kr0), FMath::Max(1.f, 1.8f * K));",
        "\t\tH3Arc(Cx, Cy, (121.f + 23.f * Ko) * K * RingS, 1.f, FLinearColor(0.92f, 0.95f, 1.f, 0.95f * Ko * Kr0), FMath::Max(1.f, 1.8f * K), (FMath::Abs(DyK) < 0.01f) ? 0.f : FMath::Max(0.f, GXGearCCResp4OuterOv) * K);   // 🔴 HUD4g 直し 3: 12 時の切れ目を閉じる")
save("XGearCCHUDLook.cpp", L)
commit()
print("OK hg fix3")
