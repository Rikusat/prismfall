# -*- coding: utf-8 -*-
"""PKG1 計器 2（Ric 2026-12-18・docs/78 §5z-52・§5z-53）: 新しい XGearCCProbe.h / .cpp（許可表・ビルドの旗 XGEAR_WITH_PROBE）は別に置いた。ここは差し込み。
  ① 撮る口 17 の項目（xgear.CCShotList の 名前@口=値）: 製品の版では許可表の口だけ置く（網の監査 破-1 の同じ形の道）
  ② 撮る口 17: 時間を止めた瞬間に、機体の浮きの上下の揺れの時計を決まった値へそろえる口 xgear.CCShotBobT（既定 −1 = そろえない = 前と同じ）
       原因（REPORT_pkg1.md §10）: 揺れ（振幅 4.5 cm・1.5 Hz・見た目だけ）の時計は機体の最初のフレームから進む・止める瞬間は試合の時計 = 起動の速さで位相がずれる
  ③ ストアの長押しの輪の先読み（xgear.CCH4RadialWarm・既定 30 回）: 輪の絵と材を、世界の始めに見えない色で描いておく
       原因（REPORT §11）: 輪の絵（T_CC_H4S_store_hold_ring_*）は初めて輪を出した時に読む = 開発の版はその回だけ満ちが写らない
  ④ 計器の事実の行を On() で囲う（計器が切の時に字を組み立てない = 網の監査 気づき g）・機体の行の鍵を機体の名前でなく中身に（気づき e）
  どれも計器・撮るリグ・HUD の描きだけ（試合の計算・複製・サーバー向けの口には触らない）。"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep, ins_after, ins_before, NL  # noqa: E402


def wrap_on(s, frag):
    """frag を含む 1 行（XGearCCProbe::Fact(…);）を if (XGearCCProbe::On()) { … } で囲う"""
    lines = s.split(NL)
    hits = [i for i, l in enumerate(lines) if frag in l]
    assert len(hits) == 1, (frag, len(hits))
    i = hits[0]
    body = lines[i].lstrip("\t")
    assert body.startswith("XGearCCProbe::Fact(") and body.rstrip().endswith(";"), body[:80]
    ind = lines[i][:len(lines[i]) - len(body)]
    lines[i] = ind + "if (XGearCCProbe::On()) { " + body.rstrip() + " }"
    return NL.join(lines)


# ---- XGearCCBoard.cpp / XGearShell.cpp / XGearCCCfg.cpp: 事実の行を On() で囲う ----
P = load("XGearCCBoard.cpp")
P = wrap_on(P, 'XGearCCProbe::Fact(TEXT("layout")')
P = wrap_on(P, 'XGearCCProbe::Fact(TEXT("gear_table")')
save("XGearCCBoard.cpp", P)
P = load("XGearShell.cpp")
P = wrap_on(P, 'XGearCCProbe::Fact(TEXT("stages")')
save("XGearShell.cpp", P)
P = load("XGearCCCfg.cpp")
P = wrap_on(P, 'XGearCCProbe::Fact(TEXT("font_hud")')
save("XGearCCCfg.cpp", P)

# ---- XGearCCPawn.h / .cpp ----
P = load("XGearCCPawn.h")
P = ins_after(P, "AXGearCCPawn();", [
    "// 🔴 PKG1（撮るリグ）: 浮きの上下の揺れの時計（見た目だけ = L-A ビット 16）を読む・そろえる。撮る口 17（xgear.CCShotBobT）だけが呼ぶ",
    "float RigBobClock() const { return LAClock; }",
    "void RigPinBobClock(float T) { LAClock = T; }"])
save("XGearCCPawn.h", P)
P = load("XGearCCPawn.cpp")
P = rep(P, 'XGearCCProbe::Fact(*FString::Printf(TEXT("gear %s"), *GetName()), ',
        'XGearCCProbe::Fact(*FString::Printf(TEXT("gear %s/%s"), Roles[RoleIdx].Key, M ? *M->GetName() : TEXT("none")), ')   # 鍵 = 役割とメッシュ（分身が湧くたびに行が増えない）
save("XGearCCPawn.cpp", P)

# ---- XGearCCGameMode.cpp ----
P = load("XGearCCGameMode.cpp")
P = wrap_on(P, 'XGearCCProbe::Fact(TEXT("entry")')
P = ins_after(P, "static FString GXGearCCShotList;", [
    "// 🔴 PKG1（撮るリグ）: 撮る口 17 の「時間を止めた瞬間」に、機体の浮きの上下の揺れ（見た目だけ・1.5 Hz）の時計をこの値へそろえる。−1 = そろえない（前と同じ）。",
    "//    揺れの時計は機体の最初のフレームから進む・止める瞬間は試合の時計で決まる = 起動の速さ（最初のフレームの長さ）で位相がずれ、機体が違う高さに写った（REPORT_pkg1.md §10）",
    "static float GXGearCCShotBobT = -1.f;",
    "static FAutoConsoleVariableRef CVarXGearCCShotBobT(TEXT(\"xgear.CCShotBobT\"), GXGearCCShotBobT, TEXT(\"CC PKG1（撮る口 17）: 時間を止めた瞬間に、機体の浮きの上下の揺れの時計をこの秒へそろえる（見た目だけ・既定 −1 = そろえない）\"), ECVF_Cheat);"])
A = "if (Ph == 0) { ShotPrevDil = UGameplayStatics::GetGlobalTimeDilation(this); UGameplayStatics::SetGlobalTimeDilation(this, 0.0001f); bShotFrozen = true; ShotRestore(); }"
P = ins_after(P, A, [
    "if (Ph == 0 && ShotMode == 17)",
    "{",
    "\t// 🔴 PKG1: 止めた瞬間の揺れの時計（自機）を記録し、口が 0 以上ならそろえる（全部の機体・見た目だけ）",
    "\tAXGearCCPawn* Mine = nullptr;",
    "\tif (APlayerController* Pc0 = GetWorld()->GetFirstPlayerController()) { Mine = Cast<AXGearCCPawn>(Pc0->GetPawn()); }",
    "\tconst float Was = Mine ? Mine->RigBobClock() : -1.f;",
    "\tint32 Np = 0;",
    "\tif (GXGearCCShotBobT >= 0.f) { for (TActorIterator<AXGearCCPawn> Ib(GetWorld()); Ib; ++Ib) { Ib->RigPinBobClock(GXGearCCShotBobT); ++Np; } }",
    "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-FLOW-RIG] 撮る口 17: 止めた瞬間の揺れの時計（自機）%.3f 秒 → %s（xgear.CCShotBobT %.3f・そろえた機体 %d）｜ 世界の時刻 %.3f 秒\"), Was, GXGearCCShotBobT >= 0.f ? TEXT(\"そろえた\") : TEXT(\"そのまま\"), GXGearCCShotBobT, Np, GetWorld()->GetTimeSeconds());",
    "\tif (XGearCCProbe::On()) { XGearCCProbe::Fact(TEXT(\"bob\"), FString::Printf(TEXT(\"止めた瞬間の揺れの時計（自機）%.3f 秒 → %s（口 %.3f・機体 %d）｜ 世界の時刻 %.3f 秒\"), Was, GXGearCCShotBobT >= 0.f ? TEXT(\"そろえた\") : TEXT(\"そのまま\"), GXGearCCShotBobT, Np, GetWorld()->GetTimeSeconds())); }",
    "}"])
P = ins_before(P, "IConsoleVariable* Cv = IConsoleManager::Get().FindConsoleVariable(*N);", [
    "#if UE_BUILD_SHIPPING",
    "if (!XGearCCProbe::ShotCvarAllowed(N)) { continue; }   // 🔴 PKG1（網の監査 破-1 と同じ形の道）: 製品の版 = 許可表の口だけ（表の外は置かずに probe.txt に「退けた」）。計器の無い版 = 全部退ける",
    "#endif"], nth=0)
save("XGearCCGameMode.cpp", P)

# ---- XGearCCHUDLook.cpp: ストアの長押しの輪の先読み ----
P = load("XGearCCHUDLook.cpp")
A = "void AXGearCCHUD::DrawH4Store(AXGearCCPawn* Me, const AXGearCCGameState* G)"
assert P.count(A) == 1
P = rep(P, A,
        "// 🔴 PKG1（Ric 2026-12-18・docs/78 §5z-53）: ストアの長押しの輪の先読み。輪の絵（T_CC_H4S_store_hold_ring_track / _fill）は、初めて輪を出した時に読んでいた\n"
        "//    = 開発の版はその回だけ満ち（材 M_CC_UI_Radial）が写らなかった（同じランの 2 回目からは写る・製品の版は 1 回目から写る = REPORT_pkg1.md §11）。\n"
        "//    直し = 世界ごとに最初の N 回、輪の絵を読み、満ちを見えない色（不透明度 0）で 1 枚描いておく。0 = 前の作り（陰性対照）\n"
        "static int32 GXGearCCH4RadialWarm = 30;\n"
        "static FAutoConsoleVariableRef CVarXGearCCH4RadialWarm(TEXT(\"xgear.CCH4RadialWarm\"), GXGearCCH4RadialWarm, TEXT(\"CC PKG1: ストアの長押しの輪の先読み = 世界ごとに最初の N 回、輪の絵を読んで満ちを見えない色で描く（既定 30・0 = 前の作り = 初めて輪を出した時に読む）\"));\n"
        + A)
P = ins_before(P, "H4StoreInput(Me);", [
    "{",
    "\tstatic TWeakObjectPtr<UWorld> WarmW; static int32 WarmN = 0;",
    "\tif (WarmW.Get() != GetWorld()) { WarmW = GetWorld(); WarmN = 0; }",
    "\tif (WarmN < GXGearCCH4RadialWarm)",
    "\t{",
    "\t\t++WarmN;",
    "\t\tUXGearCCHudWidget::PartTex(FName(TEXT(\"H4S_store_hold_ring_track\")));",
    "\t\tH4Radial(TEXT(\"H4S_store_hold_ring_fill\"), 80.f * Kp, 80.f * Kp, 54.f * Kp, 0.6f, FLinearColor(1.f, 1.f, 1.f, 0.f));",
    "\t\tif (WarmN == 1) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-STORE] 長押しの輪の先読み: 輪の絵と満ちの材を、最初の %d 回 見えない色で描く（xgear.CCH4RadialWarm）\"), GXGearCCH4RadialWarm); }",
    "\t}",
    "}"])
save("XGearCCHUDLook.cpp", P)
commit()
print("OK k2 probe")
