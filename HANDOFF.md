# HANDOFF — PRISMFALL セッション引き継ぎ（**単一の真実**）

> **Fable0 規定**: セッション**開始時に必ず読み、終了時に必ず更新する**。
> ここに書かれていないことは「引き継がれていない」とみなす。
> ゲート未達で次段階へ進まない。通過判定は証拠付き。
>
> Last updated: **2026-08-13** / 設計 **v0.8.9** / フェーズ **P1（Blender アセット生成）— 進行中**

---

## ▶ 開発再開済み（2026-08-13）— 次は **A-7 ステップ2**

Kling 動画フェーズによる中断（2026-08-13）は**終了**。開発を再開している。

| 項目 | 内容 |
|------|------|
| **現在地** | P1: **A-1〜A-6 完了** + **A-7 ステップ1（共通モジュール5種）完了・Ric 承認済み** |
| **次の着手点** | **A-7 ステップ2: 2ステージ組み立て**（→ **§6**。要求と実測項目まで書いてある） |
| **残り** | A-7 ② → **A-8 ハザード2種** → **manifest 最終確認** → 🚪 Ric 承認ゲート → P1 完了 |

**決着済みなので再検討しないこと**:
- ✅ **A-7 のスコープ** = 「共通モジュール + 組み立て済み2ステージ」（Ric / 2026-08-13）。
- ✅ **共通モジュール5種は承認済み**（2026-08-13）。**ステップ2では形を変えない。配置だけ。**
- ✅ **ステージのポリゴン予算** = `docs/05` **§8.3**（全体 **150,000 = 配置後の合計**）。
- ✅ **ステージの形状根拠** = `docs/05` **A-7.1 / A-7.1b**（画像から寸法を導出しない / `provisional`）。
- ✅ **`hover_height` = 0.15 m**（`docs/02` §1c.4）。**段差の通過閾値**でもある。
- ✅ **高低差は床タイルを別の z に敷いて作る**。**段差モジュールは新設しない。**
- ✅ **A-2 の5機体は `provisional` のまま P1 を閉じてよい**。

> 🎬 動画制作フェーズで参照するアセット一覧は **§7** に残してある（今後も流用可）。

---

## 0. 🔴 リポジトリの場所（最重要・事故実績あり）

```
本体（唯一の作業対象）:  C:\Users\佐藤　陸\prismfall\prismfall
```

