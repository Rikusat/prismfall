# -*- coding: utf-8 -*-
"""p150 — 段 6 b: 試合の HUD の見え（xgear.CCHudLook 1 = 新しい見え / 0 = 前）と効果の見え（xgear.CCFxLook）への切り替えの差し込み。
   新しい見えの本体 = XGearCCHUDLook.cpp。ここは前のコードの側の差し込みだけ（前の見えは残す = 0 で戻る）。
   足す値 = 持ち主だけの計器（FXGearCCNetSkill）に 状態の終わりの時刻 3 つ + 復帰の時刻。
   枚の口 = 同じ瞬間を 3 つの見えで撮る（xgear.CCShotPair 1）・出来事の枚（xgear.CCShotEvent 1）。
   py -3 -X utf8 tools/look/cc_final/p150_hud_look.py"""
import io
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def patch(name, reps):
    p = os.path.join(X, name)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in reps:
        if s.count(a) != 1:
            raise SystemExit("🔴 %s: 錨が %d 個: %s" % (name, s.count(a), a[:90]))
        s = s.replace(a, b)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", name)


def main():
    if "DrawLookTop" in io.open(os.path.join(X, "XGearCCHUD.h"), encoding="utf-8").read():
        print("もう当たっている")
        return 0
    # ---- 設定の口 ----
    patch("XGearCCCfg.h", [
        ("\tint32 BlueCandIdx();\n",
         "\tint32 BlueCandIdx();\n"
         "\tint32 HudLook();                    // 🔴 段 6 b: 試合の HUD の見え（xgear.CCHudLook・既定 1 / 0 = 前の見え）\n"
         "\tint32 FxLook();                     // 🔴 段 6 b: 帯・見せ弾・火花の見え（xgear.CCFxLook・既定 1 / 0 = 前）\n"),
    ])
    patch("XGearCCCfg.cpp", [
        ("int32 GXGearCCBlue = -1;\n",
         "static int32 GXGearCCHudLook = 1;\n"
         "static FAutoConsoleVariableRef CVarXGearCCHudLook(TEXT(\"xgear.CCHudLook\"), GXGearCCHudLook,\n"
         "\tTEXT(\"CC: 試合の HUD の見え（1 = 既定 = 段 6 b の見え / 0 = 前の見え = 定位置だけの版）\"));\n"
         "static int32 GXGearCCFxLook = 1;\n"
         "static FAutoConsoleVariableRef CVarXGearCCFxLook(TEXT(\"xgear.CCFxLook\"), GXGearCCFxLook,\n"
         "\tTEXT(\"CC: 帯・見せ弾・火花の見え（1 = 既定 = カメラの近くで細く・先細り / 0 = 前）\"));\n"
         "int32 GXGearCCBlue = -1;\n"),
        ("int32 BlueCandIdx()\n{\n",
         "int32 HudLook() { return GXGearCCHudLook; }\nint32 FxLook() { return GXGearCCFxLook; }\nint32 BlueCandIdx()\n{\n"),
    ])
    # ---- 持ち主だけの計器 ----
    patch("XGearCCNet.h", [
        ("\tUPROPERTY() uint8 UseF = 0;\n};\n",
         "\tUPROPERTY() uint8 UseF = 0;\n"
         "\t// 🔴 段 6 b: 状態の終わりの時刻・復帰の時刻（サーバーの時刻・0 / −1 = 無い）。掛かった時と解けた時だけ変わる = 送るのはその 2 回\n"
         "\tUPROPERTY() float StunUntil = 0.f;    // 麻痺が続く最長の終わり（ビームが外れれば早く解ける）\n"
         "\tUPROPERTY() float SealUntil = 0.f;    // 封印の終わり\n"
         "\tUPROPERTY() float BreakUntil = 0.f;   // 破甲の終わり\n"
         "\tUPROPERTY() float RespawnAt = -1.f;   // 復帰する時刻\n"
         "};\n"),
    ])
    patch("XGearCCPawn.h", [
        ("\tfloat StunImmuneT = 0.f, SilenceT = 0.f;\n",
         "\tfloat StunImmuneT = 0.f, SilenceT = 0.f;\n"
         "\tfloat StunUntilMax = 0.f;                 // 🔴 段 6 b: 麻痺が続く最長の終わり（掛けた側の残りから）= 持ち主の計器へ\n"),
    ])
    patch("XGearCCSkills.cpp", [
        ("\t\t\t\telse { F->Sk.bStunTick = true; }\n",
         "\t\t\t\telse { F->Sk.bStunTick = true; F->Sk.StunUntilMax = Now() + (Skill::StunMaxSec - K.StunActiveT); }\n"),
        ("\t\t\tif (Ph == 2) { It->Sk.bStunTick = true; }\n",
         "\t\t\tif (Ph == 2) { It->Sk.bStunTick = true; It->Sk.StunUntilMax = Now() + (9.5f - Ct); }\n"),
        ("\t\tP->NetSkill.Ult = uint8(FMath::FloorToInt(FMath::Clamp(K.Ult, 0.f, 100.f)));\n",
         "\t\tP->NetSkill.Ult = uint8(FMath::FloorToInt(FMath::Clamp(K.Ult, 0.f, 100.f)));\n"
         "\t\t{\n"
         "\t\t\t// 🔴 段 6 b: 状態の終わりの時刻・復帰の時刻（持ち主だけの計器 = 敵に配らない）。変わり目だけ書く\n"
         "\t\t\tconst float SealEnd = (K.SilenceT > 0.f && !P->bDead) ? Now() + K.SilenceT : 0.f;\n"
         "\t\t\tif (FMath::Abs(SealEnd - P->NetSkill.SealUntil) > 0.08f) { P->NetSkill.SealUntil = SealEnd; }\n"
         "\t\t\tconst float BreakEnd = (Now() < K.ArmorBreakUntil && !P->bDead) ? K.ArmorBreakUntil : 0.f;\n"
         "\t\t\tif (P->NetSkill.BreakUntil != BreakEnd) { P->NetSkill.BreakUntil = BreakEnd; }\n"
         "\t\t\tconst float StunEnd = P->Move->bStun ? K.StunUntilMax : 0.f;\n"
         "\t\t\tif (FMath::Abs(StunEnd - P->NetSkill.StunUntil) > 0.08f) { P->NetSkill.StunUntil = StunEnd; }\n"
         "\t\t\tconst float RIn = P->bDead ? RespawnInOf(P) : -1.f;\n"
         "\t\t\tconst float RespEnd = RIn > 0.f ? Now() + RIn : -1.f;\n"
         "\t\t\tif (FMath::Abs(RespEnd - P->NetSkill.RespawnAt) > 0.08f) { P->NetSkill.RespawnAt = RespEnd; }\n"
         "\t\t}\n"),
    ])
    # ---- HUD ----
    patch("XGearCCHUD.h", [
        ("\tvoid DrawTabBoard(class AXGearCCPawn* Me);",
         "\t// 🔴 段 6 b: 試合の HUD の見え（xgear.CCHudLook 1・本体 = XGearCCHUDLook.cpp）\n"
         "\tvoid DrawLookTop(class AXGearCCPawn* Me, const class AXGearCCGameState* G);\n"
         "\tvoid DrawLookEvent(const FString& S, float Alpha);\n"
         "\tvoid DrawLookSelf(class AXGearCCPawn* Me, const class AXGearCCGameState* G);\n"
         "\tint32 DrawLookMap(class AXGearCCPawn* Me, const class AXGearCCGameState* G);\n"
         "\tvoid DrawLookHitArc(float RelRad, float Age);\n"
         "\tstatic const TCHAR* LookRoleGlyph(int32 R);\n"
         "\tuint8 LookSeenPhase = 255;\n"
         "\tfloat LookBannerT = -9.f, LookStatusLogT = -9.f, LookDeadLogT = -9.f;\n"
         "\tFString LookBanner;\n"
         "\tFLinearColor LookBannerC = FLinearColor::White;\n"
         "\tvoid DrawTabBoard(class AXGearCCPawn* Me);"),
    ])
    patch("XGearCCHUD.cpp", [
        ("\tconst float H = Canvas->ClipY, W = Canvas->ClipX;\n\t// 🔴 段 3: 試合の最小の表示",
         "\tconst float H = Canvas->ClipY, W = Canvas->ClipX;\n"
         "\tconst bool bV2 = XGearCCCfg::HudLook() != 0 && Me->MaxHP > 0.f;   // 🔴 段 6 b: 試合の HUD の見え（0 = 前の見え）\n"
         "\t// 🔴 段 3: 試合の最小の表示"),
        ("\t\t\tMid(0.02f, FString::Printf(TEXT(\"味方 %d   %d:%02d   %d 相手   %s\")",
         "\t\t\tif (bV2) { DrawLookTop(Me, GSm); }\n"
         "\t\t\tif (!bV2) Mid(0.02f, FString::Printf(TEXT(\"味方 %d   %d:%02d   %d 相手   %s\")"),
        ("\t\t\tMid(0.055f, CoreS,", "\t\t\tif (!bV2) Mid(0.055f, CoreS,"),
        ("\t\t\t\tMid(0.088f, FString::Printf(", "\t\t\t\tif (!bV2) Mid(0.088f, FString::Printf("),
        ("\t\t\t\t\telse { Mid(0.125f, EventQ[0].Key, FLinearColor(1.f, 0.92f, 0.6f, FMath::Clamp(EventQ[0].Value / 0.4f, 0.f, 1.f))); }\n",
         "\t\t\t\t\telse if (bV2) { DrawLookEvent(EventQ[0].Key, FMath::Clamp(EventQ[0].Value / 0.4f, 0.f, 1.f)); }\n"
         "\t\t\t\t\telse { Mid(0.125f, EventQ[0].Key, FLinearColor(1.f, 0.92f, 0.6f, FMath::Clamp(EventQ[0].Value / 0.4f, 0.f, 1.f))); }\n"),
        ("\t\t\t// 左上: 味方 3 機（HP = 味方だけに届く AllyHP）\n\t\t\t{\n",
         "\t\t\t// 左上: 味方 3 機（HP = 味方だけに届く AllyHP）\n\t\t\tif (bV2) { DrawLookSelf(Me, GSm); }\n\t\t\tif (!bV2)\n\t\t\t{\n"),
        ("\t\t\t// 左下: 自機\n\t\t\t{\n", "\t\t\t// 左下: 自機\n\t\t\tif (!bV2)\n\t\t\t{\n"),
        ("\t\t\t// 下中央: スキル 3 枠（キー・名前・使えない理由。F = 奥の手のたまり）\n\t\t\t{\n",
         "\t\t\t// 下中央: スキル 3 枠（キー・名前・使えない理由。F = 奥の手のたまり）\n\t\t\tif (!bV2)\n\t\t\t{\n"),
        ("\t\t\t\tif (Me->StatusBits != 0)\n\t\t\t\t{\n\t\t\t\t\tMid(0.60f,", "\t\t\t\tif (Me->StatusBits != 0 && !bV2)\n\t\t\t\t{\n\t\t\t\t\tMid(0.60f,"),
        ("\t\t\t\t\tconst FVector Top = Ot->GetActorLocation() + FVector(0.f, 0.f, 230.f);\n",
         "\t\t\t\t\tconst FVector Top = Ot->GetActorLocation() + FVector(0.f, 0.f, bV2 ? 185.f : 230.f);\n"),
        ("\t\t\t\t\tconst float R = H * FMath::Clamp(0.011f * 40.f / FMath::Max(DistM, 20.f), 0.005f, 0.011f);\n"
         "\t\t\t\t\tDrawLine(Sp.X, Sp.Y - R, Sp.X + R, Sp.Y, Tc, 2.5f); DrawLine(Sp.X + R, Sp.Y, Sp.X, Sp.Y + R, Tc, 2.5f);\n"
         "\t\t\t\t\tDrawLine(Sp.X, Sp.Y + R, Sp.X - R, Sp.Y, Tc, 2.5f); DrawLine(Sp.X - R, Sp.Y, Sp.X, Sp.Y - R, Tc, 2.5f);\n"
         "\t\t\t\t\tconst float Bw = H * 0.045f, Bh = H * 0.005f, Bx = Sp.X - Bw * 0.5f, By = Sp.Y - R - Bh * 2.2f;\n",
         "\t\t\t\t\tconst float R = bV2 ? H * FMath::Clamp(0.017f * 40.f / FMath::Max(DistM, 20.f), 0.008f, 0.017f) : H * FMath::Clamp(0.011f * 40.f / FMath::Max(DistM, 20.f), 0.005f, 0.011f);\n"
         "\t\t\t\t\tconst float MkT = bV2 ? 4.f : 2.5f;\n"
         "\t\t\t\t\tDrawLine(Sp.X, Sp.Y - R, Sp.X + R, Sp.Y, Tc, MkT); DrawLine(Sp.X + R, Sp.Y, Sp.X, Sp.Y + R, Tc, MkT);\n"
         "\t\t\t\t\tDrawLine(Sp.X, Sp.Y + R, Sp.X - R, Sp.Y, Tc, MkT); DrawLine(Sp.X - R, Sp.Y, Sp.X, Sp.Y - R, Tc, MkT);\n"
         "\t\t\t\t\tif (bV2 && !bAlly)\n"
         "\t\t\t\t\t{\n"
         "\t\t\t\t\t\t// 🔴 段 6 b: 当てた直後（0.25 秒）= 印が白く大きく（当たった相手の側に出る手応え）\n"
         "\t\t\t\t\t\tif (const FVector2f* Hs2 = Me->HitSeen.Find(const_cast<AXGearCCPawn*>(Ot)))\n"
         "\t\t\t\t\t\t{\n"
         "\t\t\t\t\t\t\tif (Hs2->X > 1.75f)\n"
         "\t\t\t\t\t\t\t{\n"
         "\t\t\t\t\t\t\t\tconst float R2 = R * 1.7f;\n"
         "\t\t\t\t\t\t\t\tconst FLinearColor Wc(1.f, 0.97f, 0.8f);\n"
         "\t\t\t\t\t\t\t\tDrawLine(Sp.X, Sp.Y - R2, Sp.X + R2, Sp.Y, Wc, 3.f); DrawLine(Sp.X + R2, Sp.Y, Sp.X, Sp.Y + R2, Wc, 3.f);\n"
         "\t\t\t\t\t\t\t\tDrawLine(Sp.X, Sp.Y + R2, Sp.X - R2, Sp.Y, Wc, 3.f); DrawLine(Sp.X - R2, Sp.Y, Sp.X, Sp.Y - R2, Wc, 3.f);\n"
         "\t\t\t\t\t\t\t}\n"
         "\t\t\t\t\t\t}\n"
         "\t\t\t\t\t}\n"
         "\t\t\t\t\tconst float Bw = H * (bV2 ? 0.060f : 0.045f), Bh = H * (bV2 ? 0.007f : 0.005f), Bx = Sp.X - Bw * 0.5f, By = Sp.Y - R - Bh * 2.2f;\n"),
        ("\t\t\t\t\tif (BarHP < 0.f) { continue; }   // 🔴 敵の棒は",
         "\t\t\t\t\tif (bV2 && BarHP < 0.f)\n"
         "\t\t\t\t\t{\n"
         "\t\t\t\t\t\t// 🔴 段 6 b: 役の字（役は機体の姿で全員に見える物 = 名札・HP と違って隠さない）\n"
         "\t\t\t\t\t\tFCanvasTextItem Gt(FVector2D(Sp.X, Sp.Y - R - H * 0.028f), FText::FromString(LookRoleGlyph(Ot->RoleIdx)), XGearCCCfg::HudFont(), Tc);\n"
         "\t\t\t\t\t\tGt.bCentreX = true;\n"
         "\t\t\t\t\t\tGt.Scale = FVector2D(1.3f * H / 1080.f, 1.3f * H / 1080.f);\n"
         "\t\t\t\t\t\tGt.EnableShadow(FLinearColor(0.f, 0.f, 0.f, 0.8f));\n"
         "\t\t\t\t\t\tCanvas->DrawItem(Gt);\n"
         "\t\t\t\t\t}\n"
         "\t\t\t\t\tif (BarHP < 0.f) { continue; }   // 🔴 敵の棒は"),
        ("FText::FromString(Ot->NameTag), XGearCCCfg::HudFont(), Tc);\n\t\t\t\t\t\tNt.bCentreX = true;\n\t\t\t\t\t\tNt.Scale = FVector2D(H / 1080.f, H / 1080.f);\n",
         "FText::FromString(bV2 ? FString::Printf(TEXT(\"%s %s\"), LookRoleGlyph(Ot->RoleIdx), *Ot->NameTag) : Ot->NameTag), XGearCCCfg::HudFont(), Tc);\n"
         "\t\t\t\t\t\tNt.bCentreX = true;\n\t\t\t\t\t\tNt.Scale = FVector2D((bV2 ? 1.3f : 1.f) * H / 1080.f, (bV2 ? 1.3f : 1.f) * H / 1080.f);\n"),
        ("\t\t\t\t\tconst float Xr = Lr * 1.5f;\n", "\t\t\t\t\tconst float Xr = Lr * (bV2 ? 2.2f : 1.5f);\n"),
        ("\t\t\t\tif (Me->HitNumT > 0.f) { Mid(0.5f + 0.035f,",
         "\t\t\t\tif (bV2)\n"
         "\t\t\t\t{\n"
         "\t\t\t\t\t// 🔴 段 6 b: 当たりの数 = 照準の右上・大きく・下地つき / 撃破 = 相手の名前つき\n"
         "\t\t\t\t\tif (Me->HitNumT > 0.f)\n"
         "\t\t\t\t\t{\n"
         "\t\t\t\t\t\tconst FString Hn = FString::Printf(TEXT(\"%d\"), FMath::RoundToInt(Me->HitNum));\n"
         "\t\t\t\t\t\tconst float Sn = ScM * 1.5f, An = FMath::Min(1.f, Me->HitNumT * 2.f);\n"
         "\t\t\t\t\t\tdouble TWn = 0.0, THn = 0.0;\n"
         "\t\t\t\t\t\tCanvas->StrLen(F, Hn, TWn, THn);\n"
         "\t\t\t\t\t\tDrawRect(FLinearColor(0.02f, 0.03f, 0.06f, 0.5f * An), Cx + H * 0.030f, Cy - H * 0.072f, float(TWn) * Sn + H * 0.016f, float(THn) * Sn + H * 0.006f);\n"
         "\t\t\t\t\t\tFCanvasTextItem Tn(FVector2D(Cx + H * 0.038f, Cy - H * 0.069f), FText::FromString(Hn), F, FLinearColor(1.f, 0.93f, 0.5f, An));\n"
         "\t\t\t\t\t\tTn.Scale = FVector2D(Sn, Sn);\n"
         "\t\t\t\t\t\tTn.EnableShadow(FLinearColor(0.f, 0.f, 0.f, 0.9f));\n"
         "\t\t\t\t\t\tCanvas->DrawItem(Tn);\n"
         "\t\t\t\t\t}\n"
         "\t\t\t\t\tif (Me->KillFlashT > 0.f)\n"
         "\t\t\t\t\t{\n"
         "\t\t\t\t\t\tFString Kn = TEXT(\"撃破\");\n"
         "\t\t\t\t\t\tfor (int32 i = GSm->KillFeed.Num() - 1; i >= 0; --i) { if (GSm->KillFeed[i].Killer == Me->NameTag && GSm->Now() - GSm->KillFeed[i].Time < 3.f) { Kn = FString::Printf(TEXT(\"撃破  %s\"), *GSm->KillFeed[i].Victim); break; } }\n"
         "\t\t\t\t\t\tconst float Sk = ScM * 1.6f;\n"
         "\t\t\t\t\t\tdouble TWk = 0.0, THk = 0.0;\n"
         "\t\t\t\t\t\tCanvas->StrLen(F, Kn, TWk, THk);\n"
         "\t\t\t\t\t\tDrawRect(FLinearColor(0.08f, 0.02f, 0.01f, 0.55f), Cx - float(TWk) * Sk * 0.5f - H * 0.014f, H * 0.575f - H * 0.004f, float(TWk) * Sk + H * 0.028f, float(THk) * Sk + H * 0.008f);\n"
         "\t\t\t\t\t\tFCanvasTextItem Tk(FVector2D(Cx - float(TWk) * Sk * 0.5f, H * 0.575f), FText::FromString(Kn), F, FLinearColor(1.f, 0.6f, 0.35f));\n"
         "\t\t\t\t\t\tTk.Scale = FVector2D(Sk, Sk);\n"
         "\t\t\t\t\t\tTk.EnableShadow(FLinearColor(0.f, 0.f, 0.f, 0.9f));\n"
         "\t\t\t\t\t\tCanvas->DrawItem(Tk);\n"
         "\t\t\t\t\t}\n"
         "\t\t\t\t}\n"
         "\t\t\t\telse\n"
         "\t\t\t\t{\n"
         "\t\t\t\tif (Me->HitNumT > 0.f) { Mid(0.5f + 0.035f,"),
        ("\t\t\t\tif (Me->KillFlashT > 0.f) { Mid(0.5f + 0.07f, FString(TEXT(\"撃破\")), FLinearColor(1.f, 0.5f, 0.3f)); }\n",
         "\t\t\t\tif (Me->KillFlashT > 0.f) { Mid(0.5f + 0.07f, FString(TEXT(\"撃破\")), FLinearColor(1.f, 0.5f, 0.3f)); }\n"
         "\t\t\t\t}\n"),
        ("\tXGearCCExt::DrawLabels(Canvas, GetOwningPlayerController());\n",
         "\tif (!bV2) { XGearCCExt::DrawLabels(Canvas, GetOwningPlayerController()); }   // 🔴 段 6 b: 仮の札（作業用の字）は試合に出さない（確認部屋では出る）\n"),
        ("\tif (Me->Move && Me->Move->HasBoost())\n\t{\n\t\tconst float BW = W * 0.16f",
         "\tif (Me->Move && Me->Move->HasBoost() && !bV2)   // 🔴 段 6 b: 試合ではスキルの枠の上へ（名前つき）\n\t{\n\t\tconst float BW = W * 0.16f"),
        # ---- 定位置の追加（撃破の列・地図・被弾の向き）----
        ("\tconst float Now = G->Now();\n\tauto Text = [&](float Xp, float Yp, const FString& S, const FLinearColor& C)\n",
         "\tconst float Now = G->Now();\n\tconst bool bV2 = XGearCCCfg::HudLook() != 0;   // 🔴 段 6 b\n\tauto Text = [&](float Xp, float Yp, const FString& S, const FLinearColor& C)\n"),
        ("\t\tText(W * 0.74f, Yp, K.Killer,",
         "\t\tif (bV2) { Tile(W * 0.732f, Yp - H * 0.003f, W * 0.262f, H * 0.032f, FLinearColor(0.02f, 0.03f, 0.06f, 0.50f)); }\n\t\tText(W * 0.74f, Yp, K.Killer,"),
        ("\tint32 NSpot = 0;\n\tif (const UXGearCCBoard* B = UXGearCCBoard::Get(GetWorld()))\n",
         "\tint32 NSpot = 0;\n\tif (bV2) { NSpot = DrawLookMap(Me, G); }\n\telse if (const UXGearCCBoard* B = UXGearCCBoard::Get(GetWorld()))\n"),
        ("\tif (GetWorld()->GetTimeSeconds() - HitDirT < 1.f)\n\t{\n\t\tfloat CamYaw",
         "\tif (GetWorld()->GetTimeSeconds() - HitDirT < (bV2 ? 1.5f : 1.f))\n\t{\n\t\tfloat CamYaw"),
        ("\t\tDrawLine(Cn.X + Dir.X * R0, Cn.Y + Dir.Y * R0, Cn.X + Dir.X * R1, Cn.Y + Dir.Y * R1, FLinearColor(1.f, 0.35f, 0.3f), 5.f);\n",
         "\t\tif (bV2) { DrawLookHitArc(Rel, GetWorld()->GetTimeSeconds() - HitDirT); }\n"
         "\t\telse { DrawLine(Cn.X + Dir.X * R0, Cn.Y + Dir.Y * R0, Cn.X + Dir.X * R1, Cn.Y + Dir.Y * R1, FLinearColor(1.f, 0.35f, 0.3f), 5.f); }\n"),
    ])
    # ---- 効果の見え ----
    patch("XGearCCCombatView.cpp", [
        ("\t\tTri.Append({ B0, B0 + 1, B0 + 2, B0, B0 + 2, B0 + 3, B0, B0 + 2, B0 + 1, B0, B0 + 3, B0 + 2 });   // 両面\n\t};\n",
         "\t\tTri.Append({ B0, B0 + 1, B0 + 2, B0, B0 + 2, B0 + 3, B0, B0 + 2, B0 + 1, B0, B0 + 3, B0 + 2 });   // 両面\n\t};\n"
         "\t// 🔴 段 6 b: 先細りの面（両端の幅が違う）。カメラの近くで板に見えないように、幅は画面の上の角で頭打ちにする（xgear.CCFxLook 1）\n"
         "\tconst bool bFx = XGearCCCfg::FxLook() != 0;\n"
         "\tauto QuadT = [&](const FVector& P0, const FVector& P1, const FVector& S0, const FVector& S1, const FLinearColor& C0, const FLinearColor& C1)\n"
         "\t{\n"
         "\t\tconst int32 B0 = V.Num();\n"
         "\t\tV.Add(P0 - S0); V.Add(P0 + S0); V.Add(P1 + S1); V.Add(P1 - S1);\n"
         "\t\tconst FLinearColor A0(C0.R / ViewHdrK, C0.G / ViewHdrK, C0.B / ViewHdrK, FMath::Min(C0.A, 1.f)), A1(C1.R / ViewHdrK, C1.G / ViewHdrK, C1.B / ViewHdrK, FMath::Min(C1.A, 1.f));\n"
         "\t\tCol.Add(A0); Col.Add(A0); Col.Add(A1); Col.Add(A1);\n"
         "\t\tfor (int32 k = 0; k < 4; ++k) { Nrm.Add(FVector::UpVector); UV.Add(FVector2D::ZeroVector); Tan.Add(FProcMeshTangent(1.f, 0.f, 0.f)); }\n"
         "\t\tTri.Append({ B0, B0 + 1, B0 + 2, B0, B0 + 2, B0 + 3, B0, B0 + 2, B0 + 1, B0, B0 + 3, B0 + 2 });\n"
         "\t};\n"),
        ("\t\tQuad(P0, P1, Side, Tail, Head);\n",
         "\t\tif (bFx)\n"
         "\t\t{\n"
         "\t\t\tconst FVector S1 = Side.GetSafeNormal() * FMath::Min(Wp.TracerWidthM * 50.f, FMath::Max(1.5f, float(FVector::Dist(CamP, P1)) * 0.006f));\n"
         "\t\t\tQuadT(P0, P1, S1 * 0.12f, S1, Tail, Head);   // 尾は細く = 板でなく弾の形\n"
         "\t\t}\n"
         "\t\telse { Quad(P0, P1, Side, Tail, Head); }\n"),
        ("\t\tQuad(F.Pos - Up * R, F.Pos + Up * R, Right * (R * 0.18f), C, C);   // 十字の火花（球を描かない）\n"
         "\t\tQuad(F.Pos - Right * R, F.Pos + Right * R, Up * (R * 0.18f), C, C);\n",
         "\t\tif (bFx)\n"
         "\t\t{\n"
         "\t\t\t// 4 本の先細りの光条（カメラの近くでは小さく = 四角い塊に見えない）\n"
         "\t\t\tconst float Rc = FMath::Min(R, FMath::Max(8.f, float(FVector::Dist(CamP, F.Pos)) * 0.045f));\n"
         "\t\t\tconst FLinearColor C0(C.R * 0.2f, C.G * 0.2f, C.B * 0.2f, C.A);\n"
         "\t\t\tQuadT(F.Pos, F.Pos + Up * Rc, Right * (Rc * 0.11f), FVector::ZeroVector, C, C0);\n"
         "\t\t\tQuadT(F.Pos, F.Pos - Up * Rc, Right * (Rc * 0.11f), FVector::ZeroVector, C, C0);\n"
         "\t\t\tQuadT(F.Pos, F.Pos + Right * Rc, Up * (Rc * 0.11f), FVector::ZeroVector, C, C0);\n"
         "\t\t\tQuadT(F.Pos, F.Pos - Right * Rc, Up * (Rc * 0.11f), FVector::ZeroVector, C, C0);\n"
         "\t\t}\n"
         "\t\telse\n"
         "\t\t{\n"
         "\t\t\tQuad(F.Pos - Up * R, F.Pos + Up * R, Right * (R * 0.18f), C, C);   // 十字の火花（球を描かない）\n"
         "\t\t\tQuad(F.Pos - Right * R, F.Pos + Right * R, Up * (R * 0.18f), C, C);\n"
         "\t\t}\n"),
        ("\t\t\t\t\t\tconst FVector Side = FVector::CrossProduct((Cur - Prev).GetSafeNormal(), (CamP - Cur).GetSafeNormal()).GetSafeNormal() * 14.f;\n"
         "\t\t\t\t\t\tQuad(Prev, Cur, Side, G, G);\n",
         "\t\t\t\t\t\tconst float Dn = float(FVector::Dist(CamP, Cur));\n"
         "\t\t\t\t\t\tconst FVector Side = FVector::CrossProduct((Cur - Prev).GetSafeNormal(), (CamP - Cur).GetSafeNormal()).GetSafeNormal() * (bFx ? FMath::Min(14.f, FMath::Max(1.5f, Dn * 0.007f)) : 14.f);\n"
         "\t\t\t\t\t\tif (bFx)\n"
         "\t\t\t\t\t\t{\n"
         "\t\t\t\t\t\t\t// 外 = 淡い緑・芯 = 明るい細い線。カメラの近くは暗く（画面を切る板にしない）\n"
         "\t\t\t\t\t\t\tconst float Kn = FMath::Clamp(Dn / 900.f, 0.30f, 1.f);\n"
         "\t\t\t\t\t\t\tconst FLinearColor Gd(G.R * 0.28f * Kn, G.G * 0.28f * Kn, G.B * 0.28f * Kn, 1.f), Gc(G.R * 0.9f * Kn, G.G * 0.9f * Kn, G.B * 0.9f * Kn, 1.f);\n"
         "\t\t\t\t\t\t\tQuad(Prev, Cur, Side, Gd, Gd);\n"
         "\t\t\t\t\t\t\tQuad(Prev, Cur, Side * 0.32f, Gc, Gc);\n"
         "\t\t\t\t\t\t}\n"
         "\t\t\t\t\t\telse { Quad(Prev, Cur, Side, G, G); }\n"),
        ("\t\t\t\t\tconst FVector Side = FVector::CrossProduct((P2 - P0).GetSafeNormal(), (CamP - P2).GetSafeNormal()).GetSafeNormal() * (bStunned ? 12.f : 7.f);\n",
         "\t\t\t\t\tconst FVector Side = FVector::CrossProduct((P2 - P0).GetSafeNormal(), (CamP - P2).GetSafeNormal()).GetSafeNormal()\n"
         "\t\t\t\t\t                     * FMath::Min(bStunned ? 12.f : 7.f, bFx ? FMath::Max(1.5f, float(FMath::PointDistToSegment(CamP, P0, P2)) * 0.007f) : 100.f);\n"),
    ])
    # ---- 枚の口 ----
    patch("XGearCCGameMode.h", [
        ("\tint32 ShotEveryN = 0;                                // xgear.CCShotEvery（批評役に渡す枚）\n",
         "\tint32 ShotEveryN = 0;                                // xgear.CCShotEvery（批評役に渡す枚）\n"
         "\t// 🔴 段 6 b: 同じ瞬間を 3 つの見えで撮る（xgear.CCShotPair）・出来事の枚（xgear.CCShotEvent）\n"
         "\tint32 ShotStep = 0, ShotMask = 0, ShotEvN[4] = { 0, 0, 0, 0 };\n"
         "\tFString ShotName, ShotEvName;\n"
         "\tfloat ShotEndT = 0.f, ShotLastEvT = -99.f, ShotEvDue = -1.f, ShotPrevKill = 0.f;\n"
         "\tuint8 ShotPrevSerial = 0, ShotPrevStatus = 0;\n"
         "\tbool bShotPrevDead = false, bShotEvInit = false;\n"),
    ])
    patch("XGearCCGameMode.cpp", [
        ("static float GXGearCCHudShot = 0.f;\n",
         "static int32 GXGearCCShotPair = 0;\n"
         "static FAutoConsoleVariableRef CVarXGearCCShotPair(TEXT(\"xgear.CCShotPair\"), GXGearCCShotPair,\n"
         "\tTEXT(\"CC の試し（批評役に渡す枚）: 1 = 同じ瞬間を 3 つの見えで撮る（a_ = 前の見え / b_ = 今の見え / c_ = HUD なし）。既定 0\"));\n"
         "static int32 GXGearCCShotEvent = 0;\n"
         "static FAutoConsoleVariableRef CVarXGearCCShotEvent(TEXT(\"xgear.CCShotEvent\"), GXGearCCShotEvent,\n"
         "\tTEXT(\"CC の試し（批評役に渡す枚）: 1 = 出来事の枚も撮る（撃たれた・倒された・倒した・状態が掛かった。種類ごとに 2〜3 枚まで）。既定 0\"));\n"
         "static float GXGearCCHudShot = 0.f;\n"),
        ("\tif (GXGearCCShotEvery > 0.f)\n"
         "\t{\n"
         "\t\tconst AXGearCCGameState* Gs2 = AXGearCCGameState::Get(GetWorld());\n"
         "\t\tif (Gs2 && Gs2->MatchStartTime >= 0.f)\n"
         "\t\t{\n"
         "\t\t\tconst int32 Kk = FMath::FloorToInt(Gs2->Elapsed() / GXGearCCShotEvery);\n"
         "\t\t\tif (Kk > ShotEveryN) { ShotEveryN = Kk; FlowShot(*FString::Printf(TEXT(\"m_%03d\"), FMath::RoundToInt(float(Kk) * GXGearCCShotEvery))); }\n"
         "\t\t}\n"
         "\t}\n",
         "\tif (GXGearCCShotEvery > 0.f || ShotStep > 0)\n"
         "\t{\n"
         "\t\tconst AXGearCCGameState* Gs2 = AXGearCCGameState::Get(GetWorld());\n"
         "\t\tauto SetCv = [](const TCHAR* N, int32 Vv) { if (IConsoleVariable* Cv = IConsoleManager::Get().FindConsoleVariable(N)) { Cv->Set(Vv, ECVF_SetByConsole); } };\n"
         "\t\tif (ShotStep > 0)\n"
         "\t\t{\n"
         "\t\t\t// 🔴 段 6 b: 同じ瞬間を 3 つの見えで撮る（切り替え → 次のフレームで撮る）= 場面の違いを消す\n"
         "\t\t\tswitch (ShotStep)\n"
         "\t\t\t{\n"
         "\t\t\tcase 1: SetCv(TEXT(\"xgear.CCHudLook\"), 0); SetCv(TEXT(\"xgear.CCFxLook\"), 0); break;\n"
         "\t\t\tcase 2: FlowShot(*(FString(TEXT(\"a_\")) + ShotName)); break;\n"
         "\t\t\tcase 3: SetCv(TEXT(\"xgear.CCHudLook\"), 1); SetCv(TEXT(\"xgear.CCFxLook\"), 1); break;\n"
         "\t\t\tcase 4: FlowShot(*(FString(TEXT(\"b_\")) + ShotName)); break;\n"
         "\t\t\tcase 5: SetCv(TEXT(\"xgear.CCHud\"), 0); break;\n"
         "\t\t\tcase 6: FlowShot(*(FString(TEXT(\"c_\")) + ShotName)); break;\n"
         "\t\t\tdefault: SetCv(TEXT(\"xgear.CCHud\"), 1); break;\n"
         "\t\t\t}\n"
         "\t\t\tShotStep = ShotStep >= 7 ? 0 : ShotStep + 1;\n"
         "\t\t}\n"
         "\t\telse if (Gs2 && Gs2->MatchStartTime >= 0.f)\n"
         "\t\t{\n"
         "\t\t\tFString Nm;\n"
         "\t\t\tconst float El = Gs2->Elapsed();\n"
         "\t\t\tconst int32 Kk = FMath::FloorToInt(El / GXGearCCShotEvery);\n"
         "\t\t\tif (Gs2->Phase == EXGearCCPhase::Ended) { ShotEndT += DeltaSeconds; }\n"
         "\t\t\t// 出来事（手元の自機）: 撃たれた・倒された・倒した・状態が掛かった = 変わり目を拾って、少し後（印が出た頃）に撮る\n"
         "\t\t\tAXGearCCPawn* Lp = nullptr;\n"
         "\t\t\tfor (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (It->IsPlayerControlled() && It->IsLocallyControlled()) { Lp = *It; break; } }\n"
         "\t\t\tif (Lp && GXGearCCShotEvent != 0)\n"
         "\t\t\t{\n"
         "\t\t\t\tif (!bShotEvInit) { bShotEvInit = true; ShotPrevSerial = Lp->HitFrom.Serial; ShotPrevStatus = Lp->StatusBits; bShotPrevDead = Lp->bDead; ShotPrevKill = Lp->KillFlashT; }\n"
         "\t\t\t\tauto Arm = [&](int32 Kind, const TCHAR* Tag, float After, int32 MaxN)\n"
         "\t\t\t\t{\n"
         "\t\t\t\t\tif (ShotEvDue < 0.f && ShotEvN[Kind] < MaxN && El - ShotLastEvT >= 5.f) { ShotEvName = FString::Printf(TEXT(\"e_%s_%d\"), Tag, ShotEvN[Kind] + 1); ShotEvDue = El + After; ++ShotEvN[Kind]; }\n"
         "\t\t\t\t};\n"
         "\t\t\t\tif (Lp->bDead && !bShotPrevDead) { ShotEvDue = -1.f; Arm(1, TEXT(\"dead\"), 0.8f, 2); }\n"
         "\t\t\t\telse if (Lp->KillFlashT > 0.f && ShotPrevKill <= 0.f) { Arm(2, TEXT(\"kill\"), 0.15f, 2); }\n"
         "\t\t\t\telse if (Lp->StatusBits != 0 && ShotPrevStatus == 0) { Arm(3, TEXT(\"status\"), 0.4f, 3); }\n"
         "\t\t\t\telse if (Lp->HitFrom.Serial != ShotPrevSerial && !Lp->bDead) { Arm(0, TEXT(\"hit\"), 0.25f, 3); }\n"
         "\t\t\t\tShotPrevSerial = Lp->HitFrom.Serial; ShotPrevStatus = Lp->StatusBits; bShotPrevDead = Lp->bDead; ShotPrevKill = Lp->KillFlashT;\n"
         "\t\t\t}\n"
         "\t\t\tif (GXGearCCShotEvery > 0.f && Kk > ShotEveryN) { ShotEveryN = Kk; Nm = FString::Printf(TEXT(\"m_%03d\"), FMath::RoundToInt(float(Kk) * GXGearCCShotEvery)); }\n"
         "\t\t\telse if (!(ShotMask & 1) && Gs2->Phase == EXGearCCPhase::Playing && El >= 1.0f) { ShotMask |= 1; Nm = TEXT(\"s_1_start\"); }\n"
         "\t\t\telse if (!(ShotMask & 2) && Gs2->Phase == EXGearCCPhase::Endgame && El >= Gs2->EndgameAtSec + 1.0f) { ShotMask |= 2; Nm = TEXT(\"s_2_endgame\"); }\n"
         "\t\t\telse if (!(ShotMask & 4) && ShotEndT >= 1.0f) { ShotMask |= 4; Nm = TEXT(\"s_3_ended\"); }\n"
         "\t\t\telse if (ShotEvDue >= 0.f && El >= ShotEvDue) { Nm = ShotEvName; ShotEvDue = -1.f; ShotLastEvT = El; }\n"
         "\t\t\tif (!Nm.IsEmpty())\n"
         "\t\t\t{\n"
         "\t\t\t\tif (GXGearCCShotPair != 0) { ShotName = Nm; ShotStep = 1; }\n"
         "\t\t\t\telse { FlowShot(*Nm); }\n"
         "\t\t\t}\n"
         "\t\t}\n"
         "\t}\n"),
    ])
    return 0


if __name__ == "__main__":
    sys.exit(main())
