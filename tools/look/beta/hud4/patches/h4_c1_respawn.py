# -*- coding: utf-8 -*-
"""HUD4 段 C の差し込み 1（docs/94 §2.17・hud4_respawn の README と layout.json）: リスポーン待ちの画面。
   上の層へ「ぼかし → 暗い板 → 字と輪」を描き（DrawH4Respawn・DrawLookTop の頭 = この後の HUD より先）、残す HUD（上の得点・味方の列・撃破の札・ストア）は
   その後に上の層へ回す（GH4RespTop・すりガラスは板の暗さを足す GH4RespDim）。残さない HUD（自分のパネル・技・地図・照準）は主の一覧 = ぼかしの下。
   口 = xgear.CCResp4（1 = 既定 / 0 = 段 A の輪）・CCResp4BlinkSec（1.6）・CCResp4BlinkMin（0.35）・CCResp4Plate（1 = 板の濃さの倍率）・CCResp4Blur（11 = 1080 の画素）・
   CCResp4MockRun（見本の場面 xgear.CCHudMock 3 の数を 10 → 0 で回す）。見本の場面 3 = REON のジャマーに倒された・残り 7 / 10 秒（ストアは見本の場面 1 と同じ）"""
import io
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

HERE = "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/hud4/patches/"

H = "XGearCCCfg.h"
h = load(H)
h = rep(h, "\tint32 StoreHoldKind();",
        "\t// 🔴 HUD4 段 C（docs/94 §2.17）: リスポーン待ちの画面の口\n"
        "\tint32 Resp4();                      // xgear.CCResp4（1 = 既定 = HUD4 のリスポーン待ちの画面 / 0 = 段 A の輪）\n"
        "\tfloat Resp4BlinkSec();              // xgear.CCResp4BlinkSec（下段の点滅の周期 1.6 秒）\n"
        "\tfloat Resp4BlinkMin();              // xgear.CCResp4BlinkMin（最も暗い時の明るさ 0.35）\n"
        "\tfloat Resp4Plate();                 // xgear.CCResp4Plate（暗い板の濃さの倍率 1 = 絵のまま 0.62〜0.79）\n"
        "\tfloat Resp4Blur();                  // xgear.CCResp4Blur（後ろのぼかし 11 = 1080 の画素の σ・0 = ぼかさない）\n"
        "\tint32 Resp4MockRun();               // xgear.CCResp4MockRun（見本の場面 3 の残り秒 = 0 で 7 秒のまま / 1 で 10 → 0 を回す）\n"
        "\tfloat Resp4Slow();                  // xgear.CCResp4Slow（入り・出・数の替わりの動きを N 倍遅く = 撮る時）\n"
        "\tint32 StoreHoldKind();")
save(H, h)

