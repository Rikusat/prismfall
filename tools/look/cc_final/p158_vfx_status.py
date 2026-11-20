# -*- coding: utf-8 -*-
"""p158 — 段 6 c: 状態 4 つ（麻痺・減速・封印・破甲）と区画（回復・アンカー・天蓋）の効果 + スキルを使った瞬間の光（docs/92 §6.3）。
   - 効果の表に「中立の色」の系（_N = 材はチームの色を掛けない・粒の色を表から書く）を足す。
   - 実行時: XGearCCVfx::Status / Field。XGearCCCombatView が、機体の状態の欄（全員に見える StatusBits）と、配られた区画の一覧の変わり目から出す。
   🔴 見えだけ・全員に配られている値だけを読む（敵の画面でも同じ = 影分身も本物と同じ）。
   py -3 -X utf8 tools/look/cc_final/p158_vfx_status.py"""
import io
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def load(name):
    p = os.path.join(X, name)
    raw = open(p, "rb").read()
    return p, (b"\r\n" in raw), raw.decode("utf-8").replace("\r\n", "\n")


def rep(s, a, b, name):
    if s.count(a) != 1:
        raise SystemExit("🔴 %s: 錨が %d 個: %s" % (name, s.count(a), a[:90]))
    return s.replace(a, b)


