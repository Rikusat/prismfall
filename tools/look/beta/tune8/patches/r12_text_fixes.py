# -*- coding: utf-8 -*-
# tune8 追記の監査（Opus・net_audit_tune8_r4b.md）の軽い 1・5・6 = 文だけの直し（ログの行の字・コメント・口の説明・docs/86）。式も門も変えない。
import io
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

# 軽い 1
s = tp.load("XGearCCPawn.cpp")
s = tp.rep(s, "ロールの持ち上げ +%.2fm（xgear.CCRoleCamUp）", "ロールの持ち上げ +%.2fm（焼いた値・H = 0）")
# 軽い 5（口の説明）
s = tp.rep(s, "上限に着くまで〔上限の 90% を切るとまた出る〕", "その時の行き着く速さ〔4 回目の組 = 上限〕に着くまで〔その 90% を切る・前の刻みを試作の式で踏んでいないとまた出る〕")
# 軽い 6
s = tp.rep(s, "形 1・2 の組では横すべりの抗力にだけ使う = 実際の押す力と上限は「入の続き」の行",
           "形 1・2 の組では横すべりの抗力と、Space なしで跳ね返った直後 0.45 秒の収まりにだけ使う = 実際の押す力と上限は「入の続き」の行")
tp.save("XGearCCPawn.cpp", s)

s = tp.load("XGearCCPawn.h")
s = tp.rep(s, "いま掛かっているロールの持ち上げ m（xgear.CCRoleCamUp・変わったらカメラを置き直す）", "いま掛かっているロールの持ち上げ m（焼いた値・H で 0・変わったらカメラを置き直す）")
tp.save("XGearCCPawn.h", s)

# 軽い 5（コメント）
s = tp.load("XGearCCMovement.cpp")
s = tp.rep(s, "// 上限の 90% を切った = また加速している（壁の後など）", "// その時の行き着く速さの 90% を切った = また加速している（壁の後など）")
tp.save("XGearCCMovement.cpp", s)
s = tp.load("XGearCCMovement.h")
s = tp.rep(s, "上限に着いた印（見えの出し方 2 = 上限に着くまでだけ）。Space を離す / 上限の 90% を切ると外れる",
           "その時の行き着く速さ（周期の加速の間 = 上限・ほか = 巡航）に着いた印（見えの出し方 2 = 着くまでだけ）。Space を離す / その 90% を切る / 前の刻みを試作の式で踏んでいない時に外れる")
tp.save("XGearCCMovement.h", s)
tp.commit()

# 軽い 5（docs/86）
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
P = os.path.join(ROOT, "docs", "86_CC_Network_Design.md")
d = io.open(P, encoding="utf-8", newline="").read()
a = "上限に着いた印 `bProtoRampDone`（見えの出し方 2 の時だけ `bBoosting` に効く。"
assert d.count(a) == 1, d.count(a)
d = d.replace(a, "その時の行き着く速さに着いた印 `bProtoRampDone`（見えの出し方 2 の時だけ `bBoosting` に効く。")
io.open(P, "w", encoding="utf-8", newline="").write(d)
print("r12 ok")
