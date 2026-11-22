# -*- coding: utf-8 -*-
"""p205 — docs/93 P1（VFX）2 ラウンド目 = 1 ラウンド目の批評（tools/look/beta/vfx/crit/r1_summary.md）の共通の指摘を直す。
   1. 色の無い白い板の弾: 帯の出ている弾は四角を描かない / 誘導ダートも筋を出す（曲がるので 0.07 秒ごとに今の向きで出し直す）
   2. 欠片が切り紙: メッシュを 12 面の不ぞろいな結晶へ・材は面ごとの明暗を強く（暗い面 0.7 〜 明るい面 7.7 + 白い照り返し）・残骸を大きく長く・撃破に消え際の光
      機体が割れる瞬間 = 倒れた姿の写しを 0.2 秒・22% ふくらむ
   3. 当たり・砲口の閃光が的を隠す: 光条を半分・芯を弱く・火花を増やす + 当たった機体が 0.07 秒 白く光る（見通しの門の内側・機体ごとに 0.12 秒に 1 回）
   4. 撃破の筋が棒: 先細りの形・長短をつける・本数を減らす・散る角を狭める
   5. 味方の青が白い結晶の前で薄い / 赤い弾が太い: 帯の明るさを下げて濃く（6.5〜7 → 4）・芯を細く弱く・弾を細く短く
   7. リグ: 機体の砲口（MuzzleWorld）から撃つ = 自機はパルス砲と重砲・味方はニードルと誘導ダートとアーク散弾・相手は 5 種
   py -3 -X utf8 tools/look/cc_final/p205_vfx_p1_round2.py"""
import io
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def rep(s, a, b, name, n=1):
    if s.count(a) != n:
        raise SystemExit("anchor %d（期待 %d）in %s: %s" % (s.count(a), n, name, a[:90]))
    return s.replace(a, b)


