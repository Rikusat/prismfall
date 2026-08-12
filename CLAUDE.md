# CLAUDE.md — PRISMFALL 開発基盤（常時ロード / Fable0 相当）

このファイルは Claude Code が最初に読む恒久基盤。**作業前に必ず該当 docs を読み、価値階層と制約に従うこと。**

---

## 0. プロジェクト概要

**PRISMFALL** — ギア回転型マシンを操作する自由参加型オープンサーバの対戦アクション。
- Stack: **Blender（アセット/MCP）× Unreal Engine 5（実装）× Steam（配信）**
- 触感: ベイブレード的回転ブロール × agar.io 的成長 × MOBA(LOL)的ビルド深度
- 世界観: ガラス/クリスタル/ワープ + 人工アリーナ〜工業廃墟（紫主導・金=Legendary）
- 5本柱: FREE FALL / GEAR COMBAT / COLLECT & UPGRADE / STRATEGY & SKILL / RANK & REWARD

体制: **Ric = Director/最終承認** ｜ Claude(設計) = Design Director/Architect ｜ Claude Code = 実装。

---

## 1. ドキュメント索引（読む順）

| # | ファイル | 中身 | いつ読む |
|---|---------|------|---------|
| 00 | `docs/00_ArtDirection.md` | **視覚・UI・世界観の第一正典（最新 v0.4）**。矛盾時はこれが最優先 | 常に最初 |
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
クリスタル: CRYS_{size}                       (例 CRYS_M)
モンスター: MON_{TYPE}                        (例 MON_CRYSTAL_LORD)
ステージ : STAGE_{NAME}                       (例 STAGE_CRYSTAL_FACTORY)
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

- 設計: **v0.6**（Q-A〜F 全決着）。CC 提起の矛盾は解消済み。
- ⚠️ **④のアート（12種モンスター/XP/アイテム/ハザード）は未取り込み**。画像受領後 v0.7 で対応。それまで③ベースで進めてよい。
- ロースター確定: **6機体**（クラス制）/ **6ステージ** / **6モンスター** / レア**5段**（Mythic追加）/ 表層stat = SPEED・ATTACK・DEFENSE・**CONTROL**。
- 次フェーズ: **P1 = Blender アセット生成**（`docs/05` 参照）。UE 未着手でも Blender は着手可。
- **P1 最初の1タスク**: blenderMCP ハンドシェイク検証（Cube1個）→ A-1 ブレード GN ツリー確立 → 36形状バッチ量産。
- blenderMCP: `uvx blender-mcp`（port 9876）。Windows 日本語パス注意（PolySerf 実績流用）。

## 7. 未決（Ric 確認待ち・進めてよいが方針変更は要指示）

- **Q-1**: HP=回転インテグリティ（案A）を working default で確定。案B（完全在来型）にするなら要指示。
- **Q-5**: +N 強化は**インマッチ限定**（R-2 死守）で確定。恒久 RPG 強化にするなら競技モード分離が前提。
- **Q-6**: Mythic の入手は「ボス撃破 or Mythic保持者からの奪取のみ」で確定。
- **Q-A〜F は `docs/07_Decisions_v06.md` で全決着**。要点: 6機体`GM_*`/全機3枠 ・ 時限マッチ540s+シームレス参加 ・ **XPはマッチ内限定**(アカウント恒久強化は却下=R-2) ・ モンスター6種(BOSS=`MON_CRYSTAL_LORD`) ・ ブレードは36形状のみ(固有名はデータで表現)。

## 8. 作業規律

- **1セッション1タスク**。バックアップ→実装→検証→Ric確認 のゲートを踏む。
- 前タスクの成果物は原則触らない。変更は承認ゲート経由。
- 迷ったら §2 価値階層と `docs/00_ArtDirection.md`（正典）に従う。
- **矛盾を見つけたら勝手に解釈せず止まって報告する。**
- 資料追加のルールは `docs/06_IntakeConvention.md`。`inbox/` の未確定案を実装根拠にしない。
