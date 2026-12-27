# ゲートの一覧（Ric 2026-11-24 指示 8 = 対象はハローベイスンの CORE CONQUEST だけ）

- 🔴 **回す** = ハローベイスン（`/Game/XGear/Maps/XGear_CCK_HaloB`）の CC の物だけ。**止めた** = PRISMFALL とほかのフィールドだけの物（道具は消さない。回すなら `XGEAR_GATE_RETIRED_OK=1`）。
- 1 段 = 1 ジョブ・前景で待つ（CLAUDE.md §8・メモリ圧）。時間 = 2026-11-24 夜の実測（ビルド b_front6 / 前 = 同じ日の b296 の束）。
- 起こし方: `bash tools/look/beta/board/gate_p3a.sh <段> <札>`（flow・forma・det・ship・seen・seen_pos）/ `bash /c/xgear_tools/gate_job.sh <種類> 1 <名前>`（cck）/ 網の道具は UE なし。

## 回す（ハローベイスンの CC）

| ゲート | 何を確かめるか | 1 回の時間 |
|---|---|---|
| **flow**（導線） | CC の入口を実キーで 1 巡（タイトル → 設定 → タイトル → 試合の用意 → ロール選択 → 試合 → リザルト → ハローベイスンを読み直してタイトル = 19 段）+ ロールの重なり 0・リザルトの点の推移・bot の強さの選び・PRISMFALL のタイトル / モード選択 / XGear_F2 を通らない・入口の間は世界を描かない・タイトルの重さ・設定の値が変わる・**字の最小 5 画面（1080p 換算 ≥ 22 px）**・**ガラスの板が背景をぼかす（相関 ≥ 0.60・2 枚）**・台本の枚 10 = **43 行**（2026-11-24 に確認部屋の寄り道 7 段〔タイトルで 4 → 部屋 → Esc → CC のタイトル〕・部屋の世界が描かれている〔明るさ ≥ 20〕・PRISMFALL の画面の行をシェルのどの状態からでもへ広げた）。`xgear_flow_check.py`（陰性対照 `--neg`・`--neg-bot`） | 4.3 分（256 秒） |
| **forma**（形 A） | サーバー + クライアント・往復 100 ms・150 秒。2 本が繋がる + 🔴 **サーバーで試合が始まり規則が動いた**（`xgear_forma_check.py` 3 行・2026-11-24 に足した = 監査 破-1。陰性対照 = 直す前の再現ラン gate_forma_repro_front5 が 0 / 3） | 3.0 分（174〜183 秒） |
| **det**（同じ種） | 専用サーバーの bot だけの 1 試合。既定（xgear.CC5t 15）を基準 z_det_d と・切り替え 0 を基準 z_det_c と比べて、10 秒ごとの行と結果が 50 / 50 行 文字まで同じ。🔴 C-355: content を回したビルドの後は 2 本 | 3.2 分（193 秒）× 2 |
| **ship**（出荷の構成） | Shipping のコンパイル（開発の版だけの物 = 確認部屋の札などが外れても通る） | 1.4 分（81 秒） |
| **cck**（盤面 B = ハローベイスン） | 起動・PRISMFALL のクラス / タグ 0・自転 0・入力なしで向きが変わらない・到達時間（経路の全部 × 両陣営）・坂の周回 2 回・編成・コアの内部・落とし口 45 試し・降下・**性能（最低 fps ≥ 60 = 指示の「最低 fps」）** | 約 22 分 |
| **網の線**（`tools/net/xgear_net_audit.py`） | 口・複製の変数・予算の 21 行（`--selftest` = 陰性対照 11 種） | 数秒（UE なし） |

🔴 2026-11-25（docs/78 §5z の反映・b_glass10）: 導線 43 / 43・形 A 3 / 3・同じ種 50 / 50 × 2・出荷 ✅（58 秒）・盤面 B（cck glass10）・網の線 ✅。はみ出しの監査の画面の段 = 撮る口 9（`run_glass.sh <札> <役> "<追加>" 9 <秒>`）+ 導線（`run_flow_shot.sh`）→ `xgear_ui_bleed.py --screen <dir>`（陰性対照 = `--expect-bad U88:near,U81:far,TXT:near,CNT:near` と `xgear.CCHudAuditBad 7` + `xgear.CCHudSiteFit 0`）。出荷の版の証人 = `tools/look/beta/pkg/run_ship_witness.sh pkg / wit / dev`。

🔴 UI の部品・材・HUD の描く所に触ったとき（Ric 2026-11-25・docs/94 §2.8 の追記 2 の決まり 4）: **はみ出しと要らない光の監査** = `py -3 -X utf8 tools/ui/xgear_ui_bleed.py --parts`（部品の段・UE なし・数秒・`--selftest` = 陰性対照 3 種）+ `--screen <枚の置き場>`（画面の段 = `bash tools/look/beta/ui/run_glass.sh <札> 0 "xgear.CCShotEvent 0, xgear.CCMatchSec 60, xgear.CCEndgameSec 35, xgear.CCShotEvery 20" 7 110` の枚・約 2 分 + 読み 1 分。陰性対照 = 追加に `xgear.CCHudAuditBad 1`・読みに `--expect-bad U88`）。2026-11-25 = 見え 6 の 11 群とも居座る はみ出し 0 画素・陰性対照は U88 だけ落ちた。

🔴 2026-11-26（β 夜・docs/80 §13.21）: 試合の中で夕暮れ → 夜（`xgear.CCNight 1` = 既定・夜の係数 = サーバーの試合の時計 × 300 ÷ 終盤の始まり）。短い試合のリグは終盤が早い = 試合の中で夜になる。ゲートごとの扱い:
- **導線・形 A・同じ種** = 既定のまま（夜は試合の時計のまま）= 配る物をそのまま試す。導線の枚の線（明るさ ≥ 20・相関 ≥ 0.60）は夜でも通った（43 / 43）。形 A = クライアントのログに `[CC-NIGHT] … 時計 サーバーの試合の時計`・サーバーのログに夜の行 0（専用サーバーは回さない）。
- **盤面 B** = 既定のまま 1 回 + **夜に固定して 1 回**（`XGEAR_CC_EXEC_EXTRA="xgear.CCNightT 300" py -3 tools/xgear_cc_runs.py --kit --n 1 --start 1 --out C:/xgear_tools/board/gate_runs_cck_<札>.txt`）= 最低 fps の線 ≥ 75 を夜でも見る。
- **はみ出しの監査・前後の画素の差** = 追加の命令に `xgear.CCNightT 0`（夕暮れに固定）= 前と同じ見えで比べる。夜の HUD を見るとき = `xgear.CCNightT 300`。框のリグ（cap.sh・試合の外）は夜の係数 0（A の命令に `xgear.CCNight 1|xgear.CCNightT -1` を足した）。
- 同じ種の基準 = `z_det_e`（既定）・`z_det_f`（`xgear.CC5t 0`）へ（2026-11-26 = ハローの梁の当たりの箱が既定で有効になった。前の `z_det_d`・`z_det_c` は控え = `xgear.CCKitAsset 1136619767` で回せば今も一致する）。
- 夜の読みやすさ = `py -3 -X utf8 tools/look/beta/board/run_night_read.py <dir>` + `bash tools/look/beta/board/n_cap.sh nline <名前>` → `night_read.py <dir> --lines C:/xgear_tools/board/<名前>`（陰性対照 = わざと暗い版が「床と構造の形」で落ちる）。夜の値・空の材・発光に触ったときに回す。
- 飛行の着地（梁の当たり）に触ったとき = `SHOTS=2 bash tools/look/cc_final/run_meas.sh <名前> 78 "xgear.CCMatch 1, xgear.CCRuleTest 22, xgear.CCPreSec 4"` → `[CC-SKILL] 台本 22` の走査 2 行と枝 2 行が ✅。

🔴 2026-11-27（β 橋と撮影・docs/80 §13.21 の判定）: 鉛筆型の結晶 12 本を消した = 同じ種の基準を `z_det_g`（既定）・`z_det_h`（`xgear.CC5t 0`）へ（前の `z_det_e`・`z_det_f` は控え）。🔴 det の札は使い回さない（`b_det_<札>` が在ると `gate_p3a.sh det` は止まる = 在る結果を読んで ✅ にしない）。
- 可動橋の見えに触ったとき: 部品の洗い出し = `bash tools/look/beta/board/p_cap.sh pcen <名前>` → `py -3 -X utf8 tools/look/beta/board/p_census.py C:/xgear_tools/board/<名前>`（既定の 3 姿で縞の材の部品 0・陰性対照 3 つは縞の部品を数える）。
- 橋が倒れる 20 秒の fps = `bash tools/look/beta/board/p_fall.sh <札>` → `py -3 -X utf8 tools/look/beta/board/p_fall_read.py C:/xgear_tools/ui/fall_<札>`（本試合・csvprofile・倒れる前 / 間 / 後の 20 秒）。
- 前と後の框（同じランの中）= `p_cap.sh pba <名前>`（`xgear.CCBridgeLook 15` ↔ `31`）・まとめの見え = `p_cap.sh pmerge <名前>`（`xgear.CCBridgeMerge 0` ↔ `1`）。

🔴 2026-11-27（β 朝の 1 組・docs/80 §13.22・docs/83 §13.17）: 口 `xgear.CCMorning`（既定 0）。ゲートは既定のまま回す（朝は入れない）。空・光・霧・雲・夜の値に触ったとき:
- 既定の見え（前 ↔ 後）= `bash tools/look/beta/board/m_cap.sh mdef <名前>`（ビルドの前と後に 1 本ずつ・18 框 × 夕暮れと夜に固定）→ `py -3 -X utf8 tools/look/beta/board/m_px.py rig <前>:A <後>:A <前>:B1 <後>:B1 <前>:A <前>:A2`。
- 朝の入り切り = `m_cap.sh mtog <名前>`（朝を切った後の夕暮れと夜）・`m_cap.sh mboot <名前>`（起動から朝 → 切・朝どうしの揺れの床・見えの全状態の書き出し 3 つ）。
- 朝の値が撮影の台本の光と同じか = `bash tools/film/film_job.sh mr_ref --no-encode --no-out`・`mr_new`・`mr_ref2`・`mr_dusk` → `m_px.py film mr_ref mr_new mr_ref mr_ref2`。
- 🔴 朝の口が持つのは夕暮れと違う 23 欄だけ = 夕暮れの定数（L-A・L-B）を直すと朝も動く。ずれの検出 = `m_cap.sh mboot <名前>` の `cclook_rig_morning.txt` を `data/look/cc_look_morning.txt` と比べる（口とカメラの行を除いて差 0 行）。動かすと決めたら控えを置き換える。
- 框のリグの「A に戻す」に `xgear.CCMorning 0` を足す（`m_cap.sh` の AX）。朝の間は空の雲が流れる = 朝どうしの枚は 2.7 秒で最大 6.8% 違う（夕暮れは雲を隠している）。

網に触る変更のたび（docs/86 §10）: 監査役 → 上のゲート。判定 ④ に触ったとき: **seen**（既定で印のビットが持ち主へ届かない）/ **seen_pos**（サーバーに xgear.CCSeenBits 1 = 陽性対照で届く）= 各 1.7 分（102 秒）。

