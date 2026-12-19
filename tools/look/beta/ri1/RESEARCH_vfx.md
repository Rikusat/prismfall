> RI1 段 0 の調べ（2026-12-19・読むだけの調べ役の返りをそのまま保存・コードの行は 99e4e0de の時点）。親（CC）が読み直して確かめた所は DESIGN_ri1.md に書く。

# X-GEAR CC の VFX の一覧（C++ を読んだだけ・UE とビルドは走らせていない）

## 0. 読み方と前提

- 行の根拠は「ファイル名:行番号」で書く。ファイル名の頭の `XGearCC` は略す（例: `CombatView6.cpp:702` は `tools/ue/cpp_src/XGear/XGearCCCombatView6.cpp` の 702 行目）。
- 「既定で出るか」は、口（cvar）の既定値を条件の鎖に当てはめて読んだ結果。実際の画面では確かめていない。使った既定値は次のとおり。
  - `xgear.CCFxLook` 2（`Cfg.cpp:27-29`）
  - `xgear.CCFxSet` 3（`Fx2.cpp:35`。配る版は 3 で固定 = 口ごと無い `Fx2.cpp:31-40`）
  - `xgear.CCFxGap` 1（`Fx2.cpp:86-87`）
  - `xgear.CCFxTune` 1（`Fx2.cpp:88-89`・Cheat の印あり）
  - `xgear.CCFxTune3` 1（`Fx2.cpp:91-92`）
  - `xgear.CCFxDefMesh` 1（`Fx2.cpp:81-82`）
  - `xgear.CCFxP1` 7（`Cfg.cpp:941-943`）
  - `xgear.CCFxShard` 1（`Cfg.cpp:1027-1029`）
  - `xgear.CCFxStatusShell` 0（`CombatView6.cpp:37-39`）
  - 規則: `xgear.CCTune` 255（`Cfg.cpp:833`）・`xgear.CC5t` 47（`Cfg.cpp:828`）
- この既定値のときの見えの器（`CombatView.cpp`）の門の値:
  - `bS2v` = 真（`CombatView.cpp:481`）・`bSk8` = 真（`CombatView.cpp:482`）
  - `bX2Sk` = 偽（`CombatView.cpp:458`。`CCFxSet` が 5 以上のときだけ真）
  - `bGapX2` = 真（`CombatView.cpp:459`）・`bTnF` = 真（`CombatView.cpp:460`）・`bX2Wall` = 真（`CombatView.cpp:463`）
  - ただし `bGapX2` と `bTnF` が真になるのは、X2 の資産が読めた時だけ（`X2Ready`・`TuneReady`）。資産が欠けていれば、C++ の線の版へ落ちる。
- 描き方の記号は依頼のとおり: (a) Niagara / (b) メッシュ + 動的な材 / (c) 手続きメッシュ / (d) C++ の線（DrawDebug・LineBatcher）/ (e) HUD / (f) 点・スポットの光 / (g) デカール / (h) 後処理。
- 「X2 の器」= `X2Draw`・`X2DrawSM`（`CombatView5.cpp:170-209`・`CombatView6.cpp:66-104`）。
  - Niagara ではない。C++ が毎フレーム、静的メッシュの部品（使い回す池・上限 160 個 `CombatView5.cpp:179`）を置き、材のパラメータ（Col・P0〜P3）を書く。
  - メッシュ `SM_X2_*`（Crystal_0〜3・Ring・RingThin・RingMid・Tube・Ribbon・Disc・HexDome・DomeS など）は、`tools/vfx/x2_meshes.py` の手続きで作った網。UE の中では `UXGearCCVfxBuild::BuildMesh`（`VfxBuild.cpp:1364`）が組む。
  - 材 `M_X2_*`（CrystalD_N・CrystalS_N・FloorRing_N・Beam_N・HullFx_N・Glyph_N・Road_N・Column_N・Curtain_N・Aura_N・Dome_N・ScanWall_N・Xray_N ほか）は、`tools/vfx/x2_shaders.py` の式から `tools/ue/30_build_cc_vfx2.py` が作る。
  - 依頼の 4 分類では「材 + メッシュ」に当たる。ただし Ric の定義（Niagara の系でない仮の物）には当てはまる。Ric の名指しの 2 つ（アサルトの E・ドローン）も、この器で描かれている。
- 「C++ の線」= `CombatView.cpp` の 1 枚の手続きメッシュ（`UProceduralMeshComponent`・`CombatView.cpp:37`）に、カメラへ向けた細長い四角（`Quad` / `QuadT` = `CombatView.cpp:589-609`）を足して描く線。
  - 材は 1 つ = `M_XG_CCViewEmissive`（`CombatView.cpp:226`・作るのは `tools/ue/21_build_cc_view_emissive.py`）。
  - DrawDebug・LineBatcher・デカールは、CC のファイルに 0 件（grep で確かめた）。

---

## 1. アサルト（RoleIdx 0）

**表の見出し（全部の表で同じ）**: 名前 / どこで出るか / 描き方 / 出す関数と口 / 手作りの読み / 既定で出るか / 数・寿命 / docs/99

