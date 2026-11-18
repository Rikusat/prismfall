# -*- coding: utf-8 -*-
"""C-4H 段 5: RUNBOOK に AA 群（縮めたアサルト + 葉の道の面の床の材 + 周回の道を柵から離した）を足す（Z 群の上）。
ゲートの数は REPORT_C4H_5 §6 から写す（引数 = 盤面 B の行・盤面 A の行・OPERATOR の擦り）。"""
import io
import sys

P = r"C:\Users\佐藤　陸\prismfall\prismfall\RUNBOOK_Ric.md"
s = io.open(P, encoding="utf-8").read()
gate_b, gate_a, op_wall = sys.argv[1], sys.argv[2], sys.argv[3]
anchor = "## ✅ Z 群 — C-4H 段 4:"
assert s.count(anchor) == 1
AA = """## 🔴 AA 群 — C-4H 段 5: アサルトを小さくした + 葉の道の面を床の材に + 周回の道を柵から離した **確認部屋で見てください**

報告 = `REPORT_C4H_5.txt`。寸法と測り方 = `docs/84` §9・周回の道 = §10。入口 = TITLE → PRACTICE → CORE CONQUEST（盤面 B）。
🔴 止まっている所 = 「縮めたアサルトと、床の材が入った葉に乗れるところ」。**画素の基準は登録していない**（Ric の合格の後に 1 回だけ登録する）。
**決めてもらう物** = ① 縮めたアサルトと床の材の葉で合格か（合格 → 画素の基準を 1 回登録）② 縮め方 ×0.68 で良いか（画面の面積を OPERATOR とそろえた = 幅は 1/4 狭く・高さは 1/3 高く写る）③ 縮めたアサルトの落とし口の 2 つの振る舞いを受け入れるか（ブーストで斜めに入ると口の角を越えて向こうの縁の壁で止まる / 台の先から斜め外向きに落ちると内部の低い遮蔽の上に乗る = AA2）④ SUPPORT（今は ASSAULT の形を代わりに使う）を自分の資産が来るまで ×1 のままで良いか（同じ形の大小が盤面に居る）。

**操作**（コンソール）
- 乗る: キー 4 = 役割の切り替え（1 番目 ASSAULT・4 番目 OPERATOR）/ 直に `xgear.CCRole 0`（ASSAULT）・`xgear.CCRole 3`（OPERATOR）。
- 比べ: `xgear.CCAssaultHullK 1`（縮める前）↔ `-1`（既定 ×0.68）。ほかの値（例 `0.75`）も入る = 部屋で好みの大きさを探せる。
- 葉: `xgear.CCBridgeLook 7`（葉の道の面 = 縞 = 段 4）↔ `15`（既定 = 床の材）。橋 = `xgear.CCBridge 1`（倒れた）/ `0`（立つ）/ `2`（今から倒す 20 秒）/ `3`（今から上げる）。H = 落とし口の練習。

| # | 見る所 | 見る物 | 切り替え | どこで何を感じれば合否が決まるか |
|---|---|---|---|---|
| AA1 | どこでも | アサルトに乗る | キー 4 / `xgear.CCAssaultHullK 1` ↔ `-1` | 画面の中の機体がオペレーター（キー 4 の 4 番目）と同じくらいの大きさに感じるか。カメラは前のまま（縮めた分だけ機体が小さく写る）。枚 = `tools/look/c4h/c4h5/ride_size_sheet_b43.jpg`（框ごとに 前 / 既定 / OPERATOR）|
| AA2 | 落とし口・コアの十字の入口・外環の縁 | 縮めたアサルトで走る・落ちる | — | 引っかからないか・縁で止まるか。自動の試験 = %s |
| AA3 | 可動橋の葉（倒れた姿 = 葉の上を走る / 立った姿 / 倒れる途中）| 葉の道の面 = 床の材 | `xgear.CCBridgeLook 7` ↔ `15`・`xgear.CCBridge 2` | 葉の道の面が周りの道と同じ床に見えるか・回る葉に付いて動くか（模様が滑らないか）。側・桁・底は縞のまま（資産待ち = docs/81）。枚 = `tools/look/c4h/c4h5/leaf_floor_sheet_b43.jpg` |
| AA4 | — | OPERATOR の bot が止まった件（Z の ⑥）| — | 見る物は無い（リグの試しの道 = 試合には出ない）。当たっていたのは結晶ではなく柵 → 周回の道を柵から 2.06 m 以上へ離した（柵・当たりは変えていない）= %s |
| AA5 | 盤面のどこでも | SUPPORT（bot）の大きさ | — | ASSAULT と同じ形の大きい機体が居るのが気になるか（④）|

**ゲート**: %s。

**閉じるときにこちらでやる事**: Ric の合格の後に画素の基準を 1 回登録（縮めた ASSAULT + 床の材の葉 + 段 4 の組み込み = `xgear_cc_freeze.py --capture` → `--register`）。その後に人数の訂正（CORE CONQUEST = 4 対 4・docs/78 §5d-2・8 機で 1 本）と docs/86（docs/85 のネットワークの調べを踏まえた決まり = コードは変えない）。

""" % (gate_b, op_wall, gate_a)
s = s.replace(anchor, AA + anchor)
io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("ok")
