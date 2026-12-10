# -*- coding: utf-8 -*-
# tune5 旧の音の差し替え 1 回目（docs/78 §5z-28・Ric 2026-12-10 09:58〜10:12）: 新しいファイル XGearCCSoundRep.cpp（本体）のつなぎ込み。
#   ① XGearCCSound.h = 公開の口 8 つ + 受け口の持ち物（RepSfx = 28 本を GC から守る・UPROPERTY の欄 = UE の型は足さない）
#   ② XGearCCSound.cpp = Play の入口で口 2 の無音 / PlayNewNow で口 1 の波の差し替え（ロール別の音の後・ElevenLabs の 6 本の前）/ Tick・SetSink・LogCounts
#   ③ XGearCCHUD.cpp = 被弾の音の直前に撃った機体の役を置く（ディフェンダーの散弾は 1 発につき 1 回）
#   ④ 網 = 被弾の向きの知らせ（持ち主だけの HitFrom）に撃った機体の役 1 バイト（FromRole）= XGearCCNet.h の欄 + XGearCCRules.cpp の ApplyDamage の同じ枝で書く + 台帳の注
import io
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches"))
import tp  # noqa: E402

T = tp.TAB
NL = tp.NL

# ---------------- ① XGearCCSound.h ----------------
h = tp.load("XGearCCSound.h")
h = tp.ins_after(h, "	void LogRole(const TCHAR* Why);", [
    "// ---- 🔴 tune5 旧の音の差し替え 1 回目（docs/78 §5z-28・Ric 2026-12-10・XGearCCSoundRep.cpp）----",
    "int32 Rep1Mode();                  // xgear.CCSfxRep1（口 3 の時だけ・それ以外 = 0）: 0 前 / 1 新 / 2 無音（確かめ = 前も新も鳴らさない）",
    "bool Rep1Silence(int32 i);         // 口 2 = 当て先の前の音を止める（止めた数を数える）",
    "USoundWave* Rep1Swap(int32 i, float& OutGain, float& OutPitchPct, int32& OutKey);   // 口 1 = 名前の表の波を替える（被弾 = 撃った機体の役・可動橋の知らせ = 聞く人がコアの中か・無い = nullptr = 前の波）",
    "bool RepHitTaken(const AXGearCCPawn* Me);   // HUD が被弾の音を鳴らす直前: 撃った機体の役（HitFrom.FromRole）を置く。返り = 鳴らすか（ディフェンダーの散弾は 1 発につき 1 回）",
    "const TCHAR* RepKey(int32 Key);    // 表の行の短い名（ログ）",
    "void TickRep(UWorld* W, AXGearCCPawn* Me, float Dt, bool bOn);   // 口の切り替え・資産を先に読む・19（相手がこちらのコアを制圧している）・試し（xgear.CCSfxRepTest）",
    "void ResetRep();",
    "void LogRep(const TCHAR* Why);",
])
h = tp.ins_after(h, "	bool bLoadedRole = false;", [
    "UPROPERTY() TArray<TObjectPtr<USoundWave>> RepSfx;             // 🔴 tune5 旧の音の差し替え 1 回目（XGearCCSoundRep.cpp の表の並び・28 本・無い = nullptr = 前の音のまま）",
    "bool bLoadedRep = false;",
])
tp.save("XGearCCSound.h", h)

