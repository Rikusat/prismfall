# -*- coding: utf-8 -*-
"""HUD4b 段 G2（Ric 2026-12-15・docs/94 §2.19 の判定 = v4・見本 hud4_motion_respawn_countdown_v4_20261215.mp4）: リスポーンの秒読み v4。
  5 秒より上 = 整数だけ。残り 5.00 秒（= 小数が入る瞬間・Td = 0）から:
   - 小数 2 桁が右下に入る（0〜0.25 秒・右から 10 画素滑り込む）・毎コマ変わる / 外に細い白い輪が広がる（半径 121 → 144・0.25 秒）
   - 輪の左右の節の線が外へ 22 画素（0〜0.16 秒・減速）・伸びる間は光る（0.30 秒で消える）・🔴 線は 0 秒まで戻さない（Ric 2026-12-15 04:33）
   - 輪の上を光が 1 周（0〜0.35 秒）/ 輪の下に目盛り 5 本（下の弧 50°〜130°・半径 127〜137）が 0.04 秒ずつずれて出る（0.05 秒から）→ 1 秒ごとに右から 1 本ずつ暗くなる（0.12 秒）
  0.00（出撃）: 0.5 秒止まる → 輪・数・台が 0.9 倍へ縮みながら溶ける（0.3 秒）→ 重ねて真ん中に「出撃・リスポーン」の帯（段 G1 と同じ作り）→ 暗い板が 0.25 秒で消える。
   🔴 出撃の後の 1.05 秒は暗い板が残る（その間も機体は動ける = 出撃点は自陣の守りの中）= Ric が見る所（REPORT）。
  見本の場面（xgear.CCHudMock 3 / 4 + xgear.CCResp4MockRun 1）= 10 秒の秒読み → 0 で出撃の流れ → あけて繰り返す。
  口: xgear.CCResp4V4（1 = 既定 / 0 = 段 C の秒読み = 整数だけ・出撃で 250 ms に消える）・遅く = xgear.CCResp4Slow × xgear.CCH4MotionSlow"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

L = "XGearCCHUDLook.cpp"
s = load(L)
RESP = "void AXGearCCHUD::DrawH4Respawn(AXGearCCPawn* Me, const AXGearCCGameState* G)\n{\n"
s = rep(s, RESP,
        "static int32 GXGearCCResp4V4 = 1;\n"
        "static FAutoConsoleVariableRef CVarXGearCCResp4V4(TEXT(\"xgear.CCResp4V4\"), GXGearCCResp4V4, TEXT(\"CC HUD4b 段 G2（Ric 2026-12-15）: リスポーンの秒読み v4（残り 5 秒から小数 2 桁・外の輪・節の線が外へ・光が 1 周・目盛り 5 本・0 で止まって溶けて出撃の帯）。1 = 既定 / 0 = 段 C の秒読み\"));\n"
        "namespace\n{\n"
        "\tfloat GRespDecT = -1.f;    // 残り 5.00 秒を越えた時刻（実時間・小数が入る瞬間）\n"
        "\tbool bGRespBand = false;   // この出撃で真ん中の帯を出した\n"
        "}\n\n" + RESP)
s = rep(s, "\tif (bDeadNow) { if (RespT0 < 0.f) { RespT0 = NowR; RespLastN = -1; } RespEndT = -1.f; }\n",
        "\tif (bDeadNow) { if (RespT0 < 0.f) { RespT0 = NowR; RespLastN = -1; GRespDecT = -1.f; bGRespBand = false; } RespEndT = -1.f; }\n")
s = rep(s, "\tif (RespT0 < 0.f) { return; }\n"
           "\tconst float Ot = (RespEndT >= 0.f) ? (NowR - RespEndT) / (0.25f * FMath::Max(0.05f, XGearCCCfg::Resp4Slow())) : 0.f;\n"
           "\tif (Ot >= 1.f) { RespT0 = -1.f; RespEndT = -1.f; return; }\n"
           "\tconst float Out = 1.f - Ot * Ot;   // 出撃 = 250 ms で消える（ease-in）\n"
           "\tconst float Slow = FMath::Max(0.05f, XGearCCCfg::Resp4Slow());   // 撮る時に動きを遅く（xgear.CCResp4Slow）\n"
           "\tconst float T = (NowR - RespT0) / Slow;\n",
        "\tif (RespT0 < 0.f) { return; }\n"
        "\tconst bool bV4 = GXGearCCH4Motion != 0 && GXGearCCResp4V4 != 0;   // 🔴 HUD4b 段 G2\n"
        "\tconst float Slow = FMath::Max(0.05f, XGearCCCfg::Resp4Slow()) * (bV4 ? H4Slow() : 1.f);   // 撮る時に動きを遅く（xgear.CCResp4Slow × xgear.CCH4MotionSlow）\n"
        "\tconst float T = (NowR - RespT0) / Slow;\n"
        "\t// 🔴 段 G2: 出撃の後の秒 Tp（遅くを割った秒・−1 = まだ待ち）。見本の場面の流し = 10 秒の秒読み → 0 で出撃の流れ（1.05 秒）→ 1.45 秒あけて繰り返す\n"
        "\tfloat Tp = (RespEndT >= 0.f) ? (NowR - RespEndT) / Slow : -1.f;\n"
        "\tfloat TmMock = -1.f;\n"
        "\tif (bV4 && bMock3 && XGearCCCfg::Resp4MockRun() != 0)\n"
        "\t{\n"
        "\t\tTmMock = FMath::Fmod(T, 12.5f);\n"
        "\t\tif (TmMock < 10.f) { bGRespBand = false; Tp = -1.f; } else { Tp = TmMock - 10.f; }\n"
        "\t\tif (Tp >= 1.05f) { return; }\n"
        "\t}\n"
        "\tfloat Out = 1.f, RingA = 1.f, RingS = 1.f;\n"
        "\tif (bV4)\n"
        "\t{\n"
        "\t\tif (Tp >= 1.05f) { RespT0 = -1.f; RespEndT = -1.f; return; }\n"
        "\t\tif (Tp >= 0.f)\n"
        "\t\t{\n"
        "\t\t\tRingA = 1.f - H4EaseI((Tp - 0.5f) / 0.30f);           // 0.00 で 0.5 秒止まる → 輪・数・台が溶ける（0.3 秒）\n"
        "\t\t\tRingS = 1.f - 0.10f * H4EaseO((Tp - 0.5f) / 0.30f);   // 同じ間に 0.9 倍へ縮む\n"
        "\t\t\tOut = 1.f - H4EaseI((Tp - 0.80f) / 0.25f);             // 暗い板・見出し = 0.25 秒で消える\n"
        "\t\t\tif (Tp >= 0.5f && !bGRespBand) { bGRespBand = true; H4CenterBand(TEXT(\"出撃\"), TEXT(\"・リスポーン\"), true, 1.2f); }   // 重ねて真ん中に出撃の帯\n"
        "\t\t}\n"
        "\t}\n"
        "\telse\n"
        "\t{\n"
        "\t\tconst float Ot = (RespEndT >= 0.f) ? (NowR - RespEndT) / (0.25f * FMath::Max(0.05f, XGearCCCfg::Resp4Slow())) : 0.f;\n"
        "\t\tif (Ot >= 1.f) { RespT0 = -1.f; RespEndT = -1.f; return; }\n"
        "\t\tOut = 1.f - Ot * Ot;   // 出撃 = 250 ms で消える（ease-in）\n"
        "\t}\n")
s = rep(s, "\tconst float Kr0 = EaseOut((T - 0.55f) / 0.22f) * Out, Kr1 = EaseOut((T - 0.61f) / 0.22f) * Out * Kfg, Kr2 = EaseOut((T - 0.67f) / 0.22f) * Out * Kfg;\n"
           "\tconst float Ksub = EaseOut((T - 0.89f) / 0.22f) * Out * Kfg;\n",
        "\tconst float Kr0 = EaseOut((T - 0.55f) / 0.22f) * Out * RingA, Kr1 = EaseOut((T - 0.61f) / 0.22f) * Out * Kfg * RingA, Kr2 = EaseOut((T - 0.67f) / 0.22f) * Out * Kfg * RingA;   // 🔴 段 G2: 輪の組 = 出撃の後に溶ける\n"
        "\tconst float Ksub = EaseOut((T - 0.89f) / 0.22f) * Out * Kfg * RingA;\n")
s = rep(s, "\tif (bMock3) { Tot = 10.f; Rem = XGearCCCfg::Resp4MockRun() != 0 ? 10.f - FMath::Fmod(T, 10.f) : 7.f; }\n",
        "\tif (bMock3) { Tot = 10.f; Rem = (TmMock >= 0.f) ? FMath::Max(0.f, 10.f - TmMock) : (XGearCCCfg::Resp4MockRun() != 0 ? 10.f - FMath::Fmod(T, 10.f) : 7.f); }\n")
s = rep(s, "\tconst bool bKnown = Tot > 0.1f;\n",
        "\tconst bool bKnown = Tot > 0.1f;\n"
        "\t// 🔴 段 G2: 残り 5.00 秒からの秒 Td（−1 = まだ）。短い待ち（5 秒より短い）= 始めから 5 秒の所を逆算する\n"
        "\tfloat Td = -1.f;\n"
        "\tif (bV4 && bKnown)\n"
        "\t{\n"
        "\t\tif (TmMock >= 0.f) { Td = (TmMock >= 5.f) ? TmMock - 5.f : -1.f; }\n"
        "\t\telse\n"
        "\t\t{\n"
        "\t\t\tif (Rem <= 5.f && GRespDecT < 0.f) { GRespDecT = NowR - FMath::Max(0.f, 5.f - Rem) * Slow; UE_LOG(LogTemp, Warning, TEXT(\"[CC-RESP4] v4: 残り 5.00 秒の所（小数が入る）= 残り %.2f 秒で気づいた\"), Rem); }\n"
        "\t\t\tTd = (GRespDecT >= 0.f) ? (NowR - GRespDecT) / Slow : -1.f;\n"
        "\t\t}\n"
        "\t}\n")
s = rep(s, "\tauto Lay = [&](const TCHAR* Id, float X, float Y, float Wd, float Hd, const FLinearColor& C, float S)\n"
           "\t{\n"
           "\t\tconst float Cx = PX(X + Wd * 0.5f), Cy = PY(Y + Hd * 0.5f), Ww = Wd * K * S, Hh = Hd * K * S;\n"
           "\t\tLTex(Cx - Ww * 0.5f, Cy - Hh * 0.5f, Ww, Hh, Id, C);\n"
           "\t};\n",
        "\tauto Lay = [&](const TCHAR* Id, float X, float Y, float Wd, float Hd, const FLinearColor& C, float S)\n"
        "\t{\n"
        "\t\tconst float Cx = PX(X + Wd * 0.5f), Cy = PY(Y + Hd * 0.5f), Ww = Wd * K * S, Hh = Hd * K * S;\n"
        "\t\tLTex(Cx - Ww * 0.5f, Cy - Hh * 0.5f, Ww, Hh, Id, C);\n"
        "\t};\n"
        "\t// 🔴 段 G2: 輪の組 = 輪の中心（960, 640）へ向けて RingS 倍（出撃の後に 0.9 倍へ縮む）・Uv = 絵の切り取り\n"
        "\tauto PXr = [&](float X) { return PX(960.f) + (PX(X) - PX(960.f)) * RingS; };\n"
        "\tauto PYr = [&](float Y) { return PY(640.f) + (PY(Y) - PY(640.f)) * RingS; };\n"
        "\tauto LayUv = [&](const TCHAR* Id, float X, float Y, float Wd, float Hd, const FLinearColor& C, const FVector4f& Uv)\n"
        "\t{\n"
        "\t\tif (!GL || C.A <= 0.005f) { return; }\n"
        "\t\tconst float Cx = PXr(X + Wd * 0.5f), Cy = PYr(Y + Hd * 0.5f), Ww = Wd * K * RingS, Hh = Hd * K * RingS;\n"
        "\t\tFXGearCCHudPlate P; P.Pos = FVector2f(Cx - Ww * 0.5f, Cy - Hh * 0.5f); P.Size = FVector2f(Ww, Hh); P.Style = 2; P.Tex = FName(Id); P.Tint = C; P.Uv = Uv;\n"
        "\t\tGL->Plates.Add(P);\n"
        "\t};\n"
        "\tauto LayR = [&](const TCHAR* Id, float X, float Y, float Wd, float Hd, const FLinearColor& C) { LayUv(Id, X, Y, Wd, Hd, C, FVector4f(0.f, 0.f, 1.f, 1.f)); };\n")
s = rep(s, "\tLay(TEXT(\"H4R_respawn_ring_track\"), 851.f, 531.f, 218.f, 218.f, FLinearColor(1.f, 1.f, 1.f, Kr0), 1.f);\n"
           "\tif (bKnown && Kr0 > 0.01f) { H3Arc(PX(960.f), PY(640.f), 101.f * K, FMath::Clamp(Rem / Tot, 0.f, 1.f), FLinearColor(CM.R, CM.G, CM.B, 0.95f * Kr0), 12.f * K); }\n"
           "\tLay(TEXT(\"H4R_respawn_ring\"), 839.f, 424.f, 242.f, 337.f, FLinearColor(1.f, 1.f, 1.f, Kr0), 1.f);\n"
           "\tLay(TEXT(\"H4R_respawn_lines\"), 538.f, 409.f, 844.f, 234.f, FLinearColor(1.f, 1.f, 1.f, Kr1), 1.f);\n",
        "\tLayR(TEXT(\"H4R_respawn_ring_track\"), 851.f, 531.f, 218.f, 218.f, FLinearColor(1.f, 1.f, 1.f, Kr0));\n"
        "\tif (bKnown && Kr0 > 0.01f) { H3Arc(PX(960.f), PY(640.f), 101.f * K * RingS, FMath::Clamp(Rem / Tot, 0.f, 1.f), FLinearColor(CM.R, CM.G, CM.B, 0.95f * Kr0), 12.f * K * RingS); }\n"
        "\tLayR(TEXT(\"H4R_respawn_ring\"), 839.f, 424.f, 242.f, 337.f, FLinearColor(1.f, 1.f, 1.f, Kr0));\n"
        "\tif (bV4 && Td >= 0.f && Kr0 > 0.01f)\n"
        "\t{\n"
        "\t\t// 🔴 段 G2: 外の細い輪（121 → 144・0.25 秒）・輪の上を光が 1 周（0〜0.35 秒）・目盛り 5 本（下の弧・右から 1 秒ごとに暗く）\n"
        "\t\tconst float Cx = PX(960.f), Cy = PY(640.f), Ko = H4EaseO(Td / 0.25f);\n"
        "\t\tH3Arc(Cx, Cy, (121.f + 23.f * Ko) * K * RingS, 1.f, FLinearColor(0.92f, 0.95f, 1.f, 0.75f * Ko * Kr0), FMath::Max(1.f, 1.4f * K));\n"
        "\t\tif (Td < 0.35f)\n"
        "\t\t{\n"
        "\t\t\tconst float U = Td / 0.35f, Head = -UE_HALF_PI + UE_TWO_PI * (U * U * (3.f - 2.f * U)), Tail = 0.85f, Rr = 121.f * K * RingS;\n"
        "\t\t\tfor (int32 i = 0; i < 14; ++i)\n"
        "\t\t\t{\n"
        "\t\t\t\tconst float A0 = Head - Tail * (1.f - float(i) / 14.f), A1 = Head - Tail * (1.f - float(i + 1) / 14.f), Ak = FMath::Pow(float(i + 1) / 14.f, 1.5f) * (1.f - U * 0.3f);\n"
        "\t\t\t\tLLine(nullptr, Cx + FMath::Cos(A0) * Rr, Cy + FMath::Sin(A0) * Rr, Cx + FMath::Cos(A1) * Rr, Cy + FMath::Sin(A1) * Rr, FLinearColor(1.f, 1.f, 1.f, 0.95f * Ak * Kr0), 3.f * K);\n"
        "\t\t\t}\n"
        "\t\t}\n"
        "\t\tfor (int32 j = 0; j < 5; ++j)\n"
        "\t\t{\n"
        "\t\t\tconst float Ang = FMath::DegreesToRadians(130.f - 20.f * float(j));   // j = 0 左 … 4 右\n"
        "\t\t\tconst float Ka = H4EaseO((Td - 0.05f - 0.04f * float(j)) / 0.08f);\n"
        "\t\t\tconst float Thr = FMath::Max(float(j), 0.001f);                     // 右（j = 4）が残り 4 秒で最初に暗く\n"
        "\t\t\tconst float Dk = FMath::Clamp((Thr - Rem) / 0.12f, 0.f, 1.f);\n"
        "\t\t\tconst float Al = (0.90f - 0.65f * Dk) * Ka * Kr0;\n"
        "\t\t\tconst float R0 = 127.f * K * RingS, R1 = 137.f * K * RingS;\n"
        "\t\t\tif (Al > 0.01f) { LLine(nullptr, Cx + FMath::Cos(Ang) * R0, Cy + FMath::Sin(Ang) * R0, Cx + FMath::Cos(Ang) * R1, Cy + FMath::Sin(Ang) * R1, FLinearColor(0.92f, 0.95f, 1.f, Al), FMath::Max(1.f, 2.f * K)); }\n"
        "\t\t}\n"
        "\t}\n"
        "\tif (bV4)\n"
        "\t{\n"
        "\t\t// 🔴 段 G2: 小数が入る時に左右の節の線が外へ 22 画素（0.16 秒・減速）= 0 秒まで戻さない・伸びる間は光る（0.30 秒で消える）\n"
        "\t\tconst float E = (Td >= 0.f) ? H4EaseO(Td / 0.16f) : 0.f, Sh = 22.f * E;\n"
        "\t\tconst float Gl = (Td >= 0.f && Td < 0.30f) ? 0.85f * (1.f - Td / 0.30f) : 0.f;\n"
        "\t\tfor (int32 Side = 0; Side < 2; ++Side)\n"
        "\t\t{\n"
        "\t\t\tconst float X0 = (Side == 0) ? 538.f - Sh : 960.f + Sh;\n"
        "\t\t\tconst FVector4f Uv = (Side == 0) ? FVector4f(0.f, 0.f, 0.5f, 1.f) : FVector4f(0.5f, 0.f, 1.f, 1.f);\n"
        "\t\t\tLayUv(TEXT(\"H4R_respawn_lines\"), X0, 409.f, 422.f, 234.f, FLinearColor(1.f, 1.f, 1.f, Kr1), Uv);\n"
        "\t\t\tif (Gl > 0.01f) { LayUv(TEXT(\"H4R_respawn_lines\"), X0, 409.f, 422.f, 234.f, FLinearColor(1.f, 1.f, 1.f, Gl * Kr1), Uv); }   // 光 = もう 1 枚重ねる\n"
        "\t\t}\n"
        "\t}\n"
        "\telse { Lay(TEXT(\"H4R_respawn_lines\"), 538.f, 409.f, 844.f, 234.f, FLinearColor(1.f, 1.f, 1.f, Kr1), 1.f); }\n")
s = rep(s, "\t\tH4Img(H4LogoTeamNm(KRole, XGearCCCfg::TeamIsBlue(KTeam, Me->Team)), PX(960.f), PY(477.2f), 98.9f * K, Kr2);\n",
        "\t\tH4Img(H4LogoTeamNm(KRole, XGearCCCfg::TeamIsBlue(KTeam, Me->Team)), PX(960.f), PYr(477.2f), 98.9f * K * RingS, Kr2);\n")
s = rep(s, "\t\tLay(RoleTex[Ri], RoleBox[Ri][0], RoleBox[Ri][1], RoleBox[Ri][2], RoleBox[Ri][3], FLinearColor(0.62f, 0.67f, 0.75f, Kr2), 1.f);\n",
        "\t\tLayR(RoleTex[Ri], RoleBox[Ri][0], RoleBox[Ri][1], RoleBox[Ri][2], RoleBox[Ri][3], FLinearColor(0.62f, 0.67f, 0.75f, Kr2));\n")
s = rep(s, "\t\tH4Text(Canvas, PX(1033.6f), PY(460.2f), KName, FLinearColor(Kn.R, Kn.G, Kn.B, Kr2), 24.f * K, 0);\n",
        "\t\tH4Text(Canvas, PXr(1033.6f), PYr(460.2f), KName, FLinearColor(Kn.R, Kn.G, Kn.B, Kr2), 24.f * K * RingS, 0);\n")
s = rep(s, "\t\tconst int32 N = FMath::Max(0, FMath::CeilToInt(Rem));\n"
           "\t\tif (N != RespLastN) { RespLastN = N; RespNumT = NowR; }\n"
           "\t\tconst float Pop = 1.f + 0.10f * (1.f - EaseOut((NowR - RespNumT) / (0.16f * Slow)));\n"
           "\t\tFBigNum Bn;\n"
           "\t\tH4Text(Canvas, PX(957.f), PY(642.f), FString::Printf(TEXT(\"%d\"), N), FLinearColor(0.871f, 0.905f, 0.955f, Kr0), 120.f * K * Pop, 1);\n",
        "\t\tconst bool bDec = bV4 && Td >= 0.f;   // 🔴 段 G2: 残り 5 秒から小数 2 桁（整数 = 切り捨て・5 秒より上 = 切り上げ）\n"
        "\t\tconst int32 N = bDec ? FMath::Max(0, FMath::FloorToInt(Rem + 1e-4f)) : FMath::Max(0, FMath::CeilToInt(Rem));\n"
        "\t\tif (N != RespLastN) { RespLastN = N; RespNumT = NowR; }\n"
        "\t\tconst float Pop = 1.f + 0.10f * (1.f - EaseOut((NowR - RespNumT) / (0.16f * Slow)));\n"
        "\t\tFBigNum Bn;\n"
        "\t\tconst FLinearColor Nc(0.871f, 0.905f, 0.955f, Kr0);\n"
        "\t\tif (bDec)\n"
        "\t\t{\n"
        "\t\t\tconst int32 Dd = FMath::Clamp(FMath::FloorToInt((Rem - float(N)) * 100.f + 1e-3f), 0, 99);\n"
        "\t\t\tconst FString Si = FString::Printf(TEXT(\"%d\"), N), Sd = FString::Printf(TEXT(\"%02d\"), Dd);\n"
        "\t\t\tconst float Pi = 120.f * K * Pop * RingS, Pd = 50.f * K * RingS, Ke = H4EaseO(Td / 0.25f);   // 小数の入り = 0.25 秒\n"
        "\t\t\tconst float Wi = H3TextW(Canvas, Si, Pi), Wdd = H3TextW(Canvas, Sd, Pd) * Ke, Gp = 4.f * K;\n"
        "\t\t\tconst float X0 = PX(957.f) - (Wi + Gp + Wdd) * 0.5f;\n"
        "\t\t\tH4Text(Canvas, X0, PYr(642.f), Si, Nc, Pi, 0);\n"
        "\t\t\tH4Text(Canvas, X0 + Wi + Gp + (1.f - Ke) * 10.f * K, PYr(642.f) + 24.f * K * RingS, Sd, FLinearColor(Nc.R, Nc.G, Nc.B, Kr0 * Ke), Pd, 0);\n"
        "\t\t}\n"
        "\t\telse { H4Text(Canvas, PX(957.f), PYr(642.f), FString::Printf(TEXT(\"%d\"), N), Nc, 120.f * K * Pop * RingS, 1); }\n")
save(L, s)
H = "XGearCCHUD.h"
commit()
print("OK g2 resp")
