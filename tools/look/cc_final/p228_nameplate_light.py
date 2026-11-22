# -*- coding: utf-8 -*-
"""p228 — 名札の見え方（Ric 2026-11-23・docs/78 §5p-3・§5p-4）。見えだけ（試合の数・判定・複製は変えない）。
   B-1 味方の新しい見え（xgear.CCHudAllyLook 1 = 既定 / 0 = 前）: 菱形の印・四角い囲い・HP の棒を描かない。
       見えている間（船体の点への見通しが 1 本でも通る）= 役の字と名前だけ / 壁越し（3 本とも塞がれた）= HUD には何も描かない。
       味方の影分身 = 何も描かない（名前が無い = 分身）。敵の見え方は前のまま。
   B-2 壁越しの味方 = 機体の影（xgear.CCAllySil 1 = 既定 / 0 = 無し）: 体と同じメッシュの部品 AllySil（当たり無し・影無し・複製なし）に
       材 M_CC_AllySil（半透明・光を受けない・深さの検査なし・チームの濃い色のべた塗り）。画素ごとの門 = 「手前の物が、機体の手前の端より近い」ときだけ塗る。
       部品を出すのは、見通しの点（3 本）のうち 1 本でも塞がれている間だけ。味方だけ・自機と分身と敵には付けない・描かないサーバーでは作らない。
   B-3 名札の字（味方と敵）= 細い書体（欧文 Roboto-Light + 日本語 Content/XGearFonts/XGearJPLight.ttf = assets/fonts/NotoSansJP-Light.ttf）・
       大きさ xgear.CCHudNamePx（1080p の画素・既定 15・0 = 前の書体と大きさ = 陰性対照）。ほかの HUD の字の下限（22 px）は変えない。
   content: tools/ue/24_build_cc_team_rim.py v5（M_CC_AllySil）・tools/xgear_cache.py の成果物の検査 / tools/xgear_ready.py = Light の書体を写す。
   py -3 -X utf8 tools/look/cc_final/p228_nameplate_light.py [--root <リポジトリの根の写し>]"""
import argparse
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE_REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))


def T(s):
    """行頭の 4 空白の組をタブへ（この台本の中の C++ は 4 空白で書く）"""
    out = []
    for ln in s.split("\n"):
        n = 0
        while ln.startswith("    ", n * 4):
            n += 1
        out.append("\t" * n + ln[n * 4:])
    return "\n".join(out)


def rep(s, a, b, name, n=1):
    if s.count(a) != n:
        raise SystemExit("anchor %d（期待 %d）in %s: %s" % (s.count(a), n, name, a[:110]))
    return s.replace(a, b)


def load(p):
    raw = open(p, "rb").read()
    return (b"\r\n" in raw), raw.decode("utf-8").replace("\r\n", "\n")


PENDING = []   # 全部の錨が通ってから書く（途中で止まっても半端に書かない）


def save(p, crlf, s):
    PENDING.append((p, (s.replace("\n", "\r\n") if crlf else s).encode("utf-8")))


def flush():
    for p, data in PENDING:
        with open(p, "wb") as fh:
            fh.write(data)


# ════════════════════════════════════════════════════════════════ C++
HUD_CVAR = T('''static int32 GXGearCCHudAllyLook = 1;
static FAutoConsoleVariableRef CVarXGearCCHudAllyLook(TEXT("xgear.CCHudAllyLook"), GXGearCCHudAllyLook,
    TEXT("CC p228（Ric 2026-11-23・docs/78 §5p-3）: 味方の名札の見え。1 = 既定 = 見えている間は役の字と名前だけ（菱形・四角い囲い・HP の棒なし）・壁越しは HUD に何も描かない（機体の影 = xgear.CCAllySil）/ 0 = 前の見え。UMG の版（xgear.CCHudLook 2）だけ"));
''')

HUD_ALLY = T('''                    // 🔴 p228（Ric 2026-11-23・docs/78 §5p-3）: 味方の新しい見え = 菱形・四角い囲い・HP の棒を描かない。
                    //    見えている間（船体の点への見通しが 1 本でも通る = 敵の印と同じ 3 点）= 役の字と名前だけ / 壁越し = HUD には何も描かない（機体の影だけ）。
                    //    味方の影分身 = 何も描かない（名前が無い = 分身）。読む値は前と同じ（味方の位置・役・名札 = 元から味方に届いている物）
                    if (bAlly && LookIsList() && GXGearCCHudAllyLook != 0)
                    {
                        if (TsH && TsH->Decoys.Contains(Ot)) { ++LookAllyDecoyN; continue; }
                        const int32 LosA = (Ot->AllyLosN >= 0 && Ot->AllyLosFrame + 2 >= GFrameCounter) ? Ot->AllyLosN : XGearCCVfx::HullLosN(GetWorld(), Ot, CamP);
                        if (LosA <= 0) { ++LookAllyHiddenN; continue; }
                        const FVector SpA = Project(Top);
                        if (SpA.Z <= 0.f || SpA.X < 0.f || SpA.X > W || SpA.Y < 0.f || SpA.Y > H) { continue; }
                        float Xc = float(SpA.X), Yt = float(SpA.Y);
                        if (Ot->Hull)
                        {
                            // 字の置き場 = 船体の箱の画面の上の辺のすぐ上（囲いは描かない）
                            const FVector ExA = Ot->Hull->GetScaledBoxExtent();
                            const FTransform TfA = Ot->Hull->GetComponentTransform();
                            float AX0 = 1e9f, AY0 = 1e9f, AX1 = -1e9f;
                            bool bAllA = true;
                            for (int32 c = 0; c < 8; ++c)
                            {
                                const FVector Pc = Project(TfA.TransformPosition(FVector((c & 1) ? ExA.X : -ExA.X, (c & 2) ? ExA.Y : -ExA.Y, (c & 4) ? ExA.Z : -ExA.Z)));
                                if (Pc.Z <= 0.f) { bAllA = false; break; }
                                AX0 = FMath::Min(AX0, float(Pc.X)); AX1 = FMath::Max(AX1, float(Pc.X)); AY0 = FMath::Min(AY0, float(Pc.Y));
                            }
                            if (bAllA && AX1 - AX0 < W * 0.6f) { Xc = (AX0 + AX1) * 0.5f; Yt = AY0 - H * 0.006f; }
                        }
                        const float NPxA = (LookNamePx() > 0.f) ? LookNamePx() : H * 0.0205f;
                        const FString NmA = (DistM > 45.f || Ot->NameTag.IsEmpty()) ? FString(LookRoleGlyph(Ot->RoleIdx)) : FString::Printf(TEXT("%s %s"), LookRoleGlyph(Ot->RoleIdx), *Ot->NameTag);
                        const FLinearColor TcA = XGearCCCfg::TeamColor(Ot->Team, Me->Team);
                        const float YA = FMath::Max(Yt - NPxA * 1.45f, H * 0.01f);
                        if (LookNamePx() > 0.f) { LookNameAt(Xc, YA, NmA, TcA); } else { LookTextAt(Xc, YA, NmA, TcA, 1.7f * H / 1080.f, 1); }
                        ++LookAllyNameN;
                        continue;
                    }
''')

