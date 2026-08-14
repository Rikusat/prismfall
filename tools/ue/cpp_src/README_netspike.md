# D-3 — 40体 replication 帯域実測（手順書）

> 判定基準は **測定前に `docs/04` P0 に固定済み**（Ric 確定 2026-08-14）:
> **合格 ≤100 KB/s（PL 0% 安定） / 要最適化 100〜300 / 設計見直し >300（最適化後も）**。
> 主指標 = **クライアント窓の `stat net` の In (KB/s)**。

## 1. 配置とビルド

1. UE エディタを閉じる（docs/13 §4b）。
2. `tools\ue\cpp_src\XGear\` の中身を `C:\UE\XGear5\Source\XGear5\XGear\` へ**上書きコピー**
   （更新: XGearPawn / XGearMovementComponent。新規: XGearBotBrain / XGearNetGameMode）。
   ⚠ Build.cs の編集は**不要**（AIModule 非依存で作ってある）。
3. `.uproject` 右クリック → Generate Visual Studio project files → `.sln` を開き
   **Development Editor / Win64** でビルド（D-1 と同じ。エラーは赤い行を丸ごと CC へ）。

## 2. レベル設営

1. File > New Level > **Basic** → `/Game/XGear/Maps/XGear_NetSpike` として保存。
2. World Settings > **GameMode Override = XGearNetGameMode**。
3. 床が狭ければ Floor を選択してスケールを (60, 60, 1) 程度に（アリーナ半径 25 m を覆う）。

## 3. 実行方法（PIE の Listen Server + Client）

1. ツールバー ▶ の右の「⋮」→ **Net Mode = Play As Listen Server** / **Number of Players = 2**。
2. ▶ で開始 → **窓が2つ**開く（1つ目 = サーバ + 自機 / 2つ目 = クライアント）。
   - ✅ 確認ポイント: どちらの窓にも円盤の機体が約40体うろつく。
     Output Log に `XGearNetGameMode: spawned 40/40 bots` が出る。
3. **クライアント窓**をクリックしてから `@` または `~` でコンソール → `stat net` と `stat unit`。
   **サーバ窓**でも `stat unit`（サーバ CPU の指標）。
4. 各条件 **約60秒**観察し、`stat net` の **In (KB/s)・In pps・PL（パケットロス）** の
   代表値（安定時の中央値付近）をメモ + スクショ1枚。

⚠ **クライアント窓の自機は操作しない**こと（D-3 は入力 RPC 未実装のため、クライアント操作は
サーバと同期しない。操作するのはサーバ窓のみ。計測はクライアント窓の受信で行う）。

## 3b. 🔴 v2（2026-08-14 NaN 事故対応）— 再ビルド→再測定の手順

初回測定で「`InverseFast() NIL matrix` 連発 + bot 消滅（57→17体）+ RAM 警告」が発生した。
原因 = **ヒッチで dt が跳ねると高度 PD（陽的積分）が発散 → 速度・座標が inf/NaN → 世界外落下で
エンジンが bot を破棄**する連鎖（RAM 不足 → ヒッチ → 発散、の同根事故）。v2 の修正:

- 積分を半陰的に変更（どんな dt でも符号反転しない）+ dt 上限 1/30 + 高度誤差クランプ ±5 m
- 速度の絶対上限 25 m/s（最終防壁）
- NaN/逸脱の検知 → ログ + 中央へ復帰（`XGearMovement: NaN/逸脱を検知しリセット` 行）
- `FellOutOfWorld` を破棄→復帰に変更（**40体の分母を維持** — 減ると計測が無効になる）
- bot の動的影を停止（GPU/メモリ節約）

**再測定手順**: エディタを閉じる → `XGear\` を上書きコピー → VS でビルド → 測定へ。
- ✅ 確認ポイント1: 5分回してもアウトライナのアクタ数が**減らない**こと（減った時代の計測は無効）。
- ✅ 確認ポイント2: `NaN/逸脱を検知` / `FellOutOfWorld → 復帰` の**警告行が出ないこと**
  （出る場合は回数と actor 名を CC へ — ガードは効いているが根本原因が別にある証拠になる）。

## 3c. 🔴 v3（2026-08-15 時間差 NaN 再発対応）— 必ずこの節の設定をしてから再測定

再発の観察（数分後に発症 / 実行マップが Lvl_ThirdPerson / クライアント Pawn スポーン失敗）から、
複合原因と判断して4系統を修正した:

1. **リセットの重ね置き（v2 の欠陥）**: NaN/落下復帰が全機を同一点 (0,0,150) に置いていた。
   **完全同心のカプセル同士は接触法線が定義できず NaN を再生産**する（発症後に「噴出」する説明）。
   → 個体ごとに 6〜12 m のリングへ分散復帰。
2. **bot の物理押し合いを廃止**（Pawn 応答 = Overlap）: 貫入デペネの NaN 源と
   「bot の山が PlayerStart を塞ぐ」問題を同時に断つ。クラッシュ検出（オブジェクト型クエリ）は不変。
3. **見た目回転を絶対角管理に変更**: AddLocalRotation の四元数乗算を数十万回累積する構造を排除
   （時間差劣化の候補経路 A-4 の根絶）。微小速度のフラッシュも追加（A-1 の遮断）。
4. **プレイヤースポーンの AlwaysSpawn 化**: PlayerStart が塞がっていても必ず湧く（位置は自動調整）。

### 🔴 C: マップが Lvl_ThirdPerson で走る問題（設定手順）

- 原因の本命: Net Mode が **Play As Client** になっていた場合、内部の専用サーバが
  **Project Settings の Server Default Map**（既定 = Lvl_ThirdPerson）で起動し、Join 先がそちらになる。
- 対処（全部やる）:
  1. Play ドロップダウン ⋮ → **Net Mode = Play As Listen Server**（Play As Client にしない）
  2. Project Settings > **Maps & Modes**: Editor Startup Map / **Game Default Map** /
     （Advanced 内）**Server Default Map** を**すべて `XGear_NetSpike`** に変更
  3. ✅ 検収: 実行中の HUD 最下行 `map=` が **XGear_NetSpike** であることを毎回確認
     （UEDPIE_ プレフィクスは PIE の正常な付加）

### 🔴 B: PlayerStart の配置

- `XGear_NetSpike` レベルに **PlayerStart を bot リングの外**（例 X=0, Y=−2000, Z=100 = 南 20 m）に置く。
- 2人目のスポーンは GameMode 側で AlwaysSpawn 化済み（v3）。それでも重なった場合は自動でずれて湧く。

### 🔴 D: 実行バイナリの確認（毎回）

- 起動ログに1行: `=== XGear cpp v3 (2026-08-15a) === map=...`（Output Log で "XGear cpp" を検索）
- HUD 最下行にも同じタグ + `NaNResets=N` を常時表示。**このタグが v3 でなければ古いバイナリ**。
- ✅ 検収（v3 の妥当性チェック・従来の2点に追加）: **`NaNResets=0` のまま5分**経過すること。
  0 でない場合はその数値と Output Log の `NaN/逸脱を検知` 行（actor 名・座標つき）を CC へ —
  ガードで計測は継続できるが、残存する根本原因の特定材料になる。

### メモリ・負荷対策（GTX 1660 SUPER / エディタ + PIE 2窓の推奨設定）

1. Editor Preferences > Play > **New Window Size = 640×360**（両窓とも小さく。帯域測定に解像度は無関係）
2. PIE 中はエディタのビューポートの **Realtime をオフ**（ビューポート左上メニュー > Realtime のチェックを外す）
3. どちらかの窓のコンソールで: `r.ScreenPercentage 50` / `sg.ShadowQuality 0` / `sg.GlobalIlluminationQuality 0`
4. 他のアプリ（ブラウザ等）を閉じる。Content Browser のフォルダは軽い場所を開いておく
5. それでも RAM 警告が出る場合はその旨を報告に書く（測定値は有効 — 帯域はシリアライズ量なので
   描画負荷と独立。fps 欄だけ「メモリ制約下」と注記）

## 4. 計測マトリクス（コンソール変数で切替・再ビルド不要）

変数はどちらの窓のコンソールでも設定可（サーバ窓推奨）。**NumBots だけは PIE 入り直しが必要**。

| ケース | 設定 | bot パターン（記録用） |
|--------|------|----------------------|
| **A 基準** | 既定のまま（40体 / `xgear.RpmSyncMode 1` / `xgear.NetHz 30`） | ランダム徘徊 + ランダム スピンアップ/ブレーキ |
| **B 対照** | `xgear.RpmSyncMode 0` | 同上（シード固定なので A と同一挙動） |
| **C 低頻度** | `xgear.RpmSyncMode 1` + `xgear.NetHz 15` | 同上 |
| **D 余力** | `xgear.NumBots 60` → **PIE 入り直し** | 同上（60体） |
| **E 最悪** | 40体 + `xgear.RpmSyncMode 1` + `xgear.BotWorstCase 1` | 🔴 **全員が常時スピンアップ⇄ブレーキ交互**（Ric 指定の最悪ケース） |
| F 参考（任意） | E の設定 + `xgear.RpmSyncMode 0` | 最悪ケース × 連続同期（方式差の上限を見る） |

> E/F の bot は Energy を毎 Tick 満タンに戻す**計測専用チート**で動く（枯渇すると RPMn の
> 変化が止まり最悪ケースにならないため）。**ゲーム仕様ではない**ので報告にもその旨を書く。

## 5. 報告テンプレ（🔴 Ric 指定の記録義務 — 必ず全項目埋める）

```
【D-3 実測報告】
測定環境: 同一PC内 PIE（Listen+Client / ループバック）
　⚠ ループバックのため、実測 KB/s は転送量の実態だが、遅延・損失は参考値にならない
　⚠ 同一プロセス2窓のため CPU/fps は競合で悲観側に出る（本番より悪い値 = 安全側）
PC スペック: （CPU / RAM / GPU）

