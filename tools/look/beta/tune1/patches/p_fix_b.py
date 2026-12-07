# -*- coding: utf-8 -*-
# 網の監査 2（tools/look/cc_final/net_audit_tune1_b.md）の直し:
#   破-1 降りる柱の確かめ = 盤面の物だけ（追尾ドローン・カメラの柱・スキルの壁は数えない）
#   破-2 分身の点火の写し（bBoosting・bBoostLock・BoostIdleT）
#   判断できない 2 落とし口の上へは降りない / 3 輪の帯の中では飛び始められない
#   軽い 1 自動の着地の道が輪の帯を横切る点は選ばない / 軽い 3 盤面 A には低空飛行（ビット 4）を掛けない
#   + 台本 32 ⑤・台本 33 ④ ⑤
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *

# ---- 運動 ----
s = load("XGearCCMovement.h")
s = ins_after(s, "bool FlyRingBlocked(const FVector2D& P) const;", [
    "bool FlyRingOnPath(const FVector2D& A, const FVector2D& B) const;            // A → B の水平の道が輪の帯（入口の外）を横切る（ビット 4 の間だけ）",
])
save("XGearCCMovement.h", s)

s = load("XGearCCMovement.cpp")
s = ins_before(s, "static bool XGearCCFlyWalkActor(const AActor* A)", [
    "bool UXGearCCMovement::FlyRingOnPath(const FVector2D& A, const FVector2D& B) const",
    "{",
    TAB + "// 🔴 監査 2 軽い 1: 自動の着地の点へ向かう道が帯を横切ると、帯の縁で入力なしのまま止まる（最長 8 秒）= 横切る点は選ばない。1 m 刻み・始点は数えない（縁に戻された直後の丸めを拾わない）",
    TAB + "if (!bFlyTune) { return false; }",
    TAB + "const float L = float(FVector2D::Distance(A, B));",
    TAB + "const int32 N = FMath::Clamp(FMath::CeilToInt(L / 100.f), 1, 200);",
    TAB + "for (int32 i = 1; i <= N; ++i) { if (FlyRingBlocked(FMath::Lerp(A, B, float(i) / float(N)))) { return true; } }",
    TAB + "return false;",
    "}",
    "",
])
s = ins_before(s, "bool UXGearCCMovement::FlyColumnBlocked(const FVector& P, float InFloorZCm, float MarginCm) const", [
    "// 🔴 監査 2 破-1: 降りる柱で数える物 = 盤面の物だけ（両側が同じ地図・同じ建て方から持つ）。追尾ドローン（サーバーが毎回り置く・クライアントには遅れて届く）・",
    "//    カメラの柱（手元の見えの cvar で有効 / 無効・機体は止めない）・スキルの壁（配られてから建つ）は数えない = 前の確かめ（梁の箱だけ）と同じ線",
    "static bool XGearCCFlyColBlocker(const FHitResult& H)",
    "{",
    TAB + "const AActor* A = H.GetActor();",
    TAB + "if (!A) { return true; }",
    TAB + "if (XGearCCFlyWalkActor(A)) { return false; }",
    TAB + "if (A->ActorHasTag(TEXT(\"CC_HALOCOL\"))) { return true; }",
    TAB + "if (A->ActorHasTag(TEXT(\"CCK_CAMPILLAR\")) || A->ActorHasTag(TEXT(\"CCWall\"))) { return false; }",
    TAB + "if (A->ActorHasTag(TEXT(\"CC_KIT\"))) { return true; }",
    TAB + "return !(H.GetComponent() && H.GetComponent()->Mobility == EComponentMobility::Movable);   // 盤面の印の無い動く物（追尾ドローンなど）は数えない",
    "}",
    "",
])
s = sub_line(s, "for (const FHitResult& H : Hits) { if (!XGearCCFlyWalkActor(H.GetActor())) { return true; } }", "if (!XGearCCFlyWalkActor(H.GetActor()))", "if (XGearCCFlyColBlocker(H))")
# 落とし口
s = sub_line(s, "if (FlyColumnBlocked(P, Zc, FlyBeamMarginCm)) { return false; }", "if (FlyColumnBlocked(P, Zc, FlyBeamMarginCm)) { return false; }",
             "if (FlyColumnBlocked(P, Zc, FlyBeamMarginCm)) { return false; }" + NL + TAB + TAB + "if (XGearCCExt::HatchAt(FVector2D(P.X / 100.f, -P.Y / 100.f), 2.5f) >= 0) { return false; }   // 🔴 監査 2 判断できない 2: 落とし口（外接円 + 2.5 m）の上へは降りない（前は 45 m の円が覆っていた）")
