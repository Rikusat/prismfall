# CLAUDE.md — PRISMFALL 開発基盤（常時ロード / Fable0 相当）

このファイルは Claude Code が最初に読む恒久基盤。**作業前に必ず該当 docs を読み、価値階層と制約に従うこと。**

---

## 0. プロジェクト概要

**PRISMFALL** — ギア回転型マシンを操作する自由参加型オープンサーバの対戦アクション。
- Stack: **Blender（アセット/MCP）× Unreal Engine 5（実装）× Steam（配信）**
- 触感: ベイブレード的回転ブロール × agar.io 的成長 × MOBA(LOL)的ビルド深度
- 世界観: ガラス/クリスタル/ワープ + 人工アリーナ〜工業廃墟（紫主導・金=Legendary）
- 5本柱（v0.7 確定 / 詳細は `docs/00` §1b）:
  **FREE FALL**(自由参加型オープンワールド) / **GEAR COMBAT**(回転ギアで戦う) / **COLLECT & UPGRADE**(集めて強化) / **STEAL & CUSTOMIZE**(奪ってカスタム) / **RANK & REWARD**(ランキングと報酬)
  ※ KILL STREAK は STEAL & CUSTOMIZE の下位機構。旧 STRATEGY & SKILL は廃止（クラス制と地形戦術が継承）。
- HUD のモード表記: `"FREE FALL - OPEN WORLD ARENA"`（表示文字列。マッチは 540 秒の時限制＝`docs/00` §12d）

体制: **Ric = Director/最終承認** ｜ Claude(設計) = Design Director/Architect ｜ Claude Code = 実装。

---

## 1. ドキュメント索引（読む順）

| # | ファイル | 中身 | いつ読む |
|---|---------|------|---------|
| 00 | `docs/00_ArtDirection.md` | **視覚・UI・世界観の第一正典（最新 v0.7）**。矛盾時はこれが最優先 | 常に最初 |
| 01 | `docs/01_GameDesign.md` | 世界観・コアループ・各システムの設計思想 | 設計理解 |
| 02 | `docs/02_SystemSpec.md` | **数式・FSM・データスキーマ・チューニング定数**（実装の設計図） | 実装前 |
| 03 | `docs/03_DesignDecisions.md` | P0 決定・価値優先階層 | 判断に迷ったら |
| 04 | `docs/04_Roadmap.md` | フェーズ別ロードマップ・リスク | 着手計画 |
| 05 | `docs/05_BlenderAssetSpec.md` | **P1 実行仕様**（blenderMCP でアセット生成） | Blender 作業時 |
| 06 | `docs/06_IntakeConvention.md` | 追加デザイン案の設置ルール（どこに何を置くか） | 資料追加時 |
| 07 | `docs/07_Decisions_v06.md` | **Q-A〜Q-F の確定回答**（機体6/命名/マッチ/モンスター/ブレード/事務） | 迷ったら |
| — | `KICKOFF.md` | 動き出しプロンプト集 | 着手時 |
| — | `data/asset_manifest.json` | **単一真実源**（geometry ↔ DataTable キー） | アセット/実装 |
| — | `concept/` | コンセプトアート + 参照画像（視覚正典の元） | 見た目確認 |

---

## 2. 価値優先階層（判断の最終審級 / 上が下に勝つ）

```
1. 競技的公平性  … R-2 No P2W / R-3 可視化 / サーバ権威チート耐性（これを崩す提案は却下）
2. コア操作感    … R-1 回転が戦いの核 / クラッシュの読み合い
3. 奪う快感・成長 … 近接クラッシュでのみ奪取 / agar.io ループ / R-6 上限
4. 世界観・破壊の美 … R-5 ガラス幾何 / R-7 破砕演出を最優先VFX
5. メタ進行・装飾・利便性（上位を犠牲にして足さない）
```

新仕様を足す時は「この階層のどこに属し上位を侵さないか」を一行で宣言（compliance declaration）。

## 3. 永続制約（R 系・不可侵）

- **R-1** 回転を戦闘の中核に保つ（RPM=戦闘モディファイア）
- **R-2** 性能課金・恒久 power ペイウォールを入れない（強化 +N はインマッチ限定）
- **R-3** 強さは可視化（隠しステータスで勝敗を決めない）
- **R-4** ブレード/機体は必ず割れる・失う（永続無敵資産なし）
- **R-5** アートは常にガラス・光・幾何（紫主導）
- **R-6** 成長は上限（対数ソフトキャップ）
- **R-7** 破壊の瞬間を最も美しく（VFX 予算優先）
- **R-8**（v0.6）アートが正典なのは**視覚・ロースターのみ**。システム/経済（XP・課金・勝敗条件）は docs が優先し、R-2/R-6 を侵す絵の主張は採用しない。

---

## 4. 命名規約（= 単一真実源 / ズレ厳禁）

**Blenderオブジェクト名 = エクスポートファイル名 = manifestキー = UE DataTableキー** を一致させる。

