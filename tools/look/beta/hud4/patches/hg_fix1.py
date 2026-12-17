# -*- coding: utf-8 -*-
"""HUD4g 直し 1（Ric 2026-12-17・docs/94 §2.25・docs/78 §5z-46）: リスポーンの画面の重なり = 残り 5 秒で広がる外の輪がロールの印の組（^ < 印 > v）に重なる。
  測り（build_f5 の 1080p・時間を止めた同じ瞬間の枚 shot_HGr0）: 外の輪（半径 144）の最初の行 495（薄い 494）・v の先の ▼ の最後の行 531 = 37 行重なる。
  → 秒読みの輪の組をまとめて下へ xgear.CCResp4RingDY（1080p の画素・既定 48 = 外の輪の最初の行 543 − ▼ の最後の行の次 532 = 11 行 / 薄い行も数えて 10 行）。0 = 前の並び。
  輪の組 = 輪の絵の輪・輪の台（track）・弧・外の輪・回る光・目盛り・数・輪の高さの左右の節の線・下段 2 行・出撃の帯（輪の中心に出る）。
  動かさない = 見出し「倒されました」・倒された時の札・ロールの印の組（^ < > v と v の先の ▼ = 絵で 1 つの形・倒した敵の印・ロール名・名前・その線）・見出しの下の線。
  絵を分ける所（どれも 1080p と 1440p で整数の画素 か 空いた所）:
    輪の絵 484 × 674 = 印の組 = 行 0〜200 の左右（列 0〜200 / 284〜484）+ 列 200〜284 の行 0〜216（^・v の腕・▼）/ 輪の組 = 行 200〜674 の左右 + 列 200〜284 の行 216〜674
    （行 199〜200 の左右・行 216 の真ん中・列 196〜203 / 281〜288 の行 0〜216 は透明 = 切り目に描いた物が無い。列 200 / 284 が輪の下の弧を切る所は 1080p 939 / 981・1440p 1252 / 1308 = 整数）
    線の絵 1688 × 468 = 行 280 で上下（行 147〜406 は透明）= 上（見出しの下の線・ロール名と名前の線）は動かさない / 下（輪の高さの節の線）は輪の組
  RingS（出撃の後の 0.9 倍への縮み）= 輪の組は下げた中心へ・印の組は前の中心へ（前と同じ画素）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep, ins_before  # noqa: E402

L = load("XGearCCHUDLook.cpp")

# ① 口（出撃の帯 = DrawH4Band が先に読むので、この前に置く）
L = ins_before(L, "static float GXGearCCResp4AfterK = 0.5f;", [
    "// 🔴 HUD4g（Ric 2026-12-17・docs/94 §2.25）: リスポーンの画面の秒読みの輪の組を下へ（1080p の画素）。既定 48 = 外の輪とロールの印の組の間 10 画素以上（測り = REPORT_hud4g.md）・0 = 前の並び",
    "static float GXGearCCResp4RingDY = 48.f;",
    "static FAutoConsoleVariableRef CVarXGearCCResp4RingDY(TEXT(\"xgear.CCResp4RingDY\"), GXGearCCResp4RingDY, TEXT(\"CC HUD4g: リスポーンの画面の秒読みの輪の組（輪・外の輪・数・輪の高さの左右の線・下段 2 行・出撃の帯）を下へ（1080p の画素・既定 48・0 = 前の並び）。見出し・倒された時の札・ロールの印の組は動かさない\"));",
])

# ② 出撃の帯 = 輪の中心に出る
L = rep(L, "if (!H4BandDraw(640.f * K, GBandC.A, GBandC.B, Ca, (Now - GBandC.T0) / H4Slow(), GBandCHold, 330.f)) { bGBandC = false; }   // 🔴 直し 3: 輪の中心（見本 y 639）",
        "if (!H4BandDraw((640.f + GXGearCCResp4RingDY) * K, GBandC.A, GBandC.B, Ca, (Now - GBandC.T0) / H4Slow(), GBandCHold, 330.f)) { bGBandC = false; }   // 🔴 直し 3: 輪の中心（見本 y 639）/ 🔴 HUD4g: 輪の組と一緒に下へ")

# ③ 絵を置く手 = 縦の足し（輪の組）を持つ形に
L = rep(L,
        "\tauto LayUv = [&](const TCHAR* Id, float X, float Y, float Wd, float Hd, const FLinearColor& C, const FVector4f& Uv)\n"
        "\t{\n"
        "\t\tif (!GL || C.A <= 0.005f) { return; }\n"
        "\t\tconst float Cx = PXr(X + Wd * 0.5f), Cy = PYr(Y + Hd * 0.5f), Ww = Wd * K * RingS, Hh = Hd * K * RingS;\n",
        "\t// 🔴 HUD4g（Ric 2026-12-17・docs/94 §2.25）: 秒読みの輪の組を下へ DyK（画面の画素）。輪の組 = RingS の縮みを前の中心で掛けてから下げる = 下げた中心で縮むのと同じ\n"
        "\tconst float Dy = GXGearCCResp4RingDY, DyK = Dy * K;\n"
        "\tauto LayUvO = [&](const TCHAR* Id, float X, float Y, float Wd, float Hd, const FLinearColor& C, const FVector4f& Uv, float Oy)\n"
        "\t{\n"
        "\t\tif (!GL || C.A <= 0.005f) { return; }\n"
        "\t\tconst float Cx = PXr(X + Wd * 0.5f), Cy = PYr(Y + Hd * 0.5f) + Oy, Ww = Wd * K * RingS, Hh = Hd * K * RingS;\n")
L = rep(L,
        "\tauto LayR = [&](const TCHAR* Id, float X, float Y, float Wd, float Hd, const FLinearColor& C) { LayUv(Id, X, Y, Wd, Hd, C, FVector4f(0.f, 0.f, 1.f, 1.f)); };\n",
        "\tauto LayUv = [&](const TCHAR* Id, float X, float Y, float Wd, float Hd, const FLinearColor& C, const FVector4f& Uv) { LayUvO(Id, X, Y, Wd, Hd, C, Uv, 0.f); };\n"
        "\tauto LayR = [&](const TCHAR* Id, float X, float Y, float Wd, float Hd, const FLinearColor& C) { LayUv(Id, X, Y, Wd, Hd, C, FVector4f(0.f, 0.f, 1.f, 1.f)); };\n"
        "\tauto LayRg = [&](const TCHAR* Id, float X, float Y, float Wd, float Hd, const FLinearColor& C) { LayUvO(Id, X, Y, Wd, Hd, C, FVector4f(0.f, 0.f, 1.f, 1.f), DyK); };   // 輪の組\n")

# ④ 輪の台・弧・輪の絵（印の組と輪の組に分ける）
L = rep(L,
        "\tLayR(TEXT(\"H4R_respawn_ring_track\"), 851.f, 531.f, 218.f, 218.f, FLinearColor(1.f, 1.f, 1.f, Kr0));\n"
        "\tif (bKnown && Kr0 > 0.01f) { H3Arc(PX(960.f), PY(640.f), 101.f * K * RingS,",
        "\tLayRg(TEXT(\"H4R_respawn_ring_track\"), 851.f, 531.f, 218.f, 218.f, FLinearColor(1.f, 1.f, 1.f, Kr0));\n"
        "\tif (bKnown && Kr0 > 0.01f) { H3Arc(PX(960.f), PY(640.f) + DyK, 101.f * K * RingS,")
L = rep(L,
        "\tLayR(TEXT(\"H4R_respawn_ring\"), 839.f, 424.f, 242.f, 337.f, FLinearColor(1.f, 1.f, 1.f, Kr0));\n",
        "\t{\n"
        "\t\t// 🔴 HUD4g: 輪の絵（484 × 674 = 配置 242 × 337 の 2 倍）を印の組（動かさない）と輪の組（DyK）に分けて描く。切り目 = 透明な所か 1080p・1440p で整数の画素（hg_fix1.py）\n"
        "\t\tconst FLinearColor Cr(1.f, 1.f, 1.f, Kr0);\n"
        "\t\tconst float Iw = 484.f, Ih = 674.f;\n"
        "\t\tLayUvO(TEXT(\"H4R_respawn_ring\"), 839.f, 424.f, 100.f, 100.f, Cr, FVector4f(0.f, 0.f, 200.f / Iw, 200.f / Ih), 0.f);                       // 印: 左（<）\n"
        "\t\tLayUvO(TEXT(\"H4R_respawn_ring\"), 939.f, 424.f, 42.f, 108.f, Cr, FVector4f(200.f / Iw, 0.f, 284.f / Iw, 216.f / Ih), 0.f);                 // 印: 真ん中（^・v・v の先の ▼）\n"
        "\t\tLayUvO(TEXT(\"H4R_respawn_ring\"), 981.f, 424.f, 100.f, 100.f, Cr, FVector4f(284.f / Iw, 0.f, 1.f, 200.f / Ih), 0.f);                       // 印: 右（>）\n"
        "\t\tLayUvO(TEXT(\"H4R_respawn_ring\"), 839.f, 524.f, 100.f, 237.f, Cr, FVector4f(0.f, 200.f / Ih, 200.f / Iw, 1.f), DyK);                       // 輪: 左\n"
        "\t\tLayUvO(TEXT(\"H4R_respawn_ring\"), 939.f, 532.f, 42.f, 229.f, Cr, FVector4f(200.f / Iw, 216.f / Ih, 284.f / Iw, 1.f), DyK);                 // 輪: 真ん中（下の弧）\n"
        "\t\tLayUvO(TEXT(\"H4R_respawn_ring\"), 981.f, 524.f, 100.f, 237.f, Cr, FVector4f(284.f / Iw, 200.f / Ih, 1.f, 1.f), DyK);                       // 輪: 右\n"
        "\t}\n")

# ⑤ 外の輪・回る光・目盛り = 中心を下げる
L = rep(L, "\t\tconst float Cx = PX(960.f), Cy = PY(640.f), Ko = H4EaseO(Td / 0.25f);\n",
        "\t\tconst float Cx = PX(960.f), Cy = PY(640.f) + DyK, Ko = H4EaseO(Td / 0.25f);   // 🔴 HUD4g: 輪の組\n")

# ⑥ 左右の線（v4 = 外へ伸びる版・v4 でない版）= 行 280 で上下に分ける
L = rep(L,
        "\t\t\tLayUv(TEXT(\"H4R_respawn_lines\"), X0, 409.f, 422.f, 234.f, FLinearColor(1.f, 1.f, 1.f, Kr1), Uv);\n"
        "\t\t\tif (Gl > 0.01f) { LayUv(TEXT(\"H4R_respawn_lines\"), X0, 409.f, 422.f, 234.f, FLinearColor(1.f, 1.f, 1.f, Gl * Kr1), Uv); }   // 光 = もう 1 枚重ねる\n",
        "\t\t\t// 🔴 HUD4g: 線の絵（1688 × 468）を行 280（1080p で 549・行 147〜406 は透明）で上下に分ける = 上（見出しの下の線・ロール名と名前の線）は動かさない / 下（輪の高さの節の線）は輪の組\n"
        "\t\t\tconst float Vc = 280.f / 468.f;\n"
        "\t\t\tauto Ln = [&](float A)\n"
        "\t\t\t{\n"
        "\t\t\t\tLayUvO(TEXT(\"H4R_respawn_lines\"), X0, 409.f, 422.f, 140.f, FLinearColor(1.f, 1.f, 1.f, A), FVector4f(Uv.X, 0.f, Uv.Z, Vc), 0.f);\n"
        "\t\t\t\tLayUvO(TEXT(\"H4R_respawn_lines\"), X0, 549.f, 422.f, 94.f, FLinearColor(1.f, 1.f, 1.f, A), FVector4f(Uv.X, Vc, Uv.Z, 1.f), DyK);\n"
        "\t\t\t};\n"
        "\t\t\tLn(Kr1);\n"
        "\t\t\tif (Gl > 0.01f) { Ln(Gl * Kr1); }   // 光 = もう 1 枚重ねる\n")
L = rep(L,
        "\telse { Lay(TEXT(\"H4R_respawn_lines\"), 538.f, 409.f, 844.f, 234.f, FLinearColor(1.f, 1.f, 1.f, Kr1), 1.f); }\n",
        "\telse\n"
        "\t{\n"
        "\t\t// 🔴 HUD4g: v4 でない版も同じ切り目（RingS = 1 = 前の Lay と同じ画素）\n"
        "\t\tLayUvO(TEXT(\"H4R_respawn_lines\"), 538.f, 409.f, 844.f, 140.f, FLinearColor(1.f, 1.f, 1.f, Kr1), FVector4f(0.f, 0.f, 1.f, 280.f / 468.f), 0.f);\n"
        "\t\tLayUvO(TEXT(\"H4R_respawn_lines\"), 538.f, 549.f, 844.f, 94.f, FLinearColor(1.f, 1.f, 1.f, Kr1), FVector4f(0.f, 280.f / 468.f, 1.f, 1.f), DyK);\n"
        "\t}\n")

# ⑦ 数（整数・小数・5 秒より上）
L = rep(L, "\t\t\tH4Text(Canvas, X0, PYr(642.f), Si, Nc, Pi, 0);\n",
        "\t\t\tH4Text(Canvas, X0, PYr(642.f) + DyK, Si, Nc, Pi, 0);   // 🔴 HUD4g: 輪の組\n")
L = rep(L, "\t\t\tH4Text(Canvas, X0 + Wi + Gp + (1.f - Ke) * 10.f * K, PYr(642.f) + 16.f * K * RingS, Sd,",
        "\t\t\tH4Text(Canvas, X0 + Wi + Gp + (1.f - Ke) * 10.f * K, PYr(642.f) + 16.f * K * RingS + DyK, Sd,")
L = rep(L, "\t\telse { H4Text(Canvas, PX(957.f), PYr(642.f), FString::Printf(TEXT(\"%d\"), N), Nc, 120.f * K * Pop * RingS, 1); }\n",
        "\t\telse { H4Text(Canvas, PX(957.f), PYr(642.f) + DyK, FString::Printf(TEXT(\"%d\"), N), Nc, 120.f * K * Pop * RingS, 1); }\n")

# ⑧ 下段 2 行
L = rep(L, "\t\tLay(TEXT(\"H4R_respawn_sub_glow\"), 781.f, 787.5f, 359.f, 74.5f,", "\t\tLay(TEXT(\"H4R_respawn_sub_glow\"), 781.f, 787.5f + Dy, 359.f, 74.5f,")
L = rep(L, "\t\tLay(TEXT(\"H4R_respawn_sub\"), 799.f, 803.5f, 327.f, 40.5f,", "\t\tLay(TEXT(\"H4R_respawn_sub\"), 799.f, 803.5f + Dy, 327.f, 40.5f,")
L = rep(L, "\t\tLay(TEXT(\"H4R_respawn_hint_store\"), 791.5f, 858.5f, 336.f, 31.5f,", "\t\tLay(TEXT(\"H4R_respawn_hint_store\"), 791.5f, 858.5f + Dy, 336.f, 31.5f,")

# ⑨ 記録の行 = 下げを書く
L = rep(L, "｜ 見本の場面 %d ｜ HUD の時計 %.3f 秒・倒れの始まり %.3f 秒（遅く %.1f）\"),",
        "｜ 見本の場面 %d ｜ 輪の組の下げ %.0f px（1080p・xgear.CCResp4RingDY）｜ HUD の時計 %.3f 秒・倒れの始まり %.3f 秒（遅く %.1f）\"),")
L = rep(L, "GXGearCCResp4GlowK, GXGearCCResp4GlowSwing, Mock, NowR, RespT0, Slow);",
        "GXGearCCResp4GlowK, GXGearCCResp4GlowSwing, Mock, GXGearCCResp4RingDY, NowR, RespT0, Slow);")

save("XGearCCHUDLook.cpp", L)
commit()
print("OK hg fix1")
