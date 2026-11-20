# -*- coding: utf-8 -*-
"""p138 — 段 5: 弾の巻き戻し（docs/86 §5 の逃げ道 =「手元で当たり・サーバーで外れ」が往復 100 ms で 5% を越える武器だけに入れる・上限 200 ms）。
   名指し（動く的の T3・1 本目）: アサルトのパルス砲で 手元 208・サーバー 133 = 食い違い 36%（止まっている的では線の内だった = 段 3）。
   理由 = 人の画面の他機は「帰りの遅れ + 100 ms の補間」だけ前の姿・その人の入力がサーバーで使われるのは「行きの遅れ + 溜め」だけ後 = 的は合わせて約 230 ms 先に居る。
   作り: サーバーが全機の船体の姿を 0.35 秒ぶん控える。離れた人（クライアント）の弾は、その人の遅れの分だけ前の姿の箱で当たりを見る（世界の物・ドローン・壁は今の姿）。
         bot と親の機械の人の弾は今までどおり（遅れが無い = 無人の試合の結果は変わらない）。
   xgear.CCRewind: -1 = 武器の表（既定）/ 0 = 切（陰性対照 = 入れる前）/ 1 = 全部の武器。
   py -3 -X utf8 tools/look/cc_final/p138_rewind.py"""
import io
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def patch(name, reps):
    p = os.path.join(X, name)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in reps:
        if s.count(a) != 1:
            raise SystemExit("🔴 %s: 錨が %d 個: %s" % (name, s.count(a), a[:70]))
        s = s.replace(a, b)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", name)


