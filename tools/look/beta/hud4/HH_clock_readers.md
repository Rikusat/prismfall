# 時計を読む所の一覧（CORE CONQUEST・クライアントの側）

- 読んだ版 = コミット `5510f07d` の XGearCC*（77 ファイル）。行番号はこのコミットの物。
- 作業の木（2026-12-17 15:40 ごろ）は計器の行が足されている = 行がずれる: XGearCCHUD.cpp は 185 行目から +1 ／ XGearCCHUDLook.cpp は 4652 行目から +11・5349 行目（元の番号）から先は +22 ／ XGearCCGameState.h は 73 行目から +2。ほかのファイルは同じ。
- 「HUD4 の経路」の旗 = 既定の口（xgear.CCHud4 1・見え 6）で通ると読んだ行（DrawLookTop → DrawH4Top = XGearCCHUDLook.cpp:1311・DrawGlassFeed → DrawH4Feed = :2770・DrawLookSelf → DrawPartsSelf = :1489）。口を立てる所（SetHud4Live）は追っていない。
- D = 手元のサーバー時計の見積もりが、サーバーより遅れている秒（1.4〜2.7 秒）。手元の `Now()` = サーバーの `Now()` − D。
- 「サーバーだけが走る所」（規則 UXGearCCRules = XGearCCRules.cpp・XGearCCSkills.cpp・XGearCCCombat.cpp / bot / GameMode）は表 1 に入れていない。表 2 の「書く所」に使った。
- 親・1 人の世界では D = 0。下の影響は、専用サーバー + クライアントの時だけ出る。
- 影響の欄は式の向きから書いた。実機では測っていない（未測定）。

## 0. まとめ

- 数は「表の行」の数（1 行 = 1 つの見え・音・予測。1 行に時計の読みが何か所か入る事がある）。
- 🔴 プレイヤーに見える・聞こえる・予測に入る物で、遅れの影響がある = **83 件**（表 1b。長く出る 32・遅れる 32・その他 19）。うち HUD4 の経路 15 件・運動と当たりに入る 4 件。
- 手で読んだ読み手（表 1）= 196 件。影響あり 97 件（上の 83 + 時計の定義 3 + 試しの台本 11）・ほぼ影響なし 37・影響なし 47・ログだけ 15。
- 機械的に拾った残りの行（付表）= 207 行。全部 手元の時計どうし か ログ・計器 = 遅れの影響なし。
- 🔴 運動・当たりに入る読み手 = 20 件（表 1 の旗。うち影響あり 4・試しの台本 6）。

### 時計ごとの数

| 時計 | 表 1（件） | うち影響あり | 付表（行） |
|---|---|---|---|
| G->Now()（配られたサーバー時計） | 143 | 95 | 7 |
| World->GetTimeSeconds()（手元の世界の時計） | 22 | 0 | 98 |
| 実時間（GetRealTimeSeconds / FPlatformTime） | 13 | 0 | 80 |
| 出来事で始めた手元のタイマー（DeltaSeconds） | 4 | 0 | 6 |
| その他 | 14 | 2 | 16 |
| 合計 | 196 | 97 | 207 |

## 0b. 読んで気になった事

式の向きから読んだ事。実機では確かめていない（未測定）。

1. 🔴 **結晶の壁の当たりが D 秒 遅れて入る**（XGearCCWall.cpp:426・531）。サーバーではもう固い壁を、手元の予測は抜ける = 戻される。先行分（NetLeadSec）は引いてあるが、D の方が大きい。壁の寿命は 8 秒。
2. 🔴 **追い風の道が運動に入るのが遅れる**（XGearCCPawn.cpp:3168）。窓は「StartTime − 0.5 秒から」。サーバーは置いてから 0.25 秒で効かせる。手元は 最大 D − 0.5 − 先行分 秒の間、道なしで踏む（道の長さは 6 秒）。入った後の入り切りは刻みの時計なので合う。
3. 🔴 **可動橋が D 秒 遅れて倒れる**（XGearCCBoardView.cpp:301）。葉の当たりも遅れる。倒れ切った音・軋みも同じだけ遅れる。知らせの行と「倒れる」の音は値で届くので先に出る。
4. **進む壁の見えが D 秒 遅れて動き出す**（XGearCCWall.cpp:298）。進みは 1.6 秒で終わる = D が 1.6 秒より大きいと、サーバーで止まった後に手元で動き出す。押しの予測は刻みの時計（正しい）= 見えない壁に押される形になる。
5. **刻みの時計そのものは守られている**。自機の ClkStep は、予測を始める時と復帰・置き直しの時に正解（NetOwn.ClkStep）から置く（SnapToNet → CCApplyNet = XGearCCMovement.cpp:918・1125）。その後は 1 ずつ進め、照合で合わせる（:1464・1197-1203）。手元の時計（ClkNowS = XGearCCPawn.cpp:3162）から作るのは、予測を始めた時に正解がまだ 0 だった時だけ。ResetNet を自機で呼ぶのは予測の始めの 1 回（XGearCCPawn.cpp:2681）。
6. **出撃の 3・2・1 の声が切れる**（XGearCCHUD.cpp:1857-1863）。各数が D 秒 遅れる。相が先に試合へ替わるので、残りの数は鳴らない。大きな数字（:1315）も「1」まで行かない。
7. **撃破の列はサーバーが時刻で消さない**（XGearCCRules.cpp:427 = 6 行を越えた分だけ）。8 秒で消すのは手元の時計だけ = 4 種の見え全部が 8 + D 秒。
8. 🔴 **依頼の文と式が合わない所 = 撃破の印（3 秒）**。依頼は「印が D 秒 長く残る」。コードの 3 秒は行を選ぶ窓（XGearCCHUD.cpp:851・957）で、描く条件は別に在る。相手の位置の印 = 年齢 Kt が 0〜1.8 秒（:852）かつ 手元の KillFlashT（2.5 秒）が残っている間（:844）。年齢は −D から始まる = 式の上では「D 秒 遅れて出て、2.5 秒の所で切れる」（D >= 2.5 秒なら出ない）。式から「長く残る」と読めるのは撃破の列（8 + D 秒）だけ。HUD4 の中央の「名前 撃破」（DrawH4KillNotice = XGearCCHUDLook.cpp:5128-5176）は実時間 2 秒 = 遅れない。実機で印が長く残って見えるなら、読み違いか別の経路 = 未確認。
9. **HUD3 の「倒した敵の印」は D > 1.5 秒で出ない**（XGearCCHUDLook.cpp:3925-3926 = 手元の Now と行の時刻の差 <= 1.5 秒）。HUD4 は既定で行どうしの比べに直してある（:5321）= 影響なし。
10. **寿命で消えた天蓋が「割れた」効果になる**（XGearCCCombatView2.cpp:144）。**壁が寿命で消えた音は鳴らない**（XGearCCSoundWorld.cpp:178・D > 0.3 秒）。どちらも「消えた時の手元の時計 = 終わり − D」のため。
11. **レイ・衛星攻撃の着弾の見えと音が D 秒 遅れる**（XGearCCCombatView3.cpp:102・XGearCCCombatView6.cpp:1042・XGearCCSoundWorld.cpp:130）。ダメージは正しい時刻。予告の締まる輪（XGearCCCombatView7.cpp:144）は閉じる前に着弾する。
12. **消え際の薄れは、ほとんど出ていない**（区画・印・天蓋）。「終わり − Now」で薄れる式は、薄れる前にサーバーが物を消す。
13. **試合の時計は終了の瞬間に D 秒 跳ぶ**。Elapsed() は終了後、サーバーの時刻どうしの差へ切り替わる（XGearCCGameState.h:73）。開始から D 秒は 0 のまま動かない。
14. **残り秒の「全体」も D 大きく覚える**（LookRespawnTot・LookCdTotal）。数字は D 大きい。輪の満ちは 残り ÷ 全体 = 復帰の時に D ÷（全体 + D）だけ残る（回り切らない）。
15. **作戦会議の残り秒はサーバーの時刻を使っていない**（XGearCCMeet.cpp:37-41 = 手元の実時間 + 60 秒）。遅れの影響は無い。人どうしで合っているかは未確認。
16. `AXGearCCPlayerState::RespawnAtTime` は書く所も読む所も 0 = 使っていない欄。
17. **見えの経路の既定は追っていない**。CombatView・CombatView3・5・6・7 のどれが既定で走るか（xgear.CCFxSet などの口）は未確認。表 1 は全部の経路を並べた。
18. 🔴 **作業の木の計器の行（コミット前）**: XGearCCHUDLook.cpp の 5360〜5370 行（作業の木の番号）の計器の塊が、`else if (Me->bDead) {…}` と次の `else {…}` の間に入っている = `else` が if から離れる（このままではビルドが通らない形に読める）。読んだだけで、触っていない。

## 1b. 影響のある物だけ（プレイヤーに見える・聞こえる物）

| 影響 | 見える物 | 場所 |
|---|---|---|
| D 秒 長く出る | 試合の残り時間 m:ss（前の見え = 字だけ） | XGearCCHUD.cpp:296, 300 |
| D 秒 長く出る | 「終盤まで m:ss」（前の見え） | XGearCCHUD.cpp:314-315 |
| D 秒 長く出る | スキルの再使用の残り秒（前の見え = 字） | XGearCCHUD.cpp:457 |
| D 秒 長く出る | 出撃の秒読みの大きな数字 | XGearCCHUD.cpp:1315-1316 |
| D 秒 長く出る | 再使用中に Q / E を押した時の「使えない」音と枠の閃き | XGearCCHUD.cpp:1682, 1694-1697 |
| D 秒 長く出る | 撃破の列（前の見え・右上・8 秒） | XGearCCHUD.cpp:1957, 1978-1981 |
| D 秒 長く出る | 試合の残り時間（一覧の見え） | XGearCCHUDLook.cpp:1319, 1323 |
| D 秒 長く出る | 「終盤まで m:ss」（一覧の見え） | XGearCCHUDLook.cpp:1357, 1364 |
| D 秒 長く出る | スキルの再使用の残り秒（一覧の見え） | XGearCCHUDLook.cpp:1494, 1610 |
| D 秒 長く出る | 状態の残り秒（麻痺・封印・破甲） | XGearCCHUDLook.cpp:1654-1660 |
| D 秒 長く出る | 倒された時の帯「復帰まで N 秒」（一覧の見え） | XGearCCHUDLook.cpp:1705, 1712 |
| D 秒 長く出る | 試合の残り時間（部品の見え） | XGearCCHUDLook.cpp:2011, 2045 |
| D 秒 長く出る | 「終盤まで m:ss」（部品の見え） | XGearCCHUDLook.cpp:2068, 2075 |
| D 秒 長く出る | ジャマーの 4 枠目「透明になれない」残り秒 | XGearCCHUDLook.cpp:2224 |
| D 秒 長く出る | スキルの再使用の残り秒・輪の満ち・明けた時の閃き（HUD3 / HUD4 もこの枠を通る） | XGearCCHUDLook.cpp:2267-2279 |
| D 秒 長く出る | 状態の残り秒（麻痺・封印・破甲の札と輪） | XGearCCHUDLook.cpp:2399-2417 |
| D 秒 長く出る | 倒された時の板「復帰まで N 秒」（部品・ガラスの見え）と HUD3 の輪へ渡す残り RemR | XGearCCHUDLook.cpp:2484, 2491-2492 |
| D 秒 長く出る | 試合の残り時間（ガラスの見え） | XGearCCHUDLook.cpp:2601, 2627 |
| D 秒 長く出る | 「終盤まで m:ss」（ガラスの見え） | XGearCCHUDLook.cpp:2655-2660 |
| D 秒 長く出る | 撃破の列（ガラスの見え・8 秒） | XGearCCHUDLook.cpp:2774, 2777 |
| D 秒 長く出る | 試合の残り時間（お手本の見え） | XGearCCHUDLook.cpp:2917, 2948 |
| D 秒 長く出る | 「終盤まで m:ss」（お手本の見え） | XGearCCHUDLook.cpp:3041-3046 |
| D 秒 長く出る | 試合の残り時間（HUD3） | XGearCCHUDLook.cpp:3481, 3492 |
| D 秒 長く出る | 「終盤まで m:ss」（HUD3） | XGearCCHUDLook.cpp:3538-3542 |
| D 秒 長く出る | キルログ（HUD3・8 秒） | XGearCCHUDLook.cpp:3642, 3645 |
| D 秒 長く出る | 復帰の輪の満ちと大きな数字（HUD3） | XGearCCHUDLook.cpp:3873-3876, 3971 |
| D 秒 長く出る | 試合の残り時間（HUD4） | XGearCCHUDLook.cpp:3994, 4011 |
| D 秒 長く出る | 撃破の札（HUD4・味方の列の下・8 秒） | XGearCCHUDLook.cpp:4632, 4647-4650 |
| D 秒 長く出る | 復帰までの残り秒（HUD4 の輪・大きな数字・小数） | XGearCCHUDLook.cpp:5348 |
| D 秒 長く出る | ゲートインパクトの後の「制圧 × 2」の光（6 秒） | XGearCCCombatView6.cpp:1006, 1084-1094 |
| D 秒 長く出る | ジャマーの「透明になれない 3 秒」の縮む輪 | XGearCCCombatView6.cpp:1459-1461 |
| D 秒 長く出る | 回復フィールドの残りの秒（光の糸が 1 本ずつ消える） | XGearCCCombatView7.cpp:75 |
| D 秒 遅れる | 知らせの行「終盤まで 20 秒 — 可動橋が倒れる」 | XGearCCHUD.cpp:343 |
| D 秒 遅れる | 終盤の 20 秒前の警告の音 | XGearCCHUD.cpp:1837 |
| D 秒 遅れる | 出来事の帯「終盤の暗闇」（HUD4） | XGearCCHUD.cpp:1848 |
| D 秒 遅れる | 「残り 1 分」の声 | XGearCCHUD.cpp:1881-1882 |
| D 秒 遅れる | サポートの 4 枠目（道）が「使える」明るさ | XGearCCHUDLook.cpp:2226 |
| D 秒 遅れる | 進む壁の位置の見え（アクタを置く所 = WaveDistAt(Now)） | XGearCCWall.cpp:85-90, 282, 298-302 |
| D 秒 遅れる（🔴 運動） | 結晶の壁の当たりの入り切り（固まる 〜 崩れる） | XGearCCWall.cpp:284-291, 426, 531 |
| D 秒 遅れる | 結晶の壁が生える見え（下から伸びる 0.6 秒） | XGearCCWall.cpp:427, 508, 543 |
| D 秒 遅れる | 結晶の壁の材の相（進む・止まった・固まった） | XGearCCWall.cpp:497, 518 |
| D 秒 遅れる（🔴 運動） | 可動橋の倒れる角（葉の見えと当たり）= 倒れ始めてからの秒 | XGearCCBoardView.cpp:299-301 |
| D 秒 遅れる | 夜の係数（空・灯の暗さ） | XGearCCBoardView.cpp:2752 |
| D 秒 遅れる | 空の流れの時刻（朝 → 夕暮れ → 夜） | XGearCCBoardView.cpp:3109 |
| D 秒 遅れる | 終盤の暗闇と稲光の時計 | XGearCCBoardView.cpp:3523-3529 |
| D 秒 遅れる | 倒れる橋の床の印（終盤の 20 秒前から） | XGearCCCombatView.cpp:397-403 |
| D 秒 遅れる | サテライトレイの着弾の光（前の見え） | XGearCCCombatView.cpp:496-513 |
| D 秒 遅れる | 区画の床の線（終わった区画を描かない）・道が効いている見え | XGearCCCombatView.cpp:719, 755 |
| D 秒 遅れる | レイ・衛星攻撃の前触れの進み（着弾が近いほど明るい・締まる） | XGearCCCombatView.cpp:785-794, 897, 915 |
| D 秒 遅れる | 結晶の壁の縁・稜の線が伸びる見え | XGearCCCombatView.cpp:1063-1066, 1112-1120 |
| D 秒 遅れる | レイの着弾の効果と画面の揺れ | XGearCCCombatView3.cpp:72, 100-106 |
| D 秒 遅れる | サテライトレイの前触れの進み | XGearCCCombatView5.cpp:334 |
| D 秒 遅れる | 追い風の道が「効いている」見え | XGearCCCombatView5.cpp:356 |
| D 秒 遅れる | 追い風の道: 溜めの見え → 効いている見え | XGearCCCombatView6.cpp:911, 922-930 |
| D 秒 遅れる | レイが当たった相手の閃き | XGearCCCombatView6.cpp:1036-1048 |
| D 秒 遅れる | アーマーブレイクの構えの窓（6 秒・自機の前の光） | XGearCCCombatView6.cpp:1357-1361 |
| D 秒 遅れる | 衛星攻撃の予告の締まる輪（あと何秒かを形で読む） | XGearCCCombatView7.cpp:143-144 |
| D 秒 遅れる | 加速パネルが「踏める」見え（置いてから 0.3 秒） | XGearCCCombatView7.cpp:166 |
| D 秒 遅れる | 音の時刻帯（朝・夕暮れ・夜） | XGearCCSound.cpp:1049-1056 |
| D 秒 遅れる | 撃破の声の時刻帯 | XGearCCSound.cpp:1764-1771 |
| D 秒 遅れる | レイ・衛星攻撃の着弾の音 | XGearCCSoundWorld.cpp:128-132 |
| D 秒 遅れる | 壁が固まった音 | XGearCCSoundWorld.cpp:158-161 |
| D 秒 遅れる | 可動橋が倒れ切った音・軋み | XGearCCSoundWorld.cpp:202-226 |
| D 秒 遅れる | 可動橋が倒れている間の塵と火花・倒れ切った瞬間の塵 | XGearCCCombatView4.cpp:200-232 |
| その他（影響あり） | 倒した相手の位置の「撃破」の印（1.8 秒・LookIsList() = GL の在る見え全部で通る） | XGearCCHUD.cpp:844-852, 858-864, 878-881 |
| その他（影響あり） | 出撃の秒読みの声と音（3・2・1・0） | XGearCCHUD.cpp:1857-1865 |
| その他（影響あり） | 自分を倒した敵のロールの印（HUD3 の輪の上） | XGearCCHUDLook.cpp:3918-3926 |
| その他（影響あり） | 残り 5.00 秒からの演出（輪を回る光・小数 2 桁・数の跳ね） | XGearCCHUDLook.cpp:5352-5361, 5440-5528 |
| その他（影響あり）（🔴 運動） | 敵のアンカーフィールドの減速とブースト不可を運動へ入れる（終わりの門） | XGearCCPawn.cpp:3127-3130 |
| その他（影響あり）（🔴 運動） | 追い風の道を運動へ入れる窓（StartTime − 0.5 〜 EndTime + 0.5） | XGearCCPawn.cpp:3165-3168, 3180-3181 |
| その他（影響あり） | 衝撃の輪の広がり（0.45 秒）・区画の消え際（0.5 秒） | XGearCCCombatView.cpp:828, 893, 896 |
| その他（影響あり） | 壁の節が割れた効果（固まった後だけ出す） | XGearCCCombatView2.cpp:114, 122 |
| その他（影響あり） | 天蓋が割れた効果（寿命の 0.2 秒より前に消えた = 割れた） | XGearCCCombatView2.cpp:134-146 |
| その他（影響あり） | 区画の見えの消え際（0.4 秒で薄れる） | XGearCCCombatView5.cpp:271-275, 294 |
| その他（影響あり） | 衝撃・妨害の波の輪の広がり（0.45 秒） | XGearCCCombatView5.cpp:346 |
| その他（影響あり） | 追い風の道: 終わる 0.7 秒前の縁の瞬き | XGearCCCombatView6.cpp:934-935 |
| その他（影響あり） | 進む壁の外の節が落ちる効果（固まる前だけ） | XGearCCCombatView6.cpp:1273 |
| その他（影響あり） | 壁越しの敵の写し（印の間）と消え際（0.4 秒） | XGearCCCombatView6.cpp:1591-1596 |
| その他（影響あり） | 区画の見えの消え際（0.4 秒） | XGearCCCombatView7.cpp:39-43, 63 |
| その他（影響あり） | 天蓋の濃さ（残り 1 秒で薄れる） | XGearCCCombatView7.cpp:105 |
| その他（影響あり） | 天蓋の消え際（0.5 秒） | XGearCCCombatView7.cpp:126 |
| その他（影響あり） | レイの予告の音の頭出し（遅れて届いた分だけ途中から） | XGearCCSoundWorld.cpp:120 |
| その他（影響あり） | 壁が寿命で消えた音（終わり − 0.3 秒より後に消えた時） | XGearCCSoundWorld.cpp:177-178 |

