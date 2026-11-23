# -*- coding: utf-8 -*-
"""p254b — 監査 β P3b 3 巡目（tools/look/cc_final/net_audit_beta_p3b_r3.md）の直し:
   B-1 docs/86 §6 の「世界の側の制圧の見え」の行 = p253 の作りに合わせて差し替え（漏れは無い = 文だけ）。
   B-2 ビット 8 の、敵の機体に付く効果（① ブレードラッシュの残光・⑥ 回復の輪と「＋」）に見通しの門（XGearCCVfx::FoeSeen・0.2 秒の覚え）。
       計器 = [CC-VFX-LOS] に 1 行（出す機会 = 見通しが在った / 塞がれていた ｜ 塞がれていたのに出した / 見送った）・陰性対照 = 前から在る口 xgear.CCVfxFoeLos 0。
   L-1 見えのコードがサーバーだけの欄（bIsDecoy）を読む所を外す。
   L-2 撮るリグの状態は世界が替わったら戻す。 L-3 時間の倍率は、流す前の値へ戻す。
   L-6 [CC-GLOWMIX] の行は Warning でなく Log。 L-9 コードの注の「docs/78 §5r」に docs/83 §13.11 を添える。
   L-10 docs/92 §6.7 の決まり 1 に「敵の機体に付く効果は見通しの門を通す」。 L-11 skill: の枝を #if !UE_BUILD_SHIPPING の内へ。
   py -3 -X utf8 tools/look/cc_final/p254b_audit_r3_fixes.py"""
import io
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def edit(path, pairs, counts=None):
    raw = open(path, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for i, (a, _b) in enumerate(pairs):
        want = (counts or {}).get(i, 1)
        if s.count(a) != want:
            raise SystemExit("anchor %d（線 %d）in %s: %s" % (s.count(a), want, os.path.basename(path), a[:90]))
    for a, b in pairs:
        s = s.replace(a, b)
    open(path, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))


GATE = r'''	// 🔴 監査 β P3b 3 巡目 B-2: 敵の機体に付く効果（残光・回復の輪と「＋」）= 頭上の印と同じ見通しの門（物差しは 1 つ = XGearCCVfx::FoeSeen）。機体ごとに 0.2 秒 覚える
	auto SkGate = [&](const AXGearCCPawn* Q) -> bool
	{
		if (!Q || Q->Team == LocalTeamEarly) { return true; }
		const float Tq = W->GetTimeSeconds();
		if (SkSeenCache.Num() > 64) { SkSeenCache.Reset(); }
		TPair<float, bool>& C = SkSeenCache.FindOrAdd(Q);
		if (Tq >= C.Key)
		{
			C.Key = Tq + 0.2f;
			const bool bS = XGearCCVfx::FoeSeen(W, Q, LocalTeamEarly);
			if (bS) { ++SkFoeSeenN; C.Value = true; }
			else { ++SkFoeHiddenN; if (GXGearCCVfxFoeLos != 0) { ++SkFoeSkippedN; C.Value = false; } else { ++SkFoeHiddenShownN; C.Value = true; } }
		}
		return C.Value;
	};
	// ════ p252: スキルごとの効果（xgear.CCFxP1 のビット 8）。'''