| 名前 | どこで | 描き方 | 出す関数・口 | 手作りの読み | 既定 | 数・寿命 | docs/99 |
|---|---|---|---|---|---|---|---|
| E アーマーブレイク（コードの名前。「防御崩し」「オーバードライブ」は C++ に 0 件 = 未実装）: 使った瞬間の床の輪 | 使った本人（全員の画面）。全員に届く旗 `StatusBits` 16（`Skills.cpp:2480`）が立った瞬間 | (b) X2 の器: `RingMid` + `FloorRing_N`（紫 `CAuraP` `CombatView6.cpp:56`） | 足す所 `CombatView6.cpp:702`（`Burst`）→ 描く所 `CombatView6.cpp:1770-1776`（`GxRingBurst`）。口 = `CCFxTune` 1（Cheat）+ `CCFxGap` 1 | 材 + メッシュ（X2 の器・C++ で置く） | 出る | 0.30 秒。時間で消える物の上限 96（`CombatView6.cpp:228`）| §1-5「アサルトの E = 青寄りの紫の結晶の刃」・§8（tune 段 2 の教え） |
| E: まとう紫の結晶の刃 6 本 | 使った本人・6 秒（`Tuning.h:83` の BreakBuffSec）| (b) X2: `Crystal_0` / `Crystal_1` + `CrystalD_N`。船体の縁で回る | `CombatView6.cpp:703-717`。口 = `CCFxTune` 1 | 材 + メッシュ（X2・名指しの物）| 出る | 6 本。最後の 1 秒で縮む | §1-5 |
| E: こぼれる紫の欠片 | 使った瞬間（4 個）・使用中 0.4 秒ごと（1 個）。他機の画面だけ | (b) X2: `Crystal_0/1` + `CrystalD_N`（`GxShards`・重力で落ちる）| `CombatView6.cpp:702`・`715`。描く所 `CombatView6.cpp:1780` 付近（`GxShards`）| 材 + メッシュ（X2）| 出る | 0.50〜0.55 秒 | §1-5 |
| E: 機体の形の紫のもや | 使った本人 | (b) 機体のメッシュの写し + `M_X2_HullFx_N` | `CombatView6.cpp:707` | 材 + メッシュ | **出ない**（`CCFxStatusShell` 0 = Ric の判定 docs/78 §5z-36）| — | （§ なし・tune9）|
| E: 自分の画面の砲口の光 | 自機が E を押した瞬間 | (a) `NS_X2_Gp_BreakArm_A`（`/Game/XGear/VFX2`）| `CombatView6.cpp:1345` → `Fx2.cpp:475-495`（`GapFx`）。口 = `CCFxGap` | Niagara | 出る | 1 回 | §1-4（技の抜けの回）|
| E: 自機の砲口の周りを回る欠片 3 つ | 自機・窓の 6 秒 | (b) X2: `Crystal_1` + `CrystalD_N` | `CombatView6.cpp:1358-1379` | 材 + メッシュ | **出ない**（条件が `!bTn` = `CCFxTune` 0 の時だけ）| 3 個 | §1-4 |
| E の当たり: 当てられた敵の「破甲」（`StatusBits` 8・`Combat.cpp:328`）・付いた瞬間 | 当てられた敵（見通しの門を通る）| (a) `NS_X1_Sk_Break_*` | `CombatView3.cpp:195` → `Fx2.cpp:422-438`（`Skill`）。口 = `CCFxSet` 2 以上 | Niagara | 出る | 1 回 | §2（P1 第 2 段）|
| 破甲: はがれて落ちる板 4 枚 | 当てられた敵・4 秒（自機には出さない）| (b) X2: `Crystal_2` / `Crystal_3` + `CrystalD_N`（白に近い薄紫 `CBreakW`）| `CombatView6.cpp:453-469` | 材 + メッシュ | 出る | 4 枚。0.7 秒で落ちる | §1-5「破甲 = 金・橙をやめて色の付かない割れ目 + はがれて落ちる板」|
| 破甲: 欠片 | 付いた瞬間（5 個）+ 0.5 秒ごと（1 個）| (b) X2（`GxShards`）| `CombatView6.cpp:470-471` | 材 + メッシュ | 出る | 0.6〜0.7 秒 | §1-5 |
| 破甲: 機体の写しの割れ目 | 当てられた敵 | (b) `HullFx_N` | `CombatView6.cpp:456` | 材 + メッシュ | **出ない**（`CCFxStatusShell` 0）| — | — |
| 破甲: 前の道の粒 | — | (a) `NS_CC_Status_Break_N` | `CombatView.cpp:147`・`159` → `Vfx.cpp:274-280` | Niagara | **出ない**（`CCFxGap` 1 の間は飛ばす `CombatView.cpp:147`）| 0.4 秒ごと | — |
| E: 弾の見えの変化 | — | — | アーマーブレイクを読む見えの行は `CombatView6.cpp:706` と `1357-1361` だけ。弾（`AddShot` `CombatView.cpp:53-108`）にはその読みが無い | — | **無い**（コードに見当たらない）| — | — |
| Q ブレードラッシュ: 出た所の床の輪・塵・火花 | 全員（速さから突進を読む）| (b) X2 の輪（`Burst`）+ (a) `NS_X2_Gp_BlastDust`・`Gp_DashSpark` | `CombatView6.cpp:800-813`。口 = `CCFxGap` | 混在（輪は X2・粒は Niagara）| 出る | 0.32 秒 | §1-4 |
| Q: 突進の Niagara | 全員 | (a) `NS_X1_Sk_Dash_*` | `CombatView3.cpp:204-216` | Niagara | 出る | 1 回 | §2 |
| Q: 金の殻（機体の写し）| 突進中の本人 | (b) `HullFx_N`（金 `CGoldA`）| `CombatView6.cpp:673-683`（`StatusShell` の門は無い）| 材 + メッシュ | 出る | 突進中 + 0.3 秒 | §1-5「Q = 金の殻と金の結晶の筋」|
| Q: 金の結晶の筋 4 本 + 翼の端の帯 2 本 | 突進中・他機の画面 | (b) X2: `Crystal_0/1` + `CrystalD_N`、帯 = `Ribbon` + `Beam_N`（`Strip`）| `CombatView6.cpp:684-697` | 材 + メッシュ（名指しの E と同じ作り）| 出る | 突進中 | §1-5 |
| Q: 残像（機体の写し）| 突進中・他機の画面 | (b) `HullFx_N`（`GxGhost`）| `CombatView6.cpp:817-821`・描く所 `1659-1665` | 材 + メッシュ | 出る | 0.08 秒ごとに 1 体。0.26 秒 | §1-4 |
| Q: 床の筋・床を擦る火花 | 突進の後・突進中 | (b) `Ribbon` + `Road_N`（`GxStreak`）+ (a) `Gp_DashSpark` | `CombatView6.cpp:823`・`850-856` | 混在 | 出る | 0.40 秒 | §1-4 |
| Q の当たり（他機の画面）| 押す範囲に入った敵 | (b) 機体の光（`M_X1_HullGlow`）+ (a) `Gp_SkillHit` ×2 + (b) 欠片 8 + 色の閃き（写し） | `CombatView6.cpp:824-848` | 混在 | 出る | — | §1-4 |
| Q: 前の残光の刃（床と平行・縦） | — | (c) C++ の線 | `CombatView.cpp:485-511`（足す）・`1013-1029`（描く）| C++ の線 | **出ない**（`bS2v` 真で飛ばす `CombatView.cpp:1012`）| 0.6 秒 | — |
| F ゲートインパクト: Niagara | r 14 m・区画の種類 5（`Skills.cpp:541`）| (a) `NS_X1_Sk_Impact_*` + 画面の揺れ | `CombatView3.cpp:76-80` | Niagara | 出る | 1 回 | §2 |
| **F: 広がる床の輪 + 縁に立つ結晶の刃 48 枚** | 区画の種類 5・0.45 秒 | **(c) C++ の線**（手続きメッシュ・`M_XG_CCViewEmissive`）| 区画の輪 `CombatView.cpp:755-766`・`829`・刃 `928-951`・床の輪 `966-973` | **C++ の線**（docs/99 §6 の持ち越し「衝撃の輪の線」）| **出る**（種類 5 は既定の門で飛ばされない）| 0.45 秒 | §6 = 磨いていない（持ち越し）|
| F の当たり | 範囲の敵（他機の画面）| (b) 機体の光 + (a) `Gp_SkillHit` + (b) 欠片 7 + 押された筋（`Ribbon` + `Beam_N`）| `CombatView6.cpp:1003-1035`・押された筋 `857-862` | 混在 | 出る | 0.45 秒 | §1-4 |
| F の後の制圧 ×2（6 秒）| 自チームの機体 | (b) X2: 回る `Crystal_2` 2 個 + `Strip` + `HullFx_N` の脈 | `CombatView6.cpp:1081-1119` | 材 + メッシュ | 出る | 6 秒 | §1-4 |
| 右クリック スコープ | 自機・構えた / 解いた瞬間 | (b) X2: カメラの前 2.5 m に L 字の結晶 8 本 / `RingThin` | `CombatView6.cpp:1381-1389`・描く所 `1739-1761` | 材 + メッシュ | 出る | 0.60 秒 / 0.16 秒 | §1-4 |
| 主射撃（パルス砲）| 発砲・弾道・着弾 | → §6 の共通の行 | — | — | — | — | — |

## 2. ディフェンダー（RoleIdx 1）

