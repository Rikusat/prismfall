# -*- coding: utf-8 -*-
# xgear_cc_runs.py の新盤面の全段の説明を今の段に合わせる（コマンドの中身は lookdev-sec だけ変えた = n を取り直す）
import io
p = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\xgear_cc_runs.py"
s = io.open(p, encoding="utf-8", newline="").read()
old = '               "--exec-extra", "xgear.CCRig 11"]   # 自転 → 経路の到達（5 経路 × 両陣営）→ 坂の周回 180 秒\n'
assert s.count(old) == 1, s.count(old)
new = ('               "--exec-extra", "xgear.CCRig 11"]   # 自転 → 経路の到達（配置ファイルの経路の全部 × 両陣営）→ 坂の周回 180 秒 → 🔴 C-2P: 坂の周回の 2 回目 180 秒（増築の周回・可動橋 = 倒れた姿）\n'
       '#   🔴 C-2P（増築）: 経路 5 → 10（× 両陣営 = 20 本）+ 坂の周回が 2 回 = ゲームの始まりから全段の終わりまで 912 秒（実測 rig11a）→ lookdev-sec 560 → 990。\n'
       '#      コマンドが変わった = 前の runs とは混ぜない（n を取り直す）\n')
s = s.replace(old, new)
old2 = "# 🔴 C-2N-B: 新盤面（設計の道具の盤面 XGear_CCK_HaloB）。表 = --mode cck（別の分母）。全段 = 自転 → 経路の到達 → 坂の周回 180 秒（xgear.CCRig 11）/ 短い = 自転の段だけ\n"
assert s.count(old2) == 1, s.count(old2)
s = s.replace(old2, "# 🔴 C-2N-B: 新盤面（設計の道具の盤面 XGear_CCK_HaloB）。表 = --mode cck（別の分母）。全段 = 自転 → 経路の到達 → 坂の周回 180 秒 × 2 回（xgear.CCRig 11）/ 短い = 自転の段だけ\n")
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok")