HUD_GLYPH_OLD = "\t\t\t\t\t\tif (LookIsList()) { LookTextAt(Sp.X, Sp.Y - R - H * 0.038f, LookRoleGlyph(Ot->RoleIdx), Tc, 1.9f * H / 1080.f, 1); } else {\n"
HUD_GLYPH_NEW = ("\t\t\t\t\t\tif (LookIsList()) { if (LookNamePx() > 0.f) { LookNameAt(Sp.X, Sp.Y - R - LookNamePx() * 1.45f - H * 0.004f, LookRoleGlyph(Ot->RoleIdx), Tc); }   // p228: 名札の字 = 細い書体・小さく\n"
                 "\t\t\t\t\t\t                     else { LookTextAt(Sp.X, Sp.Y - R - H * 0.038f, LookRoleGlyph(Ot->RoleIdx), Tc, 1.9f * H / 1080.f, 1); } } else {\n")
HUD_NAME_OLD = ("\t\t\t\t\t\tif (LookIsList()) { LookTextAt(Sp.X, By - Bh * 1.2f - H * 0.026f, (bAlly && DistM > 45.f) ? FString(LookRoleGlyph(Ot->RoleIdx)) : "
                "FString::Printf(TEXT(\"%s %s\"), LookRoleGlyph(Ot->RoleIdx), *Ot->NameTag), Tc, 1.7f * H / 1080.f, 1); } else {\n")
HUD_NAME_NEW = ("\t\t\t\t\t\tif (LookIsList()) { const FString NmE = (bAlly && DistM > 45.f) ? FString(LookRoleGlyph(Ot->RoleIdx)) : FString::Printf(TEXT(\"%s %s\"), LookRoleGlyph(Ot->RoleIdx), *Ot->NameTag);\n"
                "\t\t\t\t\t\t                     if (LookNamePx() > 0.f) { LookNameAt(Sp.X, By - Bh * 1.2f - LookNamePx() * 1.45f, NmE, Tc); }   // p228: 名札の字 = 細い書体・小さく\n"
                "\t\t\t\t\t\t                     else { LookTextAt(Sp.X, By - Bh * 1.2f - H * 0.026f, NmE, Tc, 1.7f * H / 1080.f, 1); } } else {\n")

HUD_LOG_ANCHOR = "\tif (ExtrasLogged % 600 == 0 && bV2) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-HUD] 機体を囲む枠: 描いた %d 回（累計・見通しの在る機体だけ）\"), LookBracketN); }\n"
HUD_LOG_NEW = ("\tif (ExtrasLogged % 600 == 0 && bV2) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-HUD] 味方の名札（p228・xgear.CCHudAllyLook %d）: 役の字と名前を描いた %d 回・壁越しで描かなかった %d 回・分身で描かなかった %d 回（累計）｜ 名札の字 %.1f px（この画面・0 = 前の書体と大きさ）\"),\n"
               "\t\tGXGearCCHudAllyLook, LookAllyNameN, LookAllyHiddenN, LookAllyDecoyN, LookNamePx()); }\n")

LOOK_CVAR = T('''
// 🔴 p228（Ric 2026-11-23・docs/78 §5p-3・§5p-4）: 名札の字（味方と敵）= 細い書体・小さく。ほかの HUD の字の下限（LookMinPx）は変えない
static float GXGearCCHudNamePx = 15.f;
static FAutoConsoleVariableRef CVarXGearCCHudNamePx(TEXT("xgear.CCHudNamePx"), GXGearCCHudNamePx,
    TEXT("CC p228: 名札（機体の上の役の字と名前・味方と敵）の字の大きさ = 1080p の画素（em）。既定 15・下限 9。0 以下 = 前の書体（Regular）と前の大きさ（陰性対照）"));
''')

LOOK_FUNCS = T('''// 🔴 p228: 名札の字 = 細い書体（XGearCCCfg::HudFontLight）・名札だけの大きさ（xgear.CCHudNamePx × 画面の高さ ÷ 1080）。中央ぞろえ・Y = 字の上端
float AXGearCCHUD::LookNamePx() const
{
    if (GXGearCCHudNamePx <= 0.f) { return 0.f; }
    return FMath::Max(GXGearCCHudNamePx, 9.f) * (Canvas ? float(Canvas->ClipY) : 1080.f) / 1080.f;
}
void AXGearCCHUD::LookNameAt(float X, float Y, const FString& S, const FLinearColor& Col)
{
    const float Px = FMath::Max(LookNamePx(), 9.f);
    if (GL)
    {
        FXGearCCHudText Tn;
        Tn.Pos = FVector2f(X, Y); Tn.S = S; Tn.Px = Px; Tn.Col = Col; Tn.Align = 1; Tn.Face = 1;
        GL->Texts.Add(Tn);
        return;
    }
    if (!Canvas) { return; }
    FCanvasTextItem It(FVector2D(X, Y), FText::FromString(S), XGearCCCfg::HudFontLight(), Col);
    It.bCentreX = true;
    It.Scale = FVector2D(Px / KPx, Px / KPx);
    It.EnableShadow(FLinearColor(0.f, 0.f, 0.f, 0.8f));
    Canvas->DrawItem(It);
}
''')

