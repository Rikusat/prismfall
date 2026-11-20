# -*- coding: utf-8 -*-
"""p156 — 段 6 b（docs/92 §8）: HUD の UMG の版（xgear.CCHudLook 2）への繋ぎ。
   本体 = XGearCCHudWidget.{h,cpp}（描くだけ）・XGearCCHUDLook.cpp（並び・描く一覧を埋める）。ここは AXGearCCHUD の側の差し込み:
     - 1 フレームの枠（LookFrameBegin / LookFrameEnd）= DrawHUD のどの出口でも閉じる。
     - Canvas に直に描いていた字のうち、新しい見えの物（名札・役の字・当たりの数・撃破・撃破の列）を一覧へ（にじまない字）。
     - 枚の口 = 4 つの見え（a_ = 最初 / b_ = 直に描く版 / d_ = UMG の版 / c_ = HUD なし）。
   py -3 -X utf8 tools/look/cc_final/p156_hud_umg.py"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def load(name):
    p = os.path.join(X, name)
    raw = open(p, "rb").read()
    return p, (b"\r\n" in raw), raw.decode("utf-8").replace("\r\n", "\n")


def rep(s, a, b, name):
    if s.count(a) != 1:
        raise SystemExit("🔴 %s: 錨が %d 個: %s" % (name, s.count(a), a[:90]))
    return s.replace(a, b)


def main():
    jobs = []
    # ---- HUD.h ----
    p, crlf, s = load("XGearCCHUD.h")
    if "LookFrameBegin" in s:
        print("もう当たっている")
        return 0
    s = rep(s, '#include "XGearCCHUD.generated.h"\n', '#include "XGearCCHudWidget.h"   // 段 6 b: 描く一覧（板・字・線）\n#include "XGearCCHUD.generated.h"\n', "HUD.h")
    s = rep(s, "\tuint8 LookSeenPhase = 255;\n",
            "\t// 🔴 段 6 b（docs/92 §8）: UMG の版（xgear.CCHudLook 2）= 描く一覧を埋めてウィジェットへ渡す\n"
            "\tvoid LookFrameBegin(bool bList);\n"
            "\tvoid LookFrameEnd();\n"
            "\tvoid LookTextAt(float X, float Y, const FString& S, const FLinearColor& Col, float Scale, int32 Align);\n"
            "\tfloat LookTextW(const FString& S, float Scale);\n"
            "\tfloat LookTextH(float Scale);\n"
            "\tvoid LookTileAt(float X, float Y, float W, float H, const FLinearColor& Col, bool bPlate);\n"
            "\tbool LookIsList() const;\n"
            "\tFXGearCCHudList HudList;\n"
            "\tUPROPERTY() TObjectPtr<class UXGearCCHudWidget> HudW;\n"
            "\tbool bLookFrameOpen = false, bLookBannerOn = false, bLookPrevReady[3] = { false, false, false };\n"
            "\tfloat LookHpGhost = 1.f, LookCdTotal[3] = { 0.f, 0.f, 0.f }, LookCdPrev[3] = { 0.f, 0.f, 0.f }, LookReadyT[3] = { -9.f, -9.f, -9.f }, LookUmgLogT = -99.f;\n"
            "\tuint8 LookSeenPhase = 255;\n", "HUD.h")
    jobs.append((p, crlf, s))
    # ---- HUD.cpp ----
    p, crlf, s = load("XGearCCHUD.cpp")
    s = rep(s, "\tSuper::DrawHUD();\n\tif (GXGearCCHud == 0 || !Canvas || !GEngine)\n",
            "\tSuper::DrawHUD();\n"
            "\tbLookFrameOpen = false;\n"
            "\tON_SCOPE_EXIT { LookFrameEnd(); };   // 🔴 段 6 b: どの出口でも描く一覧を閉じる（開いていなければ UMG のウィジェットを空にする）\n"
            "\tif (GXGearCCHud == 0 || !Canvas || !GEngine)\n", "HUD.cpp")
    s = rep(s, "\tTickSounds(Me);   // 🔴 段 6: 仮の音",
            "\tLookFrameBegin(XGearCCCfg::HudLook() >= 2 && Me->MaxHP > 0.f);   // 🔴 段 6 b: UMG の版 = この後の新しい見えの描きは一覧へ\n"
            "\tTickSounds(Me);   // 🔴 段 6: 仮の音", "HUD.cpp")
    # 名札
    s = rep(s, "\t\t\t\t\t\tFCanvasTextItem Nt(",
            "\t\t\t\t\t\tif (LookIsList()) { LookTextAt(Sp.X, By - Bh * 1.2f - H * 0.022f, FString::Printf(TEXT(\"%s %s\"), LookRoleGlyph(Ot->RoleIdx), *Ot->NameTag), Tc, 1.5f * H / 1080.f, 1); } else {\n"
            "\t\t\t\t\t\tFCanvasTextItem Nt(", "HUD.cpp")
    s = rep(s, "\t\t\t\t\t\tCanvas->DrawItem(Nt);\n", "\t\t\t\t\t\tCanvas->DrawItem(Nt); }\n", "HUD.cpp")
    # 役の字
    s = rep(s, "\t\t\t\t\t\tFCanvasTextItem Gt(",
            "\t\t\t\t\t\tif (LookIsList()) { LookTextAt(Sp.X, Sp.Y - R - H * 0.032f, LookRoleGlyph(Ot->RoleIdx), Tc, 1.5f * H / 1080.f, 1); } else {\n"
            "\t\t\t\t\t\tFCanvasTextItem Gt(", "HUD.cpp")
    s = rep(s, "\t\t\t\t\t\tCanvas->DrawItem(Gt);\n", "\t\t\t\t\t\tCanvas->DrawItem(Gt); }\n", "HUD.cpp")
    # 当たりの数
    s = rep(s, "\t\t\t\t\t\tDrawRect(FLinearColor(0.02f, 0.03f, 0.06f, 0.5f * An),",
            "\t\t\t\t\t\tif (LookIsList())\n"
            "\t\t\t\t\t\t{\n"
            "\t\t\t\t\t\t\tLookTileAt(Cx + H * 0.030f, Cy - H * 0.074f, LookTextW(Hn, Sn) + H * 0.018f, LookTextH(Sn) + H * 0.006f, FLinearColor(0.02f, 0.03f, 0.06f, 0.55f * An), true);\n"
            "\t\t\t\t\t\t\tLookTextAt(Cx + H * 0.039f, Cy - H * 0.071f, Hn, FLinearColor(1.f, 0.93f, 0.5f, An), Sn, 0);\n"
            "\t\t\t\t\t\t}\n"
            "\t\t\t\t\t\telse {\n"
            "\t\t\t\t\t\tDrawRect(FLinearColor(0.02f, 0.03f, 0.06f, 0.5f * An),", "HUD.cpp")
    s = rep(s, "\t\t\t\t\t\tCanvas->DrawItem(Tn);\n", "\t\t\t\t\t\tCanvas->DrawItem(Tn); }\n", "HUD.cpp")
    # 撃破
    s = rep(s, "\t\t\t\t\t\tDrawRect(FLinearColor(0.08f, 0.02f, 0.01f, 0.55f),",
            "\t\t\t\t\t\tif (LookIsList())\n"
            "\t\t\t\t\t\t{\n"
            "\t\t\t\t\t\t\tconst float Wk2 = LookTextW(Kn, Sk);\n"
            "\t\t\t\t\t\t\tLookTileAt(Cx - Wk2 * 0.5f - H * 0.016f, H * 0.380f, Wk2 + H * 0.032f, LookTextH(Sk) + H * 0.012f, FLinearColor(0.08f, 0.02f, 0.01f, 0.62f), true);\n"
            "\t\t\t\t\t\t\tLookTextAt(Cx, H * 0.385f, Kn, FLinearColor(1.f, 0.6f, 0.35f), Sk, 1);\n"
            "\t\t\t\t\t\t}\n"
            "\t\t\t\t\t\telse {\n"
            "\t\t\t\t\t\tDrawRect(FLinearColor(0.08f, 0.02f, 0.01f, 0.55f),", "HUD.cpp")
    s = rep(s, "\t\t\t\t\t\tCanvas->DrawItem(Tk);\n", "\t\t\t\t\t\tCanvas->DrawItem(Tk); }\n", "HUD.cpp")
    # 定位置の追加（撃破の列）の字と板
    s = rep(s, "\tauto Text = [&](float Xp, float Yp, const FString& S, const FLinearColor& C)\n\t{\n",
            "\tauto Text = [&](float Xp, float Yp, const FString& S, const FLinearColor& C)\n\t{\n"
            "\t\tif (LookIsList()) { LookTextAt(Xp, Yp, S, C, Sc, 0); return; }\n", "HUD.cpp")
    s = rep(s, "\tauto Tile = [&](float Xp, float Yp, float Wp, float Hp, const FLinearColor& C)\n\t{\n",
            "\tauto Tile = [&](float Xp, float Yp, float Wp, float Hp, const FLinearColor& C)\n\t{\n"
            "\t\tif (LookIsList()) { LookTileAt(Xp, Yp, Wp, Hp, C, false); return; }\n", "HUD.cpp")
    jobs.append((p, crlf, s))
    # ---- GameMode.cpp: 枚の口 = 4 つの見え ----
    p, crlf, s = load("XGearCCGameMode.cpp")
    i = s.index("\t\t\tswitch (ShotStep)\n\t\t\t{\n")
    j = s.index("\t\t\tShotStep = ShotStep >= 7 ? 0 : ShotStep + 1;\n", i)
    new = ("\t\t\tswitch (ShotStep)\n\t\t\t{\n"
           "\t\t\tcase 1: ShotPrevCv[0] = GetCv(TEXT(\"xgear.CCHudLook\")); ShotPrevCv[1] = GetCv(TEXT(\"xgear.CCFxLook\")); ShotPrevCv[2] = GetCv(TEXT(\"xgear.CCHud\"));   // 撮る前の値を控える\n"
           "\t\t\t        SetCv(TEXT(\"xgear.CCHudLook\"), 0); SetCv(TEXT(\"xgear.CCFxLook\"), 0); break;\n"
           "\t\t\tcase 2: FlowShot(*(FString(TEXT(\"a_\")) + ShotName)); break;   // 最初の見え\n"
           "\t\t\tcase 3: SetCv(TEXT(\"xgear.CCHudLook\"), 1); SetCv(TEXT(\"xgear.CCFxLook\"), 1); break;\n"
           "\t\t\tcase 4: FlowShot(*(FString(TEXT(\"b_\")) + ShotName)); break;   // 直に描く版（段 6 b の 1 回目）\n"
           "\t\t\tcase 5: SetCv(TEXT(\"xgear.CCHudLook\"), 2); SetCv(TEXT(\"xgear.CCFxLook\"), 2); break;\n"
           "\t\t\tcase 6: break;                                                  // UMG のウィジェットが一覧を受け取る 1 フレームを待つ\n"
           "\t\t\tcase 7: FlowShot(*(FString(TEXT(\"d_\")) + ShotName)); break;   // UMG と UI 用の材の版 + Niagara\n"
           "\t\t\tcase 8: SetCv(TEXT(\"xgear.CCHud\"), 0); break;\n"
           "\t\t\tcase 9: break;\n"
           "\t\t\tcase 10: FlowShot(*(FString(TEXT(\"c_\")) + ShotName)); break;  // HUD なし（わざと崩した版）\n"
           "\t\t\tdefault: SetCv(TEXT(\"xgear.CCHudLook\"), ShotPrevCv[0]); SetCv(TEXT(\"xgear.CCFxLook\"), ShotPrevCv[1]); SetCv(TEXT(\"xgear.CCHud\"), ShotPrevCv[2]); break;   // 撮る前の値へ戻す\n"
           "\t\t\t}\n"
           "\t\t\tShotStep = ShotStep >= 11 ? 0 : ShotStep + 1;\n")
    s = s[:i] + new + s[j + len("\t\t\tShotStep = ShotStep >= 7 ? 0 : ShotStep + 1;\n"):]
    jobs.append((p, crlf, s))
    for p, crlf, s in jobs:
        if crlf:
            s = s.replace("\n", "\r\n")
        open(p, "wb").write(s.encode("utf-8"))
        print("ok", os.path.basename(p))
    return 0


if __name__ == "__main__":
    sys.exit(main())