C = "XGearCCCfg.cpp"
c = load(C)
c = rep(c, "static int32 GXGearCCStoreHoldKind = 2;\n",
        "static int32 GXGearCCResp4 = 1;\n"
        "static FAutoConsoleVariableRef CVarXGearCCResp4(TEXT(\"xgear.CCResp4\"), GXGearCCResp4, TEXT(\"CC HUD4 段 C: 1 = 既定 = リスポーン待ちの画面（倒されました・倒した敵・残り秒の輪・リスポーンします）/ 0 = 段 A の輪だけ\"));\n"
        "static float GXGearCCResp4BlinkSec = 1.6f;\n"
        "static FAutoConsoleVariableRef CVarXGearCCResp4BlinkSec(TEXT(\"xgear.CCResp4BlinkSec\"), GXGearCCResp4BlinkSec, TEXT(\"CC HUD4 段 C: 下段「リスポーンします」の点滅の周期（秒・既定 1.6 = sine で 1 往復）\"));\n"
        "static float GXGearCCResp4BlinkMin = 0.35f;\n"
        "static FAutoConsoleVariableRef CVarXGearCCResp4BlinkMin(TEXT(\"xgear.CCResp4BlinkMin\"), GXGearCCResp4BlinkMin, TEXT(\"CC HUD4 段 C: 点滅の最も暗い時の明るさ（既定 0.35 = 100 % ↔ 35 %）\"));\n"
        "static float GXGearCCResp4Plate = 1.f;\n"
        "static FAutoConsoleVariableRef CVarXGearCCResp4Plate(TEXT(\"xgear.CCResp4Plate\"), GXGearCCResp4Plate, TEXT(\"CC HUD4 段 C: 暗い板の濃さの倍率（既定 1 = 絵のまま = 真ん中 0.62 → 四隅 0.79・0〜1）\"));\n"
        "static float GXGearCCResp4Blur = 11.f;\n"
        "static FAutoConsoleVariableRef CVarXGearCCResp4Blur(TEXT(\"xgear.CCResp4Blur\"), GXGearCCResp4Blur, TEXT(\"CC HUD4 段 C: 後ろのぼかしの強さ（1080 の画面の画素の σ・既定 11・0 = ぼかさない）\"));\n"
        "static int32 GXGearCCResp4MockRun = 0;\n"
        "static FAutoConsoleVariableRef CVarXGearCCResp4MockRun(TEXT(\"xgear.CCResp4MockRun\"), GXGearCCResp4MockRun, TEXT(\"CC HUD4 段 C: 見本の場面（xgear.CCHudMock 3）の残り秒 = 0 で 7 秒のまま / 1 で 10 → 0 を回す（数の替わりと弧の動きを見る）\"));\n"
        "static float GXGearCCResp4Slow = 1.f;\n"
        "static FAutoConsoleVariableRef CVarXGearCCResp4Slow(TEXT(\"xgear.CCResp4Slow\"), GXGearCCResp4Slow, TEXT(\"CC HUD4 段 C: リスポーン待ちの画面の入り・出・数の替わりの動きを N 倍遅く（撮って確かめる・既定 1）\"));\n"
        "static int32 GXGearCCStoreHoldKind = 2;\n")
c = rep(c, "int32 StoreHoldKind() { return GXGearCCStoreHoldKind == 3 ? 3 : 2; }\n",
        "int32 StoreHoldKind() { return GXGearCCStoreHoldKind == 3 ? 3 : 2; }\n"
        "int32 Resp4() { return GXGearCCResp4; }\n"
        "float Resp4BlinkSec() { return GXGearCCResp4BlinkSec; }\n"
        "float Resp4BlinkMin() { return GXGearCCResp4BlinkMin; }\n"
        "float Resp4Plate() { return GXGearCCResp4Plate; }\n"
        "float Resp4Blur() { return GXGearCCResp4Blur; }\n"
        "int32 Resp4MockRun() { return GXGearCCResp4MockRun; }\n"
        "float Resp4Slow() { return GXGearCCResp4Slow; }\n")
save(C, c)

HH = "XGearCCHUD.h"
hh = load(HH)
hh = rep(hh, "\tfloat StoreLogT = -99.f;\n",
         "\tfloat StoreLogT = -99.f;\n"
         "\t// 🔴 HUD4 段 C（docs/94 §2.17）: リスポーン待ちの画面（上の層）\n"
         "\tvoid DrawH4Respawn(class AXGearCCPawn* Me, const class AXGearCCGameState* G);\n"
         "\tfloat RespT0 = -1.f, RespEndT = -1.f, RespNumT = -99.f, RespLogT = -99.f;   // 倒れの始め・出撃の時刻（実時間）・数が替わった時刻\n"
         "\tint32 RespLastN = -1, RespKTeam = -1, RespKRole = -1;\n"
         "\tFString RespKName;\n"
         "\tfloat RespRemKeep = 0.f, RespTotKeep = 0.f;   // 出撃の後の 250 ms に描く控え\n")
save(HH, hh)

