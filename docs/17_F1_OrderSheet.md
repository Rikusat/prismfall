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

- 実点数 = `data/f1_slot_manifest.json` の counts（単一真実源・**v8 で計 161**）。**バリアント数だけ生成すれば足りる**
  （同カテゴリ内は 08 が決定論で配り分ける。スロットを個別生成する必要はない = 旧 21 + v8 追補 5 = **26 モデル**）。

### §1b v8 追補（docs/21 動画準拠 — 2026-08-16。プロキシ配置済み・発注は Ric 判断）

| category | 用途 | 目標寸法 | スロット数 | 推奨バリアント | スタイル指示 |
|----------|------|----------|-----------|---------------|-------------|
| RING_ARCH | 環状アーチ門（動画の巨大トーラス・回廊に連続配置） | 直径 **26〜42 m**（下部開口 = くぐれる） | 6 | 2 | "Colossal broken ring gate structure, giant vertical torus arch of dark metal with purple crystal teeth lining the inner rim, sci-fi ancient portal ruin, standing on dark mirror plain, PBR, dark background"（参照 = target 動画 t=0〜5s の環状門） |
| TIER_PLATFORM | 多層高架 / 段状タワー（回廊の並走構造） | 直径 **16〜26 m**・3〜4 層 | 6 | 2 | "Multi-tiered circular platform tower, stacked dark metal discs with glowing purple rim lights, dystopian elevated structure ruin, PBR"（参照 = target 動画 t=4〜8s 左右の多層構造） |
| CRYSTAL_SPIRE_TALL | 細長結晶尖塔（地平線密度 = スカイライン） | 高さ **45〜70 m**・細身 | 8 | 2 | "Extremely tall slender purple crystal needle spire, thin faceted glassy shard tower, dystopian mineral skyline element, PBR, dark background"（参照 = target 動画の地平線の針群） |

- 🔴 順序の推奨: RING_ARCH → TIER_PLATFORM → CRYSTAL_SPIRE_TALL（動画の印象への寄与が大きい順）。
- 8 刃機体（GM 系 9 キーの再生成 = 案A）は**別枠の裁定**（docs/21 §6）— 本追補には含めない。

## §2 発注ブロック（21 件 / 🔴 上から順にコピペで生成できる形式 — 並行整備 2-2）

> 各ブロック = 画像生成1回 → Tripo Image-to-3D（**PBR 必須**）1回。ファイル名は raw のまま
> `assets/ai_models/` へ（対応キーは CC が conform 時に付ける）。プロンプトは英語・そのまま貼る。

**01 ORE_SPIRE_L_01**（目標: 高さ 25〜45m の主役尖塔）
`Colossal jagged purple crystal spire cluster, single dominant spike with smaller shards at base, glassy translucent ore, dark rocky root, sci-fi dystopian mineral planet, PBR materials, dark background, game asset`

**02 ORE_SPIRE_L_02**（曲がり・非対称バリアント）
`Massive leaning purple crystal spire, asymmetric jagged formation, translucent glassy facets with internal fractures, dark stone base, dystopian ore planet, PBR, dark background`

**03 ORE_SPIRE_L_03**（双子塔バリアント）
`Twin purple crystal mega-spires fused at the base, glassy ore towers, sharp faceted tips, dark rocky foundation, sci-fi mineral wasteland, PBR, dark background`

**04 ORE_CLUSTER_M_01**（放射クラスタ）
`Cluster of oversized purple quartz crystals radiating from cracked dark ground rock, translucent glassy facets, ore-covered dystopian planet, PBR, game prop`

**05 ORE_CLUSTER_M_02**（低い岩混じり）
`Low wide formation of purple crystals growing through broken dark boulders, mixed rock and glassy ore, dystopian mineral field, PBR`

**06 ORE_CLUSTER_M_03**（鋭い斜め生え）
`Diagonal spray of sharp purple crystal blades erupting from dark slab, aggressive angular ore growth, sci-fi dystopia, PBR`

**07 ORE_SHARD_S_01**
`Small sharp purple crystal shard formation on dark stone, glassy ore fragments, PBR, small game prop`

**08 ORE_SHARD_S_02**（割れ欠けバリアント）
`Broken purple crystal stump with scattered glassy fragments, small ore debris, dark rock, PBR, game prop`

