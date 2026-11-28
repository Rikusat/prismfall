# -*- coding: utf-8 -*-
import io

SP = "C:/Users/佐藤　陸/AppData/Local/Temp/claude/dc90ace8c32ba409/ad2869fa-7737-4e8e-95cf-745a2cbd6296/scratchpad/"
body = io.open(SP + "strike_rep.txt", encoding="utf-8").read().strip()
head = """# 群 strike の報告 — 音の第 2 段（打つ・押す・生える技 7 + 打つ奥の手 3）

- 🔴 設計役は報告のファイルを書けなかった（下請けの役の決まり）= まとめ役（CC）が、役の作業場所の `strike_w/mkreport.py`（判定の JSON から表を組み立てる）を回して保存した。頭と末尾の注は役の返事から写した。
- 設計の断片 = `data/audio/specs2_parts/strike.json`（10 個 × 候補 A・B・C = 30 個）。候補の WAV = `assets/audio/cc/cand2/`・残した音 = `assets/audio/cc/new2_strike/`（git の外）。
- 🔴 音は耳で聞いていない = 下は全部 道具の数。合否は Ric の耳。候補 30 個・残した 10 個とも機械の線の不合格 0（W1〜W10・群の中の W7・第 1 段の C1〜C5・C9・C10・C8）。線は動かしていない。
- 出来事と時刻は第 1 段の行のまま（`len_ms`・`pre_ms` = armor_break 180・crystal_grow 200・jam_pulse 215・decoy_out 260）。目標 = 技 7 つ −22・奥の手 3 つ −16。

## 0. まとめ役の追加の数（W7 の相手 = 被弾）への返事（前 → 後）

- `impact`: ファイルの low −6.6 → **−5.8**・punch −4.2 → **−3.6**（胴 0 → +2 dB・胴の消え 70 → 50 ms・`bus.drive` 1.4 → 1.8）。形の low −10.6 → −9.8。
- `anchor_field`（low −6.2・punch −3.7）と `ray_land`（low −6.7・punch −4.3）は変えていない = 狙い（low ≥ −7.6・punch ≥ −5.4）に届いている。目標は 3 つとも −16 のまま。
- 技 7 つの最大はファイルの low −13.6・punch −10.2 = 上限（−9.8・−7.6）の内。
"""
tail = """
## 3b. 耳で確かめる所（役の注）

- 🔴 **奥の手の punch は飽和で作っている（耳のリスク）**: `impact` の punch −3.6（真の最大 −1.1）は全体の軽い飽和 `bus.drive` 1.8 で頭を平らにした結果（`anchor_field`・`ray_land` は 1.4）。歪みを測る線は無い（「音割れ 0」は標本の数だけ）。荒れて聞こえたら `impact` は drive 1.4・胴 0 dB・胴の消え 70 ms の版（ファイルの low −6.6・punch −4.2）へ戻せる。
- `ray_land`: 長さ 700 ms は奥の手でいちばん短い = 尾と low の両立がいちばん狭い（t20 320 = 余白 20 ms・low −10.7 = 余白 0.3 dB）。
- `armor_break`: 前打ちの粒が真の最大 −3 dBTP に当たり、後の処理が 3.8 dB 削る（大きさ −22.1・立ち上がり 8 ms = 線の内）。
- `crystal_grow`: 低い胴は 50 ms より短い一打（消え 24 ms）= C9 の重心 ≥ 1.2 kHz と W1 の low ≥ −17 を両方満たす幅が狭い（重心 1,414 Hz）。候補 A がいちばん澄む（平らさ 0.15 ↔ C 0.29）= 戻す先。
- `jam_pulse` ↔ `crystal_grow` の r_spec 0.936（線 0.95 まで 0.014）。
- この群だけでは確かめられない物: W7 の全体（`hit_taken` が相手）・W11・W12・ほかの群の技との C8 = 未測定（まとめ役が全体で測る）。

## 4. 道具について気づいた事（役の注）

1. `judge2` の W7 の段は `hit_taken`（目標 −16）を「奥の手でない音」に数える = 奥の手は −16.05 より下だと落ちる（CRITERIA2 の表「−16〜−17」の −17 側は通らない）。
2. 後の処理の「上げる → 削る」は目標との差 0.25 LU で止まる = 削りが入る音は 0.25 LU まで下に着く。奥の手は `bus.drive` で頭を先に平らにして削り 0 に着かせた。
3. `render2` の説明の `bus.tilt_db` は中身が無い（書いても何も起きない）。`bus.gate_tail_ms` は `bus.len_ms` がある時だけ効く。
4. 層の手当ての順 = 頭を詰める → `rev` → `trim_ms` → 高さ → 帯 → 消え（説明に書いていない）。
5. `judge2 --cands` は第 1 段の C1〜C10 を見ない = 低い胴と前打ちを足すと C2・C10・C9・C8 が先に壊れた（役は `xgear_sfx_analyze` の関数を候補に当てて確かめた）。
6. C8 の包絡の相関は、長さが近い音どうしだと尾の無音が揃うだけで 0.93〜0.98 = 実際に組を分けているのは r_spec だけ。
7. W10 と W1 の low は引き合う。180〜300 Hz の短い胴が両方に効いた。
8. 作業場所（scratchpad）が役どうしで同じフォルダだった = 同じ名前の作業ファイルを互いに上書きした（設計と WAV には当たっていない）。
"""
io.open("C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/sfx2/parts/strike.md", "w", encoding="utf-8", newline="\n").write(head + "\n" + body + "\n" + tail)
print("ok", len(head) + len(body) + len(tail))