L = "XGearCCHUDLook.cpp"
s = load(L)
GD = "\tfloat GH4Dim = 0.f;   // 🔴 HUD4 段 B: R の画面の暗い幕の濃さ（上の層のすりガラス = post buffer は幕の前の画を読む = 板の暗さへ足す）\n"
s = rep(s, GD, GD +
        "\tbool GH4RespTop = false;   // 🔴 HUD4 段 C: リスポーン待ちの画面が出ている = 残す HUD（上の得点・味方の列・撃破の札・ストア）は上の層へ\n"
        "\tfloat GH4RespDim = 0.f;    // その間の残す HUD のすりガラスへ足す暗さ（板の濃さ）\n"
        "\tstruct FDimScope { float Prev; explicit FDimScope(float D) : Prev(GH4Dim) { if (D > 0.f) { GH4Dim = FMath::Max(GH4Dim, D); } } ~FDimScope() { GH4Dim = Prev; } };\n")
s = rep(s, "\tHudListTop.Reset();   // 🔴 HUD4 段 B: 上の層\n", "\tHudListTop.Reset();   // 🔴 HUD4 段 B: 上の層\n\tGH4RespTop = false;   // 🔴 HUD4 段 C\n\tGH4RespDim = 0.f;\n")
s = rep(s, "{ DrawH4Top(Me, G); }", "{ DrawH4Respawn(Me, G); DrawH4Top(Me, G); }")
for head in ("void AXGearCCHUD::DrawH4Top(AXGearCCPawn* Me, const AXGearCCGameState* G)\n{\n",
             "void AXGearCCHUD::DrawH4Allies(AXGearCCPawn* Me, const AXGearCCGameState* G)\n{\n",
             "int32 AXGearCCHUD::DrawH4Feed(AXGearCCPawn* Me, const AXGearCCGameState* G)\n{\n"):
    s = rep(s, head, head + "\tFTopLayer TlResp(GH4RespTop ? &HudListTop : nullptr);   // 🔴 HUD4 段 C: リスポーン待ちの間は上の層（暗い板の上）\n\tFDimScope DsResp(GH4RespTop ? GH4RespDim : 0.f);\n")
s = rep(s, "\tif (Mock == 1) { Bal = 650; Rate = 50; Sel = 1; }", "\tif (Mock == 1 || Mock >= 3) { Bal = 650; Rate = 50; Sel = 1; }   // 3・4 = リスポーン待ちの見本の場面（ストアは 1 と同じ）")
s = rep(s, "\tFXGearCCHudList* const PrevGL = GL;\n\tif (bOpen && GL)", "\tFXGearCCHudList* const PrevGL = GL;\n\tconst float PrevDim = GH4Dim;\n\tif (bOpen && GL)")
s = rep(s, "\t\tGH4Dim = 0.6f;   // すりガラス（post buffer）の板は写した試合の画を読む = 幕の暗さを板の暗さに足す\n",
        "\t\tGH4Dim = FMath::Max(GH4Dim, 0.6f);   // すりガラス（post buffer）の板は写した試合の画を読む = 幕の暗さを板の暗さに足す\n")
s = rep(s, "\tGL = PrevGL;\n\tGH4Dim = 0.f;\n", "\tGL = PrevGL;\n\tGH4Dim = PrevDim;\n")
s = rep(s, "\t\tif (XGearCCCfg::Hud3Live()) { DrawH3Respawn(Me, G, RemR); }",
        "\t\tif (XGearCCCfg::Hud3Live() && !GH4RespTop) { DrawH3Respawn(Me, G, RemR); }   // 🔴 HUD4 段 C: リスポーン待ちの画面が出ている間は段 A の輪を描かない")
NEWF = io.open(HERE + "h4_c1_respawn.cpp.txt", encoding="utf-8").read().replace("\r\n", "\n")
s = rep(s, "void AXGearCCHUD::H4PostSync()\n", NEWF + "void AXGearCCHUD::H4PostSync()\n")
save(L, s)
commit()
print("OK c1 respawn")
