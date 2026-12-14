# HUD4 の作業の状態（Ric 2026-12-14「tune9 段 2 の判定と次の作業」）

依頼の正 = docs/78 §5z-37・docs/94 §2.15〜2.18・docs/100 §8.9・§9.6・§9.7・各 zip の README と layout.json。報告 = `REPORT_hud4.md`。
順 = 段 A HUD4 → 段 B ストアのガワ → 段 C リスポーン待ち → 段 D 作戦会議 → 段 E（分身の後退・30 cm の戻しの名指し）。
各段の終わり = 見本と同じ場面・同じ解像度の比べの画（左 = ゲーム・右 = 見本）+ 差の表（意図した差 / 直す差 → 直す差 0）+ 記憶の無い批評役（Opus）の目隠しの採点（崩した陰性対照 1 枚）→ ゲート → コミット + push → 次へ。
🔴 ゲートの全部（同じ種 8・入口・導線・網・チームの撃破・出荷・盤面 B・夜に固定・盤面 A・画素の基準の差）= 各段の最後のビルドで回す（段の途中の直しのビルドは撮った枚で確かめる）。

## 道具（tools/look/beta/hud4/）
- 包み `scripts/h4_gj.sh <札> <命令…>`（メモリの門 + ジョブの表 C:/xgear_tools/hud4/jobs.txt）→ 前景で `wait_job.py C:/xgear_tools/hud4/gj_<札>.done <ログ> 560`
- ビルド（取り込みこみ）= `h4_gj.sh build_<名> bash tools/look/beta/board/run_ready.sh build_<名> --skip-pull --no-launch --kill`（C++ だけ = `--skip-content` を足す）
- 撮る = `XGEAR_LOOKDEV_RES=1672x941 h4_gj.sh shot_<札> bash scripts/h4_shot.sh <札> <秒> "<足す命令>" <間隔>` → C:/xgear_tools/hud4/shot_<札>/m_NNN.png
  - 見本の場面 = `xgear.CCHudMock 1`・夜 = `xgear.CCSkyT 400`・自チーム青 / 赤 = `xgear.CCTeamColor 1 / 2`・役 = `xgear.CCRole 0`
  - 重さ = `xgear.CCHudSeqVar xgear.CCHud4+xgear.CCHud4Blur`・`xgear.CCHudSeqSec 15`・`xgear.CCHudSeq 1|1:1|2:...` → ue.log の [CC-HUD-SEQ-MS]（止めた場面 = `xgear.CCBots 0, xgear.CCBotPlayer 0`）
- 比べの画 `scripts/h4_cmpA.py`・並べ `h4_pair.py`・目隠しの写し `h4_blind.py`（鍵は C:/xgear_tools/hud4/blind*_key.json = 批評役に渡さない）・部品の位置 `h4_fit.py`
- 差し込み = `patches/h4_p*.py`（tp.py の形）。整える = `tools/ui/xgear_ui_prep_h4.py`（版 HUD4_VER・上げると全部作り直す）

