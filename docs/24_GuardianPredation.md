# 24_GuardianPredation — Guardian 捕食機動（v10 タスク4）

**v1.0 / 2026-08-17** ｜ 参照 = GOD EATER BURST「龍虎の牙」ヴァジュラ実戦
（https://www.youtube.com/watch?v=Fkib-kOndRI ・タイトル/内容照合済み。フレーム実見は API 経由で
不可のため、ヴァジュラの正典挙動〔悠然とした徘徊 → 溜めてからの爆発的跳躍/突進・背後への
振り向き薙ぎ・攻撃後の静止〕を設計語彙として使用）。

## §0 前提（Ric 正典・不可侵）

> **「Guardian は絶対的・支配的存在。管轄侵入はハイリスクであり、畏怖が UX。
> 硬直的な挙動では未達」**

- 死の経路が Guardian 執行（のみ+アシスト）であることは不変（CLAUDE.md §2.0 / docs/02 §6.0）。
- §2b.2 の回避可能性（予告 → 猶予 → 隙）は維持 — **畏怖は理不尽ではなく「読めるのに怖い」**。
- 🔴 **保護裁定（2026-08-17 Ric）**: 「螺旋登坂中に Guardian の攻撃を受けるのは仕様として良し」
  = 35 秒の登坂は無防備なコミット（docs/25 §6d「登坂中は丸見え」の成立形）。
  **登坂中の被弾を軽減する調整をしない。**

## §1 ターゲット選定 =「群れで最も遅い個体を狩る」

- 管轄内の候補（プレイヤー + 徘徊機体）から **v_current 最小**の個体を優先。
- 蟲毒翻訳: 「速さ = 安全」ではなく**「相対的に遅い者が死ぬ」** — 隣が自分より遅ければ生きられる。
  失速の恐怖（原則2）が対人比較の恐怖に拡張される。
- 切替ヒステリシス: 現対象より **20% 以上遅い**候補が現れたときのみ切替（ふらつき防止）。
- ログ `[GRD] 選定 <name> v=X.X（候補: ...）` = 無人検証の機械判定材料。

## §2 凝視テレグラフ 1.5s（設計ディレクター指定）

対象切替時、Guardian は**移動を止めて対象へ向き直り 1.5 秒構える**（GRD_GazeSec）。
- 狙われた側は「向かれた」ことで自分だと分かる（正面 = 巨体の正対 + 対象側 HUD 警告）。
- 畏怖（動きが止まる = 来る）と回避猶予（1.5s で逃走方向を選べる）の両立 = §2b.2 維持。
- v10 タスク3 との接続: 旧「索敵の赤ビーム線」（非搭載描画）を廃し、**凝視の挙動そのもの**が
  製品テレグラフになる。

## §3 機動セット（全 CFG = GRD_* / [GRD] 段階ログ）

| 技 | 発動条件 | 仕様 | 予告/隙 |
|----|---------|------|--------|
| a) **跳躍急襲** | 距離 18〜45m | 予測着弾点（v9 の PredictSec 流用）へ放物線ジャンプ 1.1s → 着地衝撃（半径 9m・重撃扱い） | 溜め屈み 0.9s + 着弾点リング。着地後の隙 3.0s |
| b) **突進** | 距離 30〜60m（遠距離） | 溜め 0.8s → 直線 22 m/s・幅 4m・最長 55m。走路上を薙ぎ払う | 構え 0.8s（後傾）。走り抜け後の隙 3.0s |
| c) **振り向き薙ぎ** | 対象が背後 120° 外に 0.6s | 180° 急旋回 + 扇 120°・半径 11m | 旋回 0.5s が予告。隙 2.0s |
| d) **緩急** | 常時 | 攻撃後の静止（隙 3.0s = 凍結値尊重）と次の急動作の対比。徘徊は悠然（歩速 −30%） | — |

- 既存の重撃（近距離 ≤ WardenAttackRangeM）は不変 = 近距離の答え。a/b は**中〜遠距離の答え**
  （「距離を取れば安全」を壊す = 支配的存在）。
