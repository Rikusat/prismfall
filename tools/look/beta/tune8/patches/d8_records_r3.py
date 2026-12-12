# -*- coding: utf-8 -*-
# tune8 3 回目の締めの記録: 報告の頭に 3 回目の案内・STATE・HANDOFF の現在地・GATES。行を足すだけ。
import io
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))


def rd(rel):
    return io.open(os.path.join(ROOT, rel), encoding="utf-8", newline="").read()


def wr(rel, s):
    io.open(os.path.join(ROOT, rel), "w", encoding="utf-8", newline="").write(s)


rel = "tools/look/beta/tune8/REPORT_tune8.md"
s = rd(rel)
NL = "\r\n" if "\r\n" in s else "\n"
a = "## 見張りの記録から（Ric の追記・推測なし"
assert s.count(a) == 1
add = ("> 🔴 **追記（2026-12-12 昼）= 操作の試作の 3 回目は末尾の §R3**（Ric の実走の判定の追記。決めること R1〜R6・口の一覧・測りの表・ゲート・ジョブごとの最小の空き）。"
       "§0 の 7（戻る速さの上限）と 10（見えない壁）は §R3 の形で決着。🔴 メモリ: UE を 2 つ起こすゲート（形 A・チームの撃破）の間、空きが 489〜660 MB まで下がった（§R3-7）。" + NL + NL)
s = s.replace(a, add + a)
wr(rel, s)

rel = "tools/look/beta/tune8/STATE.md"
s = rd(rel)
NL = "\r\n" if "\r\n" in s else "\n"
add = """
## [T8-R3 締め] 2026-12-12 11:15（最後のビルド = t8_r4）

- ビルドの流れ: t8_r1（3 回目の形）→ t8_r2（監査の軽い指摘の直し + 証人の行 [CC-ZONE-WIT]）→ t8_r3（固定の刻みの時だけ）→ t8_r4（証人のリグ xgear.CCScriptAt・[CC-SCRIPT-ZONE] = 出荷の版に無い）。
- 監査 = `tools/look/cc_final/net_audit_tune8_r3.md`（新しい役 =「このまま通してよい」・直しの読み直しも同じ）。
- 区画の所の 1 行の証人: 同じ種 8 本は区画を 1 回も踏まない（[CC-ZONE-WIT] = 0）→ 決まった入力のラン（サーバーだけ・bot なし・試合あり・`xgear.CCScript 1, xgear.CCScriptAt 0:-160:270`）で、1 行を外したビルド（`script_zc1`・`zc2`）と最後のビルド（`script_zn1`）が 13 / 13 行 同じ・区画へ 216 刻み。🔴 bot が居ると実時間で干渉して同じにならない（bot 0 にする）・bot の束（xgear_bot_batch）では台本が bot の入力に負ける。
- ゲート（t8_r4・口は切）: 同じ種 8 本（t8s_*）一致・入口 16 / 16・導線 44 / 44・形 A 3 / 3・チームの撃破 15 / 15・出荷のコンパイル・盤面 B 12 / 12（87.0）・暗闇固定 2 本 = 86.0・85.0（tune8 の 82 は揺れ）・盤面 A 14 / 14（130.0）。
- メモリ: ジョブごとの最小の空き = `C:/xgear_tools/tune8/job_mem_r3.txt`。🔴 形 A とチームの撃破（UE 2 つ）= 489〜660 MB・コミット 28.4 / 32.7 GB。見張り = `C:/xgear_tools/monitor/20261212_t8b`（裏の仕事 bqepqhixx）。
- 報告 = `REPORT_tune8.md` §R3（決めること R1〜R6）・RUNBOOK BP99〜BP104。**Ric の判定待ち**。
"""
wr(rel, s.rstrip("\r\n") + NL + add.replace("\n", NL))

rel = "HANDOFF.md"
s = rd(rel)
NL = "\r\n" if "\r\n" in s else "\n"
a = "> Last updated: **"
assert s.count(a) == 1
s = s.replace(a, "> Last updated: **2026-12-12 昼（tune8 の続き = 操作の試作の 3 回目 = 済んで止まった・`tools/look/beta/tune8/REPORT_tune8.md` §R3）** / 前: **", 1)
b = "> 🔴 **現在地（2026-12-12 未明 / tune8 = HUD の直し 3 つ（段 A）と操作の試作の 2 回目（段 B）"
assert s.count(b) == 1
now = ("> 🔴 **現在地（2026-12-12 昼 / tune8 の続き = 操作の試作の 3 回目・Fable 5.2・枝 main・最後のビルド t8_r4）**: Ric 2026-12-12 の実走の判定の追記 = "
       "`xgear.CCProto 1` の既定の組 = 7（Space なしでも跳ね返る〔壁・コアの中の遮蔽物・敵の拠点の見えない壁〕・戻る速さの上限なし・組 4 の浮きと滑り・Space = 一定の押す力 + 2.4 秒ごとに 0.25 秒の加速〔今のブーストと同じ強さ〕・約 5 秒で上限・最高速 = 組 4 の 90%）。"
       "組 6 = 100%・組 8 = 80%・周期 = `xgear.CCProtoPeriod`（2.4 / 2.0）。組 3〜5 = 2 回目・0〜2 = tune7。ゲートまで済み。**Ric の判定待ち**（報告 §R3 = 決めること R1〜R6・確認部屋 = RUNBOOK BP99〜BP104）。"
       "tune8 の前半の「Ric が決めること」（画素の基準・カメラの上げ幅・H / G・輪の印の位置・落とし口の最高速・カメラの口の扱い）はまだ判定待ち。"
       "🔴 メモリ: UE を 2 つ起こすゲート（形 A・チームの撃破）は空きが 0.5 GB まで下がる（コミット 28.4 / 32.7 GB）= Ric の確認部屋が開いている時に回さない。"
       "🔴 運動の刻みの敵の拠点の区画の所は、同じ種の 8 本では通らない = そこを触ったら決まった入力の証人のラン（GATES.md）。途中の状態 = `tools/look/beta/tune8/STATE.md` の [T8-R3]。")