| 名前 | どこで | 描き方 | 出す関数・口 | 手作りの読み | 既定 | 数・寿命 | docs/99 |
|---|---|---|---|---|---|---|---|
| Q 結晶の壁（進む壁）の本体 | 壁のアクタ | (b) `SM_X2_Wall_0〜4` + `M_X2_CrystalWall_A/F` の動的な材（Phase・Grow・Flash・Hit0〜3）| `Wall.cpp:449-512`。口 = `CCFxDefMesh` 1 | 材 + メッシュ（磨きの記録あり）| 出る | 節 5 枚・8 秒 | §1-1・§2（素材の回）・§4-1 |
| 壁: 資産が欠けた時の戻り先 | 同上 | **(b) Engine の `/Engine/BasicShapes/Cube` + `M_XG_CCViewEmissive`**（不透明度 0.32）+ (c) 縁の線 | `Wall.cpp:36-37`・`57`・`433-442`・`484`。線は `CombatView.cpp:1099-1179` | **仮の形 + C++ の線** | **出ない**（11 個の資産のどれかが欠けた時だけ `Fx2.cpp:282-297`）| — | §8（欠けた時の戻り）|
| 壁: 現れた / 消えた瞬間 | 全員 | (a) `NS_X1_Sk_Wall_*`・`Sk_Wall_End_*` | `CombatView3.cpp:114-129` | Niagara | 出る | 1 回 | §2 |
| 壁: 節が割れた | 全員 | (a) `NS_X1_Break_Wall_*` + 波紋（材の Hit）| `CombatView2.cpp:116-131` → `Fx2.cpp:413-420` | Niagara + 材 | 出る | — | §2 |
| 壁: 被弾の波紋 | 見せ弾が当たった点 | (b) 材の `Hit0〜3`（1 枚につき新しい 4 つ）| `Fx2.cpp:299-313`・`CombatView.cpp:386`。口 = `CCFxRipple` 1 | 材（C-369 で閉じた）| 出る | 4 点 | §4-5・§6 C-369 |
| 壁: 外れた節が落ちる | 固まる前に節が落ちた | (b) `CrystalWall` の網が傾いて落ちる + 欠片 + (a) `Gp_SkillHit` | `CombatView6.cpp:1271-1290`・描く所 `1688` 付近 | 材 + メッシュ | 出る | 0.30〜1.05 秒 | §1-4 |
| 壁: 押された機体の火花・稲妻 | 進む壁に押される機体 | (a) `Gp_PushSpark` + (b) `Strip` の稲妻（`Bolt`）+ 波紋 | `CombatView6.cpp:1293-1312` | 混在 | 出る | — | §1-4 |
| 壁の下見（Q を押している間）| 自機 | (c) 節の板（白 / 赤）| `CombatView.cpp:1287-1306`（条件 `CombatView.cpp:448`）| C++ の線 | **出ない**（`CC5t` のビット 4 = 進む壁 = 下見なし）| — | — |
| E 結晶の天蓋（防弾ドーム）| 区画の種類 3（`Skills.cpp:442`）| (b) `SM_X2_DomeS` + `M_X2_Dome_N`（柄 3 種・稲妻・当たりの輪）+ `RingThin` / `RingMid` + 終わりの `Crystal` 10 個 | `CombatView7.cpp:100-139`。口 = `CCFxTune` 1・`CCFxTune3` 1 | 材 + メッシュ（磨きの記録あり）| 出る | 5 秒 | §8（tune3）|
| 天蓋: 現れた・続く脈 | 全員 | (a) `NS_X1_Sk_Canopy_*`・`Sk_Zone_Canopy_*`（0.9 秒ごと）| `CombatView3.cpp:62`・`86-98` | Niagara | 出る | — | §2 |
| 天蓋: **前の道の粒（重なる）** | 区画が出た瞬間 | (a) `NS_CC_Field_Canopy_A/F`（`/Game/XGear/VFX`）| `CombatView.cpp:178-189` → `Vfx.cpp:282-287` | Niagara（前の道）| **出る**（Fx2 の門が無い）| 1 回 | — |
| 天蓋: 割れた | 寿命より前に消えた | (a) `NS_X1_Break_Canopy_*` | `CombatView2.cpp:133-146` | Niagara | 出る | — | §2 |
| 天蓋: 弾が当たった所 | 手元の見せ弾が面で止まった | (b) 輪（`GxRingBurst`）+ (b) ひびの稲妻 4 本（`GxCrack`）+ (a) `Gp_PushSpark` + 材の Hit | `CombatView6.cpp:107-132` | 混在 | 出る | 0.34 秒 / 0.5 秒 | §8（tune3）|
| 天蓋: 前の線の骨と格子 | — | (c) | `CombatView.cpp:846-863`・`896-927` | C++ の線 | **出ない**（`bTnF` で種類 3 を飛ばす `CombatView.cpp:760`）| — | §6「天蓋の幕」|
| **F アンカーフィールド（r 16 m・6 秒）の床の輪 + 縁の刃 48 枚** | 区画の種類 2（`Skills.cpp:466`）| **(c) C++ の線** | `CombatView.cpp:755-766`・`928-951`・`966-973` | **C++ の線**（持ち越し「区画の線」）| **出る** | 6 秒 | §6（磨いていない）|
| F: Niagara | 同上 | (a) `NS_X1_Sk_Anchor_*`・`Sk_Zone_Anchor_*` + **前の道の `NS_CC_Field_Anchor_N`** | `CombatView3.cpp:61`・`97`、`CombatView.cpp:187` | Niagara | 出る（前の道も出る）| — | §2 |
| 右クリック バリア（六角の目の板）| `AltBits` 2・全員の画面 | (b) `SM_X2_HexPlate`（外形 0）/ `HexShell` + `M_X2_HexShell_A/F`（Open・Hit・OwnK）| `CombatView5.cpp:20-128`。口 = `CCFxDefMesh` 1・`CCFxShieldForm` 0・`CCFxShieldHit` 1 | 材 + メッシュ（磨きの記録あり）| 出る | 池 10。張る 0.30 秒・解く 0.16 秒 | §1-1・§4-5・§5 |
| バリアの前の板（戻り先）| — | (c) 六角の面と縁 | `CombatView.cpp:977-1003` | C++ の線 | **出ない**（新しい盾が描いた時は描かない）| — | — |
| バリアに当たった | — | (a) `NS_X1_Hit_Shield_*` + 材の Hit | `CombatView.cpp:341-347`・`365-390` | Niagara + 材 | 出る | — | §5 |
| 主射撃 重散弾の砲口 | 撃った刻み | (b) X2: 扇に開く `Crystal_0/1` 7 本 + 輪 + 欠片 | `CombatView.cpp:80-85`（足す）・`CombatView6.cpp:1504-1527` | 材 + メッシュ | 出る | 0.16 秒・同時 12 | §1-5「重散弾の砲口と粒」|

## 3. サポート（RoleIdx 2）。既定の規則 `CCTune` 255 = 右クリックがリペアビーム・Q が加速パネル・道は出ない（`Skills.cpp:1130`）

