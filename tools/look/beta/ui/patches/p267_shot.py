# -*- coding: utf-8 -*-
# p267: 撮る口 4（批評の枚 = 見え 3・見え 4・見え 4 + 前の書体〔崩した版 = (b) の陰性対照〕・HUD なし）/ 5（動画の枚 = 見え 3 と 見え 4 だけ）
import os

X = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear"


def edit(p, pairs):
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in pairs:
        assert s.count(a) == 1, (os.path.basename(p), s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))


edit(os.path.join(X, "XGearCCGameMode.cpp"), [
("""/ 3 = 見え 3 と見え 4 の書体の組 1〜3・ぼかし無し（n_ g1_ g2_ g3_ gx_ = §5u）。既定 0"), ECVF_Cheat);""",
 """/ 3 = 見え 3 と見え 4 の書体の組 1〜3・ぼかし無し（n_ g1_ g2_ g3_ gx_ = §5u）/ 4 = 批評の枚（n_ 見え 3・g_ 見え 4・f_ 見え 4 + 前の書体 = 崩した版・c_ HUD なし）/ 5 = 動画の枚（n_ g_ だけ）。既定 0"), ECVF_Cheat);"""),
("""		if (ShotStep > 0 && GXGearCCShotPair == 3)
		{""",
 """		if (ShotStep > 0 && (GXGearCCShotPair == 4 || GXGearCCShotPair == 5))
		{
			// 🔴 β P2（§5u-4）: 批評の枚（4）/ 動画の枚（5）。見え 4 の書体の組とぼかしは撮る前の値のまま（既定 = 推し）
			const bool bCrit = GXGearCCShotPair == 4;
			switch (ShotStep)
			{
			case 1: ShotPrevCv[0] = GetCv(TEXT("xgear.CCHudLook")); ShotPrevCv[1] = GetCv(TEXT("xgear.CCHudFontSet")); ShotPrevCv[2] = GetCv(TEXT("xgear.CCHud"));
			        SetCv(TEXT("xgear.CCHudLook"), 3); break;
			case 2: break;
			case 3: FlowShot(*(FString(TEXT("n_")) + ShotName)); break;
			case 4: SetCv(TEXT("xgear.CCHudLook"), 4); break;
			case 5: case 6: break;
			case 7: FlowShot(*(FString(TEXT("g_")) + ShotName)); if (!bCrit) { ShotStep = 99; } break;
			case 8: SetCv(TEXT("xgear.CCHudFontSet"), 0); break;             // 崩した版 = 見え 4 のまま前の書体（Roboto + Noto Sans JP）
			case 9: case 10: break;
			case 11: FlowShot(*(FString(TEXT("f_")) + ShotName)); break;
			case 12: SetCv(TEXT("xgear.CCHudFontSet"), ShotPrevCv[1]); SetCv(TEXT("xgear.CCHud"), 0); break;
			case 13: case 14: break;
			case 15: FlowShot(*(FString(TEXT("c_")) + ShotName)); break;   // HUD なし
			default: SetCv(TEXT("xgear.CCHudLook"), ShotPrevCv[0]); SetCv(TEXT("xgear.CCHudFontSet"), ShotPrevCv[1]); SetCv(TEXT("xgear.CCHud"), ShotPrevCv[2]); break;
			}
			ShotStep = (ShotStep >= 16 && ShotStep < 99) ? 0 : (ShotStep == 99 ? 16 : ShotStep + 1);
		}
		else if (ShotStep > 0 && GXGearCCShotPair == 3)
		{"""),
])
print("ok")