- 接地は v9 の接地移動を維持。跳躍中のみ z を放物線で持ち、**着地で接地スナップ + 衝撃輪**
  （衝撃輪はテレグラフ系 = 製品描画。着弾点リングも同様）。
- 執行判定・ダメージ系は既存の重撃処理を通す（GuardianOneShot の条件系 a〜e 不変）。

## §4 無人検証

1. **最遅優先**: 低速ボット（プレイヤー = APMode 4 + throttle 制限 or 乱数変針の低速局面）と
   高速の徘徊機体を同一管轄に置き、`[GRD] 選定` ログの **選定時最遅一致率 ≥ 90%** を機械判定。
2. 機動ログ `[GRD] 跳躍/突進/薙ぎ 発動 → 着弾/完了` の段階が揃うこと・NaN 0。
3. 二種ボット周回と併走させ、走行系の検収（docs/25 §8d）が緑のままであること。

## §5 実装ノート

- FSM: 既存 EWardenState に **Gaze / Leap / Charge / Sweep** を追加（Chase から分岐）。
- 凍結値（WardenChaseMps 10 / 隙 3.0 / windup 1.2 / 重撃）は**据え置き** — 新機動は凍結値の
  「間」を埋める追加であり、既存数値の変更ではない（裁定3 の凍結を侵さない）。
- 全パラメータは XGearTuning.h GRD_* 節（直値禁止）。

---

## §6 スケルタル化（Ric 裁定【案2 = リグ付きモデルの再生成】確定 / 2026-08-17）

**Ric 所見**:「Guardian は硬直。四肢が独立しておらず不自然」→ プロシージャル歩行の限界。
**裁定**: 3D AI Studio の「リギング & アニメーション」でリグ付きモデルを再生成する（実施は後日 Ric）。

🔴 **本裁定に伴う開発方針**: **プロシージャル歩行の追加改善は行わない**（差し替え後に不要または
作り直しになるため）。v10.1 の bob / ロール / 重心移動 / 旋回遅延 / 加減速は**据え置き**、
以降は**受け入れ準備のみ**を進める。

### 6.1 差し替えの推奨順（1体ずつ・効果が最大の順）

| 順 | 個体 | 理由 |
|----|------|------|
| **1st** | **SEN_CRUSHER_WARDEN** | F-2 では**中央交差点（弦×弦）**に居て**遭遇頻度が最大**。全高 12.0m で存在感も最大。参照動画（target_play 6〜15s）の**歩いて現れ、ハンマーを振りかぶる**画がそのままこの個体の役 = モーション要求が明確。既存の windup→叩きつけ演出が完成しているため、アニメ差し替えの体感効果が最も大きい |
| 2nd | SEN_VOID_LANCER | 塔プラザ管轄。登坂の見物台から見下ろされる = 遠景シルエットの動きが効く |
| 3rd | SEN_CORE_KEEPER | 北直線管轄。通過が速く滞在時間が短いため優先度は最後 |

### 6.2 受け入れ検品（docs/13 §10 で機械化）

`py -3 tools/check_skeletal_glb.py <glb>` … skins/joints・ボーン階層深さ・**四肢の独立**・
スキンウェイト（≤4 影響）・クリップ尺・バインドポーズ軸・全高 12m・マテリアル slot 分離。

### 6.3 アニメーション再生機構の設計（実装は glb 受領後）

**コンポーネント**: `AXGearWarden` に `USkeletalMeshComponent`（省略可）を追加し、
`/Game/XGear/AI/{KEY}/skel/` にスケルタルメッシュが存在すればそれを使い、既存の
`UStaticMeshComponent` を隠す（**存在しなければ現行の静的メッシュ + プロシージャル歩行のまま** =
段階移行が安全にできる）。

**移動系（ロコモーション）**:
- `walk` / `run` クリップを **CurSpeedMps で選択 + PlayRate = CurSpeedMps / クリップの想定速度**。
  AnimBP を持たない最小構成（`PlaySingleAnimation` + `SetPlayRate`）から始め、
  必要なら 1D ブレンドスペースへ拡張する。
