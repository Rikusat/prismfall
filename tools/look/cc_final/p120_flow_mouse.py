# -*- coding: utf-8 -*-
"""Ric 2026-11-20 ①: ロール選択とリザルトのマウスのクリック（キーはそのまま）。
   ・HUD が描いた枠（ロールのカード 5 つ・リザルトのボタン 3 つ）を手元の段（XGearCCFlow）に毎回書く。
   ・GameMode = 左クリック（実キーの口）の瞬間のマウスの位置で枠に当てる → キーと同じ動き。[CC-FLOW] クリック (x, y) → 何
     🔴 画面の無いラン（-RenderOffscreen）はマウスの位置が取れない = 台本だけ「次のクリックの位置」を XGearCCFlow に置く（押すのは実キーの口）。
   ・カーソル = ロール選択とリザルトの間は出す（機体のマウスの捕まえ方 = 段が試合に戻ると捕まえ直す）。
   ・リザルトの 3 つの選び方は 1 行の文字だったのを、押せる 3 つの枠に（見た目の判断はしない）。
   ・台本 xgear.CCFlowRig 4 = ロール選択で 4 枚目（オペレーター）のカードの中心をクリック・リザルトで「タイトルへ」の枠の中心をクリック。"""
import os

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join("tools", "ue", "cpp_src", "XGear")


def load(rel):
    p = os.path.join(REPO, rel)
    raw = open(p, "rb").read()
    return p, (b"\r\n" in raw), raw.decode("utf-8").replace("\r\n", "\n")


def save(p, crlf, s):
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))


def rep(s, old, new, rel):
    c = s.count(old)
    if c != 1:
        raise SystemExit("PATCH FAIL %s expected 1 found %d :: %r" % (rel, c, old[:90]))
    return s.replace(old, new)


# ---------------------------------------------------------------- 手元の段: 枠と台本のクリック
rel = os.path.join(X, "XGearCCFlow.h")
p, crlf, s = load(rel)
s = rep(s, "	const TCHAR* RoleTrait(int32 R);                // 特性\n",
        "	const TCHAR* RoleTrait(int32 R);                // 特性\n"
        "	// 🔴 段 6 ①（Ric 2026-11-20）: マウスのクリック。HUD が描いた枠を毎回書き、GameMode が左クリックの位置で当てる\n"
        "	//   動き = 1〜5 ロール / 11 もう一度 / 12 ロールを変えて / 13 タイトルへ\n"
        "	void SetHits(const TArray<FBox2D>& Boxes, const TArray<int32>& Acts);\n"
        "	int32 HitAt(const FVector2D& P);\n"
        "	bool HitCenter(int32 Act, FVector2D& Out);       // 台本: その動きの枠の中心\n"
        "	void SetRigClick(const FVector2D& P);            // 台本: 画面の無いランの次のクリックの位置（押すのは実キーの口）\n"
        "	bool TakeRigClick(FVector2D& Out);\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCFlow.cpp")
p, crlf, s = load(rel)
s = rep(s, "	bool GFlowSetMatch = false;\n",
        "	bool GFlowSetMatch = false;\n"
        "	TArray<FBox2D> GHitBox;\n"
        "	TArray<int32> GHitAct;\n"
        "	bool GRigClick = false;\n"
        "	FVector2D GRigClickAt = FVector2D::ZeroVector;\n", rel)
s = s.rstrip("\n") + "\n" + r'''
void XGearCCFlow::SetHits(const TArray<FBox2D>& Boxes, const TArray<int32>& Acts) { GHitBox = Boxes; GHitAct = Acts; }
int32 XGearCCFlow::HitAt(const FVector2D& P)
{
	for (int32 i = 0; i < GHitBox.Num() && i < GHitAct.Num(); ++i) { if (GHitBox[i].IsInside(P)) { return GHitAct[i]; } }
	return 0;
}
bool XGearCCFlow::HitCenter(int32 Act, FVector2D& Out)
{
	for (int32 i = 0; i < GHitBox.Num() && i < GHitAct.Num(); ++i) { if (GHitAct[i] == Act) { Out = GHitBox[i].GetCenter(); return true; } }
	return false;
}
void XGearCCFlow::SetRigClick(const FVector2D& P) { GRigClick = true; GRigClickAt = P; }
bool XGearCCFlow::TakeRigClick(FVector2D& Out)
{
	if (!GRigClick) { return false; }
	GRigClick = false;
	Out = GRigClickAt;
	return true;
}
'''
s = rep(s, "	if (S != EStage::Live) { GLeaveConfirm = false; }\n",
        "	if (S != EStage::Live) { GLeaveConfirm = false; }\n	GHitBox.Reset(); GHitAct.Reset();   // 段が変わったら前の画面の枠は捨てる\n", rel)
