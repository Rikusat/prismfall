# -*- coding: utf-8 -*-
"""HUD4d の直し 0（計器だけ・部品はまだ v2）: 部品 v2 と v3 を同じ場面で比べる計器。
  xgear.CCHud4HidePart <名> = その名の HUD4 部品（絵の名前が H4_<名> か H4_<名>_… の板 = 線・板の形のすりガラス・照り・赤の版）だけを描かない
  xgear.CCHud4RectLog N = 次の N フレーム、HUD4 部品の板の画面の箱・割り・鏡をログ [CC-HUD4-RECT] に出す
  撮る口 16（xgear.CCShotPair 16）= 時間を止めて pt_all（全部）→ pt_h_<名>（部品ごとに隠す）→ pt_off（HUD なし）→ pt_all2。1 本のランで 1 回だけ
  → 部品ごとに「全部 − その部品を隠した枚」= その部品が描いた画素。線の形（線の内を埋めた形 + 2 画素）の外にある画素 = はみ出し（段 F4 と同じ数え方）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep, ins_after, ins_before  # noqa: E402

W = "XGearCCHudWidget.cpp"
w = load(W)
w = ins_before(w, "int32 UXGearCCHudWidget::PaintPlates(", [
    "// 🔴 HUD4d（計器）: 部品 v2 と v3 を部品ごとに比べる = 1 つだけ隠す口と、画面の箱のログ",
    "static FString GXGearCCHud4HidePart;",
    "static FAutoConsoleVariableRef CVarXGearCCHud4HidePart(TEXT(\"xgear.CCHud4HidePart\"), GXGearCCHud4HidePart, TEXT(\"CC HUD4d（計器）: その名の HUD4 部品（絵の名前 H4_<名> / H4_<名>_…）の板だけを描かない（空 = 既定 = 全部描く）\"));",
    "static int32 GXGearCCHud4RectLog = 0;",
    "static FAutoConsoleVariableRef CVarXGearCCHud4RectLog(TEXT(\"xgear.CCHud4RectLog\"), GXGearCCHud4RectLog, TEXT(\"CC HUD4d（計器）: N > 0 = 次の N フレーム、HUD4 部品の板の画面の箱・割り・鏡をログ [CC-HUD4-RECT] に出す（既定 0）\"));",
    "namespace",
    "{",
    "\tbool H4NameIs(const FName& N, const FString& Base)",
    "\t{",
    "\t\tif (N.IsNone() || Base.IsEmpty()) { return false; }",
    "\t\tconst FString S = N.ToString(), Pre = TEXT(\"H4_\") + Base;",
    "\t\treturn S.StartsWith(Pre) && (S.Len() == Pre.Len() || S[Pre.Len()] == TEXT('_'));",
    "\t}",
    "\tbool H4Name(const FName& N) { return !N.IsNone() && N.ToString().StartsWith(TEXT(\"H4_\")); }",
    "}",
    "",
])
w = rep(w, "\t\tif (P.Size.X <= 0.f || P.Size.Y <= 0.f) { continue; }\n\t\tconst FPaintGeometry Pg = G.ToPaintGeometry(",
        "\t\tif (P.Size.X <= 0.f || P.Size.Y <= 0.f) { continue; }\n"
        "\t\tif (!GXGearCCHud4HidePart.IsEmpty() && (H4NameIs(P.Tex, GXGearCCHud4HidePart) || H4NameIs(P.Tex2, GXGearCCHud4HidePart))) { continue; }   // 🔴 HUD4d（計器）: 部品を 1 つだけ隠す\n"
        "\t\tif (GXGearCCHud4RectLog > 0 && (H4Name(P.Tex) || H4Name(P.Tex2)))\n"
        "\t\t{\n"
        "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-HUD4-RECT] 形 %d 絵 %s 絵2 %s 位置 %.2f %.2f 大きさ %.2f %.2f 割り %.5f %.5f %.5f %.5f 鏡 %d 切り %.4f %.4f %.4f %.4f\"), P.Style, *P.Tex.ToString(), *P.Tex2.ToString(),\n"
        "\t\t\t       P.Pos.X, P.Pos.Y, P.Size.X, P.Size.Y, P.Margin.X, P.Margin.Y, P.Margin.Z, P.Margin.W, P.bMirrorX ? 1 : 0, P.Uv.X, P.Uv.Y, P.Uv.Z, P.Uv.W);\n"
        "\t\t}\n"
        "\t\tconst FPaintGeometry Pg = G.ToPaintGeometry(")
w = rep(w, "\tif (Store.Num() > 0) { L = PaintList(Store, G, Out, L + 1, NPlate, NIcon, NSkill, NGlassP); }",
        "\tif (Store.Num() > 0) { L = PaintList(Store, G, Out, L + 1, NPlate, NIcon, NSkill, NGlassP); }\n"
        "\tif (GXGearCCHud4RectLog > 0) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-HUD4-RECT] このフレームの終わり（残り %d フレーム）\"), GXGearCCHud4RectLog - 1); --GXGearCCHud4RectLog; }   // 🔴 HUD4d（計器）")
save(W, w)

Gm = "XGearCCGameMode.cpp"
m = load(Gm)
m = rep(m, "else if (ShotStep > 0 && (ShotMode >= 7 && ShotMode <= 15))", "else if (ShotStep > 0 && (ShotMode >= 7 && ShotMode <= 16))")
m = ins_before(m, "const int32 Nb = Items.Num();", [
    "// 🔴 HUD4d（計器）: 口 16 = 部品 v2 / v3 の比べ = 同じ瞬間の 全部・部品ごとに隠す・HUD なし（部品が描いた画素 = 全部 − 隠した枚）",
    "if (ShotMode == 16)",
    "{",
    "\tstatic const TCHAR* P16[] = { TEXT(\"score_emblem\"), TEXT(\"capture_bar\"), TEXT(\"coremark\"), TEXT(\"node_line_short\"), TEXT(\"node_line_long\"), TEXT(\"ally_list4\"), TEXT(\"ally_row\"), TEXT(\"feed_row\"),",
    "\t\tTEXT(\"player_panel\"), TEXT(\"bar_track\"), TEXT(\"bar_fill\"), TEXT(\"skill_slot\"), TEXT(\"keycap\"), TEXT(\"ult_ring\"), TEXT(\"minimap_frame\"), TEXT(\"currency_plate\"), TEXT(\"item_slot\"),",
    "\t\tTEXT(\"boost_gauge\"), TEXT(\"purchase_strip\"), TEXT(\"relic_tag\"), TEXT(\"gather_strip\"), TEXT(\"gather_segment\"), TEXT(\"corner\"), TEXT(\"accent_segment\"), TEXT(\"respawn_ring\") };",
    "\tfor (int32 Iw = 0; Iw < 3; ++Iw) { Items.Add(TPair<FString, FString>(FString::Printf(TEXT(\"pt_w%d\"), Iw), FString())); }",
    "\tItems.Add(TPair<FString, FString>(TEXT(\"pt_all\"), TEXT(\"xgear.CCHud4RectLog=2\")));",
    "\tfor (const TCHAR* Pn : P16) { Items.Add(TPair<FString, FString>(FString::Printf(TEXT(\"pt_h_%s\"), Pn), FString::Printf(TEXT(\"xgear.CCHud4HidePart=%s\"), Pn))); }",
    "\tItems.Add(TPair<FString, FString>(TEXT(\"pt_off\"), TEXT(\"xgear.CCHud=0\")));",
    "\tItems.Add(TPair<FString, FString>(TEXT(\"pt_all2\"), FString()));",
    "}",
])
m = ins_after(m, "static float GShotLayerT = -99.f;", ["static TWeakObjectPtr<UWorld> GShot16World;   // 🔴 HUD4d: 口 16 は 1 本のランで 1 回だけ"])
m = ins_before(m, "if (!Nm.IsEmpty())", [
    "if (!Nm.IsEmpty() && GXGearCCShotPair == 16) { if (GShot16World.Get() == GetWorld()) { Nm.Reset(); } else { GShot16World = GetWorld(); } }   // 🔴 HUD4d: 口 16 = 1 回だけ（2 回目からの定期の枚は撮らない）",
])
save(Gm, m)
commit()
print("OK h4d fix0")
