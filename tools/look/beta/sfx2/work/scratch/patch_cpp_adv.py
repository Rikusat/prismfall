# -*- coding: utf-8 -*-
"""敵対役の指摘 2-1・2-3・2-4・2-7・3-1・3-3 = 音の鳴らし方の口 4 つ（見えだけ・全部 0 で前の形）。真実源 = tools/ue/cpp_src/XGear/XGearCCSound.cpp"""
import io

p = "C:/Users/佐藤　陸/prismfall/prismfall/tools/ue/cpp_src/XGear/XGearCCSound.cpp"
s = io.open(p, encoding="utf-8", newline="").read()
crlf = "\r\n" in s
t = s.replace("\r\n", "\n")
reps = [
    # 2-7 面の着弾の間 0.125 → 0.25
    ('''static float GXGearCCSfxSurfGap = 0.125f;   // 批評 第 1 ラウンドの役 B: 0.07 秒 = 14 発/秒は多い → 発砲（アサルト 8 発/秒）と同じ間へ（前 = 0.07）
static FAutoConsoleVariableRef CVarXGearCCSfxSurfGap(TEXT("xgear.CCSfxSurfGap"), GXGearCCSfxSurfGap,
	TEXT("β 音の第 2 段: 面に当たった音（自機の見せ弾が機体でない面で止まった）= この秒に 1 回まで。既定 0.125（前 0.07）"));''',
     '''static float GXGearCCSfxSurfGap = 0.25f;   // 批評 第 1 ラウンドの役 B: 0.07 → 0.125 秒 / 敵対役 2-7（8 発/秒の新しい層・連射 − 1 発 +2.2 LU = 線 +3 の際）: 2 発に 1 発 = 0.25 秒（前 0.125）
static FAutoConsoleVariableRef CVarXGearCCSfxSurfGap(TEXT("xgear.CCSfxSurfGap"), GXGearCCSfxSurfGap,
	TEXT("β 音の第 2 段: 面に当たった音（自機の見せ弾が機体でない面で止まった）= この秒に 1 回まで。既定 0.25（前 0.125・その前 0.07）"));'''),
    # 口 3 つ（尾の後の唸り・被弾が譲る・速い連打）
    ('''static float GXGearCCSfxTailCut = 0.04f;''',
     '''static float GXGearCCSfxSpinAfterTail = 1.0f;   // 敵対役 2-1: 区切って撃つと「弾 → 尾 → 唸り → 弾」が 10 ms のすき間で続き、撃ち間に低音が休まない
static FAutoConsoleVariableRef CVarXGearCCSfxSpinAfterTail(TEXT("xgear.CCSfxSpinAfterTail"), GXGearCCSfxSpinAfterTail,
	TEXT("β 音の第 2 段: 撃ち終わりの放電の尾が鳴り始めてから この秒の内の撃ち始めには、溜めの唸りを鳴らさない。既定 1.0 / 0 = 前の形（唸りは前の弾から xgear.CCSfxSpinGap の後なら毎回）"));
static float GXGearCCSfxHitYield = 0.15f;   // 敵対役 3-1・3-3: 被弾が先・敵の奥の手（近い）か倒されたが後 = 被弾の低音が大事な音の頭を覆う（今の xgear.CCSfxHitMerge は奥の手が先の時だけ）
static FAutoConsoleVariableRef CVarXGearCCSfxHitYield(TEXT("xgear.CCSfxHitYield"), GXGearCCSfxHitYield,
	TEXT("β 音の第 2 段: 被弾の音が鳴り始めてから この秒の内に、近くの敵の奥の手か倒された音が鳴ったら、被弾の音を 50 ms で消す（譲る）。既定 0.15 / 0 = 前の形"));
static float GXGearCCSfxHitFast = 0.12f;   // 敵対役 2-3・2-4: 上限の速さ（被弾 12.5・当てた 16.7 発/秒）で 3 秒の大きさ − 1 発 = +4.3・+5.6 LU（線 +3）
static FAutoConsoleVariableRef CVarXGearCCSfxHitFast(TEXT("xgear.CCSfxHitFast"), GXGearCCSfxHitFast,
	TEXT("β 音の第 2 段: 被弾・当てたの音が、前の同じ音から この秒より短い間で続いたら xgear.CCSfxHitFastDb 下げる（CRITERIA2 の速さ 6・8 発/秒 = 0.167・0.125 秒には掛からない）。既定 0.12 / 0 = 前の形"));
static float GXGearCCSfxHitFastDb = -3.f;
static FAutoConsoleVariableRef CVarXGearCCSfxHitFastDb(TEXT("xgear.CCSfxHitFastDb"), GXGearCCSfxHitFastDb,
	TEXT("β 音の第 2 段: xgear.CCSfxHitFast の下げる量 dB（既定 −3）"));
static float GXGearCCSfxTailCut = 0.04f;'''),
    ('''	int32 GEvTailCut = 0;                         // 撃ち直しで消した尾の数（xgear.CCSfxTailCut）''',
     '''	int32 GEvTailCut = 0;                         // 撃ち直しで消した尾の数（xgear.CCSfxTailCut）
	int32 GEvSpinAfterTail = 0;                   // 尾の後 xgear.CCSfxSpinAfterTail 秒の内で唸りを鳴らさなかった数
	int32 GHitYield = 0, GHitFast = 0;            // 被弾を譲って消した数（xgear.CCSfxHitYield）・速い連打で下げた数（xgear.CCSfxHitFast）
	double GTailStartT = -99.0;                   // 放電の尾が鳴り始めた時刻
	TWeakObjectPtr<UAudioComponent> GHitTakenComp;   // いま鳴っている被弾の音（譲るときに消す）
	double GHitTakenT = -99.0;'''),
    # 速い連打
    ('''		if (Now - GLastPlay[i] < 0.04) { Vj *= 0.6f; }   // 40 ms 以内の重なり = 下げる（同じ音の連打で大きさが跳ねない）''',
     '''		if (Now - GLastPlay[i] < 0.04) { Vj *= 0.6f; }   // 40 ms 以内の重なり = 下げる（同じ音の連打で大きさが跳ねない）
		if ((i == int32(XGearCCSound::EId::HitTaken) || i == int32(XGearCCSound::EId::HitDealt)) && GXGearCCSfxHitFast > 0.f && Now - GLastPlay[i] < double(GXGearCCSfxHitFast))
		{
			Vj *= FMath::Pow(10.f, FMath::Min(0.f, GXGearCCSfxHitFastDb) / 20.f);   // 🔴 敵対役 2-3・2-4: 上限の速さの連打だけ（CRITERIA2 の速さには掛からない）
			++GHitFast;
		}'''),
    # 被弾も握りを持つ
    ('''			GTailComp = UGameplayStatics::SpawnSound2D(W, Wv, Vol * Dg, Pitch, StartSec, C, false, true);
			GTailCompId = i;
		}''',
     '''			GTailComp = UGameplayStatics::SpawnSound2D(W, Wv, Vol * Dg, Pitch, StartSec, C, false, true);
			GTailCompId = i;
			GTailStartT = Now;
		}
		else if (i == int32(XGearCCSound::EId::HitTaken))
		{
			// 🔴 音の第 2 段: 被弾も握りを持つ（後から来た近くの敵の奥の手・倒されたに譲る = xgear.CCSfxHitYield）。鳴り方は PlaySound2D と同じ
			GHitTakenComp = UGameplayStatics::SpawnSound2D(W, Wv, Vol * Dg, Pitch, StartSec, C, false, true);
			GHitTakenT = Now;
		}'''),
    # 譲る
    ('''		if (T.bImp && At && Dg >= 0.9f && i != int32(XGearCCSound::EId::HitTaken) && i != int32(XGearCCSound::EId::RayWarn)) { GLastNearUlt = Now; }''',
     '''		if (T.bImp && At && Dg >= 0.9f && i != int32(XGearCCSound::EId::HitTaken) && i != int32(XGearCCSound::EId::RayWarn)) { GLastNearUlt = Now; }
		const bool bYieldTo = (T.bImp && At && Dg >= 0.9f && i != int32(XGearCCSound::EId::HitTaken) && i != int32(XGearCCSound::EId::RayWarn)) || i == int32(XGearCCSound::EId::Killed);
		if (bYieldTo && GXGearCCSfxHitYield > 0.f && Now - GHitTakenT <= double(GXGearCCSfxHitYield))
		{
			if (UAudioComponent* HC = GHitTakenComp.Get())
			{
				if (HC->IsPlaying())
				{
					HC->FadeOut(0.05f, 0.f);   // 🔴 敵対役 3-1・3-3: 被弾が先に鳴った = 後から来た大事な音に譲る（今の合流の口の逆の順）
					++GHitYield;
					for (FActive& A : GActive) { if (A.Id == int32(XGearCCSound::EId::HitTaken) && A.End > Now) { A.End = Now + 0.05; } }
					if (GXGearCCSoundLog != 0) { UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-EV] t=%.3f hit_taken 譲った（%s・被弾から %.3f 秒）"), Now, T.Name, Now - GHitTakenT); }
				}
			}
			GHitTakenComp.Reset();
		}'''),
    # 尾の後の唸り
    ('''	if (SndSpinRole(RoleI) && Gap >= double(FMath::Max(0.f, GXGearCCSfxSpinGap)))
	{''',
     '''	const bool bAfterTail = GXGearCCSfxSpinAfterTail > 0.f && Now - GTailStartT < double(GXGearCCSfxSpinAfterTail);   // 敵対役 2-1: 尾の直後の撃ち始めは唸りを鳴らさない
	if (SndSpinRole(RoleI) && Gap >= double(FMath::Max(0.f, GXGearCCSfxSpinGap)) && bAfterTail) { ++GEvSpinAfterTail; }
	if (SndSpinRole(RoleI) && Gap >= double(FMath::Max(0.f, GXGearCCSfxSpinGap)) && !bAfterTail)
	{'''),
    # 集計の行
    ('''撃ち直しで消した %d・xgear.CCSfxTailCut %.3f）''',
     '''撃ち直しで消した %d・xgear.CCSfxTailCut %.3f ｜ 尾の後で唸りを鳴らさなかった %d・xgear.CCSfxSpinAfterTail %.2f ｜ 被弾を譲った %d・速い連打で下げた %d）'''),
    ('''		       GEvTailCut, GXGearCCSfxTailCut, GEvSurf, Cnt(EId::HitSurface), GEvSurfGapSkip, GEvOff);''',
     '''		       GEvTailCut, GXGearCCSfxTailCut, GEvSpinAfterTail, GXGearCCSfxSpinAfterTail, GHitYield, GHitFast, GEvSurf, Cnt(EId::HitSurface), GEvSurfGapSkip, GEvOff);'''),
]
for a, b in reps:
    assert t.count(a) == 1, ("見つからない / 2 つ以上", a[:80])
    t = t.replace(a, b)
if crlf:
    t = t.replace("\n", "\r\n")
io.open(p, "w", encoding="utf-8", newline="").write(t)
print("ok", len(reps))
