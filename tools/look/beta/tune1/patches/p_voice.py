# -*- coding: utf-8 -*-
# 撃破のボイスアナウンス（Ric 2026-12-08 の追記・docs/78 §5z-18）
#   音 = /Game/XGear/Audio/Voice/XGEAR_kill_FrameDown_v2_{TB,TC,TA}_R1（content 31・原本 assets/audio/cc/voice/）
#   鳴らし方 = 撃破した本人にだけ（HUD の自機・手元で操る機体）・2D・サーバーで確定した撃破（今の撃破の音と同じ引き金 = 撃破の知らせ / 配られた撃破の数）・
#             同時に 1 つ・始まりから次まで 0.8 秒あける・音量 = 設定の「全体 × 知らせ」× xgear.CCVoiceVol・前へ戻す口 xgear.CCVoiceKill 0
#   切り替え = 空の流れの時刻（8:00 の試合の秒）: 〜3:00 = TB（朝と昼）/ 3:00〜5:00 = TC（夕焼け）/ 5:00〜 = TA（夜）。空の流れを切った時 = 試合の経過時間で同じ区切り。
#   無い音 = 在る音で代わりに（近い順）・全部無い = 何も鳴らさない（落ちない）
#   重ね = 声が鳴る時だけ、今の撃破の音を xgear.CCVoiceKillDuck 倍（既定 0.71 = −3 dB）
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *

s = load("XGearCCSound.h")
s = ins_after(s, "bool TuneSfx();", [
    "bool KillVoice(UWorld* W);        // 🔴 docs/78 §5z-18: 撃破のボイスアナウンスを鳴らす（撃破した本人の手元だけ・2D・同時に 1 つ・0.8 秒あける）。鳴らした = true",
    "float KillVoiceDuck();            // 声が鳴る時の、今の撃破の音の倍率（xgear.CCVoiceKillDuck・声が切・資産なしの時は 1）",
])
s = ins_after(s, "int32 NumLoaded3 = 0, NumMissing3 = 0, NumVar3 = 0, NumVarWant3 = 0;", [
    "UPROPERTY() TArray<TObjectPtr<USoundWave>> VoiceKill;          // 🔴 docs/78 §5z-18: 撃破のボイス 3 本（0 = 朝と昼 / 1 = 夕焼け / 2 = 夜・無い = nullptr）",
    "UPROPERTY() TObjectPtr<UAudioComponent> VoiceComp;             // 鳴っている声（同時に 1 つ）",
    "bool bLoadedVoice = false;",
])
save("XGearCCSound.h", s)