## 進み
- [x] 段 0: 片付け（1ebf51bb）・部品の受け入れ（a88695e3）
- [x] 段 A の作り: ビルド build_h4e（コミット 809435c9 まで）= HUD4・すりガラス 1 枚（既定 2）・直し 5 つ。比べの画 img/A/A1〜A4・陰性対照 A9。差の表と ms = REPORT §1。
- [x] 段 A の批評役 3 回（最後 = 全体 7・陰性対照 3）・直し 6〜8 → REPORT §1.2
- [x] 段 A のゲート（build_h4h・全部 ✅）→ REPORT §1.4・RUNBOOK BP123〜BP128
- [x] 段 B の作り（コミット 88f46f46〜3e1ca591・最後のビルド build_h4n = 3e1ca591）: 上の層・ストアのガワ（入力 H4StoreInput + 描き DrawH4Store）・長押しの輪の材 M_CC_UI_Radial（ウィジェットの種類 10）・説明の欄の枠 = H4 の部品（H4I_store_info_panel）・状態の口・照準と射撃と右クリックの技の止め・Esc・確認部屋のキー・HUD4 のチームの色の口 `xgear.CCHud4TeamTone`（既定 0 = 今のまま・Ric が決める）。
  - 実キーのリグ `xgear.CCStoreRig 1` + 判定 `scripts/h4_store_check.py`（陰性対照 = `--neg 1〜13`）: 試合を直に始める起動 15 / 15（build_h4k・shot_Brig1）/ 🔴 本物の導線の中で 5 / 16 = **Esc でストアを閉じた同じ押しで「タイトルへ戻る？」も開いた**（入力の届く順）→ 直し 51b14a4e（ストアが食べた Esc を 3 フレーム覚える）→ 導線の中で 16 / 16（陽性対照 = 閉じた後の Esc で戻る？が出る ✅・build_h4l・`C:/xgear_tools/board/gate_flow_h4b_srig2`・導線 44 / 44 のまま）。
  - 直し: 予約中の枠のぼかし σ × 1.5 → × 0.35（部品の下見 = 品の形が暗く見える・5431d8c6）/ 予約の動きと光るは見本の場面でも描く（3e1ca591）。
  - 撮った枚（build_h4n）: 状態の一覧 `shot_Bs2`（8 秒ごと = 段 0 R の画面の見本 色 0 / 段 1 同 色 1 / 段 2 開いた状態の一覧 / 段 3 閉じた時の予約 / 段 4 段 A の見本 色 0 / 段 5 同 色 1・25 枚）・予約の動き `shot_Bfly2`（`xgear.CCStoreFlySlow 20` で 11 秒に伸ばして 1 秒ごと）。
- [x] 段 B の比べの画（`scripts/h4_cmpB.py`）・批評役 2 回（陰性対照 2・2）・直し 2 回・ゲート全部 ✅（build_h4q）→ REPORT §2・RUNBOOK BP129〜BP134
- [x] 段 C（build_h4v）: 比べの画 C1〜C8・批評役 2 回（陰性対照 2・2）・直し c2〜c6・待ちの間のストアの実キーのリグ 17 / 17・ゲート全部 ✅・重さ +0.10 ms → REPORT §3・RUNBOOK BP135〜BP138
- [x] 段 D（作戦会議）を閉じた: build_h5f・批評役 2 回（陰性対照 2・2）・直し d1〜d10・実キーのリグ 20 / 20・重さ +0.19 ms・ゲート全部 ✅ → REPORT §4・RUNBOOK BP139〜BP142
- [x] 段 E の 30 cm の戻し = 原因を名指した（REPORT §5.2・直していない）
- [x] 段 E の分身の後退を閉じた: build_h5h・監査役（破っている 0・判断できない 2 → 測って閉じた）・形 A 6 / 6 + 陰性対照・1 台 12 / 12 + 陰性対照・ゲート全部 ✅（夜に固定の fps は外の負荷の時 67〜68 → 無い時 84 / 86）→ REPORT §5
- [x] REPORT・RUNBOOK の BP（BP123〜BP143）・メモリの表 → 見張りを止める → 一言で報告して待つ
- メモリの見張り（`C:/xgear_tools/monitor/20261214_hud4`・PID 26076 / 15096）= 段 E まで動かしたまま → 終わったら止めて 2 つの PID が消えた事を確かめる（Ric 2026-12-14 再開の指示）。

