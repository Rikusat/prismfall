# 依頼: C-4H 段 4 の資産の受け入れ・組み込みの下ごしらえ（UE を使わない部分）

リポジトリ = `C:\Users\佐藤　陸\prismfall\prismfall`（X-GEAR / CORE CONQUEST・盤面 B = XGear_CCK_HaloB）。
あなたは「資産の役」。私（実装役）は同じ時間に C++ とゲートの行を直し、UE のランを 1 本ずつ前景で回している。
前の版の同じ仕事 = `tools/look/c4h/brief_assets_c4h.md`（指示書）・`tools/look/c4h/assets_report.md`（報告）・`tools/look/c4h/STATE_assets.md`・`tools/look/c4h/apply_kit.py`・コミット `ab5467f`（`git show --stat ab5467f`）。**手順と物差しはそれに倣う**。

## Ric の指示（2026-11-17・原文の要旨）
Ric が置いた資産を受け入れ → 組み込む。**挙動とは別のコミット**（コミットは私がする）。
1. `assets/ai_models/core_conquest/gears/OPERATOR_01.glb`
   - 生成のとき Multi-view の欄がずれた（Front = 真上の画・Back = 正面の画）。**前の向きは「目（センサーの頭）のある側」として測って合わせる**。参照画 = `concept/ref/CORE_CONQUEST/operator_ref.png`（Ric が置いた・読んで使う）。
   - 受け入れ（tris・寸法・向き・接地）をして、**キー 4 の役割の切り替えでオペレーターの機体として乗れるところまで**入れる。挙動は今の採用の組のまま。飛行・索敵・誘導は C-4 で入れる（`docs/78` §5e は把握だけ・実装しない）。
   - **発光の橙〜金が、チーム色（青 / 赤）の見分けとぶつからないか（赤に読まれないか）を測って書く**。
2. `assets/ai_models/core_conquest/bridge/` に可動橋の部品（実名 = `CC_TB_TOWER_01`（E4）・`CC_TB_LIFTBEAM_01`（E5）・`CC_TB_COUNTERWEIGHT_01`（E6）・`CC_TB_RIB_01`（E8）・`CC_TB_WINCH_01`（E9）・`CC_TB_SADDLE_01`（E10）・`CC_TB_BUFFER_01`（E11）・`CC_TB_BAR_01`（E13）・`CC_TB_HATCH_COLLAR_01`（E14）= 9 体。現物を `ls` で読んで確かめる）。
   - 受け入れ → **仮の形を置き換える**（置かれていない部品は仮の形のまま）。**動く部品（葉・腕・重り・閂）は今の動きの組に載せる**。
   - **触れる物（◎: E4 塔・E11 車止め・E13 閂）は機体の帯 ±10cm で測る**（`tools/c2n/kit/cc_face_fit.py` = 機体の高さの帯で、見えの面と当たりの面のずれ ±10cm）。**外れたら使わずに棚に置き、数を書く**。
   - **費用は予算の内に収める**。**CFG で組み込み前に戻せること**（戻したとき、登録済みの画素の基準と 1 画素も変わらない作り = 前の類・前の割り当てを 1 バイトも変えずに残し、`xgear.CCKitAsset` の新しいビットで出し分ける = ab5467f の s4_mesa / s4_cpier と同じ形）。
   - **足りない部品は docs/81 の頼む順に書く**（文は案として報告に。docs/81 は私が書く）。
閉じ方（私がやる）: 資産を組み込んだあとで盤面 B の全段を 1 本で確かめる。画素の基準は Ric が部屋で見て合格を出してから 1 回だけ登録する（今は登録しない）。止まる所 = 資産が入った盤面 B と、オペレーターに乗れるところ。