def main():
    if "RewindMaxSec" in io.open(os.path.join(X, "XGearCCTuning.h"), encoding="utf-8").read():
        print("もう当たっている")
        return 0
    patch("XGearCCTuning.h", [
        ("\t// 🔴 完成フェーズ 段 5（docs/89 §10.1）: bot。数は全部ここ（Ric が遊んでから直す）\n",
         "\t// 🔴 段 5（docs/86 §5）: 弾の巻き戻し。離れた人の弾は、その人の遅れ（往復 + 補間 100 ms + 入力の溜め）だけ前の姿で当たりを見る。上限 200 ms\n"
         "\tconstexpr float RewindInterpSec = 0.10f, RewindBufSec = 0.03f, RewindMaxSec = 0.20f, RewindKeepSec = 0.35f;\n"
         "\tinline const bool RewindWeapon[] = { true, true, true, true, true };   // 武器ごと（A パルス砲・D 重砲・S ニードル・O 誘導ダート・J アーク散弾）= 動く的の T3 の数で決める\n"
         "\t// 🔴 完成フェーズ 段 5（docs/89 §10.1）: bot。数は全部ここ（Ric が遊んでから直す）\n"),
    ])
    patch("XGearCCPawn.h", [
        ("\tfloat LastFireT = -1000.f;        // サーバーだけ（配らない）: 最後に弾を出した時刻 = 見える出来事（bot の目が読む・段 5）\n",
         "\tfloat LastFireT = -1000.f;        // サーバーだけ（配らない）: 最後に弾を出した時刻 = 見える出来事（bot の目が読む・段 5）\n"
         "\t// 🔴 段 5（docs/86 §5）: 巻き戻しの控え（サーバーだけ・配らない）= 船体の姿を 0.35 秒ぶん\n"
         "\tstruct FCCRew { float T = 0.f; FVector P = FVector::ZeroVector; FQuat Q = FQuat::Identity; };\n"
         "\tTArray<FCCRew> Rew;\n"
         "\tbool RewAt(float T, FVector& OutP, FQuat& OutQ) const\n"
         "\t{\n"
         "\t\tconst int32 N = Rew.Num();\n"
         "\t\tif (N == 0) { return false; }\n"
         "\t\tif (T <= Rew[0].T) { OutP = Rew[0].P; OutQ = Rew[0].Q; return true; }\n"
         "\t\tfor (int32 i = 1; i < N; ++i)\n"
         "\t\t{\n"
         "\t\t\tif (T <= Rew[i].T)\n"
         "\t\t\t{\n"
         "\t\t\t\tconst float A = (T - Rew[i - 1].T) / FMath::Max(Rew[i].T - Rew[i - 1].T, 1e-4f);\n"
         "\t\t\t\tOutP = FMath::Lerp(Rew[i - 1].P, Rew[i].P, A);\n"
         "\t\t\t\tOutQ = FQuat::Slerp(Rew[i - 1].Q, Rew[i].Q, A);\n"
         "\t\t\t\treturn true;\n"
         "\t\t\t}\n"
         "\t\t}\n"
         "\t\tOutP = Rew[N - 1].P; OutQ = Rew[N - 1].Q;\n"
         "\t\treturn true;\n"
         "\t}\n"),
    ])
    patch("XGearCCRules.h", [
        ("\tFString EndWhy;                              // 試合の終わり方（時間切れ・勝利の点・延長…）= 記録の行\n",
         "\tFString EndWhy;                              // 試合の終わり方（時間切れ・勝利の点・延長…）= 記録の行\n"
         "\tfloat RewindSecOf(const AXGearCCPawn* Owner, int32 Weapon) const;   // 🔴 段 5（docs/86 §5）: その持ち主の弾を何秒 巻き戻して見るか（bot・親の機械の人 = 0）\n"
         "\tint64 RewShots = 0, RewHits = 0;             // 証人: 巻き戻して見た弾の刻み・巻き戻した姿に当たった弾\n"
         "\tfloat RewLastSec = 0.f, RewLastPingMs = 0.f, RewLogT = 0.f;\n"),
    ])
    patch("XGearCCCombat.cpp", [
        ("void UXGearCCRules::TickCombat(float Dt)\n{\n\tUWorld* W = GetWorld();\n\tif (!W) { return; }\n",
         "// 🔴 段 5（docs/86 §5 の逃げ道）: 弾の巻き戻し\n"
         "static int32 GXGearCCRewind = -1;\n"
         "static FAutoConsoleVariableRef CVarXGearCCRewind(TEXT(\"xgear.CCRewind\"), GXGearCCRewind,\n"
         "\tTEXT(\"CC 弾の巻き戻し（完成フェーズ 段 5・docs/86 §5）: -1 = 武器の表（既定）/ 0 = 切（陰性対照 = 入れる前）/ 1 = 全部の武器。離れた人の弾だけ（bot と親の機械の人は遅れが無い = 0）\"));\n"
         "\n"
         "float UXGearCCRules::RewindSecOf(const AXGearCCPawn* Owner, int32 Weapon) const\n"
         "{\n"
         "\tif (!Owner || GXGearCCRewind == 0 || !Owner->IsPlayerControlled() || Owner->IsLocallyControlled()) { return 0.f; }\n"
         "\tif (GXGearCCRewind < 0 && !RewindWeapon[FMath::Clamp(Weapon, 0, RoleCount() - 1)]) { return 0.f; }\n"
         "\tconst APlayerState* PS = Owner->GetPlayerState();\n"
         "\tconst float PingS = PS ? PS->GetPingInMilliseconds() / 1000.f : 0.f;\n"
         "\treturn FMath::Clamp(PingS + RewindInterpSec + RewindBufSec, 0.f, RewindMaxSec);\n"
         "}\n"
         "\n"
         "namespace\n"
         "{\n"
         "\t// 線分（箱の座標）と箱（±E）の交わり。OutT = 入る所（0〜1）\n"
         "\tbool SegBox(const FVector& A, const FVector& B, const FVector& E, float& OutT)\n"
         "\t{\n"
         "\t\tfloat T0 = 0.f, T1 = 1.f;\n"
         "\t\tconst FVector D = B - A;\n"
         "\t\tfor (int32 k = 0; k < 3; ++k)\n"
         "\t\t{\n"
         "\t\t\tconst float a = float(A[k]), d = float(D[k]), e = float(E[k]);\n"
         "\t\t\tif (FMath::Abs(d) < 1e-6f) { if (a < -e || a > e) { return false; } continue; }\n"
         "\t\t\tfloat t0 = (-e - a) / d, t1 = (e - a) / d;\n"
         "\t\t\tif (t0 > t1) { Swap(t0, t1); }\n"
         "\t\t\tT0 = FMath::Max(T0, t0); T1 = FMath::Min(T1, t1);\n"
         "\t\t\tif (T0 > T1) { return false; }\n"
         "\t\t}\n"
         "\t\tOutT = T0;\n"
         "\t\treturn true;\n"
         "\t}\n"
         "}\n"
         "\n"
         "void UXGearCCRules::TickCombat(float Dt)\n{\n\tUWorld* W = GetWorld();\n\tif (!W) { return; }\n"),
        ("\t// ---- 飛ばす ----\n",
         "\t// ---- 巻き戻しの控え: 全機の船体の姿（今）を足し、古い物を落とす ----\n"
         "\tconst float NowT = Now();\n"
         "\tfor (int32 t = 0; t < 2; ++t)\n"
         "\t{\n"
         "\t\tfor (AActor* Aa : TeamActors[t])\n"
         "\t\t{\n"
         "\t\t\tAXGearCCPawn* Pp = Cast<AXGearCCPawn>(Aa);\n"
         "\t\t\tif (!Pp || !Pp->Hull) { continue; }\n"
         "\t\t\tAXGearCCPawn::FCCRew Sn;\n"
         "\t\t\tSn.T = NowT; Sn.P = Pp->Hull->GetComponentLocation(); Sn.Q = Pp->Hull->GetComponentQuat();\n"
         "\t\t\tPp->Rew.Add(Sn);\n"
         "\t\t\tint32 Cut = 0;\n"
         "\t\t\twhile (Cut < Pp->Rew.Num() - 1 && NowT - Pp->Rew[Cut].T > RewindKeepSec) { ++Cut; }\n"
         "\t\t\tif (Cut > 0) { Pp->Rew.RemoveAt(0, Cut, EAllowShrinking::No); }\n"
         "\t\t}\n"
         "\t}\n"
         "\t// ---- 飛ばす ----\n"),
        ("\t\tif (FFTestMode() == 0) { Q.AddIgnoredActors(TeamActors[FMath::Clamp(Pr.Team, 0, 1)]); }   // 味方（と自分）は通り抜ける\n",
         "\t\tif (FFTestMode() == 0) { Q.AddIgnoredActors(TeamActors[FMath::Clamp(Pr.Team, 0, 1)]); }   // 味方（と自分）は通り抜ける\n"
         "\t\t// 🔴 段 5: 離れた人の弾 = 敵の機体は巻き戻した姿の箱で見る（世界の線からは外す）\n"
         "\t\tconst float RewSec = RewindSecOf(Pr.Owner.Get(), Pr.Weapon);\n"
         "\t\tif (RewSec > 0.f) { Q.AddIgnoredActors(TeamActors[1 - FMath::Clamp(Pr.Team, 0, 1)]); }\n"),
        ("\t\tif (W->LineTraceSingleByObjectType(Hit, A, B2, Obj, Q))\n\t\t{\n\t\t\tAXGearCCPawn* T = Cast<AXGearCCPawn>(Hit.GetActor());\n",
         "\t\tbool bHitAny = W->LineTraceSingleByObjectType(Hit, A, B2, Obj, Q);\n"
         "\t\tAXGearCCPawn* RewT = nullptr;\n"
         "\t\tif (RewSec > 0.f)\n"
         "\t\t{\n"
         "\t\t\t++RewShots;\n"
         "\t\t\tfloat BestT = bHitAny ? FMath::Clamp(Hit.Time, 0.f, 1.f) : 1.f;\n"
         "\t\t\tfor (AActor* Ea : TeamActors[1 - FMath::Clamp(Pr.Team, 0, 1)])\n"
         "\t\t\t{\n"
         "\t\t\t\tAXGearCCPawn* Et = Cast<AXGearCCPawn>(Ea);\n"
         "\t\t\t\tif (!Et || Et->bDead || !Et->Hull) { continue; }\n"
         "\t\t\t\tFVector Pp; FQuat Qq;\n"
         "\t\t\t\tif (!Et->RewAt(NowT - RewSec, Pp, Qq)) { continue; }\n"
         "\t\t\t\tfloat Tt = 0.f;\n"
         "\t\t\t\tif (SegBox(Qq.UnrotateVector(A - Pp), Qq.UnrotateVector(B2 - Pp), Et->Hull->GetScaledBoxExtent(), Tt) && Tt <= BestT) { BestT = Tt; RewT = Et; }\n"
         "\t\t\t}\n"
         "\t\t\tif (RewT)\n"
         "\t\t\t{\n"
         "\t\t\t\tHit = FHitResult();\n"
         "\t\t\t\tHit.ImpactPoint = A + (B2 - A) * BestT;\n"
         "\t\t\t\tHit.Time = BestT;\n"
         "\t\t\t\tbHitAny = true;\n"
         "\t\t\t\t++RewHits;\n"
         "\t\t\t}\n"
         "\t\t\tRewLastSec = RewSec;\n"
         "\t\t\tif (const APlayerState* PSr = Pr.Owner.IsValid() ? Pr.Owner->GetPlayerState() : nullptr) { RewLastPingMs = PSr->GetPingInMilliseconds(); }\n"
         "\t\t}\n"
         "\t\tif (bHitAny)\n\t\t{\n\t\t\tAXGearCCPawn* T = RewT ? RewT : Cast<AXGearCCPawn>(Hit.GetActor());\n"),
        ("\t\tif (bGone) { Projs.RemoveAtSwap(i); }\n\t}\n}\n",
         "\t\tif (bGone) { Projs.RemoveAtSwap(i); }\n\t}\n"
         "\tRewLogT += Dt;\n"
         "\tif (RewLogT >= 10.f)\n"
         "\t{\n"
         "\t\tRewLogT = 0.f;\n"
         "\t\tif (RewShots > 0) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-REW] t=%.2f 弾の巻き戻し: 見た弾の刻み %lld・巻き戻した姿に当たった %lld ｜ 最後の持ち主: 測った遅れ（エンジンの ping）%.0f ms → 巻き戻し %.0f ms（= ping + 補間 %.0f + 溜め %.0f・上限 %.0f）｜ xgear.CCRewind %d\"),\n"
         "\t\t                         MatchT(), RewShots, RewHits, RewLastPingMs, RewLastSec * 1000.f, RewindInterpSec * 1000.f, RewindBufSec * 1000.f, RewindMaxSec * 1000.f, GXGearCCRewind); }\n"
         "\t}\n"
         "}\n"),
    ])
    return 0


if __name__ == "__main__":
    sys.exit(main())