🔴 2026-12-08（機体とスキルの調整・段 1・docs/78 §5z-15・§5z-16・`xgear.CCTune`）: 同じ種のゲートを 2 つに分けた（上の表の det の行の「z_det_d・z_det_c・50 行」は古い = 今は下）。
- **det** = 前の仕様に戻した時の 3 本（約 7 分）: `xgear.CCTune 0` ↔ `z_det_g`（56 行）/ `xgear.CCTune 0, xgear.CC5t 0` ↔ `z_det_h`（50 行）/ 種 2 の `xgear.CCTune 0` ↔ `z_det_i`（54 行）。= 調整を切れば前と文字まで同じ。
- **detn** = 既定（`xgear.CCTune 127`）の 2 本（約 5 分）: 種 1 ↔ `z_det_j` / 種 2 ↔ `z_det_k`（`bash tools/look/beta/board/gate_p3a.sh detn <札>`）。決定論の証人 = 段 1 の最後のビルドの 2 本ずつが全行同じ（`tools/look/beta/tune1/STATE.md`）。
- 機体の動きに触った時（この回 = オペレーターの飛行の枝）= 盤面 A も回す（`XGEAR_GATE_RETIRED_OK=1 bash /c/xgear_tools/gate_job.sh cc 1 <名前>`・docs/78 §5y-4）。
- 台本（`SHOTS=2 bash tools/look/cc_final/run_meas.sh <名前> <秒> "xgear.CCMatch 1, xgear.CCRuleTest <番号>, xgear.CCPreSec 4"`）: 28 着地（50 秒）/ 29 結晶の輪の走査（34 秒）/ 30 加速パネル（44 秒）/ 31 衛星攻撃（32 秒）/ 32 ジャマーの分身（52 秒）/ 33 低空飛行（46 秒）→ `C:/xgear_tools/meas/<名前>.log` の `[CC-SKILL] 台本 <番号>` の行が全部 ✅。

🔴 2026-12-13（tune9 段 1・走行の型 = docs/78 §5z-34・`tools/look/beta/tune9/REPORT_tune9.md` §6）: 道具のラン（`-XGearNoSavedSettings` / `-XGearSettingsFile=`）は型 0 = 上のゲートは前のまま型 0 で回る（各ログの証人 = `[CC-MOVEKIND] 走行の型 = 0（自動 = 道具のラン …）`・形 A とチームの撃破はクライアントの「自機の予測を始める … 走行の型 0」も）。
- 型 1（製品の既定）で足した行: 同じ種 = 基準 `zk1_det_p`（`bash tools/look/beta/tune5/scripts/det1.sh <札> 1 "xgear.CCMoveKind 1" zk1_det_p`）/ 盤面 B・盤面 A の fps = `XGEAR_CC_EXEC_EXTRA="xgear.CCMoveKind 1"` を付けて `tools/xgear_cc_runs.py`（盤面 B は `--kit`）。
- 🔴 型 1 では、盤面 A の機体の行 5 つ（舵・役割ごとの最高速・実キー・エイム・ブーストの計器）と盤面 B の落とし口の 2 行が前の走行の設計値で落ちる（B で止まる・地上で計器が減る・壁で滑る）= 型 1 の行は fps と同じ種だけを合否に使う（型 1 の設計値は段 2）。
- 網の形の型 1 の測り = `tools/look/beta/tune9/scripts/t9_net.sh <札> <役> <遅れ> <揺れ> <欠け> <型>`（台本 41・置き直しの表 `C:/xgear_tools/tune9/place41b.txt`）→ `t9_net_sum.py`（型の証人がそろわなければ未測定）。

🔴 2026-12-13〜14（tune9 段 2・docs/78 §5z-36・`tools/look/beta/tune9/REPORT_tune9.md` §7）:
- **型 1 の同じ種の基準を替えた** = `zk2_det_p`（`bash tools/look/beta/tune5/scripts/det1.sh <札> 1 "xgear.CCMoveKind 1" zk2_det_p`）。前の `zk1_det_p` は段 1 の型 1（縁で跳ね返る・進む壁で滑る・bot の舵なし）= 控え。型 0 の 8 本（z3_det_*）は前のまま。
- **型 1 の機体の行（依頼 4・毎ビルド）** = スタンドアロン 6 本（1 本 = 1 ジョブ）: `bash tools/look/beta/tune9/scripts/t9_k1ref.sh <札> <役 0〜4>` × 5 + `bash tools/look/beta/tune9/scripts/t9_shot.sh k1edge_<札> 0 "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune9/scripts/edges_k1.txt" 215 "xgear.CCMoveKind 1, xgear.CCDummies 0" 200` → `py -3 -X utf8 tools/look/beta/tune9/scripts/t9_k1rows.py <札> C:/xgear_tools/tune9/shot_k1edge_<札>`（行 1 = 2.0 秒で各ロールの最高速 ±0.05・行 2 = 保つ幅 ≤ 0.01・行 3 = 跳ね返りで止まる 0・4 m/s 超で跳ね返らない 0・行 4 = 外環の縁 30 場面で落下 0・どの場面も縁に当たる）。陰性対照 = 同じ入力に `--neg`（4 行とも 🔴）。
- **落とし口の行列の型 1** = `bash tools/look/beta/tune9/scripts/t9_hatch.sh <札> "xgear.CCMoveKind 1"`（45 試し・約 11 分）→ 判定の行 + `t9_hatch_tab.py`。型 1 の「着地の後に動けている」= 着地した所から 16 方向に掃いたいちばん開いた向きへ 3.25 秒で 3 m（型 0 = 前の 1.3 秒・真っ直ぐ・1 m）。陰性対照 = `"xgear.CCMoveKind 1, xgear.CCHatchRigEscape 3"`（着地の後に止まる = 判定 🔴・機体の「着地の 3 秒後」の行が 🔴）。
- **着地の後の行**（ゲートの道具 v_cc_fall）: 型 1 の機体は `[CC-FALL] 着地の 3 秒後`（3 m・✅ か 🔴）を出す（型 0 は前の `着地の 1 秒後`）= 道具は両方を数える。🔴 型 1 の 1 秒の行は ⚪ だけで赤にならなかった（段 2 の監査 s2b Lb2 = 空振り）。
- **形 A の台本 42 / 43**（網の監査で「判断できない」を閉じる時）: `T9_JOBS=jobs_s2.txt T9_SCRIPT=42 T9_PLACE=place42e.txt T9_SEC=150 bash tools/look/beta/tune9/scripts/t9_net42.sh <札> 0 100 10 0 1 "xgear.CCRigBridge 1" "xgear.CCRoleScriptFile <絶対パス>/tools/look/beta/tune9/scripts/s42_oblique.txt"`（落とし口の縁・斜めのブースト）/ `T9_SCRIPT=43 T9_PLACE=place43.txt T9_SEC=95 … <札> 4 100 10 0 1 "xgear.CCDecoyLog 1" "xgear.CCNetDropAt 2170, xgear.CCNetDropLen 180"`（巡回する分身・入力の欠け）。🔴 試合の中の可動橋は規則の時刻 = サーバーに `xgear.CCRigBridge 1`（`xgear.CCBridge` は効かない）。🔴 `-ExecCmds` はカンマで割る = カンマを含む値は役の台本の行で置く。
- **他機の見えの押し戻し**（形 A・クライアント）: `[CC-PROXY]` の pen（戻す前）・fix（戻した後）・mov（可動橋で除いた入り）→ `tools/look/beta/tune9/scripts/t9_proxypen.py <ランの dir>`。陰性対照 = 窓だけ `xgear.CCProxyDepen 0`（fix = pen）。

## 止めた（道具は消さない）

| ゲート | 何を確かめていたか | 1 回の時間 | 戻すとき |
|---|---|---|---|
| **cc**（盤面 A = ベイスン A `XGear_CC_BasinA`） | 起動〜性能の 14 行。🔴 うち **舵・最高速・実キー 26 段・エイム 19 段・ブーストの計器 20 行** は機体の行で、ほかのゲートに無い（最高速と旋回はベイスン A の裏道 110 m の直線の座標に縛られている = ハローベイスンへそのまま移せない）。格子・到達はベイスン A の形の行。🔴 最後に通ったのは 2026-11-24 17:05（b296）= 同じ日の入口の作業で機体の凍結とカーソルの条件（`XGearCCFlow::IsMenu()`）を変える前 | 約 8 分 | `XGEAR_GATE_RETIRED_OK=1 bash /c/xgear_tools/gate_job.sh cc 1 <名前>` |
| **cc_short** | 盤面 A の短いラン（起動・クラス・タグ・自転・入力なし・性能） | 約 1 分 | 同上（cc_short） |
| **pf**（PRISMFALL のゲート表） | PRISMFALL（XGear_F2）の 11 行 | 約 1.1 分 | 同上（pf） |
| **mpf** | PRISMFALL の試合の fps | — | 同上（mpf） |
| **flow_old**（前の入口） | PRISMFALL のタイトル → モード選択 → 盤面 B の導線 18 行（`xgear_flow_check.py --old`） | 約 3.5 分 | `XGEAR_GATE_RETIRED_OK=1 bash tools/look/beta/board/gate_p3a.sh flow_old <札>`（xgear.CCFront 0 で回る） |

前から束に入っていない物（そのまま）: **mcc**（ハローベイスンの試合の fps・最後 11-17）・**cck_short**。

## 束に入っていない確かめの道具（全部 = 2026-11-24 にディスクから数えた）

### CC（ハローベイスン）の網・規則・スキル = 触ったときに回す（docs/86 §10・道具は UE なし / ランは形 A か専用サーバー）

| 道具（`tools/net/`） | 何を確かめるか |
|---|---|
| `xgear_rule_check.py` | 規則の台本 1（`xgear.CCRuleTest 1`）の [CC-RULE] を設計の時刻・得点と比べる |
| `xgear_skill_check.py` / `6` / `8` / `10` / `11` / `14` / `16` | スキルの台本 4・6・8・10・11・14・16（サポート・ディフェンダー・オペレーター・飛行・アサルト・ジャマー・倒れる橋）を設計の数と比べる |
| `xgear_role_check.py` / `xgear_roleswap_check.py` | ネット越しの人のロール選択（被らない・bot が譲る）/ ロールの乗り換えで再使用を持ち越す |
| `xgear_hp_check.py` / `xgear_hud_net_check.py` / `xgear_tab_check.py` | HP の届き方（台本 18）/ 配る値が離れたクライアントに届く / Tab の得点表が分身を見分けさせない |
| `xgear_decoy_check.py` / `xgear_ff_check.py` / `xgear_push_check.py` / `xgear_hitdir_check.py` | 影分身が敵から見分けられない / 誤射なし / 押し合いの相手の一覧（台本 19）/ 被弾の向き・途中参加の空きロール |
| `xgear_t3move_check.py` / `xgear_net_t2.py` / `xgear_script_same.py` / `xgear_corr_cause.py` / `xgear_skillv.py` | 動く的（T3）/ 自機の予測（T2）/ 1 倍と早回しで同じ結果 / 戻しの原因の札 / 受ける側の効きと戻し |
| `xgear_seen_check.py`（新）・`xgear_forma_check.py`（新） | 判定 ④ の印のビット（seen / seen_pos）/ 形 A のサーバーで試合が始まった（forma に組み込み） |
| `xgear_bot_batch.py` → `xgear_bot_stats.py`・`xgear_bot_same.py`・`xgear_k3_*`・`xgear_bot_*` | 無人の試合の束（同じ種 = det・役の仕事・総当たり・白熱と側・ジャマーの読み）/ `xgear_live.py` = 模擬試合の文字の実況 |
| `xgear_settings_check.py` / `xgear_sound_check.py` | 設定の保存と読み込み（3 本）/ 仮の音（3 本）。🔴 台本は前の入口（`--field f2` を明示した）= CC の入口の設定の画面は導線のゲートが見る |
| `tools/xgear_match_fps.py --mode cc`（mcc） | ハローベイスンの本試合の最低 fps（30 秒の窓）= 盤面 B の性能の行と別の物差し |
| `tools/xgear_cc_guard.py` | CC で PRISMFALL の規則が走っていない（クラス・タグ・自転）= 盤面 B の表の行が使う |

### PRISMFALL の時代の物（止めた・前から束に入っていない = PRISMFALL を戻すときに使う）

`tools/xgear_gate_runs.py`（pf）・`xgear_gate_table.py`（表）・`xgear_gate_stats.py`・`xgear_bench_check.py`・`xgear_bothunt_check.py`・`xgear_crown_check.py`（中ボス）・`xgear_econ_check.py`（経済シム）・`xgear_evo_gauge_runs.py`・`xgear_gear_axis_check.py`・`xgear_gear_check.py`・`xgear_glow_check.py`（球体禁止の画素）・`xgear_grd_check.py`（Guardian）・`xgear_hunt_check.py`・`xgear_portrait_check.py`・`xgear_relic_runs.py`・`xgear_step_check.py`・`xgear_store_check.py`・`xgear_tree_check.py`（ツリー）・`xgear_v31_check.py`・`xgear_vis_check.py`（見えの三検査）・`luna_reach_check.py`。