## 1. 表 1: クライアントの側で時刻を見え・音・予測に変える所

列: 場所 ｜ 関数 ｜ プレイヤーに見える物 ｜ 読む時計 ｜ 比べる相手 ｜ 手元の時計が D 秒 遅れた時 ｜ 補足


### XGearCCGameState.h

| 場所 | 関数 | 見える物 | 時計 | 比べる相手 | 遅れの影響 | 補足 |
|---|---|---|---|---|---|---|
| XGearCCGameState.h:72 | AXGearCCGameState::Now | （時計の定義）手元では「サーバー時計の見積もり」 | G->Now()（配られたサーバー時計） | — | その他（影響あり） | ここが遅れの入口。下の N の行は全部この値を読む。親・1 人の世界では D = 0 |
| XGearCCGameState.h:73 | AXGearCCGameState::Elapsed | （時計の定義）試合の頭からの秒 | G->Now()（配られたサーバー時計） | GameState::MatchStartTime（規則 StartPlaying = XGearCCRules.cpp:218） ／ 終了後は EndedTime − MatchStartTime（どちらもサーバーの時刻） | その他（影響あり） | 試合中は D 秒 小さい（0 で止まる = 開始から D 秒は 0 のまま）。終了が届くと正しい値へ D 秒 跳ぶ |
| XGearCCGameState.h:74 | AXGearCCGameState::Remaining | （時計の定義）試合の残り秒 | G->Now()（配られたサーバー時計） | MatchLengthSec − Elapsed() | D 秒 長く出る | 試合中は D 秒 大きい |

### XGearCCHUD.cpp

| 場所 | 関数 | 見える物 | 時計 | 比べる相手 | 遅れの影響 | 補足 |
|---|---|---|---|---|---|---|
| XGearCCHUD.cpp:147-151 | XGearCCHudBarrageTarget | 衛星攻撃の「対象が居るか」（奥の手の枠の暗さ・使えない音の元） | G->Now()（配られたサーバー時計） | TeamState::Marks[].EndTime（味方だけ・ServerMark ← XGearCCSkills.cpp:555・1724・2154） | ほぼ影響なし | 時計は呼ぶ側が渡す（XGearCCHUD.cpp:1691・XGearCCHUDLook.cpp:2197）。サーバーが印を消す（ServerPrune = XGearCCSkills.cpp:1800）= 正しい時刻に消える。手元の時計では切れない |
| XGearCCHUD.cpp:296, 300 | AXGearCCHUD::DrawHUD | 試合の残り時間 m:ss（前の見え = 字だけ） | G->Now()（配られたサーバー時計） | Remaining() ← GameState::MatchStartTime（規則 StartPlaying = XGearCCRules.cpp:218） | D 秒 長く出る | 開始から D 秒は動かない。終了で D 秒 跳ぶ |
| XGearCCHUD.cpp:314-315 | AXGearCCHUD::DrawHUD | 「終盤まで m:ss」（前の見え） | G->Now()（配られたサーバー時計） | EndgameAtSec − Elapsed() | D 秒 長く出る | 相が終盤に替わると消える = 残り 約 D 秒のまま切れる |
| XGearCCHUD.cpp:325 | AXGearCCHUD::DrawHUD | [CC-EVENT] の t= | G->Now()（配られたサーバー時計） | Elapsed() | ログ・計器だけ |  |
| XGearCCHUD.cpp:343 | AXGearCCHUD::DrawHUD | 知らせの行「終盤まで 20 秒 — 可動橋が倒れる」 | G->Now()（配られたサーバー時計） | Elapsed() >= EndgameAtSec − 20 | D 秒 遅れる | 出た時、実際は残り 20 − D 秒 |
| XGearCCHUD.cpp:370 | AXGearCCHUD::DrawHUD | 知らせの行 1 つの長さ（2.5 秒） | 出来事で始めた手元のタイマー（DeltaSeconds） | 手元で積んだ時からの秒 | 影響なし |  |
| XGearCCHUD.cpp:457 | AXGearCCHUD::DrawHUD | スキルの再使用の残り秒（前の見え = 字） | G->Now()（配られたサーバー時計） | Pawn::NetSkill.ReadyQ / ReadyE（持ち主だけ・XGearCCSkills.cpp:2539-2544） | D 秒 長く出る |  |
| XGearCCHUD.cpp:503 | AXGearCCHUD::DrawHUD | 印の付いた敵の名札・HP の棒を壁越しに出すか（IsMarked） | G->Now()（配られたサーバー時計） | TeamState::Marks[].EndTime（味方だけ・ServerMark ← XGearCCSkills.cpp:555・1724・2154） | ほぼ影響なし | サーバーが印を消す（ServerPrune = XGearCCSkills.cpp:1800）= 正しい時刻に消える。HUD4 の経路 |
| XGearCCHUD.cpp:746 | AXGearCCHUD::DrawHUD | 印の付いた敵の HP の棒の値（MarkHP） | G->Now()（配られたサーバー時計） | TeamState::Marks[].EndTime（味方だけ・ServerMark ← XGearCCSkills.cpp:555・1724・2154） | ほぼ影響なし | サーバーが印を消す（ServerPrune = XGearCCSkills.cpp:1800）= 正しい時刻に消える。HUD4 の経路 |
| XGearCCHUD.cpp:844-852, 858-864, 878-881 | AXGearCCHUD::DrawHUD | 倒した相手の位置の「撃破」の印（1.8 秒・LookIsList() = GL の在る見え全部で通る） | G->Now()（配られたサーバー時計） | GameState::KillFeed[].Time（規則 Kill = XGearCCRules.cpp:425） と 手元の Pawn::KillFlashT（2.5 秒） | その他（影響あり） | 851 の「3 秒」は行を選ぶ窓。描くのは年齢 Kt = Now − Time が 0〜1.8 秒の間（852）かつ KillFlashT > 0（844・口 xgear.CCHudKillMarkAny 0 の時）。Kt は −D から始まる = D 秒 遅れて出る。D >= 2.5 秒なら出ない。位置と見通しを控えるのも最初に描くフレーム（858-864）= D 秒 後。🔴 依頼の文（印が D 長く残る）と式が合わない = 0b の 8。HUD4 の経路 |
| XGearCCHUD.cpp:953-968 | AXGearCCHUD::DrawHUD | 中央下の「撃破 名前」の板（HUD3 / HUD4 では出さない = 962）の名前探し（3 秒の窓） | G->Now()（配られたサーバー時計） | GameState::KillFeed[].Time（規則 Kill = XGearCCRules.cpp:425） | ほぼ影響なし | 窓が D 秒 長いだけ。板が出ている長さは手元の KillFlashT（2.5 秒） |
| XGearCCHUD.cpp:1315-1316 | AXGearCCHUD::DrawFlowOverlay | 出撃の秒読みの大きな数字 | G->Now()（配られたサーバー時計） | GameState::PreEndTime（規則 Begin = XGearCCRules.cpp:191-192） | D 秒 長く出る | 数字が D 大きい。相が試合に替わると消える = 「1」まで数えずに切れる。HUD4 の経路 |
| XGearCCHUD.cpp:1454-1555 | AXGearCCHUD::TickSounds | 当たりの音・被弾の音・撃破の音の間引き（0.06〜0.6 秒の窓） | World->GetTimeSeconds()（手元の世界の時計） | 手元で控えた時刻（SndHitT・SndHurtT・SndKillSeqT など） | 影響なし | HUD4 の経路 |
| XGearCCHUD.cpp:1491 | AXGearCCHUD::TickSounds | 当たりの音を相手の位置から鳴らす窓（0.3 秒） | World->GetTimeSeconds()（手元の世界の時計） | Pawn::LastHitPosT（知らせが届いた手元の時刻 = XGearCCPawn.cpp:2551） | 影響なし | HUD4 の経路 |
| XGearCCHUD.cpp:1564-1587 | AXGearCCHUD::TickSounds | チームの連続の撃破の声の待ち（0.5〜1.0 秒） | World->GetTimeSeconds()（手元の世界の時計） | 手元で控えた時刻（SndKcOwnPendT・SndKcSelfT） | 影響なし | HUD4 の経路 |
| XGearCCHUD.cpp:1627, 1649 | AXGearCCHUD::TickSounds | 前の音のサテライトレイの着弾の音（押してから 1.5 秒） | World->GetTimeSeconds()（手元の世界の時計） | 手元で控えた時刻 SndRayAt | 影響なし | 前の音（口 0）だけ |
| XGearCCHUD.cpp:1682, 1691 | AXGearCCHUD::TickSounds | 奥の手を押した時の「使えない」音（衛星攻撃の対象なし） | G->Now()（配られたサーバー時計） | TeamState::Marks[].EndTime（味方だけ・ServerMark ← XGearCCSkills.cpp:555・1724・2154） | ほぼ影響なし | サーバーが印を消す（ServerPrune = XGearCCSkills.cpp:1800）= 正しい時刻に消える。HUD4 の経路 |
| XGearCCHUD.cpp:1682, 1694-1697 | AXGearCCHUD::TickSounds | 再使用中に Q / E を押した時の「使えない」音と枠の閃き | G->Now()（配られたサーバー時計） | Pawn::NetSkill.ReadyQ / ReadyE（持ち主だけ・XGearCCSkills.cpp:2539-2544） | D 秒 長く出る | 再使用が明けてから D 秒の間も「使えない」と読む。0.15〜0.35 秒待ってサーバーの「使った」が届けば鳴らさない = 届くのが遅いと、使えたのに鳴る。HUD4 の経路 |
| XGearCCHUD.cpp:1697-1746 | AXGearCCHUD::TickSounds | 「使えない」音を出すまでの待ち・置けない Q の確かめの待ち | World->GetTimeSeconds()（手元の世界の時計） | 手元で控えた時刻（SndDenyAt・PanChkAt） | 影響なし | HUD4 の経路 |
| XGearCCHUD.cpp:1754-1755 | AXGearCCHUD::TickSounds | ブーストの音の間引き | World->GetTimeSeconds()（手元の世界の時計） | 手元で控えた時刻 | 影響なし | HUD4 の経路 |
| XGearCCHUD.cpp:1837 | AXGearCCHUD::TickSounds | 終盤の 20 秒前の警告の音 | G->Now()（配られたサーバー時計） | Elapsed() >= EndgameAtSec − 20 | D 秒 遅れる | HUD4 の経路 |
| XGearCCHUD.cpp:1848 | AXGearCCHUD::TickSounds | 出来事の帯「終盤の暗闇」（HUD4） | G->Now()（配られたサーバー時計） | Elapsed() >= XGearCCDark::StartTEff() | D 秒 遅れる | HUD4 の経路 |
| XGearCCHUD.cpp:1857-1865 | AXGearCCHUD::TickSounds | 出撃の秒読みの声と音（3・2・1・0） | G->Now()（配られたサーバー時計） | GameState::PreEndTime（規則 Begin = XGearCCRules.cpp:191-192） | その他（影響あり） | 各数が D 秒 遅れて鳴る。相が先に替わる = 残りの数は鳴らない。0 の合図は相の変わり目で鳴る（1868-1873）。HUD4 の経路 |
| XGearCCHUD.cpp:1881-1882 | AXGearCCHUD::TickSounds | 「残り 1 分」の声 | G->Now()（配られたサーバー時計） | MatchLengthSec − Elapsed() | D 秒 遅れる | HUD4 の経路 |
| XGearCCHUD.cpp:1892, 1896 | AXGearCCHUD::TickSounds | 試合の終わりの音の数え（2.5 秒後） | World->GetTimeSeconds()（手元の世界の時計） | 手元で控えた時刻 | ログ・計器だけ |  |
| XGearCCHUD.cpp:1957, 1978-1981 | AXGearCCHUD::DrawMatchExtras | 撃破の列（前の見え・右上・8 秒） | G->Now()（配られたサーバー時計） | GameState::KillFeed[].Time（規則 Kill = XGearCCRules.cpp:425） | D 秒 長く出る | サーバーは行を時刻で消さない（6 行まで残す）= 消えるのは手元の時計だけ |
| XGearCCHUD.cpp:2031-2053 | AXGearCCHUD::DrawMatchExtras | 被弾の向きの弧（1.0 / 1.5 秒） | World->GetTimeSeconds()（手元の世界の時計） | 手元で控えた時刻 HitDirT（HitFrom.Serial が変わった時） | 影響なし | HUD4 の経路 |

