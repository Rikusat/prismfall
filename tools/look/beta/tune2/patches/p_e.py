# -*- coding: utf-8 -*-
# tune2 ビルド E = 監査 tune2_a の直し:
#   破-1（U-1）: 「押せなかった」の赤い四角の被せをやめる → 枠の材の「暗くする」の欄（枠の形の内だけ）で一瞬 暗くする + 揺れ。四角の被せは陰性対照（xgear.CCHudDenyFx 3）としてだけ残す
#   判-1: サーバーが置いたかを待つ秒を、往復の遅れで伸ばす（0.45 秒 か 往復 + 0.35 秒 の大きい方）/ 軽い 4: 確かめの段を期限で捨てる（倒されて復帰した時に遅れて鳴らさない）
#   軽い 2: 最初の入力の行に「入力なしで踏んだ刻み」/ 軽い 3: 試しの口の説明 / 判-4: 声の「カメラの前」の枝を通す試しの口 / 撮る口 10 に 隠した枚 と 陰性対照の枚
import tp

n = "XGearCCHUDLook.cpp"
s = tp.load(n)
s = tp.rep(s, "if (DenyU >= 0.f) { LTile(Canvas, Xs, Ys, S, S, FLinearColor(1.f, 0.22f, 0.18f, 0.38f * FMath::Square(1.f - DenyU))); }   // 🔴 tune2: 押せなかった",
           "if (DenyU >= 0.f && XGearCCCfg::HudDenyFx() == 3) { LTile(Canvas, Xs, Ys, S, S, FLinearColor(1.f, 0.22f, 0.18f, 0.38f * FMath::Square(1.f - DenyU))); }   // 陰性対照だけ（監査 tune2_a 破-1: 四角の被せは枠の八角の外に出る = 既定では描かない）")
s = tp.ins_after(s, "const float Xc = Xc0 + ((DenyU >= 0.f) ? S * 0.07f * FMath::Sin(DenyU * 12.566f) * FMath::Square(1.f - DenyU) : 0.f), Xs = Xc - S * 0.5f;", [
    "const float DenyDim = (DenyU >= 0.f) ? 0.60f * FMath::Square(1.f - DenyU) : 0.f;   // 🔴 監査 tune2_a 破-1: 枠の材の「暗くする」の欄 = 枠の形の内だけが一瞬 暗くなる（四角の板を重ねない）",
])
s = tp.rep(s, "(!bReady && CdK > 0.f) ? CdK : 0.f, bReady ? 1.f : 0.f, Flash, Dim, Sweep, bUltReady ? 1.f : 0.f);",
           "(!bReady && CdK > 0.f) ? CdK : 0.f, bReady ? 1.f : 0.f, Flash, FMath::Max(Dim, DenyDim), Sweep, bUltReady ? 1.f : 0.f);")
tp.save(n, s)

n = "XGearCCCfg.cpp"
s = tp.load(n)
s = tp.rep(s, "0 = 無し（音も鳴らさない = 前）/ 1 = 置けない所の Q だけ（既定）/ 2 = 「使えない」の音が鳴る時は全部\"));",
           "0 = 無し（音も鳴らさない = 前）/ 1 = 置けない所の Q だけ（既定）/ 2 = 「使えない」の音が鳴る時は全部 / 3 = 陰性対照（四角の赤い被せも描く = 枠の形の外に出る・確かめ用）\"));")
tp.save(n, s)

n = "XGearCCHUD.h"
s = tp.load(n)
s = tp.rep(s, "int32 PanQPress = 0, PanDenyLocal = 0, PanDenySrv = 0, PanOk = 0, PanCueLogged = 0;   // 証人",
           "int32 PanQPress = 0, PanDenyLocal = 0, PanDenySrv = 0, PanOk = 0, PanCueLogged = 0, PanDropped = 0;   // 証人（PanDropped = 期限で捨てた確かめ）\n\tfloat PanWaitS = 0.45f;   // サーバーが置いたかを待つ秒（往復の遅れで伸ばす）")
tp.save(n, s)

n = "XGearCCHUD.cpp"
s = tp.load(n)
s = tp.rep(s, "\t\t\t\t\tPanChkStage = 1; PanChkAt = Now + 0.06f; PanChkAt2 = Now + 0.45f; PanChkStarts = HudPrevPanStarts; PanChkUse = UseNow[0]; ++PanQPress;\n",
           "\t\t\t\t\t// 🔴 監査 tune2_a 判-1: サーバーが置いたかを待つ秒 = 0.45 秒 か「往復の遅れ + 0.35 秒」の大きい方（遅い回線で、置けたのに鳴らさない）\n"
           "\t\t\t\t\tconst float PingS = Me->GetPlayerState() ? Me->GetPlayerState()->GetPingInMilliseconds() * 0.001f : 0.f;\n"
           "\t\t\t\t\tPanWaitS = FMath::Clamp(FMath::Max(0.45f, PingS + 0.35f), 0.45f, 1.5f);\n"
           "\t\t\t\t\tPanChkStage = 1; PanChkAt = Now + 0.06f; PanChkAt2 = Now + PanWaitS; PanChkStarts = HudPrevPanStarts; PanChkUse = UseNow[0]; ++PanQPress;\n")
