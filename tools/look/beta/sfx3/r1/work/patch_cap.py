# -*- coding: utf-8 -*-
"""批評 第 1 ラウンド 直し 1（役 B 3）: 自分の側 → 中立 = 「取られた」（大事な音）に戻す。xgear.CCSfxCapNeutral 1 = 今（相手の側 → 中立だけ中立の音）/ 2 = 第 1 ラウンドの割り当て / 0 = 第 2 段。
持ち主が替わるたびに記録の行（xgear.CCSoundLog 1）= 経路が通った 1 行。"""
import sys

ROOT = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear"


def patch(fn, pairs):
    p = ROOT + "\\" + fn
    s = open(p, encoding="utf-8-sig").read()
    bom = open(p, "rb").read(3) == b"\xef\xbb\xbf"
    for a, b in pairs:
        n = s.count(a)
        if n != 1:
            print("MISMATCH", fn, n, repr(a[:90]))
            sys.exit(1)
        s = s.replace(a, b)
    with open(p, "w", encoding="utf-8-sig" if bom else "utf-8", newline="") as f:
        f.write(s)
    print("ok", fn)


patch("XGearCCSound.h", [(
    "\tbool CapNeutralOn();               // xgear.CCSfxCapNeutral（第 3 段の「中立に戻る」の割り当て）",
    "\tbool CapNeutralOn();               // xgear.CCSfxCapNeutral != 0（第 3 段の「中立に戻る」の割り当て）\n"
    "\tint32 CapNeutralMode();           // xgear.CCSfxCapNeutral の値（1 = 相手の側 → 中立だけ中立の音・2 = どちらの側からも〔第 1 ラウンド〕・0 = 第 2 段）",
)])

patch("XGearCCSound.cpp", [
    ("bool XGearCCSound::CapNeutralOn() { return GXGearCCSfxCapNeutral != 0; }",
     "bool XGearCCSound::CapNeutralOn() { return GXGearCCSfxCapNeutral != 0; }\n"
     "int32 XGearCCSound::CapNeutralMode() { return FMath::Clamp(GXGearCCSfxCapNeutral, 0, 2); }"),
    ('TEXT("β 音の第 3 段: 1 = 拠点が中立に戻ったら「中立に戻る」の音（どちらの側から戻っても同じ音・口 3 の時だけ・既定）/ 0 = 前の割り当て（自分の側 → 中立 = 取られたの音・相手の側 → 中立 = 鳴らさない）"));',
     'TEXT("β 音の第 3 段（口 3 の時だけ）: 1 = 相手の側 → 中立で「中立に戻る」の音・自分の側 → 中立は「取られた」（大事な音・既定 = 批評 第 1 ラウンドの直し）/ 2 = どちらの側から戻っても「中立に戻る」（第 1 ラウンドの割り当て = 自分の側 → 中立で大事な音が鳴らなかった）/ 0 = 第 2 段の割り当て（自分の側 → 中立 = 取られた・相手の側 → 中立 = 鳴らさない）"));'),
])

old_core = """		// 🔴 音の第 3 段（docs/78 §5z-5 = 拠点の「中立に戻る」）: 持ち主が −1 になった = どちらの側から戻っても「中立に戻る」の音（自分の側だった 1.0・相手の側だった 0.85）。
		//    口 3 と xgear.CCSfxCapNeutral 1 の時だけ。それ以外 = 前の割り当て（自分の側 → 中立 = 取られた・相手の側 → 中立 = 鳴らさない）
		const bool bNeu3 = XGearCCSound::IsStage3() && XGearCCSound::CapNeutralOn();
		if (SndPrevCore != -2 && GS->CoreOwner != SndPrevCore)
		{
			if (GS->CoreOwner == Mine) { Play(EId::CapTaken); }
			else if (bNeu3 && GS->CoreOwner < 0) { Play(EId::CapNeutral, SndPrevCore == Mine ? 1.f : 0.85f, nullptr, FOld::None()); }
			else if (SndPrevCore == Mine || GS->CoreOwner >= 0) { Play(EId::CapLost); }
		}"""
