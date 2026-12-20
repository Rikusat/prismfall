# -*- coding: utf-8 -*-
# RI1 段 1b: 撮り用の口 xgear.CCRiDemoAt "x:y:向き"（開発の版だけ・1 人の世界だけ）= 自機を盤面の (x, y) m・向き ° へ 1 回置き直す（今ある PlaceAt を呼ぶだけ）
#            = コアの結晶の前で杭を撮る（基準 CRIT_s1b の S3・K = コアの結晶と見分けがつくか）
import io
P = "C:/Users/佐藤　陸/prismfall/prismfall/tools/ue/cpp_src/XGear/XGearCCCombatView8.cpp"
raw = io.open(P, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in raw else "\n"
s = raw.replace("\r\n", "\n")
def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:60], s.count(a))
    s = s.replace(a, b)
rep('''	int32 GRiDemoOld = 0;''', '''	TAutoConsoleVariable<FString> CVarRiDemoAt(TEXT("xgear.CCRiDemoAt"), TEXT(""),
		TEXT("CC RI1 段 1b（開発の版だけ・1 人の世界だけ・撮り用）: \\"x:y:向き\\" = 自機を盤面の (x, y) m・向き ° へ 1 回置き直す（値が変わるたびに 1 回）。空 = 既定 = 何もしない"), ECVF_Cheat);
	int32 GRiDemoOld = 0;''')
rep('''	const bool bAny = GRiDemo != 0 ||''', '''#if !UE_BUILD_SHIPPING
	{
		// 撮り用の置き直し（口が空なら文字の比べ 1 回だけ）
		static FString SAtDone;
		const FString At = CVarRiDemoAt.GetValueOnGameThread();
		if (At != SAtDone && W && W->GetNetMode() == NM_Standalone)
		{
			TArray<FString> F; At.ParseIntoArray(F, TEXT(":"), true);
			APlayerController* PCa = W->GetFirstPlayerController();
			AXGearCCPawn* MeA = PCa ? Cast<AXGearCCPawn>(PCa->GetPawn()) : nullptr;
			if (At.IsEmpty()) { SAtDone = At; }
			else if (F.Num() >= 3 && MeA)
			{
				SAtDone = At;
				MeA->PlaceAt(FVector2D(FCString::Atof(*F[0]), FCString::Atof(*F[1])), FCString::Atof(*F[2]));
				UE_LOG(LogTemp, Warning, TEXT("[CC-X3] 撮り用の置き直し（xgear.CCRiDemoAt %s）: 自機 → 盤面の (%.1f, %.1f) m・向き %.0f° ｜ 置いた後の位置 %s"), *At, FCString::Atof(*F[0]), FCString::Atof(*F[1]), FCString::Atof(*F[2]), *MeA->GetActorLocation().ToCompactString());
			}
		}
	}
#endif
	const bool bAny = GRiDemo != 0 ||''')
io.open(P, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
p = "C:/Users/佐藤　陸/prismfall/prismfall/tools/net/xgear_pkg_check.py"
t = io.open(p, encoding="utf-8", newline="").read()
a = '("xgear.CCRiDemoOld", "開発の版だけ", 0),'
assert t.count(a) == 1
io.open(p, "w", encoding="utf-8", newline="").write(t.replace(a, a + ' ("xgear.CCRiDemoAt", "開発の版だけ", 0),'))
print("ok")
