# 網の監査 HUD4k（基準 e8c47264 → 作業ツリー・読むだけ）

（監査役 = 記憶の無い新しい役・モデル fable・2026-12-19。返事の本文を CC がそのまま保存した）

## 結論

**判断できない物がある（2 件）・破っている 0 件・軽い指摘 6 件。**
判断できない 2 件はどちらもゲートの結果で埋まる物で、ゲートを回す妨げではありません。「直してから」は無し。

- 差分は渡された patch と作業ツリーで一致（`git diff e8c47264 -- tools/ue/cpp_src` と字まで同じ）。
- 変わったのは .cpp 3 本だけ。ヘッダの変更 0・型の追加 0・口（RPC）と複製の変数の追加 0。

## 道具

- `py -3 -X utf8 tools/net/xgear_net_audit.py` = 全部の行が線の内（24 行・CC のファイル 83・口 5・複製の変数 83）。赤の行 0。
- `py -3 -X utf8 tools/net/xgear_probe_allow.py --recipes` = 許可表 42 行・台本 11 本とも表の外 0・入れてはいけない名前が表に在る 0 個。

## 破っている

無し。

## N-1〜N-17 の判定

| 番号 | 判定 | 根拠 |
|---|---|---|
| N-1 | 守っている | 新しい書き込みは `XGearCCRules.cpp:2830` の `Ek->HP = 1.f` だけ。サーバーだけのクラス（規則）の中・`#if !UE_BUILD_SHIPPING` の内。道具の `n1_server_only_writes` 0 |
| N-2 | 守っている | 機体・HUD から GameMode を読む所は足していない（道具 0）。足したのは GameMode 自身の中 |
| N-3・N-4・N-9 | 関係しない | 運動の刻み・`FCCMoveState`・押し合いに触れていない |
| N-5 | 守っている | `CCKillTestFrom` の起点は `MatchT()`（GameState の時計）で数える。`+= Dt` は無い。`GShotJitWait` はコマの数で、撮る計器の中だけ |
| N-6・N-17 | 関係しない | bot の頭・目・回す役に触れていない（道具の n6・n17 の 5 行とも 0）。`SetDrive`・`PlaceAt` を bot に掛けるのは前からの計器と同じ形・開発の版だけ |
| N-7 | 守っている | Near 2 の枝は台本の `Kill` と `ClientHit` を通らず、撃破は本物の弾の道（当たり → 規則）に任せる |
| N-8・N-12 | 守っている | 口と複製の変数の追加 0。台帳 `data/cc_net_registry.json` の差分 0・道具の突き合わせ 4 行とも 0 |
| N-10・N-16 | 守っている | 配る物を足していない。足したログは `[CC-RULE]`（サーバー）と `[CC-FLOW-RIG]`（1 人の世界）だけ |
| N-11 | 関係しない | 送る物 0 |
| N-13 | 対象なし（証拠は弱い） | 口・複製・運動に触れていない。計器の形 A のランは在る（下の「証拠」）が、起動の引数に 100 ms の遅れを入れる字は無い |
| N-14 | 守っている | `GetFirstPlayerController()->GetLocalPlayer()` を読むのは撮る口 17 の中だけ。撮る口 17 は 1 人の世界でしか始まらない。規則・運動の枝分けではない |
| N-15 | 守っている | `XGearShell`・`XGearLook*`・PRISMFALL のクラスに触れていない |
| U-1 | 関係しない | HUD の部品・材・描く所は変えていない（撮る計器の側だけ）。基準の登録し直しは見ていない |

## 問い (a) 製品の版で道を開けていないか・既定で試合が変わらないか

**開けていない（読みで言える）。**

- `xgear.CCShotJitter`・`xgear.CCShotJitterDF` を読むのは `XGearCCGameMode.cpp:1269`〜`1287` だけ（リポジトリ内の全部の出現を grep で確かめた）。
- その枝は `ShotMode == 17` の中。口 17 が始まるのは `1447` 行だけで、`1445` 行の `GetNetMode() == NM_Standalone` が門。ほかの始まりは `1436`（口 15）と `2413`（口 7〜9）。
- つまり親（リッスン）・専用サーバーでは読まれない。クライアントには GameMode が無い。
- 読む中身は手元の視点の番号 2 つ（`XGearCCShotJitterLast` 127〜140 行）。書くのは `GShotJitWait`・ログ・`probe.txt` の事実 1 行だけ。HP・得点・時計・配る値・網の口への書き込みは無い。
- `xgear.CCKillTestFrom` と Near 2 の枝は `#if !UE_BUILD_SHIPPING` の内 = 測る版にも配る版にもコードが無い。

**既定の値での進み方（2 つに分けて答えます）。**

- 読みで言える事: 既定では試合の状態を書く行が 1 つも増えていない。
  - GameMode: 既定 −1 → `bJitUse` 偽（1269）→ `bJitHold` 偽 → `FlowShot` → `else if (Kk >= Nb)` = 前と同じ枝。エンジンの呼び出しは増えない。
  - Rules（開発の版）: 増えたのは `MatchT()` の読み 1 回（2774）。`MatchT()`（118〜122）→ `GS->Elapsed()`（`XGearCCGameState.h:78`）→ `Now()`（同 73）は const の読みだけ。`CCKillTestFrom` 0 では `KtClock == MatchT()` で、2795・2817 の条件は前と同じ値。しかも `CCKillTest` 既定 0 で枝ごと通らない。
  - Rules（製品の版）: `#if` の外は 1 字も変わっていない。