- git 管理下（`main` / remote `origin` あり）。**ここ以外で作業しない。**
- ❌ **`C:\Users\佐藤　陸\Downloads\_OBSOLETE_v06_DO_NOT_USE\` は v0.6 zip の残骸。**
  `assets/` は空、docs は v0.6、**同梱の `CLAUDE.md` も v0.6**。
  2026-08-13 のセッションで**ここを作業ディレクトリとして開始してしまう事故**が発生した。
- ❌ `C:\Users\佐藤　陸\Downloads\prismfall\` も旧展開物（v0.4 相当）。使わない。

**なぜ危険か** — v0.6 の CLAUDE.md をロードすると、以下の**廃止値**を正しい仕様だと信じて作業する:

| 項目 | v0.6 残骸（誤） | 本体 v0.8.7（正） |
|---|---|---|
| ブレード長 | `L1=60 / L2=90 / L3=120 / L4=160` | **0.20 / 0.30 / 0.40 / 0.55 m** |
| モンスター | 6種（`MON_ELITE_GUARDIAN` / `MON_CRYSTAL_LORD`） | **標準8 + ボス4**（左記2つは**廃止**） |
| 命名規約 | `SEN_` / `ITEM_` / `HAZ_` なし | v0.7/v0.8 で追加済み |
| MCP 接続 | `uvx blender-mcp` を推奨 | **公式拡張 + `tools/bmcp.py`**（uvx 版は禁止） |
| P1 進捗 | 未着手 | **A-1〜A-6 完了** |

**セッション開始時の確認手順**: `git -C C:\Users\佐藤　陸\prismfall\prismfall log --oneline -3` が
通ること＝正しい場所にいる証拠。通らなければ残骸にいる。

---

## 1. 現状（Status）

### 設計
- **v0.8.8**。①〜⑦の全コンセプトアートが正典化済み。`data/asset_manifest.json` の `version` も 0.8.8。
- ロースター確定: 6機体 / 6ステージ / モンスター標準8+ボス4 / アイテム6 / ハザード5 / レア5段。
- **未決事項なし**（Q-1 / Q-5 / Q-6 / Q-A〜F はすべて Ric 確認済み。`CLAUDE.md` §7）。
  - ✅ **`hover_height` = 0.15 m 確定**（Ric / 2026-08-13・`docs/02` §1c.4）。
    2026-08-13 まで `docs/02` §9 が「要 Ric 判断」のままで**この記述と齟齬していた**。解消済み。
    機体高 0.35 の 0.43 倍。**0.15 未満の凹凸は「なめらかに通過」、それ以上は「乗り越えるか回り込むか」**。

### P1 進捗（Blender アセット生成）

| | アセット | 状態 | 成果物 | 検証 |
|---|---|---|---|---|
| — | MCP ハンドシェイク | ✅ | Cube 1個 | 2026-08-12 |
| A-1 | ブレード 36形状 | ✅ | `assets/blades/*.glb` 36件 | 全12項目パス |
| A-2 | ギアマシン 6機体 | ✅ | `assets/machines/*.glb` 6件 | 全項目パス |
| A-3 | クリスタル S/M/L | ✅ | `assets/crystals/*.glb` 3件 | 全10項目パス |
| A-5 | ワープ 3 variant | ✅ | `assets/warp/*.glb` 3件 | 全10項目パス |
| A-6 | モンスター 8体 | ✅ | `assets/monsters/*.glb` 7件 + `ORB`=`CRYS_S` 流用 | 全13項目パス |
| A-4 | 破砕プリセット 4種 | ✅ | `assets/fracture/*.glb` 4件 | 全7項目パス |
| A-7 ①| **共通モジュール 5種** | ✅ **Ric 承認済み**（2026-08-13） | `assets/stages/MOD_*.glb` 5件（計 532 tris） | 全項目パス |
| **A-7 ②**| **2ステージ組み立て** | ⬜ **次の着手点**（§6） | — | — |
| A-8 | ハザード 2種 | ⬜ | — | — |
| A-9 | SENTINEL 2種 | ❌ **P1 対象外** | 枠のみ `assets/sentinels/` | — |

**P1 スコープ上限（広げないこと）**: モンスターは8体のみ / ステージは **01/02 の2つのみ** /
ハザードは `HAZ_CRYSTAL_SPIKE` と `HAZ_LASER_GRID` の2つのみ / アイテムは新規作成なし（A-3 流用）。

---

## 2. Blender 接続方式（**実測 / 2026-08-12 検証済み**）

| 項目 | 値 |
|------|-----|
| 使うもの | **Blender 5.1 公式 MCP 拡張** `bl_ext.user_default.mcp`（Blender Lab 製・同梱） |
| Blender | 5.1.2 / `C:\Program Files\Blender Foundation\Blender 5.1\blender.exe` |
| リスナ | `127.0.0.1:9876`（blender.exe 自身が bind） |
| プロトコル | **null 終端 JSON** `{"type":"execute","code":...,"strict_json":true}\0` |
| 経路 | **`tools/bmcp.py`** |

- ❌ **`uvx blender-mcp`（ahujasid 版）は使わない。** 公式拡張とポート 9876 が競合し、
  プロトコルも非互換。MCP 登録は削除済み。`scripts\addons\blender-mcp-main\` は**無効のまま残置**（巻き戻し用）。
- 🔴 **Blender 側スクリプトは `result` に JSON 化可能な dict を代入すること**（公式拡張の仕様。しないと戻り値が空）。
- 📌 公式ブリッジ MCP サーバへの一本化は **P1 完了後の整備タスク**（`KICKOFF.md` 【7】）。それまでは `tools/bmcp.py` 経由。
- ✅ **日本語ユーザ名パス問題は発生しない**（実証済み）。
- ⚠️ **`uv` は Claude Code のツールシェルの PATH に載っていない**（2026-08-13 実測）。対話シェルでは通るが、
  Bash/PowerShell ツールから呼ぶときは**絶対パスを使う**:
  ```powershell
  & "$env:USERPROFILE\.local\bin\uv.exe" run --no-project python tools/bmcp.py <script.py>
  ```
- ⚠️ **`blender-mcp.exe` が2プロセス常駐している**（`AppData\Roaming\Claude\Claude Extensions\ant.dir.gh.blender.blender-mcp\`）。
  これは **Claude Desktop の拡張**が起動している禁止版（ahujasid）。
  2026-08-13 時点では **ポート 9876 は blender.exe（公式拡張）が保持しており実害なし**だが、
  **Blender を再起動するとこちらが先に 9876 を掴む可能性がある**（潜在的な競合）。
  `tools/bmcp.py` が想定外の応答を返したら**まずポート所有者を疑う**:
  ```powershell
  Get-NetTCPConnection -LocalPort 9876 -State Listen | ForEach-Object { (Get-Process -Id $_.OwningProcess).Name }
  # 期待値: blender  （blender-mcp なら競合＝Claude Desktop 拡張を止める）
  ```

### コマンド（テスト・検証の実行手順）

```bash
# Blender 内でスクリプトを実行（ビルド・エクスポート）
uv run --no-project python tools/bmcp.py <script.py>
uv run --no-project python tools/bmcp.py -c "import bpy; result={'v': bpy.app.version_string}"

# 書き出した .glb をファイル直読みで検証（Blender 不要）
uv run --isolated --no-project --python 3.12 python tools/check_glb.py          # A-1 ブレード
uv run --isolated --no-project --python 3.12 python tools/check_machine_glb.py  # A-2 機体
uv run --isolated --no-project --python 3.12 python tools/check_crystal_glb.py  # A-3 クリスタル
uv run --isolated --no-project --python 3.12 python tools/check_frac_glb.py     # A-4 破砕
uv run --isolated --no-project --python 3.12 python tools/check_warp_glb.py     # A-5 ワープ
uv run --isolated --no-project --python 3.12 python tools/check_monster_glb.py  # A-6 モンスター
```

**前提**: Blender が起動し、Preferences > Add-ons > "MCP" が有効で :9876 が listen していること。

### tools/ の構成（A-7 もこの型を踏襲する）

```
tools/{gn_blade,gn_crystal,gm_machine,mon_monster,warp_gate,frac_preset}.py  ← ビルダー = 単一真実源
tools/export_{blades,crystal,machine,monster,warp,frac}.py                   ← glTF 書き出し（Blender 内）
tools/check_{glb,machine_glb,crystal_glb,frac_glb,warp_glb,monster_glb}.py   ← 検証（Blender 不要・ファイル直読み）
tools/bmcp.py                                                                ← ブリッジ
```

> `.blend` / `.glb` は**生成物**。仕様を変えるときは必ずビルダー .py を直し、再ビルドする。

---

## 3. 判断記録（覆すには Ric 指示が要る）

| # | 決定 | 版 | 要点 |
|---|------|----|----|
| Q-1 | 生命 = **HP=回転インテグリティ** | v0.7/v0.8 | 死因は常に HP=0。`RPMn` は直接の生命ではない。失速は SENTINEL を呼び、その攻撃が HP を消す（間接経路）。`Cruise_eff = Cruise × (0.4 + 0.6 × HPn)` |
| Q-5 | +N 強化は**インマッチ限定** | v0.6 | マッチ終了でリセット。アカウント恒久強化は R-2 により不採用 |
| Q-6 | Mythic は**ボス撃破 or 保持者からの奪取のみ** | v0.6 | |
| Q-A〜F | 6機体 `GM_*` / 全機3枠 / 540s マッチ / XPマッチ内限定 / ブレード36形状のみ | v0.6 | Q-D のみ v0.7 で上書き（モンスター 標準8+ボス4） |
| — | **スケールは実メートル** | v0.8.1 | 全幅1.35m / ソケット半径0.38m / L=0.20,0.30,0.40,0.55 / T=0.02,0.04,0.06 |
| — | **A-2 は一般形1本で6機体** | v0.8.1 | `r(θ) = r_edge + (r_vertex−r_edge)·((cos(lobes·(θ−phase))+1)/2)^sharpness` |
| — | **破砕は衝撃点を通る平面での再帰二分割** | v0.8.7 | Voronoi(Cell Fracture) は「塊」になり `ref_fracture.jpg` の薄片にならないので不採用 |
| — | **ステージのポリゴン予算を確定** | v0.8.8 | 床200 / 柱1,000 / 配管・フェンス500 / 瓦礫300 / 遮蔽800、**全体上限 150,000**（`docs/05` §8） |
| — | **`hover_height` = 0.15 m** | v0.8.9 | 機体高 0.35 の 0.43 倍。**段差の通過閾値**でもある（`docs/02` §1c.4） |
| — | 🔴 **未決値は「候補レンジの外側」に逃がす** | v0.8.9 | **Ric 指示: 今後も未決値に触れる場面ではこの方式を優先する。** 手順は `docs/05` **§7.1** |
| I-1 | 破砕: Blender ベイク vs UE Chaos | 保留 | **判断材料は `docs/05` A-4.4 に整理済み**。決着は UE 着手後（P0/P3 の実測後）でよい。現時点の所見は A（ベイク）有利 |

---

## 4. 🔴 既知の罠（実際に事故った記録）

1. **`id(f)` で bmesh の新旧の面を判定してはいけない。**
   BMFace の Python ラッパは GC されると id が再利用され、マテリアルが誤配される。
   **面の個数で境界を取る。** → A-2 / A-5 で実際に発生（`BLADE_CRYSTAL` が本来 36 tris のところ 1,206〜1,540 tris を占めていた）。
2. **検査は「一覧」ではなく「分布」を見る。** スロット名が揃っていても面が正しく振られているとは限らない。
   **マテリアルごとの tris を数える。**
3. **検査には「設計意図そのもの」を入れる。** `has_weak_core` / `has_crystal_growth` /
   **R-3 サイズ序列 = ポイント序列**。**ステージ・ハザードにも適用すること。**
4. ⚠️ **ただしその意図が全アセットで一律に成り立つか先に確かめる。**
   A-4 で「薄片であること」を絶対値で検査し `FRAC_crystal_lo` を落としたが、**検査の側が誤り**だった
   （板を切れば板、塊を切れば塊。薄さは元形状の性質）。**一律でない指標を合否に使うと正しい成果物を落とす。**
5. ⚠️ **R-3 のサイズ比較は「高さ」ではなく「最大差し渡し」。** 飛行型は翼、甲殻型は横幅で、高さで測ると序列が逆転する。
6. 🔴 **「直径」という語を使わない。** 3枚120°等角なので2つは別物 —
   **全幅（先端間）= √3·R_tip**（見た目・SPEC）/ **スイープ円直径 = 2·R_tip**（当たり判定・オーラ半径）。
   v0.7.1 でこの取り違えにより**誤った値で36アセットを書き出した**。
7. 🔴 **較正ルール**: **前提と独立した実測を必ず1つ持つ。前提から導いた値をその前提で検算しない**（循環論法）。
8. **元形状は書き出し済みの glb を読み戻して使う。** ビルダー内で作り直すと出荷物とズレる（A-4 の実装方針）。
9. **旧スケール値の混入**: 60/90/120/160（v0.6以前）と 0.15/0.225/0.30/0.40（v0.7.1）は**どちらも廃止値**。

---

## 5. Ric 確認待ち / 未提供資料

| # | 内容 | ブロッカーか |
|---|------|------------|
| 1 | **`GM_SPINNER` 以外5機体のモデルシート**が未受領 | ❌ ブロックしない。**provisional のまま P1 を閉じる**方針で Ric 承認済み（2026-08-13）。受領時は `tools/gm_machine.py` の `SPEC` の `width`/`height` を差し替えて再ビルドすれば輪郭ごと追従する |
| 2 | **ステージのモデルシート**が存在しない | ❌ ブロックしない。`concept_03` + `docs/00` §5c を根拠に **provisional で進める**方針で Ric 承認済み（2026-08-13） |
| 3 | 🚪 **P1 最終承認ゲート**: `concept/ref/` の質感基準を満たすか Ric 判定 | ✅ P1 完了時に必要 |
| 4 | I-1（破砕ベイク vs Chaos）の決着 | ❌ UE 着手後でよい |

### 5b. 🔧 未完了の宿題（中断時点で残っているもの）

いずれも**開発再開のブロッカーではない**が、放置すると再発事故の芽になる。

| # | 内容 | 状態 | 対処 |
|---|------|------|------|
| 1 | **`Downloads\prismfall_v06_workspace` のリネームが未完** | ❌ `Access denied` | 下記手順。**暫定で `_DO_NOT_USE_README.md` を設置済み** |
| 2 | **禁止版 `blender-mcp.exe` が2プロセス常駐** | ⚠️ 実害なし（現時点） | 下記参照 |
| 3 | **`concept\prismfall.code-workspace` の作り直しが必要** | ❌ 未着手 | 相対パスで**残骸フォルダを含んでいる**。本体を指すよう作り直す |

**1. リネーム手順**（2026-08-13 に実行して `Access denied`。ロックしていたのは
**Claude Code セッションの cwd** と **VS Code が開いていたワークスペース**の2つ）:

```powershell
# VS Code を閉じ、Claude Code を本体ディレクトリで起動し直してから実行
Rename-Item "C:\Users\佐藤　陸\Downloads\prismfall_v06_workspace" -NewName "_OBSOLETE_v06_DO_NOT_USE"
```

**2. `blender-mcp.exe` の常駐**: 出所は本リポジトリではなく **Claude Desktop の拡張**
（`AppData\Roaming\Claude\Claude Extensions\ant.dir.gh.blender.blender-mcp\`）。
2026-08-13 時点では **ポート 9876 を `blender.exe`（公式拡張）が保持しており実害なし**。
ただし **Blender を再起動するとこちらが先に 9876 を掴む可能性がある**。
止めると Claude Desktop の Blender 連携に影響するため、**Ric 判断待ちで未対処**。
確認コマンドは §2 参照（期待値 `blender`）。

---

## 6. 次の着手点 — **A-7 ステップ2: 2ステージ組み立て**

> ステップ1（共通モジュール5種）は **Ric 承認済み**（2026-08-13）。**モジュールは変更しない。**
> ステップ2は**配置だけ**の作業。対象は `STAGE_CRYSTAL_FACTORY` / `STAGE_SHATTERED_PLAINS`
> の**2つのみ**（03〜06 は作らない）。

### 6.1 使えるもの（すべて既存・**新規 geometry を作らない**）

| キー | 寸法 (W×H×D m) | tris | 役割 |
|------|---------------|------|------|
| `MOD_floor_tile` | 2.000 × 0.200 × 2.000 | 84 | 床。**上面が z=0**。ピッチ 2.0 m |
| `MOD_pillar` | 0.866 × 3.000 × 1.000 | 116 | 柱。射線を切る |
| `MOD_pipe` | 4.000 × 1.525 × 0.650 | 192 | 配管。中間層の視線を切る |
| `MOD_rubble` | 1.190 × 0.080 × 1.336 | 56 | 瓦礫。**通過できる**装飾 |
| `MOD_cover_block` | 1.696 × 1.100 × 0.880 | 84 | 遮蔽。**壁**。ビーム射線を切る |
| `CRYS_L`（流用） | 設置面 1.20 m | — | **SHATTERED_PLAINS の landmark に使ってよい**（Ric 承認） |
| `WARP_gate_{bi,one,rand}`（流用） | 開口内径 2.70 m / 下端 z=−0.05 | — | 配置は `docs/09` §2 |

### 6.2 配置の要求（`docs/09` に従う / Ric 指示）

- **3層構造を空間で表現する**（`docs/09` §1）
  **外周＝遮蔽多**（`cover_block` 多め）/ **中間＝主戦場**（`pillar`・`pipe` で射線を切る）/
  **中核＝開けている**（`floor_tile` のみ・遮蔽ほぼ無し）
- **ワープは【平坦面のみ】**（`docs/09` §2.2）。**SHATTERED_PLAINS の高低差との両立に注意。**
  開口下端 z = −0.05 は**歩行面のすぐ下**を通る前提なので、段差の上に置くと破綻する。
- **CRYSTAL_FACTORY**: 中核は**開けた円形広場**（objective 争奪の場）。
  中間は配管・柱が林立して射線が細かく切れる。外周は工場設備の陰。
  ワープ bi×3 / one×1（外周→中核）/ rand×2、巡回者 EXECRATOR×2・WARDEN×1（`docs/09` §5）
- **SHATTERED_PLAINS**: 高台／中段／低地の3段。**高低差は床タイルを別の z に敷いて表現**
  （段差モジュールは新設しない＝ステップ1で確定した方針）。
  中段に `CRYS_L` を林立させて landmark 兼遮蔽に。ワープ bi×2（**平坦面のみ**）/ one×1 / rand×1

### 6.3 🔴 報告すべき実測値（Ric 要求。**推定ではなく実測で出す**）

| # | 実測項目 | 基準 |
|---|---------|------|
| 1 | **最狭通路幅** | **`GM_COREDRILL` スイープ円 2.1476 m + 余裕**を満たすか（タイル2枚=4.0 m が基本） |
| 2 | **高低差の段差量**と、その斜面が**通過可能か** | **`hover_height` = 0.15 m 基準**。0.15 未満＝なめらかに通過 / 以上＝壁 |
| 3 | **各ステージの合計 tris** | **≦ 150,000**（`docs/05` §8.3） |
| 4 | **ワープ設置面が平坦であること** | 設置点の周囲が同一 z か |

### 6.4 実装の型（既存に揃える。逸脱しないこと）

- `tools/stage_build.py`（配置ビルダー＝単一真実源）→ `tools/export_stage.py` に追記 →
  `tools/check_stage_glb.py` に**ステージ用の検査を追加**
- **冪等パターン**: `PF_STAGE_PREVIEW` を使い、**名前で旧オブジェクトを削除してから再生成**
- **`id(f)` でのマテリアル判定は禁止**（§4-1）。マテリアルごとの tris 分布を検査する（§4-2）
- レビュー画像は **`tools/render_stage_review.py` を再利用**（ステージ用に引数化するのが素直）
- ⚠ **A-4.3 の教訓**: 工場（人工）と荒野（自然）で**一律に成り立つ指標かを先に確かめてから**合否に使う。
  例: 「通路幅」は工場では自明だが、開けた荒野では定義が違う。

その後: **A-8 ハザード 2種** → manifest 全登録確認 → 🚪 Ric 承認ゲート → **P1 完了**。

<details>
<summary>（参考）A-7 の設計方針</summary>

- **キットバッシュ方針**: 共通モジュール（床タイル/柱/配管/破片・瓦礫/フェンス/遮蔽ブロック）を作り、
  **組み合わせでステージ差を出す**。個別モデリングは避ける。
- **形状根拠**（モデルシート不在のため）: `concept_03` のサムネイル + `docs/00` §5c の記述。
  寸法は**機体・ワープ・クリスタルの確定寸法との関係**から導出する（A-3 と同じく**設計判断**であることを明記する）。
- **ポリゴン予算**（`docs/05` §8・確定済み）: 床タイル 200 / 柱・構造物 1,000 / 配管・フェンス 500 /
  破片・瓦礫 300 / 遮蔽ブロック 800、**ステージ全体 150,000（配置後の合計）**。
  **モジュール単体は軽く保ち、密度は配置数で作る。** 超過は**書き出し前に検知**する。
- Blender は**環境素体のみ**。ライティング/反射/屈折/重力ギミックは UE。

</details>

---

## 7. 🎬 動画制作フェーズで参照するもの（2026-08-13〜）

**Kling でのゲームプレイ動画制作**にあたり、既存アセットはビジュアル参照として使える。
**すべて `.glb`（glTF 2.0・1 unit = 1 m）** で、`assets/` 配下にコミット済み。

### キービジュアルに直結するもの（優先度順）

| 用途 | パス | 件数 | 備考 |
|------|------|------|------|
| **プレイヤー機体** | `assets/machines/GM_SPINNER.glb` | 1 | **唯一モデルシート実測で確定した機体**（全幅1.35m / 高さ0.35m）。主役はこれ |
| **装着による見た目変化** | `assets/blades/*.glb` | **36** | `BLADE_L{1-4}_T{1-3}_F{1-3}`。L=長さ 0.20/0.30/0.40/0.55 m |
| **Point Monster** | `assets/monsters/*.glb` | **7** | 下表。`MON_ENERGY_ORB` のみ `CRYS_S` を流用（専用 glb なし） |
| **破砕演出（R-7）** | `assets/fracture/*.glb` | **4** | **t=0 で元形状に組み上がる**破片群。飛散は動画側で表現 |

### その他のアセット

| 種別 | パス | 件数 |
|------|------|------|
| 機体（他5種・寸法 `provisional`） | `assets/machines/GM_{TRIEDGE,RINGBLADE,XGEAR,STARBLADE,COREDRILL}.glb` | 5 |
| クリスタル（成長リソース） | `assets/crystals/CRYS_{S,M,L}.glb` | 3 |
| ワープゲート | `assets/warp/WARP_gate_{bi,one,rand}.glb` | 3 |
| ステージ | — | **0（未作成・A-7 で作る）** |
| SENTINEL | — | **0（P1 対象外）** |

**モンスター7体**: `MON_CRYSTAL_SPIDER` / `MON_CORE_MINION` / `MON_BLINK_WASP` /
`MON_SHIELD_CRAB` / `MON_SHARD_GOLEM` / `MON_CRYSTAL_BEHEMOTH` / `MON_APEX_OVERLORD`
（ポイント序列 = **最大差し渡し**の序列になっている＝ R-3。動画でも大きさで強さが伝わる）

**破砕4種**: `FRAC_blade_{lo,hi}` / `FRAC_crystal_{lo,hi}`（`lo`=遠景・軽量 / `hi`=キル演出）

### レビューシート（絵作り資料 / png）

```
assets/machines/GM_SPINNER_review.png          ← 機体の実寸レビュー
assets/machines/GM_SPINNER_preview_persp.png   ← パース
assets/machines/GM_SPINNER_preview_top.png     ← 真上
assets/machines/GM_ROSTER_review.png           ← 6機体そろい踏み
assets/monsters/MON_review.png                 ← モンスター8体の大きさ比較
assets/fracture/FRAC_review.png                ← 破砕プリセット
assets/crystals/CRYS_review.png                ← 機体と並べた実スケール比較
assets/warp/WARP_review.png                    ← ワープゲート3種
assets/gn_trees/GN_Blade_Parametric_preview_persp.png
assets/gn_trees/GN_Blade_Parametric_preview_top.png
assets/gn_trees/GN_Blade_shoulder_review.png
```

### 🔴 動画を作るときに外さないこと

**アセットは「形」しか持っていない。** 色・質感・発光・屈折は**すべて未適用**（UE 側の担当）。
動画で見た目を作るときは `docs/00_ArtDirection.md` に従うこと:

- **配色は紫主導**（環境＝深いバイオレット+黒）。シアンは Common/エネルギー系、**金は Legendary 専用**。
- **レア色**: Common=白/シルバー / Rare=シアン / Epic=紫 / Legendary=金・オレンジ / **Mythic=マゼンタ/ピンク**。
- **視点は斜め見下ろし約65°**・回転トレイル付き。
- **世界観は人工アリーナ**（クリスタル・コロシアム）。神秘的な「崩壊宇宙」ではない。
- **R-7**: **破壊の瞬間を最も美しく**。破砕演出に一番の予算を割く。
- **R-1**: **回転が戦いの核**。動画でも回転が主役に見えること。
- 質感の目標イメージは `concept/ref/ref_fracture.jpg`（破砕）/ `concept/ref/ref_crystal.jpg`（クリスタル）。
- UI を映すなら `concept/concept_02_ui_trigear_ruins.png` の HUD レイアウトと
  モード表記 `"FREE FALL - OPEN WORLD ARENA"`（`docs/00` §2）。

> ⚠️ **動画で決めたことは自動的には仕様にならない。** アートが**システム的主張**（XP・課金・勝敗条件）
> を含む場合、docs 側（R-2 / R-6）が優先する（**R-8**）。動画で新しい設定が生まれたら、
> `docs/06_IntakeConvention.md` の手順で `concept/` に置き、正式に取り込むこと。

---

## 8. セッション終了時にやること

1. **この HANDOFF.md を更新**（現状 / 判断記録 / 既知問題 / 次の着手点）。
2. コミット（1タスク＝1コミット）。**`main` を origin に push する**（先行を溜めない）。
3. `CLAUDE.md` §6 の Status が実態とズレていないか確認する。
   → 2026-08-13 に「A-4 完了が §6 に反映されていない」ズレが発生した。**コミット時に §6 も見る。**
4. Fable0 の定型宣言を出す。
   ```
   [F]検証: <実行した確認と結果 | 未検証+理由>
   [F]揺らぎ: なし | 検出:<内容>
   ```