**09 RUIN_PYLON_01**（直立・頂部崩落）
`Ruined colossal sci-fi truss pylon tower, broken collapsed top, dark weathered metal with faint conduit seams, hyper-civilization megastructure remains, dystopian, PBR`

**10 RUIN_PYLON_02**（傾き・座屈）
`Buckled leaning mega pylon ruin, twisted dark metal truss, ancient hyper-technology tower remains, dystopian battlefield, PBR`

**11 RUIN_PYLON_03**（結晶浸食バリアント）
`Ancient metal truss tower ruin partially overgrown with purple crystal veins, ore corrosion consuming hyper-civilization structure, PBR`

**12 RUIN_ARCH_01**
`Massive broken sci-fi archway bridge fragment, span structure with snapped ends, ancient hyper-technology ruin, dark metal and stone, PBR`

**13 RING_PLATFORM_01**
`Circular elevated platform ruin on short pylons, sci-fi ancient arena structure, dark metal deck with broken edges, PBR`

**14 NEST_CORE_A**（管轄A: 重厚・粉砕者の巣）
`Giant dormant energy core orb encased in brutal heavy metal cage, massive riveted dark armor plates, ancient guardian nest artifact, translucent crystal shell glimpses, PBR`

**15 NEST_CORE_B**（管轄B: 整然・守護者の巣）
`Giant dormant energy core orb in precise geometric crystalline cage, orderly lattice frame of dark metal, ancient sentinel nest artifact, PBR`

**16 NEST_CORE_C**（管轄C: 尖鋭・槍騎士の巣）
`Giant dormant energy core orb pierced by lance-like crystal spikes, aggressive angular cage, ancient guardian nest artifact, dark metal, PBR`

**17 DEBRIS_PILE_01**
`Pile of dark industrial rubble and broken machinery fragments with small purple crystal growth, dystopian battlefield debris, PBR, game prop`

**18 DEBRIS_PILE_02**（大型スラブ瓦礫）
`Heap of collapsed concrete-like dark slabs and bent metal beams, sparse purple crystal shards, ruin debris pile, PBR`

**19 MEGA_SPIRE_01**（結晶主体）
`Impossibly tall crystalline mega-spire monument, hyper-civilization skyscraper ruin piercing dark sky, purple translucent crystal fused with black metal framework, PBR`（参照 = kling v0 遠景都市）

**20 MEGA_SPIRE_02**（遺構主体）
`Colossal ruined arcology tower, dark metal super-structure with crystal-invaded floors, broken crown, dystopian hyper-civilization landmark, PBR`

**21 NEST_PILLAR_01**
`Ancient monolithic pillar of layered dark metal and glowing crystal veins, guardian nest marker obelisk, dystopian sci-fi, PBR`
- 検品時の conform 目標は本表の寸法帯。四足・横長型は高さでなく**最大差し渡し**で conform（CLAUDE.md §6）。
- ⚠ ポリ数は記録のみ（Nanite 前提）。リメッシュ・メッシュ編集は禁止（docs/13 §4）。

---

## §3 v10.2 追加の発注要件（2026-08-17）

### 3a. 🔴 新規機体（GM_*）の必須項目 — マテリアル slot 分離

以後の機体発注では**必ず**次を仕様に含める（これがあると発光マスク生成すら不要になり、
docs/16 §8h の問題が**上流で消える**）:

```
Output the model with SEPARATE MATERIAL SLOTS:
  slot 1 "core"    : the central gem / power core
  slot 2 "crystal" : the blades and crystalline parts
  slot 3 "metal"   : armor, frame, mechanical parts
Do not merge them into a single material. Keep one UV set.
```
- 併せて **y-up・前方 +X・原点は接地面中心**を指定すると `conform_gear_axis` が恒等で通る
  （指定が効かない生成器でも、こちらの conform で正規化されるので必須ではない）。

### 3b. Guardian のリグ付き再生成（案2 確定 / 3D AI Studio「リギング & アニメーション」）

