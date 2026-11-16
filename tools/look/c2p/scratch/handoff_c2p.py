# -*- coding: utf-8 -*-
# HANDOFF.md の頭に C-2P 段 1 の現在地を足す。GATES = ゲートの結果の 1 行（引数で渡す）
import io
import sys
p = r"C:\Users\佐藤　陸\prismfall\prismfall\HANDOFF.md"
gates = io.open(sys.argv[1], encoding="utf-8").read().strip() if len(sys.argv) > 1 else "（ゲートの行は REPORT_C2P_1 §2.6）"
s = io.open(p, encoding="utf-8", newline="").read()
key = "> 🔴 **現在地（2026-11-15 / L-C 段 C + 盤面 B の"
assert s.count(key) == 1
B = (
    "> 🔴 **現在地（2026-11-15 / C-2P 段 1 = 盤面 B の増築を建てた・🔴 「確認部屋で走れるところ」で止まっている = Ric の判定待ち・画素の基準は登録していない・依頼 2026-11-15 = docs/78 §5c.4・docs/83・モデル Fable 5.2）**: "
    "報告 = **`REPORT_C2P_1.txt`**・見る順 = **RUNBOOK の U 群**・設計 = `docs/83` §11 + `tools/c2n/ext0/design_c2p.md`・設計の台本 = `tools/c2n/designer/design_c2p.py`。\n"
    "> **建てた物**: MW（中州 西 2 + 宙に浮く RELIC_01・可動橋 東 2）/ コア = 結晶の輪（内部 r 31・輪 r 31〜39・366 本・地上の入口 4・落とし口 4）/ 外環の腰壁なし（既定のビット 512・32768 を外した・戻す = `xgear.CCKitAsset 8385271`）。"
    "可動橋 = `XGearCCExt`（配置ファイルの bridge / drop / relic / ph の行）・`xgear.CCBridge 0 立つ / 1 倒れた姿 / 2 今倒す / 3 起こす`（既定 = 立つ）。仮の形 28 個（縞の材・札 = `xgear.CCPlaceholder`）= 発注 docs/81 **v5** §2-E（E13 = 閂 を足した）。\n"
    "> **縁**: 外環の縁 = 背の高い見えない箱（タグ CCK_FENCE_TALL_OUTER）+ 新しい止まり方（`xgear.CCEdgeScrub 0`・`xgear.CCEdgeAlign 4`）。🔴 この止まり方は外環の箱だけ。内側の縁（中州・入口の橋・積み替えの台を含む 388 枚）は前と同じ見えない箱 + 壁の応答（借りのまま）。落下 = `xgear.CCFall`（1m 以上の段差は重力）・落とし口の縁 = `xgear.CCDropEdgeHold`。\n"
    "> **計測リグ**: `xgear.CCRig 11` = 自転 → 経路 10 × 両陣営 → 坂の周回 → 坂の周回の 2 回目（段 13 = 増築の周回・橋を倒す）= 1 本 990 秒。`xgear.CCRig 12` = 縁。"
    "計器 = `xgear.CCShade`（光の公平）・`xgear.CCKitHide`（類を隠す）・`xgear.CCWallLog`（壁に触れた所）・`tools/look/c2p/`（rig_tbl / fair_px / core_read / walk_diff / cap_ext.sh / gate1.sh）。\n"
    "> **測った数**: 到達 20 / 20 ✅（両陣営の差 0.4% 以内・中央 14.1 / 自陣側サブ 19.3 / サブ → コア 32.8 / コア → 相手側サブ 35.4 / 橋 → 内部 39.0 秒 = 今の挙動の数）・坂の周回 2 回とも stall 0 / 落下 0・"
    "光の公平 = 青と赤の差 0.01 ポイント以内（線）・費用 frame 9.95 → 9.71ms（最低 fps 100 → 102）・走れる面 54,111 → 61,210m²・射線の署名は取り直し（要所が増えた = 前とは比べられない）。\n"
    "> 🔴 **決めてほしいこと（U6）**: コアの状態の読み（外環の 4 点・L-A の決まり 90%）= 建てたまま 73% → 芯の光を輪へ配り直して **89%**（既定 `XGearTuning::LB::CC::GemHeartK 2.0 / GemHeartR 18`）。`xgear.LBParam GemHeartK=3:GemHeartR=30` で 90% だが結晶が白くなる。台帳 C-259。\n"
    "> **PRISMFALL の直し = 頼まれた 2 つ + 見つけた 1 つ**: 巣の光を動かす呼び出しを止めた（`xgear.NestLightMove`・−2.2ms）/ bot は重い形を先に見て離れる（`xgear.BotAvoid 2`・費用には効かない・進まない bot は減る）/ "
    "🔴 **bot の 1 機目の出撃点が結晶の輪（cry1）の内側だった** = 出られない bot がめり込みから抜け出す計算を毎フレーム（1 回 3〜4ms）= 本試合の重いランの正体。出撃の後で確かめて環の上で 10.8m ずらす（`xgear.BotSpawnOpen 1`・陰性対照 = 環境変数 XGEAR_BOT_SPAWN_OPEN=0）。"
    "本試合の最低 fps n=20 = 19/20 → 20/20・中央値 70.6 → 87.2・ゲームスレッド平均 11.52 → 5.54ms（最低の窓は 20 本とも GPU の側）。"
    "🔴 前の報告と途中の名指し（「押し付けられる」「重い形のそばで掃引」）・各 1 本の比べ（10.81 → 7.20ms）は取り下げた（台帳 C-271〜C-277・REPORT_C2P_1 §5）。"
    "証人 = [BOT-STUCK]（10 秒で 3m 進まない bot）・[BOT-SPAWN]・[BOT-MAP]（`xgear.BotStuckMap 1`）。残り = 門の脇の挟まり 1/20 本（C-275）・出撃の決まりが形を見ない / cry1 の当たり = 三角形そのもの（C-274・当たりは Ric の物）。\n"
    "> **ゲート（最後のビルド）**: " + gates + "\n"
    "> **次**: Ric の判定（U1〜U11）→ 合格なら盤面 B の画素の基準を登録し直す（1 回）→ C-3（規則 = 制圧・得点・時計・橋が倒れる時刻・レリック）。挙動を変える版で測り直す物 = 台帳 C-268。資産が置かれたら仮の形を替える。\n"
    "> 作業 dir（リポジトリの外）: `...\\scratchpad\\c2p\\`（枚 cap2・cap3・read1〜5・fair2〜4・fall1・raise1・prac1 / 性能 perf_\\*・pfperf_\\* / 本試合のログ mpf_logs（build18）・mpf_b31 / 試して外した bot の動き tried_b_to_e / パッチ p1〜p32）。作業の記録の写し = **`tools/look/c2p/STATE.md`**（リポジトリの中）。台帳 C-250〜C-277。\n"
    ">\n"
)
s = s.replace(key, B + key)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok handoff")