### XGearCCHUDLook.cpp

| 場所 | 関数 | 見える物 | 時計 | 比べる相手 | 遅れの影響 | 補足 |
|---|---|---|---|---|---|---|
| XGearCCHUDLook.cpp:1319, 1323 | AXGearCCHUD::DrawLookTop | 試合の残り時間（一覧の見え） | G->Now()（配られたサーバー時計） | Remaining() ← GameState::MatchStartTime（規則 StartPlaying = XGearCCRules.cpp:218） | D 秒 長く出る |  |
| XGearCCHUDLook.cpp:1357, 1364 | AXGearCCHUD::DrawLookTop | 「終盤まで m:ss」（一覧の見え） | G->Now()（配られたサーバー時計） | EndgameAtSec − Elapsed() | D 秒 長く出る | 相が替わると消える |
| XGearCCHUDLook.cpp:1371, 1381-1425 | AXGearCCHUD::DrawLookTop | 区切りの帯（試合開始・終盤・延長・決着）3 秒 | World->GetTimeSeconds()（手元の世界の時計） | 手元で控えた時刻 LookBannerT（相が替わったのを見た時） | 影響なし | 相（Phase）は値で届く = 正しい時刻 |
| XGearCCHUDLook.cpp:1378 | AXGearCCHUD::DrawLookTop | [CC-HUD] 区切りの帯の t= | G->Now()（配られたサーバー時計） | Elapsed() | ログ・計器だけ |  |
| XGearCCHUDLook.cpp:1494, 1610 | AXGearCCHUD::DrawLookSelf | スキルの再使用の残り秒（一覧の見え） | G->Now()（配られたサーバー時計） | Pawn::NetSkill.ReadyQ / ReadyE（持ち主だけ・XGearCCSkills.cpp:2539-2544） | D 秒 長く出る | 明けた時の閃き（1616-1623）も D 秒 遅れる |
| XGearCCHUDLook.cpp:1654-1660 | AXGearCCHUD::DrawLookSelf | 状態の残り秒（麻痺・封印・破甲） | G->Now()（配られたサーバー時計） | Pawn::NetSkill.StunUntil / SealUntil / BreakUntil（持ち主だけ・XGearCCSkills.cpp:2488-2492） | D 秒 長く出る | 行は StatusBits（全員に配る旗）の間だけ出る = 解けた瞬間、残り 約 D 秒のまま消える |
| XGearCCHUDLook.cpp:1699 | AXGearCCHUD::DrawLookSelf | [CC-HUD] 状態の残り | G->Now()（配られたサーバー時計） | Pawn::NetSkill.StunUntil / SealUntil / BreakUntil（持ち主だけ・XGearCCSkills.cpp:2488-2492） | ログ・計器だけ |  |
| XGearCCHUDLook.cpp:1705, 1712 | AXGearCCHUD::DrawLookSelf | 倒された時の帯「復帰まで N 秒」（一覧の見え） | G->Now()（配られたサーバー時計） | Pawn::NetSkill.RespawnAt（持ち主だけ・XGearCCSkills.cpp:2495） | D 秒 長く出る | 復帰（bDead が消える）で帯が消える = 残り 約 D 秒のまま復帰 |
| XGearCCHUDLook.cpp:1710 | AXGearCCHUD::DrawLookSelf | 倒した相手の名前探し（20 秒の窓） | G->Now()（配られたサーバー時計） | GameState::KillFeed[].Time（規則 Kill = XGearCCRules.cpp:425） | ほぼ影響なし | 窓が D 秒 長いだけ |
| XGearCCHUDLook.cpp:1732 | AXGearCCHUD::DrawLookSelf | [CC-HUD] 倒された時の帯 | G->Now()（配られたサーバー時計） | Pawn::NetSkill.RespawnAt（持ち主だけ・XGearCCSkills.cpp:2495） | ログ・計器だけ |  |
| XGearCCHUDLook.cpp:2011, 2045 | AXGearCCHUD::DrawPartsTop | 試合の残り時間（部品の見え） | G->Now()（配られたサーバー時計） | Remaining() ← GameState::MatchStartTime（規則 StartPlaying = XGearCCRules.cpp:218） | D 秒 長く出る |  |
| XGearCCHUDLook.cpp:2068, 2075 | AXGearCCHUD::DrawPartsTop | 「終盤まで m:ss」（部品の見え） | G->Now()（配られたサーバー時計） | EndgameAtSec − Elapsed() | D 秒 長く出る | 相が替わると消える |
| XGearCCHUDLook.cpp:2092, 2197 | AXGearCCHUD::DrawPartsSelf | 奥の手の枠が「対象なし」で暗い（衛星攻撃） | G->Now()（配られたサーバー時計） | TeamState::Marks[].EndTime（味方だけ・ServerMark ← XGearCCSkills.cpp:555・1724・2154） | ほぼ影響なし | サーバーが印を消す（ServerPrune = XGearCCSkills.cpp:1800）= 正しい時刻に消える。HUD4 の経路 |
| XGearCCHUDLook.cpp:2215 | AXGearCCHUD::DrawPartsSelf | スキルの枠の「使えない」閃き（0.16 秒） | World->GetTimeSeconds()（手元の世界の時計） | 手元で控えた時刻 DenyFxAt | 影響なし | HUD4 の経路 |
| XGearCCHUDLook.cpp:2224 | AXGearCCHUD::DrawPartsSelf | ジャマーの 4 枠目「透明になれない」残り秒 | G->Now()（配られたサーバー時計） | Pawn::NetSkill.AltLockUntil（持ち主だけ・XGearCCSkills.cpp:2520） | D 秒 長く出る | HUD4 の経路 |
| XGearCCHUDLook.cpp:2226 | AXGearCCHUD::DrawPartsSelf | サポートの 4 枠目（道）が「使える」明るさ | G->Now()（配られたサーバー時計） | Pawn::NetSkill.AltReady（持ち主だけ・XGearCCSkills.cpp:2521） | D 秒 遅れる | 明るくなるのが D 秒 遅れる。HUD4 の経路 |
| XGearCCHUDLook.cpp:2267-2279 | AXGearCCHUD::DrawPartsSelf | スキルの再使用の残り秒・輪の満ち・明けた時の閃き（HUD3 / HUD4 もこの枠を通る） | G->Now()（配られたサーバー時計） | Pawn::NetSkill.ReadyQ / ReadyE（持ち主だけ・XGearCCSkills.cpp:2539-2544） | D 秒 長く出る | 輪の全体 LookCdTotal も最初の残り = D 大きい。明けの閃きは D 秒 遅れる。HUD4 の経路 |
| XGearCCHUDLook.cpp:2399-2417 | AXGearCCHUD::DrawPartsSelf | 状態の残り秒（麻痺・封印・破甲の札と輪） | G->Now()（配られたサーバー時計） | Pawn::NetSkill.StunUntil / SealUntil / BreakUntil（持ち主だけ・XGearCCSkills.cpp:2488-2492） | D 秒 長く出る | 札は StatusBits の間だけ出る = 残り 約 D 秒のまま消える。HUD4 の経路 |
| XGearCCHUDLook.cpp:2478 | AXGearCCHUD::DrawPartsSelf | [CC-HUD] 状態の残り | G->Now()（配られたサーバー時計） | Pawn::NetSkill.StunUntil / SealUntil / BreakUntil（持ち主だけ・XGearCCSkills.cpp:2488-2492） | ログ・計器だけ |  |
| XGearCCHUDLook.cpp:2484, 2491-2492 | AXGearCCHUD::DrawPartsSelf | 倒された時の板「復帰まで N 秒」（部品・ガラスの見え）と HUD3 の輪へ渡す残り RemR | G->Now()（配られたサーバー時計） | Pawn::NetSkill.RespawnAt（持ち主だけ・XGearCCSkills.cpp:2495） | D 秒 長く出る |  |
| XGearCCHUDLook.cpp:2489 | AXGearCCHUD::DrawPartsSelf | 倒した相手の名前探し（20 秒の窓） | G->Now()（配られたサーバー時計） | GameState::KillFeed[].Time（規則 Kill = XGearCCRules.cpp:425） | ほぼ影響なし | 窓が D 秒 長いだけ |
| XGearCCHUDLook.cpp:2601, 2627 | AXGearCCHUD::DrawGlassTop | 試合の残り時間（ガラスの見え） | G->Now()（配られたサーバー時計） | Remaining() ← GameState::MatchStartTime（規則 StartPlaying = XGearCCRules.cpp:218） | D 秒 長く出る |  |
| XGearCCHUDLook.cpp:2655-2660 | AXGearCCHUD::DrawGlassTop | 「終盤まで m:ss」（ガラスの見え） | G->Now()（配られたサーバー時計） | EndgameAtSec − Elapsed() | D 秒 長く出る | 相が Playing の間だけ |
| XGearCCHUDLook.cpp:2774, 2777 | AXGearCCHUD::DrawGlassFeed | 撃破の列（ガラスの見え・8 秒） | G->Now()（配られたサーバー時計） | GameState::KillFeed[].Time（規則 Kill = XGearCCRules.cpp:425） | D 秒 長く出る |  |
| XGearCCHUDLook.cpp:2917, 2948 | AXGearCCHUD::DrawRefTop | 試合の残り時間（お手本の見え） | G->Now()（配られたサーバー時計） | Remaining() ← GameState::MatchStartTime（規則 StartPlaying = XGearCCRules.cpp:218） | D 秒 長く出る |  |
| XGearCCHUDLook.cpp:3041-3046 | AXGearCCHUD::DrawRefTop | 「終盤まで m:ss」（お手本の見え） | G->Now()（配られたサーバー時計） | EndgameAtSec − Elapsed() | D 秒 長く出る |  |
| XGearCCHUDLook.cpp:3481, 3492 | AXGearCCHUD::DrawH3Top | 試合の残り時間（HUD3） | G->Now()（配られたサーバー時計） | Remaining() ← GameState::MatchStartTime（規則 StartPlaying = XGearCCRules.cpp:218） | D 秒 長く出る |  |
| XGearCCHUDLook.cpp:3538-3542 | AXGearCCHUD::DrawH3Top | 「終盤まで m:ss」（HUD3） | G->Now()（配られたサーバー時計） | EndgameAtSec − Elapsed() | D 秒 長く出る |  |
| XGearCCHUDLook.cpp:3642, 3645 | AXGearCCHUD::DrawH3Feed | キルログ（HUD3・8 秒） | G->Now()（配られたサーバー時計） | GameState::KillFeed[].Time（規則 Kill = XGearCCRules.cpp:425） | D 秒 長く出る |  |
| XGearCCHUDLook.cpp:3873-3876, 3971 | AXGearCCHUD::DrawH3Respawn | 復帰の輪の満ちと大きな数字（HUD3） | G->Now()（配られたサーバー時計） | Pawn::NetSkill.RespawnAt（持ち主だけ・XGearCCSkills.cpp:2495）（残り RemR は 2484 で作る） | D 秒 長く出る | 輪の全体 LookRespawnTot も最初の残り = D 大きい |
| XGearCCHUDLook.cpp:3909-3910 | AXGearCCHUD::DrawH3Respawn | 別の倒れの見分け（復帰の時刻が変わった） | その他 | Pawn::NetSkill.RespawnAt（持ち主だけ・XGearCCSkills.cpp:2495） の前の値と今の値 | 影響なし | 時計を読まない（配られた値どうし） |
| XGearCCHUDLook.cpp:3918-3926 | AXGearCCHUD::DrawH3Respawn | 自分を倒した敵のロールの印（HUD3 の輪の上） | G->Now()（配られたサーバー時計） | GameState::KillFeed[].Time（規則 Kill = XGearCCRules.cpp:425） と 手元の LookDeadT（倒れを見た時の Now）の差 <= 1.5 秒 | その他（影響あり） | 差が 約 D になる。D > 1.5 秒なら倒した敵が見つからない = 印が出ない |
| XGearCCHUDLook.cpp:3994, 4011 | AXGearCCHUD::DrawH4Top | 試合の残り時間（HUD4） | G->Now()（配られたサーバー時計） | Remaining() ← GameState::MatchStartTime（規則 StartPlaying = XGearCCRules.cpp:218） | D 秒 長く出る | 開始から D 秒は動かない。終了で D 秒 跳ぶ。HUD4 の経路 |
| XGearCCHUDLook.cpp:4198-4280 | AXGearCCHUD::H4StoreInput | ストアの長押し（0.8 秒）・選択の外れ（10 秒）・基金の帯（20 秒） | 実時間（GetRealTimeSeconds / FPlatformTime） | 手元で控えた時刻（StKeyT・StSelT・StFundT0） | 影響なし | HUD4 の経路 |
| XGearCCHUDLook.cpp:4291-4396 | AXGearCCHUD::DrawH4Store | ストアの基金の残り秒・品の飛ぶ動き・閃き | 実時間（GetRealTimeSeconds / FPlatformTime） | 手元で控えた時刻 | 影響なし | HUD4 の経路 |
| XGearCCHUDLook.cpp:4632, 4647-4650 | AXGearCCHUD::DrawH4Feed | 撃破の札（HUD4・味方の列の下・8 秒） | G->Now()（配られたサーバー時計） | GameState::KillFeed[].Time（規則 Kill = XGearCCRules.cpp:425） | D 秒 長く出る | 既知の症状。サーバーは行を時刻で消さない。HUD4 の経路 |
| XGearCCHUDLook.cpp:4941-4956, 5065-5113 | AXGearCCHUD::H4BandPush / DrawH4Band | 出来事の帯（コア・サブ拠点・橋・暗闇）の出ている長さ | 実時間（GetRealTimeSeconds / FPlatformTime） | 手元で積んだ時刻（Pushed・T0） | 影響なし | 積む合図のうち時計で決める物は別の行（XGearCCHUD.cpp:1848）。HUD4 の経路 |
| XGearCCHUDLook.cpp:5128-5176 | AXGearCCHUD::DrawH4KillNotice | 中央の「敵の名前 撃破」（HUD4・2 秒） | 実時間（GetRealTimeSeconds / FPlatformTime） | 手元で控えた時刻 GKnCur.T0。GameState::KillFeed[].Time（規則 Kill = XGearCCRules.cpp:425） は行どうしの新旧だけ比べる（5135・5142） | 影響なし | 時計と時刻を比べていない。HUD4 の経路 |
| XGearCCHUDLook.cpp:5236-5283 | AXGearCCHUD::DrawH4Respawn | リスポーン待ちの画面の入り・出の動き | 実時間（GetRealTimeSeconds / FPlatformTime） | 手元で控えた時刻 RespT0・RespEndT（bDead の変わり目） | 影響なし | bDead は値で届く = 正しい時刻。HUD4 の経路 |
| XGearCCHUDLook.cpp:5293-5300 | AXGearCCHUD::DrawH4Respawn | 別の倒れの見分け（復帰の時刻が変わった） | その他 | Pawn::NetSkill.RespawnAt（持ち主だけ・XGearCCSkills.cpp:2495） の前の値と今の値 | 影響なし | 時計を読まない。HUD4 の経路 |
| XGearCCHUDLook.cpp:5302-5338 | AXGearCCHUD::DrawH4Respawn | 自分を倒した敵の名前と印（HUD4） | G->Now()（配られたサーバー時計） | GameState::KillFeed[].Time（規則 Kill = XGearCCRules.cpp:425）。既定（xgear の口 GXGearCCResp4KillerMatch 1）= 行どうしの新旧だけ / 口 0 = 手元の LookDeadT との差 <= 1.5 秒 | ほぼ影響なし | 既定は影響なし。口 0 の前の探し方は D > 1.5 秒で見つからない。ログの「行の時刻と倒れの差」は 約 D と出る。HUD4 の経路 |
| XGearCCHUDLook.cpp:5348 | AXGearCCHUD::DrawH4Respawn | 復帰までの残り秒（HUD4 の輪・大きな数字・小数） | G->Now()（配られたサーバー時計） | Pawn::NetSkill.RespawnAt（持ち主だけ・XGearCCSkills.cpp:2495） | D 秒 長く出る | 既知の症状。全体 LookRespawnTot も D 大きい。復帰（bDead が消える）は正しい時刻 = 残り 約 D 秒のまま出撃の流れへ。HUD4 の経路 |
| XGearCCHUDLook.cpp:5352-5361, 5440-5528 | AXGearCCHUD::DrawH4Respawn | 残り 5.00 秒からの演出（輪を回る光・小数 2 桁・数の跳ね） | G->Now()（配られたサーバー時計） | 上の残り Rem <= 5 を見た実時間 GRespDecT | その他（影響あり） | 始まりが D 秒 遅れる = 実際の残り 5 − D 秒から。D >= 5 秒なら出ない。HUD4 の経路 |
| XGearCCHUDLook.cpp:5570-5881 | AXGearCCHUD::DrawH4Meeting | 作戦会議の残り秒と線・ステッカーの動き | 実時間（GetRealTimeSeconds / FPlatformTime） | 手元で決めた終わり（XGearCCMeet::Begin = 始めた実時間 + 60 秒） | 影響なし | サーバーの時刻を使っていない = 人ごとの手元の時計（網で合わせているかは未確認）。未確認 |
| XGearCCHUDLook.cpp:5925 | AXGearCCHUD::DrawH4MeetingOverlay | 作戦会議の消える 250 ms | 実時間（GetRealTimeSeconds / FPlatformTime） | 手元で控えた時刻 | 影響なし |  |
| XGearCCHUDLook.cpp:6033-6157 | AXGearCCHUD::DrawH4Victory | 勝利の演出の秒 | 実時間（GetRealTimeSeconds / FPlatformTime） | 手元で控えた時刻 GVicT0（勝ちを見た時） | 影響なし | HUD4 の経路 |
| XGearCCHUDLook.cpp:6197-6381 | AXGearCCHUD::H4ShieldBreakPush / DrawH4Small | 小さな知らせ（4.3 秒）・ダメージの数の跳ね・妨害の乱れ・危険の脈 | 実時間（GetRealTimeSeconds / FPlatformTime） | 手元で控えた時刻（T0・GDmgPopT・GJamT0・GDangerT0） | 影響なし | 6211 の MatchStartTime は値の変わり目を見るだけ。HUD4 の経路 |
| XGearCCHUDLook.cpp:6411 | AXGearCCHUD::H4JamPost | 妨害の乱れのコマ（0.05 秒刻み） | 実時間（GetRealTimeSeconds / FPlatformTime） | —（周期） | 影響なし | HUD4 の経路 |
| XGearCCHUDLook.cpp:3247 | AXGearCCHUD::DrawFrontMenu | メニューの動き | 実時間（GetRealTimeSeconds / FPlatformTime） | —（周期） | 影響なし |  |