**発注ブロック（コピペ用）**:
```
Rig this creature for game animation and export a rigged, animated GLB.
Skeleton: a single root bone, a spine chain, and INDEPENDENT limbs
  (four legs, each with hip / knee / ankle joints) plus a head and a tail if present.
Skin weights: max 4 bone influences per vertex, normalized.
Animation clips (loopable where noted):
  1) idle            (loop, 2-3 s, subtle breathing / weight shift)
  2) walk            (loop, 1.0-1.5 s per cycle, heavy quadruped gait)
  3) run             (loop, 0.6-0.9 s per cycle)
  4) attack_windup   (0.8-1.2 s, rear up and raise the forelimb / hammer)
  5) attack_hit      (0.3-0.5 s, slam down)
  6) turn_in_place   (loop or 1 s, pivot the body)
Keep the bind pose Y-up, facing +X. Keep the original silhouette and materials.
```
- **出力形式**: GLB（スキン + アニメーション同梱）。テクスチャは埋め込み。
- **寸法**: 全高 12.0m 相当（正規化出力なら conform でスケールを合わせる）。
- **検品**: `py -3 tools/check_skeletal_glb.py <glb>`（docs/13 §10 の 7 項目）。
- **最初の 1 体 = SEN_CRUSHER_WARDEN**（理由 = docs/24 §6.1）。

### §3d 🔴 Guardian リグ付けモデルの発注（残り 2 体 / v12.1 追加・優先度つき）

**なぜ必要か**: 現在スケルタル化されているのは **WARDEN 1 体だけ**。残り 2 体は静的メッシュのままで
**動いても変形しない**（不具合25 で Ric が「静止している」と受け取った原因 = docs/24 §9）。
3 体で見た目の格が揃わないと、管轄ごとの怖さの差が「実装の未完成」として読まれる。

| 優先 | 個体 | 全高 | 役割 | 発注理由 |
|------|------|------|------|---------|
| **1** | **`SEN_CORE_KEEPER`** | 10.0m | 中央〜北の管轄（Ric が最も遭遇する） | 録画でも画面内に居た。**次に差し替えるならここ** |
| 2 | `SEN_VOID_LANCER` | 9.0m | 東の管轄 | 遭遇頻度は低いが 3 体揃えの最後 |

**発注文（§3b のプロンプトをそのまま使い、下の 2 点だけ差し替える）**:
1. 造形の指定 = 既存の静的メッシュ（`SEN_CORE_KEEPER_ai` / `SEN_VOID_LANCER_ai`）の**見た目を踏襲**。
2. 🔴 **三角形数は 10 万以下**（§3c）。WARDEN は 197 万で、**実走で透明化の遠因**になった
   （コンパイルが終わらない）。**軽い方が良い**という要件は品質ではなく**成立条件**である。

**受領後の手順**（CC 側は自動）: `assets/ai_processed/guardian_motions/<KEY>_rig.glb` に置き、
モーション 4 種（walk / run / turn / look_around）も同じリグで出力して同フォルダへ。
`py -3 tools/xgear_ready.py --field f2` で取り込み・検証・差し替えまで走る（定義表の編集も不要）。

### §3c 🔴 リグ付きモデルの**密度**要件（v11.1 追加 / 2026-08-17 実測）

受領した `SEN_CRUSHER_WARDEN_rig.glb` は **1,967,054 三角形 / 1,020,104 頂点**（78MB）だった。
キャラクター 1 体としては桁違い（通常は 10 万三角形程度）。
⚠ **ただし現状の fps 低下（27fps）の主因ではない**ことを実測で確認している
（モーション ON 37.3 / OFF 37.2 / Nanite 37.1 / **静的メッシュに戻して 37.0ms** = 差が出ない）。
密度要件は「将来モーションと個体数が増えたときに破綻しないため」の予防措置として定める。
以後の発注では次を明記する:

- **三角形数の目標: 10 万以下**（キャラクター 1 体として通常の水準。3D AI Studio の
  ポリゴン数設定を「低め」にする / Smart Low-Poly を使う）。
- 受領後の対処（CC 側で自動化済み）: **スケルタル Nanite を有効化**して読み戻し確認
  （`12_import_guardian_motions.py` の `enable_nanite`）。それでも重い場合は LOD 生成を検討。
- 検品ツールにも密度を出す（`check_skeletal_glb.py` に三角形数の表示 = 次回改修）。

## §4 Guardian モーションの発注順（v11 / 2026-08-17）

受領済み（v11.2 / 2026-08-17 実測尺）= **look_around 12.50s** / **walk 1.90s** / **run 1.03s** /
**turn 3.10s**（4 本すべて 41 骨が素体と完全一致 = 同一リグ）。
**残りは attack → leap → sweep → idle → hit** の順で 1 本ずつ発注する。
共通指定: **同じリグ（3D AI Studio オートリグ v1.0・二足歩行）で出力** / GLB /
**バインドポーズは y-up・前方 +X・原点は足元** / スキン影響 ≤4。

