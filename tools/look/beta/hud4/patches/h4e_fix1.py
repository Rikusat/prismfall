# -*- coding: utf-8 -*-
"""HUD4e 直し 1（Ric 2026-12-16・docs/94 §2.23・部品 v3.3）
  1 既定: xgear.CCResp4AfterK 0.5
  2 部品 v3.3: 味方の列 = 行が 9 画素高い（束の刻み 74）・撃破の札の位置 / 1080p で等倍（xgear.CCHud4Snap）
  3 味方の行のシールドの棒（上 = シールド チーム色・下 = HP 緑）・値は自分の板と同じ元（H4ShieldOf = 今は 0）・見本の口
  4「倒されました」: 光のにじみ 0.35 倍・振れ幅は字の半分・字の最も暗い 0.20（下段は前のまま 0.35 = 口を分けた）・撮る口
  5 サブ拠点の印 0.8 倍・上へ 6 px
  6 制圧の棒とブーストの計器の中身を枠の内の形で切る（xgear.CCH4CapClip）・撮る口"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep, ins_after, ins_before  # noqa: E402

# ─── Cfg: 見出しの最も暗い 0.20 ───
C = load("XGearCCCfg.cpp")
C = rep(C, "static float GXGearCCResp4BlinkMin = 0.35f;",
        "static float GXGearCCResp4BlinkMin = 0.20f;   // 🔴 HUD4e（Ric 2026-12-16・docs/94 §2.23）: 見出し「倒されました」の最も暗い = 0.20（前 0.35）・下段は xgear.CCResp4SubBlinkMin")
C = rep(C, "（既定 0.35 = 100 % ↔ 35 %）", "（🔴 HUD4e: 見出しの点滅 = 既定 0.20 = 100 % ↔ 20 % / 前 0.35。下段は xgear.CCResp4SubBlinkMin）")
save("XGearCCCfg.cpp", C)

L = load("XGearCCHUDLook.cpp")

# ─── 名前空間の中: HUD4e の口と道具 ───
L = ins_before(L, "// 見本の場面（xgear.CCHudMock 1）の味方 4 人 = 見本の名前とロール", [
    "// ════ 🔴 HUD4e（Ric 2026-12-16・docs/94 §2.23・部品 v3.3）════",
    "int32 GXGearCCHud4Snap = 3;",
    "FAutoConsoleVariableRef CVarXGearCCHud4Snap(TEXT(\"xgear.CCHud4Snap\"), GXGearCCHud4Snap, TEXT(\"CC HUD4e: 1080p で等倍に描く（部品 v3.3 = 線と板の縁が画素の境に乗る = 等倍・整数の画素の位置の時だけ効く）。ビット 1 = 味方の列（前 0.918 倍）/ 2 = 自分の板（前 1.092 倍）・既定 3 = 両方 / 0 = 前\"));",
    "float GXGearCCH4SubMarkK = 0.8f;",
    "FAutoConsoleVariableRef CVarXGearCCH4SubMarkK(TEXT(\"xgear.CCH4SubMarkK\"), GXGearCCH4SubMarkK, TEXT(\"CC HUD4e: 得点板の下のサブ拠点の印（左右の 2 つ）の大きさの倍率（既定 0.8 / 1 = 前）。コアの印は変えない\"));",
    "float GXGearCCH4SubMarkDY = -6.f;",
    "FAutoConsoleVariableRef CVarXGearCCH4SubMarkDY(TEXT(\"xgear.CCH4SubMarkDY\"), GXGearCCH4SubMarkDY, TEXT(\"CC HUD4e: サブ拠点の印の中心を縦にずらす（1080p の画素・既定 −6 = 上へ 6 / 0 = 前）\"));",
    "int32 GXGearCCH4CapClip = 1;",
    "FAutoConsoleVariableRef CVarXGearCCH4CapClip(TEXT(\"xgear.CCH4CapClip\"), GXGearCCH4CapClip, TEXT(\"CC HUD4e: 制圧の棒とブーストの計器の中身（色の棒・争奪中の金の線・白い玉・区切り・始められる所の印）を枠の内の形（線の内の縁から 1.5 px〔1080p〕内・尖った端は 45°）で切る（1 = 既定 / 0 = 前 = 枠の外の節の上まで出る）\"));",
    "float GXGearCCH4CapMockK = -1.f;",
    "FAutoConsoleVariableRef CVarXGearCCH4CapMockK(TEXT(\"xgear.CCH4CapMockK\"), GXGearCCH4CapMockK, TEXT(\"CC HUD4e（撮る）: 見本の場面の制圧の棒の自チームの割合（0〜1・相手 = 1 − これ・既定 −1 = 0.62 / 0.38）\"));",
    "int32 GXGearCCH4CapMockC = 0;",
    "FAutoConsoleVariableRef CVarXGearCCH4CapMockC(TEXT(\"xgear.CCH4CapMockC\"), GXGearCCH4CapMockC, TEXT(\"CC HUD4e（撮る）: 見本の場面でコアを争奪中にする（棒の金の線・コアの印の金の輪）。1 = 争奪中 / 0 = 既定\"));",
    "float GXGearCCHudMockShield = -1.f;",
    "FAutoConsoleVariableRef CVarXGearCCHudMockShield(TEXT(\"xgear.CCHudMockShield\"), GXGearCCHudMockShield, TEXT(\"CC HUD4e（見本の場面）: 味方の行のシールドの残り（0〜1 = 4 人とも・既定 −1 = 見本の値 1.0 / 0.5 / 0 / 0.7）\"));",
    "float GXGearCCHudMockAllyHp = -1.f;",
    "FAutoConsoleVariableRef CVarXGearCCHudMockAllyHp(TEXT(\"xgear.CCHudMockAllyHp\"), GXGearCCHudMockAllyHp, TEXT(\"CC HUD4e（見本の場面）: 味方の行の HP の残り（0〜1 = 4 人とも・既定 −1 = 1.0）\"));",
    "float LookH4AllyLogT = -99.f;",
    "// 🔴 HUD4e: エナジーシールドの残り（0〜1）= 自分の板と味方の行が同じ所から読む。今は試合にシールドの値が無い（docs/100 = 実装の前）= 0。",
    "//    値ができた時はここだけを直す（味方の分は AllyHP と同じく配る値が要る）",
    "float H4ShieldOf(const AXGearCCPawn* P) { (void)P; return 0.f; }",
    "// 🔴 HUD4e: 味方の列の倍率と左上（DrawH4Allies と DrawH4Feed が同じ物を使う）。xgear.CCHud4Snap & 1 = 1080p で等倍（S = 高さ / 1080）・左上を整数の画素へ",
    "bool H4AllySnap() { return (GXGearCCHud4Snap & 1) != 0; }",
    "void H4AllyFrame(float H, float& S, float& X0, float& Y0)",
    "{",
    "\tconst float U = H / 900.f;",
    "\tS = H4AllySnap() ? H / 1080.f : 0.765f * U;",
    "\tX0 = 14.f * U - 9.f * S; Y0 = 36.7f * U - 13.f * S;   // 線の箱の左上（絵の 9, 13）= HUD3 の列の左上（14 U, 36.7 U）",
    "\tif (H4AllySnap()) { X0 = FMath::RoundToFloat(X0); Y0 = FMath::RoundToFloat(Y0); }",
    "}",
    "// 🔴 HUD4e: 尖った端の棒の枠の内の形（行ごとの左右）。Hex = 生成物（絵の画素の境）= 左の先 x・右の先 x・上 y・下 y・上の行で先から入る画素。",
    "//    部品は左右の端 70 画素を伸ばさない（H4Part3 の 70・70）= 先と肩は端の内 = 画面の x は左の端から Sc 倍・右の端から Sc 倍。In = 線の内の縁から内へ（画面の画素）",
    "struct FH4Hex",
    "{",
    "\tfloat XL = 0.f, XR = 0.f, YT = 0.f, YB = 0.f, Yc = 0.f, Fl = 0.f, In = 0.f;",
    "\tFH4Hex(float Xp, float Y0, float Wp, float Tw, float Sc, const float* Hex, float InPx)",
    "\t{",
    "\t\tXL = Xp + Hex[0] * Sc; XR = Xp + Wp - (Tw - Hex[1]) * Sc;",
    "\t\tYT = Y0 + Hex[2] * Sc; YB = Y0 + Hex[3] * Sc; Yc = (YT + YB) * 0.5f;",
    "\t\tFl = FMath::Max(0.f, ((Hex[3] - Hex[2]) * 0.5f - Hex[4]) * Sc);   // 先の縦の短い辺の半分",
    "\t\tIn = InPx;",
    "\t}",
    "\t// 行（画面の y）の内の左右 = In だけ内へ寄せた形（斜めは 45° のまま In × √2 横へ・先の縦の辺は In 横へ）",
    "\tvoid Span(float Y, float& L, float& R) const",
    "\t{",
    "\t\tconst float Dy = FMath::Abs(Y - Yc);",
    "\t\tL = FMath::Max(XL + In, XL + In * UE_SQRT_2 + (Dy - Fl));",
    "\t\tR = FMath::Min(XR - In, XR - In * UE_SQRT_2 - (Dy - Fl));",
    "\t}",
    "\tint32 Row0() const { return FMath::RoundToInt(YT + In); }",
    "\tint32 Row1() const { return FMath::RoundToInt(YB - In); }",
    "\tfloat SpanL() const { return XL + In; }   // 真ん中の行の左の先（中身の 0 %）",
    "\tfloat SpanR() const { return XR - In; }",
    "\tfloat ShL() const { float A, B; Span(float(Row0()) + 0.5f, A, B); return A; }   // 肩 = 上の行の左右（ここから内は全部の行が満ちる）",
    "\tfloat ShR() const { float A, B; Span(float(Row0()) + 0.5f, A, B); return B; }",
    "};",
    "// 🔴 HUD4e: 1 行（画面の y = 整数）を [A, B) で塗る。端の画素は覆う割合で薄く（縁を滑らかに）・行どうし重ねない",
    "void H4RowAA(UCanvas* C, float A, float B, int32 Y, const FLinearColor& Col)",
    "{",
    "\tif (B - A <= 0.02f || Col.A <= 0.005f) { return; }",
    "\tconst float Ai = FMath::CeilToFloat(A), Bi = FMath::FloorToFloat(B), Yf = float(Y);",
    "\tif (Bi < Ai) { LTile(C, Bi, Yf, 1.f, 1.f, FLinearColor(Col.R, Col.G, Col.B, Col.A * (B - A))); return; }",
    "\tif (Ai - A > 0.02f) { LTile(C, Ai - 1.f, Yf, 1.f, 1.f, FLinearColor(Col.R, Col.G, Col.B, Col.A * (Ai - A))); }",
    "\tif (Bi > Ai) { LTile(C, Ai, Yf, Bi - Ai, 1.f, Col); }",
    "\tif (B - Bi > 0.02f) { LTile(C, Bi, Yf, 1.f, 1.f, FLinearColor(Col.R, Col.G, Col.B, Col.A * (B - Bi))); }",
    "}",
])

# ─── 1 既定 xgear.CCResp4AfterK 0.5 ───
L = rep(L, "static float GXGearCCResp4AfterK = 1.f;\n", "static float GXGearCCResp4AfterK = 0.5f;   // 🔴 HUD4e（Ric 2026-12-16・docs/94 §2.23）: 既定 0.5（前 = 1 = 見本）\n")
L = rep(L, "（既定 1 = 見本 = 暗い板は 1.34 秒で消える / 0.6 = 短く）", "（🔴 HUD4e: 既定 0.5 = Ric 2026-12-16 / 1 = 前 = 見本 = 暗い板は 1.34 秒で消える）")

# ─── 4「倒されました」の口 ───
L = rep(L, "最も暗い時 = xgear.CCResp4BlinkMin（既定 0.35・下段の点滅と同じ口）", "最も暗い時 = xgear.CCResp4BlinkMin（🔴 HUD4e: 既定 0.20・下段は xgear.CCResp4SubBlinkMin へ分けた）")
L = ins_after(L, "CVarXGearCCResp4BlinkPeriod(TEXT(\"xgear.CCResp4BlinkPeriod\")", [
    "// 🔴 HUD4e（Ric 2026-12-16・docs/94 §2.23）:「倒されました」の光のにじみ（Ric の言う「パーティクル」= 字の後ろの光のにじみ・絵に粒は無い）を控えめに・字そのものを点滅",
    "static float GXGearCCResp4GlowK = 0.35f;",
    "static FAutoConsoleVariableRef CVarXGearCCResp4GlowK(TEXT(\"xgear.CCResp4GlowK\"), GXGearCCResp4GlowK, TEXT(\"CC HUD4e: 見出し「倒されました」の後ろの光のにじみの強さの最大（既定 0.35 = 前の 0.35 倍 / 1 = 前）\"));",
    "static float GXGearCCResp4GlowSwing = 0.5f;",
    "static FAutoConsoleVariableRef CVarXGearCCResp4GlowSwing(TEXT(\"xgear.CCResp4GlowSwing\"), GXGearCCResp4GlowSwing, TEXT(\"CC HUD4e: 光のにじみの点滅の振れ幅 = 字の振れ幅に対する比（既定 0.5 = 字の半分・同じ位相 / 1 = 前 = 字と同じ）\"));",
    "static float GXGearCCResp4SubBlinkMin = 0.35f;",
    "static FAutoConsoleVariableRef CVarXGearCCResp4SubBlinkMin(TEXT(\"xgear.CCResp4SubBlinkMin\"), GXGearCCResp4SubBlinkMin, TEXT(\"CC HUD4e: 下段「リスポーンします」の点滅の最も暗い時（既定 0.35 = 前のまま。見出しは xgear.CCResp4BlinkMin = 0.20 へ分けた）\"));",
    "static float GXGearCCResp4BlinkAt = -1.f;",
    "static FAutoConsoleVariableRef CVarXGearCCResp4BlinkAt(TEXT(\"xgear.CCResp4BlinkAt\"), GXGearCCResp4BlinkAt, TEXT(\"CC HUD4e（撮る）: 見出しと下段の点滅の位相を止める（1 = 最も明るい・0 = 最も暗い・既定 −1 = 動く）\"));",
    "static float GXGearCCResp4MockAt = -1.f;",
    "static FAutoConsoleVariableRef CVarXGearCCResp4MockAt(TEXT(\"xgear.CCResp4MockAt\"), GXGearCCResp4MockAt, TEXT(\"CC HUD4e（撮る）: 見本の場面の流し（xgear.CCResp4MockRun 1）の時刻を止める（秒・0〜12.5 = 10 秒の秒読み → 出撃。8.85 = 残り 1.15 秒・既定 −1 = 動く）\"));",
])
L = rep(L, "\t\tTmMock = FMath::Fmod(T, 12.5f);\n",
        "\t\tTmMock = (GXGearCCResp4MockAt >= 0.f) ? FMath::Clamp(GXGearCCResp4MockAt, 0.f, 12.49f) : FMath::Fmod(T, 12.5f);   // 🔴 HUD4e: 撮る時は止める\n")
L = rep(L,
        "\t\tconst float Bt = (Tbk <= 0.f) ? 1.f : Bmn + (1.f - Bmn) * (0.5f + 0.5f * FMath::Cos(UE_TWO_PI * Tbk / Bp));\n"
        "\t\tGRespTitleBlink = Bt;\n"
        "\t\tLay(TEXT(\"H4R_respawn_title_glow\"), 404.5f, 140.f, 1091.f, 377.f, FLinearColor(Kc.R, Kc.G, Kc.B, Kti * Bt), Sc);\n",
        "\t\t// 🔴 HUD4e（Ric 2026-12-16・docs/94 §2.23）: 字 = 2.0 秒で 1 往復の sine・最も暗い 0.20（xgear.CCResp4BlinkMin）/ 光のにじみ = 強さの最大を前の 0.35 倍（xgear.CCResp4GlowK）・\n"
        "\t\t//    字と同じ位相で振れ幅は字の半分（xgear.CCResp4GlowSwing 0.5 = 0.60〜1.00 × 0.35）。GlowK 1・GlowSwing 1・BlinkMin 0.35 = 前と同じ式\n"
        "\t\tconst float Sb = (GXGearCCResp4BlinkAt >= 0.f) ? FMath::Clamp(GXGearCCResp4BlinkAt, 0.f, 1.f) : ((Tbk <= 0.f) ? 1.f : 0.5f + 0.5f * FMath::Cos(UE_TWO_PI * Tbk / Bp));   // 1 = 明るい・0 = 暗い\n"
        "\t\tconst float Bt = Bmn + (1.f - Bmn) * Sb;\n"
        "\t\tconst float Gmn = 1.f - FMath::Clamp(GXGearCCResp4GlowSwing, 0.f, 1.f) * (1.f - Bmn), Gt = FMath::Max(0.f, GXGearCCResp4GlowK) * (Gmn + (1.f - Gmn) * Sb);\n"
        "\t\tGRespTitleBlink = Bt;\n"
        "\t\tLay(TEXT(\"H4R_respawn_title_glow\"), 404.5f, 140.f, 1091.f, 377.f, FLinearColor(Kc.R, Kc.G, Kc.B, Kti * Gt), Sc);\n")
L = rep(L,
        "\t\tconst float Bs = FMath::Max(0.2f, XGearCCCfg::Resp4BlinkSec()), Bm = FMath::Clamp(XGearCCCfg::Resp4BlinkMin(), 0.f, 1.f);\n"
        "\t\tconst float Bl = Bm + (1.f - Bm) * (0.5f + 0.5f * FMath::Cos(UE_TWO_PI * FMath::Max(0.f, T - 0.89f) / Bs));\n",
        "\t\tconst float Bs = FMath::Max(0.2f, XGearCCCfg::Resp4BlinkSec()), Bm = FMath::Clamp(GXGearCCResp4SubBlinkMin, 0.f, 1.f);   // 🔴 HUD4e: 下段は前のまま 0.35（見出しの 0.20 と口を分けた）\n"
        "\t\tconst float Bl = Bm + (1.f - Bm) * ((GXGearCCResp4BlinkAt >= 0.f) ? FMath::Clamp(GXGearCCResp4BlinkAt, 0.f, 1.f) : (0.5f + 0.5f * FMath::Cos(UE_TWO_PI * FMath::Max(0.f, T - 0.89f) / Bs)));\n")
L = rep(L, "点滅 下段 %.2f 秒・最も暗い %.2f・見出し %.2f 秒（今 %.2f）", "点滅 下段 %.2f 秒（最も暗い %.2f）・見出し %.2f 秒（最も暗い %.2f・今 %.2f・光のにじみ %.2f 倍・振れ %.2f）")
L = rep(L, "XGearCCCfg::Resp4BlinkSec(), XGearCCCfg::Resp4BlinkMin(), GXGearCCResp4BlinkPeriod, GRespTitleBlink,",
        "XGearCCCfg::Resp4BlinkSec(), GXGearCCResp4SubBlinkMin, GXGearCCResp4BlinkPeriod, XGearCCCfg::Resp4BlinkMin(), GRespTitleBlink, GXGearCCResp4GlowK, GXGearCCResp4GlowSwing,")

# ─── 5 サブ拠点の印 ───
L = rep(L,
        "\t\tauto Mark = [&](float Xc, float Sz, int8 OwnS, int8 Cap, float Pg, bool bContest)\n\t\t{\n\t\t\tconst bool bB = OwnS >= 0 && XGearCCCfg::TeamIsBlue(OwnS, Mine);\n",
        "\t\tauto Mark = [&](float Xc, float Sz, int8 OwnS, int8 Cap, float Pg, bool bContest, bool bSub)\n\t\t{\n"
        "\t\t\tconst float Ym = Yc + (bSub ? GXGearCCH4SubMarkDY * H / 1080.f : 0.f), Ks = bSub ? FMath::Max(0.1f, GXGearCCH4SubMarkK) : 1.f;   // 🔴 HUD4e: サブ拠点 = 0.8 倍・上へ 6 px（1080p）・コアは前のまま\n"
        "\t\t\tconst bool bB = OwnS >= 0 && XGearCCCfg::TeamIsBlue(OwnS, Mine);\n")
L = rep(L, "\t\t\tfloat Rr = Sz * 0.31f;\n", "\t\t\tfloat Rr = Sz * Ks * 0.31f;\n")
L = rep(L, "const float Kh = H / 1080.f, R = XGearCCCfg::Hud4MarkPx() * Kh * 0.5f;", "const float Kh = H / 1080.f, R = XGearCCCfg::Hud4MarkPx() * Kh * 0.5f * Ks;")
L = rep(L, "auto Lay = [&](const TCHAR* Id, const FLinearColor& Tc) { LTex(Xc - Bx * 0.5f, Yc - Bx * 0.5f, Bx, Bx, Id, Tc); };",
        "auto Lay = [&](const TCHAR* Id, const FLinearColor& Tc) { LTex(Xc - Bx * 0.5f, Ym - Bx * 0.5f, Bx, Bx, Id, Tc); };")
L = rep(L, "\t\t\tconst float D = Sz * 0.87f, Dh = D * H4H[Ix] / FMath::Max(1.f, H4W[Ix]);\n\t\t\tLTex(Xc - D * 0.5f, Yc - Dh * 0.5f, D, Dh, Nm);",
        "\t\t\tconst float D = Sz * Ks * 0.87f, Dh = D * H4H[Ix] / FMath::Max(1.f, H4W[Ix]);\n\t\t\tLTex(Xc - D * 0.5f, Ym - Dh * 0.5f, D, Dh, Nm);")
L = rep(L,
        "\t\t\tif (bContest) { const float Pu = 0.55f + 0.45f * (0.5f + 0.5f * FMath::Sin(Rt * 7.f)); H3Arc(Xc, Yc, Rr, 1.f, FLinearColor(Amber.R, Amber.G, Amber.B, Pu), 2.f * U); }\n"
        "\t\t\telse if (Cap >= 0 && OwnS != Cap && Pg > 0.f) { const FLinearColor Cc = XGearCCCfg::Hud4TeamColor(Cap, Mine); H3Arc(Xc, Yc, Rr, Pg, FLinearColor(Cc.R, Cc.G, Cc.B, 0.98f), 2.f * U); }\n"
        "\t\t};\n\t\tconst int8 S0 = bMock",
        "\t\t\tif (bContest) { const float Pu = 0.55f + 0.45f * (0.5f + 0.5f * FMath::Sin(Rt * 7.f)); H3Arc(Xc, Ym, Rr, 1.f, FLinearColor(Amber.R, Amber.G, Amber.B, Pu), 2.f * U); }\n"
        "\t\t\telse if (Cap >= 0 && OwnS != Cap && Pg > 0.f) { const FLinearColor Cc = XGearCCCfg::Hud4TeamColor(Cap, Mine); H3Arc(Xc, Ym, Rr, Pg, FLinearColor(Cc.R, Cc.G, Cc.B, 0.98f), 2.f * U); }\n"
        "\t\t};\n\t\tconst int8 S0 = bMock")
L = rep(L, "Mark(Cx - 60.f * U, 68.f * U, S0, bMock ? int8(-1) : G->SubCapTeam0, G->SubProgress0, false);",
        "Mark(Cx - 60.f * U, 68.f * U, S0, bMock ? int8(-1) : G->SubCapTeam0, G->SubProgress0, false, true);")
L = rep(L, "Mark(Cx, 76.f * U, C0, bMock ? int8(-1) : G->CoreCapTeam, G->CoreProgress, !bMock && G->bCoreContested);",
        "Mark(Cx, 76.f * U, C0, bMock ? int8(-1) : G->CoreCapTeam, G->CoreProgress, bMock ? (GXGearCCH4CapMockC != 0) : G->bCoreContested, false);   // 🔴 HUD4e: 見本の場面の争奪中 = 撮る口")
L = rep(L, "Mark(Cx + 60.f * U, 68.f * U, S1, bMock ? int8(-1) : G->SubCapTeam1, G->SubProgress1, false);",
        "Mark(Cx + 60.f * U, 68.f * U, S1, bMock ? int8(-1) : G->SubCapTeam1, G->SubProgress1, false, true);")

# ─── 6 制圧の棒 ───
L = rep(L, "\t\tif (bMock) { Km = 0.62f; Kt = 0.38f; }\n",
        "\t\tif (bMock) { Km = 0.62f; Kt = 0.38f; if (GXGearCCH4CapMockK >= 0.f) { Km = FMath::Clamp(GXGearCCH4CapMockK, 0.f, 1.f); Kt = 1.f - Km; } }   // 🔴 HUD4e: 撮る口\n")
L = rep(L, "\t\tH4Trap(Canvas, Fx1, Fy, Fw1, Fh, Sl, 1.f, 1.f, FLinearColor(0.f, 0.f, 0.02f, 0.40f));\n",
        "\t\tconst bool bCapCont = bMock ? (GXGearCCH4CapMockC != 0) : G->bCoreContested;\n"
        "\t\tif (GXGearCCH4CapClip == 0)   // 前（xgear.CCH4CapClip 0）= 台形の中身・金の線は棒の外の上下・玉は丸のまま（尖った端と節の上まで出る）\n"
        "\t\t{\n"
        "\t\tH4Trap(Canvas, Fx1, Fy, Fw1, Fh, Sl, 1.f, 1.f, FLinearColor(0.f, 0.f, 0.02f, 0.40f));\n")
L = rep(L, "\t\t\tH4Dot(Xk, FyC, 8.f * U, FLinearColor(1.f, 1.f, 1.f, 0.97f));\n\t\t}\n",
        "\t\t\tH4Dot(Xk, FyC, 8.f * U, FLinearColor(1.f, 1.f, 1.f, 0.97f));\n\t\t}\n"
        "\t\t}\n"
        "\t\telse\n"
        "\t\t{\n"
        "\t\t\t// 🔴 HUD4e（Ric 2026-12-16・docs/94 §2.23）: 中身の色の棒・争奪中の金の線・白い玉を、枠の内の形（線の内の縁から 1.5 px〔1080p〕内・尖った端は枠の 45°）で切る。\n"
        "\t\t\t//    枠の内の縁 = 生成物 H4_CAP_Hex（絵の画素）を部品の置き方（左右の端 70 画素は伸ばさない）で画面へ写す。1 画素の行で描く（行の端の画素は覆う割合で薄く）\n"
        "\t\t\tconst FH4Hex Hx(Fx - GxL * Sc, Y0, Fw + (GxL + GxR) * Sc, Tw, Sc, H4_CAP_Hex, 1.5f * H / 1080.f);\n"
        "\t\t\tconst int32 R0 = Hx.Row0(), R1 = Hx.Row1();\n"
        "\t\t\tconst float SpL = Hx.SpanL(), SpW = Hx.SpanR() - Hx.SpanL(), ShL = Hx.ShL(), ShR = Hx.ShR();\n"
        "\t\t\tconst float Xk = SpL + SpW * Km, Xe = SpL + SpW * (1.f - Kt);   // 玉 = 自チームの中身の右の端 / 相手の中身の左の端（中身の 0〜100 % = 左の先〜右の先）\n"
        "\t\t\tconst FLinearColor Gc(0.f, 0.f, 0.02f, 0.40f), Mc(CM.R, CM.G, CM.B, 0.96f), Tc(CT.R, CT.G, CT.B, 0.96f);\n"
        "\t\t\tfor (int32 y = R0; y < R1; ++y)\n"
        "\t\t\t{\n"
        "\t\t\t\tfloat L, R;\n"
        "\t\t\t\tHx.Span(float(y) + 0.5f, L, R);\n"
        "\t\t\t\tH4RowAA(Canvas, L, R, y, Gc);\n"
        "\t\t\t\tif (Km > 0.002f) { H4RowAA(Canvas, L, FMath::Min(R, Xk), y, Mc); }\n"
        "\t\t\t\tif (Kt > 0.002f) { H4RowAA(Canvas, FMath::Max(L, Xe), R, y, Tc); }\n"
        "\t\t\t}\n"
        "\t\t\t{\n"
        "\t\t\t\t// 色の流れ = 玉の側の 8 本の縦の帯（白を 0 → 0.38）= 肩の内（全部の行が満ちる所）だけ\n"
        "\t\t\t\tconst int32 Ng = 8;\n"
        "\t\t\t\tconst float Gm = FMath::Min(SpW * 0.30f, Xk - ShL), Gt = FMath::Min(SpW * 0.30f, ShR - Xe), Yb = float(R0), Hb = float(R1 - R0);\n"
        "\t\t\t\tfor (int32 j = 0; j < Ng; ++j)\n"
        "\t\t\t\t{\n"
        "\t\t\t\t\tconst float A = 0.38f * FMath::Pow((float(j) + 1.f) / float(Ng), 1.5f);   // j = 0 が玉から遠い\n"
        "\t\t\t\t\tif (Gm > 2.f && Km > 0.002f) { const float A0 = Xk - Gm + Gm * float(j) / float(Ng), A1 = FMath::Min(A0 + Gm / float(Ng), ShR); if (A1 > A0) { LTile(Canvas, A0, Yb, A1 - A0, Hb, FLinearColor(1.f, 1.f, 1.f, A)); } }\n"
        "\t\t\t\t\tif (Gt > 2.f && Kt > 0.002f) { const float A1 = Xe + Gt - Gt * float(j) / float(Ng), A0 = FMath::Max(A1 - Gt / float(Ng), ShL); if (A1 > A0) { LTile(Canvas, A0, Yb, A1 - A0, Hb, FLinearColor(1.f, 1.f, 1.f, A)); } }\n"
        "\t\t\t\t}\n"
        "\t\t\t}\n"
        "\t\t\tif (bCapCont)\n"
        "\t\t\t{\n"
        "\t\t\t\t// 争奪中の金の線 = 内の形の上と下の 2 px（1080p）の行（前 = 棒の外の上下 = 尖った端の先まで出た）\n"
        "\t\t\t\tconst float Pu = 0.55f + 0.45f * (0.5f + 0.5f * FMath::Sin(Rt * 7.f));\n"
        "\t\t\t\tconst FLinearColor Ac(Amber.R, Amber.G, Amber.B, Pu);\n"
        "\t\t\t\tconst int32 Gn = FMath::Max(1, FMath::RoundToInt(2.f * H / 1080.f));\n"
        "\t\t\t\tfor (int32 y = R0; y < R1; ++y)\n"
        "\t\t\t\t{\n"
        "\t\t\t\t\tif (y >= R0 + Gn && y < R1 - Gn) { continue; }\n"
        "\t\t\t\t\tfloat L, R;\n"
        "\t\t\t\t\tHx.Span(float(y) + 0.5f, L, R);\n"
        "\t\t\t\t\tH4RowAA(Canvas, L, R, y, Ac);\n"
        "\t\t\t\t}\n"
        "\t\t\t}\n"
        "\t\t\tif (Km > 0.005f && Km < 0.995f)\n"
        "\t\t\t{\n"
        "\t\t\t\t// 境 = 白い丸い玉 + 淡い光 2 重（大きさは前のまま）を内の形で切る\n"
        "\t\t\t\tauto Dot = [&](float Rr, const FLinearColor& Cd)\n"
        "\t\t\t\t{\n"
        "\t\t\t\t\tfor (int32 y = R0; y < R1; ++y)\n"
        "\t\t\t\t\t{\n"
        "\t\t\t\t\t\tconst float Yy = float(y) + 0.5f, Dy = Yy - Hx.Yc;\n"
        "\t\t\t\t\t\tif (FMath::Abs(Dy) >= Rr) { continue; }\n"
        "\t\t\t\t\t\tconst float Hw = FMath::Sqrt(Rr * Rr - Dy * Dy);\n"
        "\t\t\t\t\t\tfloat L, R;\n"
        "\t\t\t\t\t\tHx.Span(Yy, L, R);\n"
        "\t\t\t\t\t\tH4RowAA(Canvas, FMath::Max(Xk - Hw, L), FMath::Min(Xk + Hw, R), y, Cd);\n"
        "\t\t\t\t\t}\n"
        "\t\t\t\t};\n"
        "\t\t\t\tDot(14.f * U, FLinearColor(1.f, 1.f, 1.f, 0.08f));\n"
        "\t\t\t\tDot(10.5f * U, FLinearColor(1.f, 1.f, 1.f, 0.18f));\n"
        "\t\t\t\tDot(8.f * U, FLinearColor(1.f, 1.f, 1.f, 0.97f));\n"
        "\t\t\t}\n"
        "\t\t}\n")
L = rep(L, "\t\tif (!bMock && G->bCoreContested)\n\t\t{\n\t\t\tconst float Pu = 0.55f + 0.45f * (0.5f + 0.5f * FMath::Sin(Rt * 7.f));\n\t\t\tconst FLinearColor Ac(Amber.R, Amber.G, Amber.B, Pu);\n\t\t\tLLine(Canvas, Fx1, Fy - 2.f,",
        "\t\tif (GXGearCCH4CapClip == 0 && bCapCont)   // 🔴 HUD4e: 前の金の線（棒の外の上下）= 口 0 の時だけ\n\t\t{\n\t\t\tconst float Pu = 0.55f + 0.45f * (0.5f + 0.5f * FMath::Sin(Rt * 7.f));\n\t\t\tconst FLinearColor Ac(Amber.R, Amber.G, Amber.B, Pu);\n\t\t\tLLine(Canvas, Fx1, Fy - 2.f,")

# ─── 6 ブーストの計器（同じ作り）───
L = rep(L,
        "\t\t\t\tH3Bar(Canvas, Fx, Fy, Fw * Km, Fh, Sl, FillB);\n"
        "\t\t\t\tfor (int32 Sg = 1; Sg < 6; ++Sg) { const float Xs = Fx + Fw * float(Sg) / 6.f; LLine(Canvas, Xs + Sl * 0.5f, Fy - 1.f, Xs - Sl * 0.5f, Fy + Fh + 1.f, FLinearColor(0.f, 0.f, 0.02f, 0.85f * Ae), FMath::Max(1.f, 2.f * U)); }\n"
        "\t\t\t\tconst float Xm = Fx + Fw * Mb->BoostMinStart;\n"
        "\t\t\t\tLLine(Canvas, Xm, Fy - 3.f * U, Xm, Fy + Fh + 3.f * U, FLinearColor(1.f, 1.f, 1.f, 0.7f * Ae), 1.5f);\n",
        "\t\t\t\tif (GH4Live && GXGearCCH4CapClip != 0)\n"
        "\t\t\t\t{\n"
        "\t\t\t\t\t// 🔴 HUD4e: 中身・区切り・始められる所の印を枠（boost_gauge）の内の形で切る（制圧の棒と同じ作り = 前は左右の節の上まで出た）\n"
        "\t\t\t\t\tconst float Sg2 = (13.f * Stb) / 28.f;\n"
        "\t\t\t\t\tconst FH4Hex Hx(Tx + 27.f * Stb - 16.f * Sg2, Ty + 22.f * Stb - 15.f * Sg2, (Tw - 61.f * Stb) + 32.f * Sg2, XGearCCHudPartsGen::H4W[XGearCCHudPartsGen::H4I_boost_gauge], Sg2, XGearCCHudPartsGen::H4_BOOST_Hex, 1.5f * H / 1080.f);\n"
        "\t\t\t\t\tconst int32 R0 = Hx.Row0(), R1 = Hx.Row1();\n"
        "\t\t\t\t\tconst float SpL = Hx.SpanL(), SpW = Hx.SpanR() - Hx.SpanL(), Hr = FMath::Max(1.f, float(R1 - R0) - 2.f), Sh = 0.5f * Hr * 7.6f / 13.f;\n"
        "\t\t\t\t\tfor (int32 y = R0; y < R1 && Km > 0.002f; ++y) { float L, R; Hx.Span(float(y) + 0.5f, L, R); H4RowAA(Canvas, L, FMath::Min(R, SpL + SpW * Km), y, FillB); }\n"
        "\t\t\t\t\tfor (int32 Sg = 1; Sg < 6; ++Sg) { const float Xs = SpL + SpW * float(Sg) / 6.f; LLine(Canvas, Xs + Sh, float(R0) + 1.f, Xs - Sh, float(R1) - 1.f, FLinearColor(0.f, 0.f, 0.02f, 0.85f * Ae), FMath::Max(1.f, 2.f * U)); }\n"
        "\t\t\t\t\tconst float Xm = SpL + SpW * Mb->BoostMinStart;\n"
        "\t\t\t\t\tLLine(Canvas, Xm, float(R0), Xm, float(R1), FLinearColor(1.f, 1.f, 1.f, 0.7f * Ae), 1.5f);\n"
        "\t\t\t\t}\n"
        "\t\t\t\telse\n"
        "\t\t\t\t{\n"
        "\t\t\t\tH3Bar(Canvas, Fx, Fy, Fw * Km, Fh, Sl, FillB);\n"
        "\t\t\t\tfor (int32 Sg = 1; Sg < 6; ++Sg) { const float Xs = Fx + Fw * float(Sg) / 6.f; LLine(Canvas, Xs + Sl * 0.5f, Fy - 1.f, Xs - Sl * 0.5f, Fy + Fh + 1.f, FLinearColor(0.f, 0.f, 0.02f, 0.85f * Ae), FMath::Max(1.f, 2.f * U)); }\n"
        "\t\t\t\tconst float Xm = Fx + Fw * Mb->BoostMinStart;\n"
        "\t\t\t\tLLine(Canvas, Xm, Fy - 3.f * U, Xm, Fy + Fh + 3.f * U, FLinearColor(1.f, 1.f, 1.f, 0.7f * Ae), 1.5f);\n"
        "\t\t\t\t}\n")

# ─── 3 味方の行（シールド + HP）・2 刻み 74・等倍 ───
L = rep(L, "\tstruct FRowA { FString Name; int32 Role; float K; bool bDead; };\n", "\tstruct FRowA { FString Name; int32 Role; float K; bool bDead; float Ks; };   // 🔴 HUD4e: Ks = シールドの残り\n")
L = rep(L, "\tif (bMock) { for (const FH4MockAlly& A : H4MockAllies) { Rows.Add({ FString(A.Name), A.Role, A.Hp, false }); } }\n",
        "\tif (bMock)\n\t{\n"
        "\t\tstatic const float MockSh[4] = { 1.f, 0.5f, 0.f, 0.7f };   // 🔴 HUD4e: 見本のシールド（満タン・半分・0・7 割）\n"
        "\t\tint32 Im = 0;\n"
        "\t\tfor (const FH4MockAlly& A : H4MockAllies)\n\t\t{\n"
        "\t\t\tRows.Add({ FString(A.Name), A.Role, GXGearCCHudMockAllyHp >= 0.f ? FMath::Clamp(GXGearCCHudMockAllyHp, 0.f, 1.f) : A.Hp, false, GXGearCCHudMockShield >= 0.f ? FMath::Clamp(GXGearCCHudMockShield, 0.f, 1.f) : MockSh[FMath::Min(Im, 3)] });\n"
        "\t\t\t++Im;\n"
        "\t\t}\n\t}\n")
L = rep(L, "Hp >= 0 ? FMath::Clamp(float(Hp) / FMath::Max(1.f, A->MaxHP), 0.f, 1.f) : 0.f, A->bDead });",
        "Hp >= 0 ? FMath::Clamp(float(Hp) / FMath::Max(1.f, A->MaxHP), 0.f, 1.f) : 0.f, A->bDead, H4ShieldOf(A) });   // 🔴 HUD4e: シールド = 自分の板と同じ元（今は 0）")
L = rep(L,
        "\tconst float S = 0.765f * U, X0 = 14.f * U - 9.f * S, Y0 = 36.7f * U - 13.f * S;\n"
        "\tauto RowAt = [&](const FRowA& R, float Ox, float Oy, const float* Sock, const float* Bar)\n"
        "\t{\n"
        "\t\tconst float Mx = Ox + Sock[0] * S, My = Oy + Sock[1] * S, Mr = Sock[2] * S;\n"
        "\t\tH4Img(H4LogoTeamNm(R.Role, bMineBlue), Mx, My, Mr * 2.f * 0.86f, R.bDead ? 0.45f : 1.f);\n"
        "\t\t++GH4N[2];\n"
        "\t\tconst float Bx0 = Ox + Bar[0] * S, By0 = Oy + Bar[1] * S, Bx1 = Ox + Bar[2] * S, By1 = Oy + Bar[3] * S, Sl = Bar[4] * S;\n",
        "\tfloat S = 0.f, X0 = 0.f, Y0 = 0.f;\n"
        "\tH4AllyFrame(H, S, X0, Y0);   // 🔴 HUD4e: 1080p で等倍（xgear.CCHud4Snap & 1）・左上を整数の画素へ / 前 = 0.765 U\n"
        "\tauto RowAt = [&](const FRowA& R, float Ox, float Oy, const float* Sock, const float* Bar, const float* BarH)\n"
        "\t{\n"
        "\t\tconst float Mx = Ox + Sock[0] * S, My = Oy + Sock[1] * S, Mr = Sock[2] * S;\n"
        "\t\tH4Img(H4LogoTeamNm(R.Role, bMineBlue), Mx, My, Mr * 2.f * 0.86f, R.bDead ? 0.45f : 1.f);\n"
        "\t\t++GH4N[2];\n"
        "\t\tconst float Bx0 = Ox + Bar[0] * S, By0 = Oy + Bar[1] * S, Bx1 = Ox + Bar[2] * S, By1 = Oy + Bar[3] * S, Sl = Bar[4] * S;   // 🔴 HUD4e: 上の棒 = シールド（名前は前と同じくこの上）\n"
        "\t\tconst float Hx0 = Ox + BarH[0] * S, Hy0 = Oy + BarH[1] * S, Hx1 = Ox + BarH[2] * S, Hy1 = Oy + BarH[3] * S, Hsl = BarH[4] * S;   // 下の棒 = HP（高さ = シールドの 2 倍・横幅は同じ）\n")
L = rep(L,
        "\t\tH3Bar(Canvas, Bx0, By0, Fw, Fh, Sl, FLinearColor(0.f, 0.f, 0.02f, 0.50f));\n"
        "\t\tif (R.bDead) { if (HasPart(TEXT(\"H3_destroyed_glyph\"))) { const float Gs = 30.f * U; LTex(Bx1 - Gs * 0.9f, By0 - 14.f * S - Gs * 0.5f, Gs * 110.f / 104.f, Gs, TEXT(\"H3_destroyed_glyph\"), FLinearColor(1.f, 1.f, 1.f, 0.9f)); } }\n"
        "\t\telse { H3Bar(Canvas, Bx0, By0, Fw * R.K, Fh, Sl, R.K > 0.25f ? FLinearColor(CM.R, CM.G, CM.B, 0.96f) : FLinearColor(1.f, 0.38f, 0.32f, 0.96f)); }\n",
        "\t\tconst float Hfw = (Hx1 - Hx0) - Hsl, Hfh = Hy1 - Hy0;\n"
        "\t\tH3Bar(Canvas, Bx0, By0, Fw, Fh, Sl, FLinearColor(0.f, 0.f, 0.02f, 0.50f));   // 空の所 = 暗い溝（シールド）\n"
        "\t\tH3Bar(Canvas, Hx0, Hy0, Hfw, Hfh, Hsl, FLinearColor(0.f, 0.f, 0.02f, 0.50f));   // 暗い溝（HP）\n"
        "\t\tif (R.bDead) { if (HasPart(TEXT(\"H3_destroyed_glyph\"))) { const float Gs = 30.f * U; LTex(Bx1 - Gs * 0.9f, By0 - 14.f * S - Gs * 0.5f, Gs * 110.f / 104.f, Gs, TEXT(\"H3_destroyed_glyph\"), FLinearColor(1.f, 1.f, 1.f, 0.9f)); } }\n"
        "\t\telse\n"
        "\t\t{\n"
        "\t\t\t// 🔴 HUD4e（一問一答 C = 自分の板と同じ配色）: シールド = チームの色 / HP = 緑（少ない時は自分の板と同じく 0.5 以下 琥珀・0.25 以下 赤）\n"
        "\t\t\tif (R.Ks > 0.002f) { H3Bar(Canvas, Bx0, By0, Fw * R.Ks, Fh, Sl, FLinearColor(CM.R, CM.G, CM.B, 0.96f)); }\n"
        "\t\t\tconst FLinearColor Hc = R.K > 0.5f ? FLinearColor(0.42f, 0.92f, 0.70f, 0.96f) : (R.K > 0.25f ? FLinearColor(1.f, 0.78f, 0.28f, 0.96f) : FLinearColor(1.f, 0.38f, 0.32f, 0.96f));\n"
        "\t\t\tH3Bar(Canvas, Hx0, Hy0, Hfw * R.K, Hfh, Hsl, Hc);\n"
        "\t\t}\n")
L = rep(L,
        "\t\tfor (int32 i = 0; i < 4; ++i) { RowAt(Rows[i], X0, Y0, H4_AL4_Sock[i], H4_AL4_Bars[i]); }\n",
        "\t\tfor (int32 i = 0; i < 4; ++i) { RowAt(Rows[i], X0, Y0, H4_AL4_Sock[i], H4_AL4_Bars[i * 2], H4_AL4_Bars[i * 2 + 1]); }   // 🔴 HUD4e: 行ごとに 上 = シールド・下 = HP\n")
L = rep(L,
        "\t\t// 束と同じ刻み（65 画素）で 1 行ずつ。行の受けの中心 = 束の受けの中心（x 62・y 62.5 + 65 k）\n"
        "\t\tfor (int32 i = 0; i < Rows.Num(); ++i)\n"
        "\t\t{\n"
        "\t\t\tconst float Oy = Y0 + (62.5f + 65.f * float(i) - H4_AR_Sock[0][1]) * S, Ox = X0 + (62.f - H4_AR_Sock[0][0]) * S;\n"
        "\t\t\tH4Part(TEXT(\"ally_row\"), H4I_ally_row, Ox, Oy, S, 1.f, Rows[i].bDead ? 0.55f : 1.f);\n"
        "\t\t\tRowAt(Rows[i], Ox, Oy, H4_AR_Sock[0], H4_AR_Bars[0]);\n"
        "\t\t}\n"
        "\t}\n",
        "\t\t// 🔴 HUD4e: 束と同じ刻み（74 画素 = v3.3 の行の区切り y 102.9 / 176.9 / 250.9 / 324.9）で 1 行ずつ。行の受けの中心 = 束の 1 行目の受けの中心 + 74 k\n"
        "\t\tfor (int32 i = 0; i < Rows.Num(); ++i)\n"
        "\t\t{\n"
        "\t\t\tfloat Oy = Y0 + (H4_AL4_Sock[0][1] + 74.f * float(i) - H4_AR_Sock[0][1]) * S, Ox = X0 + (H4_AL4_Sock[0][0] - H4_AR_Sock[0][0]) * S;\n"
        "\t\t\tif (H4AllySnap()) { Ox = FMath::RoundToFloat(Ox); Oy = FMath::RoundToFloat(Oy); }\n"
        "\t\t\tH4Part(TEXT(\"ally_row\"), H4I_ally_row, Ox, Oy, S, 1.f, Rows[i].bDead ? 0.55f : 1.f);\n"
        "\t\t\tRowAt(Rows[i], Ox, Oy, H4_AR_Sock[0], H4_AR_Bars[0], H4_AR_Bars[1]);\n"
        "\t\t}\n"
        "\t}\n"
        "\t// 🔴 HUD4e: 記録（10 秒に 1 行）= 手元の味方の行の値（網で届いたか = クライアントの記録で読む）\n"
        "\t{\n"
        "\t\tconst float NowL = GetWorld()->GetRealTimeSeconds();\n"
        "\t\tif (NowL < LookH4AllyLogT - 11.f) { LookH4AllyLogT = -99.f; }\n"
        "\t\tif (NowL - LookH4AllyLogT >= 10.f)\n"
        "\t\t{\n"
        "\t\t\tLookH4AllyLogT = NowL;\n"
        "\t\t\tFString Rs;\n"
        "\t\t\tfor (const FRowA& Ra : Rows) { Rs += FString::Printf(TEXT(\" [%s HP %.2f シールド %.2f%s]\"), *Ra.Name, Ra.K, Ra.Ks, Ra.bDead ? TEXT(\" 倒れ\") : TEXT(\"\")); }\n"
        "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-HUD4-ALLY] 味方の行 %d（%s）・倍率 %.3f（等倍の口 %d）・左上 %.1f, %.1f・%s・見本 %d ｜%s\"), Rows.Num(), Rows.Num() == 4 ? TEXT(\"束\") : TEXT(\"1 行ずつ\"), S, GXGearCCHud4Snap, X0, Y0,\n"
        "\t\t\t       GetNetMode() == NM_Client ? TEXT(\"クライアント\") : (GetNetMode() == NM_Standalone ? TEXT(\"1 人\") : TEXT(\"サーバー\")), bMock ? 1 : 0, *Rs);\n"
        "\t\t}\n"
        "\t}\n")

# ─── 2 撃破の札の位置（行が 9 画素高い）───
L = rep(L,
        "\tconst float S = 0.765f * U, Ly0 = 36.7f * U - 13.f * S;\n"
        "\tconst float ListBot = Ly0 + (62.5f + 65.f * float(FMath::Max(NAl, 1) - 1) + 40.f) * S;\n"
        "\tconst float Sf = 0.44f * U, Hd = H4H[H4I_feed_row] * Sf, Wd = 290.f * U, X0 = 14.f * U - 9.f * Sf, Pitch = 36.f * U;\n",
        "\tfloat S = 0.f, Lx0 = 0.f, Ly0 = 0.f;\n"
        "\tH4AllyFrame(H, S, Lx0, Ly0);   // 🔴 HUD4e: 味方の列と同じ倍率と左上\n"
        "\t(void)Lx0;\n"
        "\t// 🔴 HUD4e（v3.3 = 行が 9 画素高い）: 列の下の端 = 束 = 左下のかぎの線（頂点 y 332.4）+ 前と同じ 1.1 / 1 行ずつ = 最後の行の受け + 前と同じ 40 + 行の差 9\n"
        "\tconst float ListBot = Ly0 + ((NAl == 4) ? 333.5f : (H4_AL4_Sock[0][1] + 74.f * float(FMath::Max(NAl, 1) - 1) + 49.f)) * S;\n"
        "\tconst float Sf = 0.44f * U, Hd = H4H[H4I_feed_row] * Sf, Wd = 290.f * U, X0 = 14.f * U - 9.f * Sf, Pitch = 36.f * U + 9.f * Sf;   // 🔴 HUD4e: 行の板が 9 画素高い = 行どうしの間を前と同じに\n")
L = rep(L, "const float Yt = ListBot + 4.f * U + Pitch * float(r), Cy = Yt + 46.f * Sf;",
        "const float Yt = ListBot + 4.f * U + Pitch * float(r), Cy = Yt + 50.5f * Sf;   // 🔴 HUD4e: 板の真ん中が 4.5 画素下（行が 9 画素高い）")

# ─── 2 自分の板の等倍 / 3 シールドの元 ───
L = rep(L, "\tconst float S = 0.91f * U, X0 = 26.f * U - 12.f * S, Y0 = 856.9f * U - 167.f * S;",
        "\tconst bool bSnapP = (GXGearCCHud4Snap & 2) != 0;   // 🔴 HUD4e: 1080p で等倍（前 0.91 U = 1.092 倍）・左上と右の線を整数の画素へ\n"
        "\tconst float S = bSnapP ? H / 1080.f : 0.91f * U;\n"
        "\tfloat X0 = 26.f * U - 12.f * S, Y0 = 856.9f * U - 167.f * S;\n"
        "\tif (bSnapP) { X0 = FMath::RoundToFloat(X0); Y0 = FMath::RoundToFloat(Y0); }")
L = rep(L, "const float XrLine = FMath::Max(X0 + 451.f * S, Xq - Gq);",
        "const float XrLine = bSnapP ? FMath::RoundToFloat(FMath::Max(X0 + 451.f * S, Xq - Gq)) : FMath::Max(X0 + 451.f * S, Xq - Gq);")
L = rep(L, "const float Ks = bMock ? 0.70f : 0.f;", "const float Ks = bMock ? 0.70f : H4ShieldOf(Me);   // 🔴 HUD4e: 味方の行と同じ元")

save("XGearCCHUDLook.cpp", L)
commit()
print("OK h4e fix1")
