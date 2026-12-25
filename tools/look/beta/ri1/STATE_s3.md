# STATE — RI1 段 3（エナジーシールド）

依頼 = Rb 2026-12-25「RI1 段 3(エナジーシールド)」。モデル = Fable 5.2（監査役も同じ）。
報告 = `tools/look/beta/ri1/REPORT_ri1_s3.md`。置き場（リポジトリの外）= `C:\xgear_tools\ri1s3\`（`dev` = 道具・`gates` = ゲートの結果・`shot_*` = 撮り・`room_*` = 窓・`room/` = 確認部屋の台本の写し）。

## 今（2026-12-25 16:20）= 段 3 の後の短い回（C: の片付けと調べ）が済んで止まった
- 報告 = `REPORT_ri1_s3_disk.md`。UE のジョブ 0 本・ビルド 0 回・段 4 のコード 0 行。UE 0 個。
- **C: の余り = 17.33 GiB**（`_archive` の 122 フォルダを消した = +1.47・その後 +1.4 は元が未特定）。
- 余りの門 = 「今の余り − 見込み ≥ 15」（`tools/xgear_job.py`・自己試験 12 / 12）。今の余りでは枚 118 の撮り（17.32 − 2.5）と、表に無い札（− 5.0）は断られる = 段 4 の新しい札は表 `DISK_NEED` に行を足してから。
- 段の終わりの手順: ① `py -3 -X utf8 tools/xgear_archive_clean.py list` ② 一覧の「残す・消す」を読む ③ `… delete <一覧>` ④ 消した数・大きさ・前と後の余りを報告に書く。範囲は `_archive` の名指しされていない写しだけ。
- 次 = Rb が確認部屋 BP235〜237 → 段 4 の依頼。段 4 の頭 = `DESIGN_ri1.md` §16.15（スキャンの印にシールドを載せる）。空ける物は報告 §3 から Rb が選ぶ（選ばれるまで触らない）。
- 調べの道具と出力 = `tools/xgear_disk_scan.py`・`C:/xgear_tools/disk/`（走査の集計 scan_*.json・今日の行 recent_*.tsv・読みの台本 an1〜an5.py）・`C:/xgear_tools/arch_clean/`（一覧と消した記録）。

## 前（2026-12-25 15:30）
- **済んだ = A〜D・ゲート一式・監査 2 巡・docs・報告。Rb の判定待ち。**
- 🔴 **C: の余り = 14.55 GiB（線 15 を下回った）= UE のジョブを起こさない。** 消す・圧縮・まとめは 0 回。案は報告 §8（Rb が選ぶ）。
- 最後に通ったビルド = **s3i**（C++ = 5b5ebd76）。その後は道具・docs・RUNBOOK だけ。UE 0 個。
- `xgear.CCRi` の既定は 0 のまま。段 4 のコードは書いていない。基準（同じ種・HUD の画素・世界の見え）は取り直していない・登録もしていない。

## ビルドとコミット
| ビルド | コミット | 中身 |
|---|---|---|
| s3a | 5301d69c | C-458 の守り（最初は 3 か所）|
| s3b（落ちた）→ s3b2 | e6690c92 → e8de798e | エナジーシールドの規則・変数名のぶつかりの直し |
| s3c | 59ffe79e | シールドの HUD（仮の見え）|
| s3d | 1f330421 | 自分の割れた合図の長さ 0.45 → 0.60 秒 |
| s3e | 264d12de | 手元の読みの計器 `[CC-SHV]`・漏らす口 |
| s3f | 3ff54447 | リグの記録に試合の相・安全地帯・位置 |
| s3g | 76a64d58 | （C++ は同じ）網の道具の行 2 つ |
| s3h（落ちた）| a0c998eb | 監査 1 巡目の直し（回復の弾の門・名前を出さない・計器を 9 門へ）|
| **s3i** | **5b5ebd76** | 計器の行の未定義の変数の直し = 最後に通ったビルド |

🔴 ビルドの本当の結果は `C:/xgear_tools/ri1s3/gates/ri1s3_build_<札>.done`（包みの `.done` はいつも 0）= `bash C:/xgear_tools/ri1s3/dev/bld.sh <札>` を使う。

## 口（この段で足した物）
- `xgear.CCRi` のビット 8 = エナジーシールド（既定 0）。技だけを見る所は下 3 ビット。
- `xgear.CCRiFilm`（既定 0 = 床の氷の膜を描かない / 1 = 前の見え）・`xgear.CCShieldHud`（既定 1）・`xgear.CCShieldBreakName`（既定 0）= 製品の版にも在る（手元の表示だけ）。
- 開発の版だけ: `xgear.CCShieldDemo N`・`xgear.CCShieldBug 1〜5`・`xgear.CCRigNoMe`・`xgear.CCLocalGuard`・起動の引数 `-XGearCCPlayerTeam=1`・リグ `xgear.CCVfxDo shield:` / `hit:` / `after:`・規則の台本 `xgear.CCRuleTest 78`。

## 確かめの置き場
- A = `gates/net_s3i_nomeI1`（守り入）・`nomeI0`（陰性対照）/ 読みの道具 `dev/nome_read.py`。
- B = `shot_*`（前の区間）・画 `assets/preview/CC/RI1_s3_film_before_after.jpg`。
- D = 規則 `rt_i1`・`rt_i0` / 形 A `gates/net_s3i_sh4e`・`sh4leak`（陰性対照）/ 読みの道具 `dev/shv_read.py` / 重さ `shot_sh1`・`sh2`・`sh3` / 通信量 `gates/net_s3i_bps7`・`bps7b`・`bps15`・`bps15b`（読み `dev/bps_read.py`）/ はみ出し `shot_au_sh`・`gates/bleed_au_sh.txt`。
- ゲート = `gates/det_s3i_g〜q`・`gate_*_s3i`・`cck_s3i.out`・`hudfreeze_s3i.txt`・`wfz_check_s3i.txt`。
- 窓 = `room_r1b`（BP235）・`room_bp236`（BP236）・`room_r3`（BP237）・`room_bp237f`（見たい時だけ）。
- 監査 = `tools/look/cc_final/net_audit_ri1_s3_1.md`・`_2.md`。

## Rb が決める事（報告 §2）
1. 破甲ほかの倍率をシールドにも掛けるか（今 = 掛ける）
2. 奥の手と成績に吸った分を入れるか（今 = 入れる）
3. スキャンで敵のシールドを見せるか（今 = 見せない）
4. 見えない相手を割った時に名前を出すか（今 = 出さない）
5. 見えない相手に当てた時も、当てた本人へ残りのシールドと「割れた」を届けるか（今 = 届ける）
6. 安全地帯ではシールドも削れない、でよいか（今 = 削れない）
7. C: の余りの空け方（報告 §8 の案 a / b / c・推し = b）

## 残り
- 段 5: スローフィールドの軽い床（膜なしでも線 75 に 0.25〜0.81 fps 足りない）。
- 台帳 C-462（音の門）・C-463（通信量を買う形で測り直す）・C-464（置き直しの番号のずれ）。
- 未測定 = 報告 §8。
- 次の段（段 4 = 財布・買う仕組み・ポーチ）は Rb の判定と、C: の余りの答えの後。
