# -*- coding: utf-8 -*-
"""HUD4 段 B の差し込み 4: ストアのガワを実キーの経路で通すリグ（xgear.CCStoreRig 1・docs/56 = 遷移のログが正しくても動いていない事が在った = 実キーで証明する）。
   PlayerController の入力の口（InputKey = ビューポートが内部で呼ぶ口）へ R・2・1・G・Esc・左・右を入れ、OS のカーソル（SetMouseLocation）を品と予約の口へ動かす。
   長押しは 1 回目 = 押した・後 = IE_Repeat（立ち上がりを増やさない = 流れの WasInputKeyJustPressed を誤って立てない）・時間で離す。
   開いている間の射撃の入力（Move->bFire）と右クリックの技（bSkillAlt）のフレームを数える（0 が正）。判定 = scripts/h4_store_check.py（[CC-STORE] の行の順）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

H = "XGearCCCfg.h"
h = load(H)
h = rep(h, "\tfloat StoreFlySlow();               // xgear.CCStoreFlySlow（予約の動きの長さの倍率・既定 1 = 550 ms・撮る時に遅く）\n",
        "\tfloat StoreFlySlow();               // xgear.CCStoreFlySlow（予約の動きの長さの倍率・既定 1 = 550 ms・撮る時に遅く）\n"
        "\tvoid SetStoreRect(int32 K, const FVector4f& R);   // HUD が描いた品（0〜2）と予約の口（10〜12）の線の箱（画面の画素）= 実キーのリグがカーソルを置く所\n"
        "\tFVector4f StoreRect(int32 K);\n")
save(H, h)

C = "XGearCCCfg.cpp"
c = load(C)
c = rep(c, "static float GXGearCCStoreFlySlow = 1.f;\n", "static FVector4f GXGearCCStoreRects[6];\nstatic float GXGearCCStoreFlySlow = 1.f;\n")
c = rep(c, "float StoreFlySlow() { return GXGearCCStoreFlySlow; }\n",
        "float StoreFlySlow() { return GXGearCCStoreFlySlow; }\n"
        "void SetStoreRect(int32 K, const FVector4f& R) { const int32 I = (K >= 10) ? 3 + (K - 10) : K; if (I >= 0 && I < 6) { GXGearCCStoreRects[I] = R; } }\n"
        "FVector4f StoreRect(int32 K) { const int32 I = (K >= 10) ? 3 + (K - 10) : K; return (I >= 0 && I < 6) ? GXGearCCStoreRects[I] : FVector4f(0.f, 0.f, 0.f, 0.f); }\n")
save(C, c)

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "\t\tStItemR[k] = FVector4f(Lx0, Ly0, Lx0 + Lw, Ly0 + Lh);\n",
        "\t\tStItemR[k] = FVector4f(Lx0, Ly0, Lx0 + Lw, Ly0 + Lh);\n\t\tXGearCCCfg::SetStoreRect(k, StItemR[k]);\n")
s = rep(s, "\t\t\tStSlotR[i] = FVector4f(X0 + 11.5f * Ss, SlotY0 + 10.5f * Ss, X0 + 79.f * Ss, SlotY0 + 79.5f * Ss);\n",
        "\t\t\tStSlotR[i] = FVector4f(X0 + 11.5f * Ss, SlotY0 + 10.5f * Ss, X0 + 79.f * Ss, SlotY0 + 79.5f * Ss);\n\t\t\tXGearCCCfg::SetStoreRect(10 + i, StSlotR[i]);\n")
s = rep(s, "\t\tif (StHov >= 0 && StHov < 3 && StHov != StSel) { StSel = StHov; StSelT = Now; ++StLogN[1]; }\n",
        "\t\tif (StHov >= 0 && StHov < 3 && StHov != StSel) { StSel = StHov; StSelT = Now; ++StLogN[1]; UE_LOG(LogTemp, Warning, TEXT(\"[CC-STORE] マウスで指した = %d 番を選んだ（白い枠）\"), StSel + 1); }\n")
save(L, s)

GH = "XGearCCGameMode.h"
gh = load(GH)
gh = rep(gh, "\tvoid TickPracticeKeys(float Dt);\n",
         "\tvoid TickPracticeKeys(float Dt);\n"
         "\tvoid TickStoreRig(float Dt);   // 🔴 HUD4 段 B: ストアのガワを実キーの経路で通す（xgear.CCStoreRig 1）\n"
         "\tfloat StoreRigT = -1.f, StoreRigLive = 0.f, StoreRigHeldUntil = -1.f;\n"
         "\tint32 StoreRigStep = 0, StoreRigFire = 0, StoreRigAlt = 0, StoreRigOpenFrames = 0;\n"
         "\tFKey StoreRigHeld;\n")
save(GH, gh)

G = "XGearCCGameMode.cpp"
g = load(G)
g = rep(g, "\tTickPracticeKeys(DeltaSeconds);\n", "\tTickPracticeKeys(DeltaSeconds);\n\tTickStoreRig(DeltaSeconds);   // 🔴 HUD4 段 B\n")
g = g.rstrip("\n") + "\n\n" + r'''// ════ 🔴 HUD4 段 B: ストアのガワの実キーのリグ（xgear.CCStoreRig 1）════
//   PlayerController の入力の口へ実キーを入れ、OS のカーソルを品と予約の口へ動かして、ストアの入力の道を 1 回ずつ通す。
//   長押し = 1 回目 IE_Pressed・後は毎フレーム IE_Repeat（立ち上がりを増やさない）・時間で IE_Released。判定 = tools/look/beta/hud4/scripts/h4_store_check.py
static int32 GXGearCCStoreRig = 0;
static FAutoConsoleVariableRef CVarXGearCCStoreRig(TEXT("xgear.CCStoreRig"), GXGearCCStoreRig,
	TEXT("CC HUD4 段 B: 1 = ストアのガワを実キーの経路で 1 巡（R・2・Esc・1 の長押し・R・カーソル・右と左の長押し・G の長押しとタップ・Esc × 3）。HUD4 が描かれてから 3 秒で始める"), ECVF_Cheat);
void AXGearCCGameMode::TickStoreRig(float Dt)
{
	if (GXGearCCStoreRig == 0) { return; }
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	AXGearCCPawn* P = PC ? Cast<AXGearCCPawn>(PC->GetPawn()) : nullptr;
	if (!PC || !P || !P->Move) { return; }
	if (StoreRigT < 0.f)
	{
		StoreRigLive = XGearCCCfg::Hud4Live() ? StoreRigLive + Dt : 0.f;
		if (StoreRigLive < 3.f) { return; }
		StoreRigT = 0.f; StoreRigStep = 0; StoreRigFire = 0; StoreRigAlt = 0; StoreRigOpenFrames = 0; StoreRigHeldUntil = -1.f;
		UE_LOG(LogTemp, Warning, TEXT("[CC-STORE-RIG] 始め（実キーの口 = PlayerController::InputKey・カーソル = SetMouseLocation）"));
	}
	StoreRigT += Dt;
	struct FStep { float T; int32 Kind; FKey K; float Dur; int32 At; const TCHAR* Name; };
	// Kind 0 = キー（Dur 秒 押す）/ 1 = カーソルを品（At 0〜2）か予約の口（10〜12）の真ん中へ / 2 = 終わり
	static const FStep Steps[] = {
		{ 0.0f,  0, EKeys::R,                0.10f, 0,  TEXT("R（開く）") },
		{ 1.0f,  0, EKeys::Two,              0.10f, 0,  TEXT("2 のタップ（選ぶ）") },
		{ 2.0f,  0, EKeys::Escape,           0.10f, 0,  TEXT("Esc（閉じる・タイトルへ戻る？は出ない）") },
		{ 3.0f,  0, EKeys::One,              1.00f, 0,  TEXT("1 の長押し 1.0 秒（輪 → 光る）") },
		{ 5.0f,  0, EKeys::R,                0.10f, 0,  TEXT("R（開く）") },
		{ 5.5f,  1, EKeys::Invalid,          0.f,   2,  TEXT("カーソル → 3 番の品") },
		{ 6.0f,  0, EKeys::RightMouseButton, 1.00f, 0,  TEXT("右の長押し 1.0 秒（3 番を予約）") },
		{ 7.5f,  1, EKeys::Invalid,          0.f,   1,  TEXT("カーソル → 2 番の品") },
		{ 8.0f,  0, EKeys::LeftMouseButton,  1.00f, 0,  TEXT("左の長押し 1.0 秒（輪 → 光る・射撃は出ない）") },
		{ 9.5f,  1, EKeys::Invalid,          0.f,   10, TEXT("カーソル → 予約の口 1") },
		{ 10.0f, 0, EKeys::RightMouseButton, 1.00f, 0,  TEXT("右の長押し 1.0 秒（口の品の予約を外す）") },
		{ 11.5f, 0, EKeys::G,                1.00f, 0,  TEXT("G の長押し 1.0 秒（基金の帯）") },
		{ 13.0f, 0, EKeys::G,                0.10f, 0,  TEXT("G のタップ（区切り 1 つ）") },
		{ 14.0f, 0, EKeys::Escape,           0.10f, 0,  TEXT("Esc（閉じる）") },
		{ 15.0f, 0, EKeys::Escape,           0.10f, 0,  TEXT("Esc（閉じた後 = 陽性対照 = タイトルへ戻る？が出る）") },
		{ 15.6f, 0, EKeys::Escape,           0.10f, 0,  TEXT("Esc（戻る？をやめる）") },
		{ 16.5f, 2, EKeys::Invalid,          0.f,   0,  TEXT("終わり") },
	};
	if (StoreRigHeldUntil >= 0.f)
	{
		if (StoreRigT >= StoreRigHeldUntil) { PC->InputKey(FInputKeyParams(StoreRigHeld, IE_Released, 0.0, false)); StoreRigHeldUntil = -1.f; }
		else { PC->InputKey(FInputKeyParams(StoreRigHeld, IE_Repeat, 1.0, false)); }
	}
	if (XGearCCCfg::StoreOpen())
	{
		++StoreRigOpenFrames;
		if (P->Move->bFire) { ++StoreRigFire; }
		if (P->Move->bSkillAlt) { ++StoreRigAlt; }
	}
	while (StoreRigStep < int32(UE_ARRAY_COUNT(Steps)) && StoreRigT >= Steps[StoreRigStep].T)
	{
		const FStep& S = Steps[StoreRigStep++];
		if (S.Kind == 0)
		{
			if (StoreRigHeldUntil >= 0.f) { PC->InputKey(FInputKeyParams(StoreRigHeld, IE_Released, 0.0, false)); }
			StoreRigHeld = S.K; StoreRigHeldUntil = StoreRigT + S.Dur;
			PC->InputKey(FInputKeyParams(S.K, IE_Pressed, 1.0, false));
			UE_LOG(LogTemp, Warning, TEXT("[CC-STORE-RIG] %.1f 秒 %s"), S.T, S.Name);
		}
		else if (S.Kind == 1)
		{
			const FVector4f R = XGearCCCfg::StoreRect(S.At);
			const int32 X = FMath::RoundToInt((R.X + R.Z) * 0.5f), Y = FMath::RoundToInt((R.Y + R.W) * 0.5f);
			PC->SetMouseLocation(X, Y);
			float Mx = -1.f, My = -1.f;
			const bool bOk = PC->GetMousePosition(Mx, My);
			UE_LOG(LogTemp, Warning, TEXT("[CC-STORE-RIG] %.1f 秒 %s = カーソルを (%d, %d) へ ｜ 読み戻し %s (%.0f, %.0f)"), S.T, S.Name, X, Y, bOk ? TEXT("在る") : TEXT("無い"), Mx, My);
		}
		else
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-STORE-RIG] 終わり ｜ 開いていたフレーム %d・その間の射撃の入力 %d フレーム・右クリックの技の入力 %d フレーム"), StoreRigOpenFrames, StoreRigFire, StoreRigAlt);
			GXGearCCStoreRig = 0;
			StoreRigT = -1.f; StoreRigLive = 0.f;
		}
	}
}
'''
save(G, g)
commit()
print("OK b4 rig")
