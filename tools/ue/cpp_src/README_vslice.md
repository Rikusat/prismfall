# 縦切り V1 — 実行・計測手順（docs/15 / Ric 承認済み・build tag **v5.4**）

> v5.4 = v5.3 + 蟲毒原理の判定区分行（最終サマリに a/b の質問を自動出力。機能は v5.3 と同一）。

## 🔴 v5.3（2026-08-16c）— 第2回対応: プレイヤーを削る圧（数式は不変・敵構成 CFG のみ）

第2回の L-1=0 はダメージ非対称（与8/被2）が原因。構成を変更:

| 敵 | 構成 | 狙い |
|----|------|------|
| 弱ダミー×3 | RPMn **0.75**（旧 ~0.5） | 巡航のままの正面では僅差負け（≈36 HP）。側面を取れば勝てる |
| 強ダミー×2 | RPMn **0.95**・HP 400・Edge 1.2 | **正面はスピンアップでも勝てない**（P=1.14 相当）→ 側背面/逆回転を取る動機。失敗 ≈70 HP |
| **追尾機×2** | XGearPawn + BotBrain 追跡モード・Cruise 0.85（**C++ が自動スポーン** — 06 実行不要側） | 静的ダミーと交戦中に側背面を取ってくる（≈90〜119 HP）。追尾圧で自然回復も抑制 |

期待被ダメ試算: 5〜9 発 ≈ 400〜800 HP/5分（詳細 docs/15 §5b）→ L-1/L-2 帯内が現実的。
CFG ノブ = `XGearTuning.h` の `VSDummyRpmnWeak/Strong・VSDummyHealthStrong・VSDummyEdgeStrong・VSChaserCount・VSChaserCruise`。
🔴 不変: ClashPower 数式 / k_hp / pvp_damage_floor / **WardenChaseMps**（L-6 のデータが取れてから）。
軽微修正: [CLASH] 接触検知の Pickup ノイズ解消（クエリから WorldDynamic 除外 + 対象クラス限定）。

**再実行**: コピー → ビルド → **06 v2 を再実行**（ダミー構成が変わるため必須・冪等）→ PIE。
検収: HUD タグ **v5.3** / `[VS] 追尾機 2 体スポーン` ログ / 追尾機がプレイヤーへ寄ってくる /
Pickup への接触検知ログが出ない。→ 5分再測 → 最終サマリ貼り付け。

## 🔴 v5.1/v5.2 — クラッシュ計測不整合の修正。再ビルド後、まずこの検収から

第1回の L-3=0 は**接触判定の境界バグ**（判定円の接触距離 = 物理ブロック停止距離 → 重ならない）。
v5.1 = クエリ半径に接触マージン +0.15 m + 静止接触のオーバーラップ検知 + 5段の段階ログ。

**検収条件（Ric 指定）**: ダミーに**1回ぶつかれば**、Output Log に
1. `[CLASH] 接触検知 other=VS_DUMMY_... dist=... bVSMode=true`
2. `CLASH ... P=... D=...`（算出）
3. `[DMG] 適用 actor=... HP 1000 → ...`（**HUD の HP も減る**）
4. `[LOOP] t=... event=CLASH n=1`
が揃って出ること。起動時には `[VS] XGearPawn ACTIVE bVSMode=true map=...XGear_VSlice` を確認
（**bVSMode=false ならその行を貼り付け** — ゲート不良の証拠になる）。HUD タグ = **v5.2 (2026-08-16b)**。

## 手順（git pull 後）

1. **コピー**: `tools\ue\cpp_src\XGear\` の中身を `C:\UE\XGear5\Source\XGear5\XGear\` へ上書きコピー
   （新規: XGearWarden / XGearPickup / XGearVSGameMode。更新: XGearPawn / XGearClashDummy / XGearTuning）。
2. **ビルド**: エディタを閉じて Build.bat（D-1 と同じコマンド）。✅ `Build succeeded`。
3. **02 再実行**（未実施なら）: SEN_CRUSHER_WARDEN を UE へインポート（冪等）。
4. **06 実行**: Tools > Execute Python Script → `tools\ue\06_build_vslice.py`
   （⚠ `M_XGear_Grid` が無い環境では 04 を先に1回実行）。
   ✅ END バナー「正常終了・保存済み」。
5. **PIE**（▶ / Standalone・1人 — 06 が自動設定）。
   ✅ 検収: Output Log に `=== XGearVSGameMode ACTIVE ===` / HUD 最下行タグ = **v5 (2026-08-15f VSlice)**。

## プレイ（5分セッション・自動計測）

- 操作は D-1 と同じ（WASD / Shift スピンアップ / Ctrl ブレーキ / Space ダッシュ / Q 反転）。
- ループ: ダミーにクラッシュ → HP が削れる（**クラッシュだけでは死なない** = pvp_damage_floor）→
  Cruise_eff が下がる → RPMn < 0.30 が 3 秒で **VULNERABLE**（HUD 赤警告 + スイープ円オレンジ）→
  WARDEN が索敵ビーム → 追跡 → **振り上げ 1.2 秒（赤シリンダ = 回避窓）** → 命中で執行 →
  シャード散布 → 南のスポーンへ復帰（無敵 5 秒）。クリスタル（球）で HP/Energy/RPM 回復。
- **300 秒経過で最終サマリが自動出力される** → `===== [LOOP] 最終サマリ` から但し書きまで**丸ごと CC へ**。
  60 秒ごとの中間サマリ・各イベントの `[LOOP]` 行もそのまま残してよい（多いほど良い）。

## 判定の運用（Ric 裁定の自動化）

- **裁定1**: L-1（執行ループ）が 2〜4 回の帯外なら、最終サマリが**「面白さの判定は行わない。テンポ調整が先」**を
  自動表示する。調整ノブ = ダミー数/配置密度（06 の CFG）・クリスタル数・DummyHealth。
- **裁定3**: L-6（逃走成功率）が 40〜60% の帯外なら、**「WardenChaseMps を先に調整」**を自動表示する。
  調整箇所 = `XGearTuning.h` の `WardenChaseMps`（🔴 調整枠。現 10 m/s）→ 再ビルドのみ（レベル再構築不要）。
- **L-8**: 逃走に関する所見はすべて「**地形圧（slope_accel）不在に起因する可能性**」の但し書きつき —
  最終サマリが但し書き行を自動出力する。
- L-1 と L-6 が帯に入った状態で、Ric が「もう1回やりたいか」を判定する。

## 縦切りでの既知の割り切り

- CORE_EXPOSED 反撃・EXECRATOR・ビーム・PvP・ネット同期はスコープ外（docs/15 §2）。
- WARDEN のハンマーモーションは予告表示（赤シリンダ）による簡易表現（造形アニメは本実装で）。
- クリスタル/シャードはエンジン球（アセットスコープを 2 体に固定するため）。
- ⚠ v5 で HP が実変数化されたため、README_cpp_setup の値域検証レシピ④（擬似 HPn 編集）は廃止。
