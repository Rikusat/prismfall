# -*- coding: utf-8 -*-
# tune7: 計器（一時）= 3 つに割る絵（種類 3）の描きの数を 1 秒に 1 行出す（撮影の台本のランだけ枠が潰れて写る件の切り分け）
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

T = tp.TAB
s = tp.load("XGearCCHudWidget.cpp")
a = T * 3 + "Br.DrawAs = ESlateBrushDrawType::Box;" + tp.NL + T * 3 + "Br.Margin = FMargin(P.Margin.X, P.Margin.Y, P.Margin.Z, P.Margin.W);" + tp.NL + T * 3 + "const FPaintGeometry Pk = G.ToPaintGeometry(FVector2f(P.Size.X / K, P.Size.Y / K), FSlateLayoutTransform(K * Inv, FVector2f(P.Pos.X * Inv, P.Pos.Y * Inv)));" + tp.NL + T * 3 + "FSlateDrawElement::MakeBox(Out, L, Pk, &Br, ESlateDrawEffect::None, P.Tint);"
assert s.count(a) == 1, s.count(a)
b = a + tp.NL + T * 3 + "{ static double GDiagT = 0.0; const double Nw = FPlatformTime::Seconds(); if (Nw - GDiagT > 1.0 && P.Tex == FName(TEXT(\"H3_player_panel2\"))) { GDiagT = Nw; const FSlateResourceHandle Hd = FSlateApplication::Get().GetRenderer()->GetResourceHandle(Br); const FSlateShaderResourceProxy* Px = Hd.GetResourceProxy(); UE_LOG(LogTemp, Warning, TEXT(\"[CC-HUD-DIAG3] 絵 %d × %d・K %.4f・G.Scale %.4f・箱 %.1f × %.1f・余白 %.4f / %.4f・ブラシの大きさ %.0f × %.0f・プロキシ %s 実寸 %d × %d\"), T->GetSizeX(), T->GetSizeY(), K, G.Scale, P.Size.X, P.Size.Y, P.Margin.X, P.Margin.Z, Br.ImageSize.X, Br.ImageSize.Y, Px ? TEXT(\"在る\") : TEXT(\"無い\"), Px ? Px->ActualSize.X : -1, Px ? Px->ActualSize.Y : -1); } }"
s = s.replace(a, b)
tp.save("XGearCCHudWidget.cpp", s)
tp.commit()
print("x1 ok")
