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

## 【1】P1 開始：blenderMCP ハンドシェイク検証 — ✅ **完了（2026-08-12）**

> **結論**: 使うのは **Blender 5.1 公式 MCP 拡張**（`bl_ext.user_default.mcp`・Blender 同梱）。
> ahujasid/blender-mcp（`uvx blender-mcp`）は**使わない**（ポート 9876 競合＋プロトコル非互換）。MCP 登録は削除済み。
> 経路は **`tools/bmcp.py`**。詳細は CLAUDE.md §6b。
>
> **毎セッションの前提**: Blender を起動し、Preferences > Add-ons の **"MCP" が有効**であること（:9876 で listen）。
>
> 疎通確認（1行）:
> ```
> uv run --no-project python tools/bmcp.py -c "import bpy; result={'ver': bpy.app.version_string}"
> ```
> 失敗したら: ① Blender 起動中か ② MCP アドオン有効か ③ `Get-NetTCPConnection -LocalPort 9876` が LISTEN か。
> **日本語ユーザ名パスは原因ではない**（実証済み・この線を疑って時間を溶かさないこと）。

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
6機体（GM_SPINNER / GM_TRIEDGE / GM_RINGBLADE / GM_CROSSGEAR / GM_STARBLADE / GM_COREDRILL）を作ります。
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

## 【7】P1 完了後の整備タスク：公式ブリッジ MCP への一本化

> **P1 の途中では着手しない**（P1-2 以降のアセット生成を優先）。P1 の DoD を満たしてから実施する。

```
P1 が完了したので、Blender 連携を整備します。

現状: tools/bmcp.py が Blender 公式 MCP 拡張(:9876, null 終端 JSON)へ直接
Python を送っている。動くが、Claude Code のネイティブ MCP ツールにはなっていない。

やること:
1. https://www.blender.org/lab/mcp-server/ から公式ブリッジ MCP サーバの
   配布形態と正式な MCP クライアント設定を確認（Blender 同梱ではない）
2. `claude mcp add` で登録し、`claude mcp list` が ✔ Connected になることを確認
3. ネイティブ MCP ツール経由で疎通確認（Cube 1個）
4. 通ったら CLAUDE.md §6b を更新し、tools/bmcp.py の役割（廃止 or フォールバック）を決める

移行できない場合は tools/bmcp.py を正式な経路として据え、理由を §6b に記録してください。
```

**なぜ後回しか**: 経路は既に実証済みで P1 の進行を1ミリも妨げない。GN 構築はどのみち Python 記述なので、
ネイティブ MCP ツールでも `bmcp.py` でも作るものは変わらない。**動いている経路を作業途中で差し替えない。**

---

## 運用のコツ

- **1セッション1タスク**。「A-1 とついでに A-2 も」は事故のもと。
- **承認ゲートを飛ばさない**。「まず1つ作って見せて」→ 確認 → 「残りを量産」の順。
- **矛盾を見つけたら止まれ**と伝えておく。勝手に解釈させない。
- 迷ったら `docs/00_ArtDirection.md`（正典）と CLAUDE.md §2（価値階層）に従わせる。

---

## AI 3D生成 作業リスト（Ric のブラウザ作業）

毎回の設定: Material Type = PBR / 1画像1個体 /
完成した GLB は assets/ai_models/ へ配置し CC に一言

### そのまま使える（assets/source_images/ の src を Image to 3D へ）

⚠ 生成設定は **必ず PBR**（Shaded はマップ欠落を生む / docs/13 §7b）

- [x] 1. MON_APEX_OVERLORD ✅ 検品済み（04_10_01 金アクセント+王冠 / 帯 14.0m / 2026-08-14）
- [x] 2. MON_CRYSTAL_BEHEMOTH ✅ 検品済み（agile-glowing-eyes / 2026-08-14）
- [x] 3. MON_SHARD_GOLEM ✅ 検品済み（crab-walker / 対応表確定）
- [x] 4. MON_SHIELD_CRAB ✅ 検品済み（dragon-warrior / 対応表確定）
- [ ] 5. MON_BLINK_WASP_src.png（低解像度のまま一度試す。
       翼の破綻が解像度由来か形状由来かの切り分け）
- [ ] 6. SEN_EXECRATOR_src.png / SEN_CRUSHER_WARDEN_src.png
- [ ] 7. 機体6種（P1版が fallback にあるため最後・クレジット切れ許容）
- [x] （番外）MON_PRISM_SENTRY ✅ 検品済み（Shaded — UE 採否保留）/ MON_CRUSHER_TITAN ✅ 検品済み

### プロンプトで画像を作り直してから 3D 化（低解像度のため）
- [ ] SPIDER → docs/14 §1.1 のプロンプトで高解像度画像を生成 → Image to 3D
- [ ] MINION → docs/14 §1.2 で同上

### 失敗時
- 細部が溶ける → 元画像を大きく単純に（docs/14 §4.3）
- 薄い部品の破綻 → thick を付けて再生成
- 色ずれ → purple-blue をプロンプト前方へ