| ケース | bots | SyncMode | NetHz | botパターン | In KB/s | In pps | PL% | client fps | server fps |
| A 基準 | 40 | 1 | 30 | ランダム徘徊+ランダム回転 | | | | | |
| B 対照 | 40 | 0 | 30 | 同上(同一シード) | | | | | |
| C 低頻度 | 40 | 1 | 15 | 同上 | | | | | |
| D 余力 | 60 | 1 | 30 | 同上 | | | | | |
| E 最悪 | 40 | 1 | 30 | 全員常時スピンアップ⇄ブレーキ(Energyチート) | | | | | |

判定（docs/04 基準）: 合格 / 要最適化 / 設計見直し のどれに落ちたか + A−B 差（変化時のみ方式の効き）
所感: bot の見た目（他機体の動き・回転）がガクつかないか（補間の成立）
```

## 6. 実装の中身（レビュー用の要点）

- **RPMn 変化時のみ+補間**（`XGearPawn`）: サーバは RPMn を **uint8 量子化（1/127）**して保持。
  比較レプリケーションは値が変わった時だけ送るため、**量子化 = 変化頻度を落とす = 変化時のみ送信**
  （設計にあった Push Model は NetCore 依存の手作業を消すため不採用 — 帯域結果は同じ、比較コストは無視できる量）。
  クライアントは OnRep で受けた目標値へ
  `FInterpTo`（`xgear.RpmInterpSpeed` 4.0）し、**表示・見た目回転にのみ**使う（判定はサーバ = §2.0 不変）。
  `spin_dir` も同梱（§2.3 レプリケート必須・反転時のみ変化）。
- **対照群**: `xgear.RpmSyncMode 0` で生 float を毎 Tick 書き込み（ほぼ毎更新送信）。
- **移動同期**: 標準 ReplicatedMovement + クライアント側 dead reckoning
  （受信速度で外挿。FloatingPawnMovement 系はエンジン平滑化がないため最小補間を自前実装）。
- **bot**: `UXGearBotBrain`（サーバ側のみ）。設計の AAIController 案から変更 —
  AIModule 依存を Build.cs に足す手作業を消すため（挙動は同一）。シード固定で A/B 比較可能。
- クラッシュ解決と DrawDebug はプレイヤー機のみ（bot 間実行は計測ノイズ = 設計 §5 どおり）。