WID_FONTOF_OLD = T('''    FSlateFontInfo FontOf(float Px, int32 OutlinePx)
    {
        FSlateFontInfo Fi(XGearCCCfg::HudFont(), FMath::Max(1.f, Px * 0.75f));
''')
WID_FONTOF_NEW = T('''    // p228: Face 1 = 名札の細い書体（XGearCCCfg::HudFontLight・無ければ Regular へ落ちる）
    FSlateFontInfo FontOf(float Px, int32 OutlinePx, int32 Face = 0)
    {
        FSlateFontInfo Fi((Face == 1) ? XGearCCCfg::HudFontLight() : XGearCCCfg::HudFont(), FMath::Max(1.f, Px * 0.75f));
''')
WID_MEAS_OLD = T('''FVector2f UXGearCCHudWidget::MeasurePx(const FString& S, float Px)
{
    if (!FSlateApplication::IsInitialized() || !FSlateApplication::Get().GetRenderer()) { return FVector2f(float(S.Len()) * Px * 0.6f, Px * 1.25f); }
    const TSharedRef<FSlateFontMeasure> Fm = FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
    const FVector2D Sz = Fm->Measure(S, FontOf(Px, 0), 1.f);
''')
WID_MEAS_NEW = T('''FVector2f UXGearCCHudWidget::MeasurePx(const FString& S, float Px, int32 Face)
{
    if (!FSlateApplication::IsInitialized() || !FSlateApplication::Get().GetRenderer()) { return FVector2f(float(S.Len()) * Px * 0.6f, Px * 1.25f); }
    const TSharedRef<FSlateFontMeasure> Fm = FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
    const FVector2D Sz = Fm->Measure(S, FontOf(Px, 0, Face), 1.f);
''')
WID_PAINT_OLD = T('''        const TSharedRef<FSlateFontMeasure> Fm = FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
        for (const FXGearCCHudText& T : List.Texts)
        {
            if (T.S.IsEmpty() || T.Col.A <= 0.01f) { continue; }
            const float PxL = T.Px * Inv;
            const FSlateFontInfo Fi = FontOf(PxL, PxL >= 22.f ? 2 : 1);
            float X = T.Pos.X * Inv;
            if (T.Align != 0)
            {
                const float Wd = float(Fm->Measure(T.S, FontOf(PxL, 0), 1.f).X);
                X -= (T.Align == 1) ? Wd * 0.5f : Wd;
            }
''')
WID_PAINT_NEW = T('''        const TSharedRef<FSlateFontMeasure> Fm = FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
        // p228: 名札の字（Face 1 = 細い書体）= 1 画素の暗い縁 + 影（1 画素ずらした暗い字を 1 層下に）。太い縁は細い線を呑むので 1 画素まで
        bool bAnyName = false;
        for (const FXGearCCHudText& T : List.Texts)
        {
            if (T.Face != 1 || T.S.IsEmpty() || T.Col.A <= 0.01f) { continue; }
            const float PxS = T.Px * Inv;
            const FSlateFontInfo FiS = FontOf(PxS, 0, 1);
            float Xs = T.Pos.X * Inv;
            if (T.Align != 0)
            {
                const float WdS = float(Fm->Measure(T.S, FiS, 1.f).X);
                Xs -= (T.Align == 1) ? WdS * 0.5f : WdS;
            }
            FSlateDrawElement::MakeText(Out, L, G.ToPaintGeometry(FSlateLayoutTransform(FVector2f(Xs + 1.f * Inv, T.Pos.Y * Inv + 1.f * Inv))), T.S, FiS, ESlateDrawEffect::None,
                                        FLinearColor(0.f, 0.f, 0.01f, 0.8f * T.Col.A));
            bAnyName = true;
        }
        if (bAnyName) { ++L; }
        for (const FXGearCCHudText& T : List.Texts)
        {
            if (T.S.IsEmpty() || T.Col.A <= 0.01f) { continue; }
            const float PxL = T.Px * Inv;
            const FSlateFontInfo Fi = FontOf(PxL, (T.Face == 1) ? 1 : (PxL >= 22.f ? 2 : 1), T.Face);
            float X = T.Pos.X * Inv;
            if (T.Align != 0)
            {
                const float Wd = float(Fm->Measure(T.S, FontOf(PxL, 0, T.Face), 1.f).X);
                X -= (T.Align == 1) ? Wd * 0.5f : Wd;
            }
''')