### 資産の検品（ゲームのゲートではない = P1 の Blender の道具）

`tools/check_*_glb.py`（機体・結晶・ゲート・王・ハザード・モンスター・骨格・ステージ・塔・ワープ・破砕）・`check_field_flat.py`・`check_stage_assembled.py`・`test_*_gate.py`・`warp_gate.py`。

## 一周の時間

- 前（b296 の束・2026-11-24 16:45〜17:29 + det の 2 本目）: 導線 3.5 + 出荷 1 + 同じ種 × 2 で 7 + 形 A 3 + 盤面 A 8 + 盤面 B 22 + PRISMFALL 1.1 ≈ **約 47 分**。
- **最終（b_front9・2026-11-24 23:54〜11-25 00:32 の実測）**: 導線 4.3（256 秒）+ 形 A 2.9（173 秒）+ 同じ種 3.2（193 秒）+ 出荷 1.0（62 秒）+ 盤面 B 22.1 分 + 網の線 0 ≈ **約 34 分**（content を回した後 = 同じ種を 2 本で約 37 分）。結果 = 全部 ✅（導線 43 / 43・形 A 3 / 3・同じ種 50 / 50 × 2 比べ・出荷 ✅・盤面 B 12 / 12〔最低 89 fps〕・網の線 21 行）。
- 途中（b_front6・2026-11-24 22:26〜23:01 の実測）: 導線 3.6（214 秒）+ 形 A 3.0（183 秒）+ 同じ種 × 2 で 6.6（193 + 203 秒）+ 出荷 1.4（81 秒）+ 盤面 B 約 22 分 + 網の線 0 ≈ **約 37 分**。結果 = 全部 ✅（導線 35 / 35・形 A 3 / 3・同じ種 50 / 50 × 2 比べ × 2 本・出荷 ✅・盤面 B 12 / 12〔最低 90 fps〕・網の線 21 行 + 陰性対照 34 / 34）。

🔴 2026-11-28（β 空の流れ・docs/80 §13.23・docs/83 §13.18）: 試合の空が試合の時計で 朝 → 昼 → 夕焼け → 夜 に流れる（`xgear.CCSkyFlow 1` = 既定）。ゲートごとの扱い:
- **導線・形 A・同じ種** = 既定のまま（流れは試合の時計）。証人 = `[CC-SKY] 流れの時刻 …`（導線のログ・形 A のクライアントのログ。描かないサーバーには出ない）。同じ種の基準は `z_det_g`・`z_det_h` のまま（見えだけ = 動かない）。
- **盤面 B** = 既定のまま 1 回 + **時刻を固定して 4 回**（`bash tools/look/beta/board/sf_fix.sh <0 | 90 | 180 | 300> <札>` = `XGEAR_CC_EXEC_EXTRA="xgear.CCSkyT <秒>"`・1 本ずつ・1 本 約 22 分）= 最低 fps の線 ≥ 75 を 4 つの空で見る。証人 = ログの `[CC-SKY] … 時計 固定`。道具の出力の「未測定 1」は行 10（✅）の説明の中の語を数えた物（測っていない行ではない）。
- **前と同じ見えで比べる物**（はみ出しの監査・前後の画素の差・框のリグ・撮影の台本）= 今までどおり `xgear.CCNightT 0`（昼に固定 = 前の「夕暮れに固定」）・`xgear.CCNightT 300`（前の夜）。`xgear.CCNightT ≥ 0` の間は流れない。試合の外は昼のまま。
- **空の値に触ったとき**: 読み戻し = 台本 `chk_sky_keys` → `sky_dump_cmp.py`（控え `data/look/cc_look_flow_m / d / s / n.txt`・昼と「流れを切った状態 off」は `cc_look_dusk.txt` と 0 行）/ 撮影の再現 = `chk_sky_film` ↔ `4-15_ue_v02_*`（0.000%）/ 滑らかさ = 台本 `sky_real`（実速・早回しは使えない）→ `sky_smooth.py sky_real --step 24`（陰性対照 = `sky_real_neg` + `--expect-bad`）/ 重さ = `s_cap.sh sms <名前>` → `sky_ms.py` / 光の公平 = `s_cap.sh smir <名前>`（北半分 − 南半分の L*・陽性対照 = 朝の 1 組）/ 読みやすさ = `run_night_read.py <dir> --times D,m,s,c,n --sky "m=0;s=180;c=240;n=300"`（状態は 46 まで = 時刻 5 つ・値を振る = `p=0+名前=値:…`）+ `s_cap.sh sline <名前>` → `night_read.py <dir> --lines … --line-map "m=8,a=9,s=10,b=11,c=12,n=13,p=14"`（`--names` の名前に `=` を入れない）。
- 軽い雲の資産（`M_CC_SkyCloud`・`MPC_XGearCCSky`）は普通の content の工程に入っていない = `bash tools/look/beta/board/sky_assets.sh`。

🔴 2026-12-08（機体とスキルの調整の締め + 音の一新・docs/78 §5z-17 + 追記・報告 `tools/look/beta/tune1/REPORT_tune1_final.md` §9-3）:
- 既定 = `xgear.CCTune 255`。同じ種は 3 組: **前の仕様** `xgear.CCTune 0` ↔ `z_det_g`（56 行）/ **段 1 の形** `xgear.CCTune 127` ↔ `z_det_j`（50 行）/ **今の既定** ↔ `z_det_l`（種 1・50 行）・`z_det_m`（種 2・50 行）。回し方 = `bash tools/look/beta/tune1/det_seed.sh <名前> <種> "<足す命令>" <比べる基準>`（名前は使い回さない）。
- 最後のビルド snd_c2: 同じ種 5 本 ✅・導線 43 / 43・形 A 3 / 3・出荷のコンパイル 成功・盤面 B 12 / 12（最小 86.0 fps）・盤面 A 14 / 14（最小 131.0 fps）・網の道具 ✅（陰性対照 34 / 34）。
- 音を触った時に足す確かめ: 取り込み `--content 31` を 2 回（2 回目 = 同じで触らない 15）/ 受け入れ `py -3 -I -X utf8 tools/audio/xgear_voice_check.py` / 響きの録音 `bash /c/xgear_tools/tune1/vo_rec.sh <札>` → `py -3 -I -X utf8 tools/audio/xgear_voice_fxcheck.py <rec.wav> <ue.log>`（乾いた段 −120 dB・山びこと残響が「出ている」）/ 試合の終わりの行 `[CC-SPACE]`（耳元で鳴った音 = 環境だけ）・`[CC-VOICE]`・`[CC-ELEVEN]`・`[CC-SOUND-WORLD] 確定音と撃破の音の位置の門`（門の外なのに相手の位置から = 0・陰性対照 `xgear.CCSfxFoeGateOff 1` で 0 より多い）。
- 釣り合いの束 = `bash tools/look/beta/skill5t/run_k3.sh <名前> "<命令>"`（1 本 ≤ 18 分 = 10 試合・続きから）→ `py -3 -X utf8 tools/look/beta/tune1/t1k_table.py <前> <後>`・コアの中の計器 = `tools/look/beta/tune1/t1c_core.py`。


🔴 2026-12-09（tune2・docs/78 §5z-19・報告 `tools/look/beta/tune2/REPORT_tune2.md` §8）:
- 既定 = `xgear.CCTune 255`・`xgear.CCTuneB 7`（ビット 4 = ジャマーの分身の撃つ量 + 0.15）。同じ種は 4 組: `xgear.CCTune 0` ↔ `z_det_g`（56 行）/ `xgear.CCTune 127` ↔ `z_det_j`（50 行）/ **tune1 の最後の形** `xgear.CCTuneB 3` ↔ `z_det_l`（種 1）・`z_det_m`（種 2）/ **今の既定** ↔ `z_det_n`（種 1・50 行）・`z_det_o`（種 2・56 行）。1 本 = `bash tools/look/beta/tune2/det_seed.sh <名前> <種> "<命令>" <基準>`。
- 最後のビルド t2_e: 同じ種 6 本 ✅・導線 43 / 43・形 A 3 / 3（クライアントの戻し 1 回・出撃の直後 0）・出荷のコンパイル 成功・盤面 B 12 / 12（最小 87.0 fps）・盤面 A 14 / 14（最小 131.0 fps）・網の道具 ✅（陰性対照 34 / 34）。
- 形 A の戻しを数える = `py -3 -X utf8 tools/look/beta/tune2/t2_corr.py <組>=<フォルダ>,… [--rows]`（札と証拠で 9 つに分ける・`--selftest`）。1 本 = `bash C:/xgear_tools/tune2/fa.sh <名前> "<サーバー>" "<クライアント>" [秒]`（ゲートと同じ引数・環境 `LAG`・`LOSS`）。線 = 既定で「出だし 0・頭 10 秒の内 0」。
- HUD の枠の揺れを触った時: `bash C:/xgear_tools/tune2/deny_shot.sh <札> "xgear.CCShotEvery 1000"` → `py -3 -X utf8 tools/look/beta/tune2/t2_deny_px.py C:/xgear_tools/tune2/<札>`（陰性対照の枚 `dn_n` が近い帯で落ちる事・直した枚が 0）。
- 🔴 導線のゲートの台本は、前の枚（`flow_*.png`）を消さない形に直した（始まりの印より新しい枚だけを写す = Ric 2026-12-08「台本が消してよいのは、その回の台本が作った物だけ」）。


🔴 2026-12-09（tune3 + 追記 3 つ・docs/78 §5z-20〜23・報告 `tools/look/beta/tune3/REPORT_tune3.md` §9）:
- 既定 = `xgear.CCTune 255`・`xgear.CCTuneB 15`（ビット 8 = 分身の再使用 12 秒）・`xgear.CC5tP PanelShape` 1（加速パネルの加速 = 踏んだ瞬間が最大・1.2 秒）。同じ種は 6 組: `xgear.CCTune 0` ↔ `z_det_g`（56 行）/ `xgear.CCTune 127` ↔ `z_det_j`（50 行）/ **tune1 の最後の形** `xgear.CCTuneB 3, xgear.CC5tP PanelShape=0` ↔ `z_det_l`（種 1）・`z_det_m`（種 2）/ **tune2 の既定** `xgear.CCTuneB 7, xgear.CC5tP PanelShape=0` ↔ `z_det_n`（種 1・50 行）・`z_det_o`（種 2・56 行）/ **今の既定** ↔ `z_det_p`（種 1・50 行）・`z_det_q`（種 2・51 行）。🔴 tune3 から、前の基準と比べる時は `xgear.CC5tP PanelShape=0` を足す（足さないと加速パネルの形が違う）。
- 最後のビルド t3_1e2（コード = コミット c60f4db3）: 同じ種 8 本 ✅（g・j・l・m・n・o + 新しい基準 p・q を 2 回ずつ）・導線 43 / 43（受け口 4・環境音の資産を読んだ 4・落ちた行 0）・形 A 3 / 3（クライアントの戻し 1 回 = 決着 77.3 cm・サーバーに音の行 0）・出荷のコンパイル 成功（注意 10 行 = 前と同じ）・盤面 B 12 / 12（最小 86.0 fps）・盤面 A 14 / 14（最小 131.0 fps）・網の道具 ✅（陰性対照 34 / 34）・台本 37 = 既定 8 / 8・前の形 6 / 6・陰性対照（`xgear.CCRigPanelNoUndo 1`）で ⑥・⑦・⑧ が落ちる。
- **加速パネル・規則の取り消しに触った時に足す**: `bash tools/look/beta/tune3/gate_r37.sh <札>`（既定 = ✅ 8 行）・`… <札> "xgear.CC5tP PanelShape=0"`（6 行）・`… <札> "xgear.CCRigPanelNoUndo 1"`（落ちる事 = 計器の陰性対照）。形 A の退ける道 = `bash C:/xgear_tools/tune3/fa.sh <名前> "xgear.CCRole 2, xgear.CCJoinNoFree 1, xgear.CC5tP PanelCdSec=10, xgear.CCRigPanelReject 1" "xgear.CCNetAutoSkill 1, xgear.CC5tP PanelCdSec=10"`（サーバーの終わりの行 = 取り消した・速さを戻した）。置いた時刻の前後の戻し = `py -3 -X utf8 tools/look/beta/tune3/t3_pan_corr.py <組>=<フォルダ>,…`。
- **音を触った時に足す**: 取り込み `--content 31 --force`（同じで触らない 30）・`--content 32`（同じで触らない 7 → 次は受領書で飛ぶ）/ 受け入れ `py -3 -I -X utf8 tools/audio/xgear_amb_check.py`・`xgear_voice_check.py` / 環境音の録音 = `bash C:/xgear_tools/tune3/cap.sh <名前> 61 0 "44" "xgear.CCSfxRec 42, xgear.CCSfxAmbLog 2"` → `py -3 -I -X utf8 tools/audio/xgear_amb_reccheck.py amb <録音> <ログ>`・図 `py -3 -X utf8 tools/audio/xgear_amb_map.py` / 撃破の型 = `… cap.sh <名前> 61 0 "32" "xgear.CCSfxRec 28, xgear.CCSfxAmb 0, xgear.CCVoFx 0, xgear.CCVoKillTest 1"` → `py -3 -I -X utf8 tools/audio/xgear_killtpl_check.py <録音> <ログ>`（陰性対照 = `xgear.CCKillTplGapSec 0.6` を足すと 5 / 5 回 落ちる）/ 本物の撃破の道 = bot の試合（`xgear.CCBotPlayer 1`）の終わりの行「撃破の音の型 … 鳴らした」と `[CC-SOUND]` の `kill=`（型 入 = 0 回）。
- 🔴 **HUD・音・見えに新しい部品を足したら、導線のゲートを先に 1 回**（世界を 4 つ渡る = 静的な印の作りが落ちる。環境音の部品が 2 つ目の世界で空の配列を引いて落ちた = CC の 1 世界のランでは見つからなかった）。
- 見えを触った時: 撮る口 `xgear.CCShotPair 11`（ドーム）・`12`（加速パネル）+ `xgear.CCShotEvery <秒>`・場面 `xgear.CCRuleTest 55`〜`60`・重さ `xgear.CCFxABFrames 200` → `tools/look/beta/tune3/t3_weigh.py`・その材だけ建て直す `XG_X2_ONLY=1 XG_X2_MATS=<名前,…>`（content 30）。
- 🔴 `run_ready.sh` の「🔴=」は、この shell の grep が 4 バイトの字に当たらず、いつも 0 と出ていた = バイトで数える形に直した（EVO の登録簿の知らせ = 前から在る 8 行は数えない = 0 でない時は読む）。

