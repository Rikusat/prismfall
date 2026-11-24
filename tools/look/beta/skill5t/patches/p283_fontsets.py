# -*- coding: utf-8 -*-
"""p283: docs/78 §5w-1（Ric 2026-11-24「今後も良いフォント〔リファレンス寄せ〕を模索してください」）= 書体の組 4〜6 を足す + 同じ瞬間の並べ（xgear.CCShotPair 6）。
   4 = D Kanit + M PLUS 1p / 5 = E IBM Plex Sans Condensed + IBM Plex Sans JP / 6 = F Titillium Web + M PLUS 1p（Google Fonts の OFL・assets/fonts/cand/<族>/）。
   既定は A（1）のまま。撮る口 6 = 時間を止めて a1_（A）・a4_（D）・a5_（E）・a6_（F）・c_（HUD なし）。もう一度回しても同じ"""
import io, os
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "ue", "cpp_src", "XGear")


def patch(name, pairs):
    p = os.path.join(SRC, name)
    s = io.open(p, encoding="utf-8").read()
    for old, new in pairs:
        if s.count(new) == 1 and s.count(old) == 0:
            continue
        assert s.count(old) == 1, (name, s.count(old), old[:100])
        s = s.replace(old, new)
    io.open(p, "w", encoding="utf-8", newline="").write(s)


patch("XGearCCCfg.cpp", [(
'''	TEXT("CC β P2: 見え 4 の書体の組（1 = A Tomorrow + M PLUS 1p〔既定 = CC の推し〕/ 2 = B Chakra Petch + Zen Kaku Gothic New / 3 = C Barlow Semi Condensed + BIZ UDPGothic / 0 = 前の書体 Roboto + Noto Sans JP）"));
int32 HudFontSet() { return FMath::Clamp(GXGearCCHudFontSet, 0, 3); }
UFont* HudFontOfSet(int32 Set, int32 Face)
{
	Set = FMath::Clamp(Set, 0, 3);''',
'''	TEXT("CC β P2: 見え 4 の書体の組（1 = A Tomorrow + M PLUS 1p〔既定 = CC の推し〕/ 2 = B Chakra Petch + Zen Kaku Gothic New / 3 = C Barlow Semi Condensed + BIZ UDPGothic / 0 = 前の書体 Roboto + Noto Sans JP）"
	     "・🔴 docs/78 §5w-1 の候補 4 = D Kanit + M PLUS 1p / 5 = E IBM Plex Sans Condensed + IBM Plex Sans JP / 6 = F Titillium Web + M PLUS 1p"));
int32 HudFontSet() { return FMath::Clamp(GXGearCCHudFontSet, 0, 6); }
UFont* HudFontOfSet(int32 Set, int32 Face)
{
	Set = FMath::Clamp(Set, 0, 6);'''
), (
'''	static UFont* GSet[4][3] = {};
	static bool bTried[4][3] = {};''',
'''	static UFont* GSet[7][3] = {};
	static bool bTried[7][3] = {};'''
), (
'''	static const TCHAR* Lat[4][3] = { {}, { TEXT("Tomorrow-SemiBoldItalic.ttf"), TEXT("Tomorrow-Light.ttf"), TEXT("Tomorrow-BoldItalic.ttf") },
	                                  { TEXT("ChakraPetch-SemiBoldItalic.ttf"), TEXT("ChakraPetch-Light.ttf"), TEXT("ChakraPetch-BoldItalic.ttf") },
	                                  { TEXT("BarlowSemiCondensed-SemiBoldItalic.ttf"), TEXT("BarlowSemiCondensed-Light.ttf"), TEXT("BarlowSemiCondensed-BoldItalic.ttf") } };
	static const TCHAR* Jp[4][2] = { {}, { TEXT("MPLUS1p-Medium.ttf"), TEXT("MPLUS1p-Light.ttf") }, { TEXT("ZenKakuGothicNew-Medium.ttf"), TEXT("ZenKakuGothicNew-Light.ttf") },
	                                 { TEXT("BIZUDPGothic-Regular.ttf"), TEXT("BIZUDPGothic-Regular.ttf") } };''',
'''	static const TCHAR* Lat[7][3] = { {}, { TEXT("Tomorrow-SemiBoldItalic.ttf"), TEXT("Tomorrow-Light.ttf"), TEXT("Tomorrow-BoldItalic.ttf") },
	                                  { TEXT("ChakraPetch-SemiBoldItalic.ttf"), TEXT("ChakraPetch-Light.ttf"), TEXT("ChakraPetch-BoldItalic.ttf") },
	                                  { TEXT("BarlowSemiCondensed-SemiBoldItalic.ttf"), TEXT("BarlowSemiCondensed-Light.ttf"), TEXT("BarlowSemiCondensed-BoldItalic.ttf") },
	                                  { TEXT("Kanit-SemiBoldItalic.ttf"), TEXT("Kanit-Light.ttf"), TEXT("Kanit-BoldItalic.ttf") },
	                                  { TEXT("IBMPlexSansCondensed-SemiBoldItalic.ttf"), TEXT("IBMPlexSansCondensed-Light.ttf"), TEXT("IBMPlexSansCondensed-BoldItalic.ttf") },
	                                  { TEXT("TitilliumWeb-SemiBoldItalic.ttf"), TEXT("TitilliumWeb-Light.ttf"), TEXT("TitilliumWeb-BoldItalic.ttf") } };
	static const TCHAR* Jp[7][2] = { {}, { TEXT("MPLUS1p-Medium.ttf"), TEXT("MPLUS1p-Light.ttf") }, { TEXT("ZenKakuGothicNew-Medium.ttf"), TEXT("ZenKakuGothicNew-Light.ttf") },
	                                 { TEXT("BIZUDPGothic-Regular.ttf"), TEXT("BIZUDPGothic-Regular.ttf") },
	                                 { TEXT("MPLUS1p-Medium.ttf"), TEXT("MPLUS1p-Light.ttf") }, { TEXT("IBMPlexSansJP-Medium.ttf"), TEXT("IBMPlexSansJP-Light.ttf") },
	                                 { TEXT("MPLUS1p-Medium.ttf"), TEXT("MPLUS1p-Light.ttf") } };'''
)])

