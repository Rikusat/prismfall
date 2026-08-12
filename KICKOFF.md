# 動き出しプロンプト集（設置後にそのまま貼る）

> このフォルダを Claude Code のワークスペースに置いた後、最初に投げるプロンプト。
> **コピペしてそのまま使えます。**

---

## 【0】まず最初に investigate させる（推奨・1回だけ）

```
このリポジトリは PRISMFALL というゲームの設計一式です。
まず CLAUDE.md を読み、次に docs/00_ArtDirection.md（正典）→ docs/02_SystemSpec.md の順で読んでください。
concept/ の画像4枚も確認してください（concept_04_catalog_monsters が最新・最優先。ref/ は質感参考）。

読み終えたら、実装作業には入らず、以下だけを報告してください:
1. このプロジェクトの現在地（どのフェーズで、次に何をすべきか）
2. 設計文書間で矛盾・抜けを見つけた箇所（あれば具体的に）
3. P1 着手にあたって私（Ric）に確認すべきこと

コードもファイルもまだ作らないでください。
```

**なぜ最初にこれか**: いきなり実装させると設計を読まずに走る。まず全体を頭に入れさせ、**矛盾を洗わせる**のが最も事故が少ないです。

---

## 【0.5】設計を再設置した直後（差分確認）

```
設計を更新しました。docs/07_Decisions_v06.md を読んでください。

確認だけお願いします（実装はまだ）:
- 以前指摘した矛盾（CORE_*/GM_* の命名、スロット枠数、レア段数、ボス名、出力先パス）が解消されているか
- まだ残っている矛盾があれば指摘してください

問題なければ P1-1（Cube ハンドシェイク）に進みます。
```

> ✅ **v0.7 時点で上記5点はすべて解消済み**（`docs/00_ArtDirection.md` §13 SUPERSEDES 参照）。

---

## 【1】P1 開始：blenderMCP ハンドシェイク検証

> ⚠️ **前提（未達）**: blenderMCP は現状 Claude Code から**未接続**。以下を先に済ませること。
> 1. `winget install --id=astral-sh.uv -e` → 新シェルで `uvx --version` 確認（現在 `uvx` が PATH に無い）
> 2. `claude mcp add blender -e BLENDER_PORT=9876 -- cmd /c uvx blender-mcp`
> 3. Blender 5.1 起動 → blender-mcp アドオン有効化 → サイドパネルで **Connect**（port 9876）
> 4. Claude Code を再起動（MCP ツール再読込）
>
> ※ blender-mcp は Blender 3.x/4.x 想定。**Blender 5.1 での動作は要検証**。失敗時は日本語パスより先にバージョン互換を疑う。

```
P1 に着手します。docs/05_BlenderAssetSpec.md を読んでください。

最初のタスクは「blenderMCP の接続確認」だけです。
- blenderMCP に接続し、単純な Cube を1つ生成してください
- 生成できたら、接続構成（ポート・アドオン状態）を報告してください
- Cube 以外は何も作らないでください

接続が失敗したら、原因の切り分け手順を提示してください（過去に Windows 日本語ユーザ名のパス問題がありました）。
```

---

## 【2】A-1 ブレード GN ツリー構築（P1 の本命）

```
docs/05_BlenderAssetSpec.md の A-1（ブレード）に取り組みます。

目的: 単一の Geometry Nodes ツリー「GN_Blade_Parametric」を作り、
Length(L1-L4) / Thickness(T1-T3) / Facets(F1-F3) の3パラメータで
全ブレード形状を生成できるようにすること。

制約:
- Blender は「形」だけ作ります。マテリアル・発光・屈折は作らないでください（UE側）
- 薄いガラス板が破砕映えする形状にしてください（concept/ref/ref_fracture.jpg 参照）
- 命名規約は CLAUDE.md §4 厳守

まずツリーを1つ作り、代表3形状（BLADE_L1_T1_F1 / BLADE_L3_T2_F2 / BLADE_L4_T3_F3）を
生成して見せてください。36形状の量産はツリーを私が承認してからです。
```