s = ins_after(s, "if (bFlyTune && FlyRingBlocked(P)) { return false; }", [
    "if (bFlyTune && XGearCCExt::HatchAt(FVector2D(P.X / 100.f, -P.Y / 100.f), 2.5f) >= 0) { return false; }   // 🔴 監査 2: 落とし口の上へは降りに行かない",
])
# 自動の着地の道
s = ins_after(s, "if (XGearCCFlyBeamOnPath(GetWorld(), GetOwner(), From, FVector2D(P.X, P.Y), HalfHeightCm)) { continue; }", [
    "if (FlyRingOnPath(FVector2D(From.X, From.Y), FVector2D(P.X, P.Y))) { continue; }   // 🔴 監査 2 軽い 1: 道が輪の帯を横切る点は選ばない",
])
s = sub_line(s, "if (FlyPointAllowed(Pt) && FlyClearAt(FVector(Pt.X, Pt.Y, From.Z), 0.f, Zc)) { Out = Pt; return true; }", "if (FlyPointAllowed(Pt) &&", "if (FlyPointAllowed(Pt) && !FlyRingOnPath(FVector2D(From.X, From.Y), Pt) &&")
s = sub_line(s, "if (FlyPointAllowed(Q2) && FlyClearAt(FVector(Q2.X, Q2.Y, From.Z), 0.f, Zc)) { Out = Q2; return true; }", "if (FlyPointAllowed(Q2) &&", "if (FlyPointAllowed(Q2) && !FlyRingOnPath(FVector2D(From.X, From.Y), Q2) &&")
# 輪の帯の中では飛び始められない
s = sub_line(s, "if (FlyEN > Skill::FlyStartEN && !bInNoFly && !bDropping && !bSilence) { bFlying = true;", "&& !bDropping && !bSilence)", "&& !bDropping && !bSilence && !(bFlyTune && FlyRingBlocked(FVector2D(Cur.X, Cur.Y))))   /* 🔴 監査 2 判断できない 3: 輪の帯（入口の外）の中では飛び始められない */")
save("XGearCCMovement.cpp", s)

# ---- 規則: 盤面 A には低空飛行を掛けない（85 m・輪の帯・走れる面の印は盤面 B の物）----
s = load("XGearCCSkills.cpp")
s = sub_line(s, "RTune = XGearCCCfg::Tune() & 255;   // 🔴 docs/78 §5z-15", "RTune = XGearCCCfg::Tune() & 255;",
             "RTune = XGearCCCfg::Tune() & 255; { const UXGearCCBoard* Bk = UXGearCCBoard::Get(GetWorld()); if (!(Bk && Bk->IsKitBoard())) { RTune &= ~4; } }   /* 🔴 監査 2 軽い 3: 低空飛行は新盤面だけ（盤面 A = 前の飛行のまま）*/")
s = sub_line(s, "if (D->Move && Of->Move) { D->Move->BoostMeter = Of->Move->BoostMeter; }", "D->Move->BoostMeter = Of->Move->BoostMeter; }",
             "D->Move->BoostMeter = Of->Move->BoostMeter; D->Move->bBoosting = Of->Move->bBoosting; D->Move->bBoostLock = Of->Move->bBoostLock; D->Move->BoostIdleT = Of->Move->BoostIdleT; }   /* 🔴 監査 2 破-2: 点火中・空にした印・回復の待ちも写す */")
save("XGearCCSkills.cpp", s)

s = load("XGearCCRules.cpp")
s = sub_line(s, "RTune = XGearCCCfg::Tune() & 255;    // 🔴 docs/78 §5z-15", "RTune = XGearCCCfg::Tune() & 255;",
             "RTune = XGearCCCfg::Tune() & 255; { const UXGearCCBoard* Bk = UXGearCCBoard::Get(GetWorld()); if (!(Bk && Bk->IsKitBoard())) { RTune &= ~4; } }")