🔴 2026-12-10（tune4 + 追記 3 つ・docs/78 §5z-24〜27 予定・報告 `tools/look/beta/tune4/REPORT_tune4.md` §12）:
- 既定 = tune3 と同じ（`xgear.CCTune 255`・`xgear.CCTuneB 15`）+ `xgear.CCVoKillTeam 1`（撃破のアナウンスをチームで共有）・`xgear.CCMatchCue 1`（試合の合図）・`xgear.CCRoleSfx 1`（ロール別と右クリックの音）。同じ種は tune3 の 8 組（`z_det_g`・`j`・`l`・`m`・`n`・`o`・`p`・`q`）のまま = tune4 は試合を変えない。🔴 C-381: UE の型（USTRUCT・UCLASS・UENUM・UFUNCTION）を 1 つ足すと同じ種がずれる = 網の器は平たい UPROPERTY で（docs/59 C-381）。
- 最後のビルド t4_3d（コード ae5819c1）: 入口 16 / 16 + 陰性対照 2・導線 43 / 43・形 A 3 / 3・チームの撃破 15 / 15・同じ種 8 本 ✅・出荷のコンパイル 成功（注意 23 行 = 全部 tune4 より前の行）・盤面 B 12 / 12（最小 87.0 fps）・盤面 A 14 / 14（最小 131.0 fps）・網の道具 ✅（陰性対照 42 / 42）。
- **入口のゲート（tune4 段 2）**: `bash tools/look/beta/board/gate_p3a.sh entry <札>` = 世界を 5 回読む（タイトル → 確認部屋 → タイトル → 設定 → 試合 1 → リザルト → タイトル → 試合 2 → リザルト → タイトル）→ `tools/net/xgear_entry_check.py`（16 行 + 陰性対照 2）。
- **チームの撃破（形 A）**: `bash tools/look/beta/board/gate_p3a.sh teamkill <札>` → `tools/net/xgear_teamkill_check.py`（15 行・前の形 `--old`・知らせの順 `--lag-rig=+` / `-`）。
- **ロール別・右クリックの音を触った時に足す**: 台本 `py -3 -I -X utf8 tools/audio/xgear_role_script.py <台本> --roles <役 0〜4> [--foe]` → 録音 `bash tools/look/beta/tune4/scripts/role_rec.sh <札> <台本> <秒>`（写し = `C:/xgear_tools/tune4/role_rec.sh`）→ `py -3 -I -X utf8 tools/audio/xgear_role_rec.py C:/xgear_tools/tune4/role_<札>`（口 0 → 2 → 1 を同じランの中で・口 2 の区間が録音で完全に 0・口 1 に前の当て先の音 0）/ 形 A = `py -3 -X utf8 tools/net/xgear_role_net_check.py <形 A のラン> --build-after "<ビルドの時刻>" --want misfire|warn`（④ = サーバーの音の側の行 0）。
- 🔴 **世界をまたぐ音の静的な値を触った時に足す**: 同じ地図を `open` で開き直す台本（`tools/look/beta/tune4/scripts/role_Li1.txt`・`role_Lj3.txt`）をログだけの `bash tools/look/beta/tune4/scripts/role_log.sh <札> <台本> <秒> "xgear.CCPreSec 60"` で回し、世界 2 の音の行と証人の行 `世界の始めに前の世界の時刻を消した` を見る（CC の音の確かめは 1 プロセス 1 世界 = 世界の時刻の残りが出ない・入口のゲートは音を見ない）。

🔴 2026-12-10（tune5・docs/78 §5z-28・報告 `tools/look/beta/tune5/REPORT_tune5.md` §7）:
- 既定 = tune4 と同じ + `xgear.CCSfxAmbCoreAlt 1`（コアの中の空気を入るたびに交互）。同じ種は tune4 と同じ 8 組（`z_det_g`・`j`・`l`・`m`・`n`・`o`・`p`・`q`）= 試合を変えていない・UE の型を足していない。🔴 C-381 は Fable の回で（Ric 2026-12-10）。
- 最後のビルド t5_2a（コード 7e3eacd3）: 入口 16 / 16 + 陰性対照 2・導線 43 / 43・形 A 3 / 3（役の道具 ①④⑤ ✅・②③ = 場面が無い）・チームの撃破 15 / 15・同じ種 8 本 ✅（`det_t5w_*`）・出荷のコンパイル 成功（注意 4 行 = 全部 tune5 より前）・盤面 B 12 / 12（最小 87.0 fps）・盤面 A 14 / 14（最小 132.0 fps・停電の後に札 `t5_cc_fin2` で取り直し）・網の道具 ✅（陰性対照 42 / 42）。
- 🔴 **停電でゲートが切れた時**: 切れたランの残り（.out・UE のログ・枚・道具の一時フォルダ）は消さずに名前を変えて脇へ（例 `C:/xgear_tools/_cut_outage_20261210_t5_cc_fin/`）→ 同じゲートを別の札で初めから取り直す（切れたランの数は表に混ぜない）。runlock の印は UE 0 本を tasklist で確かめてから `py -3 tools/xgear_runlock.py --force-unlock`（`--status` を `-X utf8` で回すと tasklist の出力で落ちる = 生存の判定は tasklist で別に）。
- **音の重さを測る**（音を足した回に）: `bash tools/look/beta/tune5/scripts/p_cost.sh <札>`（写し = `C:/xgear_tools/tune5/p_cost.sh`・本試合 bot 8 機・csvprofile + `CsvCategory Audio enable`）→ `py -3 -I -X utf8 tools/look/beta/tune5/cost_read.py C:/xgear_tools/tune5/cost_<札>`。手元の音の全部 = ログの `[CC-SOUND-COST]`（30 秒ごと・世界の合計は試合の終わり）。
- **コアの中の空気・ドームの膜を触った時に足す**: ログだけの 1 台のラン `bash C:/xgear_tools/tune5/role_log.sh <札> C:/xgear_tools/tune5/t5_core.txt 170 "xgear.CCIdleFwd 0"`（交互・敵 / 味方のドーム・陰性対照）・`… t5_world2.txt 100 "xgear.CCIdleFwd 0"`（世界 2 の数え直し）。🔴 置いた自機を止める = `xgear.CCIdleFwd 0`（アイドリング前進が自機を進める）。

🔴 2026-12-10（tune5 の続き = 旧の音の差し替え 1 回目・docs/78 §5z-28・報告 `tools/look/beta/tune5/REPORT_tune5_rep1.md`）:
- 既定 = tune5 と同じ + `xgear.CCSfxRep1 1`（22 場面の波を Ric の 28 本へ・19 = 相手がこちらのコアを制圧している）。同じ種は前と同じ 8 組（UE の型を足していない = 試合を変えていない）。
- 閉じのゲート（最後のビルド t5_r1d = コード a779344d）: 形 A 3 / 3（役の道具 ①④⑤ ✅・②③ = この試合に場面とクライアントの音のログが無い）・入口 16 / 16 + 陰性対照 2（世界 5 つ = 口の行 5・前の世界の時刻を消した証人 4）・導線 43 / 43・チームの撃破 15 / 15・同じ種 8 本（t5x_g〜q）とも基準と文字まで同じ・出荷のコンパイル 成功（注意 10・最初のヘッダの知らせ 6 = 全部 2026-12-04 以前の行 = この回が足した 0）・盤面 B 12 / 12（最小 87.0 fps）・盤面 A 14 / 14（最小 132.0 fps）・網の道具 ✅（陰性対照 42 / 42）。
- **旧の音を差し替えた時に足す**（Ric の手順 = 先に無音 → 録音で無音 → 当てる → 同時に鳴らない → 口で戻す）: 台本 `py -3 -I -X utf8 tools/audio/xgear_rep_script.py <台本> --test`（試しの口 = 当て先を本物の Play の道で × 口 0 → 2 → 1）/ `--real`（本物の場面 = 敵が 5 ロールで撃つ・コアを取る / 取られる・コアの中で橋を倒す × 口 2 → 1）→ 録音 `bash tools/look/beta/tune5/scripts/rep_rec.sh <札> <台本> <秒>`（写し = `C:/xgear_tools/tune5/rep_rec.sh`・`xgear.CCIdleFwd 0` 入り）→ `py -3 -I -X utf8 tools/audio/xgear_rep_rec.py C:/xgear_tools/tune5/rep_<札>`（1 つ目の世界だけを読む）。🔴 似ているかは包絡 + オクターブの帯で見る（波形そのままの相関は標本の細かいずれで落ちる）。
- **網に値を足した時に足す**（N-13）: 形 A の 1 本 `bash tools/look/beta/tune5/scripts/fa.sh <名前> "<サーバー>" "xgear.CCSoundLog 1" <秒>` → クライアントの行・サーバー 0 を `tools/net/xgear_role_net_check.py <dir> --build-after "<DLL の時刻>"` の ④ で。`xgear.CCSoundTest` は入れない（被弾の役が置かれない道）。

