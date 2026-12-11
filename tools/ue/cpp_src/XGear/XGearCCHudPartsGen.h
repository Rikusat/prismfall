// 🔴 生成物（tools/ui/xgear_ui_prep.py・手で直さない）= ガラスの板（docs/94 §2.8 の追記 2）の数。変わったらビルドし直す
#pragma once

namespace XGearCCHudPartsGen
{
	// U72（glass・元の芯 1512 × 278・原本 645854b7ece44e22）
	inline constexpr float U72_Aspect = 5.4388f;   // 芯の幅 ÷ 高さ（元の絵）
	inline constexpr float U72_TexW = 1024.f, U72_TexH = 190.f;
	inline constexpr float U72_Box[4] = { 0.000977f, 0.005263f, 0.999023f, 0.994737f };   // 芯の箱（テクスチャの UV）
	inline constexpr float U72_BlurA[4] = { 0.2150f, 0.3800f, 0.7850f, 0.7400f };   // 芯の箱の比（x0, y0, x1, y1）
	inline constexpr float U72_Text[4] = { 0.2150f, 0.3600f, 0.7850f, 0.7600f };   // 芯の箱の比（x0, y0, x1, y1）
	// U73（glass・元の芯 1263 × 158・原本 ef03295be369e0d2）
	inline constexpr float U73_Aspect = 7.9937f;   // 芯の幅 ÷ 高さ（元の絵）
	inline constexpr float U73_TexW = 1024.f, U73_TexH = 130.f;
	inline constexpr float U73_Box[4] = { 0.000977f, 0.007692f, 0.999023f, 0.992308f };   // 芯の箱（テクスチャの UV）
	inline constexpr float U73_BlurA[4] = { 0.1400f, 0.1200f, 0.8600f, 0.8800f };   // 芯の箱の比（x0, y0, x1, y1）
	inline constexpr float U73_Text[4] = { 0.1400f, 0.1000f, 0.8600f, 0.9000f };   // 芯の箱の比（x0, y0, x1, y1）
	// U81（glass・元の芯 1474 × 110・原本 10653ea5908c04b0）
	inline constexpr float U81_Aspect = 13.4000f;   // 芯の幅 ÷ 高さ（元の絵）
	inline constexpr float U81_TexW = 1024.f, U81_TexH = 78.f;
	inline constexpr float U81_Box[4] = { 0.000977f, 0.012821f, 0.999023f, 0.987179f };   // 芯の箱（テクスチャの UV）
	inline constexpr float U81_BlurA[4] = { 0.0800f, 0.1000f, 0.9200f, 0.7600f };   // 芯の箱の比（x0, y0, x1, y1）
	inline constexpr float U81_BlurB[4] = { 0.2350f, 0.7600f, 0.7650f, 0.9200f };   // 芯の箱の比（x0, y0, x1, y1）
	inline constexpr float U81_Clock[4] = { 0.4100f, 0.0000f, 0.5900f, 1.0000f };   // 芯の箱の比（x0, y0, x1, y1）
	inline constexpr float U81_OuterH = 0.8000f;
	// U83（glass5・元の芯 1410 × 194・原本 e6e5bdfd6bb9137b）
	inline constexpr float U83_Aspect = 7.2680f;   // 芯の幅 ÷ 高さ（元の絵）
	inline constexpr float U83_TexW = 227.f, U83_TexH = 64.f;
	inline constexpr float U83_CapL = 82.f, U83_CapR = 37.f, U83_SpotL = 36.f, U83_SpotR = 36.f;   // 半分のテクスチャの画素（端は透明の 1 画素を含む）
	inline constexpr float U83_BlurIn = 0.0750f;
	inline constexpr float U83_BlurY0 = 0.0800f;
	inline constexpr float U83_BlurY1 = 0.9200f;
	// U84（glass5・元の芯 1410 × 192・原本 15cceaccc0ddf331）
	inline constexpr float U84_Aspect = 7.3438f;   // 芯の幅 ÷ 高さ（元の絵）
	inline constexpr float U84_TexW = 200.f, U84_TexH = 56.f;
	inline constexpr float U84_CapL = 81.f, U84_CapR = 41.f, U84_SpotL = 40.f, U84_SpotR = 40.f;   // 半分のテクスチャの画素（端は透明の 1 画素を含む）
	inline constexpr float U84_BlurIn = 0.0750f;
	inline constexpr float U84_BlurY0 = 0.0800f;
	inline constexpr float U84_BlurY1 = 0.9200f;
	inline constexpr float U84_GrooveIn = 0.0950f;
	inline constexpr float U84_GrooveY0 = 0.4000f;
	inline constexpr float U84_GrooveY1 = 0.6320f;
	// U85（glass5・元の芯 1416 × 146・原本 1b368c3e57655e14）
	inline constexpr float U85_Aspect = 9.6986f;   // 芯の幅 ÷ 高さ（元の絵）
	inline constexpr float U85_TexW = 341.f, U85_TexH = 72.f;
	inline constexpr float U85_CapL = 110.f, U85_CapR = 42.f, U85_SpotL = 41.f, U85_SpotR = 41.f;   // 半分のテクスチャの画素（端は透明の 1 画素を含む）
	inline constexpr float U85_BlurIn = 0.0500f;
	inline constexpr float U85_BlurY0 = 0.0800f;
	inline constexpr float U85_BlurY1 = 0.9200f;
	inline constexpr float U85_TextIn = 0.0500f;
	inline constexpr float U85_TextX0 = 0.1480f;
	inline constexpr float U85_WinX0 = 0.0470f;
	inline constexpr float U85_WinX1 = 0.1220f;
	inline constexpr float U85_WinY0 = 0.1700f;
	inline constexpr float U85_WinY1 = 0.8200f;
	// U86（glass・元の芯 1415 × 465・原本 a75f6ac09a23f4cc）
	inline constexpr float U86_Aspect = 3.0430f;   // 芯の幅 ÷ 高さ（元の絵）
	inline constexpr float U86_TexW = 768.f, U86_TexH = 254.f;
	inline constexpr float U86_Box[4] = { 0.001302f, 0.003937f, 0.998698f, 0.996063f };   // 芯の箱（テクスチャの UV）
	inline constexpr float U86_BlurA[4] = { 0.0350f, 0.3000f, 0.9000f, 0.9400f };   // 芯の箱の比（x0, y0, x1, y1）
	inline constexpr float U86_BlurB[4] = { 0.0850f, 0.0300f, 0.3600f, 0.3000f };   // 芯の箱の比（x0, y0, x1, y1）
	inline constexpr float U86_Body[4] = { 0.2700f, 0.2400f, 0.9000f, 0.9500f };   // 芯の箱の比（x0, y0, x1, y1）
	inline constexpr float U86_Tab[4] = { 0.0800f, 0.0350f, 0.3600f, 0.1900f };   // 芯の箱の比（x0, y0, x1, y1）
	inline constexpr float U86_Win[4] = { 0.0460f, 0.3550f, 0.2430f, 0.8600f };   // 芯の箱の比（x0, y0, x1, y1）
	// U87（glass・元の芯 1064 × 1018・原本 174bf5d9a61931a7）
	inline constexpr float U87_Aspect = 1.0452f;   // 芯の幅 ÷ 高さ（元の絵）
	inline constexpr float U87_TexW = 512.f, U87_TexH = 512.f;
	inline constexpr float U87_Box[4] = { 0.001953f, 0.001953f, 0.998047f, 0.998047f };   // 芯の箱（テクスチャの UV）
	inline constexpr float U87_BlurA[4] = { 0.1400f, 0.1400f, 0.8600f, 0.8600f };   // 芯の箱の比（x0, y0, x1, y1）
	inline constexpr float U87_ChamX = 0.2530f;
	inline constexpr float U87_ChamY = 0.2640f;
	inline constexpr float U87_Inner = 0.0480f;
	// U88（glass・元の芯 459 × 417・原本 b48d8c2fa70f5ecb）
	inline constexpr float U88_Aspect = 1.1007f;   // 芯の幅 ÷ 高さ（元の絵）
	inline constexpr float U88_TexW = 64.f, U88_TexH = 64.f;
	inline constexpr float U88_Box[4] = { 0.015625f, 0.062500f, 0.984375f, 0.937500f };   // 芯の箱（テクスチャの UV）
	// U89（glass・元の芯 990 × 988・原本 54cf339f49f8f89c）
	inline constexpr float U89_Aspect = 1.0020f;   // 芯の幅 ÷ 高さ（元の絵）
	inline constexpr float U89_TexW = 256.f, U89_TexH = 256.f;
	inline constexpr float U89_Box[4] = { 0.003906f, 0.003906f, 0.996094f, 0.992188f };   // 芯の箱（テクスチャの UV）
	inline constexpr float U89_DiscR = 0.7600f;
	inline constexpr float U89_RingIn = 0.7500f;
	inline constexpr float U89_RingOut = 0.9700f;
	// 試合中の HUD の部品（hud_match・[色 0 = blue / 1 = red][役 0〜4 = assault・defender・support・operator・jammer]）= 絵の箱 x0, y0, x1, y1（テクスチャの画素）
	inline constexpr int HudMatch_N = 22;
	inline constexpr float HX_Box[2][5][4] = { { { 18.f, 24.f, 237.f, 215.f }, { 26.f, 30.f, 231.f, 216.f }, { 38.f, 42.f, 217.f, 205.f }, { 38.f, 24.f, 217.f, 220.f }, { 21.f, 26.f, 233.f, 215.f } }, { { 20.f, 24.f, 237.f, 217.f }, { 32.f, 36.f, 225.f, 209.f }, { 42.f, 44.f, 214.f, 199.f }, { 41.f, 25.f, 215.f, 216.f }, { 23.f, 26.f, 233.f, 218.f } } };
	inline constexpr float HM_Box[2][5][4] = { { { 28.f, 49.f, 229.f, 207.f }, { 26.f, 49.f, 230.f, 207.f }, { 28.f, 50.f, 229.f, 207.f }, { 26.f, 49.f, 231.f, 207.f }, { 24.f, 49.f, 232.f, 207.f } }, { { 28.f, 49.f, 229.f, 207.f }, { 26.f, 49.f, 230.f, 207.f }, { 28.f, 50.f, 229.f, 207.f }, { 26.f, 49.f, 231.f, 207.f }, { 24.f, 49.f, 232.f, 207.f } } };
	inline constexpr float HB_Box[2][4] = { { 4.f, 10.f, 253.f, 55.f }, { 4.f, 10.f, 253.f, 55.f } };   // 体力の棒の絵の箱（256 × 64 の中）
	inline constexpr float HB_Core[2][4] = { { 10.f, 20.f, 246.f, 44.f }, { 10.f, 20.f, 246.f, 44.f } };   // 棒の芯（不透明の所）= 塗りの割合を切る箱
	// 🔴 tune6 段 4a: 照準と印 v5（hud_match_v5）= ひし形の印と体力の棒の箱（並びは上と同じ）。照準は 256 四方の真ん中が狙う点 = 箱は使わない
	inline constexpr int Hud5_N = 22;
	inline constexpr float H5M_Box[2][5][4] = { { { 28.f, 49.f, 229.f, 207.f }, { 26.f, 49.f, 230.f, 207.f }, { 28.f, 50.f, 229.f, 207.f }, { 26.f, 49.f, 231.f, 207.f }, { 24.f, 49.f, 232.f, 207.f } }, { { 28.f, 49.f, 229.f, 207.f }, { 26.f, 49.f, 230.f, 207.f }, { 28.f, 50.f, 229.f, 207.f }, { 26.f, 49.f, 231.f, 207.f }, { 24.f, 49.f, 232.f, 207.f } } };
	inline constexpr float H5M_Fit[2][5][3] = { { { 128.2f, 96.8f, 98.0f }, { 127.2f, 96.8f, 99.0f }, { 127.8f, 97.2f, 98.0f }, { 128.5f, 96.5f, 99.0f }, { 127.8f, 96.8f, 100.5f } }, { { 128.2f, 96.8f, 98.0f }, { 127.2f, 96.8f, 99.0f }, { 127.8f, 97.2f, 98.0f }, { 128.5f, 96.5f, 99.0f }, { 127.8f, 96.8f, 100.5f } } };   // 🔴 tune7: ひし形の受けに当てはめる中心 x, y と半径（絵の画素・|dx| + |dy|）
	inline constexpr float H5B_Box[2][4] = { { 4.f, 10.f, 253.f, 55.f }, { 4.f, 10.f, 253.f, 55.f } };
	inline constexpr float H5B_Core[2][4] = { { 10.f, 20.f, 246.f, 44.f }, { 10.f, 20.f, 246.f, 44.f } };
	// 🔴 tune6 段 4b: HUD の全刷新の部品（hud3）の数・制圧の棒の溝（見本の中身を抜いた所・テクスチャの比 x0, y0, x1, y1）
	inline constexpr int Hud3_N = 57;
	inline constexpr float H3_CapGroove[4] = { 0.0562f, 0.3452f, 0.9455f, 0.6667f };
	// 🔴 tune7: ひし形の受け（絵の画素 = 中心 x, y・外側の半径）= 絵から測った数。PP = 自分のパネル / PP2 = 受けを左へ寄せた写し / AR = 味方の行 / RS = 復帰の輪の上の受け
	inline constexpr float H3_PP_Sock[3] = { 108.0f, 96.2f, 47.0f };
	inline constexpr float H3_PP2_Sock[3] = { 88.0f, 96.2f, 47.0f };
	inline constexpr float H3_AR_Sock[3] = { 67.0f, 64.5f, 33.0f };
	inline constexpr float H3_RS_Sock[3] = { 70.5f, 68.8f, 41.0f };
	inline constexpr float H3_PP_Frame[4] = { 26.f, 33.f, 368.f, 158.f };   // 自分のパネルの枠の線（絵の画素 = 左・上・右・下）
	inline constexpr int H3_PP2_N = 2;   // 受けを左へ寄せた写しの数（青・赤）
	inline constexpr int HudChibi5_N = 5;   // デフォルメの画 v5（2 層 = T_CC_HC5B_<役>・T_CC_HC5F_<役>・512 四方・ひし形 = 中央の 256）の、2 層とも在る役の数
	inline constexpr int HudChibi6_N = 5;   // デフォルメの画 v6（2 層 = T_CC_HC6B_<役>・T_CC_HC6F_<役>・512 四方・ひし形 = 中央の 256）の、2 層とも在る役の数
	inline constexpr int HudChibi_N = 5, HudChibiTest_N = 5;   // デフォルメの機体の画（T_CC_HC_<役>）と試しの画（T_CC_HCT_<役>）の数
}