### XGearCCPawn.cpp

| 場所 | 関数 | 見える物 | 時計 | 比べる相手 | 遅れの影響 | 補足 |
|---|---|---|---|---|---|---|
| XGearCCPawn.cpp:2197 | AXGearCCPawn::OnRep_Dead | 倒れた時の砕ける効果（世界の始めの 1 秒は出さない） | World->GetTimeSeconds()（手元の世界の時計） | 世界の時刻 > 1 秒 | 影響なし |  |
| XGearCCPawn.cpp:2307, 2750-2762 | AXGearCCPawn::OnRep_NetPose / TickNet | 他機の位置の見え（届いた姿を 100 ms 遅らせて置く） | 実時間（GetRealTimeSeconds / FPlatformTime） | 届いた実時間 Snaps[].RecvT | 影響なし | サーバーの時刻を使っていない |
| XGearCCPawn.cpp:2476-2479 | AXGearCCPawn::TickFireInput | 試しの台本 NetAutoSkill（12 秒の周期で Q・E・F を押す） | G->Now()（配られたサーバー時計） | Elapsed() の余り | D 秒 遅れる | 押す相が D ずれる。🔴 運動・当たりに入る・試しの台本 |
| XGearCCPawn.cpp:2487-2489 | AXGearCCPawn::TickFireInput | 試しの台本 口 3（右クリックで飛ぶ・切る） | G->Now()（配られたサーバー時計） | Elapsed() の余り | D 秒 遅れる | 🔴 運動・当たりに入る・試しの台本 |
| XGearCCPawn.cpp:2496-2500 | AXGearCCPawn::TickFireInput | 試しの台本 口 6（右クリック・Q・F） | G->Now()（配られたサーバー時計） | Elapsed() の余り | D 秒 遅れる | 🔴 運動・当たりに入る・試しの台本 |
| XGearCCPawn.cpp:2508-2510 | AXGearCCPawn::TickFireInput | 試しの台本 口 5（Q = 突進） | G->Now()（配られたサーバー時計） | Elapsed() の余り | D 秒 遅れる | 🔴 運動・当たりに入る・試しの台本 |
| XGearCCPawn.cpp:2518-2523 | AXGearCCPawn::TickFireInput | 試しの台本 口 4（飛ぶ・前へ・切る） | G->Now()（配られたサーバー時計） | Elapsed() の余り | D 秒 遅れる | 🔴 運動・当たりに入る・試しの台本 |
| XGearCCPawn.cpp:2529-2536 | AXGearCCPawn::TickFireInput | 試しの台本 口 2（照準を振り続ける） | World->GetTimeSeconds()（手元の世界の時計） | —（周期） | 影響なし | 🔴 運動・当たりに入る・試しの台本 |
| XGearCCPawn.cpp:2551 | AXGearCCPawn::ClientHit_Implementation | 当たりの知らせが届いた手元の時刻を控える（音の位置） | World->GetTimeSeconds()（手元の世界の時計） | —（控えるだけ） | 影響なし |  |
| XGearCCPawn.cpp:2554-2561, 3255-3258 | AXGearCCPawn::ClientHit_Implementation / Tick | 当たりの印（0.25 秒）・ダメージの数字・撃破の印（2.5 秒） | 出来事で始めた手元のタイマー（DeltaSeconds） | 知らせが届いた時から DeltaSeconds で減らす | 影響なし |  |
| XGearCCPawn.cpp:2566, 3251 | AXGearCCPawn::ClientFoeHP_Implementation / Tick | 当てた敵の HP の棒（2 秒） | 出来事で始めた手元のタイマー（DeltaSeconds） | 知らせが届いた時から DeltaSeconds で減らす | 影響なし |  |
| XGearCCPawn.cpp:2876 | AXGearCCPawn::TickNet | [CC-HPV] HP の届き方の計器（印の判定に Now を渡す） | G->Now()（配られたサーバー時計） | TeamState::Marks[].EndTime（味方だけ・ServerMark ← XGearCCSkills.cpp:555・1724・2154） | ログ・計器だけ |  |
| XGearCCPawn.cpp:2992 | AXGearCCPawn::Tick | 試しの台本: ロールの依頼を手元の 8 秒に送る | World->GetTimeSeconds()（手元の世界の時計） | 口の値 xgear.CCRoleReqAt | 影響なし | 試しの台本 |
| XGearCCPawn.cpp:3001-3006 | AXGearCCPawn::Tick | 試しの台本: 手元の引っかかりを起こす | World->GetTimeSeconds()（手元の世界の時計） | 口の値 | 影響なし | 試しの台本 |
| XGearCCPawn.cpp:3127-3130 | AXGearCCPawn::Tick | 敵のアンカーフィールドの減速とブースト不可を運動へ入れる（終わりの門） | G->Now()（配られたサーバー時計） | GameState::Fields[].EndTime（規則の各スキル = XGearCCSkills.cpp:293・441・465・540・1049・1148・1317・1343・1684）。Now() + NetLeadSec() >= EndTime で外す | その他（影響あり） | 「先行分だけ早く外す」門が効かない = 区画が配列から消える知らせが届くまで減速を予測し続ける（片道の遅れの分だけ長い）。🔴 運動・当たりに入る |
| XGearCCPawn.cpp:3162 | AXGearCCPawn::Tick | 刻みの時計の手掛かり Move->ClkNowS = Now() + NetLeadSec() | G->Now()（配られたサーバー時計） | —（運動へ渡す） | ほぼ影響なし | 自機では、予測を始める時（XGearCCPawn.cpp:2681-2682 = ResetNet → SnapToNet）に正解の ClkStep がまだ 0 だった時だけ、最初の値をここから作る。ふつうは SnapToNet（CCApplyNet = XGearCCMovement.cpp:918）で正解を受け取る。復帰・置き直しも SnapToNet = 正解から。その後は 1 ずつ進める（:1464）。🔴 運動・当たりに入る |
| XGearCCPawn.cpp:3165-3168, 3180-3181 | AXGearCCPawn::Tick | 追い風の道を運動へ入れる窓（StartTime − 0.5 〜 EndTime + 0.5） | G->Now()（配られたサーバー時計） | GameState::Fields[].StartTime（XGearCCSkills.cpp:1147・1316・1342） ／ GameState::Fields[].EndTime（規則の各スキル = XGearCCSkills.cpp:293・441・465・540・1049・1148・1317・1343・1684）。Tn = Now() + NetLeadSec() | その他（影響あり） | 道が運動に入るのが遅れる。サーバーは StartTime（置いてから 0.25 秒）から効かせる = 手元の予測は最大 D − 0.5 − 先行分 秒の間 道が無いまま踏む（速さが合わない = 戻し）。入った後の入り切りは刻みの時計（RoadFactor）。🔴 運動・当たりに入る |
| XGearCCPawn.cpp:3195 | AXGearCCPawn::Tick | 加速パネルの置いた時刻を運動へ渡す | その他 | GameState::Fields[].StartTime（XGearCCSkills.cpp:1147・1316・1342）（値を写すだけ） | 影響なし | 入り切りは刻みの時計（PanelFactor）。🔴 運動・当たりに入る |
| XGearCCPawn.cpp:3205, 3209-3210 | AXGearCCPawn::Tick | 進む壁を運動へ入れる（崩れた後 0.5 秒で外す） | G->Now()（配られたサーバー時計） | Wall::SolidTime / EndTime（XGearCCWall.cpp:189-190・203-204） ／ Wall::WaveT0（XGearCCWall.cpp:169 ← XGearCCSkills.cpp:368） | ほぼ影響なし | 外すのが D 秒 遅れるだけ。押すかは刻みの時計（WavePush）が決める。🔴 運動・当たりに入る |
| XGearCCPawn.cpp:3472 | AXGearCCPawn::Tick | 撮るリグがスキルの鍵を押している間 | World->GetTimeSeconds()（手元の世界の時計） | 手元の RigSkillUntil（XGearCCGameMode.cpp:2093 ほか） | 影響なし | 試しの台本 |

### XGearCCMovement.cpp

| 場所 | 関数 | 見える物 | 時計 | 比べる相手 | 遅れの影響 | 補足 |
|---|---|---|---|---|---|---|
| XGearCCMovement.cpp:1460-1481 | UXGearCCMovement::AdvanceClk | 刻みの時計 ClkStep を進める（自機 = 1 ずつ・最初の値だけ ClkNowS から） | その他 | ClkNowS（XGearCCPawn.cpp:3162） | ほぼ影響なし | 自機では、予測を始める時（XGearCCPawn.cpp:2681-2682 = ResetNet → SnapToNet）に正解の ClkStep がまだ 0 だった時だけ、最初の値をここから作る。ふつうは SnapToNet（CCApplyNet = XGearCCMovement.cpp:918）で正解を受け取る。復帰・置き直しも SnapToNet = 正解から。その後は 1 ずつ進める（:1464）。🔴 運動・当たりに入る |
| XGearCCMovement.cpp:916-918, 1125, 1197-1203, 1238 | CCApplyNet / UXGearCCMovement::SnapToNet / Reconcile | 正解の刻みの時計を受け取ってずらす | その他 | Pawn::NetOwn.ClkStep（持ち主だけ・XGearCCPawn.cpp:2741） | 影響なし | ここで合う = この後は手元の時計に依らない。位置が合っていれば時計だけずらす（1197-1203）。🔴 運動・当たりに入る |
| XGearCCMovement.cpp:1294-1302 | UXGearCCMovement::NoteOwnWaveQ | 自分の進む壁を「もう一度 Q」で止める予測 | その他 | 刻みの時計 × 刻み（無ければ ClkNowS）と WaveT0S | ほぼ影響なし | ClkStep が 0 の間だけ手元の時計（ClkNowS）で読む = 予測の始めの短い間だけ。🔴 運動・当たりに入る |
| XGearCCMovement.cpp:1314, 1338 | UXGearCCMovement::PanelFactor | 加速パネルを踏める時刻（置いてから 0.3 秒） | その他 | 刻みの時計 と PanStartS + PanArmS | ほぼ影響なし | ClkStep が 0 の間だけ手元の時計（ClkNowS）で読む = 予測の始めの短い間だけ。🔴 運動・当たりに入る |
| XGearCCMovement.cpp:1437, 1442 | UXGearCCMovement::RoadFactor | 追い風の道の効き始めと終わり | その他 | 刻みの時計 と RoadStartS / RoadEndS | ほぼ影響なし | ClkStep が 0 の間だけ手元の時計（ClkNowS）で読む = 予測の始めの短い間だけ（道が運動に入る時刻は XGearCCPawn.cpp:3168 = 別の行）。🔴 運動・当たりに入る |
| XGearCCMovement.cpp:1496-1511 | UXGearCCMovement::WavePush | 進む壁の押し出し（壁の進み = 時刻の関数） | その他 | 刻みの時計 と WaveT0S / WaveEndS | ほぼ影響なし | ClkStep が 0 の間だけ手元の時計（ClkNowS）で読む = 予測の始めの短い間だけ。🔴 運動・当たりに入る |

### XGearCCWall.cpp

| 場所 | 関数 | 見える物 | 時計 | 比べる相手 | 遅れの影響 | 補足 |
|---|---|---|---|---|---|---|
| XGearCCWall.cpp:85-90, 282, 298-302 | AXGearCCWall::Tick | 進む壁の位置の見え（アクタを置く所 = WaveDistAt(Now)） | G->Now()（配られたサーバー時計） | Wall::WaveT0（XGearCCWall.cpp:169 ← XGearCCSkills.cpp:368） | D 秒 遅れる | 壁が D 秒 遅れて動き出して見える（14 m/s・22 m = 進みは 1.6 秒）。止まった所（WaveStopCm）は値で届く。押しの予測は刻みの時計 = 見えと押しが合わない |
| XGearCCWall.cpp:284-291, 426, 531 | AXGearCCWall::Tick | 結晶の壁の当たりの入り切り（固まる 〜 崩れる） | G->Now()（配られたサーバー時計） | Wall::SolidTime / EndTime（XGearCCWall.cpp:189-190・203-204）。Now() + NetLeadSec() と比べる | D 秒 遅れる | 当たりが入るのが D 秒 遅れる（先行分は引く）。サーバーではもう固い = 手元の予測が壁を抜けて戻される。崩れる側はアクタが消える知らせが先。🔴 運動・当たりに入る |
| XGearCCWall.cpp:427, 508, 543 | AXGearCCWall::Tick | 結晶の壁が生える見え（下から伸びる 0.6 秒） | G->Now()（配られたサーバー時計） | Wall::SolidTime / EndTime（XGearCCWall.cpp:189-190・203-204）（SolidTime − 0.6 秒から） | D 秒 遅れる |  |
| XGearCCWall.cpp:497, 518 | AXGearCCWall::Tick | 結晶の壁の材の相（進む・止まった・固まった） | G->Now()（配られたサーバー時計） | Wall::SolidTime / EndTime（XGearCCWall.cpp:189-190・203-204） | D 秒 遅れる |  |

### XGearCCBoardView.cpp

