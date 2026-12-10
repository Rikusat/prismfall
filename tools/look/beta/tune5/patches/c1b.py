# -*- coding: utf-8 -*-
# docs/100 §7.1 段 A（c1a の続き）: 焼き込みの青と赤 + 塗り直しの残り。
#   盤面: 焼いた線 GLOW_A / B・床 BASE_A / B = 青のチームが B の試合は A ↔ B の材を入れ替えて当てる（材は色だけが違う = 18_build_cc_kit.py）
#   効果: 材の表（MPC の TeamAlly・TeamFoe）を、色の決めが変わった時にすぐ書く
#   HUD: 部品の絵（照準・印・棒）= 青で描くチームなら青の絵 / 得点の帯 U81 = 自チームが赤の時は左右を鏡に描く（左 = 自チーム）/ 確認部屋の字
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches"))
import tp  # noqa: E402

NL, T = tp.NL, tp.TAB

# ---------------- Vfx ----------------
vh = tp.load("XGearCCVfx.h")
vh = tp.ins_after(vh, "float ExpKLast();", [
    "void ForceTeamColors();           // 🔴 docs/100 §7.1: チームの色の決めが変わった = 材の表（TeamAlly・TeamFoe）を次に書く時に間引かない",
])
tp.save("XGearCCVfx.h", vh)
vc = tp.load("XGearCCVfx.cpp")
vc = tp.ins_after(vc, "float ExpKLast() { return GExpKCached; }", [
    "void ForceTeamColors() { LastMpc = -100.f; }   // 🔴 docs/100 §7.1",
])
# 書く側: 効果を生む時だけでなく、色が変わった次のフレームにも書けるように公開の口から呼ぶ（BoardView が呼ぶ）
vc = tp.ins_after(vc, "void ForceTeamColors() { LastMpc = -100.f; }", [
    "void PushTeamColorsNow(UWorld* W) { if (W && On(W)) { LastMpc = -100.f; PushTeamColors(W); } }",
])
tp.save("XGearCCVfx.cpp", vc)
vh = tp.load("XGearCCVfx.h")
vh = tp.ins_after(vh, "void ForceTeamColors();", [
    "void PushTeamColorsNow(class UWorld* W);   // 同上・今すぐ書く（描く所だけ）",
])
tp.save("XGearCCVfx.h", vh)

# ---------------- BoardView ----------------
v = tp.load("XGearCCBoardView.cpp")
v = tp.ins_after(v, "#include \"Misc/Paths.h\"", ["#include \"XGearCCVfx.h\"   // docs/100 §7.1: 効果の材の表（チームの色）を塗り直す"], nth=0)
v = tp.rep(v, T * 2 + "XGearCCVfx::ForceTeamColors();", T * 2 + "XGearCCVfx::PushTeamColorsNow(GetWorld());")
# 類の材の入れ替え
a = T * 2 + "if (Cls.IsEmpty()) { continue; }" + NL + T * 2 + "UStaticMeshComponent* C = It->GetStaticMeshComponent();"
b = (T * 2 + "if (Cls.IsEmpty()) { continue; }" + NL +
     T * 2 + "// 🔴 docs/100 §7.1: チームの色を焼いた類（線 GLOW_A / B・床 BASE_A / B = A が青・B が赤）。青のチーム = B の試合は、相手の類の材を当てる（形と置き場はそのまま・色だけ入れ替わる）" + NL +
     T * 2 + "const bool bTeamCls = Cls == TEXT(\"GLOW_A\") || Cls == TEXT(\"GLOW_B\") || Cls == TEXT(\"BASE_A\") || Cls == TEXT(\"BASE_B\");" + NL +
     T * 2 + "const FString ClsT = (bTeamCls && XGearCCCfg::BoardSwapAB()) ? (Cls.LeftChop(1) + (Cls.EndsWith(TEXT(\"A\")) ? TEXT(\"B\") : TEXT(\"A\"))) : Cls;" + NL +
     T * 2 + "UStaticMeshComponent* C = It->GetStaticMeshComponent();")
v = tp.rep(v, a, b)
v = tp.rep(v, "const FString N = FString::Printf(TEXT(\"M_CCK_%s_%s_LB\"), **BoardName, *Cls);", "const FString N = FString::Printf(TEXT(\"M_CCK_%s_%s_LB\"), **BoardName, *ClsT);   // docs/100 §7.1: 床 BASE_A / B は入れ替えた類の材")
a = T * 2 + "if (!Use) { ++NOrig; }"
b = (T * 2 + "if (!Use && bTeamCls && ClsT != Cls && BoardName)" + NL + T * 2 + "{" + NL +
     T * 3 + "// docs/100 §7.1: 入れ替えた類の元の材（M_CCK_<盤面>_<類>）。無ければ元の材のまま（🔴 を 1 回）" + NL +
     T * 3 + "const FString Ns = FString::Printf(TEXT(\"M_CCK_%s_%s\"), **BoardName, *ClsT);" + NL +
     T * 3 + "Use = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT(\"/Game/XGear/CC/KitMaterials/%s.%s\"), *Ns, *Ns));" + NL +
     T * 3 + "static bool bSwapMissSaid = false;" + NL +
     T * 3 + "if (!Use && !bSwapMissSaid) { bSwapMissSaid = true; UE_LOG(LogTemp, Error, TEXT(\"[CC-LOOK] 🔴 チームの色の入れ替えの材が無い: %s → この類は焼いた色のまま\"), *Ns); }" + NL +
     T * 2 + "}" + NL +
     a)
v = tp.rep(v, a, b)
tp.save("XGearCCBoardView.cpp", v)

