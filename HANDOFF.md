# HANDOFF — PRISMFALL セッション引き継ぎ（**単一の真実**）

> **Fable0 規定**: セッション**開始時に必ず読み、終了時に必ず更新する**。
> ここに書かれていないことは「引き継がれていない」とみなす。
> ゲート未達で次段階へ進まない。通過判定は証拠付き。
>
> Last updated: **2026-08-13** / 設計 **v0.9.0** / フェーズ **P1（Blender アセット生成）— 進行中**

---

## ▶ 開発再開済み（2026-08-13）— 🔴 次は **A-7 ステップ2 の作り直し**

Kling 動画フェーズによる中断（2026-08-13）は**終了**。開発を再開している。

| 項目 | 内容 |
|------|------|
| **現在地** | P1: **A-1〜A-6 完了** + **A-7 完了**（①モジュール5種=Ric承認済 / ②2ステージ組み立て） |
| **次の着手点** | 🔴 **A-7 ステップ2 の障害物配置を レーングラフ方式で作り直す** → **§6**（設計は承認済み・そのまま実装） |
| **残り** | ステージ作り直し → `MON_CRYSTAL_HARVESTER` → A-8 → manifest → 🚪 承認 → P1 完了 |

**決着済みなので再検討しないこと**:
- ✅ **A-7 のスコープ** = 「共通モジュール + 組み立て済み2ステージ」（Ric / 2026-08-13）。
- ✅ **A-7① モジュール（7種）は完了・Ric 承認済み**。**A-8 で作り直さない。**
  🔴 **A-7② の障害物配置のみ §6 で作り直し中**（すり鉢テラス・傾斜帯・ドームは実装/検証済みなので触らない）。
- ✅ **ステージのポリゴン予算** = `docs/05` **§8.3**（**250,000 = 配置後の合計**）。旧 150,000 は**直径 60 m 時代の値で v0.9.2 に改訂済み**（経緯のみ記録・現行値ではない）。
- ✅ **ステージの形状根拠** = `docs/05` **A-7.1 / A-7.1b**（画像から寸法を導出しない / `provisional`）。
- ✅ **`hover_height` = 0.15 m**（`docs/02` §1c.4）。**段差の通過閾値**でもある。
- ✅ **`docs/10_CoreIdentity_v091.md` は優先度最高**（`docs/00` に次ぐ）。照合済み・判断7件は適用済み。
- ✅ **Guardian は 8.0 / 12.0 m・脚部は浮遊**（`Bipedal` 不採用）。
- ✅ **ブレードは3枚**（12枚案は不採用）。**`GM_XGEAR` → `GM_CROSSGEAR`**（再書き出し済み）。
- ✅ **谷は廃止。高低差は傾斜帯で接続し全方位から昇降できる**（`docs/09` §6）。
- ✅ **床は「リングごとに平坦テラス + 短い傾斜帯」**方式（タイルを傾けない）。**実装・検証済み。**
- ✅ **ステージ予算 250,000**（`docs/05` §8.3。直径 100 m 確定で面積が 2.8 倍になったため改訂）。
- ✅ **傾斜は 3.0〜4.3°**（上限は `atan(hover/TILE)` で決まる。8° は到達不可能だった）。実装値 **4.00°**。
- ✅ **モジュールは7種**（`MOD_floor_tile_4m` = 2.25 tris/m² を追加。床の単価を 1/9 に）。
- ✅ **配置はレーングラフ方式**（散らして隙間を作るのではなく、レーンを引いて外側を埋める）。
- ✅ **中核を貫く直径 28 m の直線は残してよい**（意図的な決戦場）。r=14〜20 の帯でふさぐ。
- ✅ **連結性 > 見通し**。両立しないなら**止まって報告**する。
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
- **v0.9.0**。①〜⑦の全コンセプトアートが正典化済み。`data/asset_manifest.json` の `version` も 0.9.0。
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
| A-7 ①| 共通モジュール **7種** | ✅ **Ric 承認済み**（2026-08-13） | `assets/stages/MOD_*.glb` 7件（5種 532 tris ＋ `MOD_floor_tile_4m` / `MOD_dome_shell`） | 全項目パス |
| A-7 ②| 2ステージ組み立て | 🔴 **作り直し中**（§6） | `STAGE_CRYSTAL_FACTORY` **149,820** / `STAGE_SHATTERED_PLAINS` **151,096** tris | 🔴 **NG 3件**（独立再計算・2026-08-13 実測） |
| **A-8** | **ハザード 2種** | ⬜ **レーングラフ完了後** | — | — |
| A-9 | SENTINEL 2種 | ❌ **P1 対象外** | 枠のみ `assets/sentinels/` | — |

