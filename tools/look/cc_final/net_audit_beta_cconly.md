# 監査 β CC だけの配る版（指示 7〜9）— 2026-11-24

> 🔴 この本文は監査役（`.claude/agents/xgear-net-auditor.md`・記憶の無い新しい役）の返りを、CC がそのまま写した物（役は書く道具を持たない = 前の net_audit_beta_p2.md と同じ扱い）。CC の書き足しは末尾の「CC の対応」だけ。

- 範囲: `2d3a842..fc35ad5 -- tools/ue/cpp_src/XGear data/cc_net_registry.json`（14 ファイル）。
- 監査の間に HEAD が 3a22a77 → fc35ad5 へ動きました（ce9f07a より後はコードと台帳の差 0）。読んだコードは ce9f07a と同じです。

結論: **直してから（破っている 1 件）**。判断できない物が 2 件あります。

道具: ✅ `xgear_net_audit.py` の 21 行とも線の内（fc35ad5 で回し直した・CC のファイル 51・口 5・複製の変数 77）。🔴 の行はありません。

### 破っている
**破-1 N-13・形 A（docs/86 §0・§1 / XGearCCFlow.h:1・7「この機械で遊ぶ人（親）の画面の段だけ」「段は手元だけの物」）**

場所:
- XGearCCGameMode.cpp:453（`ShellEnabled()`）→ :475 → :477 `if (XGearCCFlow::Front())` → :480 `CCSetCvarInt(TEXT("xgear.CCMatch"), 0)`・:483 `SetStage(Title)`
- 既定 = XGearCCFlow.cpp:6 `GXGearCCFront = 1`

何が起きるか（コードの読み・実走は未確認）:
- 専用サーバー（`-server -nullrhi`）もこの枝に入り、ExecCmds の `xgear.CCMatch 1` を 0 に戻して段をタイトルにします。
- タイトルを出られるのは手元のキー（:1564-1565 = PC の PlayerInput）か台本だけです。
- だから `xgear.CCMatch` を 1 にする唯一の所 StartFlowMatch（:1848）に届かず、:919 `MatchWanted()` が偽のままになります。規則・bot・試合が始まりません。

証拠:
1. 前の作りの専用サーバーのログ（C:\UE\XGear5\Saved\Logs\XGearNet_server.log・11-24 18:42・ExecCmds に CCMatch 1）。
   - 行 1131 `[  0]xgear.CCMatch = "1"` → 行 1144 `[  1][CC] 直に起動 → 確認部屋へ直行` → 行 1161 `shell=有り`。
   - つまり専用サーバーは :475 の枝を通ります。今の作りでは、ここが既定で Front の枝になります。
2. ExecCmds はフレーム 0、初回 Tick はフレーム 1 です。導線のゲート front3 の flow.log でも行 1427 `[  0]` → 行 1434 `[  1]` = :480 の 0 が後から勝ちます。
3. 次の物の server-exec には `xgear.CCFront 0` も `xgear.Shell 0` もありません。
   - gate_p3a.sh の forma（L51-53）
   - xgear_bot_batch.py（L140 = det）
   - t3move / role / hud / hp / decoy の確かめ
4. 変更（11368cc 21:26）の後に、形 A と専用サーバーのランは 1 本もありません。
   - 最後のラン = gate_forma_p5t 16:57・XGearNet_server.log 18:42。
   - どの server.log にも「起動 → CC のタイトル」がありません。

なぜ決まりに反するか:
- 人の居ないサーバーで、画面の既定が規則の口を止めています。docs/86 §0 の「クライアントが決めるのは入力・HUD・見え・設定だけ」の逆です。
- 形 A が起きないので、N-13 の証拠がこのままでは取れません。P5 の専用サーバーでも試合が始まりません。
- 🔴 forma の ✅ は「2 本が生きて繋がった」だけです（gate_forma_p5t.txt 行 25・net_run の rc）。試合が始まらなくても rc は 0 になります（docs/56 の類型 D）。det は `--until "[CC-MATCH] 結果"` が出ず、比べの段で落ちます。