| 場所 | 関数 | 見える物 | 時計 | 比べる相手 | 遅れの影響 | 補足 |
|---|---|---|---|---|---|---|
| XGearCCBoardView.cpp:299-301 | AXGearCCBoardView::Tick | 可動橋の倒れる角（葉の見えと当たり）= 倒れ始めてからの秒 | G->Now()（配られたサーバー時計） | GameState::BridgeFallTime（規則 EnterEndgame = XGearCCRules.cpp:228） | D 秒 遅れる | 橋が D 秒 遅れて倒れる。XGearCCExt.cpp:908-911・1032-1041 が角にする（葉の当たりも動く）。サーバーの押し出しは正しい時刻。🔴 運動・当たりに入る |
| XGearCCBoardView.cpp:2752 | AXGearCCBoardView::NightWant | 夜の係数（空・灯の暗さ） | G->Now()（配られたサーバー時計） | Elapsed() ← GameState::MatchStartTime（規則 StartPlaying = XGearCCRules.cpp:218） | D 秒 遅れる | 全体が D 秒 遅れて進む。終了で D 秒 跳ぶ |
| XGearCCBoardView.cpp:3109 | AXGearCCBoardView::SkyFlowWant | 空の流れの時刻（朝 → 夕暮れ → 夜） | G->Now()（配られたサーバー時計） | Elapsed() ← GameState::MatchStartTime（規則 StartPlaying = XGearCCRules.cpp:218） | D 秒 遅れる |  |
| XGearCCBoardView.cpp:3523-3529 | AXGearCCBoardView::DarkClock | 終盤の暗闇と稲光の時計 | G->Now()（配られたサーバー時計） | Elapsed() − 暗くなり始め | D 秒 遅れる | 稲光の瞬間も D 秒 遅れる（人ごとに違う瞬間） |
| XGearCCBoardView.cpp:3525 | AXGearCCBoardView::DarkClock | 時刻を固定した時の稲光の時計（撮る口） | World->GetTimeSeconds()（手元の世界の時計） | — | 影響なし | 試しの台本 |
| XGearCCBoardView.cpp:3605-3610 | AXGearCCBoardView::TickDark | 稲光の点滅の守り（山と山の間 0.38 秒） | World->GetTimeSeconds()（手元の世界の時計） | 手元で控えた時刻 DarkRiseW | 影響なし |  |
| XGearCCBoardView.cpp:1417 | AXGearCCBoardView::TickCoreRing | コアの輪の揺らぎ | World->GetTimeSeconds()（手元の世界の時計） | —（周期） | 影響なし |  |

### XGearCCExt.cpp

| 場所 | 関数 | 見える物 | 時計 | 比べる相手 | 遅れの影響 | 補足 |
|---|---|---|---|---|---|---|
| XGearCCExt.cpp:1066-1076 | XGearCCExt::Tick | 開発の口の可動橋の動き（試合の外） | 出来事で始めた手元のタイマー（DeltaSeconds） | 手元の AnimT | 影響なし | 試合中は使わない。試しの台本 |

### XGearCCCombatView.cpp

| 場所 | 関数 | 見える物 | 時計 | 比べる相手 | 遅れの影響 | 補足 |
|---|---|---|---|---|---|---|
| XGearCCCombatView.cpp:166-175 | AXGearCCCombatView::Tick | 区画が出た瞬間の効果（回復・アンカー・天蓋） | G->Now()（配られたサーバー時計） | GameState::Fields[].EndTime（規則の各スキル = XGearCCSkills.cpp:293・441・465・540・1049・1148・1317・1343・1684） | ほぼ影響なし | 終わった区画を飛ばす門。サーバーが区画を配列から消す（XGearCCSkills.cpp:2419-2449）= 正しい時刻に消える |
| XGearCCCombatView.cpp:266-270 | AXGearCCCombatView::Tick | 見せ弾が敵の天蓋の面で止まる | G->Now()（配られたサーバー時計） | GameState::Fields[].EndTime（規則の各スキル = XGearCCSkills.cpp:293・441・465・540・1049・1148・1317・1343・1684） | ほぼ影響なし | サーバーが区画を配列から消す（XGearCCSkills.cpp:2419-2449）= 正しい時刻に消える |
| XGearCCCombatView.cpp:397-403 | AXGearCCCombatView::Tick | 倒れる橋の床の印（終盤の 20 秒前から） | G->Now()（配られたサーバー時計） | Elapsed() >= EndgameAtSec − 20 | D 秒 遅れる | 橋の上がり具合（BridgeUpFrac）も手元の角 = D 遅れ |
| XGearCCCombatView.cpp:475-479 | AXGearCCCombatView::Tick | リコンスキャンの輪（印の終わりが伸びた時） | G->Now()（配られたサーバー時計） | TeamState::Marks[].EndTime（味方だけ・ServerMark ← XGearCCSkills.cpp:555・1724・2154）。MaxEnd − Now() > ScanSec − 1 | ほぼ影響なし | 条件が D ゆるむ |
| XGearCCCombatView.cpp:496-513 | AXGearCCCombatView::Tick | サテライトレイの着弾の光（前の見え） | G->Now()（配られたサーバー時計） | GameState::Fields[].EndTime（規則の各スキル = XGearCCSkills.cpp:293・441・465・540・1049・1148・1317・1343・1684）。Now() >= 終わりの時刻 を待つ | D 秒 遅れる | 着弾の見えが D 秒 遅れる（ダメージは正しい時刻） |
| XGearCCCombatView.cpp:719, 755 | AXGearCCCombatView::Tick | 区画の床の線（終わった区画を描かない）・道が効いている見え | G->Now()（配られたサーバー時計） | GameState::Fields[].EndTime（規則の各スキル = XGearCCSkills.cpp:293・441・465・540・1049・1148・1317・1343・1684） ／ GameState::Fields[].StartTime（XGearCCSkills.cpp:1147・1316・1342） | D 秒 遅れる | 道の「効いている」見えが D 秒 遅れる。終わりは サーバーが区画を配列から消す（XGearCCSkills.cpp:2419-2449）= 正しい時刻に消える |
| XGearCCCombatView.cpp:785-794, 897, 915 | AXGearCCCombatView::Tick | レイ・衛星攻撃の前触れの進み（着弾が近いほど明るい・締まる） | G->Now()（配られたサーバー時計） | GameState::Fields[].EndTime（規則の各スキル = XGearCCSkills.cpp:293・441・465・540・1049・1148・1317・1343・1684） | D 秒 遅れる | 進みが D 秒 遅れる。D >= 溜め（1.5 / 2 秒）なら始めの形のまま消える |
| XGearCCCombatView.cpp:828, 893, 896 | AXGearCCCombatView::Tick | 衝撃の輪の広がり（0.45 秒）・区画の消え際（0.5 秒） | G->Now()（配られたサーバー時計） | GameState::Fields[].EndTime（規則の各スキル = XGearCCSkills.cpp:293・441・465・540・1049・1148・1317・1343・1684） | その他（影響あり） | 進み 0 のまま（広がらない）で消える。消え際の薄れも出ない |
| XGearCCCombatView.cpp:1063-1066, 1112-1120 | AXGearCCCombatView::Tick | 結晶の壁の縁・稜の線が伸びる見え | G->Now()（配られたサーバー時計） | Wall::SolidTime / EndTime（XGearCCWall.cpp:189-190・203-204） | D 秒 遅れる |  |

### XGearCCCombatView2.cpp

| 場所 | 関数 | 見える物 | 時計 | 比べる相手 | 遅れの影響 | 補足 |
|---|---|---|---|---|---|---|
| XGearCCCombatView2.cpp:114, 122 | AXGearCCCombatView::TickFx2 | 壁の節が割れた効果（固まった後だけ出す） | G->Now()（配られたサーバー時計） | Wall::SolidTime / EndTime（XGearCCWall.cpp:189-190・203-204） | その他（影響あり） | 固まってから D 秒の間に割れた節は効果が出ない |
| XGearCCCombatView2.cpp:134-146 | AXGearCCCombatView::TickFx2 | 天蓋が割れた効果（寿命の 0.2 秒より前に消えた = 割れた） | G->Now()（配られたサーバー時計） | GameState::Fields[].EndTime（規則の各スキル = XGearCCSkills.cpp:293・441・465・540・1049・1148・1317・1343・1684） | その他（影響あり） | 寿命で消えた天蓋も「割れた」と読む（消えた時、手元の時計は 終わり − D） |

### XGearCCCombatView3.cpp

| 場所 | 関数 | 見える物 | 時計 | 比べる相手 | 遅れの影響 | 補足 |
|---|---|---|---|---|---|---|
| XGearCCCombatView3.cpp:43, 55 | AXGearCCCombatView::TickFx3 | 区画の入りの効果（終わった区画を飛ばす） | G->Now()（配られたサーバー時計） | GameState::Fields[].EndTime（規則の各スキル = XGearCCSkills.cpp:293・441・465・540・1049・1148・1317・1343・1684） | ほぼ影響なし | サーバーが区画を配列から消す（XGearCCSkills.cpp:2419-2449）= 正しい時刻に消える |
| XGearCCCombatView3.cpp:65, 87-98 | AXGearCCCombatView::TickFx3 | 続いている区画の脈（0.9 秒ごと） | G->Now()（配られたサーバー時計） | GameState::Fields[].EndTime（規則の各スキル = XGearCCSkills.cpp:293・441・465・540・1049・1148・1317・1343・1684）（終わり − 0.3 秒で止める）と 手元の Next | ほぼ影響なし | 間隔は Now どうし = 変わらない。止める門は効かない（区画が消えたら止まる） |
| XGearCCCombatView3.cpp:72, 100-106 | AXGearCCCombatView::TickFx3 | レイの着弾の効果と画面の揺れ | G->Now()（配られたサーバー時計） | GameState::Fields[].EndTime（規則の各スキル = XGearCCSkills.cpp:293・441・465・540・1049・1148・1317・1343・1684）。NowS >= End を待つ | D 秒 遅れる |  |
| XGearCCCombatView3.cpp:119 | AXGearCCCombatView::TickFx3 | 壁が出た効果（遅れて見えた壁には出さない） | G->Now()（配られたサーバー時計） | Wall::SolidTime / EndTime（XGearCCWall.cpp:189-190・203-204） | ほぼ影響なし | 門が D ゆるむ |
| XGearCCCombatView3.cpp:209-211 | AXGearCCCombatView::TickFx3 | ブレードラッシュの残光の間引き（0.6 秒） | G->Now()（配られたサーバー時計） | 手元で控えた NowS | 影響なし | Now どうしの差 |

### XGearCCCombatView5.cpp

| 場所 | 関数 | 見える物 | 時計 | 比べる相手 | 遅れの影響 | 補足 |
|---|---|---|---|---|---|---|
| XGearCCCombatView5.cpp:271-275, 294 | AXGearCCCombatView::DrawX2Fields | 区画の見えの消え際（0.4 秒で薄れる） | G->Now()（配られたサーバー時計） | GameState::Fields[].EndTime（規則の各スキル = XGearCCSkills.cpp:293・441・465・540・1049・1148・1317・1343・1684） | その他（影響あり） | 薄れが出ない（薄れる前に区画が消える） |
| XGearCCCombatView5.cpp:334 | AXGearCCCombatView::DrawX2Fields | サテライトレイの前触れの進み | G->Now()（配られたサーバー時計） | GameState::Fields[].EndTime（規則の各スキル = XGearCCSkills.cpp:293・441・465・540・1049・1148・1317・1343・1684） | D 秒 遅れる |  |
| XGearCCCombatView5.cpp:346 | AXGearCCCombatView::DrawX2Fields | 衝撃・妨害の波の輪の広がり（0.45 秒） | G->Now()（配られたサーバー時計） | GameState::Fields[].EndTime（規則の各スキル = XGearCCSkills.cpp:293・441・465・540・1049・1148・1317・1343・1684） | その他（影響あり） | 進み 0 のまま消える |
| XGearCCCombatView5.cpp:356 | AXGearCCCombatView::DrawX2Fields | 追い風の道が「効いている」見え | G->Now()（配られたサーバー時計） | GameState::Fields[].StartTime（XGearCCSkills.cpp:1147・1316・1342） | D 秒 遅れる |  |

### XGearCCCombatView6.cpp

| 場所 | 関数 | 見える物 | 時計 | 比べる相手 | 遅れの影響 | 補足 |
|---|---|---|---|---|---|---|
| XGearCCCombatView6.cpp:192, 766 | AXGearCCCombatView::TickGap | 印の付いた敵の足元の回る輪 | G->Now()（配られたサーバー時計） | TeamState::Marks[].EndTime（味方だけ・ServerMark ← XGearCCSkills.cpp:555・1724・2154） | ほぼ影響なし | サーバーが印を消す（ServerPrune = XGearCCSkills.cpp:1800）= 正しい時刻に消える |
| XGearCCCombatView6.cpp:911, 922-930 | AXGearCCCombatView::TickGap | 追い風の道: 溜めの見え → 効いている見え | G->Now()（配られたサーバー時計） | GameState::Fields[].StartTime（XGearCCSkills.cpp:1147・1316・1342） ／ GameState::Fields[].EndTime（規則の各スキル = XGearCCSkills.cpp:293・441・465・540・1049・1148・1317・1343・1684） | D 秒 遅れる | 溜めの見えが D 秒 長い |
| XGearCCCombatView6.cpp:934-935 | AXGearCCCombatView::TickGap | 追い風の道: 終わる 0.7 秒前の縁の瞬き | G->Now()（配られたサーバー時計） | GameState::Fields[].EndTime（規則の各スキル = XGearCCSkills.cpp:293・441・465・540・1049・1148・1317・1343・1684） | その他（影響あり） | 出ない（瞬く前に区画が消える） |
| XGearCCCombatView6.cpp:979 | AXGearCCCombatView::TickGap | 区画ごとの効果（終わった区画を飛ばす） | G->Now()（配られたサーバー時計） | GameState::Fields[].EndTime（規則の各スキル = XGearCCSkills.cpp:293・441・465・540・1049・1148・1317・1343・1684） | ほぼ影響なし | サーバーが区画を配列から消す（XGearCCSkills.cpp:2419-2449）= 正しい時刻に消える |
| XGearCCCombatView6.cpp:1006, 1084-1094 | AXGearCCCombatView::TickGap | ゲートインパクトの後の「制圧 × 2」の光（6 秒） | G->Now()（配られたサーバー時計） | GameState::Fields[].EndTime（規則の各スキル = XGearCCSkills.cpp:293・441・465・540・1049・1148・1317・1343・1684） から作る GapCapUntil（終わり − 0.45 + 6 秒） | D 秒 長く出る |  |
| XGearCCCombatView6.cpp:1009 | AXGearCCCombatView::TickGap | ゲートインパクトの当たりの窓（使ってからの秒） | G->Now()（配られたサーバー時計） | GameState::Fields[].EndTime（規則の各スキル = XGearCCSkills.cpp:293・441・465・540・1049・1148・1317・1343・1684） | ほぼ影響なし | 0 に張り付く |
| XGearCCCombatView6.cpp:1036-1048 | AXGearCCCombatView::TickGap | レイが当たった相手の閃き | G->Now()（配られたサーバー時計） | GameState::Fields[].EndTime（規則の各スキル = XGearCCSkills.cpp:293・441・465・540・1049・1148・1317・1343・1684）。NowS >= End を待つ | D 秒 遅れる |  |
| XGearCCCombatView6.cpp:1062-1079 | AXGearCCCombatView::TickGap | 追い風の道の終わりの効果 | G->Now()（配られたサーバー時計） | GameState::Fields[].EndTime（規則の各スキル = XGearCCSkills.cpp:293・441・465・540・1049・1148・1317・1343・1684） | ほぼ影響なし | 区画が消えた時に出る = 正しい時刻 |
| XGearCCCombatView6.cpp:1126-1128, 1158 | AXGearCCCombatView::TickGap | 味方の着地の予定の印 | G->Now()（配られたサーバー時計） | TeamState::Lands[].EndTime（味方だけ・ServerLand ← XGearCCSkills.cpp:2535） | ほぼ影響なし | サーバーが印を消す（ServerPrune = XGearCCSkills.cpp:1800）= 正しい時刻に消える |
| XGearCCCombatView6.cpp:1273 | AXGearCCCombatView::TickGap | 進む壁の外の節が落ちる効果（固まる前だけ） | G->Now()（配られたサーバー時計） | Wall::SolidTime / EndTime（XGearCCWall.cpp:189-190・203-204） | その他（影響あり） | 固まった後 D 秒の間の割れも「落ちる」効果になる |
| XGearCCCombatView6.cpp:1357-1361 | AXGearCCCombatView::TickGap | アーマーブレイクの構えの窓（6 秒・自機の前の光） | G->Now()（配られたサーバー時計） | Pawn::NetSkill.ReadyQ / ReadyE（持ち主だけ・XGearCCSkills.cpp:2539-2544） から作る GapBreakUntil | D 秒 遅れる | 窓の全体が D 秒 後ろへずれる |
| XGearCCCombatView6.cpp:1459-1461 | AXGearCCCombatView::TickGap | ジャマーの「透明になれない 3 秒」の縮む輪 | G->Now()（配られたサーバー時計） | Pawn::NetSkill.AltLockUntil（持ち主だけ・XGearCCSkills.cpp:2520） | D 秒 長く出る |  |
| XGearCCCombatView6.cpp:1556-1558 | AXGearCCCombatView::TickGap | スキャンの輪で見つけた敵の印 | G->Now()（配られたサーバー時計） | TeamState::Marks[].EndTime（味方だけ・ServerMark ← XGearCCSkills.cpp:555・1724・2154） | ほぼ影響なし | サーバーが印を消す（ServerPrune = XGearCCSkills.cpp:1800）= 正しい時刻に消える |
| XGearCCCombatView6.cpp:1591-1596 | AXGearCCCombatView::TickGap | 壁越しの敵の写し（印の間）と消え際（0.4 秒） | G->Now()（配られたサーバー時計） | TeamState::Marks[].EndTime（味方だけ・ServerMark ← XGearCCSkills.cpp:555・1724・2154） | その他（影響あり） | 消え際の薄れが出ない（印が先に消える） |

