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
