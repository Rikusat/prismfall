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
├─ README.md                     # このファイル
├─ docs/
│  ├─ 00_ArtDirection.md         # 視覚・UI・世界観の第一正典(最新 v0.4)★矛盾時最優先
│  ├─ 01_GameDesign.md           # 世界観・コアループ・システム設計思想
│  ├─ 02_SystemSpec.md           # 数式・FSM・データスキーマ・チューニング定数
│  ├─ 03_DesignDecisions.md      # P0 決定・価値優先階層
│  ├─ 04_Roadmap.md              # フェーズ別ロードマップ・リスク
│  └─ 05_BlenderAssetSpec.md     # P1 実行仕様(blenderMCP でアセット生成)
├─ data/
│  └─ asset_manifest.json        # 単一真実源(geometry ↔ DataTable キー)
└─ concept/
   ├─ concept_ui_v2_trigear_ruins.png  # コンセプトUI②(トライギア/工業廃墟)
   ├─ ref_crystal.jpg            # クリスタル質感の参照(image2)
   └─ ref_fracture.jpg           # 破砕VFXの参照(image1)
```

> 注: コンセプトUI①(スター型機体/人工アリーナ)は別途入手した画像。手元に無いためこのフォルダには未同梱。入手後 `concept/concept_ui_v1_star_arena.png` として追加してください。

## いま何をすべきか

設計は **v0.4 で凍結レベル**。次は **P1: Blender アセット生成**（`docs/05_BlenderAssetSpec.md`）。
UE 未着手でも Blender は着手可能。最初の1タスクは blenderMCP ハンドシェイク検証 → A-1 ブレード GN ツリー確立。

## バージョン

- 設計 v0.4（コンセプトアート①②反映済み）
- 未決: Q-1(HP案A working default) / Q-5(+N はインマッチ限定) — 方針変更のみ Ric 指示要