- 読みで言えない事: 開発の版は `UXGearCCRules::Tick` の本体に行が増えた。コンパイル後の形までは読めない（/fp:fast で同じ種がずれた前例の類）。→「判断できない」の 1。

## 問い (b) `#if` の対応と static

- 対応（`XGearCCRules.cpp`・前処理の行を全部 grep・`#else` と `#elif` は 0 行・入れ子なし）:
  - **89 `#if !UE_BUILD_SHIPPING` ↔ 96 `#endif`** = cvar の宣言（`CCKillTestNear` 92・`CCKillTestFrom` 93〜94・`CCKillTest` 95）。
  - **2770 `#if !UE_BUILD_SHIPPING` ↔ 2842 `#endif`** = `KtClock`・`FromW`・`FromT0`・Near の枝・Near 2 の枝の全部。
  - 足した行はこの 2 つの内に全部在る。外に漏れた行は無い。
- static（`FromW`・`FromT0` = 2777〜2779）:
  - 世界が替わると消す作り（弱い参照の比べ）。前からの `NearW` と同じ形。
  - Rules の代入は `XGearCCGameMode.cpp:1500` の 1 か所だけ（`if (!Rules)` の中・消す代入は 0 件）。つまり Rules は世界ごとに 1 つで、メンバー `bKillTestDone` と static の寿命がそろう。世界をまたぐ困りは見つからない。
  - 専用サーバー: 手元のプレイヤーを読まない（`IsPlayerControlled()` と `InOwnBaseZone()` だけ）。実際のランの行も在る（下の「証拠」）。
  - 残る弱い所は軽い指摘 5・6。

## 問い (c) 許可表と docs/86 §8

- 足した 2 行（`XGearCCProbe.cpp:72`〜`73`・Where 3）は、入れてはいけない名前（道具の DENY）に当たらない。規則の口でもない。
  - 道具は「名指し 18 個」、docs は「17 個」と出る。差は `xgear.CCVfxOldHitGate`（pkg1c で足した物）で、この版の前から。
- **「Cheat の印の口は 8 個」はコードと合う。** 宣言を全部数えた。
  - 同じ行に印: `CCHudMock`（`XGearCCCfg.cpp:488`）・`CCShotBannerAge`（`XGearCCHUDLook.cpp:443`）・`CCShotBobT`（`XGearCCGameMode.cpp:116`）・`CCShotJitter`（121）・`CCShotJitterDF`（124）・`CCShotList`（141）= 6。
  - 次の行に印: `CCShotPair`（142〜143）・`Shell`（`XGearShell.cpp:33`〜`35`）= 2。
  - 証人: 1 行の宣言 21 + 行をまたぐ宣言 19 + 口でない 2 行（`DisableAllScreenMessages`・`ProbeLoad`）= 42 行。残り 32 個の宣言に印は無い。
- docs/86 §8 の足した文とコード:
  - 「読むのは撮る口 17 の中だけ」「既定 −1 = 読まない」「TSR 17 通り・陰 4 通り」= 合う。
  - 「試合の状態には触らない」= 書き込みは無いので合う。ただし待つコマの分だけ、0.0001 倍の世界の時間は進む（最大 150 コマ × 項目・口の前からの性質）。「書かない」の方が正確。
- `XGearCCProbe.cpp:47` の注釈も 8 個で docs と同じ並び。

## 問い (d) 型

足していない。差分の足した行に `UCLASS`・`USTRUCT`・`UENUM`・`UFUNCTION`・`UPROPERTY`・`GENERATED`・`DOREPLIFETIME` は 0 行。ヘッダの変更 0。足したのは普通の static の変数・static の関数・`FAutoConsoleVariableRef`（UObject ではない）だけ。

## 判断できない

1. **N-1 の側（同じ種の試合が 1 ビットも変わらないか）** — 読みでは変わらないが、開発の版の `UXGearCCRules::Tick` と両方の版の `AXGearCCGameMode::Tick` はコンパイルの形が変わりうる。
   要る情報 = 同じ種の試合のゲート（開発の版・既定の値・基準 z3_det_*）の結果。
2. **問い (a) の配る版** — 配る版で Cheat の印の口が置けない事は、エンジンの決まりと前の監査（pkg1）に頼っている。この版の exe の証人は渡されていない。
   要る情報 = HUD4k の exe に対する `tools/net/xgear_pkg_check.py --want-probe 0` と `--want-probe 1` の出力、測る版の `probe.txt` の A 行（42 行）。

## 軽い指摘（結論は変えない・直すなら）