s = load("XGearCCSound.cpp")
s = ins_before(s, "void XGearCCSound::LogCounts(const TCHAR* Why)", [
    "// ════ 🔴 docs/78 §5z-18（Ric 2026-12-08）: 撃破のボイスアナウンス ════",
    "static int32 GXGearCCVoiceKill = 1;",
    "static FAutoConsoleVariableRef CVarXGearCCVoiceKill(TEXT(\"xgear.CCVoiceKill\"), GXGearCCVoiceKill, TEXT(\"CC docs/78 §5z-18: 1 = 撃破のボイスアナウンスを鳴らす（既定・撃破した本人にだけ・2D）/ 0 = 鳴らさない = 前\"));",
    "static float GXGearCCVoiceVol = 1.f;",
    "static FAutoConsoleVariableRef CVarXGearCCVoiceVol(TEXT(\"xgear.CCVoiceVol\"), GXGearCCVoiceVol, TEXT(\"CC docs/78 §5z-18: ボイスの音量の倍率（設定の 全体 × 知らせ に掛ける・既定 1.0）\"));",
    "static float GXGearCCVoiceGapSec = 0.8f;",
    "static FAutoConsoleVariableRef CVarXGearCCVoiceGapSec(TEXT(\"xgear.CCVoiceGapSec\"), GXGearCCVoiceGapSec, TEXT(\"CC docs/78 §5z-18: ボイスの始まりから次の始まりまであける秒（既定 0.8）\"));",
    "static float GXGearCCVoiceKillDuck = 0.71f;",
    "static FAutoConsoleVariableRef CVarXGearCCVoiceKillDuck(TEXT(\"xgear.CCVoiceKillDuck\"), GXGearCCVoiceKillDuck, TEXT(\"CC docs/78 §5z-18: ボイスが鳴る時の、今の撃破の音の倍率（既定 0.71 = −3 dB・1 = 下げない）\"));",
    "static int32 GXGearCCVoiceSlot = -1;",
    "static FAutoConsoleVariableRef CVarXGearCCVoiceSlot(TEXT(\"xgear.CCVoiceSlot\"), GXGearCCVoiceSlot, TEXT(\"CC docs/78 §5z-18 の試し: −1 = 空の流れの時刻で選ぶ（既定）/ 0・1・2 = 朝と昼・夕焼け・夜に固定\"));",
    "static int32 GXGearCCVoiceMiss = 0;",
    "static FAutoConsoleVariableRef CVarXGearCCVoiceMiss(TEXT(\"xgear.CCVoiceMiss\"), GXGearCCVoiceMiss, TEXT(\"CC docs/78 §5z-18 の陰性対照: ビット（1 = 朝と昼・2 = 夕焼け・4 = 夜）の声を「無い」として扱う = 代わりの音・全部無い時の確かめ。既定 0\"));",
    "namespace",
    "{",
    "\tconst TCHAR* GVoiceName[3] = { TEXT(\"XGEAR_kill_FrameDown_v2_TB_R1\"), TEXT(\"XGEAR_kill_FrameDown_v2_TC_R1\"), TEXT(\"XGEAR_kill_FrameDown_v2_TA_R1\") };",
    "\tconst TCHAR* GVoiceWhen[3] = { TEXT(\"朝と昼\"), TEXT(\"夕焼け\"), TEXT(\"夜\") };",
    "\tdouble GVoiceLastT = -100.0;",
    "\tint32 GVoicePlayed[3] = { 0, 0, 0 }, GVoiceWant[3] = { 0, 0, 0 }, GVoiceSub = 0, GVoiceBusy = 0, GVoiceGapSkip = 0, GVoiceNone = 0, GVoiceOff = 0, GVoiceMute = 0;",
    "\tvoid LoadVoice(UXGearCCSfxSynth* S)",
    "\t{",
    "\t\tif (S->bLoadedVoice) { return; }",
    "\t\tS->bLoadedVoice = true;",
    "\t\tS->VoiceKill.SetNum(3);",
    "\t\tFString Got;",
    "\t\tint32 N = 0;",
    "\t\tfor (int32 i = 0; i < 3; ++i)",
    "\t\t{",
    "\t\t\tconst FString Pkg = FString::Printf(TEXT(\"/Game/XGear/Audio/Voice/%s\"), GVoiceName[i]);",
    "\t\t\tUSoundWave* Wv = FPackageName::DoesPackageExist(Pkg) ? LoadObject<USoundWave>(nullptr, *FString::Printf(TEXT(\"%s.%s\"), *Pkg, GVoiceName[i])) : nullptr;",
    "\t\t\tS->VoiceKill[i] = Wv;",
    "\t\t\tif (Wv) { Wv->SoundClassObject = S->ClassImp.Get(); ++N; }",
    "\t\t\tGot += FString::Printf(TEXT(\" %s = %s\"), GVoiceWhen[i], Wv ? TEXT(\"在る\") : TEXT(\"無い\"));",
    "\t\t}",
    "\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-VOICE] 撃破のボイスの資産を読んだ: %d / 3（%s ）%s\"), N, *Got, N == 0 ? TEXT(\" 🔴 全部無い = 鳴らさない（content 31・原本 assets/audio/cc/voice/）\") : (N < 3 ? TEXT(\" ⚠ 無い音は在る音で代わりに鳴らす\") : TEXT(\"\")));",
    "\t}",
    "\tint32 VoiceWantSlot(UWorld* W)",
    "\t{",
    "\t\tif (GXGearCCVoiceSlot >= 0) { return FMath::Clamp(GXGearCCVoiceSlot, 0, 2); }",
    "\t\t// 空の流れの時刻（8:00 の試合の秒・固定の口 xgear.CCSkyT も同じ読み）。空の流れを切った時・時刻が読めない時 = 試合の経過時間で同じ区切り",
    "\t\tfloat T = 0.f;",
    "\t\tif (XGearCCSkyFlow::On()) { T = SkyT(W); }",
    "\t\telse if (const AXGearCCGameState* GS = AXGearCCGameState::Get(W)) { T = (GS->MatchStartTime >= 0.f) ? GS->Elapsed() * 300.f / FMath::Max(1.f, GS->EndgameAtSec) : 0.f; }",
    "\t\treturn (T >= XGearCCSkyFlow::NightT) ? 2 : ((T >= XGearCCSkyFlow::SunsetT) ? 1 : 0);",
    "\t}",
    "\tUSoundWave* VoicePick(UXGearCCSfxSynth* S, int32 Want, int32& OutSlot)",
    "\t{",
    "\t\tauto Has = [&](int32 i) -> USoundWave* { return (i >= 0 && i < 3 && S->VoiceKill.IsValidIndex(i) && (GXGearCCVoiceMiss & (1 << i)) == 0) ? S->VoiceKill[i].Get() : nullptr; };",
    "\t\tconst int32 Order[3][3] = { { 0, 1, 2 }, { 1, 0, 2 }, { 2, 1, 0 } };   // 無い音 = 近い時間帯の音で代わりに",
    "\t\tfor (int32 k = 0; k < 3; ++k) { if (USoundWave* Wv = Has(Order[Want][k])) { OutSlot = Order[Want][k]; return Wv; } }",
    "\t\tOutSlot = -1;",
    "\t\treturn nullptr;",
    "\t}",
    "}",
    "float XGearCCSound::KillVoiceDuck()",
    "{",
    "\tUXGearCCSfxSynth* S = GSink.Get();",
    "\tif (GXGearCCVoiceKill == 0 || !S || !IsNew() || GXGearCCSoundAB != 0) { return 1.f; }",
    "\tLoadVoice(S);",
    "\tint32 Sl = -1;",
    "\tif (!VoicePick(S, 0, Sl)) { return 1.f; }",
    "\tconst double Now = FPlatformTime::Seconds();",
    "\tif ((S->VoiceComp && S->VoiceComp->IsPlaying()) || Now - GVoiceLastT < double(GXGearCCVoiceGapSec)) { return 1.f; }   // この撃破では声が鳴らない = 撃破の音はそのまま",
    "\treturn FMath::Clamp(GXGearCCVoiceKillDuck, 0.f, 1.f);",
    "}",
    "bool XGearCCSound::KillVoice(UWorld* W)",
    "{",
    "\tInitOnce();",
    "\tUXGearCCSfxSynth* S = GSink.Get();",
    "\tif (!S || !W || IsServer(W)) { return false; }   // 描かないサーバーでは鳴らさない",
    "\tif (GXGearCCVoiceKill == 0 || !IsNew()) { ++GVoiceOff; return false; }",
    "\tif (GXGearCCSoundAB != 0) { return false; }",
    "\tLoadVoice(S);",
    "\tconst int32 Want = VoiceWantSlot(W);",
    "\t++GVoiceWant[Want];",
    "\tconst double Now = FPlatformTime::Seconds();",
    "\tif (S->VoiceComp && S->VoiceComp->IsPlaying()) { ++GVoiceBusy; return false; }           // 同時に 1 つ",
    "\tif (Now - GVoiceLastT < double(GXGearCCVoiceGapSec)) { ++GVoiceGapSkip; return false; }   // 次まで 0.8 秒あける（連続の撃破で重ねない）",
    "\tint32 Slot = -1;",
    "\tUSoundWave* Wv = VoicePick(S, Want, Slot);",
    "\tif (!Wv) { ++GVoiceNone; return false; }   // 全部無い = 何も鳴らさない",
    "\tconst float Vol = XGearCCCfg::Volume(1) * FMath::Max(0.f, GXGearCCVoiceVol) * FMath::Max(0.f, GXGearCCSfxGain);",
    "\tif (Vol <= 0.0005f) { ++GVoiceMute; return false; }",
    "\tS->VoiceComp = UGameplayStatics::SpawnSound2D(W, Wv, Vol, 1.f, 0.f, nullptr, false, true);   // 2D（位置で鳴らさない）",
    "\tGVoiceLastT = Now;",
    "\t++GVoicePlayed[Slot];",
    "\tif (Slot != Want) { ++GVoiceSub; }",
    "\treturn true;",
    "}",
    "",
])
OLD = '''void XGearCCSound::LogCounts(const TCHAR* Why)
{
'''
NEW = '''void XGearCCSound::LogCounts(const TCHAR* Why)
{
	{
		const UXGearCCSfxSynth* Sv = GSink.Get();
		auto HasV = [&](int32 i) { return (Sv && Sv->VoiceKill.IsValidIndex(i) && Sv->VoiceKill[i]) ? 1 : 0; };
		UE_LOG(LogTemp, Warning, TEXT("[CC-VOICE] %s: 撃破のボイス（口 xgear.CCVoiceKill %d・音量 × %.2f・間 %.2f 秒・撃破の音の倍率 %.2f）｜ 資産 朝と昼 %d・夕焼け %d・夜 %d ｜ 鳴らした 朝と昼 %d・夕焼け %d・夜 %d（時間帯ごとの撃破 %d・%d・%d・代わりの音で %d）｜ 見送った = 鳴っている途中 %d・間が足りない %d・音が無い %d・口で切った %d・音量 0 %d"),
		       Why, GXGearCCVoiceKill, GXGearCCVoiceVol, GXGearCCVoiceGapSec, GXGearCCVoiceKillDuck, HasV(0), HasV(1), HasV(2), GVoicePlayed[0], GVoicePlayed[1], GVoicePlayed[2], GVoiceWant[0], GVoiceWant[1], GVoiceWant[2], GVoiceSub,
		       GVoiceBusy, GVoiceGapSkip, GVoiceNone, GVoiceOff, GVoiceMute);
	}
'''
s = rep(s, OLD, NEW)
save("XGearCCSound.cpp", s)

s = load("XGearCCHUD.cpp")
s = ins_before(s, "if (XGearCCFeel::Bits(GetWorld()) != 0 && XGearCCFeel::KillSndAtNotice())", [
    "// 🔴 docs/78 §5z-18: 撃破の音 + 撃破のボイス（撃破した本人 = 手元で操る自機の時だけ・声が鳴る時は撃破の音を少し下げる）",
    "auto KillSnd = [&]()",
    "{",
    "\tconst bool bMine = Me->IsLocallyControlled() || Me == GetOwningPawn();",
    "\tPlay(EId::Kill, bMine ? XGearCCSound::KillVoiceDuck() : 1.f);",
    "\tif (bMine) { XGearCCSound::KillVoice(GetWorld()); }",
    "};",
])
n = s.count("Play(EId::Kill);")
assert n == 4, n
s = s.replace("Play(EId::Kill);", "KillSnd();")
save("XGearCCHUD.cpp", s)
commit()
