# F-1 ソロフィールド — Ric 実機確認手順（docs/16 / build tag **v8.0**）

## 🔴 v8（動画準拠ルック 2026-08-16）— 最新。検収 =「動画に近づいたか」の体感のみ

**`py -3 tools/xgear_ready.py` だけ**。見るべき点（詳細 = docs/21・比較画像 = `assets/preview/F1/target_compare/`）:

| 変更 | 見るべき点 |
|------|-----------|
| 鏡面床 + アンダーグロー + 光軌跡 | 床に結晶・門・**自分の青い軌跡**が映るか。走ると軌跡が伸び、止まると消える |
| 執行 = 結晶片の雲 | 執行/PE 撃破で**結晶片が舞って滞留**するか（旧デバッグ球は F1 の時だけ） |
| キルカメラ | PE を倒した瞬間・視線が 2 秒だけ死へ寄って戻るか（操作は奪われない） |
| ネームプレート | 敵機=赤 ENEMY X-GEAR / PE=橙+HP バー / Guardian=紫 |
| HUD 極小化 | 既定 = バー3本+SESSION+警告のみ。**F1 でデバッグ HUD**（旧表示）に戻せる |
| 世界観 +20 スロット | 回廊の**発光する環状門**（ハブ→各管轄）/ 多層タワー / 細長尖塔 |
| 戻すノブ | 全部まとめて `xgear.VisualV8 0`（F2 コンソール）→ v7.1 の見た目へ |

⚠ 8刃機体の裁定材料 = docs/21 §6（発注するかの判断。実装は「残像・軌跡で寄せる」案B が先行済み）。

---

## 🔴 v7.1（Ric 実走 第1回の報告対応 2026-08-16）— 手順は 1 コマンドに集約済み

**`py -3 tools/xgear_ready.py` だけ**（pull→コピー→ビルド→02/07/09→XGear_F1 起動。
処理中は 30 秒ごとに生存表示が出る = 沈黙して見えてもハングではない。所要秒も出る）。

| 変更 | 見るべき点 |
|------|-----------|
| **明度 v3**（不具合14） | 地形と敵の輪郭が読めるか。暗すぎ/明るすぎは **F2 → `xgear.ExposureEV 1.5`** 等で当たりを付けて口頭報告（既定 EV 1.0。数字だけ言ってもらえれば CFG に反映） |
| **Shift = 持続ブースト**（設計変更1） | 押している間ずっと速い（HUD `>> BOOST`・上限 ×1.15）。Energy 切れで自然減速。Ctrl+Shift のチャージ加速は廃止 |
| **重撃 = 一撃執行**（設計変更2） | 管轄で Guardian の赤い予告円を食らうと**即死**（B-3 演出 → 復帰）。理不尽に感じたら **F2 → `xgear.GuardianOneShot 0`** で旧 250 ダメに戻して比較可 |
| **セッション 300s + 終了画面**（不具合16） | SESSION 0s → サマリ表示 → **Enter = もう1回 / Esc = 終了**（すぐ見たい時は F2 → `xgear.SessionSec 30`） |
| HUD | build tag **v7.1** / 操作説明行が v2 実キー表記 / F2 = ゲーム内コンソール |

---

## 🔴 v6.1（差し戻し対応 2026-08-16）— 再実行前にここを読む

- **Guardian 3体を再構成**: A=WARDEN / B=CORE_KEEPER / **C=SEN_VOID_LANCER**（04_32_03・9.0m 新規 conform）。
  旧 SHARD_HOUND は PE へ再整理（MON_SHARD_HOUND 改名・再 conform 2.0m 提案中・F-1 非配置）。
- **不具合8**: a′ 導入（floor 中は実効閾値 0.35）→ 床張り付きが失速圏に入る。
- **不具合12**: 管轄 aggro を「巣との距離のみ」に修正 — **3体とも侵入で反応**する。
  検収 = `[WARDEN] ACTIVE ... nest=(x,y)` と 07 の `[07] Guardian ... nest=(x,y)` の座標一致 +
  2秒ごとの `[WARDEN] dbg 自機→巣=...` 行。
- **不具合11**: 地形コリジョン = complex-as-simple（07 が自動設定）→ **全域走行で機体が常時視認できること**が検収。
- **不具合9**: F-1 のサマリは **F1-1〜F1-6**（VSlice の L-1〜L-8 は出ない）。V-0 番人警告は V-0 マップ限定化。
- **不具合10**: 空を再設計（白雲撤去・夜紫・霧・ブルーム）+ MEGA_SPIRE / NEST_PILLAR（141 スロット）。
- 再実行手順: pull → コピー → ビルド（**v6.1**）→ **02 再実行**（LANCER 取り込み）→ **07 再実行**（冪等）→ PIE。