new_core = """		// 🔴 音の第 3 段（docs/78 §5z-5 = 拠点の「中立に戻る」）+ 批評 第 1 ラウンドの直し（役 B 3 = 自分の側 → 中立で「取られた」が鳴らず、
		//    中立の音〔いつもの音の最大 + 1.8 LU〕だけだった = 大事な音の窓が消えていた）。口 3 の時だけ（口 2 以下 = 前の割り当て）:
		//    xgear.CCSfxCapNeutral 1（既定）= 相手の側 → 中立だけ「中立に戻る」（コア 0.85・サブ 0.7）・自分の側 → 中立 = 「取られた」
		//    2 = 第 1 ラウンドの割り当て（どちらの側から戻っても中立の音・自分の側だった 1.0 / 0.85）/ 0 = 第 2 段（相手の側 → 中立 = 鳴らさない）
		const int32 NeuMode = XGearCCSound::IsStage3() ? XGearCCSound::CapNeutralMode() : 0;
		auto CapLog = [&](const TCHAR* Which, int32 From, int32 To, const TCHAR* Snd)
		{
			if (XGearCCSound::LogOn()) { UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-CAP] %s 持ち主 %d → %d（自分 %d・口 xgear.CCSfxCapNeutral %d）= %s"), Which, From, To, Mine, NeuMode, Snd); }
		};
		if (SndPrevCore != -2 && GS->CoreOwner != SndPrevCore)
		{
			const bool bNeu = GS->CoreOwner < 0 && (NeuMode == 2 || (NeuMode == 1 && SndPrevCore != Mine));
			if (GS->CoreOwner == Mine) { Play(EId::CapTaken); CapLog(TEXT("コア"), SndPrevCore, GS->CoreOwner, TEXT("cap_taken")); }
			else if (bNeu) { Play(EId::CapNeutral, (NeuMode == 2 && SndPrevCore == Mine) ? 1.f : 0.85f, nullptr, FOld::None()); CapLog(TEXT("コア"), SndPrevCore, GS->CoreOwner, TEXT("cap_neutral")); }
			else if (SndPrevCore == Mine || GS->CoreOwner >= 0) { Play(EId::CapLost); CapLog(TEXT("コア"), SndPrevCore, GS->CoreOwner, TEXT("cap_lost")); }
			else { CapLog(TEXT("コア"), SndPrevCore, GS->CoreOwner, TEXT("鳴らさない")); }
		}"""
old_sub = """				if (SubNow[k] == Mine) { Play(EId::CapTaken, 0.7f); }
				else if (bNeu3 && SubNow[k] < 0) { Play(EId::CapNeutral, SndPrevSub[k] == Mine ? 0.85f : 0.7f, nullptr, FOld::None()); }
				else if (SndPrevSub[k] == Mine || SubNow[k] >= 0) { Play(EId::CapLost, 0.85f); }   // 大事な音 = サブ拠点でも撃ち合いの束に負けない（敵対役の指摘 = 0.7 で −3.1 dB）"""
new_sub = """				const TCHAR* SubName = k == 0 ? TEXT("サブ 0") : TEXT("サブ 1");
				const bool bNeuS = SubNow[k] < 0 && (NeuMode == 2 || (NeuMode == 1 && SndPrevSub[k] != Mine));
				if (SubNow[k] == Mine) { Play(EId::CapTaken, 0.7f); CapLog(SubName, SndPrevSub[k], SubNow[k], TEXT("cap_taken")); }
				else if (bNeuS) { Play(EId::CapNeutral, (NeuMode == 2 && SndPrevSub[k] == Mine) ? 0.85f : 0.7f, nullptr, FOld::None()); CapLog(SubName, SndPrevSub[k], SubNow[k], TEXT("cap_neutral")); }
				else if (SndPrevSub[k] == Mine || SubNow[k] >= 0) { Play(EId::CapLost, 0.85f); CapLog(SubName, SndPrevSub[k], SubNow[k], TEXT("cap_lost")); }   // 大事な音 = サブ拠点でも撃ち合いの束に負けない（敵対役の指摘 = 0.7 で −3.1 dB）
				else { CapLog(SubName, SndPrevSub[k], SubNow[k], TEXT("鳴らさない")); }"""
patch("XGearCCHUD.cpp", [(old_core, new_core), (old_sub, new_sub)])