# 台本 32 ⑤
s = sub_line(s, "static float PressQ = -1.f, PressF = -1.f, Hp0 = 0.f, LastFire0 = 0.f, VDecoyRun = 0.f, VDecoyStop = 0.f; static int64 Auto0 = 0;", "static int64 Auto0 = 0;", "static int64 Auto0 = 0; static float Born5 = 0.f;")
OLD = '''				J->SetDrive(0.f, 0.f, true);
			}
		}
		return true;
	}
	if (GXGearCCRuleTest == 33 && InPlay())
'''
NEW = '''				J->SetDrive(0.f, 0.f, true);
			}
		}
		else if (TestStep == 9 && T >= 33.0f)
		{
			// ⑤ 監査 2 破-2: 本体が点火中・残量 0.12（点火の線 0.25 の下）で Q → 分身も点火しているか（前 = 分身は点火できない）
			++TestStep;
			J->PlaceAt(FVector2D(125.f, 0.f), 0.f);
			J->Sk.PanelUntil = 0.f; J->Move->BoostMeter = 0.12f; J->Move->bBoosting = true; J->Move->bBoostLock = false;
			J->SetDrive(1.f, 0.f, false, true);
			J->Sk.CloneReadyAt = 0.f; PressQ = T + 0.03f; Born5 = Now();
		}
		else if (TestStep == 10)
		{
			J->SetDrive(1.f, 0.f, false, true);
			if (T >= 33.2f)
			{
				++TestStep;
				int32 Nd = 0, Nb = 0; float Md = 0.f;
				for (const TWeakObjectPtr<AXGearCCPawn>& Dw : DecoyList) { if (Dw.IsValid() && Dw->DecoyOf.Get() == J && Dw->Move && Dw->DecoyBornAt >= Born5) { ++Nd; Md += Dw->Move->BoostMeter; if (Dw->Move->bBoosting) { ++Nb; } } }
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 32 ⑤ 本体が点火中・残量が点火の線の下で Q: 本体の点火 %d・残量 %.3f ｜ 新しい分身 %d 体・点火している %d・残量の平均 %.3f %s"), T, J->Move->bBoosting ? 1 : 0, J->Move->BoostMeter, Nd, Nb, Nd ? Md / float(Nd) : -1.f,
				       Ok(Nd == 2 && J->Move->bBoosting && Nb == 2));
				J->SetDrive(0.f, 0.f, true);
			}
		}
		return true;
	}
	if (GXGearCCRuleTest == 33 && InPlay())
'''
s = rep(s, OLD, NEW)
# 台本 33 ④ ⑤
OLD = '''Ok(!M->bFlying && M->FlyLands == Lands0 + 1));
		}
		return true;
	}
	return false;
}
'''
NEW = '''Ok(!M->bFlying && M->FlyLands == Lands0 + 1));
			// ④ 監査 2 判断できない 2: 落とし口の上は「降りに行ってよい点」「降りてよい床」に数えない
			int32 NH = 0, NBad = 0; FString Hs;
			for (int32 i = 0; i < 8; ++i)
			{
				FVector2D C2; float Zt = 0.f, Zf = 0.f, Sz = 0.f;
				if (!XGearCCExt::GetHatch(i, C2, Zt, Zf, Sz)) { continue; }
				++NH;
				const FVector Wp(C2.X * 100.f, -C2.Y * 100.f, O->GetActorLocation().Z + 600.f);
				float Zc2 = 0.f;
				const bool bAl = M->FlyPointAllowed(FVector2D(Wp.X, Wp.Y)), bCl = M->FlyClearAt(Wp, 0.f, Zc2);
				if (bAl || bCl) { ++NBad; }
				Hs += FString::Printf(TEXT(" #%d（%.1f, %.1f・r %.1f m・辺 %.1f）行ってよい %d・降りてよい床 %d"), i, C2.X, C2.Y, C2.Size(), Sz, bAl ? 1 : 0, bCl ? 1 : 0);
			}
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] 台本 33 ④ 落とし口 %d 個の中心:%s %s"), NH, *Hs, Ok(NH > 0 && NBad == 0));
			// ⑤ 監査 2 判断できない 3: 輪の帯（36 m・35° = 入口の外）の中では飛び始められない
			M->bFlying = false; M->bAutoLand = false; M->bFlyDesc = false; M->FlyGraceT = 0.f; M->FlyEN = 100.f;
			O->PlaceAt(FVector2D(36.f * FMath::Cos(FMath::DegreesToRadians(35.f)), 36.f * FMath::Sin(FMath::DegreesToRadians(35.f))), 0.f);
			Starts0 = M->FlyStarts; AltAt = T + 0.4f;
		}
		else if (TestStep == 5 && T >= 27.3f)
		{
			++TestStep;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 33 ⑤ 輪の帯の中（中心から %.1f m・35°）で右クリック: 飛んでいる %d・始めた +%d（0 = 飛び始められない）・帯の中と読む %d %s"), T, Rm, M->bFlying ? 1 : 0, M->FlyStarts - Starts0,
			       M->FlyRingBlocked(FVector2D(O->GetActorLocation().X, O->GetActorLocation().Y)) ? 1 : 0, Ok(!M->bFlying && M->FlyStarts == Starts0));
		}
		return true;
	}
	return false;
}
'''
s = rep(s, OLD, NEW)
save("XGearCCRules.cpp", s)
commit()