| 優先 | motion_id | 内容 | 尺の目安 | ループ | ルートモーション | 用途（FSM） |
|------|-----------|------|---------|--------|----------------|-------------|
| ✅受領 | `walk` | 重量級の二足歩行。1 歩ずつ踏みしめる | **1.0〜1.5s / 1 周期** | **要ループ**（周期が繋がること） | **不要**（移動は C++ が担当。その場歩行で出力） | Patrol / Chase |
| 2 | `attack` | 大ハンマーの**振りかぶり → 叩きつけ**。振りかぶりで一度止まる | 1.5〜2.5s（振りかぶり 1.2s 相当を含む） | 不要 | 不要 | Attack（**windup 1.2s へ自動フィット**） |
| ✅受領 | `run` | 突進用の走り。前傾・大股 | 0.6〜0.9s / 1 周期 | **要ループ** | 不要 | Charge |
| 4 | `leap` | 踏み切り → 空中 → 着地の 3 相（1 本でも可） | 2.0〜2.5s | 不要 | 不要（放物線は C++） | Leap |
| 5 | `sweep` | 背後への **180° 振り向き + 薙ぎ払い** | 1.0〜1.5s | 不要 | 不要 | Sweep |
| 6 | `idle` | 待機。呼吸・重心の揺れ（現在は look_around を低速代用中） | 2〜3s | **要ループ** | 不要 | `*`（既定） |
| 7 | `hit` | 被弾のけぞり | 0.4〜0.8s | 不要 | 不要 | （将来） |

**3D AI Studio への指定文（コピペ用）**:
```
Same rig as the previous export (biped v1.0). Output GLB with the animation only-style clip:
  <motion name/description>. Duration <x> s. <Loopable: yes/no — make the last pose match the first>.
  IN-PLACE animation (no root translation). Keep bind pose Y-up, facing +X, origin at the feet.
```
- 受領後: `assets/ai_processed/guardian_motions/SEN_CRUSHER_WARDEN_<motion_id>.glb` に置き、
  `data/guardian_motions.txt` の該当コメント行を有効化して `ready --field f2`（docs/24 §7.3）。

---

## §5 王（THE KING）の顕現アセット — **docs/30 裁定後に発注**

> 正典 = `docs/30_The_King.md`。**裁定 K-4（命名 `KING_` の新設）が通るまでキー名は暫定。**
> 発注は **K-Step1（触手）→ K-Step2（目）→ K-Step3（扉）** の順（docs/30 §8 = 最小で恐怖が成立する順）。

| キー | 静的/リグ | 三角形上限 | 目標寸法 | 備考 |
|------|---------|----------|---------|------|
| `KING_TENDRIL_01` / `_02` | **静的**（v1） | 各 15,000 | 全高 14m / 12m | 伸長・揺れは C++。**原点 = 根元（接地面中心）** |
| ✅ **`KING_EYE_01`（受領済み 2026-08-20）** | 静的 | 実測 **1,947,496** | bbox **0.961×0.979×0.977（ほぼ球）** / 原点 **中心** ✅ | 🔴 **瞳の分離なし（1 メッシュ）**・意匠は**石肌に眼が多数散る**多眼球 → 「眼球ごと回す」へ読み替え（docs/30 §20.3・§21.3）。⚠ 実配置は **120m**（角径の実測 = docs/30 §21.2） |
| `KING_PUPIL_01` | 静的 | 8,000 | 差し渡し 18m | C++ が 1位 の方へ向ける |
| ✅ **`KING_GATE_01`（受領済み 2026-08-19）** | 静的 ×**1** | 実測 **1,957,465** | 全高 **120m** / 幅 78.6m / 厚み 37.0m | 🔴 **1 メッシュで届いた**（左右に分かれていない）→ 開閉方式は docs/30 **裁定 K-8**。再発注は §K-05（条件付き） |

🔴 **静的で始める理由**: 不具合23（スケルトン未紐付け）・25（スキンド Nanite で透明）・
28（前進の焼き込み）は**すべてリグ経路で起きた**。恐怖の成立に骨は要らない。

### K-01 `KING_TENDRIL_01` / `_02`（触手 / 静的・2 変種）

`Colossal writhing tentacle erupting from cracked ground, dark chitinous surface
with violet crystalline growths along its length, tapered tip, wet organic
texture, roots of glowing violet light spreading at its base, cosmic horror,
vertical composition, PBR`

