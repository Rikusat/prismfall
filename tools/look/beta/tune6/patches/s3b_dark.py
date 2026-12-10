# -*- coding: utf-8 -*-
# tune6 段 3 の 2: 暗闇の中の床と壁の輪郭を出す光の作りを直す。
#   試し撮り s3_dark0 = 空を黒くすると床が真っ黒（暗さ 3 段の差も出ない）。原因 = 空の光（SkyLight）は空の写し（real_time_capture）= 空を黒くすると床へ届く光も 0。
#   直し = 鍵の光（夜の月）を前半で 0 へ落とし、後半で「真上からの弱い・色なしの埋めの光」を 0 から入れる（月は無い = 円盤は出ない・影は真下に短い）。
#         暗さ 3 段 = この埋めの光の強さ（KeyLux）。稲光の一瞬の持ち上げも、この光に掛ける（空の光は写しが黒いので効かない）。
#         結晶が自分で光る量をもっと下げる（試し撮り = 夜の 0.30 倍でも紫の群れが明るすぎた）。
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches"))
import tp  # noqa: E402

NL, T = tp.NL, tp.TAB

h = tp.load("XGearCCBoardView.h")
h = tp.rep(h, "float DarkSkyBase = -1.f;           // 暗闇を掛けた後の空の光の強さ（稲光の一瞬の持ち上げの基）",
           "float DarkKeyBase = -1.f;           // 暗闇の中の埋めの光（真上から・色なし）の強さ（稲光の一瞬の持ち上げの基）")
tp.save("XGearCCBoardView.h", h)

s = tp.load("XGearCCBoardView.cpp")
s = s.replace("DarkSkyBase", "DarkKeyBase")

# 太陽の向き: 暗闇の後半 = 真上に近い向き（空の流れが配る向きをここで替える = 1 回の配りで向きを 2 度書かない）
a = "const float SunElNow = (bSunExact || FMath::Abs(SunElWant - SkySunElApplied) >= FMath::Max(0.f, Pv(TEXT(\"SfSunStepDeg\"), XGearCCSkyFlow::SunStepDeg))) ? SunElWant : SkySunElApplied;"
s = tp.rep(s, a,
           "const float SunElFlow = (bSunExact || FMath::Abs(SunElWant - SkySunElApplied) >= FMath::Max(0.f, Pv(TEXT(\"SfSunStepDeg\"), XGearCCSkyFlow::SunStepDeg))) ? SunElWant : SkySunElApplied;" + NL +
           T + "// 🔴 tune6 段 3: 終盤の暗闇の後半 = 鍵の光は「真上からの弱い埋めの光」になる（前半で夜の光を 0 へ落としてから向きを替える = 影が動いて見えない）" + NL +
           T + "const float DkW = (XGearCCDark::On() && !XGearCCSkyFlow::Held(255)) ? XGearCCDark::Weight(T) : 0.f;" + NL +
           T + "const float SunElNow = (DkW >= 0.5f) ? FMath::Clamp(Pv(TEXT(\"DkKeyEl\"), 72.f), 30.f, 89.f) : SunElFlow;")

a = (T * 3 + "if (GXGearCCKitSun < 0.f) { Sc->SetIntensity(Sc->Intensity * K(TEXT(\"SunK\"))); }" + NL +
     T * 3 + "SunNow = Sc->Intensity;")
b = (T * 3 + "if (GXGearCCKitSun < 0.f)" + NL +
     T * 3 + "{" + NL +
     T * 4 + "// 前半 = 夜の鍵の光（月）を 0 へ / 後半 = 真上からの弱い埋めの光（色なし・暗さ 3 段 = KeyLux）を 0 から。向きは ApplySkyFlow が後半で真上へ替えている" + NL +
     T * 4 + "const float V = (D < 0.5f) ? Sc->Intensity * (1.f - FMath::SmoothStep(0.f, 0.5f, D)) : XGearCCDark::LevelVal(TEXT(\"KeyLux\")) * FMath::SmoothStep(0.5f, 1.f, D);" + NL +
     T * 4 + "DarkKeyBase = V;" + NL +
     T * 4 + "Sc->SetIntensity(V * (bBoltLit ? DarkFlashK : 1.f));" + NL +
     T * 4 + "if (D >= 0.5f && (GXGearCCKitSunRGB.IsEmpty() || GXGearCCKitSunRGB == TEXT(\"-\"))) { Sc->SetLightColor(FLinearColor(0.80f, 0.84f, 1.00f), /*bSRGB=*/true); }   // 冷たい灰（チームの色に寄らない）" + NL +
     T * 3 + "}" + NL +
     T * 3 + "else { DarkKeyBase = -1.f; }" + NL +
     T * 3 + "SunNow = Sc->Intensity;")
s = tp.rep(s, a, b)
a = T * 3 + "if (GXGearCCKitSky < 0.f) { DarkKeyBase = Sc->Intensity * K(TEXT(\"SkyK\")); Sc->SetIntensity(DarkKeyBase * (bBoltLit ? DarkFlashK : 1.f)); } else { DarkKeyBase = -1.f; }"
s = tp.rep(s, a, T * 3 + "if (GXGearCCKitSky < 0.f) { Sc->SetIntensity(Sc->Intensity * K(TEXT(\"SkyK\"))); }   // 空の光は空の写し = 空を黒くした分だけ自分で暗くなる（ここは段の微調整だけ）")

# 稲光の一瞬の持ち上げ = 埋めの光へ
a = (T + "USkyLightComponent* SkyC = nullptr;" + NL +
     T + "if (bHit || bBoltLit) { for (TActorIterator<ASkyLight> It(W); It; ++It) { SkyC = It->GetLightComponent(); break; } }")