> 🔴 **A-7② の実測（出荷 glb 直読み・`tools/check_stage_assembled.py`）**: 旧記載の 87,844 / 125,514 は**ドーム・テラス導入前の古い数値**だった。現行の出荷物の実測は上表のとおりで、**検査は 3 件 NG**:
> - `all_warps_flat` … **両ステージ NG**。ゲート足元の床タイルが 1〜3 枚欠損している（黙って落ちる欠陥＝silent cap と同種）
> - `within_stage_budget` … PLAINS が旧予算 150,000 を超過。**予算 250,000 へ是正済みなので現在は解消**
> レーングラフ方式の作り直し（§6）で床とワープを再配置し、**`all_warps_flat` は再検証で必ず合否確認する**（Ric 指示）。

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

### tools/ の構成（A-8 もこの型を踏襲する）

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

## 6. 次の着手点 — **A-7 ステップ2 の作り直し（レーングラフ方式）**

> **Ric 承認済みの設計。設計し直さずそのまま実装すること。**
> 前提はすべて解決済み: 予算 **250,000**（`docs/05` §8.3）/ `MOD_floor_tile_4m` 追加済み /
> 傾斜 **3.0〜4.3°**（実装値 4.00°）。

### 6.0 なぜ方式を変えるのか（実験結果・再検討しない）

| 施策 | 最長見通し |
|------|-----------|
| リング状クラスタ（初期） | 91.5 m |
| 障害物を 203 → 253 に増やす | **80.5 m**（ほぼ効かない） |
| 半径にジッタを入れる | 75.5 m |

**増やす方向では効かない。** `MIN_GAP` 2.40 m のレーンは定義上どこにでも空くので、
**散らしたクラスタの「隙間」ではレーンの直線性を制御できない**。

```
旧: クラスタを散らす → 「隙間」がレーンになる       → 直線性を制御できない
新: レーンを先に曲線で引く → 「レーン以外」を埋める → 直線性を設計で決められる
```

### 6.1 段階1: レーングラフを引く

#### 主レーン（放射・4本）— **直線ではなく弧**

```
r(t) = R_CORE + (R_OUTER − R_CORE) · t          t ∈ [0, 1]
θ(t) = θ0 + SWIRL · t

R_CORE = 14.0   R_OUTER = 50.0
SWIRL  = 0.55 rad ( ≈ 31° )
θ0     = 0, π/2, π, 3π/2            （4本・90° 間隔）
SWIRL の符号は**隣接レーンで交互**（+, −, +, −）
```

t=0→1 で 31° ねじれる螺旋。**接線方向が連続的に変わるので、レーンに沿った長い直線が取れない。**
符号を交互にすることで**レーン間の隙間も直線化しない。**

#### 連絡レーン（リング方向）— 🔴 **途切れさせる**

**全周がつながる環状レーンを作らない**（環状レーンが 90 m 直線の主因だった）。
各リング半径で**円弧セグメントを 3 本だけ**、各 **60° 幅・120° 間隔**。**隣のリングとは 60° ずらす。**

