# -*- coding: utf-8 -*-
"""段 6 の bot に依らない部分 ④-g: HUD の清書 = docs/89 §7.1 の定位置へ並べる（🔴 見た目 = 大きさ・色・並びの判断はしない = Fable が後で決める）。
   今ある値だけで作る（配る値は足さない）:
   ・上中央: 1 行目（点と時計）・2 行目（コアの状態）は前のまま + 3 行目 = サブ拠点 2 つの状態・終盤まで mm:ss。知らせの行は 3 行目の下へ（0.09 → 0.125）
   ・左上: 味方 3 機（ロール・名札・HP の棒 = 味方だけに届く AllyHP・撃破なら「復帰を待っている」）
   ・左下: 自機（ロール・名札 / HP の数と棒 / EN・壁・飛行の計器・奥の手・ブースト）= 前は下中央の 2 行
   ・下中央: スキル 3 枠（キー・名前・使えない理由 = 封印 / 麻痺 / 撃破・F は奥の手のたまり）
   ・倒されたときの一言は画面の中央へ（復帰の画面の代わり）
   外した物（配る値が要る = 段 6 の残り）: 撃破の列（右上）・地図（右下）・スキルの残り秒・被弾の向きの弧・制圧の輪。"""
import os
import re

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
rel = os.path.join("tools", "ue", "cpp_src", "XGear", "XGearCCHUD.cpp")
p = os.path.join(REPO, rel)
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")


def rep(s, old, new):
    c = s.count(old)
    if c != 1:
        raise SystemExit("PATCH FAIL expected 1 found %d :: %r" % (c, old[:90]))
    return s.replace(old, new)


s = rep(s, "					else { Mid(0.09f, EventQ[0].Key, ", "					else { Mid(0.125f, EventQ[0].Key, ")
# 上中央の 3 行目（コアの行の直後）
s = rep(s, "			Mid(0.055f, CoreS, GSm->bCoreContested ? FLinearColor(1.f, 0.85f, 0.3f) : FLinearColor(0.85f, 0.9f, 1.f));\n",
        "			Mid(0.055f, CoreS, GSm->bCoreContested ? FLinearColor(1.f, 0.85f, 0.3f) : FLinearColor(0.85f, 0.9f, 1.f));\n"
        "			// ---- 🔴 段 6（docs/89 §7.1 上中央）: サブ拠点 2 つ・終盤まで ----\n"
        "			{\n"
        "				auto SubS = [&](int8 O, int8 Cap, float Pg)\n"
        "				{\n"
        "					if (O == Mine) { return FString(TEXT(\"味方\")); }\n"
        "					if (O == Theirs) { return FString(TEXT(\"相手\")); }\n"
        "					return Cap >= 0 ? FString::Printf(TEXT(\"%s %d%%\"), Cap == Mine ? TEXT(\"味方\") : TEXT(\"相手\"), FMath::RoundToInt(Pg * 100.f)) : FString(TEXT(\"中立\"));\n"
        "				};\n"
        "				const float ToEnd = GSm->EndgameAtSec - GSm->Elapsed();\n"
        "				const FString EndS = (GSm->MatchStartTime >= 0.f && ToEnd > 0.f) ? FString::Printf(TEXT(\" ・ 終盤まで %d:%02d\"), FMath::FloorToInt(ToEnd) / 60, FMath::FloorToInt(ToEnd) % 60) : FString();\n"
        "				Mid(0.088f, FString::Printf(TEXT(\"サブ 1: %s ・ サブ 2: %s%s\"), *SubS(GSm->SubOwner0, GSm->SubCapTeam0, GSm->SubProgress0), *SubS(GSm->SubOwner1, GSm->SubCapTeam1, GSm->SubProgress1), *EndS),\n"
        "				    FLinearColor(0.8f, 0.85f, 0.95f));\n"
        "			}\n")
# 自機の 2 行（下中央）→ 左下・味方 3 機（左上）・スキル 3 枠（下中央）
OLD_A = ("			Mid(0.92f, Me->bDead ? FString(TEXT(\"撃破された — 復帰を待っている\")) : FString::Printf(TEXT(\"HP %d / %d\"), FMath::CeilToInt(Me->HP), FMath::RoundToInt(Me->MaxHP)),\n"
         "			    Me->bDead ? FLinearColor(1.f, 0.4f, 0.35f) : FLinearColor::White);\n")
