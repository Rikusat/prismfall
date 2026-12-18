# -*- coding: utf-8 -*-
"""HUD4i 差し込み 5（監査 hud4i の直し）:
  破-1: docs/86 §8 の「表の Cheat の印の口は 5 個」→ 6 個（xgear.CCShotBannerAge が増えた）
  気づき（表の文が振る舞いと合わない）: xgear.CCShotBannerAge の説明「撮る時だけ」→ 値が 0 以上の間ずっと効く事を書く（許可表の文と口の説明）
  気づき e3: 輪の満ちの材が読めない時、毎フレーム読みに行く → 1 回で止める（開発の版だけ）"""
import io
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

P = load("XGearCCProbe.cpp")
P = rep(P, "TEXT(\"撮る口 17: 試合開始の合図（印 + 広がる輪）の歳を N 秒へそろえる（見た目だけ・撮る時だけ）\")",
        "TEXT(\"撮る口 17 用: 試合開始の合図（印 + 広がる輪）の歳を N 秒へそろえる（見た目だけ）。🔴 値が 0 以上の間ずっと効く = 合図が消えず、合図が出ている間は中央上の知らせと終盤までの時計も出ない（撮りのランだけで置く・既定 −1）\")")
save("XGearCCProbe.cpp", P)
P = load("XGearCCHUDLook.cpp")
P = rep(P, "の歳をこの秒へそろえる（見た目だけ・既定 −1 = そろえない）\"), ECVF_Cheat);\n\tfloat GShotBannerAgeLogged",
        "の歳をこの秒へそろえる（見た目だけ・既定 −1 = そろえない）。値が 0 以上の間ずっと効く = 合図が消えず、その間は中央上の知らせと終盤までの時計も出ない（撮りのランだけで置く）\"), ECVF_Cheat);\n\tfloat GShotBannerAgeLogged")
save("XGearCCHUDLook.cpp", P)
P = load("XGearCCHudWidget.cpp")
P = rep(P, "\tif (!M) { return; }\n\tGRadEnsured = 1;\n", "\tif (!M) { GRadEnsured = -1; return; }   // 監査 hud4i e3: 読めない時は 1 回で止める（毎フレーム読みに行かない）\n\tGRadEnsured = 1;\n")
save("XGearCCHudWidget.cpp", P)
commit()

D = "C:/Users/佐藤　陸/prismfall/prismfall/docs/86_CC_Network_Design.md"
s = io.open(D, encoding="utf-8", newline="").read()
a = "表の Cheat の印の口は 5 個（`xgear.Shell`・`CCShotPair`〔製品の版は 0 と 17 だけ〕・`CCShotList`・`CCShotBobT`・`CCHudMock`）。"
assert s.count(a) == 1, s.count(a)
s = s.replace(a, "表の Cheat の印の口は 6 個（`xgear.Shell`・`CCShotPair`〔製品の版は 0 と 17 だけ〕・`CCShotList`・`CCShotBobT`・`CCShotBannerAge`〔HUD4i 2026-12-18: 試合開始の合図の歳をそろえる撮る口・見えだけ〕・`CCHudMock`）。")
io.open(D, "w", encoding="utf-8", newline="").write(s)
print("OK i5")