### XGearCCCombatView7.cpp

| 場所 | 関数 | 見える物 | 時計 | 比べる相手 | 遅れの影響 | 補足 |
|---|---|---|---|---|---|---|
| XGearCCCombatView7.cpp:39-43, 63 | AXGearCCCombatView::DrawTuneFields | 区画の見えの消え際（0.4 秒） | G->Now()（配られたサーバー時計） | GameState::Fields[].EndTime（規則の各スキル = XGearCCSkills.cpp:293・441・465・540・1049・1148・1317・1343・1684） | その他（影響あり） | 薄れが出ない |
| XGearCCCombatView7.cpp:75 | AXGearCCCombatView::DrawTuneFields | 回復フィールドの残りの秒（光の糸が 1 本ずつ消える） | G->Now()（配られたサーバー時計） | GameState::Fields[].EndTime（規則の各スキル = XGearCCSkills.cpp:293・441・465・540・1049・1148・1317・1343・1684） | D 秒 長く出る | 糸が D 秒ぶん多く残ったまま消える |
| XGearCCCombatView7.cpp:105 | AXGearCCCombatView::DrawTuneFields | 天蓋の濃さ（残り 1 秒で薄れる） | G->Now()（配られたサーバー時計） | GameState::Fields[].EndTime（規則の各スキル = XGearCCSkills.cpp:293・441・465・540・1049・1148・1317・1343・1684） | その他（影響あり） | 薄れが出ない |
| XGearCCCombatView7.cpp:126 | AXGearCCCombatView::DrawTuneFields | 天蓋の消え際（0.5 秒） | G->Now()（配られたサーバー時計） | GameState::Fields[].EndTime（規則の各スキル = XGearCCSkills.cpp:293・441・465・540・1049・1148・1317・1343・1684） | その他（影響あり） | 出ない |
| XGearCCCombatView7.cpp:143-144 | AXGearCCCombatView::DrawTuneFields | 衛星攻撃の予告の締まる輪（あと何秒かを形で読む） | G->Now()（配られたサーバー時計） | GameState::Fields[].EndTime（規則の各スキル = XGearCCSkills.cpp:293・441・465・540・1049・1148・1317・1343・1684） ／ GameState::Fields[].StartTime（XGearCCSkills.cpp:1147・1316・1342） | D 秒 遅れる | 輪が D 秒 遅れて締まる = 閉じる前に着弾する |
| XGearCCCombatView7.cpp:166 | AXGearCCCombatView::DrawTuneFields | 加速パネルが「踏める」見え（置いてから 0.3 秒） | G->Now()（配られたサーバー時計） | GameState::Fields[].StartTime（XGearCCSkills.cpp:1147・1316・1342） | D 秒 遅れる | 見えは D 秒 遅れる。踏めるかは刻みの時計 |

### XGearCCVfx.cpp

| 場所 | 関数 | 見える物 | 時計 | 比べる相手 | 遅れの影響 | 補足 |
|---|---|---|---|---|---|---|
| XGearCCVfx.cpp:417 | XGearCCVfx::FoeSeen | 敵の効果を見せるかの門（印の付いた敵は見える扱い） | G->Now()（配られたサーバー時計） | TeamState::Marks[].EndTime（味方だけ・ServerMark ← XGearCCSkills.cpp:555・1724・2154） | ほぼ影響なし | サーバーが印を消す（ServerPrune = XGearCCSkills.cpp:1800）= 正しい時刻に消える |

### XGearCCFx2.cpp

| 場所 | 関数 | 見える物 | 時計 | 比べる相手 | 遅れの影響 | 補足 |
|---|---|---|---|---|---|---|
| XGearCCFx2.cpp:595 | XGearCCFx2::Tick | 重さの計器: 試合の時計で時間を止める | G->Now()（配られたサーバー時計） | Elapsed() >= 口の値 | D 秒 遅れる | 試しの台本 |
| XGearCCFx2.cpp:615 | XGearCCFx2::Tick | 重さの計器: 試合の時計で設定を入れ替える | G->Now()（配られたサーバー時計） | Elapsed() | D 秒 遅れる | 試しの台本 |

### XGearCCSound.cpp

| 場所 | 関数 | 見える物 | 時計 | 比べる相手 | 遅れの影響 | 補足 |
|---|---|---|---|---|---|---|
| XGearCCSound.cpp:1049-1056 | XGearCCSound::SkyT | 音の時刻帯（朝・夕暮れ・夜） | G->Now()（配られたサーバー時計） | Elapsed() ← GameState::MatchStartTime（規則 StartPlaying = XGearCCRules.cpp:218） | D 秒 遅れる |  |
| XGearCCSound.cpp:1764-1771 | XGearCCSound::VoKillSlot | 撃破の声の時刻帯 | G->Now()（配られたサーバー時計） | Elapsed() | D 秒 遅れる |  |
| XGearCCSound.cpp:1533-1536 | XGearCCSound::Tick | 音の聴き比べの切り替え（試合の時計の周期） | G->Now()（配られたサーバー時計） | Elapsed() | D 秒 遅れる | 試しの台本 |
| XGearCCSound.cpp:1905 | XGearCCSound::Tick | [CC-CUE] 出撃の秒読みの残り | G->Now()（配られたサーバー時計） | GameState::PreEndTime（規則 Begin = XGearCCRules.cpp:191-192） | ログ・計器だけ |  |
| XGearCCSound.cpp:724, 852, 1561-1562 | XGearCCSound::Play / Tick | 大事な音でほかを下げる窓（GDuckUntil） | World->GetTimeSeconds()（手元の世界の時計） | 手元で控えた時刻 | 影響なし |  |
| XGearCCSound.cpp:1029 | XGearCCSound::Play | 音の頭の遅らせ（Due） | World->GetTimeSeconds()（手元の世界の時計） | 手元で控えた時刻 | 影響なし |  |
| XGearCCSound.cpp:914, 916 | XGearCCSound::NoteOwn / SinceOwn | 自分で鳴らした音からの秒（世界の出来事の音と重ねない） | World->GetTimeSeconds()（手元の世界の時計） | 手元で控えた時刻 | 影響なし |  |
| XGearCCSound.cpp:2036-2204 | XGearCCSound::Announce ほか | 声の待ち・間引き | 実時間（GetRealTimeSeconds / FPlatformTime） | 手元で控えた時刻 | 影響なし |  |

### XGearCCSoundRole.cpp

| 場所 | 関数 | 見える物 | 時計 | 比べる相手 | 遅れの影響 | 補足 |
|---|---|---|---|---|---|---|
| XGearCCSoundRole.cpp:477 | XGearCCSound（役の音） | 役の音の聴き比べの切り替え | G->Now()（配られたサーバー時計） | Elapsed() の周期 | D 秒 遅れる | 試しの台本 |
| XGearCCSoundRole.cpp:537-545 | XGearCCSound（役の音の台本） | 台本の行を試合の時計で打つ | G->Now()（配られたサーバー時計） | Elapsed() >= 行の時刻 | D 秒 遅れる | 試しの台本 |
| XGearCCSoundRole.cpp:492-498, 781 | XGearCCSound::TickRole / InFoeAnchor | 敵のアンカーに捕まった音 | G->Now()（配られたサーバー時計） | GameState::Fields[].EndTime（規則の各スキル = XGearCCSkills.cpp:293・441・465・540・1049・1148・1317・1343・1684） | ほぼ影響なし | サーバーが区画を配列から消す（XGearCCSkills.cpp:2419-2449）= 正しい時刻に消える |
| XGearCCSoundRole.cpp:733, 745-747 | XGearCCSound::TickRole | 天蓋の内に居る時のこもり | G->Now()（配られたサーバー時計） | GameState::Fields[].EndTime（規則の各スキル = XGearCCSkills.cpp:293・441・465・540・1049・1148・1317・1343・1684） | ほぼ影響なし | サーバーが区画を配列から消す（XGearCCSkills.cpp:2419-2449）= 正しい時刻に消える |
| XGearCCSoundRole.cpp:844-846 | XGearCCSound::TickRole | 区画の続く音（ループ） | G->Now()（配られたサーバー時計） | GameState::Fields[].EndTime（規則の各スキル = XGearCCSkills.cpp:293・441・465・540・1049・1148・1317・1343・1684） | ほぼ影響なし | サーバーが区画を配列から消す（XGearCCSkills.cpp:2419-2449）= 正しい時刻に消える |
| XGearCCSoundRole.cpp:874 | XGearCCSound::TickRole | 進む壁が出た音（出てから 1 秒の内だけ） | G->Now()（配られたサーバー時計） | Wall::WaveT0（XGearCCWall.cpp:169 ← XGearCCSkills.cpp:368） | ほぼ影響なし | 門が D ゆるむ = 途中から見えた壁でも鳴る |

### XGearCCSoundRep.cpp

| 場所 | 関数 | 見える物 | 時計 | 比べる相手 | 遅れの影響 | 補足 |
|---|---|---|---|---|---|---|
| XGearCCSoundRep.cpp:207 | XGearCCSound（連射の音） | 連射の音の聴き比べの切り替え | G->Now()（配られたサーバー時計） | Elapsed() の周期 | D 秒 遅れる | 試しの台本 |

### XGearCCSoundWorld.cpp

| 場所 | 関数 | 見える物 | 時計 | 比べる相手 | 遅れの影響 | 補足 |
|---|---|---|---|---|---|---|
| XGearCCSoundWorld.cpp:95-98 | XGearCCSound::TickWorld | 区画が出た音（終わった区画を飛ばす） | G->Now()（配られたサーバー時計） | GameState::Fields[].EndTime（規則の各スキル = XGearCCSkills.cpp:293・441・465・540・1049・1148・1317・1343・1684） | ほぼ影響なし | サーバーが区画を配列から消す（XGearCCSkills.cpp:2419-2449）= 正しい時刻に消える |
| XGearCCSoundWorld.cpp:120 | XGearCCSound::TickWorld | レイの予告の音の頭出し（遅れて届いた分だけ途中から） | G->Now()（配られたサーバー時計） | GameState::Fields[].EndTime（規則の各スキル = XGearCCSkills.cpp:293・441・465・540・1049・1148・1317・1343・1684） ／ GameState::Fields[].StartTime（XGearCCSkills.cpp:1147・1316・1342） | その他（影響あり） | 頭出しが 0 に張り付く = 予告の音の終わりが着弾に合わない |
| XGearCCSoundWorld.cpp:121 | XGearCCSound::TickWorld | 衛星攻撃の予告の音の間引き（1.2 秒） | G->Now()（配られたサーバー時計） | 手元で控えた SNow | 影響なし | Now どうしの差 |
| XGearCCSoundWorld.cpp:128-132 | XGearCCSound::TickWorld | レイ・衛星攻撃の着弾の音 | G->Now()（配られたサーバー時計） | GameState::Fields[].EndTime（規則の各スキル = XGearCCSkills.cpp:293・441・465・540・1049・1148・1317・1343・1684）。SNow >= EndTime を待つ | D 秒 遅れる | 音が D 秒 遅れる |
| XGearCCSoundWorld.cpp:144-150 | XGearCCSound::TickWorld | 遅れて見えた壁は「固まった」音を鳴らさない門・進む壁の押しの音（1 秒の内） | G->Now()（配られたサーバー時計） | Wall::SolidTime / EndTime（XGearCCWall.cpp:189-190・203-204） ／ Wall::WaveT0（XGearCCWall.cpp:169 ← XGearCCSkills.cpp:368） | ほぼ影響なし | 門が D ゆるむ |
| XGearCCSoundWorld.cpp:158-161 | XGearCCSound::TickWorld | 壁が固まった音 | G->Now()（配られたサーバー時計） | Wall::SolidTime / EndTime（XGearCCWall.cpp:189-190・203-204） | D 秒 遅れる |  |
| XGearCCSoundWorld.cpp:177-178 | XGearCCSound::TickWorld | 壁が寿命で消えた音（終わり − 0.3 秒より後に消えた時） | G->Now()（配られたサーバー時計） | Wall::SolidTime / EndTime（XGearCCWall.cpp:189-190・203-204） | その他（影響あり） | D > 0.3 秒なら鳴らない（消えた時、手元の時計は 終わり − D） |
| XGearCCSoundWorld.cpp:192-200 | XGearCCSound::TickWorld | 可動橋が倒れ始めた音（2 秒の内だけ） | G->Now()（配られたサーバー時計） | GameState::BridgeFallTime（規則 EnterEndgame = XGearCCRules.cpp:228） | ほぼ影響なし | 門が D ゆるむ |
| XGearCCSoundWorld.cpp:202-226 | XGearCCSound::TickWorld | 可動橋が倒れ切った音・軋み | その他 | 手元の橋の角（XGearCCExt::BridgeUpFrac ← XGearCCBoardView.cpp:301） | D 秒 遅れる | 手元の橋が D 遅れ = 音も D 遅れ |

### XGearCCBoardView.cpp

| 場所 | 関数 | 見える物 | 時計 | 比べる相手 | 遅れの影響 | 補足 |
|---|---|---|---|---|---|---|
| XGearCCBoardView.cpp:1728, 1747 | AXGearCCBoardView::TickGlowMix | [CC-GLOWMIX] の t= | G->Now()（配られたサーバー時計） | Elapsed() | ログ・計器だけ |  |
| XGearCCBoardView.cpp:3025 | AXGearCCBoardView::ApplyNight | [CC-NIGHT] の試合の時計 | G->Now()（配られたサーバー時計） | Elapsed() | ログ・計器だけ |  |
| XGearCCBoardView.cpp:3381 | AXGearCCBoardView::ApplySkyFlow | [CC-SKYFLOW] の試合の時計 | G->Now()（配られたサーバー時計） | Elapsed() | ログ・計器だけ |  |
| XGearCCBoardView.cpp:3511 | AXGearCCBoardView::ApplyDark | [CC-DARK] の試合の時計 | G->Now()（配られたサーバー時計） | Elapsed() | ログ・計器だけ |  |

### XGearCCPawn.cpp