NEW_A = r'''			// ==== 🔴 段 6（docs/89 §7.1）: 左上 = 味方 3 機 / 左下 = 自機 / 下中央 = スキル 3 枠。見た目（大きさ・色・並び）は後で決める ====
			const float ScL = FMath::Max(1.f, H / 720.f) * 1.1f;
			auto Left = [&](float X, float Y, const FString& S, const FLinearColor& C, float K)
			{
				FCanvasTextItem T(FVector2D(X, Y), FText::FromString(S), F, C);
				T.Scale = FVector2D(ScL * K, ScL * K);
				T.EnableShadow(FLinearColor(0.f, 0.f, 0.f, 0.9f));
				Canvas->DrawItem(T);
			};
			auto Bar = [&](float X, float Y, float Bw, float Bh, float Frac, const FLinearColor& C)
			{
				FCanvasTileItem Bg(FVector2D(X, Y), FVector2D(Bw, Bh), FLinearColor(0.12f, 0.13f, 0.16f, 0.85f));
				Bg.BlendMode = SE_BLEND_Translucent;
				Canvas->DrawItem(Bg);
				FCanvasTileItem Fg(FVector2D(X, Y), FVector2D(Bw * FMath::Clamp(Frac, 0.f, 1.f), Bh), C);
				Fg.BlendMode = SE_BLEND_Translucent;
				Canvas->DrawItem(Fg);
			};
			// 左上: 味方 3 機（HP = 味方だけに届く AllyHP）
			{
				const AXGearCCTeamState* MyTs = nullptr;
				for (TActorIterator<AXGearCCTeamState> It(GetWorld()); It; ++It) { if (It->Team == Mine) { MyTs = *It; } }
				TArray<AXGearCCPawn*> Al;
				for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (*It != Me && It->Team == Mine && !It->bIsDecoy && It->MaxHP > 0.f) { Al.Add(*It); } }
				Al.Sort([](const AXGearCCPawn& A, const AXGearCCPawn& B) { return A.NameTag < B.NameTag; });
				for (int32 i = 0; i < Al.Num(); ++i)
				{
					const AXGearCCPawn* A = Al[i];
					int32 Hp = -1;
					if (MyTs) { for (const FXGearCCTeamHP& R : MyTs->AllyHP) { if (R.Who == A) { Hp = R.HP; } } }
					const float X0 = W * 0.015f, Y0 = H * (0.03f + 0.06f * float(i));
					Left(X0, Y0, FString::Printf(TEXT("%s  %s"), Roles[FMath::Clamp(int32(A->RoleIdx), 0, RoleCount() - 1)].Name, *A->NameTag), A->bDead ? FLinearColor(0.6f, 0.6f, 0.65f) : FLinearColor::White, 1.f);
					if (A->bDead) { Left(X0, Y0 + H * 0.026f, TEXT("撃破 — 復帰を待っている"), FLinearColor(1.f, 0.45f, 0.4f), 0.9f); }
					else { Bar(X0, Y0 + H * 0.03f, W * 0.12f, H * 0.008f, Hp >= 0 ? float(Hp) / FMath::Max(1.f, A->MaxHP) : 0.f, FLinearColor(0.45f, 0.75f, 1.f, 0.95f)); }
				}
			}
			// 左下: 自機
			{
				const float X0 = W * 0.015f, Y0 = H * 0.80f;
				Left(X0, Y0, FString::Printf(TEXT("%s  %s"), Roles[FMath::Clamp(int32(Me->RoleIdx), 0, RoleCount() - 1)].Name, *Me->NameTag), FLinearColor::White, 1.1f);
				if (Me->bDead)
				{
					Left(X0, Y0 + H * 0.04f, TEXT("撃破された"), FLinearColor(1.f, 0.4f, 0.35f), 1.f);
					Mid(0.42f, TEXT("撃破された — 復帰を待っている"), FLinearColor(1.f, 0.4f, 0.35f));
				}
				else
				{
					Left(X0, Y0 + H * 0.04f, FString::Printf(TEXT("HP %d / %d"), FMath::CeilToInt(Me->HP), FMath::RoundToInt(Me->MaxHP)), FLinearColor::White, 1.f);
					Bar(X0, Y0 + H * 0.075f, W * 0.16f, H * 0.012f, Me->HP / FMath::Max(1.f, Me->MaxHP), FLinearColor(0.45f, 0.85f, 0.55f, 0.95f));
					const int32 Meter = Me->RoleIdx == 1 ? int32(Me->NetSkill.Charges) : (Me->RoleIdx == 3 && Me->Move ? int32(Me->Move->FlyEN) : int32(Me->NetSkill.EN));
					Left(X0, Y0 + H * 0.095f, FString::Printf(TEXT("%s %d   奥の手 %d%%   ブースト %d%%"), Me->RoleIdx == 1 ? TEXT("壁") : (Me->RoleIdx == 3 ? TEXT("飛行") : TEXT("EN")), Meter,
					     int32(Me->NetSkill.Ult), FMath::RoundToInt(Me->NetOwn.BoostMeter * 100.f)), FLinearColor(0.8f, 0.9f, 1.f), 0.95f);
				}
			}
			// 下中央: スキル 3 枠（キー・名前・使えない理由。F = 奥の手のたまり）
			{
				static const TCHAR* Keys[3] = { TEXT("Q"), TEXT("E"), TEXT("F") };
				const float Bw = W * 0.11f, Bh = H * 0.07f, Gap = W * 0.008f;
				const float X0 = W * 0.5f - (3.f * Bw + 2.f * Gap) * 0.5f, Y0 = H * 0.875f;
				for (int32 k = 0; k < 3; ++k)
				{
					const float Xk = X0 + float(k) * (Bw + Gap);
					const bool bUltReady = (k == 2 && Me->NetSkill.Ult >= 100);
					FCanvasTileItem Bx(FVector2D(Xk, Y0), FVector2D(Bw, Bh), bUltReady ? FLinearColor(0.35f, 0.3f, 0.1f, 0.8f) : FLinearColor(0.06f, 0.07f, 0.10f, 0.75f));
					Bx.BlendMode = SE_BLEND_Translucent;
					Canvas->DrawItem(Bx);
					Left(Xk + Bw * 0.06f, Y0 + Bh * 0.08f, FString::Printf(TEXT("%s  %s"), Keys[k], XGearCCFlow::RoleSkill(Me->RoleIdx, k)), FLinearColor::White, 0.9f);
					FString Why;
					if (Me->bDead) { Why = TEXT("撃破"); }
					else if (Me->StatusBits & 4) { Why = TEXT("封印"); }
					else if (Me->StatusBits & 1) { Why = TEXT("麻痺"); }
					else if (k == 2) { Why = bUltReady ? FString(TEXT("使える")) : FString::Printf(TEXT("奥の手 %d%%"), int32(Me->NetSkill.Ult)); }
					else if (Me->RoleIdx == 1 && k == 0) { Why = FString::Printf(TEXT("残り %d 回"), int32(Me->NetSkill.Charges)); }
					Left(Xk + Bw * 0.06f, Y0 + Bh * 0.52f, Why, bUltReady ? FLinearColor(1.f, 0.9f, 0.4f) : FLinearColor(0.75f, 0.8f, 0.9f), 0.85f);
				}
			}
'''
s = rep(s, OLD_A, NEW_A)
# 自機の EN の行（下中央の 2 行目）は左下へ移したので消す
OLD_B = ("				Mid(0.955f, FString::Printf(TEXT(\"%s %d   奥の手 %d%%%s\"), Me->RoleIdx == 1 ? TEXT(\"壁\") : TEXT(\"EN\"), Me->RoleIdx == 1 ? int32(Me->NetSkill.Charges) : (Me->RoleIdx == 3 && Me->Move ? int32(Me->Move->FlyEN) : int32(Me->NetSkill.EN)), int32(Me->NetSkill.Ult), Me->NetSkill.Ult >= 100 ? TEXT(\"（F）\") : TEXT(\"\")),\n"
         "				    Me->NetSkill.Ult >= 100 ? FLinearColor(1.f, 0.9f, 0.4f) : FLinearColor(0.8f, 0.9f, 1.f));\n")
s = rep(s, OLD_B, "				// 🔴 段 6: EN・奥の手の行は左下（自機）とスキルの F 枠へ移した\n")
if "#include \"XGearCCTeamState.h\"" not in s:
    raise SystemExit("PATCH FAIL: TeamState の include が無い")
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8"))
print("ok p111")