---

## 【3】承認後：36形状バッチ量産

```
GN ツリーを承認します。data/asset_manifest.json の blades.library にある
36形状すべてをバッチ生成し、glTF で assets/blades/ に書き出してください（出力先は assets/{種別}/ 固定）。

- エクスポート設定は docs/05_BlenderAssetSpec.md §3 に従ってください
- ファイル名 = オブジェクト名 = manifest キー を完全一致させてください
- 完了したら、生成できたもの／できなかったものを一覧で報告してください
```

---

## 【4】A-2 ギアマシン（6機体）

```
docs/05_BlenderAssetSpec.md の A-2 に進みます。
6機体（GM_SPINNER / GM_TRIEDGE / GM_RINGBLADE / GM_XGEAR / GM_STARBLADE / GM_COREDRILL）を作ります。
※ 機体数・命名・枠数は docs/07_Decisions_v06.md で確定済み（6機体・GM_*・全機3枠）。

- 中央ハブは共通モジュールにして、機体差は外周輪郭とハブ装飾で出してください
- ブレードソケットは全機体3枠・120°等角・原点基準（UE Socket 用に規則性厳守）
- concept/concept_03_catalog_machines_stages.png のシルエットに合わせてください

まず GM_SPINNER 1機だけ作って見せてください。承認後に残り5機です。
```

---

## 【4.5】A-6 モンスター素体（**8体のみ**）

```
docs/05_BlenderAssetSpec.md の A-6 に進みます。
ロースターは12種ですが、P1 で作るのは p1:true の8体だけです（data/asset_manifest.json 参照）:
MON_ENERGY_ORB / MON_CRYSTAL_SPIDER / MON_CORE_MINION / MON_BLINK_WASP /
MON_SHARD_GOLEM / MON_SHIELD_CRAB / MON_CRYSTAL_BEHEMOTH / MON_APEX_OVERLORD

- concept/concept_04_catalog_monsters.png のシルエットに合わせてください
- ボスは MON_CRYSTAL_BEHEMOTH を基準形にし、B-02/B-03 は P2 以降の派生に回します
- 残り4体（DEFENSE_DRONE / PLASMA_HOUND / VOID_SENTINEL / NEO_TYRANT）は作らないでください

まず MON_CRYSTAL_SPIDER 1体だけ作って見せてください。承認後に残り7体です。
```

---

## 【5】UE が触れるようになったら：P0 技術スパイク

```
UE5 が使えるようになりました。docs/04_Roadmap.md の P0 を実行します。

2つの技術検証だけを行ってください（ゲーム実装はまだしない）:
1. Blender→UE 疎通: assets/blades/ の1つを glTF でインポートし、Nanite 有効化＋
   仮ガラスマテリアル割当まで通るか確認
2. ネットコード実測: ダミー Actor を 20/50 体 replicate し、帯域とFPSを計測

結果を数値で報告してください。docs/04_Roadmap.md §3 の想定と合っているか評価もお願いします。
```

---

## 【6】新しいデザイン案を追加した時

```
concept/ に新しいアートを追加しました（ファイル名: ○○）。

差分を読み取り、docs/00_ArtDirection.md を更新してください。
- 既存設計と矛盾する点があれば、勝手に決めずに指摘してください
- 影響する docs/02_SystemSpec.md と data/asset_manifest.json も同期してください
- バージョンを上げ、SUPERSEDES 表に上書き関係を記録してください
```

---

## 運用のコツ

- **1セッション1タスク**。「A-1 とついでに A-2 も」は事故のもと。
- **承認ゲートを飛ばさない**。「まず1つ作って見せて」→ 確認 → 「残りを量産」の順。
- **矛盾を見つけたら止まれ**と伝えておく。勝手に解釈させない。
- 迷ったら `docs/00_ArtDirection.md`（正典）と CLAUDE.md §2（価値階層）に従わせる。