直し方:
- タイトルの枝は「手元に人が居る世界」だけにします（例: `GetNetMode() != NM_DedicatedServer`、より確かには LocalPlayer が在る時）。専用サーバーは前の道に戻します。これは見えの分けなので N-14 の内です。
- net_run に `xgear.CCFront 0` を足すだけでは、素の `-server` は直りません。
- 確かめ方:
  - 直す前に、今のビルドで forma を 1 本回して再現する（server.log に「[CC] 起動 → CC のタイトル」が在り、`[CC-RULE] 試合を始める` が無い）。
  - 直した後に同じランで逆になる事を見る。
  - forma の判定に「サーバーで試合が始まった」の行を足す。

### 守っている（新しく足された物）
1. **SeenBits の既定 2**（XGearCCSkills.cpp:16-23・1864-1869）
   - N-1: 書くのは規則（GameMode が作る）の「4. 集めた効果を…」の 1 か所だけ。
   - N-10: 既定では印のビット 1 を配らないので、docs/86 §6 の帰結 (a)(b) は起きません = 漏れは減り、増えていません。
   - ビット 2 は、ドローンの Team・bAttached・動きが全員へ配られている（台帳 L372-382・L891-894）ので、手元でも読めます = 新しい情報は出ません。
   - 読むのは HUD だけです（XGearCCHUDLook.cpp:1587-1667）。bot と規則は読みません。口は ECVF_Cheat。
   - N-11: 変わる回数は減ります。N-12: 台帳 :315 は実装（`== 1`）と合っています。
2. **段 Title / Setup / Settings・xgear.CCFront**（XGearCCFlow.h:17-23・.cpp:6-8・60-62）
   - 静的な変数で、配りません。SetStage・GoFlowStage を呼ぶ所はすべて XGearCCGameMode.cpp です。
   - だから離れたクライアントは Off のままです。前の形 A のクライアント（gate_forma_p5t/client.log:993-1039）でも、手元に CC の GameMode は立っていません。
3. **ロールの依頼の口**（XGearCCPawn.cpp:1781-1793 → GameMode :4481-4490 → AssignRole）
   - 差分の行は 0 で、段を読みません = 段と食い違いません。
4. **リッスンの親の入口の画面**
   - :480 で 0 にし、1 にするのは :1848 だけです。
   - 証人 = front3 の flow.log: 行 1434（タイトル）→ 2082（ロールを選んだ）→ 2085 `[CC-RULE] 試合を始める` → 2105 bot の始め。GameMode に NetMode の枝はありません。
5. **TickFlow の 3 段**（:1650-1716）
   - キーを読むのは親の機械で、書くのは手元の設定と段だけです。
   - 確認部屋は開発の版だけです（:1666・HUDLook :2310）。練習のキーはシェルが確認部屋の時だけ効きます（:1921）。
6. **bot の強さを「試合の用意」で選ぶ**（:1621-1647）
   - 当てるのは試合の始め（:1838-1844）= N-6 の内です。
7. **世界の描画を止める**（:1576-1598）
   - 手元の窓だけです（専用サーバーは窓が無いので通りません）。
8. **設定の行**（XGearCCCfg.cpp:278-320）
   - 手元の cvar（SetByGameSetting）と音量だけです。道具の n3 は 63 で前と同じです。
9. **ReloadCC / GoFlowStage**（:1871-1894）
   - 手元の読み直しです。
10. **機体の凍結**（XGearCCPawn.cpp:735・844）
    - N-14: 効くのは手元の機体の入力だけです。離れた人の刻みは届いた入力（XGearCCMovement.cpp:515）、bot は BotIn（:516）で踏みます。
11. **シェルの旗**（XGearShell.cpp:71-72・1045-1050・.h:100-102）
    - 手元の旗です（シェルは複製しない）。
12. **HUD**（DrawFrontMenu HUDLook :2262〜・XGearCCHUD.cpp:134・874・905・927・984・1267・1314・HUDLook :437・535-552・697）
    - N-2: GameMode を読みません（道具 n2 は 0）。
    - N-10: 読むのは自機のチーム・手元の設定・手元の段だけです。

### 判断できない
- **判-1 N-13 SeenBits の既定 2**: 破-1 を直した後の形 A（往復 100 ms）で次の 3 つが要ります。
  - 台本 9（`xgear.CCRuleTest 9`）の間、持ち主のクライアントの「見られている」が 0 のまま。
  - 陽性対照: サーバーに `xgear.CCSeenBits 1` を入れると 1 が戻る（β P2 の forma_seen では 65 ms 後）。
  - ドローンが張り付いた時に 2 が出る（それを起こす台本が在るかは未確認）。