- **足の接地は AnimNotify で拾う**（現行の `WalkPhase` 由来 footfall = 砂塵 VFX + 微カメラ振動を
  そのまま Notify に付け替える。§3 の「緩急」演出は維持）。

**FSM 接続点（凍結値に合わせて尺を伸縮する = 数値は動かさない）**:

| 状態 | クリップ | 時間の扱い |
|------|---------|-----------|
| Patrol / Chase | walk / run | 速度連動の PlayRate |
| **Gaze**（凝視 1.5s） | idle_alert（無ければ idle） | ループ。`GRD_GazeSec` は不変 |
| **Attack**（windup 1.2s → 叩きつけ） | attack_windup → attack_hit | **PlayRate = クリップ長 / WardenWindupSec** で 1.2s に合わせる（`WardenWindupSec` は確定値 = 動かさない） |
| Recover（隙 3.0s） | recover / idle | 余りは idle ループで埋める |
| **Leap** | jump_start → jump_loop → land | 屈み 0.9s / 滞空 1.1s に PlayRate を合わせる |
| **Charge** | run（高 PlayRate） | 溜め 0.8s は brace クリップ or run の頭で代用 |
| **Sweep** | attack_sweep | 旋回 0.5s + 一閃 |

**移行時に捨てるもの / 残すもの**:
- 捨てる = bob / ロール / 重心の左右移動（アニメが担う）。
- **残す** = 接地トレース（`GroundZCm`）・旋回レート制限・加減速カーブ・捕食機動の判定と
  テレグラフ（**移動ロジックと当たり判定はアニメと独立** = 差し替えで挙動が壊れない構造）。

---

## §7 モーション再生機構（v11 第1弾 = 索敵モーション / 2026-08-17 実装）

### 7.1 受領物の検品（`check_skeletal_glb.py` / 3D AI Studio オートリグ v1.0）

| # | 項目 | 結果 |
|---|------|------|
| 1 | skins / joints | **PASS** skins=1・**joints 41** |
| 2 | 階層 / **四肢の独立** | **PASS** 単一ルート・深さ 9・**独立肢 3**。`L/R_Thigh→Calf→Foot→ToeBase`・`L/R_Clavicle→Upperarm→Forearm→Hand` = **左右の脚と腕が別チェーン** → v10.1 Ric 指摘「四肢が独立しておらず不自然」を解消できる構成 |
| 3 | スキンウェイト | **PASS** 最大影響 4・総和正常 |
| 4 | クリップ | `preset:biped:look_around` **12.50s** ×1（※検品ツールの合格条件「2 本以上・尺 ≤6s」には掛かるが、**見渡し 1 本としては妥当**。第2弾以降で本数が増えるため基準は据え置き） |
| 5 | バインドポーズ軸 | **PASS** y-up（高さ比 0.99） |
| 6 | スケール | raw 全高 0.991 → **×12.1 で 12.0m**（docs/00 §5g.2） |
| 7 | マテリアル slot | 1 slot（既知の制約 = docs/16 §8i で新規発注の必須項目化済み） |

**conform 方針（提案 → 採用）**: **`conform_gear_axis.py` はスケルタルに適用しない**。
理由 = あのツールは頂点へ剛体変換を焼くため、**スキン（joint の inverseBindMatrices）と整合が壊れる**。
本件は**バインド軸が既に y-up・原点も足元**なので回転 conform は不要で、**スケールのみランタイムで
合わせる**（`SetupSkeletal` が `12.0m ÷ 実バウンズ` を毎回計算 = 個体差に自動追従）。
将来、軸が傾いた rig が来た場合は「インポート時の回転オプション」で吸収する（頂点は触らない）。

### 7.2 命名規約（**C++ にモーション名を書かない**ための規約）

