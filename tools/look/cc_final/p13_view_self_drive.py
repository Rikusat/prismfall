# -*- coding: utf-8 -*-
"""完成フェーズ 段 1 ④-3: クライアント（GameMode の無い世界）で盤面の見えが自分で立つ。
   - AXGearCCGameState::BeginPlay: 盤面の配置を読む（サーバーもクライアントも）。クライアント（NM_Client）なら AXGearCCBoardView を生んで「自分で回る」にする。
   - AXGearCCBoardView::Tick（自分で回るときだけ）: 初回 = EnsureLayout → InitView → BeginView / 毎回 = XGearLook::TickWorld → XGearCCExt::Tick → 5 区間（GameMode の Tick と同じ並び）。
   - 🔴 サーバーの側（スタンドアロン・リッスンの親・描かないサーバー）は 1 行も変えない = GameMode が生んで 5 区間を呼ぶまま。
     描かないサーバーでも見えを当てるのは、見えの資産の切り替え（xgear.CCKitAsset のビット 512 = 柵・ShowKitActor・ApplyCoreScale）が **当たりも替える**から
     （サーバーとクライアントで同じコードが同じ当たりを作る）。当たりと見えを分けるのは後の段。
   - 既知の穴（STATE と s1_remaining_plan.md に書く）: XGearLookLA::Mode() が GameMode で CC を決める（共通の部品 = PF のゲートの前後と一緒に段 8 で）
     = クライアントでは L-A の材と後処理が CC の盤面として掛からない / 機体の Team が配られていない = クライアントの機体の色 / 可動橋は手元の時間で動く（N-5 の歯止め 2）。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join("tools", "ue", "cpp_src", "XGear")


def fix(rel, pairs):
    p = os.path.join(REPO, rel)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in pairs:
        c = s.count(old)
        if c != 1:
            raise SystemExit("PATCH FAIL %s expected 1 found %d :: %r" % (rel, c, old[:90]))
        s = s.replace(old, new)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", rel)


fix(os.path.join(X, "XGearCCBoardView.h"), [
    ("	AXGearCCBoardView();\n",
     "	AXGearCCBoardView();\n"
     "	// 🔴 完成フェーズ 段 1 ④-3: GameMode の無い世界（クライアント）では自分で立って自分で回る（AXGearCCGameState::BeginPlay が生んで SetSelfDrive）\n"
     "	virtual void Tick(float DeltaSeconds) override;\n"
     "	void SetSelfDrive();\n"
     "	bool bSelfDrive = false, bSelfInit = false;\n"),
])
fix(os.path.join(X, "XGearCCBoardView.cpp"), [
    ("	PrimaryActorTick.bCanEverTick = false;   // この段では規則の側が呼ぶ（順番を前と同じに保つ）\n",
     "	PrimaryActorTick.bCanEverTick = true;    // 🔴 ④-3: 自分で回るのはクライアントだけ（SetSelfDrive）。規則の側が居る世界では止めたまま = 規則の側が 5 区間を呼ぶ（順番は前と同じ）\n"
     "	PrimaryActorTick.bStartWithTickEnabled = false;\n"),
    ("UXGearCCBoard& AXGearCCBoardView::Brd() const\n",
     "void AXGearCCBoardView::SetSelfDrive()\n"
     "{\n"
     "	bSelfDrive = true;\n"
     "	SetActorTickEnabled(true);\n"
     "}\n"
     "\n"
     "void AXGearCCBoardView::Tick(float DeltaSeconds)\n"
     "{\n"
     "	Super::Tick(DeltaSeconds);\n"
     "	if (!bSelfDrive) { return; }\n"
     "	if (!bSelfInit)\n"
     "	{\n"
     "		bSelfInit = true;\n"
     "		Brd().EnsureLayout();\n"
     "		InitView();\n"
     "		BeginView();\n"
     "		UE_LOG(LogTemp, Warning, TEXT(\"[CC-VIEW] 手元の盤面の見えを自分で立てた（規則の側が居ない世界 = クライアント）｜ 配置 %s ｜ 拠点の灯 %d\"), *Brd().LayoutFile, SiteLights.Num());\n"
     "	}\n"
     "	// 規則の側の Tick と同じ並び（間に挟まる規則の側の処理〔自機の戻し・役割・計器・リグ〕はクライアントには無い）\n"
     "	XGearLook::TickWorld(GetWorld(), DeltaSeconds);\n"
     "	XGearCCExt::Tick(GetWorld(), DeltaSeconds, Brd().Params);   // 🔴 可動橋は今は手元の時間で動く（N-5 の歯止め）= 段 2 でサーバーの時刻の関数へ\n"
     "	TickViewHide(DeltaSeconds);\n"
     "	TickViewColors(DeltaSeconds);\n"
     "	TickViewScenery(DeltaSeconds);\n"
     "	TickViewMats(DeltaSeconds);\n"
     "	TickViewLook(DeltaSeconds);\n"
     "}\n"
     "\n"
     "UXGearCCBoard& AXGearCCBoardView::Brd() const\n"),
])
fix(os.path.join(X, "XGearCCGameState.h"), [
    ("	AXGearCCGameState();\n	virtual void GetLifetimeReplicatedProps",
     "	AXGearCCGameState();\n	virtual void BeginPlay() override;   // 🔴 ④-3: 盤面の配置を読む・クライアントなら手元の見え（AXGearCCBoardView）を生む\n	virtual void GetLifetimeReplicatedProps"),
])
fix(os.path.join(X, "XGearCCGameState.cpp"), [
    ("#include \"XGearCCGameState.h\"\n",
     "#include \"XGearCCGameState.h\"\n#include \"XGearCCBoard.h\"\n#include \"XGearCCBoardView.h\"\n"),
    ("AXGearCCGameState* AXGearCCGameState::Get(const UWorld* W)\n",
     "void AXGearCCGameState::BeginPlay()\n"
     "{\n"
     "	Super::BeginPlay();\n"
     "	UWorld* W = GetWorld();\n"
     "	if (!W) { return; }\n"
     "	if (UXGearCCBoard* B = UXGearCCBoard::Get(W)) { B->EnsureLayout(); }   // 遅延の読み込み = 規則の側が先に読んでいれば何もしない\n"
     "	if (W->GetNetMode() == NM_Client)\n"
     "	{\n"
     "		// 規則の側（GameMode）が居ない世界 = 手元の見えは自分で立つ。規則の側が居る世界では規則の側が生む（順番を保つ）\n"
     "		FActorSpawnParameters SP;\n"
     "		SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;\n"
     "		if (AXGearCCBoardView* V = W->SpawnActor<AXGearCCBoardView>(AXGearCCBoardView::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator, SP))\n"
     "		{\n"
     "			V->SetSelfDrive();\n"
     "		}\n"
     "	}\n"
     "}\n"
     "\n"
     "AXGearCCGameState* AXGearCCGameState::Get(const UWorld* W)\n"),
])
print("ok p13")