| 名前 | どこで | 描き方 | 出す関数・口 | 手作りの読み | 既定 | 数・寿命 | docs/99 |
|---|---|---|---|---|---|---|---|
| 右クリック リペアビームの帯（弧）| 出し手 ↔ 味方 | (b) `Ribbon` + `Beam_N` の 2 本（`DrawX2Beam`）| `CombatView.cpp:660-699` | 材 + メッシュ | 出る | 続く間 | §1-4（G1）|
| リペア: 口の輪・帯に沿う粒・相手の縁と輪・「＋」 | 同上 | (b) `RingThin`・`Glyph_N`・`HullFx_N` + (a) `Gp_HealMote`・`Gp_HealPlus` | `CombatView6.cpp:597-626` | 混在 | 出る | 0.16 / 0.40 秒ごと | §1-4（G1・G9）|
| リペア: 切れた | — | (b) 帯が縮む（`GxSnapG`）+ 欠片 + (a) `Gp_BeamSnapG` | `CombatView6.cpp:581-587` | 混在 | 出る | 0.42 秒 | §1-4（G23）|
| リペア: 前の線の弧・輪・「＋」 | — | (c) | `CombatView.cpp:670-691`・`700-717` | C++ の線 | **出ない**（`bX2Beam` 真）| — | §2 |
| ビームの出し始め | — | (a) `NS_X1_Sk_Beam_*` | `CombatView3.cpp:200-201` | Niagara | 出る | 1 回 | §2 |
| E スタンビーム（稲妻の帯 + 光の鞘 + 枝 + 輪）| 出し手 → 敵 | (b) `Beam_N`（Mode 1 = 稲妻）+ `RingThin`・`Glyph_N` + (a) `Gp_StunSpark` | `CombatView6.cpp:627-662` | 材 + メッシュ | 出る | 続く間 | §3（Ric「スタンビームが特によかった」は 12-04 の版の言葉。今の既定の帯は 12-06 の G10）|
| スタン: 前の折れ線 | — | (c) | `CombatView.cpp:719-746` | C++ の線 | **出ない**（`CCFxStun2` 0 でも `bGapX2` の門で描かない `CombatView.cpp:729`・`745`）| — | — |
| 麻痺（`StatusBits` 1）| 当てられた機体 | (a) `Sk_Stun` + (b) 船体を這う稲妻 3 本（`Strip`）・震える欠片 3・締まる輪 + (a) `Gp_StunSpark` | `CombatView3.cpp:196`・`CombatView6.cpp:494-527` | 混在 | 出る（`HullFx` の写しは出ない）| — | §1-4（G11）|
| 麻痺が切れる・免疫 5 秒 | — | (a) `Gp_StunRelease` + (b) 欠片・輪 + 回る金の欠片 3 | `CombatView6.cpp:433-444`・`557-575` | 混在 | 出る | 5 秒 | §1-4（G24・G25）|
| 減速（`StatusBits` 2）| 当てられた機体 | (b) 霜の結晶 5 本 + (a) `Gp_SlowDrip` | `CombatView6.cpp:477-492` | 混在 | 出る | — | §1-4（G8）|
| Q 加速パネル（6 × 6 m）| 区画の種類 7（`Skills.cpp:1344`）| (b) `Ribbon` + `Road_N`・四隅の `Column_N` の柱（案 B）か `Crystal_0`・辺の `Beam_N`・前へ流れる `Crystal_1` 3 つ | `CombatView7.cpp:162-199`。口 = `CCFxPanelLook` 2 | 材 + メッシュ（磨きの記録あり）| 出る | 区画の間 | §8（tune3）|
| パネルの加速中 | 加速中の機体 | (b) 輪 + 速さの筋 `Strip` | `CombatView6.cpp:719-736` | 材 + メッシュ | 出る | — | §1-5 |
| パネルの前の線 | — | (c) | `CombatView.cpp:768-791` | C++ の線 | **出ない**（`bTnF`）| — | — |
| F リカバリーフィールド（r 14 m・8 秒）| 区画の種類 1（`Skills.cpp:294`）| (b) `RingMid`・`Tube` + `Aura_N`・`Disc` + `FloorDisc_N`・中の結晶体・光の糸 6 本・留めの結晶 6 | `CombatView7.cpp:71-99` | 材 + メッシュ（磨きの記録あり）| 出る | 8 秒 | §1-5 |
| F: Niagara | — | (a) `Sk_Heal`・`Sk_Zone_Heal` + **前の道の `NS_CC_Field_Heal_N`** | `CombatView3.cpp:60`・`97`、`CombatView.cpp:187` | Niagara | 出る（前の道も）| — | §2 |
| 区画の中の味方 | — | (b) `HullFx_N` の脈・`Glyph_N` の輪 + (a) `Gp_HealPlus` | `CombatView6.cpp:980-1001` | 混在 | 出る | — | §1-4（G27）|
| マジックディメンション（道・種類 6）| — | (b) `Road_N`・`Strip` + (a) `Gp_RoadGlint`・`Gp_RoadEnd` / 戻り先 (c) `CombatView.cpp:792-815` | `CombatView6.cpp:909-977`・`1062-1080`、`CombatView5.cpp:353-360` | 混在 | **出ない**（既定の規則では道が出ない `Skills.cpp:1130`。台本 25 = `Skills.cpp:2373` だけ）| — | — |

## 4. オペレーター（RoleIdx 3）

| 名前 | どこで | 描き方 | 出す関数・口 | 手作りの読み | 既定 | 数・寿命 | docs/99 |
|---|---|---|---|---|---|---|---|
| **E 追尾ドローンの本体** | ドローンのアクタ（全員）| アクタに見えのメッシュは無い。持っているのは当たりの球 r 70 cm だけ（`Drone.cpp:13-18`）。見えは器が描く: (b) X2: 立てた `Crystal_2` 1 + 周りを回る `Crystal_1` 3、材 `CrystalD_N`（チームの色・上下に揺れる）| `CombatView.cpp:1263-1265` → `CombatView5.cpp:236-258`。口 = `CCFxGap` 1 | **材 + メッシュ（X2・名指しの物）**| 出る | 1 機 | §1-4・§4-1「ドローンの胴 CombatView5」|
| ドローン: `CCFxSet` 5 以上の版 | — | (b) `Crystal_2` + `CrystalS_N` + 傾いて回る `RingThin` 2 本 | `CombatView5.cpp:259-262` | 材 + メッシュ | **出ない** | — | §1-2 |
| ドローン: 前の菱形の骨 | — | (c) C++ の線（12 本の辺）| `CombatView.cpp:1266-1285` | C++ の線 | **出ない**（X2 の資産が欠けた時の戻り先）| — | — |
| ドローン: 現れた / 張り付いた | 全員 | (a) `NS_X1_Sk_Drone_*` / `Sk_Drone_Bite_*` | `CombatView3.cpp:132-142` | Niagara | 出る | 1 回 | §2 |
| ドローン: 出た所の輪・出したオペレーターからの光の筋 | 全員 | (b) 輪（`Burst`）+ 帯（`GxSnapG` = `Beam_N`）| `CombatView6.cpp:1175-1185` | 材 + メッシュ | 出る | 0.30 / 0.40 秒 | §1-4 |
| ドローン: 見つけた（錠の線）| 動き出した時 | (b) `Beam_N` + `RingThin`（`GxLockLine`）+ (a) `Gp_ScanPing` | `CombatView6.cpp:1187-1193`・描く所 `1763-1768` | 混在 | 出る | 0.34 秒 | §1-4（G34）|
| ドローン: 尾・こぼれるきらめき | 飛ぶ間 | (b) `DrawX2Beam`（0.25 秒前の位置から）+ (a) `Gp_DroneMote`（0.08 秒ごと）| `CombatView6.cpp:1195-1199` | 混在 | 出る | — | §1-4（G5）|
| ドローン: 張り付いている間の爪・印・相手の縁 | 張り付いた敵（見通しの門）| (b) 結晶の節の鎖 2 本（`Chain` = `Crystal_0/1` + `Strip`）・`Glyph_N` の輪・下る結晶・`HullFx_N` + (a) `Gp_DroneBite`（0.2 秒ごと）| `CombatView6.cpp:1201-1240` | 材 + メッシュ（名指しの物）| 出る | 4 秒 | §1-4（G6）|
| ドローン: 消える | 落ちた・時間切れ | (b) 縮む `Crystal_2`（`GxDronePop`）+ 欠片 8 + 輪 + (a) `Gp_DronePop` | `CombatView6.cpp:1243-1255`・描く所 `1700-1704` | 混在 | 出る | 0.60 秒 | §1-4（G35）|
| ドローンの光・弾 | — | 点の光は無い。弾も無い（張り付いてサーバーが 40 /s を当てるだけ = `Skills.cpp:1727-1733` 付近の `ApplyDamage`）| — | — | — | — | — |
| Q リコンスキャンの波 | 味方の画面（印が増えた時）| (b) `RingMid` / `RingThin` + `FloorRing_N`・`Tube` + `ScanWall_N`（光の壁 6 m）・床の帯 | `CombatView.cpp:513-532`（足す）・`1030-1063`、`CombatView6.cpp:1536-1552` | 材 + メッシュ（磨きの記録あり）| 出る | 0.8 秒 | §1-5「Q = 光の壁」|
| スキャン: 見つけた敵の印・閃き | 輪が届いた敵 | (b) `GxTick`（`Strip` + 輪）・写し・輪 + (a) `Gp_ScanPing` | `CombatView6.cpp:1554-1584` | 混在 | 出る | 0.45〜0.8 秒 | §1-4（G4）|
| スキャン: 空振り（自機）| 敵が 0 | (b) 輪・欠片 | `CombatView6.cpp:1443-1455` | 材 + メッシュ | 出る | 1.05 秒 | §1-4（G32）|
| スキャンの前の目盛りの輪 | — | (c) | `CombatView.cpp:1064-1075` | C++ の線 | **出ない**（`bGapX2`）| — | — |
| 印の付いた敵の足元の輪 | 味方の画面 | (b) `RingThin` + `Glyph_N` / `FloorRing_N` | `CombatView6.cpp:763-773` | 材 + メッシュ | 出る | 印の間 | §1-5 |
| 壁越しの輪郭 | 味方の印・見通しが無い間 | (b) 機体の写し + `M_X2_Xray_N` | `CombatView6.cpp:1587-1613` | 材 + メッシュ | 出る | — | §1-4（G33）|
| 右クリック 飛行: 離陸・着地 | 全員 | (a) `Sk_Fly_Up` / `Sk_Fly_Land` | `CombatView3.cpp:203` | Niagara | 出る | 1 回 | §2 |
| 飛行中: 下へ吹く光 3 本・輪・床の影の輪・高さの線 | 飛んでいる機体 | (b) `Strip`・`RingThin`・`HullFx_N` + (a) `Gp_FlyDust` | `CombatView6.cpp:863-894` | 混在 | 出る | — | §1-4（G30）|
| 低空の切り替え・低空の風の輪 | — | (b) | `CombatView6.cpp:737-749` | 材 + メッシュ | 出る | — | §1-5 |
| 着地を指す 5 秒（自機）| EN 切れ | (b) 翼の灯 `Crystal_1` 6・着地の輪 + `Strip` / 灰の `Glyph` + (a) `Gp_StunSpark` | `CombatView6.cpp:1390-1442` | 混在 | 出る | 5 秒 | §1-4（G31）|
| 着地の予定（味方）| 味方の画面 | (b) `RingMid`・`Disc`・`Strip`・下る `Crystal_0` 3・輪の列 + (a) `Gp_LandMote` | `CombatView6.cpp:1122-1159` | 混在 | 出る | — | §1-4（G12）|
| 着地の予定の前の線 | — | (c) 白い輪 + 線 | `CombatView.cpp:1240-1261` | C++ の線 | **出ない**（`bGapX2`）| — | — |
| F 衛星攻撃: 予告（2 秒）| 区画の種類 4・`StartTime` > 0（`Skills.cpp:1318`）| (b) `RingThin`・`RingMid`・`Disc`・`Glyph_N`・`Column_N`・`Aura_N`（自分に効く物は赤）| `CombatView7.cpp:140-161` | 材 + メッシュ | 出る | 2 秒 | §1-5・§8 |
| F: 前触れ・着弾の Niagara | — | (a) `Sk_Ray_Mark` / `Sk_Ray_Strike` + 揺れ（1 発 ×0.35）| `CombatView3.cpp:68-75`・`99-109` | Niagara | 出る | 1 回ずつ | §2 |
| F: 着弾の当たり | 範囲の敵 | (b) 機体の光 + (a) `Gp_SkillHit` | `CombatView6.cpp:1038-1060` | 混在 | 出る | — | §1-4 |
| 前のサテライトレイ（`StartTime` 0）の線・柱・着弾の光の板 | — | (c) | `CombatView.cpp:822-845`・`1077-1097` | C++ の線 | **出ない**（既定の規則 `RTune & 8` は衛星攻撃 = `Skills.cpp:1670-1671`）| — | — |

