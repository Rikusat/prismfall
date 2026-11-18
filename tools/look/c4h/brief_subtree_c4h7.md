# 依頼: C-4H 段 7 サブ拠点の結晶の樹（中州）の設計・手続き生成・kit への組み込みの下ごしらえ（UE を使わない部分）

リポジトリ = `C:\Users\佐藤　陸\prismfall\prismfall`（X-GEAR / CORE CONQUEST・盤面 B = XGear_CCK_HaloB・配置 `data/cc_halo_b.txt`）。
あなたは「設計の役」。私（実装役）は同じ時間に C++（段の切り替え・レリックを外す・状態の色の試しの口）と UE のランを 1 本ずつ前景で回している。
前の版の同じ形の仕事 = 資産の役（`tools/look/c4h/brief_assets_c4h6.md`・`assets_report6.md`・`apply_kit6.py`・`assets6/`・今の木の `tools/c2n/kit/cc_stage6.py`）。**手順（影の写し・試しの書き出し・陽性 / 陰性対照・当てる台本・報告）はそれに倣う**。

## Ric の指示（2026-11-18・原文 = `docs/78` §5c.5 + 依頼の文 + 追記）
- §5c.1 の「宙に浮くレリック」を撤回。**サブ拠点の芯 = 台座の上に、放射状に生える結晶**。参照 = `concept/ref/CORE_CONQUEST/sub_crystal_ref.JPG`（赤丸）/ `sub_crystal_ref.mp4`。**参照の奥の結晶の物を完全に再現する（放射の本数・角度・長さの分布・中心の柱・根元の群れ）**。動画の框 16 枚 = `C:\Users\佐藤　陸\AppData\Local\Temp\claude\dc90ace8c32ba409\cebf44ba-f6a7-4338-8ab7-488360037569\scratchpad\c4h7\ref_frames\ref_*.png`（1280 × 720・10 秒・ほぼ同じ向きから近づく = 実質 1 つの視点）・並べた枚 = 同じ dir の `..\ref_sheet.jpg`。🔴 参照の画素を追跡ファイルに入れない。
- 質感は今のコアの結晶（L-B で合格した v2 の材・鋭角・濃淡）を流用。形は手続き生成（`tools/c2n/kit/crystal_gen.py`・`crystal_gen2.py` = 結晶 v2 = 面の式の表）。
- 🔴 **結晶の下の部分で中州の床を圧迫しない**（放射は上へ広がり、根元は台座の上に収める）。
- 台座は資産。今の E2（レリックの台）は物差しの外で棚。**結晶の台座として合う形で docs/81 の発注を書き直す文の案**を書く（Ric が生成する）。届くまでは仮の形（今の八角の台座 = 当たり）でよい。
- 両方の中州で同じ物（鏡映）。光の公平（影の差）を測る（測るのは私）。結晶が増える分の費用（測るのは私・あなたは枚数とインスタンス）。
- **追記（大きさ）**: フィールドの映えを重視 = 樹は大きく作ってよい。全体図（上から見た框・外環からの遠景）で華やかに見えるくらい。守ること = 根元は台座の上・床を圧迫しない（放射は上へ）・**メイン拠点（コア）と取り違えない（形の違いか、大きさの順で読める）**・光の公平と費用は予算の内。**大きさを 2〜3 段で切り替えられるように（CFG）**、全体図と中州の近景の框を段ごとに並べる（撮るのは私）。**既定は CC の推し**（あなたが推しを書く・理由つき）。Ric が部屋で選ぶ。

