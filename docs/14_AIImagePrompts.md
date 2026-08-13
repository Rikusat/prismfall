# X-GEAR / PRISMFALL — AI 画像生成プロンプト集（docs/14）

> 用途: **Image to 3D（3D AI Studio 等）へ入れる元画像**を生成 AI で作るときのプロンプト置き場。
> 位置づけ: `docs/13`（AI アセットパイプライン）の付属。**視覚の正典は `docs/00`**（紫主導・
> ガラス/クリスタル/幾何・レア色）— プロンプトは必ずこの視覚言語コアを含めること。
> Document version: v1.0（骨組み。⚠ 本書は今回のセッションで新設した — §1.1/§1.2 の
> プロンプト本文は下書きであり、Ric の改稿を前提とする）

---

## 0. 🔴 本プロンプト集の主用途（Ric 裁定 2026-08-14）

1. **切り出し元画像が低解像度な個体の高解像度化**（SPIDER / MINION 等）
2. **既存画像に無いバリエーションの新規生成**

🔴 **既存画像がある個体は「切り出し → Image to 3D」を優先する**（本書は補助手段）。

### 生成画像の共通要件（Image to 3D の成功率に直結）

- **1画像 = 1個体**。文字・ラベル・枠・UI を入れない
- 単一個体の全身が画面中央、**周囲に余白**、暗背景（カタログの視覚言語のまま）
- 斜め 3/4 view が基本（Image to 3D が立体を推定しやすい）
- **視覚言語コア**を必ず含める: 紫/バイオレット主導・ガラス/クリスタルの透過質感・
  発光コア・黒〜暗紫の背景・人工アリーナの被造物感（`docs/00` §4・§10・§11）

---

## 1. 低解像度個体の高解像度化（裁定 2026-08-14 / 判断2）

| 個体 | 方針 |
|------|------|
| **MON_CRYSTAL_SPIDER** | 🔴 **案B**: §1.1 のプロンプトで高解像度画像を新規生成 → Image to 3D |
| **MON_CORE_MINION** | 🔴 **案B**: §1.2 で同上 |
| **MON_BLINK_WASP** | **まず案A**: 既存 `MON_BLINK_WASP_src.png`（155px）で一度 3D 化を試す。破綻したら案Bへ。**翼が 3D 化の鬼門**のため、解像度が原因か翼が原因かを切り分ける |

> 理由（Ric）: 小型雑魚2種（SPIDER/MINION）は画面出現頻度が最も高く、崩れた 3D は目立つ。

### 1.1 MON_CRYSTAL_SPIDER（下書き / Ric 改稿前提）

```
A single crystal spider creature, full body, centered, 3/4 view.
Low crouching eight-legged silhouette, segmented dark gunmetal armor plates,
translucent violet crystal shards growing from its back, one glowing violet
core on the front of its body. Glass-like refraction, purple-dominant
palette with cyan energy accents, dark navy background, no text, no frame,
no UI, concept art style of a crystal-tech arena creature, high detail.
参照: assets/source_images/MON_CRYSTAL_SPIDER_src.png（構図・色の正）
```

### 1.2 MON_CORE_MINION（下書き / Ric 改稿前提）

```
A single small humanoid crystal construct, full body, centered, 3/4 view.
Upright compact silhouette, dark metal torso and limbs, one bright glowing
violet core exposed in the chest, translucent purple crystal shards on the
shoulders and back. Glass-like refraction, purple-dominant palette, dark
navy background, no text, no frame, no UI, concept art style of a
crystal-tech arena creature, high detail.
参照: assets/source_images/MON_CORE_MINION_src.png（構図・色の正）
```

## 2. バリエーション新規生成（枠のみ / 必要になったら追記）

- ボス VOID_SENTINEL / NEO_TYRANT の高解像度化（現 src は 112〜114px。まず案Aで試し、破綻したらここへ）
- ステージ小物・ハザードのバリエーション（P2 以降）

## 4. 失敗時の対処（Image to 3D が破綻したとき / `KICKOFF.md` 作業リストから参照）

### 4.1 薄い部品の破綻（翼・刃・フィン）

プロンプトに **thick** を付けて再生成する（例: `thick crystal wings`）。
Image to 3D は紙のような薄物を最も苦手とする。厚みを盛った画像から生成し、
薄さの表現は UE のマテリアル（透過・屈折）に任せる。

### 4.2 色ずれ（紫が別色に寄る）

**purple-blue をプロンプトの前方へ**移動する（プロンプトは前方ほど重みが強い）。
配色の正典は `docs/00` §4・§11（紫主導 / 金は Legendary 専用）。

### 4.3 細部が溶ける

**元画像を大きく・単純に**作り直す。細部密度を落とし、シルエットの大きな読み
（`docs/00` の視覚言語コア）だけ残した画像の方が 3D 化は安定する。
細部は UE 側の質感（Nanite/Lumen・マスターマテリアル）で復元する方針。