## 5. ジャマー（RoleIdx 4）

| 名前 | どこで | 描き方 | 出す関数・口 | 手作りの読み | 既定 | 数・寿命 | docs/99 |
|---|---|---|---|---|---|---|---|
| Q 影分身 / F ミラージュ: 現れた | 分身と横の機体の両方 | (a) `NS_X1_Sk_Split_*` | `CombatView3.cpp:151-166` | Niagara | 出る | 1 回 | §2 |
| 分身: 割れた（倒れずに消えた）| — | (a) `Sk_Pop` | `CombatView3.cpp:225-232` | Niagara | 出る | 1 回 | §2 |
| 巡回する分身（味方の画面だけ）| 味方の分身 | (b) `Strip` 2・輪・`HullFx_N`・頭上の `Crystal_0` + `CrystalS_N` | `CombatView6.cpp:750-761` | 材 + メッシュ | 出る | 0.9 秒ごとの輪 | §1-5 |
| ミラージュの専用の見え | — | 分身を作る以外の見えは見つけていない | — | — | 未確認 | — | — |
| **E ジャミングパルス（r 16 m）の床の輪 + 刃** | 区画の種類 5（`Skills.cpp:1050`・0.45 秒）| **(c) C++ の線**（アサルトの F と同じ道。紫にはならず、置いた側の色）| `CombatView.cpp:755-766`・`829`・`928-951`・`966-973` | **C++ の線**（持ち越し「妨害の波」）| **出る** | 0.45 秒 | §6 |
| E: Niagara | — | (a) `Sk_Pulse` | `CombatView3.cpp:78` | Niagara | 出る | 1 回 | §2 |
| 封印（`StatusBits` 4）の機体 | 当てられた敵 | (a) `Sk_Seal` + (b) 足元の斜線の輪 2（`Ring` / `RingThin` + `Glyph_N`）・楔 4・鎖 4（`Chain`）+ (a) `Gp_SealMote` | `CombatView3.cpp:197`・`CombatView6.cpp:528-554` | 混在 | 出る（写しは出ない）| — | §1-4（G13）|
| 封印: 自分の HUD の乱れ | 自機が封印された | **(e) HUD**（Canvas）| `HUDLook.cpp:6360-6390`・`6472`（`H4JamPost`）。口 = `xgear.CCH4Jam` 1（`Cfg.cpp:496-499`）| HUD（対象外の物だが技の見え）| 出る | 約 1.75 秒 + 続く間 | — |
| 右クリック 透明 | `AltBits` 1 | 敵の画面 = 部品を隠す。味方と自分の画面 = 胴体を隠して色の殻（`TeamShell` = 輪郭線か色の膜の材）だけ | `Pawn.cpp:1296-1301`・`Pawn.h:185` | 材 + メッシュ（機体の材）| 出る | — | — |
| 透明の出入り | — | (a) `Sk_Cloak` | `CombatView3.cpp:188-189` | Niagara | 出る | 1 回 | §2 |
| 透明になれない 3 秒（自機）| 撃たれて解けた | (a) `Gp_CloakBreak` + (b) 欠片・輪・写し・錠 `Crystal_1` 3・稲妻・`Glyph` の輪 | `CombatView6.cpp:1456-1501` | 混在 | 出る | 3 秒 | §1-4（G36）|

## 6. 共通（主射撃・被弾・撃破・場・機体）