🔴 2026-12-10（docs/78 §5z-29 = フリーズの調べ・試合の外の fps の上限・C-381 の直し・報告 `tools/look/beta/tune5/REPORT_tune5_freeze.md`）:
- 🔴 **同じ種の基準が替わった**（C-381 の直し = 試合の計算に UE の通し番号を使わない）: 新しい基準 = `z2_det_g`（種 1・`xgear.CCTune 0`）・`z2_det_j`（種 1・`xgear.CCTune 127`）・`z2_det_l` / `z2_det_m`（種 1 / 2・`xgear.CCTuneB 3, xgear.CC5tP PanelShape=0`）・`z2_det_n` / `z2_det_o`（種 1 / 2・`xgear.CCTuneB 7, xgear.CC5tP PanelShape=0`）・`z2_det_p` / `z2_det_q`（種 1 / 2・既定）。回し方 = `bash tools/look/beta/tune2/det_seed.sh <名前> <種> "<命令>" z2_det_<k>`。前の基準 `z_det_*` は残してある = 前の作りと突き合わせる時は命令に `xgear.CCDetSerial 0` を足す（t5_f3c で `z_det_p` と文字まで同じ）。🔴 これからは USTRUCT・UCLASS などを足しても、既定の同じ種はずれない（ずれたら型の数でなく、本当の変更を疑う）。
- 閉じのゲート（最後のビルド t5_f3c = コード da59482f）: 入口 16 / 16 + 陰性対照 2・導線 44 / 44（新しい行 = 試合の外の fps の上限）・形 A 3 / 3（役の道具 ①④⑤ ✅・クライアントに fps の上限の行 0・分身の名札の違い 0）・チームの撃破 15 / 15・同じ種 = 新しい基準 8 本（z2_det_g・j・l・m・n・o・p・q）がどれも 2 回目と文字まで同じ・出荷のコンパイル 成功（注意 14 行 = 全部 2026-11-24 以前）・盤面 B 12 / 12（最小 85.0 fps・前 87.0）・盤面 A 14 / 14（最小 131.0 fps）・網の道具 ✅（陰性対照 43 / 43）。
- **導線のゲートは 44 行**（足した 1 行 = 試合の外の画面だけ fps の上限: 付けた → 試合へ入った回数 = 試合へ戻した回数・戻した時に効いている `t.MaxFPS` = 付ける前の値。陰性対照 = 「試合 へ 戻した」の行を 1 つ消した写しで ❌）。🔴 「タイトルの間の重さ frame_ms」の行は、上限が付いている間は上限の長さ（60 = 16.67 ms）を写す = 描く重さは game_ms・render_ms・gpu_ms で読む。
- **PC ごと止まった・電源が落ちた時**: 裏の記録 `py -3 -X utf8 tools/diag/xgear_freeze_mon.py`（1 秒 1 行・行ごとに fsync・重さ 0.2〜0.4%・止める = 出力のフォルダに `stop`）を、CC のゲートの間も回しておく → 読む = `py -3 -X utf8 tools/diag/xgear_freeze_read.py <フォルダ> --win "名前=HH:MM:SS-HH:MM:SS"`（docs/59 C-386）。
- **自機の主射撃の音が出口に出ているかを測る**: 台本 `tools/look/beta/tune5/scripts/t5_shot.txt`（5 ロールで順に撃つ）→ `bash tools/look/beta/tune5/scripts/rep_rec.sh <札> <台本> 85` → `py -3 -I -X utf8 tools/audio/xgear_shot_rec.py C:/xgear_tools/tune5/rep_<札>`。製品の導線の本物の試合 = `scripts/rep_flow.sh`（`xgear.CCFlowRig 1` = ロール選択で 5 = ジャマー）。🔴 拠点の区画の中からは撃てない = 台本で自機を外へ置く。 ロール別の音 44 本を 1 回ずつ = `xgear.CCRoleTest 1` → `py -3 -I -X utf8 tools/audio/xgear_roletest_rec.py <ランの dir>`（🔴 既定の 1.5 秒おきは長い音の尾と重なって 7 本が「言えない」になる = 37 / 44 が今の作りの上限。間を広げる口は実験 `patches/r4x.py` = 入れていない）。
- **試合中の HUD の部品を触った時**（Ric 2026-12-10 の追記 2 つ・報告 `tools/look/beta/tune5/REPORT_tune5_hud.md`）: 原本 = `assets/ui/core_conquest/hud_match/`（Ric の物・名前はそのまま）→ `py -3 -X utf8 tools/ui/xgear_ui_prep.py`（群 hud_match = ゲーム用の写し T_CC_HX_・HM_・HB_ と生成ヘッダの数）→ content 25。撮る = `bash tools/look/beta/tune5/scripts/hud_shot.sh <札> <台本> <秒> "xgear.CCFxSet 0"`（台本 = `scripts/t5_hud.txt`〔照準と敵の印〕・`t5_hud2.txt`〔自分のパネル・キルログ・丸〕= 生成器 `gen_hud_script.py`・`gen_hud2_script.py`・枚 = `xgear.CCVfxDo png:<名前>`）→ 数える = `py -3 -X utf8 tools/ui/xgear_hud_match_check.py <dir>`（照準の中心 10 / 10・A-B-A・照準のはみ出し）・`tools/ui/xgear_hud2_check.py <dir>`（自分のパネル・キルログ・A-B-A・丸・押し込み）。敵の印のはみ出し = `tools/ui/xgear_hud_mark_bleed.py`（印の箱を記録する口が要る = 実験の差し込み `patches/h2x.py`・測ったら戻す）。🔴 測りの罠: 中心の 6 画素より下は自機の船体が入る・背景は `xgear.CCFxSet 0` で止める・役を替える 1 発の後は 3 秒待つ・枚の後は 0.45 秒空けてから口を替える・形 A の証拠 = クライアントのログの [CC-HUD] の行（部品の数 > 0）。
- ゲート（最後のビルド t5_h3b = コード 4c760c25）: 形 A 3 / 3（クライアントのログ = 部品の印と棒・自分のパネルの印・キルログの印 > 0・サーバーの行 0）・入口 16 / 16・導線 44 / 44・チームの撃破 15 / 15・同じ種 p = z2_det_p と文字まで同じ・出荷のコンパイル 成功・盤面 B 12 / 12（最小 87.0 fps・HUD の前 85.0）・盤面 A 14 / 14（最小 131.0 fps）・網の道具 ✅。

🔴 2026-12-10（docs/100 §7.1 = チームの色・t5_c3b）: いつものゲートに足す確かめ = (1) どのゲートのログにも `[CC-RULE] チームの色: 青 = チーム A（道具のラン = 引かない…）` が在る事（道具のランは色を引かない。t5_c3b で見た = 同じ種・形 A のサーバー・入口・導線・チーム撃破のサーバー / 盤面 B・A はログを残していない = 未確認）(2) 色の網の確かめ = サーバーに `xgear.CCTeamColor 2` を入れた形 A のラン → `py -3 -X utf8 tools/net/xgear_color_net_check.py <dir>`（既定のランは ① ③ で落ちる = 陰性対照）(3) 色が試合の中身を変えない = 同じ種に `xgear.CCTeamColor 2` を足して同じ基準と比べる（`tools/look/beta/tune5/scripts/det1.sh`）(4) 鏡の旗の漏れ = `tools/ui/xgear_hud_mirror_leak.py`。🔴 `-XGearColorRoll` と口 3 のランは色が回ごとに変わる = 同じ種・枚の比べに使わない。

🔴 2026-12-11（tune6 = docs/78 §5z-31・docs/80 §13.24・報告 `tools/look/beta/tune6/REPORT_tune6.md`）:
- 🔴 **同じ種の基準が替わった**（段 1 = 石積みの低い壁〔遮蔽〕16 基の撤去 + それに伴う経路の引き直し = 盤面の当たりと bot の道が変わった）: 新しい基準 = `z3_det_g`・`j`・`l`・`m`・`n`・`o`・`p`・`q`（命令は z2 の時と同じ）。前の基準 `z2_det_*` は、壁の在る盤面（`design_c2p.LOWWALLS = True` + 前の配置ファイル `tools/look/beta/tune6/walls/cc_halo_b_before.txt` + content 17・18）でだけ一致する = 今の盤面で z2 と比べると 1 行目から違う（退行ではない）。回し方 = `bash tools/look/beta/tune5/scripts/det1.sh <名前> <種> "<命令>" z3_det_<k>`。
- 閉じのゲート（最後のビルド t6_s3f・content t6_s2c）: 導線 44 / 44・形 A 3 / 3（クライアントのログに [CC-DARK]・[CC-THUNDER] の行・サーバー 0）・入口 16 / 16・チームの撃破 15 / 15・出荷のコンパイル 成功・同じ種 8 本（t6c_*）とも z3_det_* と文字まで同じ・盤面 B 既定 12 / 12（最小 87.0 fps）・**盤面 B 暗闇に固定 12 / 12（最小 86.0 fps・線 75）**・盤面 A 14 / 14（最小 131.0 fps）・網の道具 ✅。
- **盤面 B を暗闇に固定して 1 回**（空・光・暗闇の値に触った時に足す）: `XGEAR_RUN_BY=cc bash tools/look/beta/board/sf_fix.sh 400 <札>`（= `xgear.CCSkyT 400`・390 以上 = 暗闇・約 22 分）→ `C:/xgear_tools/board/gate_runs_cck_<札>.txt` の性能の行 ≥ 75。証人 = 最後のランのログに `[CC-DARK] 終盤の暗闇 真っ暗`。
- **空の材（電光の輪 M_CC_NeonRing・稲光 M_CC_Lightning・MPC_XGearCCDark）は普通の content の工程に入っていない** = `bash tools/look/beta/tune6/scripts/dark_assets.sh <札>`（tools/ue/27_build_cc_dark.py・約 40 秒・done の行 = made 2・end 1・err 0）。無い時: 輪 = 盤面に焼いた材（M_CCK_<盤面>_NEON_*）で出る + ログ `[CC-RING] 🔴` / 稲光 = 出ない（暗闇だけ）+ ログ `[CC-DARK] 🔴`。🔴 content 18 を回した後は、輪が出ているかを 1 枚撮って確かめる（材は 18 が作り直す材の表 MPC_XGearCCKit を読む）。配る版 = `py -3 -X utf8 tools/ue/pkg_config.py --cook-sky`（必ず Cook する置き場に /Game/XGear/CC/Sky・足した）。
- **稲光の点滅の数え**（稲光の予定・明るさ・埋めの光に触った時）: bot の試合 `bash tools/look/beta/tune6/scripts/t6_match_shot.sh <札> 0 "xgear.CCDarkNow 1, xgear.LBParam DkLogEnv=1" 125 80 50 1.0` → `py -3 -X utf8 tools/look/beta/tune6/scripts/t6_flash_check.py C:/xgear_tools/tune6/match_<札>/ue.log [--peak <稲光の山の枚> --base <稲光なしの枚>]`（F1 1 秒の窓に山 ≤ 3・F2 山の間 ≥ 0.38 秒と稲光の間 ≥ 2 秒・F3 上がり ≤ 30 / 秒と下がり ≤ 8 / 秒・F4 埋めの光の倍率 ≤ 4.5・F5 山の枚の白い画素 ≤ 3%）。陰性対照 = 命令に `xgear.CCDarkRigFast 1` を足したランが `--expect-bad` で落ちる事。
- **框のリグの「A に戻す」に足す口**（`tools/look/beta/tune6/scripts/t6_cap.sh` は入れてある）: `xgear.CCSkyT -1|xgear.CCDark 1|xgear.CCDarkNow 0|xgear.CCDarkLevel 1|xgear.CCDarkLamp 1|xgear.CCDarkBolt 1|xgear.CCDarkRigFast 0|xgear.CCCoreRing 1|xgear.CCRingRed 0|xgear.CCRingSplit 0|xgear.CCGlowHold -1`。稲光を決まった瞬間で撮る = `xgear.LBParam DkHoldEnv=<0〜1>:DkHoldAz=<方角>`。暗闇だけ（稲光なし）= `xgear.CCDarkNow 2|xgear.CCDarkBolt 0`。
- 壁の撤去のような盤面の当たりを変える回: 射線は目の並びが変わる（経路の上の目が動く）= `tools/c2n/kit/ue_sight_diff.py` は比べられない → `tools/look/beta/tune6/scripts/t6_sight_cmp.py <前> <後>`（位置が同じ目どうしの線で 新しく通る / 後だけ遮られた）。置いた物の差 = `scripts/t6_inst_diff.py <前の build.json> <後>`。🔴 「前」の射線の書き出しと框は content の前にしか取れない。
- 🔴 置き場の PNG を名前の型で消す・動かす台本（`board/cap.sh`・`run_night_read.py`・`ui/run_glass.sh`・`ui/run_flow_shot.sh`）は、Ric 2026-12-08 の決まりに当たる = この回は写し（`tune6/scripts/t6_cap.sh`・`t6_match_shot.sh` = 始まりの印より新しい物だけ写す）を使った。
- **試合中の HUD の全刷新（HUD3）と照準・印 v5 を触った時**（tune6 段 4・報告 `tools/look/beta/tune6/REPORT_tune6.md` §4）: 原本 = `assets/ui/core_conquest/hud3/`・`hud_match_v5/`（Ric の物）→ `py -3 -X utf8 tools/ui/xgear_ui_prep.py`（群 hud_v5・hud3）→ content 25。撮る = `bash tools/look/beta/tune6/scripts/t6_match_shot.sh <札> <役> "xgear.CCTeamColor 1" <秒> 150 94 4`（新旧を同じ試合で = `xgear.CCHudSeqVar xgear.CCHud3, xgear.CCHudSeq 1:0:1:0…, xgear.CCHudSeqSec 8`）。照準の中心とはみ出し = `bash tools/look/beta/tune5/scripts/hud_shot.sh <札> "C:/Users/…/tools/look/beta/tune5/scripts/t5_hud.txt" 70 "xgear.CCFxSet 0"`（🔴 台本は絶対パス = 相対だと「読んだ 0 行」で枚 0）→ `py -3 -X utf8 tools/ui/xgear_hud_match_check.py <dir> --v5`。HUD の重さ = `xgear.CCHudSeqVar xgear.CCHud3, xgear.CCHudSeq 1:0:1:0, xgear.CCHudSeqSec 30` の `[CC-HUD-SEQ-MS]`（🔴 最後の段の行は出ない = 段を 1 つ多く書く）。形 A の証拠 = クライアントのログの `[CC-HUD3]`（サーバー 0）。🔴 入口のゲートは 570 秒の待ちを越える（約 16 分）= .done を見てから次を起こす。