edit(os.path.join(X, "XGearCCCombatView.h"), [
    ("\tint32 VfxFoeSeenN = 0, VfxFoeHiddenN = 0, VfxFoeHiddenShownN = 0, VfxFoeSkippedN = 0;",
     "\tint32 SkFoeSeenN = 0, SkFoeHiddenN = 0, SkFoeHiddenShownN = 0, SkFoeSkippedN = 0;   // 監査 β P3b 3 巡目 B-2 の計器（敵のスキルの効果）\n"
     "\tTMap<TWeakObjectPtr<const class AXGearCCPawn>, TPair<float, bool>> SkSeenCache;      // 機体ごとの見通しの覚え（次に測る時刻・見えたか）\n"
     "\tint32 VfxFoeSeenN = 0, VfxFoeHiddenN = 0, VfxFoeHiddenShownN = 0, VfxFoeSkippedN = 0;"),
])
edit(os.path.join(X, "XGearCCCombatView.cpp"), [
    ("\t// ════ p252: スキルごとの効果（xgear.CCFxP1 のビット 8）。", GATE),
    ("\t\t\t\t\t{\n\t\t\t\t\t\tFSkillFx Fx; Fx.Kind = 1; Fx.Pos = Rw.P0; Fx.Pos2 = NowP; Fx.Team = P->Team; Fx.Dur = 0.60f; Fx.Pawn = P;\n\t\t\t\t\t\tSkillFx.Add(Fx);\n\t\t\t\t\t\tRw.Cool = 1.5f;\n",
     "\t\t\t\t\t{\n\t\t\t\t\t\tRw.Cool = 1.5f;\n\t\t\t\t\t\tif (!SkGate(P)) { Rw.P0 = NowP; Rw.T = 0.f; continue; }   // 🔴 B-2: 見通しの無い敵の突進は描かない\n"
     "\t\t\t\t\t\tFSkillFx Fx; Fx.Kind = 1; Fx.Pos = Rw.P0; Fx.Pos2 = NowP; Fx.Team = P->Team; Fx.Dur = 0.60f; Fx.Pawn = P;\n\t\t\t\t\t\tSkillFx.Add(Fx);\n"),
    ("\t\tif (Fx.Kind == 1 && Fx.T < 0.40f && Fx.Pawn.IsValid() && !Fx.Pawn->bDead) { Fx.Pos2 = Fx.Pawn->GetActorLocation(); }",
     "\t\tif (Fx.Kind == 1 && Fx.T < 0.40f && Fx.Pawn.IsValid() && !Fx.Pawn->bDead && SkGate(Fx.Pawn.Get())) { Fx.Pos2 = Fx.Pawn->GetActorLocation(); }"),
    ("\t\t\t\t\tif (!P || P->RoleIdx != 3 || P->bDead || P->bIsDecoy) { continue; }",
     "\t\t\t\t\tif (!P || P->RoleIdx != 3 || P->bDead) { continue; }   // 監査 3 巡目 L-1: 分身の欄（サーバーだけ）は読まない"),
    ("\t\t\t\t\t\tFLinearColor Gr(G.R * 0.55f, G.G * 0.55f, G.B * 0.55f, 0.6f);\n\t\t\t\t\t\tconst FVector Cf0 = P->GetActorLocation() - FVector(0.f, 0.f, 30.f);\n\t\t\t\t\t\tFVector Pr = Cf0 + FVector(160.f, 0.f, 0.f);\n\t\t\t\t\t\tfor (int32 k = 1; k <= 24; ++k)\n",
     "\t\t\t\t\t\tFLinearColor Gr(G.R * 0.55f, G.G * 0.55f, G.B * 0.55f, 0.6f);\n\t\t\t\t\t\tconst FVector Cf0 = P->GetActorLocation() - FVector(0.f, 0.f, 30.f);\n\t\t\t\t\t\tFVector Pr = Cf0 + FVector(160.f, 0.f, 0.f);\n"
     "\t\t\t\t\t\tconst bool bRingOk = SkGate(P), bPlusOk = SkGate(A);   // 🔴 B-2: 敵の出し手の輪・敵の相手の「＋」は見通しの門の内\n"
     "\t\t\t\t\t\tfor (int32 k = 1; bRingOk && k <= 24; ++k)\n"),
    ("\t\t\t\t\t\tQuad(Pc - CamRt * 24.f, Pc + CamRt * 24.f, CamUp * 6.f, G, G);\n\t\t\t\t\t\tQuad(Pc - CamUp * 24.f, Pc + CamUp * 24.f, CamRt * 6.f, G, G);\n",
     "\t\t\t\t\t\tif (bPlusOk)\n\t\t\t\t\t\t{\n\t\t\t\t\t\t\tQuad(Pc - CamRt * 24.f, Pc + CamRt * 24.f, CamUp * 6.f, G, G);\n\t\t\t\t\t\t\tQuad(Pc - CamUp * 24.f, Pc + CamUp * 24.f, CamRt * 6.f, G, G);\n\t\t\t\t\t\t}\n"),
    ("\t\t\t       Hc, Ha, Hs, Hh, Hhs, Hk);\n",
     "\t\t\t       Hc, Ha, Hs, Hh, Hhs, Hk);\n"
     "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-VFX-LOS] 敵のスキルの効果（残光・回復の輪と＋・xgear.CCVfxFoeLos %d・xgear.CCFxP1 %d）: 出す機会 = 見通しが在った %d・船体の点が全部塞がれていた %d ｜ 塞がれていたのに出した %d（0 であるべき）・見送った %d\"),\n"
     "\t\t\t       GXGearCCVfxFoeLos, XGearCCCfg::FxP1(), SkFoeSeenN, SkFoeHiddenN, SkFoeHiddenShownN, SkFoeSkippedN);\n"),
])
edit(os.path.join(X, "XGearCCRules.cpp"), [
    ("struct FXGearRigCap { int32 Show = 0; int32 Digits[8] = { 0 }; int32 NDig = 0; int32 Idx = 0; int32 Ph = 0; float T = 0.f; float StallT = 0.f; bool bActive = false; int32 NA = 0, NB = 0; };",
     "struct FXGearRigCap { int32 Show = 0; int32 Digits[8] = { 0 }; int32 NDig = 0; int32 Idx = 0; int32 Ph = 0; float T = 0.f; float StallT = 0.f; bool bActive = false; int32 NA = 0, NB = 0;\n"
     "\t                      TWeakObjectPtr<UWorld> World; float PrevDil = 1.f; };   // 監査 3 巡目 L-2・L-3: 世界が替わったら戻す・時間の倍率は流す前の値へ"),
    ("\tif (GXGearCCRigCapShow != R.Show)\n\t{\n\t\tR = FXGearRigCap();\n\t\tR.Show = GXGearCCRigCapShow;",
     "\tif (R.World.Get() != W) { R = FXGearRigCap(); R.World = W; }   // L-2: 前の世界の流しを持ち越さない\n"
     "\tif (GXGearCCRigCapShow != R.Show)\n\t{\n"
     "\t\tconst float KeepDil = R.bActive ? R.PrevDil : ((W && W->GetWorldSettings()) ? W->GetWorldSettings()->TimeDilation : 1.f);\n"
     "\t\tR = FXGearRigCap();\n\t\tR.World = W;\n\t\tR.PrevDil = KeepDil;\n\t\tR.Show = GXGearCCRigCapShow;"),
    ("\t\tif (W && W->GetWorldSettings()) { W->GetWorldSettings()->SetTimeDilation(R.bActive ? FMath::Clamp(GXGearCCRigCapDil, 0.05f, 4.f) : 1.f); }",
     "\t\tif (W && W->GetWorldSettings()) { W->GetWorldSettings()->SetTimeDilation(R.bActive ? FMath::Clamp(GXGearCCRigCapDil, 0.05f, 4.f) : R.PrevDil); }"),
    ("\t\t\tif (W && W->GetWorldSettings()) { W->GetWorldSettings()->SetTimeDilation(1.f); }",
     "\t\t\tif (W && W->GetWorldSettings()) { W->GetWorldSettings()->SetTimeDilation(R.PrevDil); }"),
])
edit(os.path.join(X, "XGearCCBoardView.cpp"), [
    ("UE_LOG(LogTemp, Warning, TEXT(\"[CC-GLOWMIX] t=", "UE_LOG(LogTemp, Log, TEXT(\"[CC-GLOWMIX] t="),
    ("docs/78 §5r", "docs/78 §5r = docs/83 §13.11"),
], counts={0: 2, 1: 2})
edit(os.path.join(X, "XGearTuning.h"), [("docs/78 §5r", "docs/78 §5r = docs/83 §13.11")])
edit(os.path.join(X, "XGearCCBoardView.h"), [("docs/78 §5r", "docs/78 §5r = docs/83 §13.11")])
edit(os.path.join(X, "XGearCCGameMode.cpp"), [
    ("\tif (What.StartsWith(TEXT(\"skill:\")))\n\t{\n", "#if !UE_BUILD_SHIPPING   // 監査 3 巡目 L-11: リグの枝は出荷の版に入れない\n\tif (What.StartsWith(TEXT(\"skill:\")))\n\t{\n"),
    ("*Kq, Me->RoleIdx, Me->RigSkillUntil - GetWorld()->GetTimeSeconds());\n\t}\n", "*Kq, Me->RoleIdx, Me->RigSkillUntil - GetWorld()->GetTimeSeconds());\n\t}\n#endif\n"),
])