b = (T + "UDirectionalLightComponent* KeyC = nullptr;" + NL +
     T + "if (bHit || bBoltLit) { for (TActorIterator<ADirectionalLight> It(W); It; ++It) { KeyC = Cast<UDirectionalLightComponent>(It->GetLightComponent()); break; } }")
s = tp.rep(s, a, b)
s = tp.rep(s, "if (SkyC && DarkKeyBase > 0.f && GXGearCCKitSky < 0.f) { SkyC->SetIntensity(DarkKeyBase); }", "if (KeyC && DarkKeyBase >= 0.f && GXGearCCKitSun < 0.f) { KeyC->SetIntensity(DarkKeyBase); }")
s = tp.rep(s, "// 盤面の空の光を一瞬だけ・色なしで持ち上げる（輪郭が一瞬読める）。チームの色の灯は盤面に足さない",
           "// 盤面の埋めの光（真上から・色なし）を一瞬だけ持ち上げる（輪郭が一瞬読める）。チームの色の灯は盤面に足さない。既定 = 山で 3.5 倍（元が 0.2 lx = 夜の鍵の光 2 lx より下）")
s = tp.rep(s, "DarkFlashK = 1.f + FMath::Clamp(Pv(TEXT(\"DkAmb\"), 0.6f), 0.f, 3.f) * Env * FMath::Clamp(DarkNow, 0.f, 1.f);",
           "DarkFlashK = 1.f + FMath::Clamp(Pv(TEXT(\"DkAmb\"), 2.5f), 0.f, 6.f) * Env * FMath::Clamp(DarkNow, 0.f, 1.f);")
s = tp.rep(s, "if (SkyC && DarkKeyBase > 0.f && GXGearCCKitSky < 0.f) { SkyC->SetIntensity(DarkKeyBase * DarkFlashK); }",
           "if (KeyC && DarkKeyBase >= 0.f && GXGearCCKitSun < 0.f) { KeyC->SetIntensity(DarkKeyBase * DarkFlashK); }")
s = tp.rep(s, "Pv(TEXT(\"DkCloudK\"), 1.3f) * ExpK", "Pv(TEXT(\"DkCloudK\"), 0.9f) * ExpK")
s = tp.rep(s, "読み戻し: 鍵の光 %.3f lx・空の光 %.4f（夜の × %.3f）", "読み戻し: 埋めの光（真上から）%.3f lx・空の光 %.4f（夜の × %.3f）")
tp.save("XGearCCBoardView.cpp", s)

d = tp.load("XGearCCDark.cpp")
d = tp.rep(d, "{ TEXT(\"SkyK\"),   { 0.045f, 0.085f, 0.160f } },   // 空の光（場の埋めの光）",
           "{ TEXT(\"KeyLux\"), { 0.09f,  0.20f,  0.40f  } },   // 真上からの弱い埋めの光 lx（色なし・夜の鍵の光 = 2 lx）= 床と壁の輪郭が読める量" + NL +
           T * 2 + "{ TEXT(\"SkyK\"),   { 0.60f,  1.00f,  1.00f  } },   // 空の光（空の写し = 空を黒くした分だけ自分で暗くなる = ここは掛けない）")
d = tp.rep(d, "{ TEXT(\"GemK\"),   { 0.20f,  0.30f,  0.42f  } },   // 結晶が自分で光る量", "{ TEXT(\"GemK\"),   { 0.07f,  0.12f,  0.20f  } },   // 結晶が自分で光る量（夜の値に掛ける）")
d = tp.rep(d, "{ TEXT(\"LumK\"),   { 0.010f, 0.020f, 0.045f } },   // 大気の空の明るさ", "{ TEXT(\"LumK\"),   { 0.006f, 0.012f, 0.025f } },   // 大気の空の明るさ（見える空と、空の写しの両方）")
tp.save("XGearCCDark.cpp", d)
hh = tp.load("XGearCCDark.h")
hh = tp.rep(hh, "//      画面全体を白く飛ばさない = 光るのは細い稲妻と地平線の帯だけ。盤面の空の光は一瞬だけ・色なしで少し持ち上げる（既定 +60%・元が暗い）。",
            "//      画面全体を白く飛ばさない = 光るのは細い稲妻と地平線の帯だけ。盤面の埋めの光（真上から・色なし・既定 0.2 lx）は一瞬だけ持ち上げる（山で 3.5 倍 = 夜の鍵の光 2 lx より下）。")
hh = tp.rep(hh, "//   値は xgear.LBParam Dk*（暗さ = DkSkyK・DkGemK・DkLampK・DkFogK・DkCSeaK・DkEmisK / 稲光 = DkPeriod・DkBoltK・DkGlowK・DkAmb ほか）で動かせる（同じランの A/B）。",
            "//   値は xgear.LBParam Dk*（暗さ = DkKeyLux〔真上からの埋めの光 lx〕・DkGemK・DkLampK・DkFogK・DkCSeaK・DkEmisK / 稲光 = DkPeriod・DkBoltK・DkGlowK・DkAmb ほか）で動かせる（同じランの A/B）。" + NL +
            "//   🔴 空の光（SkyLight）は空の写し = 空を黒くすると床へ届く光も 0 になる（試し撮り s3_dark0 = 床が真っ黒・3 段の差が出ない）→ 床と壁の輪郭は「真上からの弱い・色なしの埋めの光」で出す（月の円盤は出ない）。")
tp.save("XGearCCDark.h", hh)
tp.commit()
print("s3b_dark ok")
