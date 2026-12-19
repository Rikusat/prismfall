> RI1 段 1 の調べ（2026-12-20・読むだけの調べ役の返りをそのまま保存・コードの行は 9bb27c5f の時点）。

# X-GEAR CC の VFX の「作る道」と「出す道」の手引き（X3 を足す人向け・読むだけで調べた）

前提: コード・docs・UE・ビルドには触れていません。`C:\xgear_tools\ref_private\` は開いていません。
読んだ物のうち 1 つだけリポジトリの外にあります: `C:\xgear_tools\tune1\capset.sh`（ref_private ではありません）。
リポジトリの根 = `C:\Users\佐藤　陸\prismfall\prismfall`。C++ = `tools/ue/cpp_src/XGear/`。

## 0. 先に読む事（次の人がつまずく所）

**依頼文の行番号と、実際の場所が違う所**
- `X2Ready` は XGearCCFx2.cpp:262-297 ではなく **XGearCCCombatView5.cpp:155-168** に在ります。
- `TuneReady` は **XGearCCCombatView7.cpp:22-31** に在ります。
- XGearCCFx2.cpp:282-297 に在るのは別の門 `X2DefAssetsOk`（盾と壁の 11 資産）です。
- `tools/look/beta/tune3/scripts` と `tools/look/beta/vfx_m1/scripts` は在りません（ls で無いと出ました）。
- `capset.sh` はリポジトリに無く、`C:/xgear_tools/tune1/capset.sh` に在ります（docs/99_VFX_Record.md:177 も同じ置き場を書いています）。
- `xgear.CCFxSeq` と `xgear.CCVfxDemo` は cpp_src/XGear 全体を grep して 0 件でした。
- `xgear.CCShotAt` も 0 件です（`TEXT("xgear.CCShot…")` の字を全部拾った結果）。

**作りの上の罠（どれもコードで確かめました）**
1. **材の確かめと UE の建て方が食い違う所があります。** x2_shaders.py:738-739 の `_TYPES` は入力名 `Vc`・`Pc` を持っていますが、30_build_cc_vfx2.py:484-487 の `x2_input` は `Vc`・`Pc` を知りません。そのため `--check` は通るのに、content の工程では `🔴 知らない入力` で落ちます。インスタンスごとの値（PerInstanceCustomData）を読む入力もまだ在りません。
2. **`make_x2` が使い道の旗を立てるのは `usage == "particle"` の時だけ**です（30:559-561）。
   - インスタンスの網の旗（`used_with_instanced_static_meshes`）は立てません。前例 = 07_build_field.py:393・18_build_cc_kit.py:645。旗が無いと既定の材に落ちる、という実例 = XGearCCExt.cpp:204。
   - Niagara のリボンの旗（`MATUSAGE_NIAGARA_RIBBONS`）も立てません。前例 = 22_build_cc_vfx.py:212。
   - X3 の ②（杭）と ③（糸）には、ここに新しい分かれ道が要ります。
3. **既定の `xgear.CCFxSet 3` では、`Skill()` と `Field()` は `NS_X1_` を読みます**（`LoadS` = XGearCCFx2.cpp:181-189・`GFxSet >= 3 + Stage` の時だけ NS_X2_）。
   - 配る版は版が 3 に固定です（XGearCCFx2.cpp:39）。
   - 既定で `NS_X2_` を直に読むのは `GapFx` だけです。`GapFx` は名前の頭に `Gp_` を付け、`Gap()` の門を通します（XGearCCFx2.cpp:475-486）。
   - したがって **X3 の Niagara は `Gp_` の名前で Table3 に足し、`GapFx` で出す**のが、既定のまま届く道です。
4. **同時の上限 `xgear.CCFx2MaxLive` を見ているのは `Impact` だけ**です（XGearCCFx2.cpp:397）。`SpawnAt`・`GapFx` は上限を見ません。
5. **`BuildOne` は系の名前で振る舞いが変わります**（XGearCCVfxBuild.cpp:418-425）。
   - NS_X1_・NS_X2_ の系は、名前に `Tracer_` が入っていない限り、固定の境界 ±1200 cm になります（`Kill_` `Break_` = 1800・`Fd_` = 広い箱）。
   - 遠くへ飛ぶ弾（クラゲ）に付けると境界の外で消える恐れがあります（**未確認**）。
   - エミッタが 2 つ以上の系には `_Neg`（崩した版）が自動で作られます（1689 行）。ただし `Gp_` の頭は除かれます。
6. **リボンは動いた前例が在りません。** 手伝いの関数 `Ribbon()` は `[[maybe_unused]]` で、「1 本も描かれなかった」と書かれています（XGearCCVfxBuild.cpp:188）。同じ事が docs/92:176 と vfx_s1/STATE.md:12,66 にも在ります。
   - 動いている道は、網の帯 `SM_X2_Ribbon`・`RibbonX` を X2Draw で置くやり方だけです。
7. **X2 の器の池は 160 個を全部の見えで分け合い、`TakeComp` は `UStaticMeshComponent` しか作りません**（XGearCCCombatView.cpp:1314-1331）。数十本の杭は、器を別に持つ必要があります。
   - XGearCCCombatView5.cpp:369 のログの字はまだ「/ 72」のまま（古い数）です。
8. **入力のファイルを新しく足したら、xgear_cache.py の INPUTS にも足します**（xgear_cache.py:89-90 の注 =「入力に足していなかった = 式を直したのに工程が飛ばされた」）。
   - XGearCCVfxBuild.cpp を直すと、工程 22 と 30 の両方が走ります（88-90 行）。

---

## A. 材を作る道

### A-1. 式の書き方（tools/vfx/x2_shaders.py）

- このファイルが真実源です（x2_shaders.py:2-12）。
- 式 = Custom ノードの HLSL の本文で、`return float4(発光の色, 不透明度)` で終わります。押し出し（wpo）は `float3` を返します。
- **入力の名前**（x2_shaders.py:7-12）:
  - 位置と向き: `UV`/`UV1`/`UV2`/`UV3`・`N`（法線）・`V`（カメラへの向き）・`Wp`（世界の位置）・`Ts`・`Pd`・`Lp`・`Ox`
  - 時刻と粒: `Rt`（粒の年齢）・`Sd`（種）・`Tm`（時刻 秒）
  - 色と口: `Team`・`Lin`
  - 30 の側はこのほかに `Oy`・`Cp`・`Sdp`・`Op` も受けます（30:468-485）。
- **口の書き方**: `params={名前: 既定}`（数）・`vparams={名前:(x,y,z,w)}`（4 つ組）・`tex=[絵]`。絵は式の中では `<名前>` と `<名前>Sampler` で読みます。
- **手伝い**（どちらも struct で書いて変数を 1 つ作る形）:
  - `PRELUDE`（x1 の `XF F`）= `F.sat`・`F.eo`・`F.ei`・`F.eb` ほか
  - `PRELUDE2`（`XG G`）= 被弾の輪 `G.ring`・`G.flash`・`G.flash2`・コマ送り `G.fb`（24-46 行）
- 不揃いな多角形の板（ボロノイ）を式で書いた前例 = `HULLH` の `H.h33` と `HULLFX` の種類 0（x2_shaders.py:501-532）。

**1 つの材の定義の全体 = FloorDisc / FloorRing（式 + 表の行）**

x2_shaders.py:357-370:
```python
# ---- 床の輪（SM_X2_Ring / RingThin・UV = 周り, 内 0 → 外 1）: P0 = 周りの山形の数 / P1 = 山形の流れる速さ（+ = 外へ・− = 内へ）/ P2 = 濃さ / P3 = 山形の濃さ 0〜1
FLOOR_RING = (
    "float a = UV.x; float r = UV.y;"
    " float f = frac(r * RADK - Tm * P1 + abs(frac(a * P0) - 0.5) * ZIG);"
    " float arrow = smoothstep(AW0, AW0 + 0.08, f) * (1.0 - smoothstep(0.84, 0.94, f)) * ARK;"
    " float outer = 1.0 - smoothstep(0.0, 0.22, 1.0 - r);"
    " float outc = 1.0 - smoothstep(0.0, 0.07, 1.0 - r);"
    " float inner = (1.0 - smoothstep(0.0, 0.06, r)) * INK;"
    " float n = Texture2DSample(Noise, NoiseSampler, float2(a * P0 * 0.5, r * 0.6 + Tm * 0.07)).r;"
    " float fill = FILL * (0.35 + 0.65 * r * r);"
    " float al = saturate(fill + arrow * P3 * (0.35 + 0.45 * r) * (0.7 + 0.5 * n) + outer * OUTK + inner) * Col.a * P2;"
    " float3 col = lerp(Col.rgb * (1.7 + 0.9 * n + 1.2 * arrow * P3), " + WHITE + " * 3.2, outc * 0.16 * OUTK);"
    " return float4(col, al);"
)
```

x2_shaders.py:477-483:
```python
COLP = {"Col": (1.0, 1.0, 1.0, 1.0)}
P4 = {"P0": 1.0, "P1": 0.0, "P2": 1.0, "P3": 0.0}
MATS.update({
    "Beam": dict(code=BEAM, inputs=["UV", "Tm"], tex=["Noise", "Arc"], params=dict(P4, Sat=0.0), vparams=dict(COLP), wpo=BEAM_WPO, wpo_inputs=["Lp", "Ox", "Oy", "Cp", "Wp"], team=False, usage="mesh", nf=(60.0, 140.0)),
    "Curtain": dict(code=CURTAIN, inputs=["UV", "N", "V", "Tm"], tex=["Noise"], params=dict(P4), vparams=dict(COLP), team=False, usage="mesh", nf=(120.0, 380.0)),
    "FloorDisc": dict(code=sub(FLOOR_RING, RADK=9.0, FILL=0.03, OUTK=0.0, INK=0.0, AW0=0.70, ARK=0.34, ZIG=0.5), inputs=["UV", "Tm"], tex=["Noise"], params=dict(P4), vparams=dict(COLP), team=False, usage="mesh", nf=(60.0, 140.0)),
```

- `sub()`（x2_shaders.py:268-273）は大文字の置き字（RADK など）を数に書き換えます。長い名前から順に置き換えます。
- **表の欄**（x2_shaders.py:283-285）:
  - `team` = True なら A と F の 2 つ / False なら N の 1 つ
  - `seed` = 種の作り方
  - `wpo`・`wpo_inputs`・`wpo_local` = 押し出し
  - `lit` = 世界の光を受ける
  - `cap` = 色みを保つ上限
  - `nf` = カメラの近くで薄れる距離（始まり, 幅 cm）
  - `usage` = `"mesh"` か `"particle"`
  - `onesided`・`nodepth` は 30 の側が読みます（30:525-527）。
- **確かめ（UE なし）**: `py -3 -X utf8 tools/vfx/x2_shaders.py --check`。fxc に式を全部通します（x2_shaders.py:742-770）。fxc は `C:\Program Files (x86)\Windows Kits\10\bin\10.0.26100.0\x64\fxc.exe` を見ます。
- 版の札は `VER = "x2-v54"`（x2_shaders.py:735）で、ログに出るだけです。

### A-2. UE の材にする流れ（tools/ue/30_build_cc_vfx2.py）

- 30 は式を `runpy` で読みます（30:391-392）。
- `x2_main`（30:567-608）の順:
  1. 前の `NS_X2_*` を消す
  2. 絵（`x2_textures`）
  3. 網（`x2_meshes`）
  4. 材を表の全部について作る: `for key,d in MATS: for team in (A,F) or (N,): make_x2`
  5. C++ の `build_set3()`
  6. 置き場ごと保存
- **ノードの組み方** = Custom ノード 1 つ（`x2_custom`・30:491-516）です。
  - 入力 = 式の入力 + params（ScalarParameter）+ vparams（VectorParameter → AppendVector）+ 絵（TextureObject・MASKS）
  - 本文 = `XS["PRELUDE"] + PRELUDE2 + code`（30:494）

30:519-564 `make_x2`（材の属性の決め方・抜き書き）:
```python
def make_x2(key, d, team):
    name = f"M_X2_{key}_{team}"
    m, path = new_mat(name)
    lit = bool(d.get("lit"))
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_DEFAULT_LIT if lit else unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", not bool(d.get("onesided")))   # 技の抜けを埋める回: 機体の写し = 表の面だけ
    if d.get("nodepth"):
        m.set_editor_property("disable_depth_test", True)   # 壁越しの輪郭（奥行きを見ない）
    ...
    if d.get("usage") == "particle":
        for use in (unreal.MaterialUsage.MATUSAGE_NIAGARA_SPRITES, unreal.MaterialUsage.MATUSAGE_NIAGARA_MESH_PARTICLES):
            mel.set_material_usage(m, use)
    mel.recompile_material(m)
    eal.save_asset(path)
```

- **属性**: 全部 半透明・既定は unlit で、`lit` の時だけ光を受けます。両面が既定です。
  - 加算（ADDITIVE）は 30 には在りません。前例は 22_build_cc_vfx.py:43（`ADDITIVE` の表）と 07_build_field.py:390。
- **出口**:
  - RGB → `times_expk`（材の表の `ExpK` を掛ける）→ 発光（30:544）
  - A → `near_fade`（PixelDepth で、カメラの近くで薄れる・`nf`）→ 不透明度（30:537）
  - `cap` が在れば、色の成分の最大を上限に収めます（30:532-535）。
  - `wpo` が在れば押し出しへ繋ぎます。`wpo_local` の時は Local→World の Transform を通します（30:548-558）。
- **接尾辞**: `_A` / `_F` = 材の表（MPC `/Game/XGear/VFX/MPC_XGearCCVfx`）の `TeamAlly` / `TeamFoe` を `Team` に繋ぎます（30:70-77・461-465）。`_N` = 中立で、`Team` = 定数 (0.8, 0.8, 0.85) です。
- **動的な材の口の決まり**: `Col` = VectorParameter で、A まで 4 つ組にします（30:502-505。`link(e, "A", ap, "B")` = 4 つ目は出力ピン "A"）。`P0`〜`P3` は `P4` の既定 1, 0, 1, 0 です。C++ の X2Draw が毎回この 5 つを書きます（D 節）。
- **その材だけ建て直す**: `XG_X2_MATS=名前,名前`（30:569-581）。全部の建て直しは約 28 分と書かれています（30:569）。
  - 前の回（NS_X1_）を作り直さない口: `XG_X2_ONLY=1`（30:651-659）。

### A-3. 材を 1 つ足す時に書き足す所

1. x2_shaders.py: 式の文字列 + `MATS.update({...})` の 1 行。新しい入力名を使うなら `_TYPES`（738-739）にも足します。
2. 30_build_cc_vfx2.py: 新しい入力名なら `x2_input`（445-488）に足します。新しい使い道（インスタンスの網・リボン）なら `make_x2` の 559-561 に分かれ道を足します。
3. 新しい絵なら x2_textures.py と 30 の `X2_TEX`（30:394）。
4. C++ で使う所: 読みの門（D-4）へ名前を足します。

### A-4. 罠（注から拾えた物）

- **出力ピンの名前**: VertexColor の色の出力ピンは "RGB" ではなく ""（空）です。"RGB" で繋ぐと黙って失敗します（21_build_cc_view_emissive.py:7-8・61-66）。A は "A" です（同 75 行）。ParticleColor は "RGBA" で繋いでいます（22_build_cc_vfx.py:193）。
- **Noise ノードの入力名**: "Position" では繋がらず、""（最初の入力）で繋ぎます（18_build_cc_kit.py:393）。
- **Sine/Cosine の周期**: 既定は 1 です（入力 1 で 1 周・18_build_cc_kit.py:1589・2493・2574）。2π にしたい時は `period=6.2831853` を書きます。
- **繋ぎは戻り値で確かめます**: 30 の `link()` は失敗すると例外を出します（30:35-37）。21 は繋いだ後に読み戻して確かめています（21:109-118）。
- **材の表（MPC）は消さずに欄だけ足します**（22:47-48 = p236c の注・30:40-60）。
- **Custom の additional_defines に関数の形のマクロは書けません**（07_build_field.py:397-398）。

---

## B. 網を作る道

### B-1. 網の定義（tools/vfx/x2_meshes.py）

- 頂点 1 つ = 18 個の数: 位置 3・法線 3・UV0〜UV3 各 2・色 4（x2_meshes.py:6・15・40-42）。
- 単位は cm、軸は UE（X 前・Y 右・Z 上）、面の表は反時計回り（x2_meshes.py:5）です。
- 平らに光る面（面ごとに頂点を分け、UV に 3 辺までの距離を持つ）= `Mesh.facet`（47-59）。
- 例 = `DomeS`（なめらかな半球・x2_meshes.py:471-489）:
```python
def dome_smooth(nring=20, nseg=72):
    m = Mesh()
    rows = []
    for j in range(nring + 1):
        e = (math.pi / 2) * j / nring
        cz = math.sin(e); cr = math.cos(e)
        row = []
        for i in range(nseg + 1):
            a = 2 * math.pi * i / nseg
            d = (cr * math.cos(a), cr * math.sin(a), cz)
            row.append(m.vert((100.0 * d[0], 100.0 * d[1], 100.0 * d[2]), d, (i / nseg, cz), (d[0] / (1.0 + cz), d[1] / (1.0 + cz))))
        rows.append(row)
    for j in range(nring):
        for i in range(nseg):
            a, b, c, d = rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]
            m.tri(a, b, c); m.tri(a, c, d)
    return m
```
- 名前の一覧 = `build_all()`（492-518）。資産の名前は `SM_X2_<名前>` です。
- X3 に使える在る形:
  - `Disc` = `ring(64, 0.10, 8)`。内の半径 10% の円盤で、UV0 = (周り, 内→外)。
  - `_icosphere`（407-427）= 三角で割った球。③ の半球に使えます。
  - `crystal_shard(nside=6)`（303-326）= 六角の両錐。② の下敷きに使えます。
  - `Ribbon`・`RibbonX`（347-362）= 帯。
- 下見（UE なし）: x2_mesh_preview.py。`__main__` は数と境界を出します（521-526）。

### B-2. UXGearCCVfxBuild::BuildMesh への渡り

- Python は `unreal.XGearCCVfxBuild.build_mesh("SM_X2_"+nm, [float…] 頂点の平らな配列, [int…] 番号)` を呼びます（30:434-442）。JSON は通しません。戻りの 1 行が ✅ で始まらなければ例外になります。
- C++ の側は XGearCCVfxBuild.cpp:1364-1453 です。
  - 18 個の刻み・番号の範囲を確かめます。
  - 在る網は `ReleaseResources()`＋`ReleaseResourcesFence.Wait()` の後に建て直し、新しい網は `NewObject` で作ります（1374-1379）。
  - UV は 4 組、色はそのまま入れます（1387・1411-1412）。面積 0 の三角は飛ばします（1416）。
  - 材の枠は 1 つ（"Fx"・既定の材・1389・1420）。
  - 建てる決まり: 法線は計算し直さない・ライトマップの UV は作らない・UV は全部の精度（1423-1433）。建てた後に既定へ戻されたら、もう一度入れ直します（1437-1440）。
  - 当たりは作りません（`bBuildSimpleCollision = false`・1431）。器の側でも NoCollision です（CombatView.cpp:1323）。
  - 距離場は切ります（`bGenerateMeshDistanceField=false`）・`NeverStream`（1441-1442）。
  - 証人 = 建った面の数が渡した数と同じ・UV が 4 組以上（1450）。
- **Nanite は BuildMesh で何も設定していません = 既定のまま（未確認）。**
  - 機体の網を X2DrawSM に渡す時は `SetForceDisableNanite(true)` を呼びます（CombatView6.cpp:83）。理由は「Nanite = 半透明の材を描けない」と注に在ります。
- 網を 1 つ足す時: x2_meshes.py に関数を書き、`build_all()` に 1 行足します。C++ で使う所の読み（`X2LoadMesh` が名前で読む）と門（D-4）にも足します。

---

## C. Niagara を作る道（XGearCCVfxBuild.cpp）

- **雛形** = `/Niagara/DefaultAssets/Templates/Emitters/<名前>.<名前>`（42 行）。名前の一覧（35-38 行）:
  - `DirectionalBurst`・`OmnidirectionalBurst`・`SimpleSpriteBurst`・`ConfettiBurst`・`UpwardMeshBurst`
  - `StaticBeam`・`DynamicBeam`・`LocationBasedRibbon`・`Fountain`・`HangingParticulates`・`SingleLoopingParticle`・`Minimal`
  - このほか、エンジンの雛形の系を XGearCCVfx.cpp:182・191・199 が読みます（`/Niagara/DefaultAssets/Templates/Systems/DirectionalBurstLightweight`・`DirectionalBurst`・`SimpleExplosion`）。
- **欄の名前は推測で書きません。** `Dump()` が雛形の欄を全部ログへ出します（XGearCCVfxBuild.h:5・.cpp:69-106）。
- **表の 1 行の形**（113-120 行）:
```cpp
struct FOv { FString Key; int32 Type = 0; float A = 0.f, B = 0.f, C = 0.f, D = 0.f; };   // Type: 0 小数 / 1 整数 / 2 2 成分 / 3 3 成分 / 4 色
...
struct FEm { FString Template, Mat; TArray<FOv> Ov; float PivotV = -1.f; FString Mesh; int32 Face = 0; FVector MeshScale = FVector::ZeroVector; bool bLocal = false; TArray<FString> Off; };
...
struct FSysDef { FString Name; TArray<FEm> Ems; bool bNeutral = false; FLinearColor Col = FLinearColor::White; };
```
- **型の関数**（996-1065）:
  - `X1Card`（止まった板）・`X1Puff`（塵）・`X1Sparks`・`X1Tongue`
  - `X1Quad`（面に沿う板 = 網の粒 1 枚）・`X1Mesh`（網の粒）・`X1Tracer`・`X1Stagger`（遅れと確率）
- 例 = `X1Mesh` の元の `MeshShards`（160-167 行）:
```cpp
FEm E; E.Template = TEXT("UpwardMeshBurst"); E.Mat = TEXT("ShardMesh");
E.Ov = { OI(TEXT("SpawnBurst_Instantaneous.Spawn Count"), N), OF(TEXT("InitializeParticle.Lifetime Min"), L0), OF(TEXT("InitializeParticle.Lifetime Max"), L1),
         OF(TEXT("RandomRangeFloat.Minimum"), V0), OF(TEXT("RandomRangeFloat.Maximum"), V1), OF(TEXT("AddVelocity.Cone Angle"), Cone),
         OF(TEXT("InitializeParticle.Mesh Uniform Scale Min"), S0), OF(TEXT("InitializeParticle.Mesh Uniform Scale Max"), S1),
         O3(TEXT("AddVelocity.Cone Axis"), 1.f, 0.f, 0.f),   // 吹き出す軸 = 効果の前（撃破 = 上・当たり = 面の法線・砲口 = 撃つ向き）
         O3(TEXT("GravityForce.Gravity"), 0.f, 0.f, Gz), OF(TEXT("Drag.Drag"), Drag), OF(TEXT("EmitterState.Loop Duration"), L1 + 0.05f),
         OF(TEXT("SolveForcesAndVelocity.Speed Limit"), 6000.f) };
```
- **各欄の決め方**:
  - 数 = `Spawn Count`
  - 寿命 = `InitializeParticle.Lifetime Min/Max`
  - 速さ = `RandomRangeFloat.*`。DirectionalBurst の時は `RandomRangeFloat001.*`（177 行）
  - 重力 = `GravityForce.Gravity`（3 成分）
  - 大きさ = `Uniform Sprite Size` か `Mesh Uniform Scale`
  - 遅れ = `SpawnBurst_Instantaneous.Spawn Time`（998 行）
  - 色 = チームの色は材の側（`_A`/`_F`）が持ちます。粒の色を書くのは `bNeutral` の時だけです（364 行）。
- **欄の書き込み**: `Constants.<エミッタ名>.<モジュール>.<入力>` へ書きます（360-370）。1 つも当たらない欄が在れば 🔴 で落ちます（417 行）。
- **切る部品**: `E.Off` に名前を並べると `SetModuleIsEnabled(false)` で切ります。1 つも当たらなければ落ちます（336-359）。
- **材の当て方**（371-415 行）:
  - 名前 = `<頭><名前>_<A|F|N>`
  - 後ろの `@N` = 中立の材
  - 頭の `^` = M_X1_ の材
  - 頭の `#` = /Game/XGear/VFX の材をフルの名前で
  - 描き手の種類で分かれます: スプライト（`Face` 1 = 決まった向き / 3 = カメラへ向く）・**リボン**（392-398 行）・網の粒（399-413）。
- **リボン**:
  - 使っている所は 13 行の include と 392-398 行の材の当て分けだけです。
  - 表に使う型 `Ribbon()` は `[[maybe_unused]]` で、注は「🔴 p200: この雛形の帯は 1 本も描かれなかった（記録として残す・表では使わない）」（188-193）。
  - LocationBasedRibbon は世界の座標へ直す処理まで在ります（330-334）。
  - 描かれなかった理由は記録に在りません（**未確認**）。
  - 材の側で ribbon の旗を立てた前例は 22_build_cc_vfx.py:212 です。30 は立てません。
- **網の粒の向き**: `E.Face == 2` → `Mr->FacingMode = ENiagaraMeshFacingMode::Velocity`（408 行）。
  - 面に沿う板 `X1Quad` は Face 2 を使い、雛形の `UpdateMeshOrientation`・`InitialMeshOrientation` を切ります（1044-1047）。最初の向きが乱数で、撮るたびに板が寝たり立ったりしたためです。
  - 網の粒の網と倍率 = `E.Mesh`・`E.MeshScale`（401-407）。
- **第 3 の表** = `Table3()`（1489-1696）。`BuildSet3` が置き場を `/Game/XGear/VFX2/`・`NS_X2_`・`M_X2_` に切り替えて組みます（1461-1485）。
  - 材の名前が全部 `@N` なら N の 1 つ、それ以外は A と F を作ります（1468-1471）。
  - 前例 = `Gp_*` の行（1657-1683）。
- 保存は C++ ではなく 30 が `save_directory` でします（30:604）。

---

## D. 出す道（X2 の器）

### D-1. X2Draw（XGearCCCombatView5.cpp:170-209・写し）
```cpp
UMaterialInstanceDynamic* AXGearCCCombatView::X2Draw(uint64 Key, const TCHAR* MeshN, const TCHAR* MatN, const FTransform& T, const FLinearColor& Col, float P0, float P1, float P2, float P3)
{
	UStaticMesh* Sm = X2LoadMesh(MeshN);
	UMaterialInterface* Mat = X2LoadMat(MatN);
	if (!Sm || !Mat) { return nullptr; }
	FX2Inst* I = X2Insts.Find(Key);
	if (!I)
	{
		int32 Ci = -1;
		UStaticMeshComponent* Cn = TakeComp(X2Pool, Ci, 160);   // 技の抜けを埋める回: 72 → 160（状態・ビーム・区画の層が増えた）
		if (!Cn || Ci < 0) { ++NX2Full; return nullptr; }
		while (X2PoolMids.Num() <= Ci) { X2PoolMids.Add(nullptr); X2PoolMat.Add(nullptr); }
		Cn->SetVisibility(true);
		I = &X2Insts.Add(Key);
		I->Comp = Ci;
	}
	UStaticMeshComponent* C = X2Pool[I->Comp];
	if (!C) { return nullptr; }
	if (C->GetStaticMesh() != Sm) { C->SetStaticMesh(Sm); }
	if (!X2PoolMids[I->Comp] || X2PoolMat[I->Comp] != Mat)
	{
		X2PoolMids[I->Comp] = UMaterialInstanceDynamic::Create(Mat, this);
		X2PoolMat[I->Comp] = Mat;
		C->SetMaterial(0, X2PoolMids[I->Comp]);
	}
	C->SetWorldTransform(T);
	if (C->TranslucencySortPriority != 0) { C->SetTranslucentSortPriority(0); }
	I->Frame = X2Frame;
	UMaterialInstanceDynamic* M = X2PoolMids[I->Comp];
	if (M)
	{
		M->SetVectorParameterValue(TEXT("Col"), Col);
		M->SetScalarParameterValue(TEXT("P0"), P0);
		M->SetScalarParameterValue(TEXT("P1"), P1);
		M->SetScalarParameterValue(TEXT("P2"), P2);
		M->SetScalarParameterValue(TEXT("P3"), P3);
	}
	++NX2Draw;
	return M;
}
```
- `MeshN` は `SM_X2_<MeshN>` を、`MatN` は `M_X2_<MatN>` を読みます（`X2LoadMesh`・`X2LoadMat` = 131-153）。どちらも 1 度引いた物を覚えておき、無ければ「無い」と覚えて 🔴 の行を 1 回出します。
- **毎フレーム置き直します。** 置かれなかった鍵は、次の Tick の頭の `X2End()` が隠して外します（CombatView5.cpp:211-223・呼ぶ所 = CombatView.cpp:128）。
- 戻りの動的な材に、そのほかの欄（`Sat`・`Q0` など）を足して書けます（CombatView5.cpp:232・CombatView7.cpp:111-118）。
- **X2DrawSM**（CombatView6.cpp:66-104）は網を直に受け取ります。違いは 3 つです:
  - Nanite を切る（83 行）
  - 全部の材の枠に同じ動的な材を当てる（88 行）
  - 半透明の描く順 `SortPri` を持つ（91 行）
- 器を作る所 = `TakeComp`（CombatView.cpp:1314-1331）。隠れている部品を使い回し、上限に届けば nullptr を返します。部品は NoCollision・影なし・絶対の位置です。

### D-2. 区画の見えの型 = 回復の場（XGearCCCombatView7.cpp:71-99・写し）
```cpp
		if (Fd.Kind == 1)
		{
			// ---- 回復フィールド（黄緑のまま）: 主 = 真ん中の上に浮くチームの色の結晶体（誰の区画か）/ 副 = 結晶体から縁の 6 点へ降りる光の糸（残りの秒で 1 本ずつ消える）+ 留めの結晶 / 地 = 縁の低い炎の幕・床の山形 ----
			const FLinearColor Gc(0.10f, 1.f, 0.32f, 1.f);
			const float Life = FMath::Max(Skill::RecoverFieldSec, 0.1f), Rem = Fd.EndTime - NowS;
			X2Draw(K0 | 16, TEXT("RingMid"), TEXT("FloorRing_N"), FTransform(R0, Ct, FVector(Rs * (0.92f + 0.08f * InK))), Gc, 36.f, 0.25f, K, 0.45f);
			X2Draw(K0 | 17, TEXT("Tube"), TEXT("Aura_N"), FTransform(R0, Ct, FVector(Rs, Rs, 1.25f * InK)), FLinearColor(Gc.R, Gc.G, Gc.B, 1.f), float(FMath::RoundToInt(6.2832f * Rs / 3.2f)), 0.30f, K * 0.85f, 1.f);
			X2Draw(K0 | 18, TEXT("Disc"), TEXT("FloorDisc_N"), FTransform(R0, Ct - FVector(0.f, 0.f, 2.f), FVector(Rs * 0.74f)), FLinearColor(Gc.R, Gc.G, Gc.B, 0.32f), 14.f, 0.22f, K, 0.45f);
			const float EndC = FMath::Clamp(Rem / 0.5f, 0.f, 1.f);
			const float Cs = (0.30f + 0.70f * InK) * EndC * (2.f - EndC);
			const FVector Top = Ct + FVector(0.f, 0.f, 320.f + 12.f * FMath::Sin(Tw * 1.3f));
			const float Spin = Tw * 26.f;
			// 味方 = 細く背の高い両錐（◇）/ 相手 = 低く幅の広い逆さの結晶（▽）= 色を抜いても形で分かる
			if (bMine) { X2Draw(K0 | 19, TEXT("Crystal_1"), TEXT("CrystalD_N"), FTransform(FRotator(90.f, Spin, 0.f), Top, FVector(2.1f, 4.2f, 4.2f) * Cs), Tc); }
			else { X2Draw(K0 | 19, TEXT("Crystal_2"), TEXT("CrystalD_N"), FTransform(FRotator(-90.f, Spin, 0.f), Top, FVector(1.4f, 4.2f, 4.2f) * Cs), Tc); }
			X2Draw(K0 | 20, TEXT("RingThin"), TEXT("FloorRing_N"), FTransform(FRotator(0.f, -Spin * 1.6f, 0.f), Top - FVector(0.f, 0.f, 6.f), FVector(1.5f * Cs)), FLinearColor(Tc.R, Tc.G, Tc.B, 0.9f), 6.f, 0.f, K, 0.f);   // 結晶体の腰の輪（チームの色）
			const int32 NTh = FMath::Clamp(FMath::CeilToInt(Rem / Life * 6.f), 0, 6);
			for (int32 k = 0; k < 6; ++k)
			{
				const float An = FMath::DegreesToRadians(60.f * float(k) + 15.f);
				const FVector Dv(FMath::Cos(An), FMath::Sin(An), 0.f);
				const FVector Rim = Ct + Dv * (Rs * 100.f);
				const bool bOn = k < NTh;
				const float Fr6 = FMath::Clamp(Rem / Life * 6.f - float(k), 0.f, 1.f);   // 批評 r2・敵役: 高さが残りを運んでいない = この留めの持ち分（8 秒の 1/6）の残り
				X2Draw(K0 | uint64(24 + k), TEXT("Crystal_0"), TEXT("CrystalD_N"), FTransform(FRotator(90.f, 60.f * float(k), 0.f), Rim + FVector(0.f, 0.f, 24.f + 65.f * Fr6), FVector(0.55f + 1.45f * Fr6, 0.8f + 0.35f * Fr6, 0.8f + 0.35f * Fr6) * InK), bOn ? FLinearColor(Tc.R, Tc.G, Tc.B, 1.f) : FLinearColor(0.32f, 0.42f, 0.36f, 1.f));   // 持ち主の色（区画そのものは黄緑のまま）
				if (bOn) { DrawX2Beam(K0 | uint64(32 + k), Top - FVector(0.f, 0.f, 90.f * Cs), Rim + FVector(0.f, 0.f, 75.f), FLinearColor(Gc.R, Gc.G, Gc.B, 0.90f * K), 16.f, 2.f, 1.f, 140.f, 0.55f); }
			}
			++NTn[6];
		}
```
- この型の前提（CombatView7.cpp:39-70）:
  - `NowS = GS->Now()`（試合の時計）・`Tw = W->GetTimeSeconds()`（手元の世界の時刻）
  - 区画ごとの鍵 `Fk` = 位置・終わりの時刻・種類の hash。初めて見た手元の時刻と床の高さは `X2FieldSeen` が覚えます（46-60）。
  - `InK`（現れる = 0.30 秒で減速）・`OutK`（終わりの 0.40 秒で消える）・`K0 = uint64(Fk) << 8`（下 8 ビット = 層の番号）
  - 網の半径 1 m に合わせて `FVector(Rs)` で広げます。
- 呼ぶ所 = CombatView.cpp:752-754。門は `bTnF = bGapX2 && TuneLook && TuneReady()`（460 行）です。

### D-3. 時間で消える物の型

- 型の器 = `FGapFx`（CombatView.h:224-226）。`GapFxs` は 96 個までです。
- 足し方（XGearCCCombatView6.cpp:284-292・写し）:
```cpp
	auto Burst = [&](const FVector& At, const FVector& Nrm, float R0, float R1, float Dur, const FLinearColor& C)
	{
		FGapFx Fx; Fx.Kind = GxRingBurst; Fx.Key = NewKey(); Fx.T0 = Tw; Fx.Dur = Dur; Fx.A = At; Fx.B = Nrm; Fx.F0 = R0; Fx.F1 = R1; Fx.Col = C; AddFx(Fx);
	};
	// 飛び散る結晶の欠片 N 個（外と上へ・重力で落ちる・回る・縮んで消える）= 割れた・切れたの余韻
	auto Shards = [&](const FVector& At, int32 N, float SpeedCm, float Size, float Dur, const FLinearColor& C)
	{
		FGapFx Fx; Fx.Kind = GxShards; Fx.Key = NewKey(); Fx.T0 = Tw; Fx.Dur = Dur; Fx.A = At; Fx.I0 = FMath::Clamp(N, 1, 8); Fx.F0 = SpeedCm; Fx.F1 = Size; Fx.Col = C; Fx.Team = GapRng.RandHelper(1000); AddFx(Fx);
	};
```
- 描き方（XGearCCCombatView6.cpp:1771-1778・写し）:
```cpp
			case GxRingBurst:
			{
				// 弾ける輪 = 減速して広がり（F0 → F1 m）・加速して消える。B = 0 ならカメラへ向く
				const FVector Nn = F.B.IsNearlyZero() ? (CamP - F.A).GetSafeNormal() : F.B.GetSafeNormal();
				const float Rr = F.F0 + (F.F1 - F.F0) * GEo(K);
				X2Draw(F.Key, TEXT("RingMid"), TEXT("FloorRing_N"), FTransform(FaceZ(Nn), F.A, FVector(FMath::Max(Rr, 0.05f))), A1(F.Col, 1.f), 12.f, 0.f, 1.f - GEi(K), 0.f);
				break;
			}
```
- そのほかの決まり:
  - 種類の enum = CombatView6.cpp:61-62
  - 進み `K = (Tw - T0) / Dur`。1 以上で外し、0 未満で待ちます（1621-1637）。
  - `GxShards` の欠片は種 `F.Team` から決まった形で飛びます（1779-1794）。
  - 鍵 = `NewKey()`（229 行・効果ごとに 8 つ）。区画の物は `K0 | n`、機体の物は `GK(P, n)` です。docs/99:183 に「120+k・130+k は使用中 = 新しい物は 200 番台」と在ります。
  - 減速と加速の曲線 = `GEo`・`GEi`（CombatView6.cpp:43-44）。
- 別の型 = `X2Add`（CombatView5.cpp:374-383）。網・材・位置・大きさ S0→S1・長さを 1 行で足し、`TickX2Field`（497-506）が描きます。上限は 40 個です。門は `On2(W,2)`（版 5 以上）なので、既定では動きません。

### D-4. Niagara を出す関数と表（XGearCCFx2.cpp）

- `Load2P`（145-178）= 名前 → 資産。
  - 引く順: `/Game/XGear/VFX2/<頭><名前>[_Neg]_<A|F>` → 無ければ `_N` → 崩した版。
  - 読めた物は `AddToRoot` して覚えます。NS_X2_ が無い時は黙って nullptr を返します。
- `SpawnAt`（202-209）= `SpawnSystemAtLocation`（AutoRelease・PreCull）。
- `Skill`（422-438）は門 `On(W,2)` で、版 5 以上の時は出来事の列に積んで網の層へも回します。
- `GapFx`（475-495）は `Gp_<Name>` を読みます。
- **先読みの表**（529-584）= `Preload`。`Gp_` の一覧は 573-575 です。X3 の `Gp_` 名もここに足します（初めて出す瞬間の引っかかりを消すため）。
- 上限 = `xgear.CCFx2MaxLive`（125-126・既定 96）。見るのは Impact だけです（0 節の 4）。
- **読めたかの門**:
  - `X2Ready`（CombatView5.cpp:155-168）= 網 8 個・材 9 個の一覧
  - `TuneReady`（CombatView7.cpp:22-31）= `DomeS`・`Dome_N`・`Aura_N`・`ScanWall_N`
  - 盾と壁 = `X2DefAssetsOk`（XGearCCFx2.cpp:282-297）
  - 足した資産を載せるなら、`TuneReady` と同じ形で **X3 だけの門**（例: `X3Ready`）を作るのが筋です。`X2Ready` の一覧に足すと、欠けた時に既定の見え（TickGap など）まで巻き込みます（TickGap の門 = CombatView6.cpp:183）。
- **配る版の先読み** = XGearCCPreload.cpp:151-164。`/Game/XGear/VFX2` の `SM_X2_*`・`M_X2_*` を、頭の字で全部拾います。置き場と頭の字が同じなら自動で入ります。

---

## E. インスタンスでまとめて描く部品

- **CC の見えの器（CombatView*）は、ISM も HISM も使っていません**（grep で 0 件）。
- CC で ISM を使っている所:
  - XGearCCExt.cpp:283-335 = 可動橋の葉をまとめる。`NewObject<UInstancedStaticMeshComponent>`・`AddInstance`
  - XGearCCGameMode.cpp:309 = 数えるだけ
  - 盤面の BoardView は ISM を使っていません（grep で 0 件）。
- **インスタンスごとの値を材へ渡す前例**は PRISMFALL の側に在ります。XGearVfx.cpp:101-107 で `NumCustomDataFloats = 4`（AddInstance の前に決める）、346-352 で `AddInstance` → `SetCustomDataValue`。
  - 材の側 = `MaterialExpressionPerInstanceCustomData` と `data_index`（07_build_field.py:432-437・10_build_f2.py:447）。
- **使い道の旗**:
  - 立てる所 = 07_build_field.py:393 `m.set_editor_property("used_with_instanced_static_meshes", True)`・18_build_cc_kit.py:637-645（注「旗が無い材をインスタンスの網に載せると既定の材に落ちる（実走 p_merge1 = 灰色の腰壁）」）
  - C++ の確かめ = XGearCCExt.cpp:216-217 の `BM->GetUsageByFlag(MATUSAGE_InstancedStaticMeshes)`
  - **30 の make_x2 には無い** = X3 の杭の材には足す必要があります（0 節の 2）。
- インスタンスの網に動的な半透明の材を当てた時の見え・並びは **未確認**（前例が CC に無い）。

---

## F. 口（cvar）の作法

**配る版で固定する口（XGearCCFx2.cpp:31-40・写し）**
```cpp
	// 🔴 DIST1（Ric 2026-12-19・docs/78 §5z-57〜60・台帳 C-395）[配る版で閉じた口]: xgear.CCFxSet（効果の版）は配る版（旗 XGEAR_WITH_PROBE = 0）では
	//    口ごと外す = 3 に固定。🔴 前の VFX の道（0 = 手触りなし・見えない敵に当たった光などの門が全部は無い道）と素材の回の版（4〜6）には配る版から届かない。
	//    開発の版・測る版は今のまま（撮りの台本 STATIC と基準の撮り方は替えない）。
#if XGEAR_WITH_PROBE
	int32 GFxSet = 3;   // 第 3 段を閉じた（2026-12-04）= 既定 3（戦いの芯 + スキルと奥の手 + 場）。2 = 第 2 段まで / 1 = 第 1 段まで / 0 = 前
	FAutoConsoleVariableRef CVarFxSet(TEXT("xgear.CCFxSet"), GFxSet,
		TEXT("CC P1 VFX（docs/78 §5z-9・§5z-10）: 効果の版。0 = 前の VFX のまま（手触りなし）/ 1 = 第 1 段まで（戦いの芯）/ 2 = 第 2 段まで（スキル）/ 3 = 全部（場）= 前の回 ｜ 素材の回: 4 = 戦いの芯の作り直し / 5 = + スキルと奥の手 / 6 = + 場"));
#else
	const int32 GFxSet = 3;   // [配る版で閉じた口] xgear.CCFxSet
#endif
```

**見えの口（XGearCCFx2.cpp:86-92・写し）**
```cpp
	int32 GFxGap = 1;   // 技の VFX の抜けを埋める回（Ric 2026-12-06）
	FAutoConsoleVariableRef CVarFxGap(TEXT("xgear.CCFxGap"), GFxGap, TEXT("CC 技の VFX の抜けを埋める回（…）: 1 = 新しい見え（既定）/ 0 = 一覧の時の見え（前）。…"), ECVF_Default);
	int32 GFxTuneLook = 1;   // 🔴 docs/78 §5z-15・§5z-17（段 2）: 機体とスキルの調整の見え
	FAutoConsoleVariableRef CVarFxTuneLook(TEXT("xgear.CCFxTune"), GFxTuneLook, TEXT("CC docs/78 §5z-15・§5z-17 段 2（…）: 1 = 新しい見え（…）/ 0 = 段 1 までの見え。既定 1（xgear.CCFxGap が 1 の間だけ）"), ECVF_Cheat);
	// 🔴 tune3（docs/78 §5z-20・Ric 2026-12-09）: 防弾ドームの柄 3 種の切り替え・稲妻・当たった所の白い光 / 加速パネルの視認性
	int32 GFxTune3 = 1;
	FAutoConsoleVariableRef CVarFxTune3(TEXT("xgear.CCFxTune3"), GFxTune3, TEXT("CC docs/78 §5z-20（tune3）: 1 = …（既定）/ 0 = tune1 の見え"));
```
（文の中身は … で略しました。正確な字は 86-92 行を見てください。）
- `xgear.CCFxPanelLook` は 93-94 行で、印は在りません。
- **口の印は口ごとにばらばらです**: `CCFxGap` = ECVF_Default・`CCFxTune` = ECVF_Cheat・`CCFxTune3`/`CCFxPanelLook` = 印なし。決まった作法は在りません。
- 読む関数は名前空間の関数として出します。例 = `Gap()`・`TuneLook()`・`Tune3Look()`（XGearCCFx2.cpp:459-462）。宣言は XGearCCFx2.h:55-58 です。
- 確かめ用の口は `#if !UE_BUILD_SHIPPING` で囲んだ前例が在ります（XGearCCFx2.cpp:95-101 = `xgear.CCFxDomeQ` ほか・ECVF_Cheat。出荷の版では 468-473 の固定値を返す）。
- ECVF_Cheat が配る版でどう効くかは **未確認**（エンジンの作り）。

**新しい口 xgear.CCFxRi の型（提案）**
- `XGearCCFx2.cpp` の 86-94 の並びに `int32 GFxRi = 0; FAutoConsoleVariableRef CVarFxRi(TEXT("xgear.CCFxRi"), …)` を置きます。
- `bool RiLook(const UWorld* W) { return GFxRi != 0 && Gap(W); }` を 459-462 の並びに置き、XGearCCFx2.h:55-58 に宣言を足します。

**計器の許可表と、配る版で閉じた口**
- 許可表 = XGearCCProbe.cpp:43-96 の `GAllow`。製品の版（計器つき）で `-XGearExec`・撮る口 17 から置ける名前の全部です。
  - 規則（45-47 行）: 入れる前に宣言と読む側を読む。Cheat の印の付いた見通しの門・規則・配る物の口は入れない。Cheat の口は 8 個だけ。
  - 測る版（製品の版）で X3 の 切/入 を撮るなら、ここに `{ TEXT("xgear.CCFxRi"), 3, … }` を足すかの判断が要ります。開発の版だけで撮るなら要りません。
- 閉じた口の一覧 = tools/net/xgear_pkg_check.py:53-65 の `DIST_CLOSED`（字, 種類, 測る版に在るはずか）。
  - 確かめ方 = exe の中の UTF-16 の字そのものを数えます（374-395）。
  - `#if XGEAR_WITH_PROBE` で囲む口は種類「閉じた口」で 1、`#if !UE_BUILD_SHIPPING` だけの口は「開発の版だけ」で 0 です（61 行の CCKillTest が前例）。
  - 囲まない（配る版にも入れる）口なら、足しません。

---

## G. 見えだけを確認部屋で出す道

**規則を通さずに見えを出している前例**
1. `xgear.CCFxFieldTest`（XGearCCCombatView4.cpp:24-28・120-141）が **いちばん近い型**です。
   - `#if !UE_BUILD_SHIPPING`・ECVF_Cheat
   - 見えの器の側（CombatView）が口を読み、場の効果を 1 つ出して 0 に戻します。注は「規則は動かさない」（25 行）。
   ```cpp
   #if !UE_BUILD_SHIPPING
   	if (GXGearCCFxFieldTest != 0 && FdSites.Num() > 0)
   	{
   		const int32 Tt = GXGearCCFxFieldTest;
   		GXGearCCFxFieldTest = 0;
   		const FVector Pt = FdSites[FMath::Clamp(Tt / 10, 0, FdSites.Num() - 1)] + FVector(0.f, 0.f, 10.f);
   ```
2. `xgear.CCVfxStage 1/2`（XGearCCVfx.cpp:29-30・295-375）= 見本の台。カメラの前 9 m に効果を並べて出し、`vfx_<巡>_a/_b.png` を撮ります。依頼文の `Cast` は 289-293 の「スキルの光の効果」で、350 行はその台から呼んでいる所です。
3. `xgear.CCVfxDo probe:<名前>`（GameMode.cpp:200-205・2266-2275）= 自機の前の床と縦の面に `Probe_<名前>` を出します。`=名前` なら頭を付けずに出します（XGearCCFx2.cpp:517-527）。
   - ただし GameMode の中の撮るリグです（`#if !UE_BUILD_SHIPPING` = 2119-2339 の内）。
4. `xgear.CCHudMock`（XGearCCCfg.cpp:488）は HUD の数を描くだけの物です。

**足場**
- 確認部屋のキー（GameMode.cpp:2877-2963）は門 `ShellActor->IsPracticeLive()`（2883 行）を通ります。
  - `Keys[]` は 15 個（2890-2891）、`bKeyLatch[16]`・`KeyEdges[16]`（GameMode.h:189・304）なので、空きは 1 つだけです。
- 区画 `GS->Fields` は配られる物（Replicated・GameState.h:63・欄 = XGearCCNet.h:72-87）です。手元で書き足すと配りと食い違います。**使わない方がよい**です（見えの器は X2FieldSeen などの手元の控えで描いている）。

**見えのコードは GameMode を読まない決まり（docs/86 N-2）**
- docs/86_CC_Network_Design.md:273。機械の確かめ = tools/net/xgear_net_audit.py:86-91（`SERVER_ONLY` の外のファイルで `AXGearCCGameMode::Get(` などを数える。CombatView は数えられる側）。
- 見えの器が時刻と位置を得る所:
  - `AXGearCCGameState::Get(W)`・`GS->Now()`・`GS->Fields`（CombatView7.cpp:39-41・CombatView.cpp:433）
  - 手元の時刻 `W->GetTimeSeconds()`
  - カメラ = `PC->GetPlayerViewPoint`（CombatView.cpp:581・CombatView6.cpp:209）
  - 機体の一覧 = `FrPawns` など（CombatView.cpp:129-135）
- **X3 の確認部屋の口は、`xgear.CCFxFieldTest` の形で見えの器の側に置き**、手元の列（`GapFxs` か X3 の列）に積むのが N-2 を守る道です。
- 確認部屋に CC の CombatView が居るか: CombatView は `Get()` で無ければ生まれ（CombatView.cpp:44-51）、手元の自機が呼びます（XGearCCPawn.cpp:3281）。確認部屋が CC の機体と GameMode で動くかの細部は **未確認** です。

---

## H. 撮る道

**tools/look/beta/tune1/cap.sh（全 13 行）**
- 引数（3 行）: 名前・台本の番号・人の役・撮る時刻（試合の秒・;）・足す命令
- 中で使う物（9 行）: `run_meas.sh` に `xgear.CCMatch 1, xgear.CCRuleTest $TEST, xgear.CCPreSec 4, xgear.CCRole $ROLE, xgear.CCTestShots $TS`
- 出る所: `C:/xgear_tools/tune1/cap/<名前>/tn_*.png` と `_log.txt`（10-13 行）
- 1 本の長さ = 最後の枚 + 13 + 6 + 3 秒（7 行）

**C:/xgear_tools/tune1/capset.sh** = 場面ごとに番号・役・時刻を決めて cap.sh を呼びます（heal = 台本 40・dome = 41 ほか）。札が `*b` なら `xgear.CCFxTune 0` を足して「前」を撮ります。

**run_meas.sh**（tools/look/cc_final/run_meas.sh）= `xgear_ready.py --field cc --skip-content --skip-build --lookdev --exec-extra` を回し、ログを `C:/xgear_tools/meas/<名前>.log` に写します。

**台本**
- 撮る時刻 = `xgear.CCTestShots`（XGearCCRules.cpp:9）。枚の名前は `tn_<番号>_t<秒>.png`（1973-1981）です。
- 台本 40-52・55-61 の場面の表 = XGearCCRules.cpp:1948-2049。
  - 置き方（1997-2019）・押す時刻（2030-2042）
  - 速い場面は時間を 1/4 にします（1984-1987）。
- docs/99:177 の教え = 「撮るのは台本の中から、試合の秒で」。

**同じ瞬間の A-B（切 / 入）**
- 撮る口 17 = `xgear.CCShotPair 17` + `xgear.CCShotList 名前@cvar=値+…/…`（GameMode.cpp:149-151・1242-1254）。時間を止めて、項目ごとに cvar を置いて撮り、戻します。1 人の時だけ動きます（1462-1466）。
- 前例 = tune3 の `pn_{0,a,b,0b}`（t3_panel_px.py:6 の読み方）。

**同じランで時間を進めながら A-B-A**
- `xgear.CCHudSeq` + `xgear.CCHudSeqVar`（XGearCCHUD.cpp:171-179）。**どの cvar でも切り替えられます**（例 `xgear.CCFxRi` を `0:1:0:1`）。
- `xgear.CCVfxSeq` は `xgear.CCFxP1` だけを切り替えます（XGearCCVfx.cpp:33-36）。
- 重さ:
  - `xgear.CCFxABSec/CmdA/CmdB/Flip`（XGearCCFx2.cpp:107-117）
  - 時間を止めた 12 相の `xgear.CCFxABFrames`（113・586-617）。読む道具 = tools/look/beta/tune3/t3_weigh.py
  - ms を読む = tools/look/beta/dist1/scripts/seq_ms.py（`[CC-HUD-SEQ-MS]` の行を `LAClient` の値ごとにまとめる。X3 に使うなら、値の名前の読み替えが要ります）

**画素の差を数える道具**
- tools/look/beta/tune3/t3_panel_px.py: 同じ瞬間の pn_0 / a / b / 0b。0 と 0b の差を床（陰性対照）にします。
- tools/look/beta/vfx_m1/z_ring.py: 入−切・入−入。
- tools/look/beta/vfx_m1/z_shield.py。
- 見えの組の撮影 = tools/look/beta/vfx_s1/run_s1.py（LOOKS 22-83・SETS 85-）。docs/99:80 の注 =「口を足したら、どの版にも既定を書く所にも足す」。

---

## I. content の工程

**xgear_ready.py の中での呼ばれ方**
- `CC_CONTENT` の列に 22（83 行）→ 30（84 行）の順で入っています。
- 1 本ずつ `UnrealEditor-Cmd -ExecutePythonScript=` で回し、上限は 3600 秒です（836-838）。
- 「正常終了」の字が出力に無ければ、rc 0 でも FAIL です（840・857-864）。
- 終わる時に UE が落ちても、完走していれば続けます（841-850・不具合 23）。

**内容ハッシュ（xgear_cache.py）**
- 30 の入力（89-90 行）: 30 自身・x1_shaders.py・XGearCCVfxBuild.cpp・x2_shaders.py・x2_meshes.py・x2_textures.py
- 22 の入力（88 行）: 22 自身・XGearCCVfxBuild.cpp
- 成果物 = `VFX2/*.uasset`（162 行）
- **新しい py（例 x3_*.py）を作ったら、INPUTS に足します**（足さないと直しても工程が飛ばされる）。

**長さの目安**
- 30 の全部 = 約 28 分（30:569）
- 材の建て直し = 約 7 分、C++ のビルド = 約 1 分（docs/99_VFX_Record.md:167）
- 回し方 = docs/99:70-76（`XG_X2_ONLY=1 bash tools/look/beta/board/run_ready.sh <名前> --skip-pull --content 30 --no-launch --kill`）

**「在る資産を同じ名前で建て直して保存すると落ちる」への今の対処**
- 網: 在れば `ReleaseResources` + `ReleaseResourcesFence.Wait` してから建て直します（VfxBuild.cpp:452-453・873-874・1378。注 p236c「上から作り直すと落ちた」）。形が同じなら建て直しません（441・813 = p236d・p241）。
- 絵: 元の画素が同じなら触りません。違えば、工程の側が消してから作り直します（597 行・22:525-536）。
- 材: `new_mat` が在る物を消してから作ります（30:101-108）。材の表は消さずに欄だけ足します（22:47-48）。
- 系: 前の `NS_X2_*` を先に全部消します（30:582-587）。

**置き場と梱包**
- 置き場: `/Game/XGear/VFX2`（30:19・BuildMesh 1373・BuildSet3 1465）。
- Cook: `pkg_config.py --cook-vfx` が `VFX_DIRS = ["/Game/XGear/VFX", "/Game/XGear/VFX2"]` を `+DirectoriesToAlwaysCook` に書きます（pkg_config.py:29-30・87-103）。
- 梱包のゲート: xgear_pkg_check.py:177-259 の B（CC の C++ の非コメント行の `TEXT("/Game/…")` の字）。
  - 書式つきの字は型として当てます。`TEXT("/Game/XGear/VFX2/%s.%s")`（XGearCCFx2.cpp:151 ほか）と `SM_X2_%s`・`M_X2_%s`（CombatView5.cpp:136・148）が、VFX2 の新しい資産を拾います。
  - **VFX2 に置き、名前の頭を SM_X2_ / M_X2_ / NS_X2_ にすれば、梱包・Cook・先読みが今の作りのまま届きます。** 別の置き場（例 VFX3）なら、pkg_config・xgear_cache の ARTIFACTS・XGearCCPreload.cpp:153-164 の 3 か所を足します。

---

## J. 描かないサーバーで出さない門と乱数

**描かないサーバーで出さない門**
- `XGearCCVfx::On`（XGearCCVfx.cpp:163-166）:
  ```cpp
  bool On(const UWorld* W)
  {
  	return W && XGearCCCfg::FxLook() >= 2 && W->GetNetMode() != NM_DedicatedServer && FApp::CanEverRender();
  }
  ```
- `XGearCCFx2::On/On2`（XGearCCFx2.cpp:278-279）はこれを通します。`Gap()`（459 行）は `On(W,2)` を通します。
- 見えの器そのものが、描かないサーバーでは生まれません（CombatView.cpp:44-46 `if (!W || W->GetNetMode() == NM_DedicatedServer) { return nullptr; }`）。CombatView7.cpp:4 の注も同じ事を言っています。
- 壁の見え = XGearCCWall.cpp:428 `bView`。
- 決まり = docs/96_VFX_Impl_Guidelines.md:25。

**乱数**
- `FRandomStream GapRng = FRandomStream(4711);   // 見えだけの乱数（試合の乱数と別の流れ = docs/96 §1-3）`（CombatView.h:249）
- 決まり = docs/96:26・XGearCCFx2.h:4（Niagara の中の乱数も試合と別）。
- 欠片の形は種 `F.Team` からの式で、乱数を使いません（CombatView6.cpp:1785）。
- 撃破の残骸は機体の名前と時刻からの `FRandomStream`（CombatView.cpp:1435・1474）です。

---

## X3 を足す時に書き足すファイル（順番つき・提案）

1. **tools/vfx/x2_meshes.py**（または新しい x3_meshes.py。新しく作るなら 30 と xgear_cache を一緒に直す）。
   - 板の円盤 = 在る `Disc` を使うか、半径を広げる版を足す
   - 杭 = 六角の柱 + 尖った頭（`crystal_shard(nside=6)` の形を下敷きに）
   - クラゲ = `_icosphere` の上の半分を `facet` で
   - 糸 = 在る `Ribbon`/`RibbonX`
   - それぞれ `build_all()` に足し、`x2_mesh_preview.py` で下見します。
2. **tools/vfx/x2_shaders.py** — `IcePlate`（`HULLFX` 種類 0 のボロノイの書き方で、不揃いな板・凸凹の縁・P で広がる半径）・`IceSpike`・`Jelly`（縁が暗く内が光る・走査線 = `XRAY` の scan の書き方）・糸・欠片の材を `MATS.update` に足します。`--check` を通し、`VER` を上げます。
3. **tools/ue/30_build_cc_vfx2.py** — `make_x2` に使い道の分かれ道（インスタンスの網・必要なら Niagara のリボン）を足します。インスタンスの値を読むなら `x2_input` に PerInstanceCustomData の入力を足し、`_TYPES` と合わせます。
4. **tools/xgear_cache.py**（新しい py を作った時だけ INPUTS に足す）。
5. **XGearCCVfxBuild.cpp `Table3()`** — 欠片・粒の系を `Gp_X3…` の名前で足します（`X1Mesh`/`X1Puff`/`X1Sparks` の型）。弾に付ける系は固定の境界（418-425）を確かめます。
6. **XGearCCFx2.cpp / .h** — 口 `xgear.CCFxRi`（86-94 の並び）・`RiLook()`。`Preload` の `Gp[]`（573-575）に X3 の名前を足します。
7. **XGearCCCombatView.h** — X3 の器（杭は `UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent>` を別に・TakeComp の池を使わない）・状態の列・`X3Ready()`・`TickX3()` の宣言。鍵の番号は在る物と重ねません。
8. **XGearCCCombatView8.cpp（新しく作る・提案）** — `X3Ready`（TuneReady の形）・`TickX3`（板・杭・クラゲを X2Draw / ISM で描き、時間で消える物は D-3 の型）。呼ぶ所 = CombatView.cpp:221（`TickGap` の並び）。
9. **確認部屋の口** — `xgear.CCFxFieldTest` の形（`#if !UE_BUILD_SHIPPING`・ECVF_Cheat・見えの器の側で読む・出したら 0 に戻す）。GameMode と `GS->Fields` には触りません。
10. **撮る** — cap.sh の形か、撮る口 17 の `xgear.CCShotList "x3off@xgear.CCFxRi=0/x3on@xgear.CCFxRi=1"`。時間で切り替えるなら `xgear.CCHudSeq` + `xgear.CCHudSeqVar xgear.CCFxRi`。画素は t3_panel_px.py の形で数えます。
11. **梱包** — VFX2 に置く限り追加はありません。口を `#if XGEAR_WITH_PROBE` で囲むなら `DIST_CLOSED` に、測る版で撮るなら `GAllow` に足すかを決めます。
12. **docs/99_VFX_Record.md**（口の一覧 §4-5・仕組みの地図 §4-1）と run_s1.py の LOOKS（どの版にも既定を書く）。

---

## 未確認の一覧

- `BuildMesh` で建てた `SM_X2_*` の Nanite の既定（何も設定していない）。
- インスタンスの網に、動的な半透明の材を当てた時の見えと並び（CC に前例が無い）。
- LocationBasedRibbon が描かれなかった理由。雛形のリボンを直せば使えるか。
- ECVF_Cheat の口が配る版でどう振る舞うか（エンジンの作り）。
- 確認部屋（PRACTICE）で CC の GameMode と CombatView がどう動くか（規則が動くか・`xgear.CCMatch` の値）。
- 固定の境界 ±1200 cm が、遠くへ飛ぶ弾に付けた系で問題になるか。
- `xgear.CCFxSeq`・`xgear.CCVfxDemo`・`xgear.CCShotAt` は在りません（grep で 0 件）。依頼文の想定と違います。
- `MATUSAGE_INSTANCED_STATIC_MESHES` の Python の enum 名（このリポジトリは `used_with_instanced_static_meshes` の欄で立てている）。
- 撮る口 17 が始まる時刻（`ShotEvery`・`s_1_start` などの最初の名前の付いた枚 = GameMode.cpp:1442-1466 まで読んだ所まで）。
- seq_ms.py を X3 の口の値ごとに使う時の読み替え（今は `LAClient` の値で束ねる）。

関係するファイル（絶対の道）:
- C:\Users\佐藤　陸\prismfall\prismfall\tools\vfx\x2_shaders.py
- C:\Users\佐藤　陸\prismfall\prismfall\tools\vfx\x2_meshes.py
- C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\30_build_cc_vfx2.py
- C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\22_build_cc_vfx.py
- C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCVfxBuild.cpp
- C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCFx2.cpp
- C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCFx2.h
- C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCCombatView.h
- C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCCombatView.cpp
- C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCCombatView4.cpp
- C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCCombatView5.cpp
- C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCCombatView6.cpp
- C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCCombatView7.cpp
- C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCVfx.cpp
- C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCExt.cpp
- C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCPreload.cpp
- C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCProbe.cpp
- C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCGameMode.cpp
- C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCRules.cpp
- C:\Users\佐藤　陸\prismfall\prismfall\tools\xgear_ready.py
- C:\Users\佐藤　陸\prismfall\prismfall\tools\xgear_cache.py
- C:\Users\佐藤　陸\prismfall\prismfall\tools\net\xgear_pkg_check.py
- C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\pkg_config.py
- C:\Users\佐藤　陸\prismfall\prismfall\tools\look\beta\tune1\cap.sh
- C:\xgear_tools\tune1\capset.sh
- C:\Users\佐藤　陸\prismfall\prismfall\docs\99_VFX_Record.md