| リング | 半径 | 弧の方位 |
|--------|------|---------|
| MID 連絡 | r ≈ 29.0 | `[0°–60°] [120°–180°] [240°–300°]` |
| OUTER 連絡 | r ≈ 46.0 | `[60°–120°] [180°–240°] [300°–360°]` ← **ずらす** |

**幅はすべて 2.40 m 以上**（`LANE_W = 2.40`）。

### 6.2 段階2: レーン以外を埋める

**「隙間に置く」のではなく「レーン以外は原則ふさぐ」。**

```
1. 判定グリッド 0.25 m を作る
2. 各セル中心について**レーン中心線までの最短距離**を解析的に計算する
      lane if  dist <= LANE_W/2 + MARGIN     MARGIN = 0.35   ( ≥ セル対角 0.354 )
3. lane でないセルにクラスタを敷き詰める
4. 中核 (r <= 14) と各テラスの一部は「意図的な広場」として除外する
```

🔴 **グリッドは 0.25 m。0.5 m では粗すぎる**（Ric 指摘）。
レーン幅 2.40 m に対し 0.5 m 量子化だと境界のギザつきで**実効幅が 2.40 を割る**。
さらに **`MARGIN = 0.35`（セル対角以上）を足してレーン側に安全余裕**を取り、
**量子化誤差でレーンへはみ出さない**ようにする。

🔴 **中核の縁（r = 14〜20）を最優先で詰める**（Ric 指示）。
中核を貫く**直径 28 m の直線は残ってよい**（そこは意図的な決戦場）。
28 m は目標 40 m の 70% なので、**残り 12 m を中核の外側でふさげば達成できる**。
**中核の縁そのものには障害物を置かない**（中核は開けたまま / `docs/09` §1）。
**r = 14〜20 の帯で確実にふさぐ**ことで、中核内部は開けたまま外へ抜ける直線だけを断つ。

### 6.3 段階3: 検査（🔴 **優先順位が決まっている**）

| 優先 | 検査 | 基準 |
|------|------|------|
| **1** | **`lane_connectivity`** | 中核 ↔ 外周が**レーンのみで到達可能**。**袋小路は I-2 違反であり見通しより重い** |
| **2** | `longest_sight_line` | **≤ 40 m**（**合否化**する） |
| **3** | `lane_min_width` | ≧ **2.40 m** |

🔴 **1 と 2 が両立しない場合は止まって報告する。**
**連結性を犠牲にして見通しを達成することは認められていない**（Ric 明示）。

既存の検査は維持: `terrace_is_flat` / `slope_deg_in_range`(3.0〜4.3) /
`max_adjacent_step`(<0.15) / `budget_total`(**≤250,000**) / ワープ設置面の平坦性 /
必須配置の欠落なし（`required_rejected` が空）。

### 6.4 🔴 実装で想定される罠（Ric 指摘・先に潰す）

1. **占有グリッドの粗さ** → 0.25 m ＋ `MARGIN 0.35`。**実効レーン幅を必ず実測して報告する。**
2. **クラスタ同士が壁を作って別の直線を生む** → **充填後に必ず `longest_sight_line` を再測定する。**
   「レーンは曲げたから大丈夫」と仮定しない。埋めた結果できた壁が新しい直線になりうる。
3. **傾斜帯とレーンが交差する箇所で段差バグ（帯またぎ）が再発しやすい**
   → 粗いタイルは**「2×2 が同一帯に完全に収まる場合のみ」**の規則を維持する
   （破ると 0.28 m ＝ 2段ぶんの壁ができる。実際に発生した）。

### 6.5 予算の見積り（250,000 に対して）

| 項目 | tris |
|------|------|
| 床（中核・傾斜帯 2 m ＋ 中間・外周 4 m） | 約 87,000 |
| ドーム | 2,688 |
| ワープ | 約 18,000 |
| **障害物に使える残り** | **約 140,000**（≒ 遮蔽 1,600 個） |

**この残量が方式変更を可能にしている前提**（従来は残り 5 万しかなかった）。

