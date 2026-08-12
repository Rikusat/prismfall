# PRISMFALL

ギア回転型マシンで戦う自由参加型オープンサーバの対戦アクション。
**Blender × Unreal Engine 5 × Steam**。

> ベイブレード的回転ブロール × agar.io 的成長 × MOBA(LOL)的ビルド深度。
> ガラス/クリスタル/ワープの世界観（紫主導・金=Legendary）。

## これは何のフォルダか

PRISMFALL の**設計一式**（世界観・システム・データ・アセット仕様・ロードマップ）とコンセプトアートをまとめたもの。**Claude Code に設置して開発を進めるための基盤**。

## フォルダ構成

```
prismfall/                          # ← ワークスペース直下（二重ネストは v0.6 で解消済み）
├─ CLAUDE.md                     # CC が最初に読む恒久基盤(価値階層/制約/命名規約/現在地)
├─ KICKOFF.md                    # ★動き出しプロンプト集(コピペ用)
├─ README.md                     # このファイル
├─ Fable0-3.md                   # 設計思想フレームワーク(汎用・プロジェクト非依存)
├─ docs/
│  ├─ 00_ArtDirection.md         # 視覚・UI・世界観の第一正典(最新 v0.7)★矛盾時最優先
│  ├─ 01_GameDesign.md           # 世界観・コアループ・システム設計思想
│  ├─ 02_SystemSpec.md           # 数式・FSM・データスキーマ・チューニング定数
│  ├─ 03_DesignDecisions.md      # P0 決定・価値優先階層
│  ├─ 04_Roadmap.md              # フェーズ別ロードマップ・リスク
│  ├─ 05_BlenderAssetSpec.md     # P1 実行仕様(blenderMCP でアセット生成)
│  ├─ 06_IntakeConvention.md     # 追加デザイン案をどこに置くかの規約
│  └─ 07_Decisions_v06.md        # ★Q-A〜F の確定回答(Q-D のみ v0.7 で上書き)
├─ data/
│  └─ asset_manifest.json        # 単一真実源(geometry ↔ DataTable キー)
├─ assets/                       # ★P1 出力先(blades/machines/crystals/monsters/stages/warp/fracture/gn_trees)
├─ inbox/                        # 未整理アイデア置き場(実装根拠にしない)
└─ concept/
   ├─ concept_01_star_arena.png             # ①スター型機体 + 人工アリーナ
   ├─ concept_02_ui_trigear_ruins.png       # ②UI(トライギア/工業廃墟)
   ├─ concept_03_catalog_machines_stages.png # ③6機体/6ステージ
   ├─ concept_04_catalog_monsters.png       # ★④最新(標準8+ボス4/アイテム6/ハザード5)
   └─ ref/                        # 質感・VFX参考(ref_crystal / ref_fracture)
```

## いま何をすべきか

設計は **v0.7 で凍結レベル**（①〜④の全コンセプトアートを正典化済み。6機体/6ステージ/モンスター12/アイテム6/ハザード5/レア5段 確定）。
次は **P1: Blender アセット生成**（`docs/05_BlenderAssetSpec.md`）。UE 未着手でも Blender は着手可能。

**→ `KICKOFF.md` のプロンプトをコピペして開始してください。**

⚠️ **P1-1 の前提**: blenderMCP が Claude Code から未接続です（MCP 未登録 / `uvx` が PATH に無い / port 9876 未 LISTEN）。Blender 5.1 本体とアドオンは導入済み。接続復旧が先に必要です。

## バージョン

- 設計 **v0.7**（Q-1〜Q-6 / Q-A〜Q-F 全決着 + ④コンセプトアート取り込み完了）
- **未決なし。** 全項目 Ric 確認済みで、確定値として実装してよい状態。方針を変える場合のみ Ric 指示が必要。

## 5本柱（v0.7 確定）

| # | 柱 | 意味 |
|---|----|------|
| 1 | **FREE FALL** | 自由参加型オープンワールド |
| 2 | **GEAR COMBAT** | 回転ギアで戦う |
| 3 | **COLLECT & UPGRADE** | 集めて強化する |
| 4 | **STEAL & CUSTOMIZE** | 奪ってカスタムする |
| 5 | **RANK & REWARD** | ランキングと報酬 |
