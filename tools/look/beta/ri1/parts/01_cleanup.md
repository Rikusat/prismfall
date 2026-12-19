## 1. 片付け（済み）と、次の梱包から .pdb を外す形の案

### 1.1 この版でやった事（測りと対照つき）

| 事 | 結果 | 証拠 |
|---|---|---|
| Ric が置いた docs/78 §5z-61 をコミット | 済み（999ee012）| git |
| 配る置き場の .pdb を手元の控えへ移す | `C:\xgear_tools\dist1\stage_dist\Windows\XGear5\Binaries\Win64\XGear5-Win64-Shipping.pdb`（238,350,336 バイト）→ `C:\xgear_tools\symbols\dist1_d4_3300841d\`。名前の付け替え（写して消すのではない）。sha256 は前後で同じ（2ab99b4b…adf4）。横の README.txt に対の exe の sha256（be5d03a5…ac99）| 台本 `tools/look/beta/ri1/scripts/move_pdb.py` |
| 梱包の中身のゲート (a) に「.pdb が 0 個」の行 | 行 G を足した（`tools/net/xgear_pkg_check.py`・配る版 = `--want-probe 0` の時だけ合否・置き場の下の全部の階の `*.pdb` を数える）。**移す前の同じ置き場 = ❌ 1 個（陰性対照）→ 移した後 = ✅ 0 個**。ほかの行（A・B・B2・C・F・F2・D・E）は前後で 1 字も違わない | `tools/look/beta/ri1/pkgc_before.txt`・`pkgc_after.txt` |
| 控えの置き場を「消さない置き場」の守りに足す | `tools/ue/pkg_guard.py` の守り 12 → **13 個**（`C:\xgear_tools\symbols`）。自己テスト = 断るはず 35・通すはず 18・外れ 0 | `pkg_guard.py --selftest` |
| 消さない置き場の前後の比べ | 移す前 383 行 → 後 384 行。違い = 配る置き場の .pdb の 1 行が消え、控えの 2 行（.pdb と README）が増えただけ。ほかの 382 行は 1 字も違わない（DIST1 の終わりの 325 行とも同じ）| `C:\xgear_tools\ri1\keep_before.txt`・`keep_after.txt` |
| `-XGearSlowExit` | 変えていない（配る版に残る）| ゲート (a) の行 F2 の「残す字」= 1 |
| 台帳 | C-417（速い終わり方の後の次の起動・最初の試合の引っかかり）・C-418（.pdb の行 G）| docs/59 |

- 配る置き場の今: `C:\xgear_tools\dist1\stage_dist\Windows` = **28 ファイル・2.1 GB**（前 29 ファイル・2.3 GB）。
- 🔴 知らせ 2 つ:
  1. 測る版の置き場 `C:\xgear_tools\dist1\stage\Windows` には、同じ実体の .pdb が固いリンクで残っている（測る版は Ric の PC の外へ出さない置き場 = 在ってよい。消していない）。この .pdb は配る版の exe の記号で、測る版の exe（d17）の記号ではない。
  2. 配る置き場に `Manifest_DebugFiles_Win64.txt`（220 バイト・「記号のファイルの一覧」の字 3 行）が残っている。中身は名前だけで、作りは読めない。配る時に外すかは Ric が決める（§12 の問い 14）。
- 台帳 C-417 の食い違い: RI1 の文は「次の起動の長さ」も測っていない物として挙げたが、docs/78 §5z-61 は「測り済み・差なし（画が出るまで 2.89〜2.95 秒・PSO の残り 27〜30・100 ms 超のフレーム 1〜2 個）」と訂正している。docs を正とし、台帳には残り（最初の試合に入ってからの引っかかり・本数・ドライバーの控えのファイルの直の証拠）だけを書いた。

### 1.2 次の梱包から既定で外す形【案・未測定】

今の梱包の台本（`tools/look/beta/dist1/scripts/pkg_dist.sh`）は `RunUAT BuildCookRun … -build -cook -stage -pak` で、記号も置き場へ写る。

| 案 | 中身 | 良い所 | 気を付ける所 |
|---|---|---|---|
| **A（推し）** | 梱包の命令に `-nodebuginfo` を足す（エンジンの UAT に在る引数 = 「記号を置き場へ写さない」。`ProjectParams.cs:2150-2153` で確かめた）。建てた直後に、台本が `C:\UE\XGear5\Binaries\Win64\XGear5-Win64-Shipping.pdb` を `C:\xgear_tools\symbols\<版>_<梱包の番号>_<コミット>\` へ写し、exe と pdb の sha256 を README に書く | 置き場に 1 度も入らない = 移し忘れが起きない | 🔴 未測定（この引数で実際に 0 個になるかは次の梱包で見る）。建てた場所の .pdb は次のビルドで上書きされる = 写すのは梱包の台本の中で、次のジョブの前 |
| B | 今のまま梱包し、台本の最後で置き場の `*.pdb` を控えへ移す（この版で手でやった事を台本にする）| 測ってある形 | 台本が途中で止まると置き場に残る |

- どちらの案でも、**ゲート (a) の行 G が最後の守り**（置き場に 1 個でも在れば ❌）。行 G はこの版で入れてある。
- 控えの名前の決まり【案】= `<版の名前>_<梱包の番号>_<コードのコミットの頭 8 字>`（例 `dist1_d4_3300841d`）。版ごとに 1 フォルダ・約 230 MB。古い控えを消すかは Ric が決める（CC は消さない）。
- `Manifest_DebugFiles_Win64.txt` は案 A でも出る見込み（未測定）。外すと決まったら、台本の最後で控えのフォルダへ移す。
