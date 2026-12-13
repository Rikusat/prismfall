# -*- coding: utf-8 -*-
# tune9 段 2（docs/78 §5z-36 の 3 (d)・4）:
#   ① bot の跳ね返りの後の舵 2 回目: 1 回目（0.9 秒・壁に沿う舵だけ）は詰まりが減らなかった（18 → 21・同じ種 1 の型 1）。
#      詰まりの当たりは戻る速さ 3〜5 m/s = 跳ね返りの下限（面へ 4 m/s）ぎりぎりのゆっくりした当たりのくり返し。
#      = 跳ね返った後は、跳ね返った所から 5 m 離れるか 1.5 秒の間、壁に沿う舵 + 速さを 3.5 m/s 以下に（面へ 4 m/s 未満 = 前の「滑る」応答になる = 型 0 の擦りと同じ）。
#   ② 落とし口の行列（段 17）の「着地の 1 秒後に動けている」: 型 1 では跳ね返りで向きが変わる = 動いた距離が小さくても、速さ 1 m/s 以上なら動けている（挟まりと分ける）。
#      型 0 は前の式のまま（1 m 動いた）
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

NL, T = tp.NL, tp.TAB

s = tp.load("XGearCCBotBrain.cpp")
s = tp.rep(s, "				M.K1GuideT = 0.9f; M.K1GuideN2 = Me.BounceN.GetSafeNormal(); ++M.K1GuideN;",
           "				M.K1GuideT = 1.5f; M.K1GuideN2 = Me.BounceN.GetSafeNormal(); ++M.K1GuideN;   // 🔴 段 2 の 2 回目: 0.9 → 1.5 秒（5 m 離れたら終わる = 下）")
s = tp.rep(s, "		M.K1GuideT -= Dt;" + NL,
           "		M.K1GuideT -= Dt;" + NL
           + "		if (FVector2D::Distance(Me.Pos, M.K1LastBounceXY) > 5.f) { M.K1GuideT = 0.f; return; }   // 跳ね返った所から 5 m 離れた = 終わり" + NL)
s = tp.rep(s, "		Out.Throttle = FMath::Min(Out.Throttle, 0.7f);" + NL
           + "		Out.bBoost = false;" + NL,
           "		// 🔴 段 2 の 2 回目: 速さ 3.5 m/s 以下（面へ 4 m/s 未満 = 跳ね返らず前の「滑る」応答 = 型 0 の擦りと同じ）。速い間はスロットル 0（牛歩へ落ちる）・7 m/s 超はブレーキ" + NL
           + "		Out.Throttle = (Me.SpeedMps > 3.5f) ? 0.f : FMath::Min(Out.Throttle, 0.5f);" + NL
           + "		Out.bBrake = Me.SpeedMps > 7.f;" + NL
           + "		Out.bBoost = false;" + NL)
tp.save("XGearCCBotBrain.cpp", s)

s = tp.load("XGearCCGameMode.cpp")
s = tp.rep(s, "const bool bLanded = (Drops >= 1 && HatchFirstHatch == T.Hatch && bClean && Moved >= 1.f && (Rets >= 1 || P->LastFallVerdict.StartsWith(TEXT(\"✅\"))));",
           "const bool bMovedOk = Moved >= 1.f || (P->Move->MoveKind == 1 && P->SpeedMps() >= 1.f);   // 🔴 tune9 段 2（docs/78 §5z-36 の 4）: 型 1 = 跳ね返りで向きが変わる = 速さ 1 m/s 以上も動けている（挟まりと分ける）。型 0 は前の式" + NL
           + T + T + T + "const bool bLanded = (Drops >= 1 && HatchFirstHatch == T.Hatch && bClean && bMovedOk && (Rets >= 1 || P->LastFallVerdict.StartsWith(TEXT(\"✅\"))));")
s = tp.rep(s, "const bool bLipOk = ((T.Code == TEXT(\"out\") || T.Code == TEXT(\"boost\")) && Drops == 0 && Lips >= 1 && bClean && Moved >= 1.f);",
           "const bool bLipOk = ((T.Code == TEXT(\"out\") || T.Code == TEXT(\"boost\")) && Drops == 0 && Lips >= 1 && bClean && bMovedOk);")
tp.save("XGearCCGameMode.cpp", s)

s = tp.load("XGearCCPawn.cpp")
s = tp.rep(s, "*GetName(), SpeedMps(), Moved, Move->WallHits - FallPostWall0, -LandSinkMin, Moved >= 1.0f ? TEXT(\"✅ 動けている\") : TEXT(\"🔴 動けていない（挟まり?）\"));",
           "*GetName(), SpeedMps(), Moved, Move->WallHits - FallPostWall0, -LandSinkMin, (Moved >= 1.0f || (Move->MoveKind == 1 && SpeedMps() >= 1.f)) ? TEXT(\"✅ 動けている\") : TEXT(\"🔴 動けていない（挟まり?）\"));   // 🔴 tune9 段 2: 型 1 = 速さ 1 m/s 以上も（跳ね返りで向きが変わる）")
tp.save("XGearCCPawn.cpp", s)

tp.commit()