## 手順（git pull 後）

1. **コピー**: `tools\ue\cpp_src\XGear\` → `C:\UE\XGear5\Source\XGear5\XGear\` 上書き
   （新規: XGearF1GameMode。更新: XGearTuning / XGearWarden / XGearShowcaseActor / XGearPawn / XGearVSGameMode）。
2. **ビルド**: Build.bat（✅ `Build succeeded` → HUD タグ **v6.2 (2026-08-17a)** が検収）。
3. **02 再実行**（冪等）: `SEN_CORE_KEEPER` / `SEN_VOID_LANCER` を UE へインポート
   （ログの体ごと3行 OK を確認。MON_SHARD_HOUND も取り込まれるが F-1 では未配置 = 再 conform 裁定待ち）。
4. **07 実行**: Tools > Execute Python Script → `tools\ue\07_build_field.py`
   → `/Game/XGear/Maps/XGear_F1` 生成・保存。✅ END「正常終了」+ **カウント検証が全 OK**
   （slot 8カテゴリ / guardians 3/3。NG 行があれば貼り付け）。
5. **PIE**（Standalone・1人 — 自動設定済み）。

## 見るべき点（PIE チェックリスト）

| # | 確認 | 期待 |
|---|------|------|
| 1 | 起動ログ | `XGearF1GameMode ACTIVE roamBots=6` / `[WARDEN] ACTIVE ×3（territorial=true jurisdictionR=70）` / `[VS] XGearPawn ACTIVE bVSMode=true` |
| 2 | **ゾーン識別**（クオリティゲート） | 中立紫のハブから見回して、**琥珀金 / シアン / マゼンタ**の3方向が色で読めること（境界ポスト48本×3 + 鉱石プロキシ + 巣コアの発光） |
| 3 | 管轄の圧 | 管轄に入る → Guardian が**非失速でも** DETECT（ビーム）→ 追跡 → **重撃 250 + 大ノックバック**（死なない = floor で生存）→ 削られて失速すると**執行** |
| 4 | 境界ダンス | 追われながら境界ポストの外へ出る → Guardian が**追跡をやめ帰還**すること（釣り出しの土台） |
| 5 | 価値勾配 | 巣に近いほどクリスタル・上位エネミー（TITAN は巣のそば）。撃破でクリスタル drop・45s 再出現 |
| 6 | ソロ機体 | 中立を徘徊する AI 機体 6 体（クラッシュ可能） |
| 7 | **frame** | HUD `frame=` ≤16.7ms（Guardian 3体 Nanite 込み。**2回目以降の PIE** で計測 = PSO 後） |
| 8 | NaNResets | 0 のまま（Guardian 3体の操舵積分下 = ゲート実効） |

**スクショ**: ①中立ハブから3管轄方向のパノラマ（ゾーン識別の証拠） ②任意管轄の巣付近
（Guardian + コア + 勾配） ③HUD 込みの frame 値。→ CC へ。

## 報告テンプレ（貼り付け1回で判定できる形 / 並行整備 2-3）

```
【F-1 実測報告】ビルドタグ: v6.x / プレイ時間: 約 N 分
1) 最終の [F1] 中間サマリを丸ごと（F1-1〜F1-6 + 参考帯の行まで）
2) 検収チェック8点の ○×（NG は該当ログ行を添付）
3) スクショ3枚（パノラマ / 巣 / HUD frame）
4) 体感メモ: 管轄の圧・境界ダンスの手応え・ゾーン色の読みやすさ（自由記述）
```

## スロット差し替え（発注後）

- 発注 = **docs/17_F1_OrderSheet.md**（21 モデルで 141 スロットが埋まる）。
- 届いたら raw → CC が conform → `assets/f1_final/` → `08_swap_f1_slots.py`
  （**DRY_RUN=True で計画確認 → False で本実行**・冪等）。

## 実装の構造（レビュー用）

- 管轄 Guardian = `bTerritorial`（**既定 false = XGear_VSlice の挙動は完全不変**）。
  執行は VULNERABLE のみ（§2b 不変）・重撃は floor で必ず生存 → **死の経路は執行のみを維持**（docs/16 §3.2）。
- 全値 CFG: `XGearTuning.h` F1 節 + 各スクリプト冒頭（f1_terrain / f1_slots / 07 は同値ミラー）。
- スロット SSOT = `data/f1_slot_manifest.json`（決定論生成・2回実行一致を検証済み）。
