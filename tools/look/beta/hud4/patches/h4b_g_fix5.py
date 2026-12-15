# -*- coding: utf-8 -*-
"""HUD4b 段 G の直し 5（直し 4 の後に見本と並べた残り 3 つ）:
  ① G1 帯の字が左から開く速さ: 見本 = 帯の時刻 0.46〜0.56 秒（0.11 秒）/ UE = 0.45〜0.62 秒（0.17 秒）
  ② G4 シールドを割った行の間隔: 見本 = 46 px / UE = 34 px
  ③ G3 勝ちのカメラ: 直し 4（距離 300・高さ 90・正面）で機体は見本の大きさになったが低い（機体が画面の下寄り）→ 高さ 140・距離 330（見本 = 少し上から）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "\tconst float Rv = FMath::Clamp((T - 0.45f) / 0.17f, 0.f, 1.f);", "\tconst float Rv = FMath::Clamp((T - 0.45f) / 0.11f, 0.f, 1.f);   // 🔴 直し 5: 見本 = 0.11 秒で開く")
s = rep(s, "const float Rh = 30.f * K, Pitch = 34.f * K, Sc = Rh / 44.f, Bw = H4W[H4I_notif_bar] * Sc;", "const float Rh = 30.f * K, Pitch = 46.f * K, Sc = Rh / 44.f, Bw = H4W[H4I_notif_bar] * Sc;   // 🔴 直し 5: 見本の間隔 46 px")
save(L, s)
C = "XGearCCCfg.cpp"
c = load(C)
c = rep(c, "static float GXGearCCH4VicCamDist = 300.f, GXGearCCH4VicCamH = 90.f, GXGearCCH4VicCamSide = 0.f;",
        "static float GXGearCCH4VicCamDist = 330.f, GXGearCCH4VicCamH = 140.f, GXGearCCH4VicCamSide = 0.f;")
c = rep(c, "勝ちのカメラの機体の前の距離（cm・既定 300 = 見本 / 前 520）", "勝ちのカメラの機体の前の距離（cm・既定 330 = 見本 / 前 520）")
c = rep(c, "勝ちのカメラの高さ（cm・既定 90 = 見本 / 前 160）", "勝ちのカメラの高さ（cm・既定 140 = 見本 / 前 160）")
save(C, c)
commit()
print("OK g fix5")