s = s.replace(b, now + NL + ">" + NL + b, 1)
wr(rel, s)

rel = "tools/look/beta/board/GATES.md"
s = rd(rel)
NL = "\r\n" if "\r\n" in s else "\n"
add = """
🔴 2026-12-12 昼（tune8 の続き = 操作の試作の 3 回目・報告 `tools/look/beta/tune8/REPORT_tune8.md` §R3）:
- 同じ種の基準は替わっていない（z3_det_*）。最後のビルド t8_r4 = 8 本（t8s_*）とも同じ。
- 🔴 **運動の刻みの「敵の拠点の区画の円」の所（相手の拠点には入れない）を触った時** = 同じ種の 8 本は、bot がそこを 1 回も踏まない（10 秒ごとの記録の横の `[CC-ZONE-WIT]` = 8 本とも 0）= 8 本の一致はその行を覆わない。証人のラン = 決まった入力の機体を敵の拠点の 10 m 手前から突っ込ませる（サーバーだけ・bot なし・試合あり）:
  `MSYS_NO_PATHCONV=1 py -3 -X utf8 tools/net/xgear_net_run.py --map /Game/XGear/Maps/XGear_CCK_HaloB --sec 75 --server-only --server-exec "xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCMatchSec 300, xgear.CCEndgameSec 200, xgear.CCBots 0, xgear.CCScript 1, xgear.CCScriptAt 0:-160:270" --out C:/xgear_tools/<札>`
  → `[CC-SCRIPT-ZONE]` の行で「押し戻された刻み」> 0（2026-12-12 = 216）→ 変える前のビルド（その行だけ外す）と `py -3 -X utf8 tools/net/xgear_script_same.py <前>/server.log <後>/server.log` = 13 / 13 行 同じ。🔴 bot が居ると実時間で干渉して同じビルドでも数が違う（bot 0 で回す）・bot の束（xgear_bot_batch）では台本が bot の入力に負けて区画へ行かない・試合なし（`xgear.CCMatch` なし）では区画が効かない。
- **運動の試作の跳ね返りを触った時** = 跳ね返りの表 `bash tools/look/beta/tune8/scripts/t8_proto_shot.sh <札> <役> <絶対パス>/tools/look/beta/tune8/scripts/walls.txt 100 "xgear.CCProto 1" 30`（+ `walls3.txt` 44 秒）→ `py -3 -X utf8 tools/look/beta/tune8/scripts/t8_hits.py <ue.log> …`（最初の当たりごとに 前 → 後・跳ね返ったか・「止まった」の数）。縁 = `edges2.txt` 84 秒・`edges_fast.txt` 38 秒 → `t8_edges.py`（落ちた = 降下の数が増えた / 高さ < −3 m）。
- **Space を押し続けた時の速さの流れ** = `series6.txt` 214 秒（3 つの組 × 2 つの周期 × 25 秒・平らな直線の上の踏み車 `xgear.CCProtoWrap -178 -104`・記録の行の間隔 `xgear.CCProtoLogSec 0.1`）→ `t8_series.py`（上限に着く秒・着いた後の下〜上・周期の加速の時刻）・グラフ `t8_r3_graph.py`。
- 🔴 **UE のジョブ中の最小の空き** = `py -3 -X utf8 tools/look/beta/tune8/scripts/job_mem.py <見張りのフォルダ> <始めの時刻>`。UE を 2 つ起こすゲート（形 A・チームの撃破）は空き 489〜660 MB・コミット 28.4 / 32.7 GB まで行く（UE が 1 つのジョブは 1.4 GB より上）= この 2 つは、ほかに大きいプロセス（Ric の確認部屋）が居る時に回さない。
- 🔴 Bash の呼び出しの待ち時間は最大 600 秒 = ゲートを 3 つ続けて 1 つの呼び出しに入れると裏へ回される（ジョブは走り続ける = 終わりの印を待ち直す）。
"""
wr(rel, s.rstrip("\r\n") + NL + add.replace("\n", NL))
print("d8 ok")
