# cpp_src — D-1 カプセルスイープ判定プロトタイプ（P2 技術スパイク）

> **単一真実源はこのリポジトリ側**（`tools/ue/cpp_src/XGear/`）。UE 側リポジトリ（xgear-ue）が
> 未整備のため、当面「ここからコピーして配置」方式。UE 側でコードを直接直したくなったら
> **止まって CC に報告**（両方に同じ修正を入れる）。

## ファイル一覧（6ファイル・全部で1機能）

| ファイル | 中身 |
|---------|------|
| `XGear/XGearTuning.h` | docs/02 §9 の定数（確定値と暫定値を区別して記載）。**調整はここだけ触る** |
| `XGear/XGearPawn.h/.cpp` | 機体 Pawn: スイープ円カプセル + 見た目回転 + 65°カメラ + 入力 + RPMn/Energy + クラッシュ解決 |
| `XGear/XGearMovementComponent.h/.cpp` | FloatingPawnMovement 拡張: 推力 → hover_drag 減衰 → 高度 PD（0.15 m 浮遊） |
| `XGear/XGearClashDummy.h/.cpp` | 静止ダミー円柱（擬似 RPMn/Mass/Edge/SpinDir をエディタで編集可） |
| `XGear/XGearGameMode.h/.cpp` | DefaultPawn を XGearPawn にするだけの GameMode |

## 手順1 — 配置（エディタは閉じた状態で）