| 名前 | どこで | 描き方 | 出す関数・口 | 手作りの読み | 既定 | 数・寿命 | docs/99 |
|---|---|---|---|---|---|---|---|
| 発砲（砲口の光）| 全機の発砲 | (a) `NS_X1_Muzzle_<武器>` / カメラから 12 m の内は `MuzzleO_<武器>`（A/F）。撃った機体を 0.22 秒追う | `CombatView.cpp:90` → `Fx2.cpp:343-366`。口 = `CCFxSet` 1 以上 | Niagara（磨きの記録あり）| 出る | 追う物 24（`Fx2.cpp:363`）| §2・§5 |
| 自分の弾の点の光 | 自機の発砲 | **(f) `UPointLightComponent`**（影なし・80 cd・半径 260 cm）| `Fx2.cpp:226-257`・`367-371`。口 = `xgear.CCFxLightCd` 80・`xgear.CCFeel` のビット 16 | 点の光 | 出る | 同時 4（`Fx2.cpp:235`）・0.05 秒 | §4-5 |
| 弾道（弾の筋）| 全弾 | (a) `NS_X1_Tracer_<武器>`（重散弾は `Needle` ×0.8）。誘導の弾は 0.07 秒ごとに出し直す | `CombatView.cpp:103-104`・`264-269` → `Fx2.cpp:374-385` | Niagara | 出る | 弾ごと | §2 |
| 弾道の戻り先（先細りの四角）| Niagara が null を返した弾 | (c) | `CombatView.cpp:610-626`（筋の無い弾だけ `617`）| C++ の線 | 通常は出ない（null の時は出る。頻度は未確認）| — | — |
| 着弾（面の素材 × 重さ）| 見せ弾が当たった | (a) `NS_X1_Hit_<Stone/Crys/Hull/Shield>_<S/L/H>` | `CombatView.cpp:331-393` → `Fx2.cpp:387-411`。口 = `xgear.CCFx2MaxLive` 96 | Niagara | 出る | 生きている部品の上限 96（小さい当たりから見送る）| §2・§5 |
| 爆風の範囲の輪（爆ぜる弾）| — | (b) `GxBlast`（`Ring` + `FloorRing_N`・`Glyph`）+ (a) `Gp_BlastDust`・`Gp_SkillHit` + 石の欠片 8 | `CombatView6.cpp:148-177`・描く所 `1669-1683` | 混在 | 出る（爆ぜる弾が在る時。既定の武器表で在るかは未確認）| 1.0 秒 | §1-4（G20）|
| 着弾の前の十字の光条 | — | (c) | `CombatView.cpp:627-649` | C++ の線 | **出ない**（Niagara の道がどちらも切の時だけ）| 0.12 秒 | — |
| 被弾: 当たった所の光 | 撃たれた機体（見通しの門の内）| (b) 機体の写し + `M_X1_HullGlow` の動的な材（Hit・T・Rad・Rim）| `CombatView2.cpp:44-80`・`148-163`、`Fx2.cpp:886-895` | 材 + メッシュ（磨きの記録あり）| 出る | 池 8・0.08 秒に 1 回・0.07〜0.24 秒 | §2 |
| 被弾: 前の白い写し | — | (b) 機体の写し + `M_CC_VfxWhite` | `CombatView.cpp:1557-1579` | 材 + メッシュ | **出ない**（前の道 = `CCFxSet` 0 の時だけ `CombatView.cpp:318`）| 0.07 秒 | — |
| 手触り（のけぞり・止まり・画面の揺れ・反動）| — | 描画は無い。機体の見えの根とカメラの足し分だけ | `Fx2.cpp:718-869`。口 = `xgear.CCFeel` 63・`CCFeelPoseK` 1.5・`CCFeelShake` 1 | （VFX ではない）| 出る | 揺れ 0.4 秒・同時 4 | §4-5・§5 |
| 撃破の見せ場（溜め → 砕ける → 余韻）| 倒れた機体（敵は見通しの門）| 溜め = (b) 機体の写し + **前の道の材 `M_CC_Vfx_Ghost_A/F`**（`/Game/XGear/VFX`）/ (a) `NS_X1_Kill_Charge`・`Kill_Burst` / (b) 機体の部品 `SM_CC_Part_<役>_0〜6`（機体の材 + 輪郭）/ (b) 三角の欠片 `SM_X1_Shard` + `M_X1_Shard_A/F` 4 個。C++ が重力・跳ね・寝かせを動かす | `Vfx.cpp:450-465` → `CombatView2.cpp:21-41`・`104-110` → `CombatView.cpp:1394-1553` | 混在（欠片の動きは C++ の手作り物理）| 出る | 写しの池 12・欠片の池 28・床に 4.5〜5.5 秒 | §2・§5・docs/92 §6.8 |
| 撃破の前の道（Kill / Kill2）| — | (a) `NS_CC_Kill*` | `Vfx.cpp:196-201`・`462-464` | Niagara | **出ない**（Fx2 の道が先に `return` する `Vfx.cpp:461`）| — | — |
| リスポーン・出撃 | 戻った機体の足元（0.14 秒後）| (a) `NS_X1_Fd_Respawn_*` | `CombatView4.cpp:241-266` | Niagara | 出る | 1 回 | §2（P1 第 3 段）|
| 拠点の制圧（取った・中立へ・進み・争い）| コア・副拠点の位置と床・遠い時は自分の前 | (a) `Fd_Capture`・`Fd_Zone`・`Fd_Lost`・`Fd_ZoneLost`・`Fd_NearCap`・`Fd_NearLost`・`Fd_CapTick`・`Fd_ZoneTick`・`Fd_Contest` | `CombatView4.cpp:150-179` | Niagara | 出る | 進みの間隔 0.9 → 0.4 秒 | §2 |
| 得点の節目・リードの入れ替わり・決着 | コアの上・自分の前 | (a) `Fd_Score`・`Fd_NearScore`・`Fd_Lead`・`Fd_NearLead`・`Fd_End`・`Fd_ZoneEnd` | `CombatView4.cpp:183-196`・`271-285` | Niagara | 出る | — | §2 |
| 場の息づかい（漂う粒・脈）| 拠点から 110 / 140 m の内 | (a) `Fd_Mote`・`Fd_Breath` | `CombatView4.cpp:296-327`。口 = `xgear.CCCoreMote` 0（コアの近くは出さない）| Niagara | 副拠点の近くだけ出る | 1.2 / 1.8 秒ごと | — |
| 可動橋: 軋み・倒れ切った塵 | 橋の軸・葉の上 | (a) `Fd_Bridge_Creak`・`Fd_Bridge_Land` | `CombatView4.cpp:199-237` | Niagara | 出る | 1.1 秒ごと | §2 |
| **可動橋: 倒れてくる先の床の印**（琥珀の線）| 終盤の 20 秒前から倒れ切るまで | **(c) C++ の線**（4 m ごとに床へ線を引いた点を結ぶ）| `CombatView.cpp:435-444`・`1180-1239`。専用の口なし（規則 `XGearCCExt::FallRule`）| **C++ の線** | **出る** | 橋の間 | — |
| 場の出来事のメッシュの層（冠・輪）| — | (b) `Curtain_N`・`FloorRing_N` | `CombatView5.cpp:373-507` | 材 + メッシュ | **出ない**（`CCFxSet` 5・6 の時だけ）| 40 | §1-2 |
| 機体の輪郭（チームの色）| 全機（自機は弱く）| (b) 体のメッシュの写し `TeamShell` + `M_X1_Outline` | `Pawn.cpp:583-612`。口 = `xgear.CCOutline` 2 | 材 + メッシュ | 出る | — | §4-5 |
| 壁越しの味方の影 | 一部が隠れた味方 | (b) `AllySil` + `M_CC_AllySil` | `Pawn.cpp:784-795` 付近。口 = `xgear.CCAllySil` 1（`Pawn.cpp:125-126`）| 材 + メッシュ | 出る | — | — |
| 機体の灯（足元の点の光・前照灯）| 全機（自機以外は距離で切る）| **(f) `UPointLightComponent` `UnderGlow` + `USpotLightComponent` `Headlight`** | `Pawn.cpp:300-314`・`559-570`。口 = `xgear.CCGlowMul` 1・`xgear.CCHeadMul` 1（`Cfg.cpp:49-53`）| 点・スポットの光 | 出る | 機体ごとに 1 つずつ | — |
| 終盤・決着の色 | カメラ | **(h) 後処理**（彩度・周辺減光・色温度）| `Pawn.cpp:3699-3727` 付近。口 = `xgear.CCPhaseGrade` 1 | 後処理 | 出る | 1.5 秒で移る | — |
| 光の尾・床の筋（L-A）| — | (c) 手続きメッシュ + `M_XG_VertexEmissive` | `Pawn.cpp:3618-3638`・`LATrail.cpp:16`・`27`・`132`。口 = `xgear.CCTrail` 0（`Pawn.cpp:242-243`）| C++ の線 | **出ない** | — | — |
| ブーストの見え | — | 画角とアームだけ（`xgear.CCProtoBoostFx` `Pawn.cpp:1777`）。描く物は見つけていない | — | — | 未確認 | — | — |
| 特性（追い風・守りの構え・自己修復・終盤の過負荷・薄い影）| — | 専用の見えのコードは見つけていない | — | — | 未確認 | — | — |
| コアの電光の輪・拠点の灯・制圧の結晶の光・暗闇（盤面）| 盤面 | (b) 盤面の殻 `NEON_B` + 動的な材・(f) 拠点の点の光 | `BoardView.cpp:1344-1436`（口 `xgear.CCCoreRing` 1 `BoardView.cpp:230-231`）・`581`・`3394` | 対象外（盤面の飾り）| — | — | — |
| レリック | — | 盤面のアクタ | `Ext.cpp:58-61`（`xgear.CCRelic` 0 = 置かない）| 対象外 | 出ない | — | — |