| 種別 | 置き場所 / 名前 |
|------|----------------|
| **素体 glb** | `assets/ai_processed/guardian_motions/<KEY>_rig.glb` 🔴 **`rig` は motion_id ではない**（SkeletalMesh + Skeleton の元 = 段1 専用。定義表に書かない） |
| モーション glb | `assets/ai_processed/guardian_motions/<KEY>_<motion_id>.glb`（例 `SEN_CRUSHER_WARDEN_look_around.glb`） |
| SkeletalMesh | `/Game/XGear/AI/<KEY>/skel/SK_<KEY>` |
| Skeleton | `/Game/XGear/AI/<KEY>/skel/SKEL_<KEY>` |
| AnimSequence | `/Game/XGear/AI/<KEY>/skel/A_<KEY>_<motion_id>` |
| 定義表 | `data/guardian_motions.txt`（→ Content/XGear/Data/ へ複製され、**C++ が実行時に読む**） |

### 7.3 モーションを増やす手順（3 ステップ）

1. `assets/ai_processed/guardian_motions/<KEY>_<motion_id>.glb` を置く
2. `data/guardian_motions.txt` に **1 行足す**
   `motion_id | states | loop | rate | blend | priority | suppress | fit_state`
3. `py -3 tools/xgear_ready.py --field f2` を実行（`12_import_guardian_motions.py` が自動で取り込み・
   正規名へ改名・スケルトン整合・定義表の複製まで行う）

- `fit_state=1` にすると **再生レート = クリップ長 ÷ 凍結値**で自動フィットする
  （windup 1.2 / 隙 3.0 / 凝視 1.5 / 溜め 0.8 = **凍結値は動かさない**。§6 の方針どおり）。
- 定義が無いステートは**現行のプロシージャル挙動のまま**（段階移行の保証）。
- `suppress=1` の再生中は bob / ロール / 重心移動を止める（**二重演出の防止**）。
  **足音 VFX・接地衝撃は維持**（将来は AnimNotify へ付け替え = §6.3）。

### 7.4 v11 の割当【暫定裁定】

- **V11-1: `look_around` は DETECT（索敵）の本役**。凝視（Gaze 1.5s）には本役として使わない —
  凝視は「対象を正対して構える」で、見渡しは「対象を探して目を逸らす」= **意味が逆**。
  Gaze の正対はプロシージャルの向き直りが引き続き担当する。
- **V11-2: `*`（既定）にも同モーションを低速（rate 0.5）で割当**。
  理由 = スケルタル化直後は未定義ステートが**バインドポーズ（棒立ち）**になり、プロシージャル時代より
  悪化する。低速の見渡しを「生きている待機」として代用し、走行/攻撃モーション到着時に該当行を置換する。
- 検収 = `[ANIM] <KEY> state=Detect motion=look_around 尺12.50s rate=2.50 …` がログに出ること。


### 7.3b 受領 glb の置き場（リポジトリ規約 / 2026-08-17）

**パイプラインが読むのは `assets/ai_processed/guardian_motions/<KEY>_<motion_id>.glb` のみ**。
受領した生ファイル（`Animation_presetbipedlook_around_…glb` のような DL 名）は
**正規名でここへコピーする**（リネームのみ・中身は無加工 = sha256 一致を確認済み）。
生 DL の置き場（`assets/ai_models/guardian_motion/`）は**バイト一致の重複**なので
`.gitignore` 済み（1 モーション ≈ 80MB。今後 6 本増えるため二重管理しない）。

### 7.5 🔴 取り込みは二段（不具合23 の真因と作法 / 2026-08-17 実測）

**症状**: `ready --field f2` の 5c で FAIL。
`A_SEN_CRUSHER_WARDEN_rig.uasset: このアニメーション シーケンス アセットにスケルトンは存在していません`。

**真因（3 つが重なっていた）**:
1. Interchange は **ソースごとにサブフォルダ**（`<dest>/<source>/SkeletalMeshes/...`）へ吐く。
   v11 は「before/after の差分を正規名へ改名」していたため、**2 回目の実行でも毎回「新規資産」が生まれ**、
   冪等でなかった。
2. **素体 `<KEY>_rig.glb` からも AnimSequence が生成される**。それを `A_<KEY>_rig` に改名すると
   中身の無いクリップが残り、**スケルトン未紐付け**のまま保存されて AssetCheck Error になる。
