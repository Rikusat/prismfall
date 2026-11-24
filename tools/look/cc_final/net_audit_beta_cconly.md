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

---

# 監査 2 巡目（範囲 fc35ad5..f94e674）— 2026-11-24 23 時台

> 🔴 監査役（記憶の無い新しい役）の返りを CC がそのまま写した（役は書く道具を持たない）。CC の対応は末尾の「2 巡目への CC の対応」だけ。

**範囲:** `git diff fc35ad5..f94e674 -- tools/ue/cpp_src/XGear data/cc_net_registry.json`（4 ファイル・+63 / −10）。作業ツリーと f94e674 の差は 0（`git diff --stat f94e674` が空）。行番号はすべて f94e674 の物。

**ファイルの略:** GM = `tools/ue/cpp_src/XGear/XGearCCGameMode.cpp` / GMh = `XGearCCGameMode.h` / Shell = `XGearShell.cpp` / ShellW = `XGearShellWidgets.cpp` / HUD = `XGearCCHUD.cpp` / HUDLook = `XGearCCHUDLook.cpp` / Flow = `XGearCCFlow.cpp` / board = `C:\xgear_tools\board\` / batch = `C:\xgear_tools\s5\batch\` / p3a = `tools/look/beta/board/gate_p3a.sh` / docs/86 / UE = `C:\Program Files\Epic Games\UE_5.7\Engine\Source\Runtime\Engine\Private\`

結論: **判断できない物がある（3 件）**。破っている 0 件。

道具: ✅ `xgear_net_audit.py` の 21 行とも線の内（CC のファイル 51・口 5・複製の変数 77）。🔴 の行は無し。`--selftest` は「陰性対照 ✅ 34 / 34 を名指しした」（出力は末尾 20 行だけ読んだ）。

## 破-1 の閉じ方（道ごと・ログの行）

| 道 | 直す前（b_front5） | 直した後（b_front6） | 読み |
|---|---|---|---|
| 専用サーバー（形 A） | board\gate_forma_repro_front5\server.log:325（-server・ExecCmds に CCMatch 1）→ :1153 `xgear.CCMatch = "1"`（フレーム 0）→ :1166「起動 → CC のタイトル」（フレーム 1）。「試合を始める」・[CC-BOT]・[CC-HIT] は 0 行 | board\gate_forma_fix_front6\server.log:1132（CCMatch 1）→ :1144「手元に遊ぶ人が居ない（専用サーバー）」→ :1145「直に起動」→ :1270「試合を始める」（フレーム 1）→ :1346 クライアントが入る。[CC-BOT] 40・[CC-HIT] 99 行 | 第 1 項（NetMode）で短絡する = 第 2 項は評価されない |
| 専用サーバー（同じ種） | ラン無し（「始まらないはず」は CC の読み。再現は形 A の 1 本） | batch\b_det_front6\s001_c0\server.log:1142-1143 → :1269。b_det_front6b は :1141-1142 → :1268。z_det_d・z_det_c と 50 / 50 行が同じ（board\gate_det_front6.txt:4・8 / gate_det_front6b.txt:4・8） | — |
| 離れたクライアント | — | board\gate_forma_fix_front6\client.log:994 Browse（フレーム 0）→ :1037 Welcomed → :1038 LoadMap。繋ぐ前にマップを読んでいない。[CC-FLOW]・[SHELL]・「[CC] 起動」は 0 行 | GameMode が無い = FirstTick・TickFlow・シェルが無い。段の既定は Off（Flow:12）で、段を替えるのは GM だけ（grep で確かめた） |
| リッスンの親 | タイトル | タイトル（直しの前後で同じ枝） | `?listen` のランは 0 本 = 実走なし・読みだけ。bHumanHere が真になった実走は単独だけ（board\gate_flow_front7\flow.log:1484・2945・5481） |

- 再現と直した後の差: `git diff --stat fc35ad5..49bac4b` = GM の +8 / −1（入口の枝）だけ。ビルドの記録 board\b_front6.txt:13「Source コピー 159 files（変更 1）」とも合う。b_front5 は 21:56:59 に終わり、その直前にこの道を触った最後のコミット ce9f07a（21:55:57）がある = 時刻の突き合わせで再現のビルドは fc35ad5 のコードと読める（ビルドの記録にコミットは書かれていない）。
- forma の判定の対照（`tools/net/xgear_forma_check.py`・p3a:60-62）を数え直した: 陰性 = repro_front5 で 0 / 3（「CC のタイトル」1 行、ほかは 0）/ 陽性 = board\gate_forma_p5t\server.log（:1146「直に起動」・:1271「試合を始める」・[CC-BOT] 52・[CC-HIT] 98）。
- `GetFirstLocalPlayerFromController` の読み（エンジンの本文）: UE\World.cpp:6423-6437 = PC の Player が ULocalPlayer の物を返す。専用サーバーは LocalPlayer を持たない = null。UE\UnrealEngine.cpp:16259-16279 = LoadMap は手元の LocalPlayer の PC を作ってから（SpawnPlayActor）BeginPlay を呼ぶ。UE\LocalPlayer.cpp:281-302 = NM_Client でなければ PC を作る。だから単独とリッスンの親では初回 Tick の時点で非 null（NetMode に依らない）。単独の実走（flow_front7:1484）と合う。

## 破っている

なし。

## 守っている（差分の新しい物の全部）

1. **入口の枝 bHumanHere（GM:484-503）**: N-13 = 上の表のとおり（形 A で再現 → 直った・同じ種 2 本）。N-1 = xgear.CCMatch を 0 にするのは人の居る機械の GameMode だけ（GM:492）。専用サーバーは -ExecCmds の 1 のまま（fix_front6 server.log:1132 → :1270）。N-14 = NetMode の枝が分けているのは、最初に出す画面（見え）とロールを誰が選ぶか（入力の源）。試合が始まった後の規則（CCMatch 1 から先）と運動の式（StepOnce）は同じ = docs/86:268「分けてよいのは入力の源と見えだけ」の内。道具の n14 は 0。
2. **台本の状態（cvar・静的な段・メンバ 2 つ）**: cvar `xgear.CCFlowRigPrac`（GM:131-133・既定 0）・静的な段 `GXGearCCFlowRigPracStep`（GM:135）・メンバ `PracRigT` / `PracRigEscAt`（GMh:127・初期値 0 / −1）。N-3 = 運動の刻みの外（GameMode の Tick と TickFlow）。道具の n3 は 0・0・0・63（63 は 1 巡目と同じ）。N-5 = `PracRigT += DeltaSeconds`（GM:702・712）は台本の時計で、盤面や規則の時間ではない。道具の n5 = 2（線 ≤ 2 の内）。N-13 = 混ざらない理由 3 つ: 形 A・同じ種・seen のランの命令に xgear.CCFlowRig も CCFlowRigPrac も無い（p3a:57-58・67-68・batch\b_det_front6\s001_c0\server.log:325）/ 段が 1 になるのは台本がタイトルで 4 を押した時だけ（GM:1693-1697）/ 2 → 3 はタイトルの段の中だけ（GM:1699）。
3. **Tick の台本の塊（GM:698-712）**: 押すのは手元の PC の実キーの口（KeyInject GM:3425-3431 = GetFirstPlayerController の InputKey）。専用サーバーの PC は離れた人の物で、入力の仕組みを持たない（UE\PlayerController.cpp:5249-5256 = InitInputSystem は LocalPlayer の時だけ）。
4. **世界の描画の旗を段 Off の return より前へ（GM:1591-1599）**: 触るのは手元の窓だけ。専用サーバーには窓が無い = 何もしない（PartTex も呼ばない）。根拠 = UE\GameEngine.cpp:1271-1277（GIsClient の時だけ作る）・UE\World.cpp:6387-6391（null を返す）。離れたクライアントには CC の GameMode が無い = 回らない。N-2 = HUD が読むのは窓の旗だけ（HUDLook:2372）。
5. **シェルの Practice の枝と読み込み（Shell:1612-1620・:16）**: 網の物ではない（複製しない・口なし）。RequestBack を呼ぶ所（全体を grep）は 4 つ・どれも手元の操作 = 手元の Esc（Shell:1110-1117）/ 台本の口 xgear.ShellEscTest（Shell:1282・ECVF_Cheat・既定 0）/ ロビーの CANCEL（ShellW:462）/ 設定の戻る（ShellW:737）。後ろの 2 つはその画面の状態の時だけ = Practice の枝には入らない。専用サーバーからは届かない（窓・ウィジェット・手元の入力が無い）。実走（b_front7）: flow_front7 flow.log:2544-2545 → :2560 `Game class is 'XGearCCGameMode'` → :2945 CC のタイトル。N-15 は下の判断できない B。
6. **部屋の案内の字（HUD:780-782）**: 手元の cvar（Front()）だけを読む。N-2・N-10 の内。
7. **1 巡目の判-1 の 1・2 番（印のビット 1）= 閉じた**: 陰性ラン（board\gate_seen_front6）= サーバーは印を 14 回付けた（server.log:1316 から）・持ち主の「見られている」の行は 0。この行は状態か印が在る時しか出ない（HUDLook:1590・1670）= 「0 行で合格」を次で支える: サーバーの印 14 回 / 同じ台本の陽性 = 36 行（board\gate_seen_pos_front6）/ 同じランで HUD が描いていた行 = [CC-HUD] 52 行 / 読み = 印の数が 4・3（:1316・:1325）から 4・4（:1358）へ増えている = 入った人の機体も印の対象に入った（ただし 8 機目が人だとは行に書かれていない）。道具の陰性対照（前のラン forma_seen を `--expect 0` で落とす）は CC の申告（役は回していない）。

## 判断できない

**A. N-13: 最後のビルド b_front8 の実走が無い** — 形 A・同じ種・seen のランは全部 b_front6（サーバーのログ 13:17〜13:57 UTC）。その後の `49bac4b..f94e674` は +55 / −9（台本の塊・旗の移動・シェルの枝・HUD の字）。入口の枝（破-1）はその後変わっていない。導線は b_front7 まで（gate_flow_front7）。b_front8 はビルドの印（b_front8.done 23:25:22）だけ。読みでは形 A と同じ種の道に入らない（守っている 2〜5）が、最後の版で回した行は無い。黒い部屋の直しも同じ扱い（網の外）: flow_front7 flow.log は :1710「止めた」から :3259（ロール選択）まで「戻した」が無い = 直す前の姿だけ・直した後の行も枚も無い。要る = `gate_p3a.sh forma front8`（3 / 3）・`det front8`（50 / 50 × 2 比べ）・`flow front8`（「確認部屋の世界が描かれている」の行）。手順（道具 → 監査役 → ゲート）では欠けではなく、次のゲートで取る物。

**B. N-15: 共通の部品（XGearShell.cpp）を変えたのに、PRISMFALL のゲートの前後が無い** — 「指示 7 で PRISMFALL を壊さないが当面外れた」は CC の要約にしか無い（REPORT_beta_cconly.md:182・228・GATES.md:1）。docs/ と *.md を探した範囲で Ric の原文は 0 件。docs/86:270 も変わっていない。1 巡目の「PRISMFALL の道は変わらない」はこの範囲で 1 本崩れた: 道 = PRISMFALL のステージ選択 → CC の盤面（`data/stages.txt`:24-25）→ 確認部屋 → Esc。xgear.CCFront 1（既定）だとステージ選択へ戻らない（Shell:1615-1619）。読み直しは `?game=` を付けない（Shell:1617）= 行き先は盤面の WorldSettings 次第（ハローベイスン = CC のタイトル〔flow_front7:2560 → :2945〕/ ベイスン A〔stages.txt:24〕= 未確認・登録簿の `game=` を付ける ReloadCC〔GM:1932〕と違い上書きに頼っている）。CC でない盤面は名の頭で外れて前の道（Shell:1620）。flow_old（xgear.CCFront 0）では新しい枝を通らない = 前の道具ではこの変化を見られない。要る（どれか 1 つと最後の 2 つ）: Ric の原文か N-15 の書き換え / または pf の 1 本（`XGEAR_GATE_RETIRED_OK=1 bash /c/xgear_tools/gate_job.sh pf 1 <名前>`）/ ベイスン A を `?game=` 無しで読んだ時の `Game class is` の行 / この道の変化が意図どおりかの Ric の一言。

**C. 1 巡目の判-1 の残り（3 番）: ドローンのビット 2 が持ち主に出るか** — 未測定（人の機体へドローンが張り付く台本が無い。b_front6 の形 A では張り付いた相手は bot = CC の申告）。漏れ（N-10）の問いではなく機能の問い（ドローンの Team・bAttached・動きはもともと全員に配られている）。要る = 人の機体へ追尾ドローンを付ける台本と、その形 A の client.log の「見られている 2」か「見られている 3」の行。

## 台帳に足す行

なし（新しい口・複製の変数は 0。台帳の差も 0）。

## 小さい物（妨げにしない）

1. **P5 の宿題: 旗と段がクライアントの世界に残る道** — 窓の旗と段（Flow:12 の GStage）は読み直しをまたいで残る。戻すのは CC の GameMode が在る世界だけ（GM:1591-1599・457）。タイトルから「クライアントとして入る」道を足すと、入った先には GameMode が無い = 世界が黒いまま・段がタイトルのまま、になり得る。今はこの道を通らない（net_run のクライアントは直に繋ぐ = fix_front6 client.log:994-1038）。足すときは入る前に旗と段を戻す所と、形 A に「クライアントの世界が描かれている・段 Off」の行を入れる。
2. **台本の Esc を離す行（GM:712）は届かない** — 0.15 秒の内に読み直しで GameMode が替わる。新しい PC はキーの状態を継がない = 害は無い（flow_front7 の 26 段は全部通っている）。
3. **台本の口 `xgear.CCFlowRig*` は ECVF_Cheat でない** — 前からの物で HANDOFF の P4 の宿題に入っている。cvar はプロセスごと = クライアントがサーバーの物を変えることはできない = 網の害は無い。
4. **部屋の案内の字が離れたクライアントに出た場合** — 字を出す条件（HUD:743 = MaxHP ≤ 0 かつ段 Off）は前と同じで、変わったのは字だけ。離れたクライアントにはシェルが無い = そこで出た時の Esc は効かない。出るかどうかは未確認。
5. **docs/86 §6:183 の U45 の行** — 前の既定のまま（1 巡目の小さい物・この範囲の外）。
6. **手順の外れ（どれも読むだけ・何も変えていない）** — Bash に `cd … &&`・`git -C`・`| tail`・`| grep`・`| cut` を付けた。エンジンの本文（`C:\Program Files\Epic Games\UE_5.7`）を Read / Grep で読んだ。

## 2 巡目への CC の対応

- **A（最後のビルドのラン）→ 回した**: ビルド b_front9（2 巡目の範囲 + B の直し）で 導線 43 / 43（`C:/xgear_tools/board/gate_flow_front9`・確認部屋の世界が描かれている = 明るさ 162.5・直す前の黒い枚 0.1）/ 形 A 3 / 3（`gate_forma_front9`・試合を始めた 1・CC のタイトル 0・bot 28・当たり 68）/ 同じ種 2 つの比べとも 50 / 50（`gate_det_front9`）/ 出荷の構成 ✅ / 盤面 B 12 / 12（最低 89 fps）。
- **B（N-15）→ 直した**: CC の入口の振る舞い（部屋の Esc・リザルトの「タイトルへ」・部屋の案内の字）を「このプロセスで CC のタイトルを出した」時だけに（`XGearShellCCFrontSession()` = `XGearShellSetCCFront()` で立てて下ろさない）= PRISMFALL のタイトルから入った道のうち、この 3 か所（ステージ選択 → CC の盤面の部屋 → Esc = ステージ選択 / リザルトの「タイトルへ」= シェルの正典のタイトル / 部屋の案内の字）は前と同じコードを通る。🔴 前の入口を前と同じにするのは `--field f2` で起動 + `xgear.CCFront 0`（両方 = flow_old と同じ。f2 だけだとロール選択の bot の行・ロール選択の Esc〔→ 試合の用意〕・下の案内が CC の入口の形で混ざる・前の入口の道は今回 1 本も走らせていない）。🔴 この直しは 2 巡目の範囲（..f94e674）の後のコミット = 役は見ていない（3 巡目は回していない）。Ric の原文 = 会話の指示 7（2026-11-24）「docs/91 §8 などの『PRISMFALL を壊さない』は、この判定で当面は外れる（戻すときに直す前提）」（Ric が docs に後でまとめる）。PRISMFALL のゲートは指示 8 どおり回していない = 前の入口の道の実走は無い（読みだけ）。ベイスン A のマップのゲームモードの上書き = 盤面 A のゲートの起動の行（`[CC] mode=CoreConquest … gm=XGearCCGameMode`・`?game=` 無しの -game 起動・2026-11-24 17:05 ✅）。
- **C（ドローンのビット 2）→ 未測定のまま**（人の機体へ追尾ドローンを付ける台本が無い）。
- 小さい物 1（窓の旗と段がクライアントの世界に残る道）= P5 でクライアントとして入る道を足すときの宿題として REPORT と HANDOFF に書いた。5（docs/86 §6:183 の U45 の行）= Ric が docs をまとめるとき。