patch("XGearCCGameMode.cpp", [(
'''		else if (ShotStep > 0 && GXGearCCShotPair == 3)
		{''',
'''		else if (ShotStep > 0 && GXGearCCShotPair == 6)
		{
			// 🔴 docs/78 §5w-1（Ric 2026-11-24「良いフォント〔リファレンス寄せ〕を模索」）: 時間を止めて、同じ瞬間を 見え 5 の書体の組 A（1）・D（4）・E（5）・F（6）と HUD なしで撮る
			static float GPrevDil6 = 1.f;
			static const int32 SetOf[4] = { 1, 4, 5, 6 };
			const int32 Ph = ShotStep - 1;   // 0 = 控える・止める
			if (Ph == 0)
			{
				ShotPrevCv[1] = GetCv(TEXT("xgear.CCHudFontSet")); ShotPrevCv[2] = GetCv(TEXT("xgear.CCHud"));
				GPrevDil6 = UGameplayStatics::GetGlobalTimeDilation(this); UGameplayStatics::SetGlobalTimeDilation(this, 0.0001f);
				SetCv(TEXT("xgear.CCHudFontSet"), SetOf[0]);
			}
			else if (Ph >= 1 && Ph <= 16)
			{
				const int32 k = (Ph - 1) / 4, j = (Ph - 1) % 4;   // 組ごとに 4 フレーム（替える → 待つ 2 → 撮る）
				if (j == 3) { FlowShot(*FString::Printf(TEXT("a%d_%s"), SetOf[k], *ShotName)); if (k + 1 < 4) { SetCv(TEXT("xgear.CCHudFontSet"), SetOf[k + 1]); } }
			}
			else if (Ph == 17) { SetCv(TEXT("xgear.CCHud"), 0); }
			else if (Ph == 20) { FlowShot(*(FString(TEXT("c_")) + ShotName)); }
			else if (Ph >= 21)
			{
				SetCv(TEXT("xgear.CCHudFontSet"), ShotPrevCv[1]); SetCv(TEXT("xgear.CCHud"), ShotPrevCv[2]);
				UGameplayStatics::SetGlobalTimeDilation(this, FMath::Max(0.0001f, GPrevDil6));
			}
			ShotStep = (Ph >= 21) ? 0 : ShotStep + 1;
		}
		else if (ShotStep > 0 && GXGearCCShotPair == 3)
		{'''
)])
print("p283 ok")