CFG_FONT_OLD = "\treturn GFont;\n}\n}   // namespace XGearCCCfg\n"
CFG_FONT_NEW = "\treturn GFont;\n}\n" + T('''
// 🔴 p228（Ric 2026-11-23・docs/78 §5p-3）: 名札の細い書体 = 欧文 Roboto-Light（エンジン同梱）+ 日本語 Content/XGearFonts/XGearJPLight.ttf
//    （= assets/fonts/NotoSansJP-Light.ttf を xgear_ready.py が写した物・SIL OFL 1.1）。無ければ Regular の書体へ落ちて 1 回だけ 🔴（黙って落ちない）
UFont* HudFontLight()
{
    static UFont* GFontL = nullptr;
    static bool bTriedL = false;
    UFont* Reg = HudFont();
    UFont* Base = GEngine ? GEngine->GetSmallFont() : nullptr;
    if (GXGearCCHudFont == 0 || !Base || !Reg) { return Reg; }
    if (GFontL) { return GFontL; }
    if (bTriedL) { return Reg; }
    bTriedL = true;
    const FString JpL = FPaths::ProjectContentDir() / TEXT("XGearFonts") / TEXT("XGearJPLight.ttf");
    const FString RbL = FPaths::EngineContentDir() / TEXT("Slate/Fonts/Roboto-Light.ttf");
    const bool bJp = IFileManager::Get().FileExists(*JpL), bRb = IFileManager::Get().FileExists(*RbL);
    if (!bJp || !bRb)
    {
        UE_LOG(LogTemp, Error, TEXT("[CC-FONT] 🔴 名札の細い書体が無い（欧文 %s = %s / 日本語 %s = %s）= 名札は Regular の書体のまま（assets/fonts/NotoSansJP-Light.ttf を置いて xgear_ready.py）"),
               *RbL, bRb ? TEXT("在る") : TEXT("無い"), *JpL, bJp ? TEXT("在る") : TEXT("無い"));
        return Reg;
    }
    UFont* F = NewObject<UFont>(GetTransientPackage(), TEXT("XGearCCHudFontLight"));
    F->AddToRoot();
    F->FontCacheType = EFontCacheType::Runtime;
    F->LegacyFontSize = Base->LegacyFontSize;
    FTypefaceEntry& D = F->CompositeFont.DefaultTypeface.Fonts.AddDefaulted_GetRef();
    D.Name = TEXT("Light");
    D.Font = FFontData(RbL, EFontHinting::Default, EFontLoadingPolicy::LazyLoad);
    FTypefaceEntry& Fb = F->CompositeFont.FallbackTypeface.Typeface.Fonts.AddDefaulted_GetRef();
    Fb.Name = TEXT("Light");
    Fb.Font = FFontData(JpL, EFontHinting::Default, EFontLoadingPolicy::LazyLoad);
    GFontL = F;
    UE_LOG(LogTemp, Warning, TEXT("[CC-FONT] 名札の書体（Light）= 欧文 %s + 日本語 %s（置き場 Content/XGearFonts の書体）・大きさ %d"),
           *FPaths::GetCleanFilename(RbL), *FPaths::GetCleanFilename(JpL), F->LegacyFontSize);
    return GFontL;
}
''') + "}   // namespace XGearCCCfg\n"

VFX_DEF = T('''// 🔴 p228（docs/78 §5p-3）: 味方の機体の見通し = カメラから船体の箱の中の 3 点（低い点・中心・上端の少し下 = FoeSeen と同じ点）のうち通った本数（0〜3）。
//    0 = 壁越し（名札を描かない）/ 3 未満 = 一部が隠れている（機体の影の部品を出す）。味方だけに使う（敵の物差しは FoeSeen のまま）
int32 HullLosN(UWorld* W, const AXGearCCPawn* P, const FVector& CamP)
{
    if (!W || !P) { return 3; }
    FCollisionObjectQueryParams Obj;
    Obj.AddObjectTypesToQuery(ECC_WorldStatic);
    const FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCAllyLos), false);
    FHitResult H;
    const float TopZ = P->Hull ? FMath::Max(4.f, float(P->Hull->GetScaledBoxExtent().Z) - 6.f) : 30.f;
    int32 N = 0;
    for (const float Zo : { 60.f, 0.f, TopZ })
    {
        if (!W->LineTraceSingleByObjectType(H, CamP, P->GetActorLocation() + FVector(0.f, 0.f, Zo), Obj, Q)) { ++N; }
    }
    return N;
}

''')

PAWN_CVAR = T('''// 🔴 p228（Ric 2026-11-23・docs/78 §5p-3）: 壁越しの味方 = 機体の影（チームの色で塗った機体の形）だけ。見えだけ・味方だけ・複製なし
static int32 GXGearCCAllySil = 1;
static FAutoConsoleVariableRef CVarXGearCCAllySil(TEXT("xgear.CCAllySil"), GXGearCCAllySil,
    TEXT("CC p228: 壁越しの味方を機体の影（チームの色のべた塗り・材 M_CC_AllySil）で見せる。1 = 既定 / 0 = 出さない。xgear.CCFxLook 2 のときだけ・自機と分身と敵には付けない"));
static float GXGearCCAllySilOp = 0.55f;
static FAutoConsoleVariableRef CVarXGearCCAllySilOp(TEXT("xgear.CCAllySilOp"), GXGearCCAllySilOp, TEXT("CC p228: 味方の影の濃さ（0〜1・既定 0.55）"));
static float GXGearCCAllySilGlow = 5.0f;
static FAutoConsoleVariableRef CVarXGearCCAllySilGlow(TEXT("xgear.CCAllySilGlow"), GXGearCCAllySilGlow, TEXT("CC p228: 味方の影の色の明るさ（既定 5 = 色の殻と同じ・盤面 B の露出）"), ECVF_Cheat);
static UMaterialInterface* XGearCCAllySilMat()
{
    static TWeakObjectPtr<UMaterialInterface> Cache;
    static bool bTried = false;
    if (!Cache.IsValid() && !bTried)
    {
        bTried = true;
        Cache = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/Materials/M_CC_AllySil.M_CC_AllySil"), nullptr, LOAD_NoWarn | LOAD_Quiet);
        if (Cache.IsValid()) { Cache->AddToRoot(); }
        if (Cache.IsValid()) { UE_LOG(LogTemp, Warning, TEXT("[CC-LOOK] 味方の影の材: 読めた（/Game/XGear/Materials/M_CC_AllySil）")); }
        else { UE_LOG(LogTemp, Error, TEXT("[CC-LOOK] 🔴 味方の影の材が無い（/Game/XGear/Materials/M_CC_AllySil）= 壁越しの味方は何も出ない（content の工程 24_build_cc_team_rim.py v5 を回す）")); }
    }
    return Cache.Get();
}

''')