- **判-2 N-15**: XGearShell.cpp/.h を変えました。読みでは PRISMFALL の道は変わりません（旗を立てるのは XGearCCGameMode.cpp:484 だけ）。要る = 変更の後の `gate_job.sh pf` の 1 本。前 = g_pf_p5t（17:29・rc=0）。

### 台帳に足す行
ありません（新しい口・複製の変数 0）。

### 小さい物（妨げにしない）
- docs/86 §6:183 の U45 の行が、前の既定（ビット 1 + 2・止める口は 0 だけ）のままです。実装の方が厳しいので漏れではありませんが、Ric の判定 ④ に合わせて書き直す必要があります。
- 「タイトルへ」は listen の無い OpenLevel（前と同じ形）です = P5 で扱います。
- 網の外で見ていない物: 配る版の Config（GameDefaultMap = HaloB・GlobalDefaultGameMode は BP_ThirdPerson）で、?game= の無い起動に CC の GameMode が立つか。要る = 配る版の起動ログの `gm=XGearCCGameMode`。
- 手順の外れ: 許された Bash の外の `ls`（読むだけ）を 1 回打ちました。何も変えていません。

---

## CC の対応（2026-11-24・この節だけ CC が書いた）

- **破-1 → 直した**（決まり = 直す前に計器で再現 → 直した後に同じ計器で消えた事を見る）。
  - 再現 = 直す前のビルド b_front5 の形 A（`C:/xgear_tools/board/gate_forma_repro_front5`）: サーバーのログに `[CC] 起動 → CC のタイトル` 1 行・`[CC-RULE] 試合を始める` 0 行・`[CC-BOT]` 0 行・`[CC-HIT]` 0 行。それでも net_run は ✅（rc 0）= 監査の読みどおり。
  - 直し（コミット 「監査 β CC だけ 破-1 の直し」・XGearCCGameMode.cpp の入口の枝）: `bHumanHere = GetNetMode() != NM_DedicatedServer && GetWorld()->GetFirstLocalPlayerFromController() != nullptr` のときだけ CC のタイトル。そうでなければログ「手元に遊ぶ人が居ない（専用サーバー）= CC のタイトルを出さない → 前の道（直に起動）」を出して前の道。
  - 直した後 = ビルド b_front6 の形 A（`gate_forma_fix_front6`）: 「手元に遊ぶ人が居ない（専用サーバー）」→「直に起動」→「試合を始める」・bot 40 行・当たり 99 行。
  - 形 A のゲートに 3 行（`tools/net/xgear_forma_check.py`: 試合を始めた・CC のタイトルへ入らない・bot と当たりの行）。陰性対照 = repro_front5 で 0 / 3・陽性対照 = gate_forma_p5t（前のよいラン）で 3 / 3・fix_front6 で 3 / 3。
  - 同じ種の試合（専用サーバー・bot だけ）も b_front6 で 2 本とも 50 / 50 行 同じ（直す前は始まらないはずだった = 監査の読み）。
- **判-1 → 確かめた**（`gate_p3a.sh seen / seen_pos`・`tools/net/xgear_seen_check.py`）: 台本 9 でサーバーが印を 14 回付けた間、既定（xgear.CCSeenBits 2）= 持ち主のクライアントの「見られている」に印のビット 0 行 / 陽性対照（サーバーに xgear.CCSeenBits 1）= 36 行。道具の陰性対照 = 前の版のラン forma_seen を `--expect 0` で読むと ❌（印 37 行）。🔴 ドローンのビット（2）が人に出るかは未測定（人の機体へドローンが張り付く台本が無い・b_front6 の形 A では張り付いた相手が bot）。
- **判-2 → 回していない**: Ric の指示 7（2026-11-24）で「PRISMFALL を壊さない」が当面外れ、PRISMFALL のゲートは回すのを止めた（指示 8）。読み = 監査と同じ（旗を立てるのは CC の GameMode だけ）。
- 小さい物の「配る版の起動に CC の GameMode が立つか」: ハローベイスンのマップがゲームモードの上書きを持つ（`?game=` 無しの `-game` 起動で `LogLoad: Game class is 'XGearCCGameMode'`・導線のゲートの flow.log）= 起動のマップをハローベイスンにした配る版でも CC が立つ読み（配る版そのものの起動は未測定 = P4）。
- docs/86 §6 の U45 の行は直していない（Ric の判定は Ric が docs にまとめる）。