1. **UE エディタを完全に閉じる**（🔴 docs/13 §4b: 開いたままだと後段が失敗する）。
2. `C:\UE\XGear5\Source\` を開き、**フォルダ名を確認**する。
   - `Source\XGear5\` があるはず（中に `XGear5.Build.cs`）。
   - ✅ 確認ポイント: `.Build.cs` のファイル名 = **モジュール名**。
   - ⚠ もし `XGear5` **以外**の名前（例 `XGear`）だったら、コピー後に4つの `.h` の
     `XGEAR5_API` を `<モジュール名大文字>_API`（例 `XGEAR_API`）に一括置換すること。
3. `tools\ue\cpp_src\XGear\` フォルダごと `C:\UE\XGear5\Source\XGear5\` の中へコピー。
   → `C:\UE\XGear5\Source\XGear5\XGear\XGearPawn.cpp` などになる。

## 手順2 — ビルド（初回は Visual Studio で。Live Coding は使わない）

> ⚠ **新規ファイルの追加は Live Coding（Ctrl+Alt+F11）では反映されない**。初回は必ず VS でフルビルド。

1. `C:\UE\XGear5\XGear5.uproject` を**右クリック → Generate Visual Studio project files**。
   - この項目が出ない場合: 右クリック → その他のオプションを表示（Windows 11）。
   - ✅ 確認ポイント: 同じフォルダに `XGear5.sln` ができる（更新される）。
2. `XGear5.sln` をダブルクリック（Visual Studio 2022 が開く）。
   - ⚠ VS が無い/開けない場合: Visual Studio Installer で **「C++ によるゲーム開発」ワークロード**を
     追加インストール（UE 5.7 のプロジェクト作成が通っていれば入っているはず）。
3. 上部ツールバーの構成が **`Development Editor`** / **`Win64`** になっているか確認（既定でそのはず）。
4. メニュー **ビルド > ソリューションのビルド**（Ctrl+Shift+B）。初回は数分かかる。
   - ✅ 確認ポイント: 出力ウィンドウ末尾が `1 正常終了` / `Build succeeded`。
   - 🔴 エラーが出たら**出力ウィンドウの赤い行を丸ごと CC へ**（自分で直そうとしなくてよい）。

## 手順3 — レベル設営（エディタで）

1. `XGear5.uproject` をダブルクリックしてエディタ起動。
2. **File > New Level > Basic**（床と光があるやつ）。`/Game/XGear/Maps/XGear_ClashSpike` として保存。
3. **Window > World Settings** → **GameMode Override = XGearGameMode**。
   - ✅ 確認ポイント: 同パネルの Default Pawn Class が自動で `XGearPawn` になる。
4. Place Actors パネル（Window > Place Actors）の検索で `XGearClashDummy` を探して床に1体置く。
   - ✅ 確認ポイント: 白い円柱が出る。Details に `XGear` カテゴリ（FakeRPMn 等）が見える。
5. （2機テスト時）同様に `XGearPawn` を検索して1体置く。**何もしなくてよい**（非操作機は巡航状態で待機）。
6. **PlayerStart** をダミーから 5〜10 m 離れた位置に置く（無ければ Place Actors から）。

## 手順4 — プレイと検証（PIE = 上部の ▶）

**操作**: WASD 移動 / マウス = カメラヨー / **Shift スピンアップ** / **Ctrl ブレーキ（急旋回）** /
Space ダッシュ / **Q 回転方向反転**（Energy 20・RPMn −0.30・CD 2 s）

画面左上に RPMn / Cruise_eff / Energy / 速度 / スイープ半径 / 直近クラッシュが常時出る。
足元の**シアンの円 = スイープ円**（クラッシュ判定そのもの）。ヒット時は赤くフラッシュ。

### 報告してほしい実測（Ric 指定の4点 + α）

| # | 項目 | 測り方 |
|---|------|--------|
| 1 | **60fps で回るか** | コンソール（@キー or `~`）で `stat fps` と `stat unit`。①自機+ダミー ②自機+2機目の XGearPawn で数値をメモ |
| 2 | **hover_drag の操作感** | WASD を離してからの滑走距離の体感。「滑りすぎ/止まりすぎ」を一言で（現行 1.4/s） |
| 3 | **見た目回転と判定の分離** | 円盤の回転速度と判定に関係がないこと（Shift 押下中でも判定は円のまま）に違和感がないか |
| 4 | **ClashPower の値域** | 下の「値域検証レシピ」を実施し、画面の `P=… Δ=…` を読む（ログにも全因子が出る） |
| 5 | クラッシュの手応え | ノックバックの滑り（§1c.2「よく滑る」）が気持ちよいか |

### 値域検証レシピ（docs/02 §2.1: Δ ∈ [0, 2.4] の確認）

1. **標準ケース**: ダミー既定値（RPMn 0.5）のまま、Shift で RPMn 1.0 にして側面から接触
   → 期待値: 自分 P ≈ **0.93**（=1.0×(1.0/1.4)×1.3×1.0×1.0…同回転なら ×0.85 で ≈0.79）
2. **理論上限ケース**: 自機 Pawn の Details で MassRel=1.4 / EdgeSharpness=1.2、
   ダミーの FakeRPMn=0 / SpinDir を自機と逆に設定 → RPMn 1.0 で**ダミーの背面**から接触
   → 期待値: Δ ≈ **2.40**（= 1.0 × 1.0 × 1.6 × 1.2 × 1.25 = 理論上限ちょうど）
3. **回転方向の読み合い**: Q で反転してから同じ接触 → SpinRel が 1.25 ↔ 0.85 で変わることを確認
4. **§1.2b の結合**: 自機の HPn を 0.4 に下げる → Cruise_eff が 0.64×Cruise に落ち、
   無入力時の RPMn がそこへ収束することを確認

## 本スパイクの既知の割り切り（報告時に驚かないため）

- **HP ダメージ・死亡は算出のみで適用しない**（裁定どおり。`wouldbeHP` として表示）。
- **Cruise = 0.70 は暫定**（DT_Machines 未定。docs/02 §1.1 の枠）。
- **slope_accel 未実装**（平地スパイクでは効かない。ステージ導入時に追加 — §1c.1 の省略不可項）。
- UE のカプセルは「半高 ≥ 半径」に自動クランプされるため縦長になるが、**判定の意味は水平円で不変**
  （高さ方向は §1c.2 どおり判定に持ち込まない。平地では挙動に影響なし）。
- 入力はキーポーリング方式（Enhanced Input のアセット設定を不要にするためのスパイク割り切り）。
  パッド対応は本実装時に Enhanced Input へ移行。