PAWN_TICK = T('''// 🔴 p228（Ric 2026-11-23・docs/78 §5p-3）: 壁越しの味方 = 機体の影。毎フレーム（描く機械だけ）:
//    対象 = 手元のチームの味方（人が操る手元の自機・味方の影分身・敵・倒れた機体・隠した胴体は外）。
//    部品を出すのは、船体の 3 点への見通しが 1 本でも塞がれている間だけ（全部見えている味方には部品ごと出さない = 手前に立つ敵を塗らない）。
//    画素ごとの門は材（M_CC_AllySil）: 「手前の物が、機体の手前の端（ObjPos から Radius 手前）より近い」画素だけ塗る = 機体の自分の面は塗らない。
//    見通しの本数は AllyLosN / AllyLosFrame に控える = HUD（味方の名札）が同じ数を読む（線を二度引かない）。
void AXGearCCPawn::TickAllySil()
{
    UWorld* W = GetWorld();
    if (!W || GetNetMode() == NM_DedicatedServer || !Body) { return; }
    static int32 SilShownAcc = 0, SilClearAcc = 0, SilOutAcc = 0, SilFlipLogN = 0;
    static double SilLogT = -99.0;
    // 🔴 手元の人の機体が居て、そのチームと同じときだけ（居ない間は誰にも付けない = 参加の直後・持ち主が届く前に、敵へ付く道を作らない = docs/86 N-10）
    APlayerController* PC = W->GetFirstPlayerController();
    const AXGearCCPawn* MeP = (PC && PC->IsLocalController()) ? Cast<AXGearCCPawn>(PC->GetPawn()) : nullptr;
    const int32 Lt = MeP ? MeP->Team : -1;
    bool bWant = GXGearCCAllySil != 0 && XGearCCCfg::FxLook() >= 2 && MeP && MeP != this && Team == Lt && !bDead && !bShipHidden && Body->IsVisible();
    if (bWant)
    {
        const AXGearCCTeamState* Ts = AXGearCCTeamState::Get(W, Lt);
        if (Ts && Ts->Decoys.Contains(this)) { bWant = false; }   // 味方の影分身には付けない
    }
    FVector CamP = FVector::ZeroVector;
    FRotator CamR = FRotator::ZeroRotator;
    int32 LosN = 3;
    if (bWant)
    {
        PC->GetPlayerViewPoint(CamP, CamR);
        LosN = XGearCCVfx::HullLosN(W, this, CamP);
        AllyLosN = LosN;
        AllyLosFrame = GFrameCounter;
    }
    else { AllyLosN = -1; }
    UMaterialInterface* Mat = (bWant && LosN < 3) ? XGearCCAllySilMat() : nullptr;
    const bool bShow = Mat != nullptr;
    if (bShow)
    {
        if (!AllySil)
        {
            AllySil = NewObject<UStaticMeshComponent>(this);
            AllySil->SetupAttachment(Body);
            AllySil->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            AllySil->SetGenerateOverlapEvents(false);
            AllySil->SetCastShadow(false);
            AllySil->SetCanEverAffectNavigation(false);
            AllySil->RegisterComponent();
            AllySil->SetVisibility(false);   // 下の「出した」の行が最初の 1 回も出る
            static int32 SilMakeLogN = 0;
            if (SilMakeLogN < 12) { ++SilMakeLogN; UE_LOG(LogTemp, Warning, TEXT("[CC-LOOK] 味方の影の部品を作った %s: 当たり %d（0 = 無し）・重なり %d・登録 %d・複製 %d・影 %d"), *GetName(),
                int32(AllySil->GetCollisionEnabled()), AllySil->GetGenerateOverlapEvents() ? 1 : 0, AllySil->IsRegistered() ? 1 : 0, AllySil->GetIsReplicated() ? 1 : 0, AllySil->CastShadow ? 1 : 0); }
        }
        bool bRepaint = false;
        if (!AllySilMID || AllySilMID->Parent != Mat) { AllySilMID = UMaterialInstanceDynamic::Create(Mat, this); bRepaint = true; }
        if (AllySil->GetStaticMesh() != Body->GetStaticMesh()) { AllySil->SetStaticMesh(Body->GetStaticMesh()); bRepaint = true; }
        if (bRepaint) { for (int32 mi = 0; mi < AllySil->GetNumMaterials(); ++mi) { AllySil->SetMaterial(mi, AllySilMID); } }
        // 機体の手前の端 = 体の部品の箱（世界の軸）の、カメラの向きへの張り出し
        const FBoxSphereBounds Bd = Body->Bounds;
        const FVector Dir = (CamP - Bd.Origin).GetSafeNormal();
        const float Rad = float(FMath::Abs(Dir.X) * Bd.BoxExtent.X + FMath::Abs(Dir.Y) * Bd.BoxExtent.Y + FMath::Abs(Dir.Z) * Bd.BoxExtent.Z);
        AllySilMID->SetVectorParameterValue(TEXT("ObjPos"), FLinearColor(float(Bd.Origin.X), float(Bd.Origin.Y), float(Bd.Origin.Z), 0.f));
        AllySilMID->SetScalarParameterValue(TEXT("Radius"), Rad);
        AllySilMID->SetVectorParameterValue(TEXT("TeamColor"), XGearCCCfg::TeamColor(Team, Lt));
        AllySilMID->SetScalarParameterValue(TEXT("Opacity"), FMath::Clamp(GXGearCCAllySilOp, 0.f, 1.f));
        AllySilMID->SetScalarParameterValue(TEXT("Glow"), FMath::Clamp(GXGearCCAllySilGlow, 0.f, 12.f));
    }
    if (AllySil && AllySil->IsVisible() != bShow)
    {
        AllySil->SetVisibility(bShow);
        if (SilFlipLogN < 120) { ++SilFlipLogN; UE_LOG(LogTemp, Warning, TEXT("[CC-LOOK] 味方の影 %s: %s（見通し %d / 3・t %.2f）"), *GetName(), bShow ? TEXT("出した") : TEXT("隠した"), LosN, W->GetTimeSeconds()); }
    }
    if (bShow) { ++SilShownAcc; } else if (bWant) { ++SilClearAcc; } else { ++SilOutAcc; }
    const double Now = FPlatformTime::Seconds();
    if (Now - SilLogT >= 10.0)
    {
        if (SilLogT > 0.0)
        {
            UE_LOG(LogTemp, Warning, TEXT("[CC-LOOK] 味方の影（p228・xgear.CCAllySil %d・濃さ %.2f）: この 10 秒の 機体 × フレーム = 影を出した %d・全部見えていて出さなかった %d・対象の外（自機・敵・分身・倒れた・切）%d ｜ 材 %s"),
                   GXGearCCAllySil, GXGearCCAllySilOp, SilShownAcc, SilClearAcc, SilOutAcc, (GXGearCCAllySil != 0) ? (XGearCCAllySilMat() ? TEXT("在る") : TEXT("🔴 無い")) : TEXT("—（切）"));
        }
        SilLogT = Now;
        SilShownAcc = 0; SilClearAcc = 0; SilOutAcc = 0;
    }
}

''')