---

## 7. 「手作り」と読んだ物だけ（Ric が選ぶ用）

### (A) 既定で今も見える C++ の線（手続きメッシュ・材 `M_XG_CCViewEmissive`）

| 名前 | どこで | 描き方 | 口と既定 |
|---|---|---|---|
| アサルト F ゲートインパクトの床の輪 + 縁の刃 48 | 区画の種類 5・r 14 m | (c) `CombatView.cpp:928-951`・`966-973` | 専用の口なし（`CCFxSet` 2 以上で色だけ変わる）|
| ジャマー E ジャミングパルスの床の輪 + 刃 | 区画の種類 5・r 16 m | (c) 同上 | 口なし |
| ディフェンダー F アンカーフィールドの床の輪 + 刃 | 区画の種類 2・r 16 m・6 秒 | (c) 同上 | 口なし |
| 可動橋の倒れてくる先の床の印 | 終盤の 20 秒前から | (c) `CombatView.cpp:1180-1239` | 口なし（規則の `FallRule`）|

### (B) X2 の器（Niagara ではない・C++ が毎フレーム結晶の網と材を置く）。名指しの 2 つはここ

| 名前 | どこで | 描き方 | 口と既定 |
|---|---|---|---|
| **アサルト E の紫の結晶の刃 6 本 + 出の輪 + 欠片** | 使った本人・6 秒 | `Crystal_0/1` + `CrystalD_N`・`RingMid` `CombatView6.cpp:702-717` | `CCFxTune` 1（Cheat）/ `CCFxGap` 1 |
| アサルト E の当たり = 破甲の落ちる板 4 + 欠片 | 当てた敵 | `Crystal_2/3` `CombatView6.cpp:453-471` | `CCFxTune` 1 / `CCFxGap` 1 |
| **オペレーター E ドローンの胴（結晶 1 + 回る結晶 3）** | ドローン | `CombatView5.cpp:246-258` | `CCFxGap` 1 |
| ドローンの尾・錠の線・爪の鎖・印の輪・相手の縁・消える | ドローン | `CombatView6.cpp:1161-1256` | `CCFxGap` 1 |
| アサルト Q の金の殻・金の筋・残像・床の筋 | 突進 | `CombatView6.cpp:673-697`・`815-856` | `CCFxTune` 1 / `CCFxGap` 1 |
| 状態の形（麻痺の稲妻と欠片・減速の霜・封印の輪と鎖・免疫の欠片）| 当てられた機体 | `CombatView6.cpp:433-575` | `CCFxGap` 1 |
| スタンビーム・リペアビームの帯と輪 | ビーム | `CombatView6.cpp:597-662`・`CombatView.cpp:693-699` | `CCFxGap` 1 |
| 飛行の吹く光・影の輪・着地を指す・着地の予定 | オペレーター | `CombatView6.cpp:737-749`・`863-894`・`1122-1159`・`1390-1442` | `CCFxGap` 1 / `CCFxTune` 1 |
| 制圧 ×2 の回る結晶・スコープの L 字・ジャマーの透明不可・巡回する分身・重散弾の砲口・爆風の輪・天蓋のひび・壁の外れた節 | 各所 | `CombatView6.cpp` の各行（上の表）| `CCFxGap` 1 / `CCFxTune` 1 |
| （参考・磨きの記録が厚い物）回復フィールド・防弾ドーム・衛星攻撃の予告・加速パネル・スキャンの光の壁・盾・壁 | 区画・盾・壁 | `CombatView7.cpp`・`CombatView5.cpp:20-128`・`Wall.cpp:449-512` | `CCFxTune` / `CCFxTune3` / `CCFxPanelLook` 2 / `CCFxDefMesh` 1 |

### (C) 光

| 名前 | 描き方 | 口と既定 |
|---|---|---|
| 自分の弾の点の光 | (f) `Fx2.cpp:226-257` | `xgear.CCFxLightCd` 80・`CCFeel` ビット 16 |
| 機体の足元の灯・前照灯 | (f) `Pawn.cpp:300-314` | `xgear.CCGlowMul` 1・`xgear.CCHeadMul` 1 |

### (D) 既定では出ないが、コードに残る前の線と仮の形（資産が欠けた時と口を切った時の戻り先）

| 物 | 場所 |
|---|---|
| ドローンの菱形の骨 | `CombatView.cpp:1266-1285` |
| 壁の Engine の Cube + 縁の線 | `Wall.cpp:36`・`CombatView.cpp:1099-1179` |
| バリアの六角の板 | `CombatView.cpp:977-1003` |
| リペアの弧・「＋」・足元の輪 | `CombatView.cpp:670-717` |
| スタンの折れ線 | `CombatView.cpp:719-746` |
| 天蓋の骨と格子 | `CombatView.cpp:846-927` |
| 加速パネルと道の縁 | `CombatView.cpp:768-815` |
| 前のレイの柱と輪 | `CombatView.cpp:822-845`・`1077-1097` |
| スキャンの目盛りの輪 | `CombatView.cpp:1064-1075` |
| 突進の残光 | `CombatView.cpp:1013-1029` |
| 着地の予定 | `CombatView.cpp:1240-1261` |
| 壁の下見 | `CombatView.cpp:1287-1306` |
| 弾の四角・着弾の十字 | `CombatView.cpp:610-649` |

---

## 8. Niagara を使っている所の全部

- **Build.cs**: `tools/ue/cpp_src/XGear5.Build.cs:33-34` に `"Niagara"` が入っている。エディタのビルドだけ `NiagaraEditor`・`NiagaraCore` ほか（`XGear5.Build.cs:38-41`）。
- **出す呼び出し**（どれも `UNiagaraFunctionLibrary::SpawnSystemAtLocation`）:
  - `Vfx.cpp:143`（前の道の `Spawn`）・`Vfx.cpp:211`（前の道の弾の筋）
  - `Fx2.cpp:205`（`SpawnAt`）・`Fx2.cpp:357`（砲口）・`Fx2.cpp:381`（弾の筋）
  - 部品を数えるだけの所 = `Vfx.cpp:134`・`Fx2.cpp:197`・`CombatView4.cpp:340-345`
- **資産の道**:
  1. `/Game/XGear/VFX/NS_CC_<名前>_<A|F|N>`（`Vfx.cpp:74-78`）。前の道。既定で出るのは `Field_Heal_N`・`Field_Anchor_N`・`Field_Canopy_A/F` だけ（`CombatView.cpp:178-189` = Fx2 の門が無いので、`TickFx3` の `Sk_Heal`・`Sk_Anchor`・`Sk_Canopy` と重なって出る）。
     - ほかの `Muzzle*`・`Hit*`・`Kill*`・`Tracer*`・`Status_*` は `CCFxSet` 0 か、門が開いた時だけ。
     - それでも先読みは既定でも全部する（`CombatView.cpp:194-197` → `Vfx.cpp:226-254`）。
     - `XGearCCVfx::Cast` の呼び出し元は見本の台（`Vfx.cpp:350`）だけ。
  2. `/Game/XGear/VFX2/NS_X1_<名前>_<A|F|N>`（`Fx2.cpp:145-179`）。既定の本体 = 砲口・弾・着弾・波紋・撃破・壁と天蓋の割れ・`Sk_*` 26 種・`Fd_*` 20 種（先読みの表 `Fx2.cpp:529-584`）。
  3. `/Game/XGear/VFX2/NS_X2_<名前>`:
     - 技の抜けを埋める回の `Gp_*` 24 種（`Fx2.cpp:573-575`）は既定で出る（`Fx2.cpp:475-495`）。
     - そのほかの `NS_X2_*` は `CCFxSet` 4〜6 の時だけ（`Fx2.cpp:181-189`）。
  4. Engine の雛形 `/Niagara/DefaultAssets/Templates/Systems/DirectionalBurstLightweight`・`DirectionalBurst`・`SimpleExplosion`（`Vfx.cpp:182`・`191`・`199`）。前の道で資産が欠けた時の代わりだけ。
