# 追加デザイン案の設置ルール（Intake Convention）

> 今後 Ric が新しいアート・設計案・参考資料を追加する時に**どこへ置くか**の規約。
> 目的: 置き場所が決まっていれば、Claude / Claude Code が**探さずに正しく読める**。

---

## 0. 早見表（迷ったらここだけ見る）

| 追加するもの | 置き場所 | 命名例 |
|-------------|---------|--------|
| **コンセプトアート**（UI・機体・世界観の絵） | `concept/` | `concept_{通番}_{内容}.png` |
| **参考画像**（質感・VFX・他作品参考） | `concept/ref/` | `ref_{対象}.jpg` |
| **設計案の走り書き**（未整理のアイデア） | `inbox/` | `YYYY-MM-DD_{題材}.md` |
| **確定した設計文書** | `docs/` | `NN_{名前}.md`（Claude が採番） |
| **アセット定義・データ** | `data/` | `*.json` |
| **Blender 実出力**（glTF等） | `assets/{種別}/` | 命名規約（CLAUDE.md §4）準拠 |
| **UE プロジェクト** | `unreal/` | UE 標準構成 |

---

## 1. `concept/` — 視覚正典（最重要）

**ここに入れた最新の絵が「正典」になる。** ただし **正典の適用範囲は限定される**（v0.6 決定 Q-A）。

| 領域 | どちらが勝つか |
|------|---------------|
| **視覚・ロースター**（機体の見た目/数、ステージ、モンスター種、レア色、UIレイアウト） | **アートが勝つ** |
| **システム・経済**（HP/成長曲線/課金/XP/勝敗条件/ネットコード） | **docs が勝つ**（R-2/R-6 を守るため） |

> アートが**システム的主張**（例: アカウントXP、恒久強化、タイマー有無）を含む場合、それは**提案であって仕様ではない**。docs 側が優先し、採否は明示的に判断する。

```
concept/
├─ concept_01_star_arena.png            # ①スター型機体 + 人工アリーナ（※未同梱・入手後追加）
├─ concept_ui_v2_trigear_ruins.png      # ②トライギア + 工業廃墟 UI
├─ concept_catalog_v3_machines_stages.png # ③GEAR MACHINE CATALOG（最新）
└─ ref/                                  # 質感・VFX 参考（後述）
```

**命名ルール**: `concept_{通番}_{内容を表す英語}.png`
- 通番は**受領順**（新しいほど優先度が高い）。
- 内容は `ui` / `machines` / `stage` / `blade` など何を示す絵かが分かる語を入れる。

**追加した時にやること**: 会話で「`concept/` に○○を追加した」と伝える。Claude が差分を読み取り `docs/00_ArtDirection.md` を更新する（**アートを入れただけでは設計に反映されない**）。

### `concept/ref/` — 参考画像
質感・VFX・他作品の参考。**正典ではなく「目標イメージ」**として扱う。
現在: `ref_fracture.jpg`（破砕VFX）, `ref_crystal.jpg`（クリスタル質感）
※ 現状は `concept/` 直下にあるが、増えたら `ref/` に移動する。

---

## 2. `inbox/` — 走り書き置き場（未整理OK）

**思いついた案をそのまま投げる場所。** 整形不要・箇条書き・日本語で構わない。

```
inbox/
└─ 2026-08-12_blade-synthesis-idea.md
```

- Claude がここを読んで**設計文書に昇格させる**（`docs/` へ）。昇格したら `inbox/` の元ファイルは `inbox/archive/` に移す。
- **重要**: `inbox/` の内容は**まだ確定仕様ではない**。Claude Code は `inbox/` を実装根拠にしてはいけない（`docs/` に昇格して初めて有効）。

---

## 3. `docs/` — 確定設計（Claude が管理）

**Ric が直接置くことは基本ない。** Claude が `inbox/` やアートを元に作成・更新する。

- 採番は Claude が管理（`00_` が正典、番号が若いほど上位）。
- 既存文書の改訂は**バージョンを上げて追記**（v0.4→v0.5 のように履歴を残す）。旧記述は消さず「SUPERSEDES 表」で上書き関係を明示する。

---

## 4. `data/` — 単一真実源

`asset_manifest.json` = geometry ↔ DataTable キーの対応表。
**手で編集しない。** Claude / Claude Code が命名規約に従って更新する。

---

## 5. `assets/` `unreal/` — 実装成果物（P1以降で生成）

```
assets/
├─ blades/ machines/ crystals/ monsters/ stages/ warp/ fracture/
unreal/
└─ Content/ Source/
```
Blender の書き出しは `assets/{種別}/`、命名は CLAUDE.md §4 の規約厳守。

---

## 6. 追加時のワークフロー（推奨）

```
1. ファイルを上表の場所に置く
2. 会話で一言伝える（例: "concept/ に新しい機体案を追加した"）
3. Claude が差分を読み、docs/00_ArtDirection.md を更新（版を上げる）
4. 影響する docs/02_SystemSpec.md・data/asset_manifest.json を同期
5. 衝突（既存設計と矛盾）があれば Claude が指摘し、判断を仰ぐ
```

**やってはいけないこと**
- `docs/` を直接書き換えてバージョン管理を壊す（Claude に依頼する）
- `inbox/` の未確定案を実装依頼する（先に `docs/` へ昇格）
- アートを置いただけで反映されたと考える（**必ず一言伝える**）