| 場所 | 関数 | 見える物 | 時計 | 比べる相手 | 遅れの影響 | 補足 |
|---|---|---|---|---|---|---|
| XGearCCPawn.cpp:2353, 2901, 2926, 2952 | AXGearCCPawn::OnRep_NetOwn / TickNet | 網の計器の行の t=（戻し・HP の届き方・スキルの状態） | G->Now()（配られたサーバー時計） | Elapsed() | ログ・計器だけ | サーバーの行と時刻で突き合わせると D ずれる |
| XGearCCPawn.cpp:3454 | AXGearCCPawn::Tick | [CC-HIT] の gt=（HasAuthority の枝 = サーバー・親だけ） | G->Now()（配られたサーバー時計） | Elapsed() | ログ・計器だけ |  |

### XGearCCWall.cpp

| 場所 | 関数 | 見える物 | 時計 | 比べる相手 | 遅れの影響 | 補足 |
|---|---|---|---|---|---|---|
| XGearCCWall.cpp:192 | AXGearCCWall::ServerStopWave | [CC-SKILL] の t=（サーバーだけ） | G->Now()（配られたサーバー時計） | Elapsed() | ログ・計器だけ |  |

### XGearCCMovement.h

| 場所 | 関数 | 見える物 | 時計 | 比べる相手 | 遅れの影響 | 補足 |
|---|---|---|---|---|---|---|
| XGearCCMovement.h:148 | UXGearCCMovement（メンバ） | 刻みの時計の手掛かり ClkNowS の宣言 | その他 | — | 影響なし | 入れる所 = XGearCCPawn.cpp:3162。🔴 運動・当たりに入る |

### XGearCCHUD.cpp

| 場所 | 関数 | 見える物 | 時計 | 比べる相手 | 遅れの影響 | 補足 |
|---|---|---|---|---|---|---|
| XGearCCHUD.cpp:354-358 | AXGearCCHUD::DrawHUD | 知らせの行「可動橋が倒れる」 | その他 | GameState::BridgeFallTime（規則 EnterEndgame = XGearCCRules.cpp:228） が 0 以上で届いた時（値を見るだけ） | 影響なし | 時計を読まない = 正しい時刻。橋の見え（XGearCCBoardView.cpp:301）は D 遅れ = 知らせが先に出る |
| XGearCCHUD.cpp:1842 | AXGearCCHUD::TickSounds | 可動橋が倒れる音と出来事の帯 | その他 | GameState::BridgeFallTime（規則 EnterEndgame = XGearCCRules.cpp:228） が 0 以上で届いた時（値を見るだけ） | 影響なし | 時計を読まない。HUD4 の経路 |

### XGearCCTeamState.cpp

| 場所 | 関数 | 見える物 | 時計 | 比べる相手 | 遅れの影響 | 補足 |
|---|---|---|---|---|---|---|
| XGearCCTeamState.cpp:63-66, 120-123 | AXGearCCTeamState::IsMarked / MarkHP | 印の判定の助け（Now < EndTime） | G->Now()（配られたサーバー時計） | TeamState::Marks[].EndTime（味方だけ・ServerMark ← XGearCCSkills.cpp:555・1724・2154） | ほぼ影響なし | 時計は呼ぶ側が渡す。サーバーが印を消す（ServerPrune = XGearCCSkills.cpp:1800）= 正しい時刻に消える |

### XGearCCCombatView4.cpp

| 場所 | 関数 | 見える物 | 時計 | 比べる相手 | 遅れの影響 | 補足 |
|---|---|---|---|---|---|---|
| XGearCCCombatView4.cpp:200-232 | AXGearCCCombatView::TickFx4 | 可動橋が倒れている間の塵と火花・倒れ切った瞬間の塵 | その他 | 手元の橋の角（XGearCCExt::BridgeUpFrac ← XGearCCBoardView.cpp:301） | D 秒 遅れる | 手元の橋が D 遅れ = 効果も D 遅れ |


## 2. 表 2: 配られる時刻の欄（サーバーの時計で書く物）

書く所は全部サーバーの規則（UXGearCCRules）。規則の `Now()` = `GS->Now()`（XGearCCRules.cpp:109-112）= サーバーでは本物の世界の時刻。

| 欄 | 持ち主のクラス | 中身 | サーバーが書く所 | 配る条件 | 手元の読み手（表 1） |
|---|---|---|---|---|---|
| MatchStartTime | AXGearCCGameState | 試合が始まった時刻（< 0 = まだ） | XGearCCRules.cpp:218（StartPlaying = Now()）・165（Begin で −1） | DOREPLIFETIME = 全員（XGearCCGameState.cpp:38） | Elapsed() / Remaining() の全部（残り時間・終盤まで・夜・空・暗闇・警告） |
| PreEndTime | AXGearCCGameState | 出撃の秒読みが終わる時刻 | XGearCCRules.cpp:191-192（Begin = Now() + 秒読みの秒） | 全員（:56） | 秒読みの数字（XGearCCHUD.cpp:1315）・秒読みの声（:1857） |
| EndedTime | AXGearCCGameState | 終わった時刻 | XGearCCRules.cpp:235（EndMatch = Now()）・168（−1） | 全員（:41） | Elapsed() の中だけ（MatchStartTime との差 = サーバーの時刻どうし）。手元の時計とは比べていない |
| BridgeFallTime | AXGearCCGameState | 可動橋が倒れ始めた時刻（< 0 = 立っている） | XGearCCRules.cpp:228（EnterEndgame = Now()）・180（−1）・510（リグ） | 全員（:62） | 橋の角（XGearCCBoardView.cpp:301）・倒れ始めの音の門（XGearCCSoundWorld.cpp:197）・値が届いた合図（XGearCCHUD.cpp:354・1842） |
| KillFeed[].Time | AXGearCCGameState（FXGearCCKillRow） | 撃破の時刻 | XGearCCRules.cpp:425（Kill = Now()）。行は 6 行を越えた分だけ消す（:427）= 時刻では消さない | 全員（:59） | 撃破の列 4 種（8 秒）・撃破の印（3 秒 / 1.8 秒）・倒した相手探し |
| Fields[].EndTime | AXGearCCGameState（FXGearCCField） | 区画が終わる時刻 | XGearCCSkills.cpp:293・441・465・540・1049・1148・1317・1343・1684・2129・2372。消す = :2419-2449（Now() >= EndTime）・:1749 | 全員（:63） | 区画の見えの進み・消え際・着弾の見えと音・アンカーの減速（運動）・道（運動） |
| Fields[].StartTime | AXGearCCGameState（FXGearCCField） | 効き始める時刻（0 = すぐ） | XGearCCSkills.cpp:1147（道 = Now() + 0.25）・1316（衛星攻撃）・1342（加速パネル）・2371 | 全員（:63） | 道・パネルの「効いている」見え・道を運動へ入れる窓（XGearCCPawn.cpp:3168） |
| NetSkill.ReadyQ / ReadyE | AXGearCCPawn（FXGearCCNetSkill） | 再使用が明ける時刻 | XGearCCSkills.cpp:2539-2544（TickSkills = 規則の Sk.*ReadyAt を写す） | COND_OwnerOnly（XGearCCPawn.cpp:2131） | 再使用の残り秒（3 種の見え）・「使えない」音・アーマーブレイクの窓 |
| NetSkill.StunUntil / SealUntil / BreakUntil | AXGearCCPawn | 麻痺・封印・破甲の終わり | XGearCCSkills.cpp:2487-2492（差が 0.08 秒を越えた時だけ書く） | COND_OwnerOnly | 状態の残り秒（2 種の見え） |
| NetSkill.RespawnAt | AXGearCCPawn | 復帰する時刻（−1 = 無い） | XGearCCSkills.cpp:2493-2495（Now() + RespawnInOf(P)）。元 = XGearCCRules.cpp:431（Homes[].RespawnAt = Now() + 待ち） | COND_OwnerOnly | 復帰の残り秒（HUD4・HUD3・板・帯 = 4 種） |
| NetSkill.AltLockUntil | AXGearCCPawn | ジャマーが透明になれない終わり | XGearCCSkills.cpp:2520 | COND_OwnerOnly | 4 枠目の残り秒・縮む輪 |
| NetSkill.AltReady | AXGearCCPawn | 道の再使用が明ける時刻 | XGearCCSkills.cpp:2521 | COND_OwnerOnly | 4 枠目の「使える」明るさ |
| NetOwn.ClkStep | AXGearCCPawn（FXGearCCNetOwn） | その入力を踏んだサーバーの刻みの時計（× 刻み = 秒） | XGearCCPawn.cpp:2723・2741（TickNet・サーバーの側） | COND_OwnerOnly（XGearCCPawn.cpp:2137） | 運動の照合（XGearCCMovement.cpp:1197-1203）= ここで手元の刻みの時計が正解に合う |
| NetOwn.OwnStopClk / OwnStopT0 | AXGearCCPawn | 自分の進む壁を止めた刻みの時計・どの壁か | XGearCCPawn.cpp:2724・2742 | COND_OwnerOnly | 運動の照合（値どうし） |
| Marks[].EndTime | AXGearCCTeamState（FXGearCCMark） | 印が終わる時刻 | XGearCCTeamState.cpp:72-75（ServerMark ← XGearCCSkills.cpp:555・1724・2154）。消す = ServerPrune（XGearCCSkills.cpp:1800） | 味方だけ（IsNetRelevantFor = 同じチームの接続）・10 回 / 秒 | 印の判定（名札・HP の棒・輪・写し）・スキャンの輪 |
| Lands[].EndTime | AXGearCCTeamState（FXGearCCLandPlan） | 着地の予定が終わる時刻 | XGearCCTeamState.cpp:99-103（ServerLand ← XGearCCSkills.cpp:2535・XGearCCGameMode.cpp:2132） | 味方だけ | 着地の予定の印 |
| SolidTime / EndTime | AXGearCCWall | 壁が固まる時刻・崩れる時刻 | XGearCCWall.cpp:203-204（ServerInit ← XGearCCSkills.cpp:411）・176-177（進む壁の初め = 1e9 / 2e9）・189-190（止まった時 = Now + 0.25） | 全員（bAlwaysRelevant・10 回 / 秒・XGearCCWall.cpp:70-71） | 壁の当たり（運動）・生える見え・固まった音・寿命の音 |
| WaveT0 | AXGearCCWall | 進む壁が進み始めた時刻 | XGearCCWall.cpp:169（ServerInitWave ← XGearCCSkills.cpp:368・2360） | 全員（:78） | 進む壁の位置の見え・押し出し（運動 = 刻みの時計で読む）・出た音の門 |
| RespawnAtTime | AXGearCCPlayerState | 復帰する時刻 | 書く所 0（コメントにも「書く所 0 の欄」） | COND_OwnerOnly（XGearCCGameState.cpp:85） | 読む所 0 = 使っていない欄 |

### 時刻ではない物（参考）

- 長さ（秒）で配る物 = 遅れの影響なし: GameState の `MatchLengthSec`・`EndgameAtSec`。NetOwn の残り秒（`BoostIdleT`・`DropT`・`FlyGraceT`・`FlyAutoT`・`ExtT`・`DashT`・`DashCdT`・`PanT`・`PanCdT`・`PanOwnT`）= 運動の状態の残りで、刻みごとに減らす。アサルトの Q の残り秒はこの `DashCdT` を読む = 遅れない（XGearCCHUD.cpp:457・XGearCCHUDLook.cpp:1610・2267）。
- 値で届く合図 = 正しい時刻: `Phase`（相）・`bDead`・`StatusBits`・`CoreOwner`・`SubOwner`・`Winner`・区画と印の配列の出入り・壁のアクタの出入り。
- 配らない時刻（サーバーだけ）: `Sk.*ReadyAt`・`Sk.*Until`・`DecoyEndTime`・`LastFireT`・`Marks[].HpEndTime`（NotReplicated）。

### 表 1 に入れなかった所（サーバーだけが走る）

- 規則 UXGearCCRules = XGearCCRules.cpp（`Now()`・`Elapsed()`・`MatchT()` を含む行 109）・XGearCCSkills.cpp（160）・XGearCCCombat.cpp（12）。
- bot = XGearCCBots.cpp（14）・XGearCCBotEye.cpp（1）。
- GameMode = XGearCCGameMode.cpp（`Now()` / `Elapsed()` 15 行・世界と実時間 28 行）。リザルトへ進む待ち（:2573 = `Now() − EndedTime`）もここ = サーバーの時計どうし。
- XGearCCWall.cpp:303-394・397-424（`HasAuthority()` の枝 = 止まる決め・生え始めの節の決め・時間で崩す）。
- XGearCCPawn.cpp:2210-2222（ServerRequestRole）・2700-2745（TickNet のサーバーの側）。
- 上の行の数は grep の一致した行の数（読み手の数ではない）。

## 3. 付表: 機械的に拾った残りの行（手元の時計どうし・ログ）

- 拾い方 = `Now()`・`Elapsed()`・`Remaining()`・`GetTimeSeconds()`・`GetRealTimeSeconds()`・`FPlatformTime::`・`GetDeltaSeconds()`・`GFrameCounter` を含む行のうち、表 1 に入っていない行。
- `Now()`・`Elapsed()` を含む行でここに在る物は、全部 UE_LOG の行（ログの t= の値）か、重さの計器。
- 関数名は近くの定義から機械的に付けた（名前空間の中の関数は外れる事がある）。
- 種類: 「見え・音」= 手元で控えた時刻との差・周期の揺れ（サーバーの時刻と比べていない）/ 「ログ」= ログの間隔・重さの計器。