3. 🔴 **最深部 = `rename_asset` は参照元を保存しない**（冷→温の 2 連続ランで確定）。
   SkeletalMesh はインポート時（`task.save`）に保存され、**その後**に Skeleton を改名するため、
   メモリ上の参照は直っても**ディスク上の SK→Skeleton 参照が古いパスに残る**。
   結果、**次のセッションで `SK.skeleton == None`**（= Ric ログの `Skeleton == nullptr` の正体。
   `load_asset` 自体が「指定された USkeleton が無効」で例外になる個体も出た）。
   → **改名の直後に参照元を保存し直す**（`persist()`）。これで温ラン（新セッション）の検証が
   skip 通過することを実測（34s）。**この検証は同一セッション内では絶対に検出できない**
   （メモリ上のポインタが生きているため「OK」と出る = silent pass）。

**作法（正典）**:
| 段 | 何を作るか | パイプライン設定 | 読み戻し検証 |
|----|-----------|-----------------|-------------|
| 段1 | `SK_<KEY>` + `SKEL_<KEY>` | `mesh_pipeline.import_skeletal_meshes=True` / `animation_pipeline.import_animations=**False**` / `asset_name="SK_<KEY>"` | SK が読める・`SK.skeleton` 非 None・名前が `SKEL_<KEY>`・ボーン数 |
| 段2 | `A_<KEY>_<motion_id>` | `common_skeletal_meshes_and_animations_properties.skeleton=**SKEL_<KEY>**` / `import_only_animations=True` / `mesh_pipeline.import_skeletal_meshes=False` | Anim が読める・`skeleton == SKEL_<KEY>`・尺 > 0・frames > 1 |

- 素体ファイルは **`<KEY>_rig.glb`**（= `motion_id` として扱わない）。
- 段2 で余分に mesh/skeleton が出たら**その場で削除**、canonical 以外は最後に掃除する。
  ⚠ 実測: `import_skeletal_meshes=False` + `import_only_animations=True` にしても
  **glTF では SkeletalMesh / PhysicsAsset / テクスチャが副産物として生成される**（AnimSequence 以外は全部捨てる）。
- 🔴 掃除は**スケルタル系クラス（AnimSequence / SkeletalMesh / Skeleton）に限定**する。
  段1 の材とテクスチャは `<dest>/<source>/{Materials,Textures}/` に残り、**改名した `SK_` が参照している** —
  ここを消すと Guardian が既定マテリアルになる（**検証は通るのに見た目だけ壊れる** = 実際に 1 回やった）。
- 実装の要点（UE5.7 実測）:
  - `ImportAssetParameters.override_pipelines` は `Array[SoftObjectPath]` なので
    **Python で作ったパイプラインは渡せない** → **`AssetImportTask.options` に渡す**（受け取れることを実測）。
  - `pipeline.asset_name` / `asset_type_sub_folders` / `scene_name_sub_folder` は**設定できても効かない**
    （生成先は `<dest>/<source>/SkeletalMeshes/…` のまま）。**生成後に改名 →（必ず）保存**で吸収する。
  - `AssetRegistry.get_dependencies` は**保存直後のセッション内では空を返す**ことがある
    → 依存は**参考値**に留め、ゲートは「温ラン（新セッション）での読み戻し検証」に置く。
  - 資産を削除して再取り込みした回だけ、**スクリプト完走後のエディタ終了時**に
    ACCESS_VIOLATION（RenderCore・シャットダウン中）が出る。保存は完了しているため
    ready は「完走 + 終了時クラッシュ」を記録して継続する（Python エラー・未完走は FAIL のまま）。
- ランタイム側も守る: `Anim->GetSkeleton()` が null / メッシュ側と別なら **PlayAnimation は黙って何もしない**
  ので、C++ で拒否して 🔴 ログを出し、**プロシージャルへ退避**する（silent pass を作らない）。

### 7.6 実測（機械証明 / docs/13 §11 準拠）