save(p, crlf, s)
print("ok", rel)

# ---------------------------------------------------------------- HUD: 枠を書く・リザルトの 3 つを押せる枠に
rel = os.path.join(X, "XGearCCHUD.cpp")
p, crlf, s = load(rel)
s = rep(s, "		const float Cw = W * 0.17f, Ch = H * 0.56f, Gap = W * 0.012f;\n",
        "		const float Cw = W * 0.17f, Ch = H * 0.56f, Gap = W * 0.012f;\n"
        "		TArray<FBox2D> HitB;\n		TArray<int32> HitA;\n", rel)
s = rep(s, "			Box(Xc, Y0, Cw, Ch, FLinearColor(0.08f, 0.10f, 0.14f, 0.92f));\n",
        "			Box(Xc, Y0, Cw, Ch, FLinearColor(0.08f, 0.10f, 0.14f, 0.92f));\n"
        "			HitB.Add(FBox2D(FVector2D(Xc, Y0), FVector2D(Xc + Cw, Y0 + Ch)));   // 🔴 段 6 ①: クリックの枠\n"
        "			HitA.Add(r + 1);\n", rel)
s = rep(s, "		Text(W * 0.5f, H * 0.82f, KeptRole() >= 0 ? FString(TEXT(\"同じロールで出撃する…\")) : FString(TEXT(\"1〜5 = 選んで出撃（秒読み 5 秒）  ／  Esc = タイトルへ\")), Dim, 1.f, true);\n",
        "		Text(W * 0.5f, H * 0.82f, KeptRole() >= 0 ? FString(TEXT(\"同じロールで出撃する…\")) : FString(TEXT(\"1〜5 か カードをクリック = 選んで出撃（秒読み 5 秒）  ／  Esc = タイトルへ\")), Dim, 1.f, true);\n"
        "		SetHits(HitB, HitA);\n", rel)
s = rep(s, "		Text(W * 0.5f, H * 0.86f, TEXT(\"1 = もう一度（同じロール）   ／   2 = ロールを変えて   ／   3 = タイトルへ\"), Acc, 1.15f, true);\n",
        "		// 🔴 段 6 ①: 3 つの選び方を押せる枠に（キー 1・2・3 はそのまま）\n"
        "		{\n"
        "			static const TCHAR* Lb[3] = { TEXT(\"1  もう一度（同じロール）\"), TEXT(\"2  ロールを変えて\"), TEXT(\"3  タイトルへ\") };\n"
        "			const float Bw = W * 0.2f, Bh = H * 0.06f, Gp = W * 0.015f, Bx0 = W * 0.5f - (3.f * Bw + 2.f * Gp) * 0.5f, By = H * 0.84f;\n"
        "			TArray<FBox2D> HitB;\n			TArray<int32> HitA;\n"
        "			for (int32 k = 0; k < 3; ++k)\n"
        "			{\n"
        "				const float Bx = Bx0 + float(k) * (Bw + Gp);\n"
        "				Box(Bx, By, Bw, Bh, FLinearColor(0.10f, 0.12f, 0.17f, 0.95f));\n"
        "				Text(Bx + Bw * 0.5f, By + Bh * 0.22f, Lb[k], Acc, 1.05f, true);\n"
        "				HitB.Add(FBox2D(FVector2D(Bx, By), FVector2D(Bx + Bw, By + Bh)));\n"
        "				HitA.Add(11 + k);\n"
        "			}\n"
        "			SetHits(HitB, HitA);\n"
        "		}\n", rel)
save(p, crlf, s)
print("ok", rel)