🔴 2026-12-11 夜（tune7 = docs/94 §2.14 の末尾・docs/78 §5z-33・報告 `tools/look/beta/tune7/REPORT_tune7.md`）:
- 同じ種の基準は替わっていない（z3_det_*）。最後のビルド t7_f4 = 8 本（t7g_*）とも同じ。閉じのゲート = 報告 §D。
- **試合中の HUD の口を足した・変えた時** = 同じランの中で口を 1 つずつ切り替えて、基準の枚との違う画素を箱ごとに数える: `bash tools/look/beta/tune5/scripts/hud_shot.sh <札> <絶対パス>/tools/look/beta/tune7/scripts/hud_revert.txt 34 "xgear.CCFxSet 0, xgear.CCTeamColor 2"` → `py -3 -X utf8 tools/look/beta/tune7/scripts/t7_revert_uniq.py C:/xgear_tools/tune5/hud_<札>`（口を切った枚を、その口だけが違う時刻の近い枚と比べる。★ の箱が物差しの 3 倍を越える事 = 道具が ✅ / 🔴 を出す。口を足したら道具の PAIRS と台本に 1 行ずつ足す）。🔴 基準の枚との差で数える `t7_revert_diff.py` は、後の枚ほど時計の字と世界の動きが積もる（上の中央の箱は戻した枚でも 2,000 前後）= 砂時計の口が物差しに埋もれた。
- **照準 v5 の大きさを変えた時** = 前の道具 `tools/ui/xgear_hud_match_check.py --v5` は、前の線の照準より小さい大きさでは偽の赤を出す → `bash tools/look/beta/tune5/scripts/hud_shot.sh <札> <絶対パス>/tools/look/beta/tune5/scripts/t5_hud.txt 70 "xgear.CCFxSet 0"` → `py -3 -X utf8 tools/look/beta/tune7/scripts/t7_xhair_pair.py C:/xgear_tools/tune5/hud_<札> --xh5=<大きさ>`（青の絵の枚と赤の絵の枚の差で中心とはみ出しを測る・陰性対照つき）。
- **前の HUD へ戻るか**（`xgear.CCHud3 0` + `tools/ui/xgear_hud2_check.py`）の ② キルログの行は、板の外 16 画素の帯の世界の画素（石の縁）の揺れで 1〜3 画素 出る事が在る（4 本中 2 本）= 🔴 が出たら、違う画素の位置を出して板から何画素 離れているかを見る（板の 5 画素下 = 世界）。
- **3 つに割って伸ばす描き（HUD の板の種類 3）を足した時** = 撮影の台本のラン（起動してすぐ HUD を描く）で端が潰れていないかを枚で見る。bot の試合のランだけでは出ない（絵の読み込みが先に終わる）。
- **運動の試作（`xgear.CCProto`）に触った時** = 口は切で同じ種 8 本 + 試作のラン `bash tools/look/beta/tune7/scripts/t7_proto_shot.sh <札> 0 <絶対パス>/tools/look/beta/tune7/scripts/proto_c.txt <秒> "xgear.CCProto 1" <間隔>` → `py -3 -X utf8 tools/look/beta/tune7/scripts/t7_proto_read.py C:/xgear_tools/tune7/proto_<札>`（速さ・横すべり・跳ね返り・降下の数の表）。形 A のゲートのログに `[CC-PROTO]` の行が 0 である事。
- デフォルメの機体の画を替えた時 = RUNBOOK BP88 → 並べる台本 `tools/look/beta/tune7/scripts/chibi_np5.txt`（`xgear.CCHudChibiSheet 1`）。

🔴 2026-12-12（tune8 = docs/94 の末尾・報告 `tools/look/beta/tune8/REPORT_tune8.md`）:
- 🔴 **ビルドと UE のジョブの前にメモリの門**（Ric 2026-12-12 00:40）= `py -3 -X utf8 tools/look/beta/tune8/scripts/mem_gate.py <札>`（UE 0 個・空き ≥ 4,500 MB・コミットの余り ≥ 9,000 MB・C: ≥ 12 GB。破れたら起こさずに止まって報告）。撮るリグ `tune8/scripts/t8_proto_shot.sh`・`t8_match_shot.sh` は中で打つ。ジョブの間の空きは 2 GB を切る事が在る（tune7 15.9%・tune8 7.4% の秒）= ジョブの間の値は線にしない。
- 同じ種の基準は替わっていない（z3_det_*）。最後のビルド t8_f2 = 8 本（t8f_*）とも同じ。閉じのゲート = 報告 §D。
- **カメラの既定を変えた時**（`xgear.CCCamUpSet`・上げ幅）= 上げ幅ごとの「照準の下の端から船体の上端までの空き」を枚で測る: `bash tools/look/beta/tune8/scripts/t8_proto_shot.sh <札> <役> <絶対パス>/tools/look/beta/tune8/scripts/cam_meas.txt 34 "xgear.CCIdleFwd 0, xgear.CCFxSet 0" 10` → `py -3 -X utf8 tools/look/beta/tune8/scripts/t8_cam_gap.py C:/xgear_tools/tune8/proto_<札>`（自機を消した枚との差で船体の画素を取る・機体の浮き沈みで ±8 画素 揺れる）。H の切り替え = `view_h.txt`。画素の基準は、自機の後ろから撮る框（10 枚）が動く。
- 🔴 **役の台本（xgear.CCRoleScriptFile）は HUD が回す** = 台本の中で `xgear.CCHud 0` を打つと、その後の行が読まれない。
- **復帰の輪の印・輪の中の印を触った時** = 決まった場面で撮る: `bash tools/look/beta/tune5/scripts/hud_shot.sh <札> <絶対パス>/tools/look/beta/tune8/scripts/ring_kill.txt 26 "xgear.CCFxSet 0, xgear.CCTeamColor 1"`（撮るリグの命令 `killme` = 置いた敵が自機を倒した事にする）。bot の試合の枚だけでは、近い敵が輪の中に居る瞬間が写るとは限らない（tune7 はそれで見落とした）。
- **画素の基準（`tools/xgear_cc_freeze.py`）**: `--register` は「見えの決まり」（白飛びの芯 ≤ 1.5% ほか）を満たさない枚を断る。2026-12-12 の時点で白飛びの芯 = 1.89%（カメラに依らない框でも 2.1〜2.2%）= 登録できていない（Ric が線を決める）。🔴 この道具の撮る状態（CMD_A）は 2026-11-19 のまま = 空の流れの時刻・終盤の暗闇・コアの輪・VFX の口を固定していない（tune6 の「A に戻す口」の一覧が入っていない）= 登録の前に、基準にする見え（空の時刻）を Ric が決めて CMD_A を直す。命令を 1 つ足して撮る = `py -3 -X utf8 tools/look/beta/tune8/scripts/freeze_cap_extra.py "<命令>"`（前の枚を上書きする = 先に別のフォルダへ写す）。
- **運動の試作の組を足した時** = 口は切で同じ種 8 本 + 速さの表 `speed5.txt` → `t8_speed_table.py`・縁 `edges2.txt`・移る場面 `handoff.txt`・グラフ `t8_push_graph.py`（線 = 式の写し・丸 = 記録の行 = 丸が線に乗る事）。スタンドアロンでない世界の証人 = `bash tools/look/beta/tune8/scripts/net_proto_witness.sh <札>`。
- 🔴 この shell の grep は 4 バイトの字（🔴 など）に当たらない = 行を数える・探す字に絵文字を入れない（数は Python で）。

🔴 2026-12-12 昼（tune8 の続き = 操作の試作の 3 回目・報告 `tools/look/beta/tune8/REPORT_tune8.md` §R3）:
- 同じ種の基準は替わっていない（z3_det_*）。最後のビルド t8_r6 = 8 本（t8u_*）とも同じ（一つ前の t8_r4 = t8s_* も同じ）。
- 🔴 **運動の刻みの「敵の拠点の区画の円」の所（相手の拠点には入れない）を触った時** = 同じ種の 8 本は、bot がそこを 1 回も踏まない（10 秒ごとの記録の横の `[CC-ZONE-WIT]` = 8 本とも 0）= 8 本の一致はその行を覆わない。証人のラン = 決まった入力の機体を敵の拠点の 10 m 手前から突っ込ませる（サーバーだけ・bot なし・試合あり）:
  `MSYS_NO_PATHCONV=1 py -3 -X utf8 tools/net/xgear_net_run.py --map /Game/XGear/Maps/XGear_CCK_HaloB --sec 75 --server-only --server-exec "xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCMatchSec 300, xgear.CCEndgameSec 200, xgear.CCBots 0, xgear.CCScript 1, xgear.CCScriptAt 0:-160:270" --out C:/xgear_tools/<札>`
  → `[CC-SCRIPT-ZONE]` の行で「押し戻された刻み」> 0（2026-12-12 = 216）→ 変える前のビルド（その行だけ外す）と `py -3 -X utf8 tools/net/xgear_script_same.py <前>/server.log <後>/server.log` = 13 / 13 行 同じ。🔴 bot が居ると実時間で干渉して同じビルドでも数が違う（bot 0 で回す）・bot の束（xgear_bot_batch）では台本が bot の入力に負けて区画へ行かない・試合なし（`xgear.CCMatch` なし）では区画が効かない。