# ---------------- ② XGearCCSound.cpp ----------------
c = tp.load("XGearCCSound.cpp")
c = tp.ins_after(c, "if (RoleSilence(i)) { return; }", [
    "if (Rep1Silence(i)) { return; }   // 🔴 tune5 旧の音の差し替え 1 回目（docs/78 §5z-28・Ric「既定の音は無音にしてから差し替える」）: 口 2 = 当て先の前の音を止める",
])
c = tp.ins_after(c, "if (USoundWave* Wr = XGearCCSound::RoleSwap(i, RoG, RoP, RoV, Ro)) { Wv = Wr; }", [
    "int32 Rq = -1; float RqG = 1.f, RqP = 0.f;   // 🔴 tune5 旧の音の差し替え 1 回目（docs/78 §5z-28）: 名前の表の波だけ替える（鳴らす所・位置・大事さは前のまま）",
    "if (Ro < 0) { if (USoundWave* Wq = XGearCCSound::Rep1Swap(i, RqG, RqP, Rq)) { Wv = Wq; } }",
])
c = tp.rep(c, "if (Ro < 0 && XGearCCSound::ElevenOn()) {", "if (Ro < 0 && Rq < 0 && XGearCCSound::ElevenOn()) {")
c = tp.rep(c, "const bool bUse3 = !bCue && Ro < 0 && Var3 >= 0;", "const bool bUse3 = !bCue && Ro < 0 && Rq < 0 && Var3 >= 0;")
c = tp.rep(c, "const bool bUse2 = !bCue && Ro < 0 && !bUse3 && Var2 >= 0;", "const bool bUse2 = !bCue && Ro < 0 && Rq < 0 && !bUse3 && Var2 >= 0;")
c = tp.rep(c, "const float PitchPct = (Ro >= 0) ? RoP : ((El >= 0) ? GEleven[El].PitchPct : (bCue ? 0.f : (bUse3 ? T.Pitch3 : (bUse2 ? T.Pitch2 : T.PitchPct)))), VolDb = (Ro >= 0) ? RoV : ((El >= 0 || bCue) ? 0.f : (bUse3 ? T.Vol3 : (bUse2 ? T.Vol2 : T.VolDb)));",
           "const float PitchPct = (Ro >= 0) ? RoP : ((Rq >= 0) ? RqP : ((El >= 0) ? GEleven[El].PitchPct : (bCue ? 0.f : (bUse3 ? T.Pitch3 : (bUse2 ? T.Pitch2 : T.PitchPct))))), VolDb = (Ro >= 0) ? RoV : ((Rq >= 0) ? 0.f : ((El >= 0 || bCue) ? 0.f : (bUse3 ? T.Vol3 : (bUse2 ? T.Vol2 : T.VolDb))));")
c = tp.rep(c, "((Ro >= 0) ? RoG : ((El >= 0) ? GEleven[El].Gain * FMath::Max(0.f, GXGearCCSfxElevenGain) : (bCue ? GCueEndGain : 1.f)));",
           "((Ro >= 0) ? RoG : ((Rq >= 0) ? RqG : ((El >= 0) ? GEleven[El].Gain * FMath::Max(0.f, GXGearCCSfxElevenGain) : (bCue ? GCueEndGain : 1.f))));")
c = tp.rep(c, "if (bWant3 && Ro < 0) { ++GCountFall3; }", "if (bWant3 && Ro < 0 && Rq < 0) { ++GCountFall3; }")
c = tp.ins_after(c, 'if (Ro >= 0) { UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE-EV] t=%.3f 替えた %s → %s 音量=%.3f ピッチ=%.3f"), Now, T.Name, *Wv->GetName(), Vol * Dg, Pitch); }', [
    'if (Rq >= 0) { UE_LOG(LogTemp, Warning, TEXT("[CC-REP-EV] t=%.3f 替えた %s → %s（%s）音量=%.3f ピッチ=%.3f"), Now, T.Name, *Wv->GetName(), XGearCCSound::RepKey(Rq), Vol * Dg, Pitch); }   // 🔴 tune5 旧の音の差し替え 1 回目',
])
c = tp.ins_after(c, "TickRole(W, Me, Dt, false);   // 🔴 docs/78 §5z-26: 前の口 = ロールの音を消す", [
    "TickRep(W, Me, Dt, false);   // 🔴 tune5: 口と 19 の棒の記録だけ（鳴らさない）",
])
c = tp.rep(c, "{ GSndBurstN = 0; TickRole(W, Me, Dt, false); return; }", "{ GSndBurstN = 0; TickRole(W, Me, Dt, false); TickRep(W, Me, Dt, false); return; }")
c = tp.rep(c, "TickRole(W, Me, Dt, bWorld && (!GS || GS->Phase != EXGearCCPhase::Ended)); }",
           "TickRole(W, Me, Dt, bWorld && (!GS || GS->Phase != EXGearCCPhase::Ended)); TickRep(W, Me, Dt, bWorld && (!GS || GS->Phase != EXGearCCPhase::Ended)); }   /* 🔴 tune5: 旧の音の差し替え 1 回目（重さの内訳 = ロールの部分に入る）*/")