# ---------------------------------------------------------------- GameMode: 左クリックで当てる・台本 4
rel = os.path.join(X, "XGearCCGameMode.cpp")
p, crlf, s = load(rel)
s = rep(s, "	const AXGearCCGameState* GSf = AXGearCCGameState::Get(GetWorld());\n	switch (Stage())\n	{\n	case EStage::RoleSelect:\n	{\n		int32 R = -1;\n",
        "	const AXGearCCGameState* GSf = AXGearCCGameState::Get(GetWorld());\n"
        "	// 🔴 段 6 ①: 左クリック（実キーの口）の瞬間のマウスの位置で、HUD が描いた枠に当てる。画面の無いランは台本の位置\n"
        "	int32 Click = 0;\n"
        "	if ((Stage() == EStage::RoleSelect || Stage() == EStage::Result) && Pressed(EKeys::LeftMouseButton))\n"
        "	{\n"
        "		FVector2D M(-1.f, -1.f);\n"
        "		FVector2D Rg;\n"
        "		const bool bRig = TakeRigClick(Rg);\n"
        "		float Mx = 0.f, My = 0.f;\n"
        "		if (bRig) { M = Rg; }\n"
        "		else if (PC && PC->GetMousePosition(Mx, My)) { M = FVector2D(Mx, My); }\n"
        "		Click = (M.X >= 0.f) ? HitAt(M) : 0;\n"
        "		UE_LOG(LogTemp, Warning, TEXT(\"[CC-FLOW] クリック (%.0f, %.0f)%s → %s\"), M.X, M.Y, bRig ? TEXT(\"（台本の位置）\") : TEXT(\"\"),\n"
        "		       Click >= 1 && Click <= 5 ? *FString::Printf(TEXT(\"カード %d（%s）\"), Click, Roles[Click - 1].Name) : (Click >= 11 ? *FString::Printf(TEXT(\"リザルトの %d\"), Click - 10) : TEXT(\"枠の外\")));\n"
        "	}\n"
        "	switch (Stage())\n	{\n	case EStage::RoleSelect:\n	{\n		int32 R = (Click >= 1 && Click <= 5) ? Click - 1 : -1;\n", rel)
s = rep(s, "		if (R < 0 && GXGearCCFlowRig != 0 && !bFlowRigRoleDone && FlowT >= 2.f) { bFlowRigRoleDone = true; RigPress(",
        "		if (R < 0 && GXGearCCFlowRig == 4 && !bFlowRigRoleDone && FlowT >= 2.f)\n"
        "		{\n"
        "			// 🔴 段 6 ① の台本: 4 枚目（オペレーター）のカードの中心をクリック（位置は台本・押すのは実キーの口）\n"
        "			FVector2D C;\n"
        "			if (HitCenter(4, C)) { bFlowRigRoleDone = true; SetRigClick(C); RigPress(EKeys::LeftMouseButton, *FString::Printf(TEXT(\"クリック（カード 4 の中心 (%.0f, %.0f)）\"), C.X, C.Y)); }\n"
        "		}\n"
        "		if (R < 0 && GXGearCCFlowRig != 0 && GXGearCCFlowRig != 4 && !bFlowRigRoleDone && FlowT >= 2.f) { bFlowRigRoleDone = true; RigPress(", rel)
s = rep(s, "		if (GXGearCCFlowRig != 0 && !bFlowRigResultDone && FlowT >= 3.f) { bFlowRigResultDone = true; RigPress(EKeys::Three, TEXT(\"3（タイトルへ）\")); }\n",
        "		if (GXGearCCFlowRig == 4 && !bFlowRigResultDone && FlowT >= 3.f)\n"
        "		{\n"
        "			FVector2D C;\n"
        "			if (HitCenter(13, C)) { bFlowRigResultDone = true; SetRigClick(C); RigPress(EKeys::LeftMouseButton, *FString::Printf(TEXT(\"3（タイトルへ）の枠をクリック（中心 (%.0f, %.0f)）\"), C.X, C.Y)); }\n"
        "		}\n"
        "		if (GXGearCCFlowRig != 0 && GXGearCCFlowRig != 4 && !bFlowRigResultDone && FlowT >= 3.f) { bFlowRigResultDone = true; RigPress(EKeys::Three, TEXT(\"3（タイトルへ）\")); }\n", rel)
