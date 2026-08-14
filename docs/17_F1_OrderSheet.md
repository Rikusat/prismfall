# docs/17 — F-1 3D AI Studio 発注シート（Ric 用 / 2026-08-16）

> **これを見て生成するだけでスロットが埋まる**ためのシート。手順:
> ① 下表のプロンプトで画像生成（各カテゴリ「バリアント数」枚）→ ② 3D AI Studio（Tripo）で
> Image-to-3D（🔴 **必ず PBR を選ぶ** = docs/13 §7b）→ ③ raw GLB を `assets/ai_models/` へ →
> ④ CC が検品フロー（conform・band 実寸化）→ `assets/f1_final/{CATEGORY}_{番号}.glb` →
> ⑤ `08_swap_f1_slots.py`（ドライラン → 本実行）で自動差し替え。
> スタイル共通則: **既存美術と接続**（紫主導 / 結晶・ガラス幾何 = R-5。ゾーン色相の発光は UE 側の
> マテリアルで付けるため、**モデル自体は紫〜無彩色でよい**。Emissive は出力されない = 仕様どおり）。

| category | 用途 | 目標寸法（conform 先） | スロット数 | 推奨バリアント | スタイル指示（画像生成プロンプト例・英語推奨） |
|----------|------|----------------------|-----------|---------------|---------------------------------------------|
| ORE_SPIRE_L | 管轄縁のランドマーク鉱石 | 高さ **25〜45 m** | 12 | 3 | "Colossal jagged purple crystal spire cluster, glassy translucent ore, sharp faceted shards erupting from dark rocky base, sci-fi dystopian mineral planet, PBR, dark background" |
| ORE_CLUSTER_M | 鉱石クラスタ | 高さ **6〜12 m** | 30 | 3 | "Cluster of oversized purple quartz crystals growing from cracked dark ground rock, translucent glassy facets, ore-covered dystopian planet, PBR" |
| ORE_SHARD_S | 小鉱石スキャッタ | 高さ **1.5〜3 m** | 51 | 2 | "Small sharp purple crystal shard formation, glassy ore fragments on dark stone, PBR, game prop" |
| RUIN_PYLON | 廃メガパイロン（超文明遺構） | 高さ **30〜50 m** | 9 | 3 | "Ruined colossal sci-fi truss pylon tower, broken top, dark weathered metal with glowing conduit seams, hyper-civilization megastructure remains, dystopian, PBR"（参照 = kling v1_03 両翼の塔） |
| RUIN_ARCH | 回廊の門アーチ | スパン **20〜35 m** | 3 | 1 | "Massive broken sci-fi archway bridge fragment spanning a dark plain, ancient hyper-technology ruin, dark metal and stone, PBR"（参照 = kling v0_10 のアーチ橋） |
| RING_PLATFORM | 環状プラットフォーム遺構 | 直径 **20〜30 m** | 3 | 1 | "Circular elevated platform ruin on short pylons, sci-fi ancient arena structure, dark metal, broken edges, PBR"（参照 = STAGE_DOME_ref_a のリング） |
| NEST_CORE | 巣コア（Guardian の帰還点） | 直径 **8〜14 m** | 3 | 3（**管轄別に1個ずつ**: 重厚/整然/獣性） | "Giant dormant energy core orb encased in crystalline cage, ancient guardian nest artifact, dark metal frame with translucent crystal shell, PBR"（参照 = 06_32 の抱持コア） |
| DEBRIS_PILE | 瓦礫遮蔽（≥1.10 m 維持） | 高さ **2〜5 m** | 24 | 2 | "Pile of dark industrial rubble and broken machinery fragments with small purple crystal growth, dystopian battlefield debris, PBR" |
| MEGA_SPIRE | 見上げる超構造物（垂直性の柱） | 高さ **60〜90 m** | 3 | 2 | "Impossibly tall crystalline mega-spire skyscraper ruin, hyper-civilization monument piercing dark sky, purple translucent crystal fused with black metal framework, PBR"（参照 = kling v0 遠景都市の尖塔群） |
| NEST_PILLAR | 巣の垂直モノリス | 高さ **30〜45 m** | 3 | 1 | "Ancient monolithic pillar of layered dark metal and glowing crystal veins, guardian nest marker obelisk, dystopian sci-fi, PBR" |

- 実点数 = `data/f1_slot_manifest.json` の counts（単一真実源・計 **141**）。**バリアント数だけ生成すれば足りる**
  （同カテゴリ内は 08 が決定論で配り分ける。141 スロットを個別生成する必要はない = 合計 **21 モデル**）。
- 検品時の conform 目標は本表の寸法帯。四足・横長型は高さでなく**最大差し渡し**で conform（CLAUDE.md §6）。
- ⚠ ポリ数は記録のみ（Nanite 前提）。リメッシュ・メッシュ編集は禁止（docs/13 §4）。