## 段 B の口（確認部屋で全部の見え・どれも描くだけ）
- `xgear.CCStoreOpen 1`（R の画面）・`CCStoreSel 0〜2`・`CCStoreBal N`・`CCStoreRate N`・`CCStoreBought ビット`・`CCStoreRsv 213`・`CCStoreFund 0〜5`・`CCStoreHold 0〜1`・`CCStoreRsvNow 1〜3`（値が変わった時に予約の足し引き = 動き）・`CCStoreFlySlow N`（動きを N 倍遅く）・`CCStoreKeysPractice 0`（確認部屋のキーを練習の口へ）・`CCHudMock 2`（R の画面の見本の場面）・`CCHud4TeamTone 1`（部品の青と赤）。
- 撮る時に状態を時刻で替える = `xgear.CCHudSeqVar 口+口+…`・`xgear.CCHudSeq 値|値:値|値`（区切り = + と | と :・空の値は落ちる = 文字の口は "0" で空の並び）。

## 段 B の設計（下調べの時の記録）
- ウィジェットに「上の層」Top（HUD の字より上）= R の画面の暗い幕（#03050A 60 %）・STORE の帯・ストア・説明の欄・予約の口を Top に描く（段 C・D の画面にも使う）。NativePaint の描きを PaintList に分けて 2 回。
- 状態（手元だけ・購入の仕組みは無い）= HUD のメンバー（選んだ品と時刻・R の画面・指す品・長押しの満ちと種類・光る・予約の並び 3・飛ぶ品・基金の帯 20 秒と区切り 5）。
- 入力 = HUD が毎フレーム PlayerOwner->IsInputKeyDown（1 2 3 R G Esc 左 右）。数字タップ = 白い枠（10 秒）/ 数字 0.8 秒 = 輪 → 光る / R = 開く（1 番を選ぶ）・R / Esc = 閉じる / R の画面: マウスで指す = 白い枠・左 0.8 秒 = 自チームの色の輪 → 光る・右 0.8 秒 = 白い輪 → 弧で左下の口へ（浮く 150 ms → 550 ms）+ RESERVED #n・予約中か口の品を右 0.8 秒 = 外す / G 0.8 秒 = 基金の帯 + 20 秒・G タップ = 区切り 1 つ。
- 止める物: `XGearCCCfg::StoreOpen()` → 機体 TickAim でマウスを読まない（照準はそのまま）・TickFireInput の左（射撃）と右（右クリックの技）を止める・TickMouseCapture でカーソルを出す（GameAndUI）・GameMode の試合中の Esc（タイトルへ戻る？）を出さない。
- 確認部屋: 練習の口（1〜6・R・G）と重なる → 推し = 確認部屋でもストアのキーを優先（口 `xgear.CCStoreKeysPractice 0` で練習の口へ戻す）= GameMode の TickPracticeKeys で 1・2・3・R・G を飛ばす。
- 状態の口（確認部屋で全部の見え）= `xgear.CCStoreBal`・`CCStoreRate`・`CCStoreBought`（ビット）・`CCStoreRsv`（数字の並び）・`CCStoreFund`（−1 / 0〜5）・`CCStoreSel`・`CCStoreOpen`・見本の場面 = `xgear.CCHudMock 2`（R の画面の見本 = 950 HSH・1 番 RESERVED #1・2 番を選んで左長押し 60 %・説明の欄 = メガコンデンサ）。
- 置き場（1672 × 941 の見本）: 説明の欄 = 右・品の枠の下（x 1245〜1645・y 262〜542 = 1 倍の画素 = 2 倍の絵の 0.5 × 画面の高さ ÷ 941）/ STORE の帯 = 真ん中の上（y 285〜345）/ 予約の口 = 左下・体力の枠の上（x 55〜290・y 630〜700・RESERVE の見出し）。