s = rep(s, "		if (Pressed(EKeys::One))\n		{\n			SetKeptRole(Me ? Me->RoleIdx : -1);\n",
        "		if (Pressed(EKeys::One) || Click == 11)\n		{\n			SetKeptRole(Me ? Me->RoleIdx : -1);\n", rel)
s = rep(s, "		else if (Pressed(EKeys::Two))\n		{\n			SetKeptRole(-1);\n",
        "		else if (Pressed(EKeys::Two) || Click == 12)\n		{\n			SetKeptRole(-1);\n", rel)
s = rep(s, "		else if (Pressed(EKeys::Three) || Pressed(EKeys::Escape)) { XGearCCSound::Play(XGearCCSound::EId::Confirm); LeaveFlowToTitle(TEXT(\"リザルトの タイトルへ\")); }\n",
        "		else if (Pressed(EKeys::Three) || Pressed(EKeys::Escape) || Click == 13) { XGearCCSound::Play(XGearCCSound::EId::Confirm); LeaveFlowToTitle(TEXT(\"リザルトの タイトルへ\")); }\n", rel)
save(p, crlf, s)
print("ok", rel)

# ---------------------------------------------------------------- 機体: ロール選択とリザルトの間はカーソルを出す
rel = os.path.join(X, "XGearCCPawn.cpp")
p, crlf, s = load(rel)
s = rep(s, "	else if (MouseCapState == 1)\n	{\n		MouseCapState = 0;\n",
        "	else if (!bWant && IsLocallyControlled() && (XGearCCFlow::Stage() == XGearCCFlow::EStage::RoleSelect || XGearCCFlow::Stage() == XGearCCFlow::EStage::Result) && !PC->bShowMouseCursor)\n"
        "	{\n"
        "		// 🔴 段 6 ①: ロール選択とリザルトの間はカーソルを出す（クリックで選ぶ）。試合に戻ると上の枝が捕まえ直す\n"
        "		MouseCapState = 0;\n"
        "		PC->bShowMouseCursor = true;\n"
        "		FInputModeGameAndUI Mode;\n"
        "		Mode.SetHideCursorDuringCapture(false);\n"
        "		PC->SetInputMode(Mode);\n"
        "		UE_LOG(LogTemp, Warning, TEXT(\"[CC-AIM] カーソルを出した（%s = クリックで選ぶ）\"), XGearCCFlow::StageName(XGearCCFlow::Stage()));\n"
        "	}\n"
        "	else if (MouseCapState == 1)\n	{\n		MouseCapState = 0;\n", rel)
save(p, crlf, s)
print("ok", rel)

# ---------------------------------------------------------------- 導線の判定の道具: --click
rel = os.path.join("tools", "net", "xgear_flow_check.py")
p, crlf, s = load(rel)
s = rep(s, "    if \"--shots\" in sys.argv:\n",
        "    if \"--click\" in sys.argv:\n"
        "        # 🔴 段 6 ①: ロール選択とリザルトをクリックで通した（キーでなく）= クリックの行が枠に当たり、その動きで段が進んだ\n"
        "        cr = [l for l in lines if re.search(r\"\\[CC-FLOW\\] クリック \\(\", l)]\n"
        "        R.append((any(\"カード 4（オペレーター）\" in l for l in cr), \"クリックでロール（カード 4 = オペレーター）を選んだ\", \"%d 行\" % sum(1 for l in cr if \"カード\" in l)))\n"
        "        R.append((any(\"リザルトの 3\" in l for l in cr), \"クリックでリザルトの 3（タイトルへ）を選んだ\", \"%d 行\" % sum(1 for l in cr if \"リザルトの\" in l)))\n"
        "        R.append((any(\"カーソルを出した\" in l for l in lines), \"ロール選択・リザルトの間はカーソルが出た\", \"%d 行\" % sum(1 for l in lines if \"カーソルを出した\" in l)))\n"
        "    if \"--shots\" in sys.argv:\n", rel)
save(p, crlf, s)
print("ok", rel)
print("ok p120")