def patch_cpp(X):
    # ---- XGearCCHUD.cpp
    p = os.path.join(X, "XGearCCHUD.cpp")
    cr, s = load(p)
    s = rep(s, "static int32 GXGearCCHud = 1;\n", HUD_CVAR + "static int32 GXGearCCHud = 1;\n", "HUD.cpp cvar")
    s = rep(s, "\t\t\t\t\tFVector Sp = Project(Top);\n", HUD_ALLY + "\t\t\t\t\tFVector Sp = Project(Top);\n", "HUD.cpp ally")
    s = rep(s, HUD_GLYPH_OLD, HUD_GLYPH_NEW, "HUD.cpp glyph")
    s = rep(s, HUD_NAME_OLD, HUD_NAME_NEW, "HUD.cpp name")
    s = rep(s, HUD_LOG_ANCHOR, HUD_LOG_ANCHOR + HUD_LOG_NEW, "HUD.cpp log")
    save(p, cr, s)
    # ---- XGearCCHUD.h
    p = os.path.join(X, "XGearCCHUD.h")
    cr, s = load(p)
    s = rep(s, "\tfloat LookTextH(float Scale);\n",
            "\tfloat LookTextH(float Scale);\n"
            "\tvoid LookNameAt(float X, float Y, const FString& S, const FLinearColor& Col);   // p228: 名札の字（細い書体・名札だけの大きさ・中央ぞろえ）\n"
            "\tfloat LookNamePx() const;                                                       // p228: 名札の字の大きさ（この画面の画素・0 = 前の書体と大きさ）\n", "HUD.h decl")
    s = rep(s, "\tint32 LookBracketN = 0;\n",
            "\tint32 LookBracketN = 0;\n"
            "\tint32 LookAllyNameN = 0, LookAllyHiddenN = 0, LookAllyDecoyN = 0;   // p228: 味方の名札の計器（描いた・壁越しで描かなかった・分身で描かなかった）\n", "HUD.h counters")
    save(p, cr, s)
    # ---- XGearCCHUDLook.cpp
    p = os.path.join(X, "XGearCCHUDLook.cpp")
    cr, s = load(p)
    s = rep(s, "#include \"GameFramework/PlayerController.h\"\n\nusing namespace XGearCC;\n",
            "#include \"GameFramework/PlayerController.h\"\n#include \"HAL/IConsoleManager.h\"   // p228: xgear.CCHudNamePx\n\nusing namespace XGearCC;\n" + LOOK_CVAR, "HUDLook.cpp cvar")
    s = rep(s, "float AXGearCCHUD::LookTextW(const FString& S, float Scale) { return LTextW(Canvas, XGearCCCfg::HudFont(), S, Scale); }\n",
            LOOK_FUNCS + "float AXGearCCHUD::LookTextW(const FString& S, float Scale) { return LTextW(Canvas, XGearCCCfg::HudFont(), S, Scale); }\n", "HUDLook.cpp funcs")
    save(p, cr, s)
    # ---- XGearCCHudWidget.h / .cpp
    p = os.path.join(X, "XGearCCHudWidget.h")
    cr, s = load(p)
    s = rep(s, "struct FXGearCCHudText { FVector2f Pos = FVector2f::ZeroVector; FString S; float Px = 16.f; FLinearColor Col = FLinearColor::White; int32 Align = 0; };\n",
            "struct FXGearCCHudText { FVector2f Pos = FVector2f::ZeroVector; FString S; float Px = 16.f; FLinearColor Col = FLinearColor::White; int32 Align = 0; int32 Face = 0; };   // p228: Face 1 = 名札の細い書体\n", "Widget.h struct")
    s = rep(s, "\tstatic FVector2f MeasurePx(const FString& S, float Px);\n", "\tstatic FVector2f MeasurePx(const FString& S, float Px, int32 Face = 0);\n", "Widget.h measure")
    save(p, cr, s)
    p = os.path.join(X, "XGearCCHudWidget.cpp")
    cr, s = load(p)
    s = rep(s, WID_FONTOF_OLD, WID_FONTOF_NEW, "Widget.cpp FontOf")
    s = rep(s, WID_MEAS_OLD, WID_MEAS_NEW, "Widget.cpp MeasurePx")
    s = rep(s, WID_PAINT_OLD, WID_PAINT_NEW, "Widget.cpp paint")
    save(p, cr, s)
    # ---- XGearCCCfg.h / .cpp
    p = os.path.join(X, "XGearCCCfg.h")
    cr, s = load(p)
    s = rep(s, "\tclass UFont* HudFont();\n",
            "\tclass UFont* HudFont();\n\tclass UFont* HudFontLight();   // p228: 名札の細い書体（欧文 Roboto-Light + 日本語 XGearJPLight.ttf）。無ければ HudFont() へ落ちて 1 回だけ 🔴\n", "Cfg.h")
    save(p, cr, s)
    p = os.path.join(X, "XGearCCCfg.cpp")
    cr, s = load(p)
    s = rep(s, CFG_FONT_OLD, CFG_FONT_NEW, "Cfg.cpp HudFontLight")
    save(p, cr, s)
    # ---- XGearCCVfx.h / .cpp
    p = os.path.join(X, "XGearCCVfx.h")
    cr, s = load(p)
    s = rep(s, "\tbool FoeSeen(class UWorld* W, const AXGearCCPawn* P, int32 LocalTeam);\n",
            "\tbool FoeSeen(class UWorld* W, const AXGearCCPawn* P, int32 LocalTeam);\n"
            "\tint32 HullLosN(class UWorld* W, const AXGearCCPawn* P, const FVector& CamP);   // p228: 味方の機体の見通し（船体の 3 点のうち通った本数 0〜3）\n", "Vfx.h")
    save(p, cr, s)
    p = os.path.join(X, "XGearCCVfx.cpp")
    cr, s = load(p)
    s = rep(s, "void KillPawn(UWorld* W, const AXGearCCPawn* Victim, int32 LocalTeam)\n{\n", VFX_DEF + "void KillPawn(UWorld* W, const AXGearCCPawn* Victim, int32 LocalTeam)\n{\n", "Vfx.cpp")
    save(p, cr, s)
    # ---- XGearCCPawn.h / .cpp
    p = os.path.join(X, "XGearCCPawn.h")
    cr, s = load(p)
    s = rep(s, "\tbool bTeamTintOn = false;   // p219: 色の膜（xgear.CCFxP1 のビット 4）を当てたか\n",
            "\tbool bTeamTintOn = false;   // p219: 色の膜（xgear.CCFxP1 のビット 4）を当てたか\n"
            "\tUPROPERTY() TObjectPtr<class UStaticMeshComponent> AllySil;            // p228: 壁越しの味方の影（体と同じメッシュ・当たり無し・複製なし）\n"
            "\tUPROPERTY() TObjectPtr<class UMaterialInstanceDynamic> AllySilMID;     // p228\n"
            "\tint32 AllyLosN = -1;          // p228: カメラから船体の 3 点への見通しの本数（−1 = このフレームは測っていない）。HUD の味方の名札が読む\n"
            "\tuint64 AllyLosFrame = 0;      // p228: 測ったフレーム\n", "Pawn.h fields")
    s = rep(s, "\tvoid TickSlopeStats(float Dt);\n", "\tvoid TickSlopeStats(float Dt);\n\tvoid TickAllySil();   // p228: 壁越しの味方の影（見えだけ）\n", "Pawn.h decl")
    save(p, cr, s)
    p = os.path.join(X, "XGearCCPawn.cpp")
    cr, s = load(p)
    s = rep(s, "static int32 GXGearCCCamCollide = 1;\n", PAWN_CVAR + "static int32 GXGearCCCamCollide = 1;\n", "Pawn.cpp cvar")
    s = rep(s, "bool AXGearCCPawn::WantTeamRim() const\n{\n", PAWN_TICK + "bool AXGearCCPawn::WantTeamRim() const\n{\n", "Pawn.cpp TickAllySil")
    s = rep(s, "\tTickSlopeStats(DeltaSeconds);\n\tTickFallLog(DeltaSeconds);\n",
            "\tTickAllySil();   // p228: 壁越しの味方の影（胴体を隠す口・縁の光の塗り直しの後）\n\tTickSlopeStats(DeltaSeconds);\n\tTickFallLog(DeltaSeconds);\n", "Pawn.cpp call")
    save(p, cr, s)