## 段 C の設計（差し込みの下書き = patches/h4_c1_respawn.py + .cpp.txt・段 B のゲートの後に当てる）
- 上の層へ「ぼかし（Slate の後処理 = 先に描いた試合の画と残さない HUD を読む・σ = xgear.CCResp4Blur 11 × 高さ ÷ 1080）→ 暗い板（H4R_respawn_dark_plate・× xgear.CCResp4Plate）→ 字と輪（layout.json の座標）」を DrawLookTop の頭で描く（DrawH4Respawn）→ 残す HUD（DrawH4Top・Allies・Feed・Store）は GH4RespTop の間は上の層へ（すりガラスは板の暗さ GH4RespDim を足す）。残さない HUD（自分のパネル・技・地図・照準）は主の一覧 = ぼかしの下（見本どおりぼけて見える）。
- 動き = layout.json の motion（300 ms → 250 ms → 60 ms ずつ 220 ms → 下段・数が替わる 1.10 → 1.0 / 160 ms・下段 sine 1.6 秒 100 ↔ 35 %・出撃 250 ms ease-in）。口 = xgear.CCResp4・CCResp4BlinkSec・CCResp4BlinkMin・CCResp4Plate・CCResp4Blur・CCResp4MockRun。見本の場面 = `xgear.CCHudMock 3`（REON のジャマー・残り 7 / 10 秒・ストアは見本の場面 1）。
- 見本の場面 4 = 倒した相手が居ない（落下など・見出しは白・台は空）。撮る時の口 `xgear.CCResp4Slow N`（入り・出・数の替わり・点滅を N 倍遅く）。動きの見本 = ref/XGEAR_HUD4_respawn_motion.mp4（4.2 秒 = 待ちの間の数の替わり 8 → 7 → 6・弧が減る・下段の点滅。入りの動きは無い）= `C:/xgear_tools/hud4/mp4C/f_NNN.png`（10 コマ/秒）と遅くして撮った枚を並べる。確かめの画 = ref/XGEAR_HUD4_respawn_check.jpg（A 青・赤の敵 / B 赤・青の敵 / C 相手なし / 点滅 100 ↔ 35 %）。
- 色抜き 40 %（README の「任意」）= 入れていない。数字の光（白 30 %・12 px）= 入れていない（Slate の字にぼかしの光が無い）→ 差の表に書く。

## 段 D の設計（下調べ）
- 入口: 試合の用意 → **作戦会議**（今のロール選択の段 EStage::RoleSelect を置き換える）→ 出撃。🔴 導線のゲート（xgear_flow_check.py）と入口のゲート（xgear_entry_check.py）は段の名前「ロール選択」を読む = 新しい流れに合わせて直し、理由を書く。導線の台本（xgear.CCFlowRig 2 / 3 / 4）は数字キーでロールを選んでいる = 札のクリック + Space（準備完了）へ。
- 会議 60 秒・人が全員 準備完了（Space）で残り 5 秒・bot はいつも準備完了。ロールは被らない（人が優先・bot が譲る・人どうしは先）・時間切れ = 空き（bot 4 と役 5 = 1 つ空く）。
- キー: 1〜8 = ステッカーを選ぶ → 左クリックで置く（置いたら選びを外す）/ 左の長押し = 軌道（離すと先に矢印・始まりから 105 px にロールの印）/ 右クリック = 指した自分の物を 1 つ消す / Z = 1 つ戻す / C = 自分の物を全部 / Space = 準備完了（もう一度で取り消し）/ 札のクリック = ロール / Esc = 試合の用意へ戻る。
- 盤面の画 = 盤面の定義の框「top」（data/cc_halo_b.txt = 高さ 900 m・真下・平行投影 860 m）を框のリグで正方形に撮る → UI の部品へ（自チームの出撃を下 = チーム B は 180° 回して描く）。盤面の名前（text/ の map_*）= 出撃・門・コア・中州の座標を画へ写した所。
- 網: 線（間引き = 6 px 以上動いた時・1 秒 20 回まで・1 人 12 本 × 200 点）・ステッカー（1 人 8 個）・ポインター（押していなくても見える）= 自チームの人だけへ（bot は描かない）。帯域を測って決める（rules.online の案から）。網の変更 = 道具 → 監査役 → ゲート（docs/86 §10）。