## 先に読む物（要約を書き写さず、現物を読む）
- `docs/81_CC_Order_Sheet.md`: 頭の頼む順の表（35〜52 行あたり = E4〜E14 の行・◎・動きの組）・部品の表（723〜745 行あたり = 寸法・数・三角形の線・◎ の決まり）・文（760〜860 行あたり）・10 行目の「当たりの原則と物差し」・98 行目の機体の行（最長辺 3.2・約 13,000 tris）。
- `docs/78_CORE_CONQUEST_Intake.md` §5b（機体の受け入れの決まり）・§5c.4（可動橋の設計 = D1〜D6）・§5e（オペレーター = 把握だけ）。🔴 docs/78・docs/85 は Ric の物 = 編集しない。
- 前の版: `tools/look/c4h/brief_assets_c4h.md`・`assets_report.md`・`STATE_assets.md`・`apply_kit.py`・`tools/look/c4h/assets/`（測り方の道具）。
- 機体: `tools/cc_gear_intake.py`（測る + 向きをそろえる conform・機首の判定は形からの推定）・`tools/conform_static_front.py`・`tools/ue/02_import_ai_assets.py`（gears/ の一覧から鍵 CC_<ROLE>_01）・`tools/ue/17_build_cc_basin.py`（UE の中でメッシュを測って `Data/cc_gears.gen.txt` = 機首を +X へ向ける回転を書く）・C++ は読むだけ: `tools/ue/cpp_src/XGear/XGearCCPawn.h` の `GearKey`（空 = 役割の名前から決める）・`XGearCCGameMode.cpp` の `GearYawFix` と役割（キー 4 = CHK_ROLE の段）。
- 橋: `tools/cc_kit_intake.py`（受け入れ = 測る + conform・Blender 不使用・群 = gears 以外のフォルダ全部）・`tools/c2n/kit/cc_stage2.py`・`cc_slots.py`（ビットの表）・`cc_face_fit.py`・`cc_slot_check.py`・`export_ue.py`・`c2n_kit.py`・`tools/c2n/designer/design_c2p.py`（可動橋の部品 = BR_<名>_LEAF / LEAFV / BAR / CHUTE と塔・腕・重り・肋・襟が今どの類・どの手続きで出ているか）・`data/cc_halo_b.txt` の `ph |` 行（仮の形の札）・`tools/ue/18_build_cc_kit.py`・`tools/ue/20_import_cc_kit.py`（読むだけ・直す所は列挙）・C++ は読むだけ: `XGearCCExt.cpp`（可動橋の動き = 類のタグ BR_<名>_<部品> で動く物を集める・今は Leaf / Bar / Chute）。
- `docs/84_CC_Handling_and_Aim.md` §8（落とし口の自由落下）: 🔴 **落とし口の縁・床板・桁の当たりを変えない**（今の決まり = 45 / 45 × 3 で通っている。襟 E14 は葉の下面 = 触れない・見えだけ）。
- `docs/13_AIAssetPipeline.md` §4・§7・§16（検品の規律: Transform だけ補正・メッシュを編集しない・NG は名指しして報告・5 MiB 超は追跡しない）。
- メモリの教訓（読むだけ）: `C:\Users\佐藤　陸\.claude\projects\C--Users------prismfall-prismfall\memory\` の `lc1-stage-c-lessons.md`・`c2p1-extension-build-lessons.md`・`lb2-attribution-and-critic-ops.md`・`visible-collision-and-camera.md`・`ue-kit-material-pins-and-frames.md`。

## やる事
1. **受け入れ（10 体）**: 測る（tris・寸法・比・接地・原点・材・画像・スキン / アニメの有無）。発注の寸法・比・数・三角形の線と突き合わせる。conform（回転と原点だけ・BIN 不変）。線を外れる物は名指し（勝手に直さない・減量しない）。
2. **OPERATOR_01 の向き**: Multi-view の欄ずれ（Front = 真上・Back = 正面）を踏まえ、**目（センサーの頭）のある側 = 前**を形から測る（どう測ったか・数を書く）。`operator_ref.png` と照らして合っているかを書く。`cc_gear_intake.py` の機首の推定（細く低い側）と食い違うなら、どちらで決めたかと理由。機体の寸法（最長辺 3.2 m 級・他の 2 機との比）と接地も。形が壊れていたら（欄ずれで形そのものがおかしい）NG として名指しして止まる。
3. **OPERATOR_01 の発光の色**: 材の発光（emissive の係数・発光の画像の明るい画素の色相・彩度・明度の分布）を測り、チーム色（青 / 赤 = C++・材・HUD のどこで何色かを現物で探す）との色相の差を数で書く。「赤に読まれるか」の判断と理由。🔴 UE のトーンマップ・ブルームで見えは変わる = 実機の枚で測るべき框（どこから・何を撮るか）を私に渡す。
4. **キー 4 でオペレーターに乗れるか**: 役割と鍵（CC_OPERATOR_01）の結び付け・今の OPERATOR の役割は何の形で出ているか・02 → 17 の流れで何が要るか（content のどの工程が走るか = `py -3 tools/xgear_cache.py` の宣言表で）。C++ に要る変更があれば列挙。
5. **橋の部品（9 体）**: 今の仮の形がどこで何個どう出ているか（類・手続き・`ph` 行・動きの組）を現物で数え、部品ごとに置き換えの規則を作る（数 = docs/81 の数・向き・倍率の上限は前の物差しの内）。動く部品は今の動きの組（葉 = 組 L・腕 = 組 B・重り = 組 W・閂 = 出入りする）に載せる = どの類のタグに乗れば今の C++ の動きで一緒に動くか。腕と重りが今の C++ で動いていないなら、その事実と要る変更を列挙。
6. **触れる物の物差し（◎ 3 種）**: `cc_face_fit.py` で機体の帯 ±10cm を測る（p5 / p95 の表）。外れた物は使わない（棚 = 置くが使わない）・数を書く。🔴 当たりは今の箱のまま（見えない当たりを作らない・落とし口の当たりを変えない）。
7. **戻せる作り**: 新しい資産は新しいビット（`xgear.CCKitAsset`）で出す。ビットを切れば前の見え（仮の形）がそのまま出ること。新しいビットの値・新しい既定のマスク・「組み込み前に戻す」マスク（= 今の既定 29323511 のはず。現物で確かめる）。
8. **予算**: 三角形の合計・インスタンス数・前後の差。GPU の ms は UE が要るので「未測定」と書き、私が測るべき前後の対（どのビットとどのビット）を列挙する。
9. **足りない部品**: 使えない（物差しで外れた・形が NG）部品と置かれていない部品を、docs/81 の頼む順へ足す文の案。

## 🔴 守る事
- **UE を起動しない**（xgear_ready.py・UnrealEditor を呼ばない）。私が 1 本ずつ前景で回している。
- **本物の書き出しをしない**: 配置ファイル（`data/cc_halo_b.txt`・`--write-layout`）と UE が読む生成物（`data/cc_halo_b.build.json`・`C:\UE\XGear5\Saved\XGearGen\`）を書き換えない。試しの書き出しは試しの名前・試しの dir だけ（前の版の `halo_p` のやり方 = `tools/look/c2p/STATE.md` の [P4]・[P5]）。本物の書き出し・content・撮影は私がやる。そのための**手順（コマンドの列）**を報告に書く。
- conform の出力（`assets/ai_processed/` の下）は書いてよい（前の版も役が書いた）。台帳（`tools/asset_ledger.py --update`）は私が回す。
- **C++（`tools/ue/cpp_src/`）は触らない**（私が編集中）。C++ に要る変更（既定のマスク・タグ・動きの組・ログの行）は列挙して渡す。直してよいのは kit の Python（`tools/c2n/kit/*.py`・`tools/cc_kit_intake.py`・`tools/cc_gear_intake.py`・必要なら `tools/ue/18_build_cc_kit.py`・`20_import_cc_kit.py`・`17_build_cc_basin.py`）。変えた所は全部報告に書く。
- `tools/xgear_gate_table.py`・`data/gate_runs_*.txt`・`tools/look/c4h/STATE.md`・`HANDOFF.md`・`RUNBOOK_Ric.md`・`docs/` は私の物 = 触らない。
- Blender は使わないのが基本。どうしても要るなら短い読み取りだけ・描画しない。
- git の commit・add・clean・checkout をしない。
- 報告の数は測った物だけ（測っていない物は「未測定」）。参照画像の画素を追跡ファイルに入れない。
- 途中経過は `tools/look/c4h/STATE_assets3.md` に 1 行ずつ足す（落ちても続きが分かるように）。

## 返す物（ファイルに書く。最後の返答は場所と要点だけ・日本語）
- `tools/look/c4h/assets_report3.md`: 受け入れの表（10 体）・OPERATOR の向きの測り方と参照画との照合・発光の色の数と判断・キー 4 で乗るまでに要る物・橋の部品の置き換えの規則と数・動きの組・◎ 3 種の物差しの表と合否・戻せる作り（ビットの値・マスク）・予算・名指し（線を外れた物・[F]）・変えたファイルと行・C++ に要る変更・私が回す手順（書き出し → 台帳 → content → ビルド → 撮る框 → 測る対）・docs/81 へ足す文の案・未測定の一覧。
- 試しの書き出しのログと前後の比べ（`tools/look/c4h/assets3/` でよい）。