## 先に読む物（要約を書き写さず現物を読む）
- `docs/78` §5c.1・§5c.5（Ric の物 = 編集しない）・`docs/82`（L-B の結晶 v2 = §5.2・§5.3）・`docs/83`（増築 = 中州の設計）・`docs/81` の E2 の行と文（§0a・§0e・809 行あたり）。
- 設計: `tools/c2n/designer/design_c2p.py`（中州 = `add_isle` 周り 350〜420 行・P の `isl_*`・`ped_r`・`ped_h`・`relic_*`・`halo_R`・`halo_tube`・`B.relics`・`B.placeholders`・`B.isles`・中州の周回 `make_extra_loops` の isle）。
- 結晶: `tools/c2n/kit/crystal_gen.py`（`mountain` の「床から 1.2 m より下は足元の円の内」= 帯の決まりの前例）・`crystal_gen2.py`（`cluster2`・`core_crystal`・`polyhedron`・`emit`・面の表 = 1 結晶 1 行・`[CRYS2-TAB]` の検査・`BAND_KEEP_M`）。
- kit: `tools/c2n/kit/export_ue.py`（結晶 v2 の類 = CRYSTAL2・CORE2・SUB2 と面の表 PNG の書き出し・`crystal2` の記録）・`tools/ue/18_build_cc_kit.py`（GEM の材 = `GEM_HLSL`・面の表の読み・類ごとの材・タグ `CCK_CRYS2`）。
- C++ は**読むだけ**: `XGearCCGameMode.cpp` の `ShowKitActor`（`CCK_CRYS2` の規則・`CrystalLookEff`）・`XGearCCExt.cpp` の `FRelic`（`xgear.CCRelic`）。
- メモリの教訓（読むだけ）: `C:\Users\佐藤　陸\.claude\projects\C--Users------prismfall-prismfall\memory\` の `lb1-stop-rules-and-content-oom.md`・`lb2-attribution-and-critic-ops.md`・`lc1-stage-c-lessons.md`・`c2p1-extension-build-lessons.md`・`ue-kit-material-pins-and-frames.md`・`visible-collision-and-camera.md`。

## やる事
1. **参照を数で測る（生成する前に）**: 框 16 枚（とくに ref_001〜049 = 根元と台座が写る）から、長い棘の本数（見える数 → 全周の推定の式も書く）・外側の包絡の角（鉛直からの °）・棘の長さ ÷ 中心の柱の高さの分布（短・中・長）・棘が出る高さ ÷ 柱の高さ・中心の柱の環（襟）の高さ ÷ 柱の高さ・根元の群れの高さと幅 ÷ 柱の高さ・台座の幅 ÷ 樹の差し渡し。測り方（画素の線・どの框）を書く。🔴 実質 1 視点 = 奥行きの向きの本数は推定（書き分ける）。
2. **形の生成器**: `crystal_gen2` の作り（凸の多面体・面の表・濃淡・型）で「樹」を作る関数（例 `sub_tree(rec, tier)`）= 中心の柱 + 放射の棘（上へ扇に開く）+ 根元の群れ。🔴 1 の数に合わせる。大きさの段 2〜3（例 T1 / T2 / T3）= 同じ形の倍率か、段ごとに本数も変えるか（理由）。🔴 鏡映（SW と NW = y の鏡）で同じ物。
3. 🔴 **帯の決まり（当たりを足さない）**: 結晶は当たり無し（見えだけ）。台座（今の八角 r 3.0・高さ 1.2 = 当たり）は変えない。**床から CLEAR_M より下の結晶の頂点は全部 r ≤ ped_r の内**（書き出しの assert = 外れたら建てない）。CLEAR_M は追いカメラから決める: 一番大きい OPERATOR（アーム 4.80 m・ピッチ −8°・照準で上を向いたとき）のカメラの高さ + 余裕（式と数を書く・C++ = `tools/ue/cpp_src/XGear/XGearCCPawn.cpp` の `ApplyCameraCfg` を読む）。機体の目の高さの帯（床 +0.15〜+1.41 m）で台座の外に結晶が出ないこと。🔴 台座の上〜目の高さの柱は見えるが射線を止めない（当たり無し）= C-3 への名指しとして書く。
4. **コアと取り違えない**: 測る前に決まり（例: どの段も樹の頂の高さと、全体図の框での影の面積がコアより下の割合 X 以下）を書き、段ごとに設計の数で照らす（コア = `core_h`・頂 z ≈ 32・輪 r 31〜39）。「華やか」の段がこの順を破るなら名指し（形の違いだけで読めると言えるなら、その根拠）。
5. **状態の色の置き場**: 今の `ISL_<名>_MARK`（レリックのまわりの光の環 = トーラス r 4.5・管 0.35・z 6）を、樹の中心の柱の**襟（参照の環）**として段ごとの高さ・半径へ移す案（参照の環と一致させる）。`ISL_<名>_ZONE`（床の輪 r 18）はそのまま。色を付けるのは私（C++ の試しの口）。
6. **レリックを外す**: 設計の `B.relics`・PH_RELIC・placeholders の行の扱い（私は C++ で `xgear.CCRelic` の既定を 0 にして資産とコードは残す = docs/70 の決まり）。設計の側で外すと配置ファイルが変わる = どちらが良いか（前の見え 29323511 の画素の基準を 1 画素も変えない作り）を書く。
7. **kit への組み込み**: 類の名前 = `SUBTREE_<中州>_T<段>`（例 SUBTREE_SW_T2）・18 が焼くタグ = `CCK_SUBTREE_<段>`（私の C++ が `xgear.CCSubTree <段>` のときだけ出す・0 = 切る）。🔴 今の名前（SUB・SUB2・CRYS2SRC・CRYSTAL2・CORE2）とぶつからないこと。結晶 v2 の材（面の表）に載せる = 面の表の行の数（結晶 × 段 × 中州 2）が表の容量の内か・`[CRYS2-TAB]` の検査が通るか。🔴 `xgear.CCKitAsset` のビットは空きが無い = 使わない。前の生成物・類・インスタンス（2132）が sha 一致で残る作り（前の版の try0 / try1 の作法 = 陽性対照・前後・陰性対照）。
8. **予算**: 段ごとの三角形・結晶の本数・面の表の行（GPU の ms は未測定 = 測るのは私 = 樹を切る対 各段の対）。
9. **台座の発注の文**（docs/81 の E2 を「結晶の台座」へ書き直す案・英文の作法は docs/81 §0 と同じ・寸法 = 樹の根元の群れが収まる上面・八角 r 3 の当たりとの物差し ±10 cm の取り合い）。
10. **見せる枚の框の案**（撮るのは私）: 段ごとに ① 上から見た全体図 ② 外環からの遠景（両方の中州）③ 中州の近景（機体の目の高さ・台座の脇に機体を止めた框 = カメラが結晶に入らないか）④ 参照と同じ向きの框（参照の框と並べる = 1 の数を同じ物差しで出す）。盤面の座標・向き・俯角・画角で書く。

## 🔴 守る事
- **UE を起動しない**。**本物の書き出しをしない**（`data/cc_halo_b.txt`・`data/cc_halo_b.build.json`・`C:\UE\XGear5\Saved\XGearGen\` を書き換えない）。試しは試しの名前・試しの dir だけ（影の写し）。🔴 **試しの書き出し（CPU が重い）を回すときは STATE に時刻を書く**（私の時間に敏感なラン = 性能の対・全段・見えの撮影と重ねないため）。
- C++（`tools/ue/cpp_src/`）は触らない。直してよいのは kit / 設計の Python（`tools/c2n/designer/design_c2p.py`・`tools/c2n/kit/*.py`・`tools/ue/18_build_cc_kit.py`）だけ・**本物の木へは当てず** `tools/look/c4h/apply_subtree7.py`（`--check` / `--revert` / 前の形が 1 か所だけ在る事を確かめてから書く）に入れる。
- `tools/xgear_gate_table.py`・`data/gate_runs_*.txt`・`tools/look/c4h/STATE.md`・`HANDOFF.md`・`RUNBOOK_Ric.md`・`docs/` は私の物 = 触らない（docs への文は案として報告に）。docs/78・79・85 は Ric の物。
- Blender は使わないのが基本（Python の自前の描きで枚を作る = 前の版の views の道具）。git の commit・add・clean・checkout をしない。
- 報告の数は測った物だけ（測っていない物は「未測定」）。「確かめた」と「推し量った」を分ける。報告は日本語。
- 途中経過は `tools/look/c4h/STATE_subtree7.md` に 1 行ずつ足す。

## 返す物
- `tools/look/c4h/subtree_report7.md`: 参照の数（測り方）・形の規則と段ごとの数（高さ・差し渡し・棘の本数・三角形・面の表の行）・推しの段と理由・帯の決まりと CLEAR_M の式・コアとの順の決まりと照らし・襟（状態の色の置き場）・レリックの扱いの推し・kit の作り（類・タグ・材）・陽性 / 陰性対照・予算・台座の発注の文の案・框の案・C++ に要る事（私が書く）・私が回す手順・未測定の一覧。
- `tools/look/c4h/apply_subtree7.py` と `tools/look/c4h/subtree7/`（測った数・描いた枚〔scratch〕・試しのログ・道具）。
最後の返答は場所と要点だけを日本語で短く。
