# PRISMFALL

ギア回転型マシンで戦う自由参加型オープンサーバの対戦アクション。
**Blender × Unreal Engine 5 × Steam**。

> ベイブレード的回転ブロール × agar.io 的成長 × MOBA(LOL)的ビルド深度。
> ガラス/クリスタル/ワープの世界観（紫主導・金=Legendary）。

## これは何のフォルダか

PRISMFALL の**設計一式**（世界観・システム・データ・アセット仕様・ロードマップ）とコンセプトアートをまとめたもの。**Claude Code に設置して開発を進めるための基盤**。

## フォルダ構成

```
prismfall/
├─ CLAUDE.md                     # CC が最初に読む恒久基盤(価値階層/制約/命名規約/現在地)
├─ KICKOFF.md                    # ★設置後の動き出しプロンプト集(コピペ用)
├─ README.md                     # このファイル
├─ docs/
│  ├─ 00_ArtDirection.md         # 視覚・UI・世界観の第一正典(最新 v0.4)★矛盾時最優先
│  ├─ 01_GameDesign.md           # 世界観・コアループ・システム設計思想
│  ├─ 02_SystemSpec.md           # 数式・FSM・データスキーマ・チューニング定数
│  ├─ 03_DesignDecisions.md      # P0 決定・価値優先階層
│  ├─ 04_Roadmap.md              # フェーズ別ロードマップ・リスク
│  ├─ 05_BlenderAssetSpec.md     # P1 実行仕様(blenderMCP でアセット生成)
│  ├─ 06_IntakeConvention.md     # 追加デザイン案をどこに置くかの規約
│  └─ 07_Decisions_v06.md        # ★Q-A〜F の確定回答
├─ data/
│  └─ asset_manifest.json        # 単一真実源(geometry ↔ DataTable キー)
└─ concept/
   ├─ concept_03_catalog_machines_stages.png # ★最新(6機体/6ステージ/6モンスター)
   ├─ concept_02_ui_trigear_ruins.png  # UI(トライギア/工業廃墟)
   └─ ref/                        # 質感・VFX参考(ref_crystal / ref_fracture)
```

> 注: コンセプトUI①(スター型機体/人工アリーナ)は未同梱。入手後 `concept/concept_01_star_arena.png` として追加してください。

## いま何をすべきか

設計は **v0.5 で凍結レベル**（6機体/6ステージ/6モンスター/レア5段 確定）。
次は **P1: Blender アセット生成**（`docs/05_BlenderAssetSpec.md`）。UE 未着手でも Blender は着手可能。

**→ `KICKOFF.md` のプロンプトをコピペして開始してください。**
（既に v0.4/v0.5 を設置済みの場合は【0.5】から）

**注**: このzipは**ワークスペース直下に展開**してください（CLAUDE.md が直下に来る形）。二重ネストすると恒久基盤が自動ロードされません。

## バージョン

- 設計 v0.6（Q-A〜F 全決着 / ④アートは未取り込み・受領待ち）
- 未決: Q-1(HP案A) / Q-5(+N インマッチ限定) / Q-6(Mythic入手経路) — いずれも推奨で確定済み、方針変更のみ Ric 指示要
