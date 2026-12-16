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
	// 🔴 HUD4（Ric 2026-12-14・docs/94 §2.15）: 部品の数（絵の画素）。名前の番号 = H4I_<名>・大きさ H4W / H4H・板の形の箱 H4MB（x0, y0, x1, y1）と角の落とし H4MC
	inline constexpr int Hud4_N = 49;
	inline constexpr int H4I_accent_segment = 0;
	inline constexpr int H4I_ally_list4 = 1;
	inline constexpr int H4I_ally_row = 2;
	inline constexpr int H4I_badge_plate = 3;
	inline constexpr int H4I_band_plate = 4;
	inline constexpr int H4I_bar_fill_blue = 5;
	inline constexpr int H4I_bar_fill_green = 6;
	inline constexpr int H4I_bar_track = 7;
	inline constexpr int H4I_boost_gauge = 8;
	inline constexpr int H4I_capture_bar = 9;
	inline constexpr int H4I_coremark_blue = 10;
	inline constexpr int H4I_coremark_neutral = 11;
	inline constexpr int H4I_coremark_red = 12;
	inline constexpr int H4I_corner_bl = 13;
	inline constexpr int H4I_corner_br = 14;
	inline constexpr int H4I_corner_tl = 15;
	inline constexpr int H4I_corner_tr = 16;
	inline constexpr int H4I_currency_plate = 17;
	inline constexpr int H4I_feed_row = 18;
	inline constexpr int H4I_gather_segment = 19;
	inline constexpr int H4I_gather_strip = 20;
	inline constexpr int H4I_item_slot = 21;
	inline constexpr int H4I_item_slot_bought = 22;
	inline constexpr int H4I_item_slot_selected = 23;
	inline constexpr int H4I_keycap = 24;
	inline constexpr int H4I_keycap_selected = 25;
	inline constexpr int H4I_kill_notice = 26;
	inline constexpr int H4I_minimap_frame = 27;
	inline constexpr int H4I_node_line_long = 28;
	inline constexpr int H4I_node_line_short = 29;
	inline constexpr int H4I_notif_bar = 30;
	inline constexpr int H4I_number_plate = 31;
	inline constexpr int H4I_player_panel = 32;
	inline constexpr int H4I_purchase_strip = 33;
	inline constexpr int H4I_relic_tag = 34;
	inline constexpr int H4I_respawn_ring = 35;
	inline constexpr int H4I_respawn_ring_fill = 36;
	inline constexpr int H4I_respawn_ring_ring = 37;
	inline constexpr int H4I_respawn_ring_sock = 38;
	inline constexpr int H4I_score_emblem = 39;
	inline constexpr int H4I_score_emblem_L = 40;
	inline constexpr int H4I_score_emblem_ML = 41;
	inline constexpr int H4I_score_emblem_MR = 42;
	inline constexpr int H4I_score_emblem_R = 43;
	inline constexpr int H4I_skill_slot = 44;
	inline constexpr int H4I_skill_slot_selected = 45;
	inline constexpr int H4I_store_info_panel = 46;
	inline constexpr int H4I_title_plate = 47;
	inline constexpr int H4I_ult_ring = 48;
	inline constexpr float H4W[49] = { 109.f, 347.f, 406.f, 832.f, 990.f, 233.f, 240.f, 276.f, 616.f, 773.f, 78.f, 78.f, 77.f, 89.f, 88.f, 90.f, 88.f, 372.f, 406.f, 71.f, 583.f, 142.f, 142.f, 142.f, 100.f, 100.f, 440.f, 436.f, 209.f, 163.f, 942.f, 678.f, 464.f, 648.f, 262.f, 164.f, 164.f, 164.f, 164.f, 864.f, 432.f, 432.f, 432.f, 432.f, 100.f, 100.f, 886.f, 1206.f, 145.f };
	inline constexpr float H4H[49] = { 30.f, 348.f, 100.f, 198.f, 184.f, 36.f, 37.f, 45.f, 59.f, 65.f, 78.f, 78.f, 78.f, 64.f, 65.f, 67.f, 66.f, 90.f, 100.f, 33.f, 74.f, 149.f, 149.f, 149.f, 56.f, 56.f, 60.f, 430.f, 37.f, 36.f, 106.f, 190.f, 180.f, 123.f, 74.f, 216.f, 166.f, 216.f, 216.f, 167.f, 167.f, 167.f, 167.f, 167.f, 98.f, 98.f, 644.f, 288.f, 149.f };
	inline constexpr float H4MB[49][4] = { { 0.f, 0.f, 0.f, 0.f }, { 14.f, 15.f, 329.f, 333.f }, { 16.f, 13.f, 390.f, 86.f }, { 32.f, 52.f, 692.f, 160.f }, { 20.f, 24.f, 970.f, 160.f }, { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f }, { 15.f, 13.f, 262.f, 32.f }, { 52.f, 13.f, 563.f, 44.f }, { 50.f, 13.f, 723.f, 51.f }, { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f }, { 26.f, 14.f, 361.f, 74.f }, { 16.f, 13.f, 390.f, 86.f }, { 0.f, 0.f, 0.f, 0.f }, { 41.f, 13.f, 541.f, 59.f }, { 18.f, 16.f, 129.f, 131.f }, { 18.f, 16.f, 129.f, 131.f }, { 18.f, 16.f, 129.f, 131.f }, { 16.f, 14.f, 78.f, 43.f }, { 16.f, 14.f, 78.f, 43.f }, { 33.f, 11.f, 407.f, 49.f }, { 13.f, 15.f, 422.f, 416.f }, { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f }, { 24.f, 32.f, 633.f, 76.f }, { 22.f, 28.f, 654.f, 156.f }, { 14.f, 16.f, 446.f, 165.f }, { 21.f, 14.f, 628.f, 108.f }, { 11.f, 14.f, 247.f, 59.f }, { 14.f, 14.f, 150.f, 201.f }, { 9.f, 11.f, 153.f, 156.f }, { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f }, { 62.f, 13.f, 802.f, 152.f }, { 62.f, 13.f, 432.f, 152.f }, { 62.f, 13.f, 432.f, 152.f }, { 0.f, 13.f, 370.f, 152.f }, { 0.f, 13.f, 370.f, 152.f }, { 14.f, 13.f, 87.f, 88.f }, { 14.f, 13.f, 87.f, 88.f }, { 40.f, 40.f, 846.f, 604.f }, { 24.f, 60.f, 1182.f, 224.f }, { 11.f, 13.f, 133.f, 135.f } };
	inline constexpr float H4MC[49] = { 0.0f, 24.0f, 25.5f, 38.2f, 70.7f, 0.0f, 0.0f, 12.7f, 11.3f, 12.7f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 21.2f, 25.5f, 0.0f, 15.6f, 18.4f, 18.4f, 18.4f, 12.7f, 12.7f, 12.7f, 59.4f, 0.0f, 0.0f, 22.6f, 24.0f, 36.8f, 32.5f, 15.6f, 73.5f, 29.7f, 0.0f, 0.0f, 96.2f, 96.2f, 96.2f, 96.2f, 96.2f, 8.5f, 8.5f, 19.8f, 25.5f, 25.5f };
	inline constexpr float H4MBand[49][3][4] = { { { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f } }, { { 35.f, 27.f, 305.f, 44.f }, { 15.f, 46.f, 306.f, 310.f }, { 31.f, 312.f, 305.f, 325.f } }, { { 36.f, 24.f, 363.f, 38.f }, { 28.f, 40.f, 379.f, 68.f }, { 45.f, 70.f, 363.f, 85.f } }, { { 85.f, 53.f, 691.f, 83.f }, { 54.f, 85.f, 679.f, 127.f }, { 84.f, 129.f, 644.f, 159.f } }, { { 101.f, 25.f, 943.f, 69.f }, { 74.f, 71.f, 916.f, 114.f }, { 47.f, 116.f, 890.f, 159.f } }, { { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f } }, { { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f } }, { { 25.f, 14.f, 257.f, 17.f }, { 19.f, 19.f, 250.f, 25.f }, { 25.f, 27.f, 244.f, 31.f } }, { { 68.f, 14.f, 548.f, 18.f }, { 62.f, 20.f, 554.f, 37.f }, { 68.f, 39.f, 548.f, 43.f } }, { { 69.f, 14.f, 704.f, 21.f }, { 60.f, 23.f, 713.f, 41.f }, { 69.f, 43.f, 704.f, 50.f } }, { { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f } }, { { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f } }, { { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f } }, { { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f } }, { { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f } }, { { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f } }, { { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f } }, { { 51.f, 15.f, 332.f, 30.f }, { 34.f, 32.f, 349.f, 54.f }, { 27.f, 56.f, 330.f, 73.f } }, { { 36.f, 24.f, 363.f, 38.f }, { 28.f, 40.f, 379.f, 68.f }, { 45.f, 70.f, 363.f, 85.f } }, { { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f } }, { { 64.f, 14.f, 518.f, 23.f }, { 53.f, 25.f, 529.f, 47.f }, { 64.f, 49.f, 518.f, 58.f } }, { { 45.f, 17.f, 123.f, 40.f }, { 19.f, 42.f, 128.f, 109.f }, { 25.f, 111.f, 107.f, 130.f } }, { { 45.f, 17.f, 123.f, 40.f }, { 19.f, 42.f, 128.f, 109.f }, { 25.f, 111.f, 107.f, 130.f } }, { { 45.f, 17.f, 123.f, 40.f }, { 19.f, 42.f, 128.f, 109.f }, { 25.f, 111.f, 107.f, 130.f } }, { { 31.f, 15.f, 73.f, 24.f }, { 25.f, 26.f, 68.f, 34.f }, { 20.f, 36.f, 64.f, 42.f } }, { { 31.f, 15.f, 73.f, 24.f }, { 25.f, 26.f, 68.f, 34.f }, { 20.f, 36.f, 64.f, 42.f } }, { { 52.f, 12.f, 388.f, 19.f }, { 43.f, 21.f, 397.f, 39.f }, { 52.f, 41.f, 388.f, 48.f } }, { { 98.f, 16.f, 337.f, 98.f }, { 14.f, 100.f, 421.f, 339.f }, { 90.f, 341.f, 345.f, 415.f } }, { { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f } }, { { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f } }, { { 49.f, 33.f, 615.f, 34.f }, { 47.f, 36.f, 632.f, 59.f }, { 33.f, 61.f, 630.f, 75.f } }, { { 57.f, 29.f, 620.f, 59.f }, { 25.f, 61.f, 652.f, 123.f }, { 56.f, 125.f, 620.f, 155.f } }, { { 30.f, 30.f, 414.f, 45.f }, { 15.f, 47.f, 431.f, 126.f }, { 47.f, 128.f, 400.f, 158.f } }, { { 55.f, 15.f, 594.f, 31.f }, { 37.f, 33.f, 612.f, 77.f }, { 66.f, 79.f, 582.f, 107.f } }, { { 33.f, 15.f, 225.f, 24.f }, { 22.f, 26.f, 236.f, 46.f }, { 33.f, 48.f, 225.f, 58.f } }, { { 49.f, 74.f, 115.f, 95.f }, { 25.f, 97.f, 139.f, 168.f }, { 47.f, 170.f, 117.f, 190.f } }, { { 44.f, 22.f, 118.f, 44.f }, { 20.f, 46.f, 142.f, 121.f }, { 46.f, 123.f, 116.f, 146.f } }, { { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f } }, { { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 0.f } }, { { 282.f, 14.f, 582.f, 30.f }, { 131.f, 32.f, 733.f, 85.f }, { 182.f, 87.f, 682.f, 108.f } }, { { 282.f, 14.f, 431.f, 30.f }, { 131.f, 32.f, 431.f, 85.f }, { 182.f, 87.f, 431.f, 108.f } }, { { 282.f, 14.f, 431.f, 30.f }, { 131.f, 32.f, 431.f, 85.f }, { 182.f, 87.f, 431.f, 108.f } }, { { 1.f, 14.f, 150.f, 30.f }, { 1.f, 32.f, 301.f, 85.f }, { 1.f, 87.f, 250.f, 108.f } }, { { 1.f, 14.f, 150.f, 30.f }, { 1.f, 32.f, 301.f, 85.f }, { 1.f, 87.f, 250.f, 108.f } }, { { 26.f, 14.f, 74.f, 23.f }, { 15.f, 25.f, 86.f, 75.f }, { 26.f, 77.f, 74.f, 87.f } }, { { 26.f, 14.f, 74.f, 23.f }, { 15.f, 25.f, 86.f, 75.f }, { 26.f, 77.f, 74.f, 87.f } }, { { 68.f, 41.f, 845.f, 66.f }, { 41.f, 68.f, 845.f, 575.f }, { 41.f, 577.f, 817.f, 603.f } }, { { 61.f, 61.f, 1146.f, 95.f }, { 25.f, 97.f, 1181.f, 188.f }, { 60.f, 190.f, 1146.f, 223.f } }, { { 40.f, 23.f, 104.f, 42.f }, { 20.f, 44.f, 124.f, 104.f }, { 42.f, 106.f, 102.f, 126.f } } };
	inline constexpr int H4HasMask[49] = { 0, 1, 1, 1, 1, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 1, 1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 1, 1, 1, 1, 1, 1, 1, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1 };
	inline constexpr int H4HasGlint[49] = { 0, 1, 1, 1, 1, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 1, 1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 1, 1, 1, 1, 1, 1, 1, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1 };
	inline constexpr int H4HasRed[49] = { 0, 1, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0 };
	inline constexpr float H4_AL4_Bars[8][5] = { { 102.f, 72.f, 290.f, 78.f, 5.f }, { 87.f, 81.f, 280.f, 93.f, 11.f }, { 102.f, 148.f, 290.f, 154.f, 5.f }, { 87.f, 157.f, 280.f, 169.f, 11.f }, { 102.f, 222.f, 290.f, 228.f, 5.f }, { 87.f, 231.f, 280.f, 243.f, 11.f }, { 102.f, 296.f, 290.f, 302.f, 5.f }, { 87.f, 305.f, 280.f, 317.f, 11.f } };   // 味方の束の棒 x0, y0, x1, y1, 傾き（上の辺が右へ）= 🔴 HUD4e: 行ごとに 2 本 = [2k] シールド・[2k + 1] HP
	inline constexpr float H4_AR_Bars[2][5] = { { 92.f, 58.f, 343.f, 64.f, 5.f }, { 77.f, 67.f, 333.f, 79.f, 11.f } };   // 🔴 HUD4e: [0] シールド・[1] HP
	inline constexpr float H4_PP_Bars[2][5] = { { 149.f, 78.f, 405.f, 92.f, 11.f }, { 147.f, 124.f, 358.f, 139.f, 13.f } };   // 自分のパネルの棒 = 上 HP・下 SHIELD
	inline constexpr float H4_AL4_Sock[4][3] = { { 61.5f, 66.5f, 17.5f }, { 61.5f, 141.5f, 17.5f }, { 61.5f, 215.5f, 17.5f }, { 61.5f, 289.5f, 17.5f } };   // ひし形の受けの中心 x, y・半径（頂点まで）
	inline constexpr float H4_AR_Sock[1][3] = { { 57.0f, 50.5f, 16.2f } };
	inline constexpr float H4_PP_Sock[1][3] = { { 79.5f, 94.0f, 52.8f } };
	inline constexpr float H4_RR_Sock[1][3] = { { 82.0f, 42.0f, 28.0f } };
	inline constexpr float H4_CUR_Sock[1][3] = { { 67.5f, 44.0f, 16.8f } };   // 残高の板の六角
	inline constexpr float H4_ITEM_Hole[4] = { 0.1127f, 0.0940f, 0.9296f, 0.8993f };   // 線に囲まれた穴（UV）
	inline constexpr float H4_ITEM_HoleCh[4] = { 0.9083f, 0.0000f, 0.9083f, 0.0000f };
	inline constexpr float H4_SKILL_Hole[4] = { 0.1600f, 0.1531f, 0.8500f, 0.8776f };   // 線に囲まれた穴（UV）
	inline constexpr float H4_SKILL_HoleCh[4] = { 0.1268f, 0.1408f, 0.1408f, 0.1268f };
	inline constexpr float H4_CAP_Hole[4] = { 0.0207f, 0.2308f, 0.9793f, 0.7538f };   // 線に囲まれた穴（UV）
	inline constexpr float H4_CAP_HoleCh[4] = { 1.5294f, 1.5294f, 1.5294f, 1.5294f };
	inline constexpr float H4_TRACK_Hole[4] = { 0.0652f, 0.3333f, 0.9312f, 0.6667f };   // 線に囲まれた穴（UV）
	inline constexpr float H4_TRACK_HoleCh[4] = { 0.4000f, 0.0667f, 0.8000f, 0.4000f };
	inline constexpr float H4_BOOST_Hole[4] = { 0.0276f, 0.2542f, 0.9724f, 0.7119f };   // 線に囲まれた穴（UV）
	inline constexpr float H4_BOOST_HoleCh[4] = { 1.8519f, 1.8519f, 1.8519f, 1.8519f };
	inline constexpr float H4_MAP_Hole[4] = { 0.0619f, 0.0744f, 0.9335f, 0.9302f };   // 線に囲まれた穴（UV）
	inline constexpr float H4_MAP_HoleCh[4] = { 0.2310f, 0.2310f, 0.2310f, 0.2310f };
	inline constexpr float H4_GATHER_Hole[4] = { 0.0292f, 0.2027f, 0.9708f, 0.7703f };   // 線に囲まれた穴（UV）
	inline constexpr float H4_GATHER_HoleCh[4] = { 1.0952f, 1.1190f, 1.1190f, 1.0952f };
	inline constexpr float H4_KEY_Hole[4] = { 0.1900f, 0.2857f, 0.7500f, 0.7321f };   // 線に囲まれた穴（UV）
	inline constexpr float H4_KEY_HoleCh[4] = { 0.4800f, 0.0000f, 0.4400f, 0.0400f };
	inline constexpr float H4_CAP_Hex[5] = { 53.f, 720.f, 15.f, 49.f, 16.f };   // 🔴 HUD4e: 尖った端の枠の線の内の縁（絵の画素の境）= 左の先 x・右の先 x・上 y・下 y・上の行で先から入る画素
	inline constexpr float H4_BOOST_Hex[5] = { 55.f, 560.f, 15.f, 42.f, 13.f };   // 🔴 HUD4e: 尖った端の枠の線の内の縁（絵の画素の境）= 左の先 x・右の先 x・上 y・下 y・上の行で先から入る画素
	inline constexpr float H4_ULT_Ring[3] = { 72.0f, 74.0f, 61.0f };   // 輪の中心 x, y・半径（絵の画素）
	inline constexpr float H4_RR_Ring[3] = { 82.0f, 123.5f, 68.0f };   // 輪の中心 x, y・半径（絵の画素）
}