1. **`XGearCCGameMode.cpp:1287` の事実の鍵が `"jitter"` 固定** — `Fact` は同じ鍵を上書きする（`XGearCCProbe.cpp:275`）。ログの無い製品の版では最後の項目の行しか残らず、途中の「そろわなかった」が消える。
   - 再現: `-XGearProbe=` を付けて口 17 を 3 項目以上 + `xgear.CCShotJitter 3` で回し、`probe.txt` の `F|jitter|` が 1 行だけなのを見る。
   - 直し: 鍵を項目ごと（`jitter_<項目の名前>`）にするか、そろわなかった数の鍵を 1 つ足す。事実は 400 行まで。
2. **`XGearCCGameMode.cpp:121` の説明「最大 64 コマ」** がコード（1277 行 = 150）・124 行・REPORT と食い違う。上限の確かめも無い。
   - 再現: `xgear.CCShotJitter 18` で 1 項目 → ログに「待った 150 コマ」「そろわなかった」。
   - 直し: 説明を 150 に。値は一巡の長さで切るか、説明に範囲を書く。
3. **`GShotJitWait`（125 行）を口 17 の頭で消していない** — 待ちの途中で世界が終わると、次の世界の最初の項目の上限が短くなる。直し: 1245 行の `Ph == 0` か `EndPlay`（2745 行）で 0 に。読みだけで、再現はしていない。
4. **`XGearCCRules.cpp:94` の `CCKillTestFrom` だけ Cheat の印が無い**（隣の 92・95 は有る）。`#if` の内なので製品の穴ではない。直し: 印を足す。
5. **`XGearCCRules.cpp:2823` の `Ek` は人も含む「いちばん近い敵」** — 0.3 秒前に置く相手（2804 行）は人を除く。2 人が繋いだ形では、2830 行の HP 1 が置いた機体と別の機体（人の敵）に掛かりうる。
   - 再現: 形 A に敵の側の人をもう 1 人入れ、`[CC-RULE] … HP を 1 にした` の名前と距離を「前 30 m に置いた」の行と比べる。
   - 直し: 置いた機体を覚えて、その機体に掛ける。
6. **起点の決め（2780〜2791 行）** — `InOwnBaseZone()` は盤面が無いと false（`XGearCCPawn.cpp:2417`）= 「出た」と数える。人が 2 人なら、起点は最初に出た人・撃つ役 `Hk` は並びの最後の人で、別の人になりうる。開発の版の計器だけの話。

## 証拠として見た物

- `C:\xgear_tools\hud4k\kb_bullet\net_hand.txt` 1〜2 行 = 専用サーバー（`-server -nullrhi`・`xgear.CCKillTest 3, xgear.CCKillTestFrom 1, xgear.CCKillTestNear 2`）+ クライアント。遅れを入れる引数は無い。
- `C:\xgear_tools\hud4k\kb_bullet\server.log` 1387・1391・1393 行 = `t=26.35 拠点の安全地帯を出た` → `t=29.06 VESPER を前 30 m に置いた` → `t=29.37 VESPER の HP を 1 にした（29 m）`。置いた機体と同じ機体に掛かっている。専用サーバーで動いた行でもある。
- `tools/look/beta/hud4k/REPORT_hud4k.md` §2・§3 = 注釈の指す先は在る。

## 読んでいない所・根拠が弱い所

- エンジンの中身: `ULocalPlayer::CalcSceneView` の副作用、番号の意味（次のコマ = 直前 + 1）、一巡の長さ 17。REPORT の実測に頼っている。
- `NowClient()` と `bClkOwn` を置く所（サーバーでは `GetServerWorldTimeSeconds()` の側を通る前提）。
- bot が居る時に `SetDrive(0, 0, true)`（2831 行）が次の回りで上書きされるか（bot の回す役は読んでいない）。
- `tools/xgear_cc_hudfreeze.py`・`tools/ue/pkg_guard.py` の差分、`ka_script` のログ、クライアントのログ。
- `XGearCCGameMode.cpp:1498` の注釈は「同じ世界の 2 試合目」に触れるが、Rules を作り直す道は GameMode の中に見つからなかった。
- 撮る計器としての正しさ（そろえた枚が本当に 1 通りか）は網の決まりの外で、判定していない。

## 台帳に足す行

無し（口・複製の変数の追加 0）。

## 申告

役の決まりの外の Bash を打ちました（どれも読むだけ・書き込み無し）: `git status --short`、`git diff` の出力を `diff`・`grep`・`tail`・`cat` へ渡すパイプ、`py -3 -X utf8 tools/net/xgear_probe_allow.py --recipes`（依頼文で許された道具）。コード・docs・設定・git の状態は変えていません。UE・ビルド・ゲートは走らせていません。

---

## CC の扱い（2026-12-19）

- 軽い指摘 1〜5 は直した（パッチ `tools/look/beta/hud4k/patches/k5.py`・build_k3）。6 は開発の版の計器だけ・1 人で使う行 = 直さず、説明に書いた。直しは 2 回目の監査（`net_audit_hud4k2.md`）へ戻した。
- 判断できない 1・2 は、ゲート（同じ種 8 本・梱包の中身のゲート (a) の `--want-probe 0 / 1`・測る版の `probe.txt`）の結果で埋める = REPORT_hud4k.md §8。