```
ブレード : BLADE_L{len}_T{thick}_F{facet}   (例 BLADE_L3_T2_F2)
マシン   : GM_{NAME}                          (例 GM_TRIEDGE)  ※旧 CORE_* は廃止
クリスタル: CRYS_{size}                       (例 CRYS_M)  ※S/M/L のみ
モンスター: MON_{TYPE}                        (例 MON_SHARD_GOLEM / MON_APEX_OVERLORD)
巡回者   : SEN_{NAME}                         (例 SEN_EXECRATOR)       ※v0.8 追加
                                              ※MON_ とは役割が逆＝獲物ではなく執行者
ステージ : STAGE_{NAME}                       (例 STAGE_CRYSTAL_FACTORY)
アイテム : ITEM_{NAME}                        (例 ITEM_SPEED_ORB)      ※v0.7 追加
ハザード : HAZ_{NAME}                         (例 HAZ_CRYSTAL_SPIKE)   ※v0.7 追加
ワープ   : WARP_gate_{variant}                (例 WARP_gate_bi)
破砕     : FRAC_{source}_{density}            (例 FRAC_blade_hi)
```

## 5. 役割分担（厳守）

- **Blender = 形（geometry）だけ**作る。マテリアル・屈折・発光・破砕挙動は持ち込まない。
- **P1 出力先は `assets/{種別}/`**（blades/machines/crystals/monsters/stages/warp/fracture）。
- **UE = 質感と挙動**。ガラス屈折/発光/Niagara破砕/ネットコード。
- **性能はデータ駆動**（UE DataTable）。ロジックにハードコードしない。

---

## 6. 現在地（Status）

- 設計: **v0.8**（Q-A〜F 全決着 + ④コンセプトアート + ⑤ GM_SPINNER モデルシート + **⑥⑦ SENTINEL モデルシート**取り込み完了）。①〜⑦の全アートが正典化済み。
- **v0.8 = SENTINEL（巡回者）**: 失速したプレイヤーを狩る**第2の死の経路**。`SEN_EXECRATOR` / `SEN_CRUSHER_WARDEN` の2種。**新しい柱ではなく** FREE FALL と GEAR COMBAT を強化する機構（`docs/00` §5g / `docs/02` §2b）。**5本柱は v0.7 のまま**。
- ロースター確定: **6機体**（クラス制・全機3枠）/ **6ステージ** / **モンスター 標準8 + ボス4** / **アイテム6** / **ハザード5** / レア**5段**（Mythic追加）/ 表層stat = SPEED・ATTACK・DEFENSE・**CONTROL**。
- レア色（③準拠）: Common=**白/シルバー** / Rare=**シアン** / Epic=**紫** / Legendary=**金・オレンジ** / Mythic=**マゼンタ/ピンク**。
- ボスは**段階的objective**（120/240/360/450s に B-01→B-04 が順次解禁。`MON_APEX_OVERLORD` 2,000P が終盤の焦点）。
- 次フェーズ: **P1 = Blender アセット生成**（`docs/05` 参照）。UE 未着手でも Blender は着手可。
- **P1 進行中**: **A-1 ブレード36形状** → **A-2 ギアマシン6機体** → **A-3 クリスタル S/M/L** → **A-5 ワープ3種** まで完了（すべて検証パス・Ric 承認済み）。
  残りは **A-6 モンスター8体 → A-4 破砕 → A-7 ステージ01/02 → A-8 ハザード2種** の順。
- 🎨 **マスターマテリアル（7種）**: `METAL_BODY` / `METAL_SUB` / `GLOW_CORE` / `GLOW_LINE` / `BLADE_CRYSTAL`（機体・⑤由来）
  \+ **`CRYSTAL_NODE`**（フィールドのクリスタル・v0.8.3）+ **`WARP_SURFACE`**（ワープの渦面・v0.8.4）。
- 🔴 **bmesh でマテリアルを付けるときの禁止事項**: **`id(f)` で新旧の面を判定してはいけない。**
  BMFace の Python ラッパは GC されると `id` が再利用され、マテリアルが誤配される。
  **面の個数で境界を取る**（`docs/05` A-5.5）。A-2/A-5 で実際に事故った。
- 🔴 **検査は「一覧」ではなく「分布」を見る**: スロット名が揃っていても面が正しく振られているとは限らない。
  **マテリアルごとの tris を数える**こと（`docs/05` A-5.5）。
- ⚠ **A-2 は `GM_SPINNER` のみ承認済み。他5機体は `dims_status: provisional`**（モデルシート未受領）。受領時は `tools/gm_machine.py` の `SPEC` の `width`/`height` を差し替えて再ビルドすれば輪郭ごと追従する。
- 📐 **機体の外周輪郭は一般形1本**: `r(θ) = r_edge + (r_vertex−r_edge)·((cos(lobes·(θ−phase))+1)/2)^sharpness`。`lobes` 0=真円 / 3=三角 / 4=X字 / 6=星型。**対称数を変えるだけで機体差が出る**（`docs/05` A-2.1）。
- **P1 スコープ上限**: モンスター素体は**8体のみ**（`docs/00` §5d.3）、ステージは**01/02 の2つのみ**、ハザードは **SPIKE と LASER_GRID の2つのみ**。アイテムは新規作成なし（A-3 流用）。
- 🔴 **スケールは実メートル**（**v0.8.1 再較正**・`docs/00` §5b-1 / `docs/05` A-1）。
  **全幅（先端間）1.35m**・ソケット半径 **0.38m**・ブレード **L=0.20/0.30/0.40/0.55m**・T=0.02/0.04/0.06m。
  **旧 60/90/120/160 と v0.7.1 の 0.15/0.225/0.30/0.40 はどちらも廃止値**。混在させない。