# ════════════════════════════════════════════════════════════════ content 24・cache・ready
SIL_PY = '''

# ── p228（Ric 2026-11-23・docs/78 §5p-3）: 壁越しの味方 = 機体の影（チームの色で塗った機体の形）
#    半透明・光を受けない・深さの検査なし（壁の向こうでも描く）。画素ごとの門 = 「その画素の手前の物（SceneDepth）が、機体の手前の端より近い」ときだけ塗る:
#      手前の物までの視線の上の距離 = SceneDepth × |画素 − カメラ| ÷ PixelDepth / 機体の手前の端 = |ObjPos − カメラ| − Radius（C++ が毎フレーム書く = 体の箱の張り出し）
#    🔴 画素の自分の深さとは比べない（機体の向こう側の面が、こちら側の面で「隠れている」と数えられる）。
SIL_NAME = "M_CC_AllySil"
SIL_E = """
float3 t3 = TeamColor.rgb * TeamColor.rgb * TeamColor.rgb;
float3 sat = t3 / max(max(t3.r, t3.g), max(t3.b, 0.001));
return sat * Glow;
"""
SIL_O = """
float3 toP = Pw - CamP;
float tOcc = ScnDepth * length(toP) / max(PixDepth, 1.0);
float nearT = length(ObjPos.rgb - CamP) - Radius;
return saturate(Opacity) * saturate((nearT - tOcc) / 6.0);
"""
SIL_SCALARS = [("Opacity", 0.55), ("Glow", 5.0), ("Radius", 0.0)]


def build_sil():
    path = f"{DIR}/{SIL_NAME}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = at.create_asset(SIL_NAME, DIR, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    got = None
    for prop in ("disable_depth_test", "b_disable_depth_test"):
        try:
            m.set_editor_property(prop, True)
            got = bool(m.get_editor_property(prop))
            break
        except Exception as e:  # noqa: BLE001
            unreal.log_warning(f"[24_build_cc_team_rim] {SIL_NAME}: 属性 {prop} は無い（{e}）")
    if got is not True:
        raise RuntimeError(f"🔴 {SIL_NAME}: 深さの検査なし（bDisableDepthTest）を立てられない = 壁越しに描けない（読み戻し {got}）")
    src = {"Pw": ex(m, unreal.MaterialExpressionWorldPosition, -1100, -400),
           "CamP": ex(m, unreal.MaterialExpressionCameraPositionWS, -1100, -300),
           "ScnDepth": ex(m, unreal.MaterialExpressionSceneDepth, -1100, -200),
           "PixDepth": ex(m, unreal.MaterialExpressionPixelDepth, -1100, -100)}
    y = 0
    for nm, dv in SIL_SCALARS:
        p = ex(m, unreal.MaterialExpressionScalarParameter, -1100, y)
        p.set_editor_property("parameter_name", nm)
        p.set_editor_property("default_value", float(dv))
        src[nm] = p
        y += 90
    for nm, dv in (("TeamColor", (0.2, 0.55, 1.0, 1.0)), ("ObjPos", (0.0, 0.0, 0.0, 0.0))):
        v = ex(m, unreal.MaterialExpressionVectorParameter, -1100, y)
        v.set_editor_property("parameter_name", nm)
        v.set_editor_property("default_value", unreal.LinearColor(*dv))
        src[nm] = v
        y += 200

    def node(code, out_type, names, yy, desc):
        cu = ex(m, unreal.MaterialExpressionCustom, -600, yy)
        cu.set_editor_property("code", code)
        cu.set_editor_property("output_type", out_type)
        cu.set_editor_property("description", desc)
        ins = []
        for nm in names:
            ci = unreal.CustomInput()
            ci.set_editor_property("input_name", nm)
            ins.append(ci)
        cu.set_editor_property("inputs", ins)
        for nm in names:
            if not mel.connect_material_expressions(src[nm], "", cu, nm):
                raise RuntimeError(f"🔴 {SIL_NAME}: 入力 {nm} がつながらない")
        return cu

    ce = node(SIL_E, unreal.CustomMaterialOutputType.CMOT_FLOAT3, ["TeamColor", "Glow"], 0, "CCAllySilE")
    co = node(SIL_O, unreal.CustomMaterialOutputType.CMOT_FLOAT1, ["Pw", "CamP", "ScnDepth", "PixDepth", "ObjPos", "Radius", "Opacity"], 400, "CCAllySilO")
    if not mel.connect_material_property(ce, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR) or not mel.connect_material_property(co, "", unreal.MaterialProperty.MP_OPACITY):
        raise RuntimeError(f"🔴 {SIL_NAME}: 出力がつながらない")
    mel.recompile_material(m)
    if not eal.save_asset(path):
        raise RuntimeError(f"🔴 {SIL_NAME}: 保存できない")
    unreal.log_warning(f"=== 24_build_cc_team_rim {VER}: {SIL_NAME} を作った（{path}・深さの検査なし {got}・半透明・光を受けない）===")


build_sil()
'''