| 項目 | 実測 |
|------|------|
| 取り込み | `[12] 改名 … → SK_SEN_CRUSHER_WARDEN / SKEL_… / A_…_look_around` ・`[12] モーション定義表を複製（有効 2 行）` |
| スケルタル化 | `[ANIM] SEN_CRUSHER_WARDEN スケルタル化 OK（raw高 0.99m → ×12.11 = 12.0m / 静的メッシュは非表示）` |
| フォールバック | `[ANIM] SEN_CORE_KEEPER: スケルタル資産なし → 静的メッシュ + プロシージャル継続`（VOID_LANCER も同様） |
| ステート切替 | Detect = `motion=look_around 尺12.50s rate=2.50 loop=1 fit=0 抑制=1` / Patrol・Gaze・Chase・Charge・Recover・Attack・Leap = `rate=0.50`（既定 `*` 行） |
| 捕食機動の非破壊 | **選定 8 件すべて最遅一致（8/8）** — 例 `選定 XGearPawn_2 v=2.3m/s（旧 XGearPawn_3 v=6.4）→ 凝視 1.5s`。凝視 → 跳躍 → 着地 → 重撃の連鎖も継続 |
| 走行・安定 | 乱数変針ラップ 2 周完走（105.3s / 109.6s・スタック 0）/ NaN 0 / `[PERF] 18.7ms` |

⚠ **計測側の教訓**: 検証スクリプトで `[GRD] 選定` を検索すると **0 件になる**（実ログは
`[GRD] XGearWarden_0 選定 …` で**間にアクター名が入る**）。パターンを緩めて 8/8 を確認した。
**「0 件」を「起きなかった」と読む前に、まず検索式を疑う**（docs/13 §11 の silent pass 系）。

## §10 🔴 不具合26「Guardian の挙動がおかしい」— 三つの欠陥（v12.2 / 2026-08-18）

不具合25（透明）を直しても Ric の所見が変わらなかった。**透明とは別に 3 件の欠陥**があった。
いずれも **Patrol / 予告** という「Guardian が大半の時間そうしている状態」に居たため、
可視性を直しても体感が変わらなかった。

### ① 巡回中だけプロシージャル演出が抑制されていなかった（本命）
`MoveTowards`（追跡時）は v11 で `ProcK`（motion 再生中は 0）を通していたが、
**Patrol の分岐だけ取り残されていた**:
```cpp
const float Bob = GND_GuardBobM * M2CM * FMath::Abs(FMath::Sin(WalkPhase));   // ← ProcK なし
SetActorRotation(FRotator(0, yaw, GND_GuardSwayDeg * FMath::Sin(WalkPhase))); // ← ProcK なし
```
→ **歩行モーションの上下動 + プロシージャルの跳ね + 左右ロール**が重なり、
12m の巨体が「跳ねながら傾いて円を描く」挙動になっていた。
Guardian は巡回に大半の時間を使う（Ric ランの実測: 3 体中 2 体は 64 サンプルすべて Patrol）ため、
**これが体感上の「おかしい挙動」の本体**と判断する。

### ② 予告姿勢が静的メッシュにしか適用されていなかった（公平性の問題）
振りかぶり（`Raise`）・跳躍前の屈み・突進前の後傾は `Mesh->SetRelativeLocation()`（= **静的メッシュ**）
で表現していた。スケルタル化した個体（WARDEN）は `SkelMesh` を表示しているため、
**予告動作が一切出ない**まま攻撃していた。
→ §2b.2「予告なき即死の禁止」に抵触する。**表示中のメッシュへ適用**する `SetBodyOffset()` に統一。
   `[GRD] <key> 予告姿勢 スケルタル へ適用（前後 …cm / 上下 …cm / state=Attack）` で機械証明。
   ⚠ attack / leap / charge のモーション clip が届いたら、この姿勢は `suppress` 側が引き継ぐ。

### ③ 足元のデバッグ輪がトグル外で常時描画されていた
巡回の一歩ごとに `DrawDebugCircle`（紫の輪）をゲーム画面に描いていた。
**CLAUDE.md §8（ゲーム非搭載の常時描画は禁止）違反**。`xgear.DebugHud` 内へ移設。
（攻撃予測リング・着弾点リングは Ric 裁定で**製品テレグラフとして例外**なので残す）