### 6.6 実装の型

`tools/stage_build.py`（配置・単一真実源・固定シード `20260813`）→ `tools/export_stage.py`
→ `tools/check_stage_assembled.py`（出荷 glb 直読みで独立再計算）→ `tools/render_stage_layout.py`

- すり鉢の敷設（`lay_bowl` / テラス3リング + 傾斜帯）と `place_dome` は**実装済み・検証済み**。
  **作り直すのは障害物の配置だけ**（`_ring_clusters` を置き換える）。
- 使えるモジュールは **7種**（`MOD_floor_tile` / `MOD_floor_tile_4m` / `MOD_pillar` /
  `MOD_pipe` / `MOD_rubble` / `MOD_cover_block` / `MOD_dome_shell`）＋ `CRYS_L` / `WARP_gate_*` 流用。

<details>
<summary>（参考）作り直し前の実測値</summary>

| | FACTORY | PLAINS |
|---|---|---|
| テラス平坦性 | ✅ | ✅ |
| 傾斜角 | 4.00° | 4.00° |
| 最大段差 | 0.14 m | 0.14 m |
| 合計 tris | 149,820 | 151,096（旧予算 150,000 を超過） |
| 最長見通し | 90.5 m | 90.5 m |

</details>

---

### 6.7 タスク2: `MON_CRYSTAL_HARVESTER` の追加（Ric 承認済み）

**第6の型「放射結晶体」を新設**。`A-3` の GN 資産から安く作れ、`has_weak_core` がそのまま効く。

| 項目 | 値 |
|------|----|
| 全高 / 幅 | **1.2 m / 1.2 m**（モデルシート準拠） |
| 重量 | 380 kg |
| **ポイント** | **25P**（`BLINK_WASP` 20 と `SHIELD_CRAB` 35 の間） |
| BEHAVIOR | **Neutral・Evasive**（逃げる敵。追いかける必要がある） |
| ドロップ | クリスタルブレード（レア）/ クリスタルフィン（コモン）/ エネルギーポイント |
| 弱点 | **Dark Violet Core**（中央の菱形露出コア）→ **独立パーツに分ける** |
| 正典 | `concept/modelsheet/monsters/MON_CRYSTAL_HARVESTER_modelsheet.png` |

- 🔴 **スコープは8体を維持。** `MON_ENERGY_ORB` は `CRYS_S` 流用で**新規 geometry ゼロ**なので、
  **素体の実作成数は変わらない**（Point Enemy は9種になるが、作る素体は8体のまま）。
- 🔴 **サイズ序列の monotonic 検査に組み込むこと**（R-3）。
  1.2 m は `SHIELD_CRAB` 1.15 と `SHARD_GOLEM` 1.60 の間。**最大差し渡し**で測る（`docs/05` A-6.5）。
- 更新先: `docs/00` §5d / `docs/05` A-6 / `data/asset_manifest.json` / `tools/mon_monster.py`

---

### 6.8 その後

**A-8**（ハザード2種 `HAZ_CRYSTAL_SPIKE` / `HAZ_LASER_GRID`）→ manifest 最終確認 →
🚪 Ric 承認ゲート → **P1 完了**。※ A-8 は**まだ着手していない**。

<details>
<summary>（参考）作り直し前のステージ実測値</summary>

|  | FACTORY | PLAINS |
|---|---|---|
| クラスタ数 | 41 | 31 |
| レーン幅 | 2.4192 m | 3.0700 m |
| 最大段差 | 0.0000 m（**平面＝I-2 未実装**） | 0.1250 m（**階段状・谷あり＝I-2 違反**） |
| 合計 tris | 89,164 | 120,240 |
| 最長見通し | **61.5 m** | **49.5 m** |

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
| 機体（他5種・寸法 `provisional`） | `assets/machines/GM_{TRIEDGE,RINGBLADE,CROSSGEAR,STARBLADE,COREDRILL}.glb` | 5 |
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