- 🔴 **「直径」という語を使わない**（`docs/05` §7）。3枚120°等角なので2つの値が別物:
  **全幅（先端間）= √3·R_tip**（見た目・SPEC値）/ **スイープ円直径 = 2·R_tip**（当たり判定・オーラ半径）。
  v0.7.1 でこの取り違えによる較正ミスが実際に起きた（`docs/00` §5b-1.2d）。
- 🔴 **較正ルール**: **前提と独立した実測を必ず1つ持つ。前提から導いた値をその前提で検算しない**（`docs/05` §7）。

### 6b. Blender 接続構成（**実測 / 2026-08-12 検証済み**）

| 項目 | 実測値 |
|------|--------|
| 使用するのは | **Blender 5.1 公式 MCP 拡張** `bl_ext.user_default.mcp`（Blender Lab 製・同梱） |
| Blender | 5.1.2 / `C:\Program Files\Blender Foundation\Blender 5.1\blender.exe` |
| リスナ | `127.0.0.1:9876`（blender.exe 自身が bind） |
| プロトコル | **null 終端 JSON** `{"type":"execute","code":...,"strict_json":true}\0` |
| 経路 | **`tools/bmcp.py`**（`uv run --no-project python tools/bmcp.py <script.py>`） |
| uvx | ✅ PATH 解決済み。**日本語ユーザ名パス問題は発生しない**（実証済み） |

- **Blender 側スクリプトは `result` に JSON 化可能な dict を代入する**こと（公式拡張の仕様。しないと戻り値が空）。
- ❌ **ahujasid/blender-mcp（`uvx blender-mcp`）は使わない**。公式拡張とポート 9876 が競合し、プロトコルも非互換。MCP 登録は削除済み。`scripts\addons\blender-mcp-main\` は**無効のまま残置**（巻き戻し用）。
- 📌 公式ブリッジ MCP サーバへの一本化は **P1 完了後の整備タスク**（`KICKOFF.md` 【7】）。それまでは `tools/bmcp.py` 経由で進める。

## 7. 決定済み事項（**未決なし** / v0.7 時点で全件 Ric 確認済み）

- **✅ Q-1**: 生命は **HP=回転インテグリティ（案A）**。HP0 でシャッター死。RPM は戦闘モディファイア。
  - **v0.8 改訂（案A は維持・破棄していない）**: **死因は常に HP=0。これは不変。**
    `RPMn` は**依然として直接の生命ではない**（RPMn=0 でも即死しない）。
    **ただし失速は執行者（SENTINEL）を呼び、その攻撃は HP を消滅させる**（間接経路が増えただけ）。
    併せて `Cruise_eff = Cruise × (0.4 + 0.6 × HPn)` を導入し、**HP =「速度を維持する能力」**と定義（`docs/02` §1.2b・§2b）。
- **✅ Q-5**: +N 強化は**インマッチ限定**（マッチ終了でリセット / R-2 死守）。アカウント恒久強化は不採用。
- **✅ Q-6**: Mythic の入手は「**ボス撃破 or Mythic 保持者からの奪取のみ**」。
- **✅ 5本柱・HUD モード表記**: v0.7 で確定（§0 / `docs/00` §1b）。
- 方針を変える場合のみ Ric 指示が必要。**それまでは上記を確定値として実装してよい。**
- **Q-A〜F は `docs/07_Decisions_v06.md` で全決着**。要点: 6機体`GM_*`/全機3枠 ・ 時限マッチ540s+シームレス参加 ・ **XPはマッチ内限定**(アカウント恒久強化は却下=R-2) ・ ブレードは36形状のみ(固有名はデータで表現)。
  - ※ Q-D（モンスター）のみ **v0.7 で上書き**: ④昇格により **標準8 + ボス4** に拡張、`MON_ELITE_GUARDIAN`/`MON_CRYSTAL_LORD` は廃止。

## 8. 作業規律

- **1セッション1タスク**。バックアップ→実装→検証→Ric確認 のゲートを踏む。
- 前タスクの成果物は原則触らない。変更は承認ゲート経由。
- 迷ったら §2 価値階層と `docs/00_ArtDirection.md`（正典）に従う。
- **矛盾を見つけたら勝手に解釈せず止まって報告する。**
- 資料追加のルールは `docs/06_IntakeConvention.md`。`inbox/` の未確定案を実装根拠にしない。