### 併せて是正: [GRD] ログの高さ表記
`bounds=6.1m` は**アクタ原点からの高さ**で、設計値 12.0m との乖離に見えた（実際はカプセル半高 6m 分）。
→ **足元から頭頂までの全高**に改めた: `全高=12.1m（設計 12.0m）`。
**ログの定義が曖昧だと、それ自体が誤った捜査を生む**（今回、設計ディレクターの最有力手掛かりを誤らせた）。

### 調査の教訓
🔴 **「症状の一部が説明できた」ところで調査を止めない。**
不具合25 で透明化に説明が付いた時点で調査を打ち切ったため、同じ録画に写っていた
①〜③ を見落とした。**症状が残っている報告に対しては、説明済みの原因を除外したうえで
もう一度ゼロから証拠を洗う**（今回は Patrol 分岐のコード差分と全 DrawDebug の gate 検査で見つけた）。

### 実走ログの自動抽出（要求1）
`py -3 tools/xgear_grd_check.py` — 最新の実走ログを自動選択し、
描画状態 / 再生証明 / 状態分布 / 予告の有無 / 注意ログを一括判定する。
**Ric がログを貼らなくても CC が状態を取れる**（貼り忘れで調査が止まらないように）。


## §9 🔴 不具合25「透明な Guardian」— 真因と防壁（v12.1 / 2026-08-18）

### 症状（Ric 実走録画 `assets/reference/bugs/v12_guardian_anomaly.mp4`）
`GUARDIAN` のネームプレートだけが空中に出て、その位置にメッシュが無い。
攻撃者が見えないまま被弾・執行される（録画 t≈3.6〜5.0s で SCORE 49 → 29 = 執行 −40%）。

### 真因（実走ログで確定）
```
LogSkinnedAsset: Display: Waiting for skinned assets to be ready 0/1 (SK_SEN_CRUSHER_WARDEN) ...
[ANIM] SEN_CRUSHER_WARDEN スケルタル化 OK（… / 静的メッシュは非表示）
```
**巨大なスキンドメッシュ（254MB / 197 万三角形）は「まだコンパイル中」でも `LoadObject` が成功する。**
v11 の実装はその戻り値を見て**即座に静的メッシュを隠していた**ため、コンパイルが終わるまで
**完全に透明な Guardian が稼働**していた。DDC が温まっている CC の検証ランでは再現しない
（= 冷えた状態でしか出ない ＝ 実走で初めて出る種類の欠陥）。

⚠ 設計ディレクター所見との差:
- 所見1（アセット欠損 = SkipPackage）は **相違**。実走ログの SkipPackage は
  KEEPER / LANCER（スケルタル資産を持たない個体）のもので、WARDEN の資産はディスクに在る（254MB）。
- 所見2（Guardian が静止）も **相違**。3 体すべて状態遷移していた
  （PATROL/GAZE/CHASE/LEAP/CHARGE/ATTACK/RECOVER のログあり）。
  「静止して見える」のは**静的メッシュが変形しない**ため（= スケルタル化されていない 2 体の帰結）。

### 防壁（透明な Guardian が稼働する状態を禁止する）
1. **コンパイル中は静的メッシュを見せたまま待つ** → 準備できたら入れ替える（`TrySwapToSkeletal`）。
   `[ANIM] … スケルタルはまだコンパイル中 → 静的メッシュのまま待機` / `… 準備完了（待機 N 秒）→ 入れ替え`
2. **描画リソース / bounds / Nanite の三点検査**で駄目なら静的へ自動退避（🔴 ログ）。
3. 🔴 **スケルタルメッシュを Nanite にしない**（v11.1 で「効果は無いが標準設定」として入れたのを撤回）。
   スキンド Nanite はこの構成で描画されず、コンパイル負荷も上げる。静的メッシュの Nanite は維持。
4. **`[GRD] <key> mesh=… visible=… bounds=…m location=… anim=… nanite=…`** を毎起動・全個体に出す。
   「アクタは居るがメッシュが無い」を機械判定できる（要求1）。
5. ネームプレートは**実際に見えているメッシュの上端**に置く（`VisibleTopZCm()`。
   bounds 異常時は設計値 12m へ退避）→ 空中に浮かない（要求4）。

