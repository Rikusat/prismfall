# -*- coding: utf-8 -*-
# tune3 追記 1（Ric 2026-12-09 05:35〜05:41・docs/78 §5z-21）: 環境音の一新を今の音のコードへつなぐ。
#   新しい部品 = XGearCCSoundAmb.cpp / .h（前から置いてある）。ここは: 受け口の欄 2 つ・前の環境音を鳴らさない枝・毎フレームの呼び出し・コアの中で外の一発を削る・数の行
import tp

n = "XGearCCSound.h"
s = tp.load(n)
s = tp.ins_after(s, "bool bPreloadDone = false;", [
    "UPROPERTY() TArray<TObjectPtr<USoundWave>> AmbWaves;           // 🔴 環境音の一新（docs/78 §5z-21）: 7 本（土台 2・コアの中 2・場所の音 3）・無い = nullptr",
    "UPROPERTY() TArray<TObjectPtr<UAudioComponent>> AmbComps;      // 部品（土台 4 + 場所 7 = 縁 3・橋 2・結晶 2）",
])
tp.save(n, s)

n = "XGearCCSound.cpp"
s = tp.load(n)
s = tp.ins_after(s, '#include "XGearCCTuning.h"', ['#include "XGearCCSoundAmb.h"   // 🔴 環境音の一新（docs/78 §5z-21）'])
# 前の環境音（4 つの空・雲海の風）= 新しい環境音の間は鳴らさない（資産は残す・xgear.CCSfxAmbV2 0 で戻る）
s = tp.rep(s, "\t\tGLoopWant[int32(EId::AmbNight)] = Wt[3];\n",
           "\t\tGLoopWant[int32(EId::AmbNight)] = Wt[3];\n"
           "\t\tif (XGearCCSoundAmb::On()) { for (const EId Old : { EId::AmbWind, EId::AmbMorning, EId::AmbDay, EId::AmbSunset, EId::AmbNight }) { GLoopWant[int32(Old)] = 0.f; } }   // 🔴 環境音の一新: 前の環境音（鳥・虫・蛙・水を含む）は鳴らさない\n")
s = tp.rep(s, "\tif (IsStage3() && GXGearCCSfxAmb != 0 && GXGearCCSfxCrystal != 0 && bWorld && (!GS || GS->Phase != EXGearCCPhase::Ended))\n",
           "\t// 🔴 環境音の一新（docs/78 §5z-21）: 土台・コアの中・場所の音。前の環境の口 xgear.CCSfxAmb 0 = どちらも鳴らさない\n"
           "\tXGearCCSoundAmb::Tick(W, S, Me, Dt, bWorld && IsNew() && GXGearCCSfxAmb != 0 && GXGearCCSoundAB == 0 && (!GS || GS->Phase != EXGearCCPhase::Ended), SkyT(W), XGearCCCfg::Volume(0) * FMath::Max(0.f, GXGearCCSfxGain));\n"
           "\tif (IsStage3() && GXGearCCSfxAmb != 0 && GXGearCCSfxCrystal != 0 && !XGearCCSoundAmb::On() && bWorld && (!GS || GS->Phase != EXGearCCPhase::Ended))\n")
# コアの中に居る間、コアの外から届く位置のある一発の音は高い音を削る（撃たれた音・当てた確定音は削らない）
s = tp.rep(s, "\t\t\t// 握りを持つ音（放電の尾・被弾）は前と同じ扱い（撃ち直しで消す・後から来た大事な音に譲る）\n",
           "\t\t\tif (AC && SpMode == 1 && i != int32(XGearCCSound::EId::HitTaken) && i != int32(XGearCCSound::EId::HitDealt))\n"
           "\t\t\t{\n"
           "\t\t\t\tconst float Mh = XGearCCSoundAmb::MuffleHz(Sp);   // 🔴 環境音の一新: コアの中 = 外の音をこもらせる（0 = 削らない）\n"
           "\t\t\t\tif (Mh > 0.f) { AC->SetLowPassFilterEnabled(true); AC->SetLowPassFilterFrequency(Mh); }\n"
           "\t\t\t}\n"
           "\t\t\t// 握りを持つ音（放電の尾・被弾）は前と同じ扱い（撃ち直しで消す・後から来た大事な音に譲る）\n")
s = tp.rep(s, "void XGearCCSound::LogCounts(const TCHAR* Why)\n{\n", "void XGearCCSound::LogCounts(const TCHAR* Why)\n{\n\tXGearCCSoundAmb::LogState(Why);\n")
tp.save(n, s)
tp.commit()
print("p_amb OK")