- **運動の試作の跳ね返りを触った時** = 跳ね返りの表 `bash tools/look/beta/tune8/scripts/t8_proto_shot.sh <札> <役> <絶対パス>/tools/look/beta/tune8/scripts/walls.txt 100 "xgear.CCProto 1" 30`（+ `walls3.txt` 44 秒）→ `py -3 -X utf8 tools/look/beta/tune8/scripts/t8_hits.py <ue.log> …`（最初の当たりごとに 前 → 後・跳ね返ったか・「止まった」の数）。縁 = `edges2.txt` 84 秒・`edges_fast.txt` 38 秒 → `t8_edges.py`（落ちた = 降下の数が増えた / 高さ < −3 m）。
- **Space を押し続けた時の速さの流れ** = `series6.txt` 214 秒（3 つの組 × 2 つの周期 × 25 秒・平らな直線の上の踏み車 `xgear.CCProtoWrap -178 -104`・記録の行の間隔 `xgear.CCProtoLogSec 0.1`）→ `t8_series.py`（上限に着く秒・着いた後の下〜上・周期の加速の時刻）・グラフ `t8_r3_graph.py`。
- 🔴 **UE のジョブ中の最小の空き** = `py -3 -X utf8 tools/look/beta/tune8/scripts/job_mem.py <見張りのフォルダ> <始めの時刻>`。UE を 2 つ起こすゲート（形 A・チームの撃破）は空き 489〜810 MB・コミット 28.4〜28.7 / 32.7 GB まで行く（4 本とも・UE が 1 つのジョブは最小 1,376 MB = 盤面 B の暗闇固定）= この 2 つは、ほかに大きいプロセス（Ric の確認部屋）が居る時に回さない。
- 🔴 Bash の呼び出しの待ち時間は最大 600 秒 = ゲートを 3 つ続けて 1 つの呼び出しに入れると裏へ回される（ジョブは走り続ける = 終わりの印を待ち直す）。
- 🔴 **区画の所の証人はビットで比べる**（2026-12-12・監査の続き 2）: `[CC-SCRIPT]` の行の桁（0.001 cm）では 1e-7 の桁の違いが写らない = 同じ証人のランの `[CC-SCRIPT-ZBITS]`（押し戻されたフレームごとの速度と位置の倍精度のビット）を `py -3 -X utf8 tools/look/beta/tune8/scripts/t8_zbits.py <外したビルド>/server.log <入れたビルド>/server.log`（両方に在る刻みが 20 個より少なければ証拠にしない・陰性対照つき・2026-12-12 = 共通 74 個で違い 0）。外したビルドは、UE の側のソースにその行が 0 個なのを grep で見てからビルドする。🔴 形 A のゲートのランに `xgear.CCScriptAt` を混ぜない（サーバーとクライアントが別の機体を置く恐れ）。
- 🔴 **跳ね返りの表は、場面の中の当たりを全部数える**: 最初の当たりだけ数えると「止まった 0 件」に見える（2 回目以降の 33 件のうち 4 件が止まっていた）。`t8_hits.py` の終わりの 2 行 = 2 回目以降の「面へ 4 m/s より速いのに跳ね返らなかった」「後の速さが 1 m/s 未満」の数。
- Ric の入り方（メニュー → 試合）で試作の口が掛かる証人 = `XGEAR_GATE_EXTRA="xgear.CCProto 1, xgear.CCProtoLog 2" bash tools/look/beta/tune5/scripts/gate1.sh flow <札>` → flow.log の `[CC-PROTO] 入（` の行の組の番号・無操作（W 0 S 0 Space 0）の速さ 2.00 の行の数・歯止めの行 0。
- 🔴 **2026-12-12 午後（Fable の枠切れ → Opus で続けた）**: 網の監査を Opus の新しい役で取り直した（`tools/look/cc_final/net_audit_tune8_r3_opus.md` = 通す）。🔴 エージェントの役は呼び出しで `model: opus` を明示した（Ric の追記「fable を使わない」・役の決まりのファイルに model の行は無い = 本体を継ぐ形）。
- 🔴 **対照のビルド（1 行を外したビルド）を作る時は、外す差分を patch として先に置く**（監査の軽い 2）= `tools/look/beta/tune8/net_ctl6_zone_removed.patch` の形。ビルドの後に cpp_src を戻すと、外した後の形が git にも作業の場所にも残らない。
- 🔴 **証人のランのログに版の札の行が無い**（監査の軽い 3・docs/56 の類型 D）= 2 本の差が時刻だけだと「同じバイナリを 2 回」の空振りをログで見分けられない。今回はビルドの記録（board/t8_ctl6.txt・t8_r6.txt）で埋めた。次に C++ を触る回で、証人の行にソースのハッシュか版の札を 1 行足す。
- 形 A・チームの撃破のゲートの出力（gate_forma_*.txt・gate_teamkill_*.txt）の頭の UnicodeDecodeError 2 つは前から在る（t7g でも同じ）= 判定はログのファイルから読む = 崩れない（監査の軽い 9）。入口・導線の出力の [EVO-REG] の赤 1 行も前から在る（t6s3 でも同じ・網の外）。

🔴 2026-12-12 夜（tune8 の続き = 操作の試作の 4 回目 + Ric の追記・報告 `tools/look/beta/tune8/REPORT_tune8.md` §R4・§R5・最後のビルド t8_4c）:
- 同じ種の基準は替わっていない（z3_det_*）。t8_4a = t84_*・t8_4c = t84c_* = 8 本とも同じ・8 本のログに `[CC-PROTO` 0。
- **運動の試作の速さの流れ（4 回目）** = `bash tools/look/beta/tune8/scripts/t8_proto_shot.sh <札> <役> <絶対パス>/tools/look/beta/tune8/scripts/r4_series.txt 70 "xgear.CCProto 1" 30` → `py -3 -X utf8 tools/look/beta/tune8/scripts/t8_r4_series.py <ue.log> …`（(a) 止まった所から Space だけ・(b) W で走っている所から・(c) W だけ・(d) 10 秒の揺れ・(e) W + Space・陰性対照 = 上限 + 1 m/s の写しで「着いた」が出ない）・グラフ `t8_r4_graph.py`。跳ね返りの表 = `walls.txt`・`walls3.txt`（+ ディフェンダーは `walls_d.txt` = 柵から 35 m）→ `t8_hits_roles.py 4w 4w3`。🔴 撮る間隔がランより長いと画 0 枚 = 撮る道具が rc 6（FAIL）を返す（測りの数には関わらない）。
- **画角の見え（xgear.CCProtoBoostFx）の確かめ** = 台本の中で UE の標準の命令 `getall CameraComponent FieldOfView` を打つ（台本は `GEngine->Exec` = どの命令でも打てる）= 描くのに使う値そのもの。自機 = XGearCCPawn_0。台本 `fx2.txt`。
- 🔴 **カメラの上げ幅は焼いた**（`RoleCamUpM` = A 0.15・D 0.35・S 0.30・O 0.40・J 0.20 m・H = `xgear.CCCamViewLow 1` で 0）。上げ幅を変える時は表の値を変えてビルドする。🔴 `scripts/cam_meas.txt`・`cam_settle.txt`・`t8_cam_gap.py` は外した口 `xgear.CCCamUpAll` を使う = 焼いた後は 5 つの段がどれも同じ値で撮れて「測れていない表」になる（監査 r4b 軽い 2）= そのままでは使わない。確かめ = `cam_h.txt`（getall SpringArmComponent RelativeLocation を H の前後と外した口の後に）→ `t8_cam_h.py`（自機 = XGearCCPawn_0・🔴 H の口は全部の機体のカメラに掛かる = 「H で動いた機体」で自機を決めない）。`[CC-CAM]` の行は「人が操る機体」の時だけ = 形 A のクライアントでは出ない（前から）。
- **証人のランの版の札** = サーバーの台本の始めの `[CC-SCRIPT-BUILD]`（運動のファイルをコンパイルした日時・出荷の版に無い）。`t8_zbits.py` = 2 つのログの札が同じなら赤・札が無ければ赤（札の無い t8_4b より前のログと比べる時だけ `--allow-nostamp`）。陰性対照 = 同じログを 2 回 → 「NG 同じ札」・返り 1。
- **画素の基準（`tools/xgear_cc_freeze.py`）**: 撮る状態 A に今の口を足した（空の時刻 90 = 昼・`xgear.CCNight 1`・`xgear.CCNightT -1`・`xgear.CCMorning 0`・終盤の暗闇・コアの輪・`xgear.CCCamViewLow 0`）+ 起動の命令にも空の時刻 90・`--skyt <秒>` で替える。2026-12-12 の昼の撮り = 白飛びの芯 1.90%（線 1.5%）= 登録していない（Ric の線の判定待ち）。夕焼け 180 秒は 3 つの線を外れる（決まりの線は昼の見えに合わせて作られている）。撮りは `Saved/Screenshots/XGearAuto/frame_*` を上書きする = 残す枚は撮った後すぐ別のフォルダへ写す。框の数の計算（類の地図）は 1 回 2 分を越える = 前景で待つか、裏へ回った時は終わってからゲートを始める（fps のゲートに重ねない）。
- 形 A の自機の戻しのうち「接触」（bot とぶつかった所）はランごとに 0〜23 回（過去 24 本）= 揺れの帯。見る所は「その他」と「入力の欠け」が 0 である事。

🔴 2026-12-20（RI1 段 1 = UE のジョブの包み `tools/xgear_job.py`・設計 `tools/look/beta/ri1/DESIGN_ri1.md` §11 の案 A・Ric の指示 docs/78 §5z-61「2 版続けて外れた = 道具で止める」）:
- 🔴 **UE のジョブ（ビルド・ゲート・リグのラン・撮影・梱包）は、この包みから起こす。1 回の呼び出しに 1 本。**
  起こす = `py -3 -X utf8 tools/xgear_job.py start <札> --dir <置き場> -- <命令…>` ／ 待つ = `py -3 -X utf8 tools/xgear_job.py wait <札> --dir <置き場> 560`（同じターンの前景で繰り返す）。短いジョブ = `run`（起こして待つ）。
  断り方 = rc 5 同じ呼び出しの 2 本目（`&&`・ループ・`;`・Python の台本からの 2 本）・同じ札の中の 2 つ目の UE の道具 / rc 6 包みの印が無い直の起動（`xgear_ready.py`・`xgear_net_run.py`・前の包み `h4_gj.sh` の頭に門）/ rc 7 門（UE・ゲーム・ビルドのプロセスが居る・空きのメモリ 4,500 MB・コミットの余り 9,000 MB・C: の空き 15 GB）/ rc 8 同じ札 / rc 9 梱包の出す所が消さない置き場。
  前の版の台本（`g*.sh`）を使う時 = `py -3 -X utf8 tools/xgear_job.py start <札> --dir <置き場> -- bash <台本> <引数…>`（台本の中の `h4_gj.sh` は包みの印で通る・その台本が UE の道具を 2 つ続けて起こすと 2 つ目が rc 5）。
  Ric が手で起こす時 = 道具に `--by-hand`（`py -3 tools/xgear_ready.py --by-hand …`）。CC は付けない。
- **ゲートの行**: `py -3 -X utf8 tools/xgear_job.py --selftest` = ✅ **9 / 9 行**（🔴 2026-12-20 に 3 行足した = ⑦ 台本のファイルの中からの直の起動 = 断る ⑧ 人が手で起こした = 通る ⑨ 包みの中の台本が札の使い手（`--owner`）= 中の道具は 2 つとも通る）。始めの 6 行（UE は起こさない・偽の命令）: ① 1 本 = 通る ② `&&` の 2 本目 = 断る（rc 5）③ ループの 2・3 本目 = 断る ④ 別の呼び出しの 2 本目 = 通る ⑤ 印なしの直の起動 = 断る（rc 6）・包みの中の 1 つ目の道具 = 通る・2 つ目 = 断る ⑥ 門で断られた後の 1 回 = 通る（その次は断る）。2026-12-20 = ✅ 6 / 6。
- 本物の置き場での証人（2026-12-20・偽の命令）: 1 本目 rc 0 → 同じ呼び出しの 2 本目 rc 5（「bash.exe = 前のジョブと同じ呼び出し」）→ 別の呼び出しの 1 本 rc 0。印なしの直の起動 = `xgear_ready.py` rc 6・`xgear_net_run.py` rc 6・`h4_gj.sh` rc 6（どれも UE は起きない）。
- 🔴 見分け方（2026-12-20 に作り直した）= **CC の呼び出しか** は Claude Code が全部の子に渡す環境の値（CLAUDECODE・CLAUDE_PID）で・**同じ呼び出しか** は「前のジョブを起こした時に生きていた、Claude の直下の shell がまだ生きているか」で。🔴 **Windows の親の並びは使わない**: Git Bash は fork と exec のたびにプロセスを作り直す = 並びが途中で切れる。最初の版はこれで「手で起こした」と誤って読み、前のゲートの台本の直の起動を通した（導線のラン 1 本が包みの外で起きた・CC の申告 = REPORT_ri1_s1.md）。台本が札の使い手になる時は `--owner "$(cat /proc/$$/winpid)"`（gate_p3a.sh・h4_gj.sh・xgear_pkg_dist.sh）。人が手で起こした時（環境の値が無い）は印を見ない = Ric のいつもの `py -3 tools/xgear_ready.py` はそのまま動く。🔴 限界 = 包みも道具の門も通さずに、台本の中で `Build.bat`・`RunUAT`・exe を直に 2 つ続けて起こすと断れない（門が無い所）= 新しい台本は、UE を起こす前に `py -3 -X utf8 tools/xgear_job.py gate <名前>` を 1 行呼ぶ。

