import io
p = "tools/ue/cpp_src/XGear/XGearCCSound.h"
t = io.open(p, encoding="utf-8").read()
def rep(a, b, n=1):
    global t
    assert t.count(a) == n, (a, t.count(a))
    t = t.replace(a, b)
rep("//   🔴 口 xgear.CCSfxSet: 1 = 新しい音（既定）/ 0 = 前の音（前の版と同じ鳴り方 = 前に鳴っていた所だけ・前の音を前の倍率で）。Ric が耳で比べる。\n",
    "//   🔴 口 xgear.CCSfxSet: 2 = 第 2 段（既定・音の第 2 段 = docs/78 §5z-4）/ 1 = 第 1 段の新しい音（今までと同じ鳴り方）/ 0 = 前の音（前の版と同じ鳴り方 = 前に鳴っていた所だけ・前の音を前の倍率で）。Ric が耳で比べる。\n"
    "//   🔴 第 2 段 = 戦いの芯の音 37 個だけを重い音に作り直した物（/Game/XGear/Audio/CC2/<名前>・版 = <名前>_b・<名前>_c・取り込み = tools/ue/28_import_cc_sfx2.py・設計 = data/audio/cc_sfx_specs2.json）。\n"
    "//      第 1 段の資産と鳴り方は上書きしない。口 2 で第 2 段の資産が無い音は第 1 段の資産で鳴る（黙って無音にしない）。第 2 段だけの音（名前の表の末尾 5 個）は口 1・0 では鳴らさない。\n"
    "//      新しい出来事 3 つ（溜めの唸り・放電の尾・面に当たった）= 口 2 の時だけ・手元の見えだけ（弾の出る刻み・規則・網に触らない）。陰性対照 = xgear.CCSfxNewEv 0。\n")
rep("	constexpr int32 OldCount = XGEAR_CC_SOUND_OLD_COUNT;\n",
    "	constexpr int32 OldCount = XGEAR_CC_SOUND_OLD_COUNT;\n"
    "	constexpr int32 Stage1Count = XGEAR_CC_SOUND_STAGE1_COUNT;   // 第 1 段の名前の表の数（前の 33 個を含む）。これ以上の添字 = 第 2 段だけの音（口 1・0 では鳴らさない）\n"
    "	constexpr int32 Stage2Count = XGEAR_CC_SOUND_STAGE2_COUNT;   // 第 2 段の音の数（第 2 段の資産が在るはずの音）\n")
rep("	bool IsNew();                      // xgear.CCSfxSet != 0\n",
    "	bool IsNew();                      // xgear.CCSfxSet != 0\n"
    "	bool IsStage2();                   // xgear.CCSfxSet >= 2（第 2 段）\n")
rep("	bool ABOn();                       // xgear.CCSoundAB（聴き比べの間は試合の音を止める）\n",
    "	bool ABOn();                       // xgear.CCSoundAB（聴き比べの間は試合の音を止める）\n"
    "	// ---- 第 2 段の新しい出来事（口 2 の時だけ・見えだけ・xgear.CCSfxNewEv 0 = 鳴らさない）----\n"
    "	/** 自機の弾を 1 回撃った（見せ弾の口 AddShot の自機の枝・主射撃の音を鳴らした直後）。溜めの唸り = 前の弾から xgear.CCSfxSpinGap 秒あいていたら同じ刻みに鳴らす。尾 = Tick が数える。*/\n"
    "	void NoteOwnShot(UWorld* W, const AXGearCCPawn* Shooter, int32 RoleI, int32 WeaponI);\n"
    "	/** 自機の見せ弾が機体でない面で止まった（xgear.CCSfxSurfGap 秒に 1 回まで・位置つき）*/\n"
    "	void NoteOwnSurfaceHit(UWorld* W, const FVector& At);\n")
rep("	UPROPERTY() TArray<TObjectPtr<USoundWave>> Waves;              // 名前の表の並び（無い = nullptr）\n",
    "	UPROPERTY() TArray<TObjectPtr<USoundWave>> Waves;              // 名前の表の並び（無い = nullptr）= 第 1 段の資産（第 2 段だけの音の所は nullptr）\n"
    "	UPROPERTY() TArray<TObjectPtr<USoundWave>> Waves2;             // 第 2 段の資産 = 名前の表の添字 × 3 + 版（0 = a / 1 = _b / 2 = _c）・無い = nullptr\n")
rep("	bool bLoaded = false;\n", "	bool bLoaded = false;\n	bool bLoaded2 = false;                                          // 第 2 段の資産を読んだ（口 2・聴き比べ 3 / 4 の時に初めて読む）\n")
rep("	int32 NumLoaded = 0, NumMissing = 0;\n",
    "	int32 NumLoaded = 0, NumMissing = 0;\n	double LoadMs2 = 0.0;\n	int32 NumLoaded2 = 0, NumMissing2 = 0, NumVar2 = 0, NumVarWant2 = 0;   // 第 2 段: 版 a が在る音・無い音・読めた版つき（_b・_c）の本数・在るはずの本数\n")
io.open(p, "w", encoding="utf-8", newline="\n").write(t)
print("ok")