# ---------------- HUD ----------------
s = tp.load("XGearCCHUD.cpp")
a = T + "const int32 Rel = (Team == LocalTeam) ? 0 : 1;               // 画面の色の決まり（自分のチーム = 青・相手 = 赤）"
s = tp.rep(s, a, T + "const int32 Rel = XGearCCCfg::TeamIsBlue(Team, LocalTeam) ? 0 : 1;   // 🔴 docs/100 §7.1: 画面の色の決まり（既定 = 実際のチームの色 = 青のチームなら青の絵 / 相対色の口 = 自分のチーム = 青）")
s = tp.ins_after(s, T + "XGearCCFlow::TickMenuFps(GetWorld());", [
    "XGearCCCfg::SyncBlueTeam(GetWorld());   // 🔴 docs/100 §7.1: 青のチームの番号（サーバーが配る）を写す",
])
s = tp.rep(s, "Put(FString::Printf(TEXT(\"チーム色: 自分 = %s / 相手 = 赤\"), BlueCands[XGearCCCfg::BlueCandIdx()].Name), Txt);",
           "Put(FString::Printf(TEXT(\"チーム色（%s）: 青 = チーム %s〔%s〕/ 赤 = チーム %s ｜ 自チーム = %s ｜ 口 xgear.CCTeamColor（0 ランダム・1 自チーム青・2 自チーム赤）\"), XGearCCCfg::TeamColorAbs() ? TEXT(\"実際の色\") : TEXT(\"相対色\"),"
           " XGearCCCfg::ColorTeam(GetWorld()) == 0 ? TEXT(\"A\") : TEXT(\"B\"), BlueCands[XGearCCCfg::BlueCandIdx()].Name, XGearCCCfg::ColorTeam(GetWorld()) == 0 ? TEXT(\"B\") : TEXT(\"A\"),"
           " XGearCCCfg::TeamIsBlue(Me->Team, Me->Team) ? TEXT(\"青\") : TEXT(\"赤\")), Txt);")
tp.save("XGearCCHUD.cpp", s)

# ---------------- HUDLook: 得点の帯 U81 を鏡に ----------------
k = tp.load("XGearCCHUDLook.cpp")
k = tp.ins_before(k, T + "void LPart(const TCHAR* Id, int32 Bit, float X, float Y, float Wd, float Hd, const float Box[4], float Alpha = 1.f, float Bright = 1.f, float InK = -1.f, float Grow = 1.f)", [
    "bool GLMirrorNext = false;   // 🔴 docs/100 §7.1: 次の LPart を左右の鏡で描く（得点の帯 U81 = 左が青・右が赤の絵 → 自チームが赤の時は左 = 赤）",
], rel=0)
a = (T * 2 + "FXGearCCHudPlate P; P.Pos = FVector2f(X - Box[0] * Sx, Y - Box[1] * Sy); P.Size = FVector2f(Sx, Sy); P.Style = 7; P.Axis = -1; P.Tex = FName(Id);")
b = (T * 2 + "const bool bMir = GLMirrorNext; GLMirrorNext = false;" + NL +
     T * 2 + "FXGearCCHudPlate P; P.Pos = FVector2f(X - (bMir ? (1.f - Box[2]) : Box[0]) * Sx, Y - Box[1] * Sy); P.Size = FVector2f(Sx, Sy); P.Style = 7; P.Axis = -1; P.Tex = FName(Id); P.bMirrorX = bMir;")
k = tp.rep(k, a, b)
a = T * 2 + "LPart(TEXT(\"U81\"), 1, W * 0.330f, 0.f, W * 0.340f, Hb, U81_Box);"
b = (T * 2 + "GLMirrorNext = !XGearCCCfg::TeamIsBlue(Mine, Mine);   // 🔴 docs/100 §7.1: 得点は自チームをいつも左・色は自チームの色 = 自チームが赤なら絵を鏡に（左 = 赤・右 = 青）" + NL + a)
k = tp.rep(k, a, b)
tp.save("XGearCCHUDLook.cpp", k)

w = tp.load("XGearCCHudWidget.h")
w = tp.rep(w, T + "float Angle = 0.f;                        // Style 2・4: 回す角（ラジアン・時計回り）",
           T + "float Angle = 0.f;                        // Style 2・4: 回す角（ラジアン・時計回り）" + NL +
           T + "bool bMirrorX = false;                    // Style 7（伸ばさない板）: 左右の鏡で描く（docs/100 §7.1 = 得点の帯）")
tp.save("XGearCCHudWidget.h", w)
wc = tp.load("XGearCCHudWidget.cpp")
a = (T * 4 + "Br.DrawAs = ESlateBrushDrawType::Image;" + NL + T * 4 + "Br.Margin = FMargin(0.f);" + NL +
     T * 4 + "FSlateDrawElement::MakeBox(Out, L, Pg, &Br, ESlateDrawEffect::None, FLinearColor::White);" + NL + T * 3 + "}" + NL + T * 3 + "continue;")
b = (T * 4 + "Br.DrawAs = ESlateBrushDrawType::Image;" + NL + T * 4 + "Br.Margin = FMargin(0.f);" + NL +
     T * 4 + "Br.Mirroring = P.bMirrorX ? ESlateBrushMirrorType::Horizontal : ESlateBrushMirrorType::NoMirror;   // docs/100 §7.1" + NL +
     T * 4 + "FSlateDrawElement::MakeBox(Out, L, Pg, &Br, ESlateDrawEffect::None, FLinearColor::White);" + NL +
     T * 4 + "Br.Mirroring = ESlateBrushMirrorType::NoMirror;" + NL + T * 3 + "}" + NL + T * 3 + "continue;")
wc = tp.rep(wc, a, b)
tp.save("XGearCCHudWidget.cpp", wc)
tp.commit()