### 教訓（同型の再発防止）
🔴 **「skip = 何もしない」は既存資産の欠陥を温存する**。
不具合24（12 の skip 判定）と同型で、今回も **skip 経路で Nanite 無効化が走らず**、
材の `used_with_nanite` も既存材には後付けされていなかった。
→ **skip でも「資産の状態を正す処理」は必ず通す**（読み戻し検証つき）。


## §8 背後知覚（v11.2 / 2026-08-17 実装。Ric 指示「背後で機体を感知したときに振り返る」）

### 8.1 設計意図

**背後は死角であり、振り返りは「気づかれた」の視覚化である。**
これにより **背後アプローチという戦術層**が生まれる。プレイヤーは Guardian の向きを読み、
死角から寄る／振り返りの 2 秒を殴る／間に合わなければ引く、という判断を持つ。

蟲毒原理（CLAUDE.md §2.0）との整合:
- **原則1「狡猾さが力に勝つ」** — 背後を取るのは蓄積ではなく盤面の読み。
  振り返りの間は無防備 = **狡猾さへの報酬**を制度化したもの。
- **原則2「不快は削除せず設計する」** — 正面から寄れば即 aggro（追われる恐怖は残す）。
- **原則3「時間投下返報性」** — 12m の巨体が重く振り向く動作そのものが快の回収。

### 8.2 前方／背後の非対称（docs/19 §1.2 の前方円錐 aggro との整合）

| 対象の方位 | 距離 | 挙動 |
|-----------|------|------|
| **前方**（方位差 ≤ `GRD_RearHalfDeg` 60°） | `AggroR()` 内 | **即 aggro**（従来どおり Patrol → Detect） |
| **背後**（方位差 > 60° = 背後 120° 扇） | `GRD_RearSenseM` 18m 以内 | **Turn（振り返り 2.0s）→ Detect**。振り返り中は**未感知**（攻撃も追跡もしない） |
| **背後** | 18m 超 | **死角 = 気づかない**（巡回を継続） |

- **`bTerritorial` 限定**（F-1/F-2 の管轄 Guardian のみ）。VSlice / V-0 の挙動は不変。
- 振り返り中の Guardian は**その場で回るだけ**（移動しない）。
- 既存の Sweep（背後を取られ続けたときの薙ぎ）は**戦闘中**の応答で、本節は**未感知からの発見**。
  役割が違うので両立する（Sweep は Chase 以降 / Turn は Patrol からのみ）。

### 8.3 数値（すべて新設 CFG =【暫定裁定 V11.2-1】。凍結値ではない）

| 定数 | 既定 | 根拠 |
|------|------|------|
| `GRD_RearHalfDeg` | 60° | 背後 120° 扇。`GRD_SweepFanDeg` 120° と同じ扇角で言語を揃えた |
| `GRD_RearSenseM` | 18m | 「足音が届く距離」の感覚値。`GRD_LeapMinM` 18m と同値 = 跳躍の間合いに入ると気づく |
| `GRD_TurnSec` | 2.0s | 背面攻撃の窓。凍結値の隙 3.0s より短く、凝視 1.5s より長い（両者の間に置いた） |

`turn` クリップ実尺 **3.10s** を `fit_state=1` で 2.0s に圧縮（rate 1.55）。
🔴 **凍結値は動かしていない**（動かしたのはモーション側のレート）。

### 8.4 検証（機械証明）

`xgear.RearTest <秒>`（ready の `--rear-test`）で**自機を Guardian の真後ろ 12m に置いて 8s 固定**する。
期待するログ順序:
```
[REARTEST] XGearWarden_1 の真後ろ 12m へ自機を配置（Guardian yaw=… / 8s 固定）
[GRD] XGearWarden_1 背後感知 XGearPawn_0（12m / 背後扇 60° 超）→ 振り返り 2.0s（この間は未感知）
[ANIM] SEN_CRUSHER_WARDEN state=Turn motion=turn 尺3.10s rate=1.55 loop=0 fit=1 抑制=1
[GRD] XGearWarden_1 振り返り完了 → 感知（対象 XGearPawn_0 / 残方位差 …°）
```