def edit(path, pairs):
    raw = open(path, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in pairs:
        s = rep(s, a, b, os.path.basename(path))
    return path, crlf, s


def main():
    jobs = []
    # ── 組む道具: 表と欠片のメッシュ
    jobs.append(edit(os.path.join(X, "XGearCCVfxBuild.cpp"), [
        ("\t\tAdd(TEXT(\"Kill2\"),      { FlashT(1000.f, 0.18f), SparksT(26, 0.32f, 0.75f, 1400.f, 3800.f, 170.f, 26.f, 60.f, 52.f, 120.f, -500.f),\n"
         "\t\t                          MeshShards(26, 1.1f, 2.0f, 500.f, 1500.f, 75.f, 0.40f, 1.00f, -980.f, 0.6f),\n"
         "\t\t                          MeshShards(14, 1.6f, 2.8f, 60.f, 260.f, 70.f, 0.14f, 0.30f, -140.f, 1.4f),   // ゆっくり漂う小さい欠片（余韻）\n"
         "\t\t                          SparksT(8, 0.50f, 0.95f, 1600.f, 4200.f, 6.f, 30.f, 120.f, 56.f, 260.f, 0.f) });\n",
         "\t\tAdd(TEXT(\"Kill2\"),      { FlashT(700.f, 0.16f), SparksT(18, 0.28f, 0.70f, 1200.f, 3400.f, 140.f, 14.f, 24.f, 44.f, 110.f, -600.f),   // 筋 = 長短をつける・散る角を狭める（r1 = 同じ太さの棒が画面の 1/3）\n"
         "\t\t                          MeshShards(22, 1.1f, 2.0f, 500.f, 1500.f, 75.f, 0.45f, 1.10f, -980.f, 0.6f),\n"
         "\t\t                          MeshShards(12, 1.6f, 2.8f, 60.f, 260.f, 70.f, 0.16f, 0.34f, -140.f, 1.4f),   // ゆっくり漂う小さい欠片（余韻）\n"
         "\t\t                          SparksT(6, 0.50f, 0.95f, 1600.f, 4200.f, 6.f, 26.f, 100.f, 48.f, 220.f, 0.f),\n"
         "\t\t                          FlashT(520.f, 1.30f) });   // 消え際の光（倒れた場所に 1.3 秒 残って薄れる）\n"),
        ("\t\tAdd(TEXT(\"Tracer_Pulse\"),  { TracerSprite(17000.f, 1.04f, 36.f, 620.f) });    // 短く明るい・間が詰まる\n"
         "\t\tAdd(TEXT(\"Tracer_Heavy\"),  { TracerSprite(11000.f, 1.31f, 70.f, 900.f) });    // 太い 1 発\n"
         "\t\tAdd(TEXT(\"Tracer_Needle\"), { TracerSprite(19000.f, 0.84f, 20.f, 1500.f) });   // 髪の毛ほどの長い線\n"
         "\t\tAdd(TEXT(\"Tracer_Arc\"),    { TracerSprite(22000.f, 0.33f, 26.f, 380.f) });    // 短い火花の筋（6 粒）\n",
         "\t\tAdd(TEXT(\"Tracer_Pulse\"),  { TracerSprite(17000.f, 1.04f, 28.f, 480.f) });    // 短く明るい・間が詰まる（r1 = 太く長く味方を隠した → 細く短く）\n"
         "\t\tAdd(TEXT(\"Tracer_Heavy\"),  { TracerSprite(11000.f, 1.31f, 50.f, 700.f) });    // 太い 1 発\n"
         "\t\tAdd(TEXT(\"Tracer_Needle\"), { TracerSprite(19000.f, 0.84f, 16.f, 1300.f) });   // 髪の毛ほどの長い線\n"
         "\t\tAdd(TEXT(\"Tracer_Dart\"),   { TracerSprite(9000.f, 0.14f, 26.f, 420.f) });     // 誘導ダート = 曲がる → 0.07 秒ごとに今の向きで出し直す（寿命は短い）\n"
         "\t\tAdd(TEXT(\"Tracer_Arc\"),    { TracerSprite(22000.f, 0.33f, 20.f, 320.f) });    // 短い火花の筋（6 粒）\n"),
        ("\t\tAdd(TEXT(\"Hit2_Pulse\"),  { FlashT(220.f, 0.10f), SparksT(8, 0.18f, 0.36f, 700.f, 1900.f, 60.f, 12.f, 36.f, 22.f, 80.f, -700.f), MeshShards(3, 0.50f, 0.90f, 250.f, 600.f, 60.f, 0.06f, 0.12f, -980.f, 0.6f) });\n"
         "\t\tAdd(TEXT(\"Hit2_Heavy\"),  { FlashT(700.f, 0.16f), SparksT(24, 0.28f, 0.60f, 1000.f, 3200.f, 85.f, 20.f, 60.f, 36.f, 150.f, -600.f), MeshShards(14, 0.70f, 1.30f, 500.f, 1400.f, 70.f, 0.10f, 0.26f, -980.f, 0.6f) });\n"
         "\t\tAdd(TEXT(\"Hit2_Needle\"), { FlashT(140.f, 0.08f), SparksT(3, 0.12f, 0.20f, 1100.f, 2200.f, 18.f, 8.f, 70.f, 12.f, 120.f, 0.f) });\n"
         "\t\tAdd(TEXT(\"Hit2_Dart\"),   { FlashT(200.f, 0.10f), SparksT(5, 0.14f, 0.28f, 600.f, 1500.f, 70.f, 12.f, 30.f, 20.f, 60.f, -500.f), MeshShards(5, 0.50f, 0.90f, 300.f, 800.f, 60.f, 0.06f, 0.14f, -980.f, 0.6f) });\n"
         "\t\tAdd(TEXT(\"Hit2_Arc\"),    { FlashT(160.f, 0.08f), SparksT(8, 0.14f, 0.28f, 1000.f, 2600.f, 75.f, 12.f, 30.f, 20.f, 66.f, -800.f) });\n",
         "\t\t//   r1 = 閃光が相手の機体を丸ごと隠した → 光条を半分・火花と欠片で「当たった点」を見せる\n"
         "\t\tAdd(TEXT(\"Hit2_Pulse\"),  { FlashT(100.f, 0.08f), SparksT(9, 0.18f, 0.36f, 700.f, 1900.f, 70.f, 8.f, 14.f, 16.f, 44.f, -700.f), MeshShards(4, 0.50f, 0.90f, 250.f, 600.f, 60.f, 0.07f, 0.14f, -980.f, 0.6f) });\n"
         "\t\tAdd(TEXT(\"Hit2_Heavy\"),  { FlashT(340.f, 0.14f), SparksT(22, 0.28f, 0.60f, 1000.f, 3200.f, 85.f, 12.f, 20.f, 30.f, 90.f, -600.f), MeshShards(14, 0.70f, 1.30f, 500.f, 1400.f, 70.f, 0.12f, 0.30f, -980.f, 0.6f) });\n"
         "\t\tAdd(TEXT(\"Hit2_Needle\"), { FlashT(70.f, 0.07f), SparksT(4, 0.12f, 0.20f, 1100.f, 2200.f, 24.f, 6.f, 30.f, 10.f, 70.f, 0.f), MeshShards(2, 0.40f, 0.70f, 250.f, 600.f, 50.f, 0.05f, 0.10f, -980.f, 0.6f) });\n"
         "\t\tAdd(TEXT(\"Hit2_Dart\"),   { FlashT(100.f, 0.09f), SparksT(6, 0.14f, 0.28f, 600.f, 1500.f, 70.f, 8.f, 14.f, 16.f, 40.f, -500.f), MeshShards(5, 0.50f, 0.90f, 300.f, 800.f, 60.f, 0.07f, 0.16f, -980.f, 0.6f) });\n"
         "\t\tAdd(TEXT(\"Hit2_Arc\"),    { FlashT(80.f, 0.07f), SparksT(8, 0.14f, 0.28f, 1000.f, 2600.f, 75.f, 8.f, 14.f, 14.f, 40.f, -800.f), MeshShards(2, 0.40f, 0.70f, 250.f, 600.f, 60.f, 0.05f, 0.10f, -980.f, 0.6f) });\n"),
        # 欠片のメッシュ = 12 面（六角の両錐・不ぞろい）
        ("\tconst FVector3f P[6] = { FVector3f(0.f, 0.f, 50.f), FVector3f(0.f, 0.f, -50.f), FVector3f(17.f, 3.f, 8.f), FVector3f(-4.f, 11.f, -6.f), FVector3f(-17.f, -2.f, 4.f), FVector3f(3.f, -11.f, -10.f) };\n",
         "\t// r1 = 「切り紙の菱形」→ 六角の両錐（12 面・帯の高さと半径を不ぞろいに）= どの向きから見ても面が 3 つ以上見える\n"
         "\tconst FVector3f P[8] = { FVector3f(2.f, -1.f, 50.f), FVector3f(-3.f, 2.f, -50.f), FVector3f(18.f, 2.f, 12.f), FVector3f(8.f, 15.f, -4.f), FVector3f(-9.f, 13.f, 9.f),\n"
         "\t                         FVector3f(-17.f, -3.f, -8.f), FVector3f(-7.f, -14.f, 6.f), FVector3f(10.f, -12.f, -10.f) };\n"),
        ("\tfor (int32 k = 0; k < 4; ++k) { const int32 a = 2 + k, b = 2 + (k + 1) % 4; Tri(0, a, b); Tri(1, b, a); }\n",
         "\tfor (int32 k = 0; k < 6; ++k) { const int32 a = 2 + k, b = 2 + (k + 1) % 6; Tri(0, a, b); Tri(1, b, a); }\n"),
        ("\treturn bOk && NTri == 8;\n", "\treturn bOk && NTri == 12;\n"),
    ]))
    # ── 実行時: 効果の層
    jobs.append(edit(os.path.join(X, "XGearCCVfx.cpp"), [
        ("\tif (Weapon == 3) { return nullptr; }   // 誘導ダート = 曲がる（粒は真っすぐ飛ぶ = 道がずれる）= この版では帯を出さない\n", ""),
        ("\t                                TEXT(\"Tracer_Pulse\"), TEXT(\"Tracer_Heavy\"), TEXT(\"Tracer_Needle\"), TEXT(\"Tracer_Arc\"),\n",
         "\t                                TEXT(\"Tracer_Pulse\"), TEXT(\"Tracer_Heavy\"), TEXT(\"Tracer_Needle\"), TEXT(\"Tracer_Dart\"), TEXT(\"Tracer_Arc\"),\n"),
    ]))
    # ── 実行時: 見せ弾の器
    jobs.append(edit(os.path.join(X, "XGearCCCombatView.h"), [
        ("\t                 TWeakObjectPtr<UNiagaraComponent> Fx; };   // Fx = docs/93 P1 ②: 弾の帯（Niagara・この器が動かして返す）",
         "\t                 TWeakObjectPtr<UNiagaraComponent> Fx; float FxAge = 0.f; };   // Fx = docs/93 P1 ②: 弾の筋（Niagara）・FxAge = 誘導の弾が筋を出し直すまで"),
        ("\tstruct FGhost { int32 Comp = -1; float T = 0.f; FVector Scale0 = FVector::OneVector; };\n",
         "\tstruct FGhost { int32 Comp = -1; float T = 0.f; FVector Scale0 = FVector::OneVector; float Life = 0.2f, Grow = 0.22f; };\n"
         "\tTMap<TWeakObjectPtr<AXGearCCPawn>, float> HitFlashNext;   // 当たった機体の白い光 = 機体ごとに 0.12 秒に 1 回\n"
         "\tvoid AddHitFlash(const AXGearCCPawn* Victim);            // docs/93 P1 ②: 当たった機体が 0.07 秒 白く光る（見通しの門の内側）\n"),
        ("\tUPROPERTY() TObjectPtr<UMaterialInterface> GhostMatF;\n", "\tUPROPERTY() TObjectPtr<UMaterialInterface> GhostMatF;\n\tUPROPERTY() TObjectPtr<UMaterialInterface> WhiteMat;\n"),
    ]))
    jobs.append(edit(os.path.join(X, "XGearCCCombatView.cpp"), [
        # 誘導の弾 = 筋を出し直す
        ("\t\tconst float Step = Wp.SpeedMps * 100.f * DeltaSeconds;\n",
         "\t\tif (Wp.HomingDegPerSec > 0.f && T.Fx.IsValid())\n"
         "\t\t{\n"
         "\t\t\t// docs/93 P1 ②（p205）: 誘導の弾は曲がる = 筋（真っすぐ飛ぶ粒）を 0.07 秒ごとに今の位置・今の向きで出し直す\n"
         "\t\t\tT.FxAge += DeltaSeconds;\n"
         "\t\t\tif (T.FxAge >= 0.07f) { XGearCCVfx::TracerEnd(W, T.Fx.Get()); T.Fx = XGearCCVfx::TracerBegin(W, T.Pos, T.Dir, T.Team, XGearCCCfg::LocalTeam(W), T.Weapon); T.FxAge = 0.f; }\n"
         "\t\t}\n"
         "\t\tconst float Step = Wp.SpeedMps * 100.f * DeltaSeconds;\n"),
        # 当たった機体の白い光
        ("\t\t\tif (T.bLocalOwn && P && !P->bDead) { ++LocalHits; }   // 手元では当たって見えた（ダメージは付けない）\n",
         "\t\t\tif (T.bLocalOwn && P && !P->bDead) { ++LocalHits; }   // 手元では当たって見えた（ダメージは付けない）\n"
         "\t\t\tif (P && !P->bDead && (XGearCCCfg::FxP1() & 2) != 0 && XGearCCVfx::On(W)) { AddHitFlash(P); }   // docs/93 P1 ②: 当たった機体が一瞬 白く光る\n"),
        # 帯の出ている弾は四角を描かない
        ("\t\tif (T.Fx.IsValid()) { Len = FMath::Min(Len, 110.f); }   // docs/93 P1 ②: 帯が出ている弾 = 四角は短い頭だけ\n",
         "\t\tif (T.Fx.IsValid()) { continue; }   // docs/93 P1 ②（p205）: 筋（Niagara）が出ている弾 = 四角を描かない（r1 = 色の無い白い板が残って見えた）\n"),
        ("\t\tGhostMatF = LoadObject<UMaterialInterface>(nullptr, TEXT(\"/Game/XGear/VFX/M_CC_Vfx_Ghost_F.M_CC_Vfx_Ghost_F\"), nullptr, LOAD_NoWarn | LOAD_Quiet);\n",
         "\t\tGhostMatF = LoadObject<UMaterialInterface>(nullptr, TEXT(\"/Game/XGear/VFX/M_CC_Vfx_Ghost_F.M_CC_Vfx_Ghost_F\"), nullptr, LOAD_NoWarn | LOAD_Quiet);\n"
         "\t\tWhiteMat = LoadObject<UMaterialInterface>(nullptr, TEXT(\"/Game/XGear/VFX/M_CC_VfxWhite.M_CC_VfxWhite\"), nullptr, LOAD_NoWarn | LOAD_Quiet);\n"),
        ("\t\tif (UStaticMeshComponent* G = TakeComp(GhostPool, Gi, 6))\n", "\t\tif (UStaticMeshComponent* G = TakeComp(GhostPool, Gi, 12))\n"),
        ("\t\tif (!C || G.T >= 0.14f) { if (C) { C->SetVisibility(false); } Ghosts.RemoveAtSwap(i); continue; }\n"
         "\t\tC->SetWorldScale3D(G.Scale0 * (1.f + 0.14f * (G.T / 0.14f)));   // 0.14 秒で 14% ふくらむ\n",
         "\t\tif (!C || G.T >= G.Life) { if (C) { C->SetVisibility(false); } Ghosts.RemoveAtSwap(i); continue; }\n"
         "\t\tC->SetWorldScale3D(G.Scale0 * (1.f + G.Grow * (G.T / G.Life)));   // 撃破 = 0.2 秒で 22% ふくらむ / 当たり = 0.07 秒で 3%\n"),
        ("\t\t\tCk.Scale = Rs.FRandRange(0.9f, 1.6f);\n\t\t\tCk.Life = bFloor ? Rs.FRandRange(3.4f, 4.2f) : 1.4f;\n",
         "\t\t\tCk.Scale = Rs.FRandRange(1.0f, 1.9f);\n\t\t\tCk.Life = bFloor ? Rs.FRandRange(4.5f, 5.5f) : 1.4f;   // r1 = 1.6 秒後に倒れた場所へ残る物が小さい → 大きく長く\n"),
        ("\t\tUMaterialInterface* Wm[4] = { WreckMatA.Get(), WreckMatF.Get(), GhostMat.Get(), GhostMatF.Get() };\n\t\tfor (int32 k = 0; k < 4 && WreckMesh; ++k)\n",
         "\t\tUMaterialInterface* Wm[5] = { WreckMatA.Get(), WreckMatF.Get(), GhostMat.Get(), GhostMatF.Get(), WhiteMat.Get() };\n\t\tfor (int32 k = 0; k < 5 && WreckMesh; ++k)\n"),
    ]))
    # AddHitFlash の本体
    p, crlf, s = jobs[-1]
    s = s.rstrip("\n") + '''

// docs/93 P1 ②（p205）: 当たった機体が 0.07 秒 白く光る（docs/92 §6.3「当たった機体が 1〜2 コマ白く光る」）= 機体の姿の白い写し。見えだけ。
//   敵 = 見通しの門（XGearCCVfx::FoeSeen）の内側・機体ごとに 0.12 秒に 1 回（連射で光りっぱなしにしない）。
void AXGearCCCombatView::AddHitFlash(const AXGearCCPawn* Victim)
{
	UWorld* W = GetWorld();
	if (!W || !Victim || !WhiteMat || !Victim->Body || !Victim->Body->GetStaticMesh()) { return; }
	const float Now = W->GetTimeSeconds();
	float& Next = HitFlashNext.FindOrAdd(const_cast<AXGearCCPawn*>(Victim));
	if (Now < Next) { return; }
	Next = Now + 0.12f;
	if (HitFlashNext.Num() > 64) { for (auto It = HitFlashNext.CreateIterator(); It; ++It) { if (!It.Key().IsValid()) { It.RemoveCurrent(); } } }
	const int32 Lt = XGearCCCfg::LocalTeam(W);
	if (Victim->Team != Lt && !XGearCCVfx::FoeSeen(W, Victim, Lt)) { return; }
	int32 Gi = -1;
	UStaticMeshComponent* G = TakeComp(GhostPool, Gi, 12);
	if (!G) { return; }
	G->SetStaticMesh(Victim->Body->GetStaticMesh());
	for (int32 m = 0; m < G->GetNumMaterials(); ++m) { G->SetMaterial(m, WhiteMat); }
	const FTransform Bt = Victim->Body->GetComponentTransform();
	G->SetWorldTransform(Bt);
	G->SetVisibility(true);
	FGhost Gh; Gh.Comp = Gi; Gh.T = 0.f; Gh.Scale0 = Bt.GetScale3D() * 1.01f; Gh.Life = 0.07f; Gh.Grow = 0.03f;
	Ghosts.Add(Gh);
}
'''
    jobs[-1] = (p, crlf, s + "\n")
    # ── リグ: 機体の砲口から撃つ
    jobs.append(edit(os.path.join(X, "XGearCCGameMode.cpp"), [
        ("\t\t// 自機から敵へ: 主射撃 5 種を 1 発ずつ（高さを少しずつ変える = 枚で 5 本が分かれて見える）\n"
         "\t\tfor (int32 w = 0; w < 5; ++w)\n"
         "\t\t{\n"
         "\t\t\tconst FVector O = Me->GetActorLocation() + Fw * 260.f + Rt * (float(w - 2) * 90.f) + Up * 70.f;\n"
         "\t\t\tconst FVector T = Foe->GetActorLocation() + Rt * (float(w - 2) * 60.f) + Up * 40.f;\n"
         "\t\t\tCV->AddShot(Me, O, (T - O).GetSafeNormal(), w);\n"
         "\t\t}\n",
         "\t\t// p205: 機体の砲口（MuzzleWorld）から撃つ（r1 = 砲口でない位置から撃っていて、筋の根元が機体から浮いた）\n"
         "\t\t//   自機 = パルス砲・重砲 / 味方（右奥）= ニードル・誘導ダート・アーク散弾（どれも敵へ）\n"
         "\t\tconst FVector Tg = Foe->GetActorLocation() + Up * 30.f;\n"
         "\t\tfor (int32 w = 0; w < 2; ++w)\n"
         "\t\t{\n"
         "\t\t\tconst FVector D = (Tg + Rt * (w == 0 ? -70.f : 70.f) - Me->GetActorLocation()).GetSafeNormal();\n"
         "\t\t\tCV->AddShot(Me, Me->MuzzleWorld(D), D, w);\n"
         "\t\t}\n"
         "\t\tif (Ally && !Ally->bDead)\n"
         "\t\t{\n"
         "\t\t\tfor (int32 w = 2; w < 5; ++w)\n"
         "\t\t\t{\n"
         "\t\t\t\tconst FVector D = (Tg + Up * (float(w - 3) * 50.f) - Ally->GetActorLocation()).GetSafeNormal();\n"
         "\t\t\t\tCV->AddShot(Ally, Ally->MuzzleWorld(D), D, w);\n"
         "\t\t\t}\n"
         "\t\t}\n"),
        ("\t\t\tconst FVector O = Foe->GetActorLocation() - Fw * 260.f + Up * (60.f + float(w) * 35.f);\n"
         "\t\t\tconst FVector T = Me->GetActorLocation() + Rt * (500.f + float(w) * 60.f) + Up * (80.f + float(w) * 35.f);\n"
         "\t\t\tCV->AddShot(Foe, O, (T - O).GetSafeNormal(), w);\n",
         "\t\t\tconst FVector T = Me->GetActorLocation() + Rt * (420.f + float(w) * 110.f) + Up * (60.f + float(w) * 30.f);\n"
         "\t\t\tconst FVector D = (T - Foe->GetActorLocation()).GetSafeNormal();\n"
         "\t\t\tCV->AddShot(Foe, Foe->MuzzleWorld(D), D, w);   // p205: 相手の砲口から\n"),
    ]))
    for p2, crlf2, s2 in jobs:
        if crlf2:
            s2 = s2.replace("\n", "\r\n")
        open(p2, "wb").write(s2.encode("utf-8"))
        print("ok", os.path.basename(p2))

    # ── 材（22 → v11）
    P = os.path.join(REPO, "tools", "ue", "22_build_cc_vfx.py")
    s = io.open(P, encoding="utf-8").read()
    s = rep(s, 'VER = "v10"', 'VER = "v11"', "22")
    # 筋 = 先細り（幅が長さに沿って細る）+ 細い芯
    s = rep(s, '"StreakT": "float2 p = UV - 0.5; float ac = saturate(1.0 - abs(p.x) * 2.0); float al = saturate(1.0 - abs(p.y) * 2.0);"\n'
               '               " float m = pow(ac, 1.6) * sqrt(al); float core = pow(ac, 9.0) * al;"',
            '"StreakT": "float2 p = UV - 0.5; float al = saturate(1.0 - abs(p.y) * 2.0); float taper = max(al, 0.04);"\n'
            '               " float ac = saturate(1.0 - abs(p.x) * 2.0 / taper); float m = pow(ac, 1.3) * saturate(al * 4.0); float core = pow(ac, 6.0) * al;"', "22")
    s = rep(s, 'P1_GB = {"StreakT": 6.5, "FlareT": 6.5, "Tracer": 6.5, "TracerS": 7.0}',
            'P1_GB = {"StreakT": 4.0, "FlareT": 4.0, "Tracer": 6.5, "TracerS": 4.0}   # r1 = 白い結晶の前で青が薄い（明るすぎて白へ寄る）→ 帯を暗く濃く', "22")
    s = rep(s, 'P1_GC = {"StreakT": 16.0, "FlareT": 7.0, "Tracer": 16.0, "TracerS": 18.0}',
            'P1_GC = {"StreakT": 12.0, "FlareT": 5.0, "Tracer": 16.0, "TracerS": 11.0}   # r1 = 砲口・当たり・弾の頭が丸いにじみ → 芯を弱く', "22")
    s = rep(s, '" float taper = max(sqrt(w), 0.05); float core = pow(saturate(1.0 - v * 3.0 / taper), 1.5) * w;"',
            '" float taper = max(sqrt(w), 0.05); float core = pow(saturate(1.0 - v * 4.2 / taper), 1.5) * w;"', "22")
    s = rep(s, '" return sat * (3.2 + 6.0 * f) + float3(1.0, 1.0, 1.0) * (g * 3.0 + pow(f, 6.0) * 3.0);")',
            '" return sat * (0.7 + 7.0 * pow(f, 1.5)) + float3(1.0, 1.0, 1.0) * (pow(g, 4.0) * 9.0);")   # r1 = 単色で切り紙 → 面ごとの明暗を強く（暗い面 0.7・明るい面 7.7）+ 1 面だけ白く照る', "22")
    io.open(P, "w", encoding="utf-8", newline="\n").write(s)
    print("ok 22 → v11")
    return 0


if __name__ == "__main__":
    sys.exit(main())