# ── docs ──
p = os.path.join(REPO, "docs", "86_CC_Network_Design.md")
raw = io.open(p, encoding="utf-8", newline="").read()
crlf = "\r\n" in raw
s = raw.replace("\r\n", "\n")
a = "進み（CoreProgress・SubProgress）・CoreCapTeam・TeamState は読まない。揺れは材の Time だけ（規則の時刻でも進みでもない）。描かないサーバーは中立を返す |"
assert s.count(a) == 1
b = ("TeamState・内部に居る数は読まない。描かないサーバーは通らない。"
     "🔴 **β P3b（p253・docs/83 §13.11・監査 3 巡目 B-1）= 進みも読む**: CoreCapTeam・CoreProgress・SubProgress0/1（全員向け = HUD の拠点の札と同じ欄）。"
     "揺れの位相は手元で積む（手元の経過時間 = 見えだけ・クライアントごとに位相が違う・規則と当たりへ戻る道は無い）。"
     "速さ = 進み × 手元の規則の秒（`xgear.CCCoreNeutSec` ほか 3 つ = 配っていない値 = サーバーと違えば速さだけずれる）。"
     "「取り返しか」は手元の覚え（途中参加は中立化の後を「無制圧から」と読む）。前の作り（`xgear.CCWobbleV2 0`）= 進み・CoreCapTeam は読まず、揺れは材の Time だけ |")
s = s.replace(a, b)
io.open(p, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if crlf else s)

p = os.path.join(REPO, "docs", "92_CC_HUD_VFX_Design_Language.md")
raw = io.open(p, encoding="utf-8", newline="").read()
crlf = "\r\n" in raw
s = raw.replace("\r\n", "\n")
a = "敵に配っていない事（分身の真偽・スキャンされた事）を、効果で教えない。"
assert s.count(a) == 1
s = s.replace(a, a + " 🔴 **敵の機体に付く効果**（残光・回復の輪と「＋」など）**は見通しの門を通す**（`XGearCCVfx::FoeSeen` = 頭上の印と同じ物差し・計器 `[CC-VFX-LOS]`・陰性対照 `xgear.CCVfxFoeLos 0` = 監査 β P3b 3 巡目 B-2）。帯そのもの（ビームの線）は前から門なし = Ric の判定待ち。")
io.open(p, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if crlf else s)
print("p254b ok")
