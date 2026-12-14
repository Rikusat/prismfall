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
- [ ] 段 B（設計は下）
- [ ] 段 C・段 D・段 E・REPORT・RUNBOOK の BP・一言で報告して待つ

## 段 B の設計（下調べ済み・まだ書いていない）
- ウィジェットに「上の層」Top（HUD の字より上）= R の画面の暗い幕（#03050A 60 %）・STORE の帯・ストア・説明の欄・予約の口を Top に描く（段 C・D の画面にも使う）。NativePaint の描きを PaintList に分けて 2 回。
- 状態（手元だけ・購入の仕組みは無い）= HUD のメンバー（選んだ品と時刻・R の画面・指す品・長押しの満ちと種類・光る・予約の並び 3・飛ぶ品・基金の帯 20 秒と区切り 5）。
- 入力 = HUD が毎フレーム PlayerOwner->IsInputKeyDown（1 2 3 R G Esc 左 右）。数字タップ = 白い枠（10 秒）/ 数字 0.8 秒 = 輪 → 光る / R = 開く（1 番を選ぶ）・R / Esc = 閉じる / R の画面: マウスで指す = 白い枠・左 0.8 秒 = 自チームの色の輪 → 光る・右 0.8 秒 = 白い輪 → 弧で左下の口へ（浮く 150 ms → 550 ms）+ RESERVED #n・予約中か口の品を右 0.8 秒 = 外す / G 0.8 秒 = 基金の帯 + 20 秒・G タップ = 区切り 1 つ。
- 止める物: `XGearCCCfg::StoreOpen()` → 機体 TickAim でマウスを読まない（照準はそのまま）・TickFireInput の左（射撃）と右（右クリックの技）を止める・TickMouseCapture でカーソルを出す（GameAndUI）・GameMode の試合中の Esc（タイトルへ戻る？）を出さない。
- 確認部屋: 練習の口（1〜6・R・G）と重なる → 推し = 確認部屋でもストアのキーを優先（口 `xgear.CCStoreKeysPractice 0` で練習の口へ戻す）= GameMode の TickPracticeKeys で 1・2・3・R・G を飛ばす。
- 状態の口（確認部屋で全部の見え）= `xgear.CCStoreBal`・`CCStoreRate`・`CCStoreBought`（ビット）・`CCStoreRsv`（数字の並び）・`CCStoreFund`（−1 / 0〜5）・`CCStoreSel`・`CCStoreOpen`・見本の場面 = `xgear.CCHudMock 2`（R の画面の見本 = 950 HSH・1 番 RESERVED #1・2 番を選んで左長押し 60 %・説明の欄 = メガコンデンサ）。
- 置き場（1672 × 941 の見本）: 説明の欄 = 右・品の枠の下（x 1245〜1645・y 262〜542 = 1 倍の画素 = 2 倍の絵の 0.5 × 画面の高さ ÷ 941）/ STORE の帯 = 真ん中の上（y 285〜345）/ 予約の口 = 左下・体力の枠の上（x 55〜290・y 630〜700・RESERVE の見出し）。
