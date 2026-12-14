# -*- coding: utf-8 -*-
"""HUD4 段 D の差し込み 2: 作戦会議の実キーのリグ（xgear.CCMeetRig 1）を導線の中で走らせる準備。
   1. 口 xgear.CCMeetRig の定義をファイルの頭へ（導線の台本 = TickFlow から読む）
   2. 導線の台本（xgear.CCFlowRig）は、会議のリグが走る時は会議の中で何もしない（札のクリック・Space は会議のリグが押す）
   3. 会議のリグに「撮る」段（Kind 5 = FlowShot = Screenshots/XGearAuto/<名>.png・HUD 込み）= 動きごとの証拠の枚"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

G = "XGearCCGameMode.cpp"
m = load(G)
CV = ("static int32 GXGearCCMeetRig = 0;\n"
      "static FAutoConsoleVariableRef CVarXGearCCMeetRig(TEXT(\"xgear.CCMeetRig\"), GXGearCCMeetRig,\n"
      "\tTEXT(\"CC HUD4 段 D: 1 = 作戦会議を実キーの経路で 1 巡（札 3・ステッカーを置く・線・Z・右クリック・C・線とステッカーを残す・Space）。会議の画面が出てから\"), ECVF_Cheat);\n\n")
assert m.count(CV) == 1
m = m.replace(CV, "")
m = rep(m, "static FString GXGearCCFrameOnly;\n", CV.replace("会議の画面が出てから\"", "会議の画面が出てから・導線の台本はこの間 会議の中で何もしない\"") + "static FString GXGearCCFrameOnly;\n")
m = rep(m, "\t\t\tif (GXGearCCFlowRig != 0 && !bFlowRigRoleDone && FlowT >= 2.f)\n",
        "\t\t\tif (GXGearCCFlowRig != 0 && GXGearCCMeetRig == 0 && !bFlowRigRoleDone && FlowT >= 2.f)\n")
m = rep(m, "\t\t\tif (GXGearCCFlowRig != 0 && bFlowRigRoleDone && !bFlowRigReadyDone && FlowT >= 3.f)",
        "\t\t\tif (GXGearCCFlowRig != 0 && GXGearCCMeetRig == 0 && bFlowRigRoleDone && !bFlowRigReadyDone && FlowT >= 3.f)")
m = rep(m, "\t\telse if (S.Kind == 9) { GXGearCCMeetRig = 0; }\n",
        "\t\telse if (S.Kind == 5) { FlowShot(S.Name); continue; }\n"
        "\t\telse if (S.Kind == 9) { GXGearCCMeetRig = 0; }\n")
# 撮る段（Kind 5）を足す: 開いた直後・置いた後・線 1 の後・右クリックの後・C の後・残した物とポインター・Space の後
m = rep(m, "\t\t{ 1.0f, 4, EKeys::Invalid, 3.f, 0, 0, 0, TEXT(\"カーソル → 札 3（サポート）\") },",
        "\t\t{ 0.8f, 5, EKeys::Invalid, 0, 0, 0, 0, TEXT(\"meet_0_open\") },\n"
        "\t\t{ 1.0f, 4, EKeys::Invalid, 3.f, 0, 0, 0, TEXT(\"カーソル → 札 3（サポート）\") },")
m = rep(m, "\t\t{ 2.6f, 2, EKeys::Invalid, 0.50f, 0.86f, 0, 0, TEXT(\"カーソル → 盤面 (0.50, 0.86)\") },",
        "\t\t{ 2.45f, 5, EKeys::Invalid, 0, 0, 0, 0, TEXT(\"meet_1_sticker\") },\n"
        "\t\t{ 2.6f, 2, EKeys::Invalid, 0.50f, 0.86f, 0, 0, TEXT(\"カーソル → 盤面 (0.50, 0.86)\") },")
m = rep(m, "\t\t{ 4.3f, 0, EKeys::Z, 0, 0, 0, 0, TEXT(\"Z（線 1 を戻す）\") },",
        "\t\t{ 4.15f, 5, EKeys::Invalid, 0, 0, 0, 0, TEXT(\"meet_2_line\") },\n"
        "\t\t{ 4.3f, 0, EKeys::Z, 0, 0, 0, 0, TEXT(\"Z（線 1 を戻す）\") },")
m = rep(m, "\t\t{ 7.1f, 0, EKeys::Five, 0, 0, 0, 0, TEXT(\"5（敵）\") },",
        "\t\t{ 6.95f, 5, EKeys::Invalid, 0, 0, 0, 0, TEXT(\"meet_3_erased\") },\n"
        "\t\t{ 7.1f, 0, EKeys::Five, 0, 0, 0, 0, TEXT(\"5（敵）\") },")
m = rep(m, "\t\t{ 8.5f, 2, EKeys::Invalid, 0.52f, 0.87f, 0, 0, TEXT(\"カーソル → 盤面 (0.52, 0.87)\") },",
        "\t\t{ 8.35f, 5, EKeys::Invalid, 0, 0, 0, 0, TEXT(\"meet_4_cleared\") },\n"
        "\t\t{ 8.5f, 2, EKeys::Invalid, 0.52f, 0.87f, 0, 0, TEXT(\"カーソル → 盤面 (0.52, 0.87)\") },")
m = rep(m, "\t\t{ 16.0f, 0, EKeys::SpaceBar, 0, 0, 0, 0, TEXT(\"Space（準備完了）\") },",
        "\t\t{ 12.5f, 5, EKeys::Invalid, 0, 0, 0, 0, TEXT(\"meet_5_marks\") },\n"
        "\t\t{ 16.0f, 0, EKeys::SpaceBar, 0, 0, 0, 0, TEXT(\"Space（準備完了）\") },")
m = rep(m, "\t\t{ 16.5f, 9, EKeys::Invalid, 0, 0, 0, 0, TEXT(\"終わり\") },",
        "\t\t{ 16.6f, 5, EKeys::Invalid, 0, 0, 0, 0, TEXT(\"meet_6_ready\") },\n"
        "\t\t{ 16.7f, 9, EKeys::Invalid, 0, 0, 0, 0, TEXT(\"終わり\") },")
save(G, m)
commit()
print("OK d2 rig shots")