| ファイル | 関数（機械的） | 時計 | 種類 | 行 |
|---|---|---|---|---|
| XGearCCBoardView.cpp | AXGearCCBoardView::BeginView | 実時間 | 見え・音（影響なし） | 341 |
| XGearCCBoardView.cpp | AXGearCCBoardView::TickViewLook | 実時間 | 見え・音（影響なし） | 514 |
| XGearCCBoardView.cpp | AXGearCCBoardView::TickGlowMix | DeltaSeconds | 見え・音（影響なし） | 1707 |
| XGearCCBoardView.cpp | AXGearCCBoardView::TickBoardV2 | 実時間 | ログ・計器 | 1849, 1855 |
| XGearCCBoardView.cpp | AXGearCCBoardView::TickDark | 世界 | ログ・計器 | 3596, 3640 |
| XGearCCCfg.cpp | HudMock | フレーム番号 | 見え・音（影響なし） | 629, 630 |
| XGearCCCfg.cpp | Hud4TeamColor | フレーム番号 | 見え・音（影響なし） | 660, 661, 662, 663 |
| XGearCCCombatView.cpp | AXGearCCCombatView::AddShot | 世界 | ログ・計器 | 82 |
| XGearCCCombatView.cpp | AXGearCCCombatView::Tick | 世界 | 見え・音（影響なし） | 130, 300, 428, 613, 726, 742, 767, 834, 895 |
| XGearCCCombatView.cpp | AXGearCCCombatView::Tick | Now() / Elapsed() | ログ・計器 | 1186 |
| XGearCCCombatView.cpp | AXGearCCCombatView::LoadP3Assets | 実時間 | ログ・計器 | 1333 |
| XGearCCCombatView.cpp | AXGearCCCombatView::LoadP3Assets | 実時間 | 見え・音（影響なし） | 1350 |
| XGearCCCombatView.cpp | AXGearCCCombatView::AddWreckAt | 世界 | 見え・音（影響なし） | 1395, 1434 |
| XGearCCCombatView.cpp | AXGearCCCombatView::AddHitFlash | 世界 | 見え・音（影響なし） | 1522 |
| XGearCCCombatView2.cpp | AXGearCCCombatView::AddHullGlow | 世界 | 見え・音（影響なし） | 51 |
| XGearCCCombatView2.cpp | AXGearCCCombatView::TickFx2 | 世界 | 見え・音（影響なし） | 164 |
| XGearCCCombatView3.cpp | AXGearCCCombatView::TickFx3 | 世界 | 見え・音（影響なし） | 45, 155, 162, 164 |
| XGearCCCombatView4.cpp | AXGearCCCombatView::TickFx4 | 世界 | 見え・音（影響なし） | 61 |
| XGearCCCombatView4.cpp | AXGearCCCombatView::TickFx4 | 実時間 | 見え・音（影響なし） | 334 |
| XGearCCCombatView5.cpp | AXGearCCCombatView::TickX2Shields | 世界 | 見え・音（影響なし） | 121 |
| XGearCCCombatView5.cpp | AXGearCCCombatView::DrawX2Drone | 世界 | 見え・音（影響なし） | 241 |
| XGearCCCombatView5.cpp | AXGearCCCombatView::DrawX2Fields | 世界 | 見え・音（影響なし） | 364 |
| XGearCCCombatView5.cpp | AXGearCCCombatView::X2Add | 世界 | ログ・計器 | 380 |
| XGearCCCombatView5.cpp | AXGearCCCombatView::TickX2Field | 世界 | 見え・音（影響なし） | 496 |
| XGearCCCombatView6.cpp | AXGearCCCombatView::GapCanopyHit | 世界 | 見え・音（影響なし） | 114 |
| XGearCCCombatView6.cpp | AXGearCCCombatView::GapCanopyHit | 世界 | ログ・計器 | 119, 127 |
| XGearCCCombatView6.cpp | AXGearCCCombatView::GapBlast | 世界 | ログ・計器 | 156 |
| XGearCCCombatView7.cpp | AXGearCCCombatView::DrawTuneFields | 世界 | 見え・音（影響なし） | 120 |
| XGearCCDark.cpp | XGearCCDark::NowT | 世界 | 見え・音（影響なし） | 56 |
| XGearCCDark.cpp | XGearCCDark::NoteStrike | 世界 | 見え・音（影響なし） | 154 |
| XGearCCExt.cpp | RefreshAssetVisible | 世界 | 見え・音（影響なし） | 856 |
| XGearCCFx2.cpp | (file scope) | フレーム番号 | 見え・音（影響なし） | 186, 187 |
| XGearCCFx2.cpp | ShieldHit | 世界 | 見え・音（影響なし） | 301 |
| XGearCCFx2.cpp | Skill | 世界 | 見え・音（影響なし） | 420 |
| XGearCCFx2.cpp | Field | 世界 | 見え・音（影響なし） | 438 |
| XGearCCFx2.cpp | GapFx | 世界 | 見え・音（影響なし） | 479 |
| XGearCCFx2.cpp | Preload | 実時間 | ログ・計器 | 524, 575 |
| XGearCCFx2.cpp | Tick | 実時間 | 見え・音（影響なし） | 586 |
| XGearCCFx2.cpp | Tick | 実時間 | ログ・計器 | 601 |
| XGearCCFx2.cpp | Tick | 世界 | ログ・計器 | 630 |
| XGearCCFx2.cpp | Tick | 世界 | 見え・音（影響なし） | 663 |
| XGearCCFx2.cpp | Flinch | 世界 | 見え・音（影響なし） | 719 |
| XGearCCFx2.cpp | Flinch | フレーム番号 | ログ・計器 | 723 |
| XGearCCFx2.cpp | CameraTick | 世界 | 見え・音（影響なし） | 821 |
| XGearCCFx2.cpp | AimLog | フレーム番号 | 見え・音（影響なし） | 913 |
| XGearCCFx2.cpp | Mark | フレーム番号 | 見え・音（影響なし） | 921 |
| XGearCCFx2.cpp | Mark | フレーム番号 | ログ・計器 | 923 |
| XGearCCFx2.cpp | LogStat | 世界 | 見え・音（影響なし） | 930 |
| XGearCCHUD.cpp | XGearCCHudTexTile | 実時間 | ログ・計器 | 115 |
| XGearCCHUD.cpp | XGearCCHudTexTile | 実時間 | 見え・音（影響なし） | 119 |
| XGearCCHUD.cpp | AXGearCCHUD::DrawHUD | 実時間 | 見え・音（影響なし） | 190, 196, 200 |
| XGearCCHUD.cpp | AXGearCCHUD::DrawHUD | DeltaSeconds | 見え・音（影響なし） | 194, 554 |
| XGearCCHUD.cpp | AXGearCCHUD::DrawHUD | 実時間 | ログ・計器 | 223, 225, 235, 266, 274 |
| XGearCCHUD.cpp | AXGearCCHUD::DrawHUD | フレーム番号 | 見え・音（影響なし） | 538 |
| XGearCCHUD.cpp | AXGearCCHUD::DrawHUD | 世界 | 見え・音（影響なし） | 567, 1070 |
| XGearCCHUD.cpp | AXGearCCHUD::TickSounds | DeltaSeconds | 見え・音（影響なし） | 1897 |
| XGearCCHUD.cpp | AXGearCCHUD::DrawMatchExtras | 世界 | ログ・計器 | 2072, 2075, 2088 |
| XGearCCHUDLook.cpp | AXGearCCHUD::LookFrameEnd | 実時間 | ログ・計器 | 980, 982 |
| XGearCCHUDLook.cpp | AXGearCCHUD::LookFrameEnd | 世界 | ログ・計器 | 1008, 1010, 1018, 1084, 1086, 1088, 1198, 1200 |
| XGearCCHUDLook.cpp | AXGearCCHUD::LookFrameEnd | 実時間 | 見え・音（影響なし） | 1096, 1177 |
| XGearCCHUDLook.cpp | AXGearCCHUD::DrawPartsSelf | 世界 | 見え・音（影響なし） | 2232, 2380 |
| XGearCCHUDLook.cpp | AXGearCCHUD::DrawPartsSelf | DeltaSeconds | 見え・音（影響なし） | 2233 |
| XGearCCHUDLook.cpp | AXGearCCHUD::DrawGlassTop | 世界 | 見え・音（影響なし） | 2598 |
| XGearCCHUDLook.cpp | AXGearCCHUD::DrawGlassEvent | 世界 | 見え・音（影響なし） | 2827 |
| XGearCCHUDLook.cpp | AXGearCCHUD::DrawRefTop | 世界 | 見え・音（影響なし） | 2914 |
| XGearCCHUDLook.cpp | AXGearCCHUD::DrawGlassSelf | 世界 | 見え・音（影響なし） | 3064 |
| XGearCCHUDLook.cpp | AXGearCCHUD::DrawPartsSheet | 実時間 | ログ・計器 | 3227, 3229 |
| XGearCCHUDLook.cpp | AXGearCCHUD::DrawH3Top | 世界 | 見え・音（影響なし） | 3477 |
| XGearCCHUDLook.cpp | AXGearCCHUD::DrawH3Self | 世界 | 見え・音（影響なし） | 3709 |
| XGearCCHUDLook.cpp | AXGearCCHUD::DrawH4Top | 世界 | 見え・音（影響なし） | 3989 |
| XGearCCHUDLook.cpp | AXGearCCHUD::DrawH4Allies | 実時間 | 見え・音（影響なし） | 4611 |
| XGearCCHUDLook.cpp | AXGearCCHUD::DrawH4Panel | 世界 | 見え・音（影響なし） | 4699 |
| XGearCCHUDLook.cpp | AXGearCCHUD::DrawH4MapV2 | 実時間 | 見え・音（影響なし） | 6767 |
| XGearCCHudWidget.cpp | UXGearCCHudWidget::NativePaint | 実時間 | 見え・音（影響なし） | 606 |
| XGearCCHudWidget.cpp | UXGearCCHudWidget::NativePaint | 実時間 | ログ・計器 | 623 |
| XGearCCPawn.cpp | AXGearCCPawn::TickAllySil | フレーム番号 | 見え・音（影響なし） | 682 |
| XGearCCPawn.cpp | AXGearCCPawn::TickAllySil | 世界 | ログ・計器 | 730, 733, 737, 773 |
| XGearCCPawn.cpp | AXGearCCPawn::TickAllySil | 実時間 | 見え・音（影響なし） | 776 |
| XGearCCPawn.cpp | AXGearCCPawn::TickMouseCapture | DeltaSeconds | 見え・音（影響なし） | 903 |
| XGearCCPawn.cpp | AXGearCCPawn::TickAim | 世界 | 見え・音（影響なし） | 1232 |
| XGearCCPawn.cpp | AXGearCCPawn::ServerRequestRole_Implementation | 世界 | 見え・音（影響なし） | 2212 |
| XGearCCPawn.cpp | AXGearCCPawn::TickNet | Now() / Elapsed() | ログ・計器 | 2782 |
| XGearCCPawn.cpp | AXGearCCPawn::Tick | 世界 | 見え・音（影響なし） | 3681 |
| XGearCCSimStat.cpp | XGearCCSimStat::ScriptSeqInput | 実時間 | ログ・計器 | 103, 110 |
| XGearCCSimStat.cpp | XGearCCSimStat::Report | 実時間 | 見え・音（影響なし） | 138, 145 |
| XGearCCSimStat.cpp | XGearCCSimStat::Pace | 実時間 | 見え・音（影響なし） | 177, 195, 199 |
| XGearCCSimStat.cpp | XGearCCSimStat::Pace | 実時間 | ログ・計器 | 189, 193, 206 |
| XGearCCSkyFlow.cpp | XGearCCSkyFlow::FixedT | 世界 | 見え・音（影響なし） | 46 |
| XGearCCSound.cpp | (file scope) | 実時間 | ログ・計器 | 409, 464, 493, 543, 924 |
| XGearCCSound.cpp | (file scope) | 実時間 | 見え・音（影響なし） | 481, 528, 578 |
| XGearCCSound.cpp | (file scope) | 世界 | ログ・計器 | 887 |
| XGearCCSound.cpp | XGearCCSound::NoteFrameCost | 実時間 | 見え・音（影響なし） | 949 |
| XGearCCSound.cpp | XGearCCSound::ListenerPos | 世界 | 見え・音（影響なし） | 1077, 1127 |
| XGearCCSound.cpp | XGearCCSound::ListenerPos | Now() / Elapsed() | ログ・計器 | 1132 |
| XGearCCSound.cpp | XGearCCSound::ListenerPos | 実時間 | 見え・音（影響なし） | 1339 |
| XGearCCSound.cpp | XGearCCSound::NoteOwnShot | 世界 | 見え・音（影響なし） | 1469 |
| XGearCCSound.cpp | XGearCCSound::NoteOwnSurfaceHit | 世界 | 見え・音（影響なし） | 1510 |
| XGearCCSound.cpp | XGearCCSound::Tick | Now() / Elapsed() | ログ・計器 | 1541 |
| XGearCCSound.cpp | XGearCCSound::Tick | 実時間 | 見え・音（影響なし） | 1811, 1944 |
| XGearCCSound.cpp | XGearCCSound::Tick | 実時間 | ログ・計器 | 1939, 1942 |
| XGearCCSoundAmb.cpp | (file scope) | 世界 | 見え・音（影響なし） | 136 |
| XGearCCSoundAmb.cpp | (file scope) | 実時間 | ログ・計器 | 137, 175, 184, 211, 226 |
| XGearCCSoundAmb.cpp | (file scope) | 実時間 | 見え・音（影響なし） | 187 |
| XGearCCSoundAmb.cpp | Tick | 実時間 | ログ・計器 | 309, 451 |
| XGearCCSoundAmb.cpp | Tick | 実時間 | 見え・音（影響なし） | 314 |
| XGearCCSoundRep.cpp | (file scope) | 実時間 | ログ・計器 | 143, 159 |
| XGearCCSoundRep.cpp | (file scope) | Now() / Elapsed() | ログ・計器 | 213 |
| XGearCCSoundRep.cpp | (file scope) | 世界 | ログ・計器 | 235 |
| XGearCCSoundRep.cpp | (file scope) | 世界 | 見え・音（影響なし） | 244, 311 |
| XGearCCSoundRep.cpp | XGearCCSound::Rep1Silence | 世界 | ログ・計器 | 366 |
| XGearCCSoundRep.cpp | XGearCCSound::RepHitTaken | 世界 | 見え・音（影響なし） | 414 |
| XGearCCSoundRep.cpp | XGearCCSound::TickRep | 実時間 | ログ・計器 | 430, 441 |
| XGearCCSoundRep.cpp | XGearCCSound::TickRep | 世界 | 見え・音（影響なし） | 444 |
| XGearCCSoundRole.cpp | (file scope) | 世界 | ログ・計器 | 326, 425, 449 |
| XGearCCSoundRole.cpp | (file scope) | Now() / Elapsed() | ログ・計器 | 483 |
| XGearCCSoundRole.cpp | (file scope) | 世界 | 見え・音（影響なし） | 553 |
| XGearCCSoundRole.cpp | XGearCCSound::RoleSilence | 世界 | 見え・音（影響なし） | 583 |
| XGearCCSoundRole.cpp | XGearCCSound::RoleSilence | 世界 | ログ・計器 | 599 |
| XGearCCSoundRole.cpp | XGearCCSound::RoleBarrierBlock | 世界 | 見え・音（影響なし） | 663 |
| XGearCCSoundRole.cpp | XGearCCSound::TickRole | 実時間 | ログ・計器 | 710, 971 |
| XGearCCSoundRole.cpp | XGearCCSound::TickRole | 実時間 | 見え・音（影響なし） | 729 |
| XGearCCSoundRole.cpp | XGearCCSound::TickRole | 世界 | 見え・音（影響なし） | 731 |
| XGearCCVfx.cpp | (file scope) | 実時間 | 見え・音（影響なし） | 85 |
| XGearCCVfx.cpp | (file scope) | 世界 | 見え・音（影響なし） | 115 |
| XGearCCVfx.cpp | (file scope) | フレーム番号 | 見え・音（影響なし） | 131, 132 |
| XGearCCVfx.cpp | TracerEnd | 世界 | 見え・音（影響なし） | 221 |
| XGearCCVfx.cpp | Preload | 実時間 | ログ・計器 | 229, 252 |
| XGearCCVfx.cpp | PreloadP3 | 実時間 | ログ・計器 | 260, 265 |
| XGearCCVfx.cpp | StageTick | 実時間 | ログ・計器 | 314, 322 |
| XGearCCVfx.cpp | StageTick | 実時間 | 見え・音（影響なし） | 317 |
| XGearCCVfx.cpp | LogStat | 世界 | 見え・音（影響なし） | 380 |
| XGearCCWall.cpp | AXGearCCWall::Tick | Now() / Elapsed() | ログ・計器 | 420 |

付表の数: DeltaSeconds 見え・音 = 6 行・Now() ログ = 7 行・フレーム番号 ログ = 2 行・フレーム番号 見え・音 = 14 行・実時間 ログ = 48 行・実時間 見え・音 = 32 行・世界 ログ = 30 行・世界 見え・音 = 68 行

## 4. 数のまとめ

- 数え方 = 表 1 は行の数（1 行 = 1 つの見え・音・予測）。付表は grep の一致した行の数。読みの回数ではない。
- 影響の欄は式から読んだ物 = 未測定。

| 時計 | 表 1（件） | 長く出る | 遅れる | その他 | ほぼ影響なし | 影響なし | ログ | 付表（行） |
|---|---|---|---|---|---|---|---|---|
| G->Now()（配られたサーバー時計） | 143 | 33 | 41 | 21 | 32 | 2 | 14 | 7 |
| World->GetTimeSeconds()（手元の世界の時計） | 22 | 0 | 0 | 0 | 0 | 21 | 1 | 98 |
| 実時間（GetRealTimeSeconds / FPlatformTime） | 13 | 0 | 0 | 0 | 0 | 13 | 0 | 80 |
| 出来事で始めた手元のタイマー（DeltaSeconds） | 4 | 0 | 0 | 0 | 0 | 4 | 0 | 6 |
| その他 | 14 | 0 | 2 | 0 | 5 | 7 | 0 | 16 |
| 合計 | 196 | 33 | 43 | 21 | 37 | 47 | 15 | 207 |

- 遅れの影響がある行 = 97 件。内わけ: プレイヤーに見える・聞こえる・予測に入る物 83 件（表 1b）・時計の定義 3 件（XGearCCGameState.h）・試しの台本 11 件。
- 表 1b の 83 件のうち: HUD4 の経路 15 件・🔴 運動と当たりに入る 4 件。
- 影響がある行は全部 `G->Now()` を読む行（Elapsed / Remaining 経由も）か、その値で動く手元の橋の角を読む行。世界の時計・実時間・手元のタイマーの行に影響は無い。
- 「ほぼ影響なし」= 手元の時計では切れないが、サーバーが物（区画・印・壁）を正しい時刻に消すので見えは切れる行 と、門が D ゆるむだけの行。