- ⚠ **原点は根元（接地面中心）**。伸長を C++ の Z スケールで行うため、根元から先端へ
  素直に伸びる形状にすること（途中で大きく曲がると伸長が破綻する）。
- ⚠ `_02` は同仕様で「やや傾いた」変種（見た目の反復感を消すため）。

### K-02 `KING_EYE_01` / `KING_PUPIL_01`（目 / 静的・2 パーツ）

`Colossal alien eye behind a stone gate, glassy crystalline sclera with violet
veins, deep black slit pupil with an inner glow, wet organic surface, unsettling,
cosmic entity, hyper-detailed, PBR`

- ⚠ **瞳（pupil）を独立メッシュとして出力**すること（追尾のため）。
- ⚠ 眼球は正面向きの半球で可（背面は見えない = 予算を正面へ寄せる）。

### K-03 `KING_GATE`（天の扉 / 静的）— ✅ **受領済み・発注不要**

`Colossal ancient stone double door floating in a dark sky, carved with an
intricate Tree of Life relief, weathered granite with glowing violet inlay in
the carved grooves, monumental scale, symmetrical, cracked edges, cosmic horror
gateway, hyper-detailed stone carving, PBR`

- ⚠ **左右 1 枚ずつ生成**すること（開閉を C++ が行うため合体メッシュ不可）。
- ⚠ 蝶番側の端面が平面であること（合わせ目が見えるとスケール感が壊れる）。
- 参考画像 = Ric 提供の石扉（生命の樹）。`concept/` へ配置のこと。

### K-04（v2 / リグ版の触手を発注する場合のみ）

```
Rig this tentacle for game animation and export a rigged, animated GLB.
Skeleton: a single root bone at the base and a chain of 6-8 bones to the tip.
Skin weights: max 4 bone influences per vertex, normalized.
Animation clips:
  1) emerge   (0.4 s, from fully retracted below ground to full height)
  2) idle     (loop, 2-3 s, slow writhing)
  3) retract  (0.8 s, sink back below ground)
Keep the bind pose Y-up, base at the origin. **All clips must be in-place**
(the base bone must not translate horizontally). Keep the original silhouette.
```

🔴 **最後の一文（in-place 指定）は不具合28 の再発防止。移動系クリップの発注文に必ず入れる。**
受領後は `py -3 tools/conform_motion_inplace.py --check` と
`py -3 tools/measure_gait.py` を通してから取り込むこと（前進の焼き込み / 歩調の較正）。


### K-05（**条件付き**）`KING_GATE_L` / `_R` — 左右分割版の再発注

> 🔴 **docs/30 裁定 K-8 で「案A（再発注）」が選ばれた場合のみ発注する。**
> CC 推奨は **案D（再生成ゼロで両開き）** なので、既定では**発注しない**。

**⚠ 発注時に必ず守ること（これを外すと使えないものが届く）**:

1. 🔴 **「2 回生成して左右にする」は不可**。AI 生成は同じ意匠を 2 回再現できないため、
   別々に生成した半分同士は**彫刻が一致せず、合わせると継ぎ目が破綻する**。
2. 🔴 **1 回の生成で、左右 2 オブジェクトに分けて出力させる**こと。プロンプト末尾に以下を必ず付ける:

```
Output the door as TWO SEPARATE OBJECTS in the same file: "gate_left" and "gate_right",
split exactly along the vertical centre seam. Both halves must share one continuous carving
so that they align perfectly when closed. Do not merge them into a single mesh.
Keep each half's origin at its own hinge edge (the outer vertical edge), not at its centre.
```

3. 原点の指定（上記 3 行目）は**回転で開かせるため**。中心原点だと C++ 側で毎回オフセット計算が要る。
4. 意匠は受領済みの `KING_GATE_01`（生命の樹＋黄道十二宮＋中央の縦シーム）を**踏襲**すること。
5. 受領後は `tools/check_gate_king_glb.py` で **[③ 左右分割] が ✅ になること**を確認してから conform する。

### K-06 `KING_PILLAR_01`（王の柱 / 静的）— 🔴 **Ric が作成予定**

> 正典 = `docs/30` §18（触手 → 柱への設計変更）。**動かないものを触手と呼ばない**という裁定に基づく。

