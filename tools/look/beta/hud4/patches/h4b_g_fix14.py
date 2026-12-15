# -*- coding: utf-8 -*-
"""HUD4b 段 G の直し 14（ゲートが捕まえた不具合）: 勝利の演出の間、HUD の毎フレームの処理が早く抜け（DrawHUD の 263 行）、
  その後ろの音の毎フレームの処理（TickSounds = 勝敗の声の遅らせ・ループ・試合の終わりの数の記録）が止まっていた。
  証拠 = 入口のゲート（build_g15）の 1 行 ❌「試合の終わりの数の行 = サーバー 2・手元 2」→ 手元 1（試合 2 = 手元のチーム A が勝ち = 勝利の演出が流れた試合だけ欠けた）。
  → 勝利の枝でも TickSounds を回す（見えは変えない = 演出の間はほかの HUD を描かないまま）。"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

U = "XGearCCHUD.cpp"
u = load(U)
u = rep(u, "\tif (DrawH4Victory(Me, AXGearCCGameState::Get(GetWorld()))) { return; }",
        "\tif (DrawH4Victory(Me, AXGearCCGameState::Get(GetWorld())))   // 🔴 HUD4b 段 G 直し 14: 演出の間も音の毎フレームの処理は回す（前 = 止まった = 勝利の声と試合の終わりの数の記録が出なかった = 入口のゲートの 1 行が落ちた）\n"
        "\t{\n"
        "\t\tbLookHitAtTarget = false;\n"
        "\t\t{ const uint64 SndC0 = FPlatformTime::Cycles64(); TickSounds(Me); XGearCCSound::NoteFrameCost(FPlatformTime::ToMilliseconds64(FPlatformTime::Cycles64() - SndC0)); }\n"
        "\t\treturn;\n"
        "\t}")
save(U, u)
commit()
print("OK g fix14")