- **作る所**: `VfxBuild.cpp` がエンジンの雛形のエミッタから組む。
  - `BuildAll` = NS_CC（`VfxBuild.cpp:954`）・`BuildSet2` = NS_X1（`VfxBuild.cpp:1324`）・`BuildSet3` = NS_X2（`VfxBuild.cpp:1461`）。
  - 回すのは `tools/ue/22_build_cc_vfx.py`（NS_CC）と `tools/ue/30_build_cc_vfx2.py`（NS_X1・NS_X2）。

## 9. 材とメッシュを作る所（依頼の前提との違い）

- **`tools/ue/content/` は無い**（ls が失敗した）。content を作る Python は `tools/ue/` の直下に在る。
- **`XGearCCVfxBuild.cpp` は材を作らない**（`UMaterial` を作る行は 0 件）。作るのは次の物。
  - Niagara の系
  - メッシュ: `SM_CC_VfxShard`（`VfxBuild.cpp:401`）・`SM_CC_VfxShard2`（`VfxBuild.cpp:275`）・`SM_X1_Quad`（`VfxBuild.cpp:1044`）・`SM_X1_Shard`（`VfxBuild.cpp:1128`）・`SM_CC_Part_<役>_<k>`（`VfxBuild.cpp:871`）・`SM_X2_*`（`VfxBuild.cpp:1364` の `BuildMesh`）
  - 焼いた絵: `T_CC_VfxBoom`・`Boom2`・`Tail`（`VfxBuild.cpp:610`・`673`・`719`・`757`）
  - 系に付ける材の名前（`Streak`・`Flare`・`Shard`・`ShardMesh`・`ShardGlass`・`StreakT`・`FlareT`・`TracerS`・`TracerS2`・`Tracer`・`Boom2`）を書くだけ（`VfxBuild.cpp:125-190`）。
- **材は Python が作る**:

| 工程 | 作る材 | 何に使うか |
|---|---|---|
| `tools/ue/21_build_cc_view_emissive.py` | `M_XG_CCViewEmissive` | 見えの器の線と、前の壁の板 |
| `tools/ue/22_build_cc_vfx.py` | `MPC_XGearCCVfx`・`M_CC_Vfx_<形>_<A/F>`（Streak・Flare・Shard・Line・StreakT・FlareT・Tracer・Boom・TracerS2 ほか）・`M_CC_Vfx_Ghost_*`・`M_CC_VfxWhite`・`ShardGlass` | NS_CC の系・前の撃破と被弾の写し |
| `tools/ue/24_build_cc_team_rim.py` | `M_CC_TeamRim`・`M_CC_TeamTint`・`M_CC_AllySil` | 機体の縁・色の膜・壁越しの味方 |
| `tools/ue/30_build_cc_vfx2.py`（式 = `tools/vfx/x1_shaders.py`）| `M_X1_*`（Burst 系・Ring 系・Tongue・Mark・Spark・Dust・Ripple・Tr 系）・`M_X1_HullGlow`・`M_X1_Outline`・`M_X1_Shard_A/F` | NS_X1 の系・被弾の光・輪郭線・撃破の欠片 |
| `tools/ue/30_build_cc_vfx2.py`（式 = `tools/vfx/x2_shaders.py`）| `M_X2_*`（HexShield・HexShell・CrystalWall・Crystal・CrystalS・CrystalD・Beam・Curtain・FloorDisc・FloorRing・Road・Column・Bolt・Trail・Glint・HullFx・Xray・Glyph・PlusH・Dome・Aura・ScanWall ほか）| X2 の器・盾・壁・ドーム |
| `tools/ue/33_build_cc_hull_hole.py` | `M_CC_HullHole` | 自機の照準の近くを透かす。`xgear.CCHullHole` 既定 0 |

## 10. `xgear.CCFxSet` と前の道・新しい道

- **値ごとの中身**（`Fx2.cpp:35-37`・`262-279`・`181-189`）:
  - 0 = 前の VFX の道（`NS_CC_*` と C++ の線・手触りなし）
  - 1 = 戦いの芯（砲口・弾・着弾・撃破・手触り）
  - 2 = + スキルと奥の手（`Sk_*`・技の抜け・調整の見えの門）
  - 3 = + 場（`Fd_*`）= 既定
  - 4〜6 = 素材の回の `NS_X2_*` とメッシュの層（4 = 芯・5 = + スキル・6 = + 場）
- **「セット」の意味**: 段ごとに累積した効果の版の番号。
- **配る版では口ごと外して 3 に固定**（`Fx2.cpp:31-40`）。`xgear.CCFxTune` と `CCVfxFoeLos` も Cheat の印で、配る版では動かせないと読む。ただし Cheat の扱いは未確認。
- **前の道の物で、今も既定で出ている物**:
  1. `NS_CC_Field_Heal_N`・`Field_Anchor_N`・`Field_Canopy_A/F`（`CombatView.cpp:187`）
  2. 撃破の溜めの写しの材 `M_CC_Vfx_Ghost_A/F`（`CombatView.cpp:1356-1357`・`1406-1421`）。部品が無い時の欠片 `SM_CC_VfxShard2` + `ShardGlass`
  3. 見えの器の C++ の線（§7 (A) の 4 つ）

## 11. 「仮の印」（docs/89）

- `docs/89_CC_Game_Design.md:174-178` の「チームの仮の印」は、**チームの見分け**（頭上の菱形・機体の縁の光・名札と体力の棒の色）。技の印ではない。docs/86 の「仮の印」（`docs/86_CC_Network_Design.md:153`）も、照準の当たりの印（予測）で VFX ではない。
- 技の側の「仮の見え」はコードのコメントに在る:
  - `CombatView.cpp:767`（加速パネル）
  - `CombatView.cpp:794`（追い風の道）
  - `CombatView.cpp:833`・`954`（衛星攻撃の予告）
  - `CombatView.cpp:977`（バリア）
  - `Wall.cpp` の進む壁（「仮 = 磨きは Fable」）
  - docs/92 §8.5（`docs/92_CC_HUD_VFX_Design_Language.md:323`）
  - このうち既定でも C++ の線で出るのは無い（どれも X2 か材の版へ置き換わっている）。

## 12. 読み切れなかった所・未確認

1. **UE の中の資産が本当に在るか**（`/Game/XGear/VFX`・`VFX2` の数・`X2Ready`・`TuneReady` が真か）。UE を開いていない。欠けていれば §7 (D) の C++ の線へ落ちる。
2. **Niagara の系の中身**（エミッタの数・粒の数・寿命）。`VfxBuild.cpp` の表（`Table3` ほか）を通読していない。系ごとの寿命と粒の数は未確認。
3. `CombatView6.cpp` の 1626〜1829（時間で消える物の描き手）は要所だけ読んだ。`GxSnapA`・`GxCrack` などの細かい数は未確認。
4. **主射撃の武器表に爆ぜる弾（`SplashRM` > 0）が既定で在るか**は未確認（爆風の輪 G20 が既定で出るかを決める）。
5. ミラージュ（ジャマー F）と特性 5 つは、専用の見えをコードで見つけていない。無いとは言い切れない。
6. ブースト・リスポーン直後の無敵の見えは、カメラ（画角・アーム）のほかに見つけていない。
7. 弾道の筋が Niagara の null（間引き）になった弾は、四角の線で描く（`CombatView.cpp:617`）。どれだけ起きるかは未確認。
8. HUD は技の見えを世界の中に線で描く所を見つけていない（頭上の印・名札・照準の周りは対象外）。封印の HUD の乱れ（`HUDLook.cpp:6360-6472`）だけを挙げた。
9. 細かい不具合として見つけた物（見えへの影響は無い・数えるだけ）: `CombatView4.cpp:252` の `Bk.Slot = bBack ? 8 : 9;` がコメントの中に入っていて、出撃も「復帰」の番号 8 で数えられる。
10. 盤面（`BoardView.cpp`）のコアの輪・制圧の結晶の光・暗闇は対象外として深く読んでいない。