| 項目 | 値 |
|------|-----|
| 種別 | **静的メッシュ**（リグ不要。動きは足さない = 柱として設計する） |
| 期待寸法 | **全高 18m / 直径 6.4m**（半径 3.2m）。conform は等倍のみ |
| 三角形数 | **≤ 60,000**（Nanite 前提なら超過も受理 = docs/13 §4） |
| 生成方式 | **Text-to-3D 推奨**。柱は形が単純で参照画像の制約が少なく、
Image-to-3D より**寸法比を指定どおりに出しやすい**（扉は Image-to-3D で縦横比が 1.527 になった前例） |
| 分離原則 | **適用しない**（扉と違い可動部が無い。1 メッシュでよい） |
| 原点 | **根元（接地面中心）**。伸長を C++ の Z スケールで行うため |
| バリアント | **2〜3 種**あると反復感が消える（`_01` `_02` `_03`） |

```
Colossal alien pillar erupting from the ground, dark obsidian-like stone shaft with
violet crystalline veins running up its length, faceted irregular surface, ore-industrial
dystopia crossed with a hyper-advanced civilisation, monolithic and unnatural, the
appearance of something that does not belong to this world, glowing violet fissures near
the base, vertical composition, PBR
```

- ⚠ **根元から先端へ素直に伸びる形**にすること（途中で大きく曲がると C++ の伸長が破綻する）。
- ⚠ 上端は**割れた/尖った**形が望ましい（「生えてきたもの」に見える。切り揃えると人工物になる）。
- 受領後: `tools/check_gate_king_glb.py` で寸法・分割・マテリアルを検品 →
  `tools/conform_static_front.py` で conform（Transform のみ）→ manifest 登録 → スロット差し替え。
- **アセット到着までは現行プロキシ（円柱）で数値調整を進める**。差し替えは
  `XGearTendril.cpp` の `SetStaticMesh` 1 箇所（スロット方式）。

---

## §6 打ち上げ球（`docs/27` §8 / Ric 指示 2026-08-20）— 🔴 **Ric が作成予定**

### F-01 `ORB_GLASS_01`（打ち上げ球 / 静的）

| 項目 | 仕様 |
|---|---|
| **置き場** | 🔴 **`assets/ai_models/gear_orb/`**（v26 の規約で **git には入らない**。`tools/asset_ledger.py --update` を回すと台帳へ自動登録される — 走査は `assets/` 全体なので**新フォルダでも漏れない**） |
| conform 後 | `assets/ai_processed/ORB_GLASS_01_ai.glb` |
| 命名 | `ITEM_` でも `HAZ_` でもない新種。**`ORB_`** を提案（`CLAUDE.md` §4 の命名規約に追加 = 裁定要） |
| 素体寸法 | 任意（**配置時にスケール指定**。`ORBL_DiaM` 提案 1.6m） |
| 形 | 🔴 **ガラス型の球体**（Ric 明示）。多面カットのクリスタル球が世界観に合う（`docs/00` R-5 = ガラス・光・幾何） |
| 内部 | **中心に発光コアが見えること**（準備 3.0s の段階的発光を*内側から*出すため。`docs/16` §8h「内部から光る」の系譜） |
| マテリアル | 1 slot 可（実測どおり全 glb は 1 slot）。**BaseColor は無彩色〜淡色**にすること 🔴 |
| テクスチャ | BaseColor / ORM / NormalGL（既存の 3 枚構成。⚠ `NormalGL` の `orm` 部分一致の罠 = `docs/16` §8j） |

🔴 **BaseColor を無彩色にする理由**: 球の色は**機体カラーで動的に着色する**（`docs/27` §8.3
「色が効果を教える」）。素体に色が焼かれていると**機体ごとの色分けが濁って学習が成立しない**。
これは `GM_*` の彩度キー emissive（`docs/16` §8h）と同じ扱い — **色はランタイムで与える**。

### 発注文（3D AI Studio / コピペ用）

```
A single hollow glass orb for a futuristic combat game. Faceted crystal sphere,
transparent outer shell with visible internal geometry. A small glowing core
suspended at the center. Colorless / neutral white glass — NO strong hue.
Clean industrial-scifi design, sharp geometric facets, no organic shapes.
Single object, centered at origin, no base or stand.
PBR / Mesh Ultra / Texture Max.
```

⚠ **受領後の検品**: `tools/check_ai_glb.py` + `tools/conform_static_front.py`。
到着までは**プロキシ**（球メッシュ + 発光マテリアル）で実装を進める（スロット方式）。