READY_OLD = ("    else:\n"
             "        _stale = [f for f in (\"XGearJP.ttf\", \"XGearJP.otf\", \"OFL.txt\") if os.path.exists(os.path.join(_font_dir, f))]\n")
READY_LIGHT = ('''    # 🔴 p228（Ric 2026-11-23・docs/78 §5p-3）: 名札の細い書体 = assets/fonts/NotoSansJP-Light.ttf → <UE>/Content/XGearFonts/XGearJPLight.ttf（中身が違うときだけ写す）。
    #   無ければ 🔴 で名指し（名札は Regular の書体へ落ちる = C++ も [CC-FONT] 🔴 を 1 回出す）・前の写しは消す = 黙って飛ばさない
    _font_l = os.path.join(REPO, "assets", "fonts", "NotoSansJP-Light.ttf")
    if os.path.exists(_font_l):
        os.makedirs(_font_dir, exist_ok=True)
        _fl = _sync(_font_l, os.path.join(_font_dir, "XGearJPLight.ttf"))
        print(f"[READY 3/6] OK  書体 NotoSansJP-Light.ttf → Content/XGearFonts/XGearJPLight.ttf（{'写した' if _fl else '同じ'}）= 名札の細い書体", flush=True)
    else:
        _stale_l = os.path.join(_font_dir, "XGearJPLight.ttf")
        if os.path.exists(_stale_l):
            os.remove(_stale_l)
        print("[READY 3/6] 🔴  書体: assets/fonts/NotoSansJP-Light.ttf は無い = 名札は Regular の書体のまま（docs/78 §5p-3・置いたら台帳も py -3 tools/asset_ledger.py --update）", flush=True)

''')
READY_ANCHOR = "    # v27 TURF: レジストリ（data/turf_balls.txt）を Content/XGear/Data へ配る（docs/31 §5）。\n"


def patch_tools(ROOT):
    p = os.path.join(ROOT, "tools", "ue", "24_build_cc_team_rim.py")
    cr, s = load(p)
    s = rep(s, 'VER = "v4"\n', 'VER = "v5"   # p228: M_CC_AllySil（壁越しの味方の影）\n', "24 VER")
    s = rep(s, "\n\nbuild_tint()\nmain()\n", SIL_PY + "build_tint()\nmain()\n", "24 tail")
    save(p, cr, s)
    p = os.path.join(ROOT, "tools", "xgear_cache.py")
    cr, s = load(p)
    s = rep(s, '"24_build_cc_team_rim.py": ["Materials/M_CC_TeamRim.uasset", "Materials/M_CC_TeamTint.uasset"],',
            '"24_build_cc_team_rim.py": ["Materials/M_CC_TeamRim.uasset", "Materials/M_CC_TeamTint.uasset", "Materials/M_CC_AllySil.uasset"],   # p228: 壁越しの味方の影の材', "cache artifacts")
    save(p, cr, s)
    p = os.path.join(ROOT, "tools", "xgear_ready.py")
    cr, s = load(p)
    if s.count(READY_OLD) != 1:
        raise SystemExit("anchor（ready の書体の節）%d" % s.count(READY_OLD))
    s = rep(s, READY_ANCHOR, READY_LIGHT + READY_ANCHOR, "ready light font")
    save(p, cr, s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=HERE_REPO)
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    patch_cpp(os.path.join(root, "tools", "ue", "cpp_src", "XGear"))
    patch_tools(root)
    flush()
    print("p228 ok: root = %s ・書いたファイル %d" % (root, len(PENDING)))


if __name__ == "__main__":
    main()