🔴 2026-12-20（RI1 段 1（ゲートを包みで回す）・`tools/look/beta/ri1/REPORT_ri1_s1.md` §4）: ゲートの 1 段は `bash tools/look/beta/ri1/scripts/g1.sh <札> <種類>`（包み `tools/xgear_job.py` で起こして前景で待つ・1 回の呼び出しに 1 本・終わっていなければ同じ行をもう一度 = 待つだけ）。
- 種類 = `det <字 g|j|l|m|n|o|p|q>`（基準 `z3_det_<字>`）/ `deta <字> "<足す命令>"`（命令を足しても同じ = その口が試合に触らない証拠）/ `entry`・`flow`・`forma`・`teamkill`・`ship` / `cck` / `shot <day|night|resp> <秒>` → `py -3 -X utf8 tools/xgear_cc_hudfreeze.py --check --day … --night … --resp …`。
- 見え（X3）に触った時の行: ① 止めた姿の 切 / 入 の画素の差 = `s1_shot.sh <札> 255 "… xgear.CCShotList $(py -3 -X utf8 tools/look/beta/ri1/scripts/mk_list.py full), xgear.CCShotPair 17" 4` → `px_stat.py diffm <A> <B> <off> <off2>`（揺れの床 = `off` ↔ `offm`）② 描かないサーバーで見えの行 0 = 形 A の両方に `xgear.CCRiDemoLoop 3` を置き、`[CC-X3]` がサーバー 0・クライアント > 0（口を置いた証人 `xgear.CCRiDemoLoop = "3"` が両方に 1 行）③ 二重の前の粒 = `[CC-X3] 見えの計器` の「前の道の区画の粒 = 出した N・出さなかった M」（口 0 = N > 0・M 0 / 口 1 = N 0・M > 0）④ 重さ = `xgear.CCHudSeqVar xgear.CCRiDemoPin+xgear.CCRiDemoT`（止めた姿）か `xgear.CCRiDemoLoop`（実時間）を `xgear.CCHudSeq` で切り替え → `seq_w.py <ue.log> <順を逆にした ue.log>`。🔴 撮りの間隔（`s1_shot.sh` の 4 番目の引数）は測る窓の全長より長く（止めた姿 13 段 × 20 秒 = 285・実時間 9 段 × 40 秒 = 385）・ほかの機体なし（`xgear.CCBots 0, xgear.CCDummies 0`）。撮りが段の頭に落ちると、その段だけ + 0.3 ms 重く出る（最初の表で間違えた = 台帳 C-423）。
- 🔴 撮りは 1 本で UE の `_archive` に同じだけ写しが増える（実時間 0.2 秒ごと = 0.8 GB）= 段の境で `df -h /c`。包みは C: 15 GB を割ると起こさない。

🔴 2026-12-20（RI1 段 1b・`tools/look/beta/ri1/REPORT_ri1_s1b.md` §4）: ゲートの 1 段は `bash tools/look/beta/ri1/scripts/g1b.sh <札> <種類>`（`g1.sh` の写し・置き場 `C:\xgear_tools\ri1s1b\`）。
- 🔴 撮る命令（-ExecCmds）は約 8,000 字で後ろが切れる = `xgear.CCShotPair 17` を `xgear.CCShotList` の前に書き、一覧は短く分ける（切れると名前つきの枚が 0）。
- 🔴 確認部屋の行は `tools/look/beta/ri1/scripts/room_test.ps1 -Tag <札> -Cmds "<-ExecCmds の中身の全部>"` で窓つきで起こし、窓の画（`C:\xgear_tools\ri1s1b\room_<札>\`）で確かめてから RUNBOOK に写す（`command.txt` = 起こした 1 行）。手の起動は走行の型 1 = 道具のランと自機の動きが違う（台帳 C-425）。
- 機体を隠さないかの物差し = `scripts/mach_win.py <場の一式の dir>`（杭なしの枚との差・機体の窓）。拍動 = `scripts/pulse_px.py <dir> pn|pk|po`。

🔴 2026-12-21（RI1 段 1c・`tools/look/beta/ri1/REPORT_ri1_s1c.md`）: **結果の置き場は呼ぶ側が渡す** = `XGEAR_GATE_DIR=C:/xgear_tools/<段の置き場>/gates`。`run_ready.sh`・`gate_p3a.sh`・`tune2/det_seed.sh` は、渡さなければ動かず、`C:\xgear_tools\board`（DIST1 で消した置き場と同じ名前）を渡すと断る（`gate_dir.sh`）。この文書の前の行の `C:/xgear_tools/board/…` は、その置き場に読み替える。ほかの古い台本（`*_cap.sh`・`sf_fix.sh` など）は board を決め打ちのまま = 使う時に直す。
- ゲートの 1 段 = `bash tools/look/beta/ri1/scripts/g1c.sh <札> <種類>`（det・deta・entry・flow・forma・teamkill・ship・cck・shot・net）。1 つ終わるたびに `scripts/gate_log.py` で 1 行書いてコミットする（前の札の結果を読まないよう、終わりの印の時刻も見る）。
- 🔴 技の材・網に触る段は、**直す前に**その技が写る枚を撮っておく（HUD の画素の基準の 20 場面に技は写らない = 20 / 20 は証拠にならない・台帳 C-429）。
- 🔴 重さの実時間の測りは、試合の 280 秒（橋の印）と 300 秒（終盤）を窓に入れない = `xgear.CCMatchSec 900, xgear.CCEndgameSec 880`（台帳 C-427）。
- 確認部屋の弾は、味方を自機の横 約 55°・9.5 m に置くと、飛ぶ向きを斜めから見られる（真後ろからは頭の向きが読めない）。

🔴 2026-12-21（RI1 段 1d・`tools/look/beta/ri1/REPORT_ri1_s1d.md`）: **規則を変えた段は、同じ種の基準を作り直す**（段 1d = 壁の押し出しを節ごとに = 試合の数が変わる）。
- ゲートの 1 段 = `bash tools/look/beta/ri1/scripts/g1d.sh <札> <種類>`（`base <字>` = 最終の規則の基準 z4_det_<字> を作る・`det4 <字>` = z4 と比べる・`deta <字> "xgear.CC5t 111"` = 前の押し出しの口で前の基準 z3 と比べる・entry・flow・forma・teamkill・ship・cck・shot・net・netl）。記録 = `scripts/gate_log_s1d.py`（1 行ごとにコミットと push）。
- HUD の画素の基準の陰性対照 = `py -3 tools/xgear_cc_hudfreeze.py --exec-neg day` の命令で撮り（`h4_shot.sh` を包みで直に）、`--check --day <dir> --expect-bad` で ❌ 8 / 8 を見る（g1d.sh の shot は普通の命令だけ）。
- 描かないサーバーの見えの行 = `g1d.sh <札> net x3 "<サーバー>" "<クライアント>"`（両方に `xgear.CCRiDemoLoop 3, xgear.CCFxRi 1`）の後、`server.log` / `client.log` の `[CC-X3]` を数える = サーバー 0・手元 > 0・口を置いた行が両方 1。
- 🔴 重さの段の並び = 先頭に捨てる段（走り始めの重さが約 90 秒かけて 11.8 → 9.4 ms と下がる）+ 末尾に切を 1 つ余分（最後の段は行が出ない）。読む道具 = `scripts/weight_s1d.py`（UE のログの時刻は UTC = 日付ごと読む）。
- 壁の当たり = 台本 62（1 台・70 本）・台本 63（サーバー + クライアント・往復 100 ms）・読む道具 `scripts/wall_read.py`・`wall_read63.py`（最初の周期を外す = 台帳 C-437）。割る口 `xgear.CCWallBreakTest <節のビット>`（開発の版だけ）。
- 製品の版のビルドで、C++ のファイルを足した回だけ UHT の「先頭の include」の指摘（error の字・7 行）が出る = 段 1d の前からの書き方。`Result: Succeeded` で通す。
- 確認部屋の行の起動は、温まっていれば約 22 秒・最初の 1 本は約 60 秒（撮る時刻を決め打ちしない = 撮る範囲を広く取る）。

🔴 2026-12-28（RI1 段 5c・`tools/look/beta/ri1/REPORT_ri1_s5c.md` §4-C）: **既定の口が 63 になった後の回し方**。基準はまだ取り直していない（登録は Rb の合格の後の、次の短い依頼）。
- **登録までの間**: 同じ種 = `xgear.CCRi 0` を渡して今の基準 z5 と比べる（`bash tools/look/beta/ri1/scripts/g5c.sh <札> deto <字> z5 "xgear.CCRi 0"`）。既定のままは、前の版の既定のランと 2 回どうしを比べる。
- **取り直しの空回し** = `bash tools/look/beta/ri1/scripts/s5c_rebase.sh <札> <det <字>|hud <組>|hudstore|hudsum|world|sum>`（登録の口は持たない）。ビルド s5c_a2 での数 = 同じ種 9 本が全部違う / HUD の画素 20 場面のうち 19 / 世界の見え 24 枚のうち 0。
- 🔴 HUD の画素の `day/store` は、登録の回で場面の命令を `xgear.CCHudMock=2` → `xgear.CCStoreOpen=1` に替える（口 16 が入だと、前の仮のストアの見えは開かない = ふつうの HUD が写る）。
- **前の技の台本と網の道具** = `bash tools/look/beta/ri1/scripts/s5c_rule.sh <札> <名> [口|old]`（1 本 約 1〜2 分）。既定のままで全部の行が通る = 16（22）・19（7）・21（5）・被弾の向き（3）・HP（15）・分身（8）・届く値（10）・時計（5）。**前の形の口が要る** = 4・6・8・10・11・14・20・27・30・37・ロールの乗り換え（`old` が名ごとの口を足す・10 だけ 15 / 16 = 台帳 C-443）。上の表の「台本 28〜33」などの行の命令も、前の技を試す物は同じ口を足す。
- 直した道具 = `xgear_hp_check.py`（1 回目の当たりが、人の手元の画面が始まる前に起きた時は評価しない・1 回だけ許す）・`xgear_clock_check.py`（行の間が 0.5 秒以上だと、跳びの相手が 0 個で落ちて合否の行まで届かなかった）・`xgear_skill_check8.py`（主射撃の線 60 → 48）。

🔴 2026-12-28（VFX の外しの回 A・docs/86 §12.9）: **既定の口 63 の基準を登録した**（ビルド s5c_a2）。上の「登録までの間」は終わり。
- ゲートの 1 段 = `bash tools/look/beta/ri1/scripts/vo_g.sh <札> <種類>`（結果 = `D:/xgear_tools/vfx_off/gates`）。
- **同じ種** = `det6 <g|j|l|m|n|o|p|q|k>`（**既定のまま × z6**・k = 走りの型 1）と `deto <g|j|l|m|n|o|p|q> z5 "xgear.CCRi 0"`（口 0 × z5）。見えだけの変えなら、両方とも 1 字も違わないはず。
- **HUD の画素** = `shot <day|night|resp> <46|40|40>` → `py -3 -X utf8 tools/xgear_cc_hudfreeze.py --check --day … --night … --resp …`。陰性対照の撮り = `shotneg day 46` → `--check --day <dir> --expect-bad`（❌ 8 / 8）。`day/store` = 本物のストアの画面（`xgear.CCStoreOpen=1`）。
- 台本の「古い結果を断る」門は、`Content/XGear/VFX2` の資産も見る（前 = `VFX` だけ = 技の粒を作り直した後に、前の結果を読めた）。