s = tp.rep(s, "\t\tif (PanChkStage != 0)\n\t\t{\n\t\t\tauto PanCue = [&](bool bLocal)\n",
           "\t\t// 🔴 監査 tune2_a 軽い 4: 期限（待つ秒 + 0.6 秒）を過ぎた確かめは鳴らさずに捨てる = 押した直後に倒されて、復帰した時に遅れて鳴る事が無い\n"
           "\t\tif (PanChkStage != 0 && Now > PanChkAt2 + 0.6f) { PanChkStage = 0; ++PanDropped; }\n"
           "\t\tif (PanChkStage != 0)\n\t\t{\n\t\t\tauto PanCue = [&](bool bLocal)\n")
s = tp.rep(s, "・橋の倒れる先 %d ｜ 押してから %.2f 秒\"),", "・橋の倒れる先 %d ｜ 押してから %.2f 秒（サーバーを待つ秒 %.2f・捨てた確かめ %d）\"),")
s = tp.rep(s, "XGearCCExt::InBridgeFall(FVector2D(Lq.X, Lq.Y), 300.f) ? 1 : 0, Now - (PanChkAt - 0.06f));", "XGearCCExt::InBridgeFall(FVector2D(Lq.X, Lq.Y), 300.f) ? 1 : 0, Now - (PanChkAt - 0.06f), PanWaitS, PanDropped);")
if "GameFramework/PlayerState.h" not in s:
    s = tp.ins_after(s, "#include \"XGearCCExt.h\"", ["#include \"GameFramework/PlayerState.h\""])
tp.save(n, s)

n = "XGearCCMovement.cpp"
s = tp.load(n)
s = tp.rep(s, "・待った貸し %d / %d・始まりの溜めを待った刻み %d・くり返した刻み %lld・待った刻み %lld\"),",
           "・待った貸し %d / %d・始まりの溜めを待った刻み %d・くり返した刻み %lld・待った刻み %lld ｜ 最初の入力を待って入力なしで踏んだ刻み %lld（くり返した刻みの内）\"),")
s = tp.rep(s, "In.Seq, AckSeq, SkipDebt, CCNetQueueMax, RebufferWait, NetStarve, NetSkip);", "In.Seq, AckSeq, SkipDebt, CCNetQueueMax, RebufferWait, NetStarve, NetSkip, NetFirstHold);")
tp.save(n, s)

n = "XGearCCRules.cpp"
s = tp.load(n)
s = tp.rep(s, "TEXT(\"CC test rig (tune2): kill player-controlled pawns once at this match second (0 = off)\")", "TEXT(\"CC test rig (tune2): from this match second on, keep player-controlled pawns dead (kill again on every respawn; 0 = off)\")")
s = tp.del_line(s, "static bool GXGearCCRigKillHumanDone = false;")
s = tp.del_line(s, "GXGearCCRigKillHumanDone = true;")
tp.save(n, s)

n = "XGearCCGameMode.cpp"
s = tp.load(n)
s = tp.rep(s, "{ TEXT(\"dn_b\"), TEXT(\"xgear.CCHudDenyHold=0.12\") }, { TEXT(\"dn_c\"), TEXT(\"xgear.CCHudDenyHold=0.37\") }, { TEXT(\"dn_a2\"), TEXT(\"\") } };",
           "{ TEXT(\"dn_h\"), TEXT(\"xgear.CCHudPartHide=6464\") },   // Q の枠の群（枠 256・キーの小札 64・字 2048・中身 4096）を隠した = 決めた形（枠の実際の輪郭）を枚から採る\n"
           "\t\t{ TEXT(\"dn_b\"), TEXT(\"xgear.CCHudDenyHold=0.12\") }, { TEXT(\"dn_c\"), TEXT(\"xgear.CCHudDenyHold=0.37\") },\n"
           "\t\t{ TEXT(\"dn_n\"), TEXT(\"xgear.CCHudDenyHold=0.12;xgear.CCHudDenyFx=3\") },   // 陰性対照 = 四角の赤い被せ（枠の形の外に出る）= 読む道具が名指しで落とす事を見る\n"
           "\t\t{ TEXT(\"dn_a2\"), TEXT(\"\") } };")
tp.save(n, s)

n = "XGearCCSound.cpp"
s = tp.load(n)
s = tp.rep(s, "\t\tconst bool bHull = Mp && Mp->GetRootComponent() && FVector::Dist(CamP, Mp->GetActorLocation()) <= 3000.f;\n",
           "\t\tbool bHull = Mp && Mp->GetRootComponent() && FVector::Dist(CamP, Mp->GetActorLocation()) <= 3000.f;\n"
           "#if !UE_BUILD_SHIPPING\n"
           "\t\tif (GXGearCCRigVoNoHull != 0) { bHull = false; }   // 試しの口（監査 tune2_a 判-4）: 「自機が無い」の枝を通す\n"
           "#endif\n")
s = tp.ins_before(s, "static int32 GXGearCCSfxSpace = 1;", [
    "#if !UE_BUILD_SHIPPING",
    "static int32 GXGearCCRigVoNoHull = 0;",
    "static FAutoConsoleVariableRef CVarXGearCCRigVoNoHull(TEXT(\"xgear.CCRigVoNoHull\"), GXGearCCRigVoNoHull, TEXT(\"CC test rig (tune2): 1 = treat the own hull as missing when a voice plays (witness for the camera-front branch)\"), ECVF_Cheat);",
    "#endif",
])
tp.save(n, s)
tp.commit()
print("p_e OK")
