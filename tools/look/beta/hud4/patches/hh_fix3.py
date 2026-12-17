# -*- coding: utf-8 -*-
"""HUD4h 直し 3: 自前の差しの上向きはすぐ合わせる（下向きだけなめらかに）。
  測り（build_hh3・net_f2・0.1 秒ごとの行）: 長いフレームの後、0.1 秒以内へ戻るまで 1.06 秒（すぐ合わせた後に残った 0.25 秒より小さい差を 10 % ずつ寄せていた）。
  標本 = 配られた時刻 − 手元の時計 は、届くのが遅れた分だけ小さくなる = 正しい差しを越えない（直し 2 の後）→ 最大が今の差しより大きい = いつでもすぐ合わせてよい。
  下向き（窓から最大が抜けた・サーバーの長いフレーム）= 0.25 秒より大きい = すぐ / 小さい = 標本ごとに 10 % ずつ"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402
C = load("XGearCCGameState.cpp")
C = rep(C, "\telse { ClkOwnDelta += (Mx - ClkOwnDelta) * 0.1; }\n",
        "\telse if (Mx > ClkOwnDelta) { ClkOwnDelta = Mx; }   // 🔴 直し 3: 上向き = すぐ（標本は正しい差しを越えない）\n"
        "\telse { ClkOwnDelta += (Mx - ClkOwnDelta) * 0.1; }\n")
save("XGearCCGameState.cpp", C)
commit()
print("OK hh fix3")