def main():
    jobs = []
    # ---- 組む道具 ----
    p, crlf, s = load("XGearCCVfxBuild.cpp")
    if "bNeutral" in s:
        print("もう当たっている")
        return 0
    s = rep(s, "\tstruct FSysDef { FString Name; TArray<FEm> Ems; };\n",
            "\tstruct FSysDef { FString Name; TArray<FEm> Ems; bool bNeutral = false; FLinearColor Col = FLinearColor::White; };   // bNeutral = チームの色を掛けない（粒の色 Col を書く）\n", "Build.cpp")
    s = rep(s, "\t\treturn T;\n\t}\n\n\tint32 SetIn(",
            "\t\t// ---- 状態 4 つ（docs/92 §2 の色・機体の上に 0.4 秒ごとに出す）----\n"
            "\t\tauto AddN = [&](const TCHAR* Name, const FLinearColor& C, TArray<FEm> Ems) { FSysDef D; D.Name = Name; D.Ems = MoveTemp(Ems); D.bNeutral = true; D.Col = C; T.Add(MoveTemp(D)); };\n"
            "\t\tAddN(TEXT(\"Status_Stun\"),  FLinearColor(1.f, 0.78f, 0.28f), { Flash(150.f, 0.10f), Sparks(6, 0.18f, 0.30f, 300.f, 800.f, 60.f, 6.f, 26.f, 10.f, 50.f, 0.f) });\n"
            "\t\tAddN(TEXT(\"Status_Slow\"),  FLinearColor(0.55f, 0.85f, 1.0f), { Shards(5, 0.50f, 0.80f, 60.f, 160.f, 10.f, 20.f, 130.f, -900.f) });\n"
            "\t\tAddN(TEXT(\"Status_Seal\"),  FLinearColor(0.72f, 0.52f, 1.0f), { Flash(220.f, 0.14f), Shards(6, 0.40f, 0.70f, 150.f, 300.f, 10.f, 18.f, 150.f, 0.f) });\n"
            "\t\tAddN(TEXT(\"Status_Break\"), FLinearColor(1.f, 0.52f, 0.30f), { Shards(7, 0.40f, 0.70f, 250.f, 600.f, 10.f, 22.f, 70.f, -800.f), Sparks(5, 0.15f, 0.30f, 400.f, 900.f, 80.f, 6.f, 22.f, 10.f, 40.f, -500.f) });\n"
            "\t\t// ---- 区画が出た瞬間（半径 14 m の大きさで作る・実行時に半径で拡大）----\n"
            "\t\tAddN(TEXT(\"Field_Heal\"),   FLinearColor(0.35f, 0.95f, 0.55f), { Flash(520.f, 0.25f), Shards(26, 0.80f, 1.40f, 200.f, 500.f, 14.f, 30.f, 1300.f, 320.f) });   // 上へ昇る\n"
            "\t\tAddN(TEXT(\"Field_Anchor\"), FLinearColor(1.f, 0.78f, 0.28f), { Flash(520.f, 0.25f), Shards(26, 0.80f, 1.40f, 100.f, 300.f, 14.f, 30.f, 1500.f, -900.f) });   // 下へ落ちる\n"
            "\t\tAdd(TEXT(\"Field_Canopy\"), { Flash(620.f, 0.25f), Shards(30, 0.60f, 1.00f, 300.f, 700.f, 16.f, 34.f, 850.f, -300.f) });\n"
            "\t\t// ---- スキルを使った瞬間の光（チームの色）----\n"
            "\t\tAdd(TEXT(\"Cast\"), { Flash(280.f, 0.14f), Sparks(10, 0.15f, 0.30f, 500.f, 1300.f, 170.f, 6.f, 26.f, 10.f, 50.f, 0.f) });\n"
            "\t\treturn T;\n\t}\n\n\tint32 SetIn(", "Build.cpp")
    s = rep(s, "\t\t\telse if (T == FNiagaraTypeDefinition::GetVec3Def() && O.Type == 3) { S.SetParameterValue<FVector3f>(FVector3f(O.A, O.B, O.C), V); ++N; }\n",
            "\t\t\telse if (T == FNiagaraTypeDefinition::GetVec3Def() && O.Type == 3) { S.SetParameterValue<FVector3f>(FVector3f(O.A, O.B, O.C), V); ++N; }\n"
            "\t\t\telse if (T == FNiagaraTypeDefinition::GetColorDef() && O.Type == 4) { S.SetParameterValue<FLinearColor>(FLinearColor(O.A, O.B, O.C, O.D), V); ++N; }\n", "Build.cpp")
    s = rep(s, "\t\t\tfor (const FOv& O : E.Ov)\n\t\t\t{\n",
            "\t\t\tTArray<FOv> Ovs = E.Ov;\n"
            "\t\t\tif (D.bNeutral) { FOv Oc; Oc.Key = TEXT(\"InitializeParticle.Color\"); Oc.Type = 4; Oc.A = D.Col.R; Oc.B = D.Col.G; Oc.C = D.Col.B; Oc.D = 1.f; Ovs.Add(Oc); }   // 中立の色 = 粒の色を書く\n"
            "\t\t\tfor (const FOv& O : Ovs)\n\t\t\t{\n", "Build.cpp")
    s = rep(s, "\t\tfor (const TCHAR* Team : { TEXT(\"A\"), TEXT(\"F\") })\n\t\t{\n",
            "\t\tTArray<const TCHAR*> Teams;\n"
            "\t\tif (D.bNeutral) { Teams.Add(TEXT(\"N\")); } else { Teams.Add(TEXT(\"A\")); Teams.Add(TEXT(\"F\")); }\n"
            "\t\tfor (const TCHAR* Team : Teams)\n\t\t{\n", "Build.cpp")
    jobs.append((p, crlf, s))

    # ---- 実行時の層 ----
    p, crlf, s = load("XGearCCVfx.h")
    s = rep(s, "\tvoid Kill(class UWorld* W, const FVector& Pos, int32 VictimTeam, int32 LocalTeam);\n",
            "\tvoid Kill(class UWorld* W, const FVector& Pos, int32 VictimTeam, int32 LocalTeam);\n"
            "\tvoid Status(class UWorld* W, const FVector& Pos, int32 Kind);   // 0 麻痺 / 1 減速 / 2 封印 / 3 破甲（色は docs/92 §2）\n"
            "\tvoid Field(class UWorld* W, const FVector& Pos, int32 Kind, float RadiusM, int32 Team, int32 LocalTeam);   // 1 回復 / 2 アンカー / 3 天蓋\n"
            "\tvoid Cast(class UWorld* W, const FVector& Pos, int32 Team, int32 LocalTeam);\n", "Vfx.h")
    jobs.append((p, crlf, s))
    p, crlf, s = load("XGearCCVfx.cpp")
    s = rep(s, "// ════ 見本の台（xgear.CCVfxStage 1）",
            "void Status(UWorld* W, const FVector& Pos, int32 Kind)\n"
            "{\n"
            "\tif (!On(W)) { return; }\n"
            "\tstatic const TCHAR* K[4] = { TEXT(\"Stun\"), TEXT(\"Slow\"), TEXT(\"Seal\"), TEXT(\"Break\") };\n"
            "\tconst FString P = FString::Printf(TEXT(\"/Game/XGear/VFX/NS_CC_Status_%s_N.NS_CC_Status_%s_N\"), K[FMath::Clamp(Kind, 0, 3)], K[FMath::Clamp(Kind, 0, 3)]);\n"
            "\tSpawn(W, Load(P, TEXT(\"\")), Pos, FRotator(90.f, 0.f, 0.f), 1.f, 3);\n"
            "}\n\n"
            "void Field(UWorld* W, const FVector& Pos, int32 Kind, float RadiusM, int32 Team, int32 LocalTeam)\n"
            "{\n"
            "\tif (!On(W)) { return; }\n"
            "\tconst FString P = Kind == 1 ? FString(TEXT(\"/Game/XGear/VFX/NS_CC_Field_Heal_N.NS_CC_Field_Heal_N\")) : (Kind == 2 ? FString(TEXT(\"/Game/XGear/VFX/NS_CC_Field_Anchor_N.NS_CC_Field_Anchor_N\")) : GameP(TEXT(\"Field_Canopy\"), Team, LocalTeam));\n"
            "\tSpawn(W, Load(P, TEXT(\"\")), Pos + FVector(0.f, 0.f, 80.f), FRotator(90.f, 0.f, 0.f), FMath::Clamp(RadiusM / 14.f, 0.4f, 1.6f), 3);\n"
            "}\n\n"
            "void Cast(UWorld* W, const FVector& Pos, int32 Team, int32 LocalTeam)\n"
            "{\n"
            "\tif (!On(W)) { return; }\n"
            "\tSpawn(W, Load(GameP(TEXT(\"Cast\"), Team, LocalTeam), TEXT(\"\")), Pos, FRotator(90.f, 0.f, 0.f), 1.f, 3);\n"
            "}\n\n"
            "// ════ 見本の台（xgear.CCVfxStage 1）", "Vfx.cpp")
    # 見本の台に状態 4 つと区画 3 つを足す（下の段の外側）
    s = rep(s, "\t\tKill(W, Base + FVector(0.f, 0.f, Sp * 1.9f), 1 - Lt, Lt);\n",
            "\t\tKill(W, Base + FVector(0.f, 0.f, Sp * 1.9f), 1 - Lt, Lt);\n"
            "\t\tif (GStage == 1)\n"
            "\t\t{\n"
            "\t\t\tfor (int32 k = 0; k < 4; ++k) { Status(W, Base + Rt * ((float(k) - 1.5f) * Sp * 1.2f) + FVector(0.f, 0.f, Sp * 1.35f), k); }\n"
            "\t\t\tif (Cycle % 2 == 0) { Cast(W, Base + Rt * (Sp * 3.2f), Lt, Lt); Cast(W, Base - Rt * (Sp * 3.2f), 1 - Lt, Lt); }\n"
            "\t\t}\n", "Vfx.cpp")
    jobs.append((p, crlf, s))

    # ---- 繋ぎ（CombatView）----
    p, crlf, s = load("XGearCCCombatView.h")
    s = rep(s, "\tbool bHadGeom = false;\n",
            "\tbool bHadGeom = false;\n"
            "\t// 🔴 段 6 c: 状態の効果を出した時刻（機体ごと）・もう効果を出した区画（位置と終わりの時刻の鍵）\n"
            "\tTMap<TWeakObjectPtr<AXGearCCPawn>, float> VfxStatusNext;\n"
            "\tTSet<uint32> VfxSeenFields;\n", "CombatView.h")
    jobs.append((p, crlf, s))
    p, crlf, s = load("XGearCCCombatView.cpp")
    s = rep(s, "\tXGearCCVfx::StageTick(GetWorld(), DeltaSeconds);\n",
            "\tXGearCCVfx::StageTick(GetWorld(), DeltaSeconds);\n"
            "\tif (XGearCCVfx::On(GetWorld()))\n"
            "\t{\n"
            "\t\t// 🔴 段 6 c（docs/92 §6.3）: 状態 4 つ = 機体の上に 0.4 秒ごと（全員に見える欄 StatusBits だけを読む = 影分身も本物と同じ）/ 区画 = 出た瞬間に 1 回\n"
            "\t\tUWorld* Wv = GetWorld();\n"
            "\t\tconst float Tn = Wv->GetTimeSeconds();\n"
            "\t\tconst int32 Ltv = XGearCCCfg::LocalTeam(Wv);\n"
            "\t\tfor (TActorIterator<AXGearCCPawn> It(Wv); It; ++It)\n"
            "\t\t{\n"
            "\t\t\tAXGearCCPawn* Pv = *It;\n"
            "\t\t\tif (Pv->bDead || Pv->IsHidden() || Pv->StatusBits == 0 || Pv->MaxHP <= 0.f) { continue; }\n"
            "\t\t\tfloat& Nx = VfxStatusNext.FindOrAdd(Pv);\n"
            "\t\t\tif (Tn < Nx) { continue; }\n"
            "\t\t\tNx = Tn + 0.4f;\n"
            "\t\t\tfor (int32 k = 0; k < 4; ++k) { if (Pv->StatusBits & (1 << k)) { XGearCCVfx::Status(Wv, Pv->GetActorLocation() + FVector(0.f, 0.f, 110.f), k); } }\n"
            "\t\t}\n"
            "\t\tif (const AXGearCCGameState* GSf = AXGearCCGameState::Get(Wv))\n"
            "\t\t{\n"
            "\t\t\tfor (const FXGearCCField& Fd : GSf->Fields)\n"
            "\t\t\t{\n"
            "\t\t\t\tconst uint32 Key = HashCombine(GetTypeHash(FIntVector(FMath::RoundToInt(Fd.Pos.X), FMath::RoundToInt(Fd.Pos.Y), FMath::RoundToInt(Fd.EndTime * 10.f))), uint32(Fd.Kind));\n"
            "\t\t\t\tif (VfxSeenFields.Contains(Key) || GSf->Now() >= Fd.EndTime) { continue; }\n"
            "\t\t\t\tVfxSeenFields.Add(Key);\n"
            "\t\t\t\tif (VfxSeenFields.Num() > 512) { VfxSeenFields.Reset(); VfxSeenFields.Add(Key); }\n"
            "\t\t\t\tXGearCCVfx::Field(Wv, FVector(Fd.Pos), int32(Fd.Kind), Fd.R, int32(Fd.Team), Ltv);\n"
            "\t\t\t}\n"
            "\t\t}\n"
            "\t}\n", "CombatView.cpp")
    jobs.append((p, crlf, s))

    for p, crlf, s in jobs:
        if crlf:
            s = s.replace("\n", "\r\n")
        open(p, "wb").write(s.encode("utf-8"))
        print("ok", os.path.basename(p))
    # ---- 材: 中立の色（_N）----
    q = os.path.join(REPO, "tools", "ue", "22_build_cc_vfx.py")
    t = io.open(q, encoding="utf-8").read()
    a = "    tcol = ex(m, unreal.MaterialExpressionCollectionParameter, -1050, 460)\n    tcol.set_editor_property(\"collection\", mpc)\n    tcol.set_editor_property(\"parameter_name\", \"TeamAlly\" if team == \"A\" else \"TeamFoe\")\n"
    if t.count(a) != 1:
        raise SystemExit("🔴 22: 錨 %d" % t.count(a))
    t = t.replace(a, "    if team == \"N\":\n"
                     "        # 中立の色 = チームの色を掛けない（粒の色がそのまま出る = 状態の色・回復の緑・アンカーの琥珀）\n"
                     "        tcol = ex(m, unreal.MaterialExpressionConstant4Vector, -1050, 460)\n"
                     "        tcol.set_editor_property(\"constant\", unreal.LinearColor(1.0, 1.0, 1.0, 1.0))\n"
                     "    else:\n"
                     "        tcol = ex(m, unreal.MaterialExpressionCollectionParameter, -1050, 460)\n"
                     "        tcol.set_editor_property(\"collection\", mpc)\n"
                     "        tcol.set_editor_property(\"parameter_name\", \"TeamAlly\" if team == \"A\" else \"TeamFoe\")\n")
    b = "for shape in (\"Streak\", \"Flare\", \"Shard\", \"Line\") for team in (\"A\", \"F\")]"
    if t.count(b) != 1:
        raise SystemExit("🔴 22: 錨 b %d" % t.count(b))
    t = t.replace(b, "for shape in (\"Streak\", \"Flare\", \"Shard\", \"Line\") for team in (\"A\", \"F\", \"N\")]")
    t = t.replace('VER = "v4"', 'VER = "v5"')
    io.open(q, "w", encoding="utf-8", newline="\n").write(t)
    print("ok 22_build_cc_vfx.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