c = tp.ins_after(c, "	ResetRole();   // 🔴 docs/78 §5z-26", ["ResetRep();   // 🔴 tune5 旧の音の差し替え 1 回目（世界の時刻・19 の棒）"])
c = tp.ins_after(c, "	LogRole(Why);   // 🔴 docs/78 §5z-26", ["LogRep(Why);   // 🔴 tune5 旧の音の差し替え 1 回目"])
tp.save("XGearCCSound.cpp", c)

# ---------------- ③ XGearCCHUD.cpp ----------------
u = tp.load("XGearCCHUD.cpp")
u = tp.rep(u, '{ Play(EId::HitTaken); SndHurtT = Now; XGearCCFeel::Mark(TEXT("hurt"), TEXT("sound")); }',
           '{ if (XGearCCSound::RepHitTaken(Me)) { Play(EId::HitTaken); XGearCCFeel::Mark(TEXT("hurt"), TEXT("sound")); } SndHurtT = Now; }   // 🔴 tune5（docs/78 §5z-28 の 23）: 被弾の音 = 撃ってきた相手のロール（持ち主だけの HitFrom.FromRole）・ディフェンダーの散弾は 1 発につき 1 回')
tp.save("XGearCCHUD.cpp", u)

# ---------------- ④ 網 ----------------
n = tp.load("XGearCCNet.h")
n = tp.ins_after(n, "UPROPERTY() uint8 Serial = 0;   // 当たるたびに進む（8 ビットで回る）", [
    "UPROPERTY() uint8 FromRole = 255;   // 🔴 tune5（docs/78 §5z-28 の 23）: 撃った機体の役（0〜4・255 = まだ無い）= 手元の被弾の音を撃ってきた相手のロールで替える（持ち主だけ・Serial と同じ枝で書く）",
])
tp.save("XGearCCNet.h", n)
r = tp.load("XGearCCRules.cpp")
r = tp.ins_after(r, "Target->HitFrom.Serial += 1;", [
    "Target->HitFrom.FromRole = uint8(FMath::Clamp(From->RoleIdx, 0, 254));   // 🔴 tune5（docs/78 §5z-28 の 23）: 撃った機体の役（分身の弾 = 分身もジャマーの役・役は全員に見える = 敵に配らない値でない）",
])
tp.save("XGearCCRules.cpp", r)

# 台帳の注（先に確かめてから全部書く）
REG = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "..", "data", "cc_net_registry.json"))
g = io.open(REG, encoding="utf-8", newline="").read()
old = "陰性対照 xgear.CCHitSrcOld 1\""
assert g.count(old) == 1, g.count(old)
g = g.replace(old, "陰性対照 xgear.CCHitSrcOld 1・🔴 tune5（docs/78 §5z-28 の 23・Ric 2026-12-10）: FromRole（uint8）= 撃った機体の役（0〜4・255 = まだ無い）= 持ち主の手元が被弾の音を撃ってきた相手のロールで替える。書くのは同じ ApplyDamage の同じ枝だけ（Serial と一緒・10 回/秒まで）。役は全員に見える欄（RoleIdx・機体の形・弾の見え）= 敵に配らない値ではない（N-10）・分身の弾 = 分身の役もジャマー（Configure で本体の写し）\"")

tp.commit()
io.open(REG, "w", encoding="utf-8", newline="").write(g)
print("registry note written", REG)
