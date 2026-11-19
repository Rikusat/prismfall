# docs/85 — ネットワーク(オンライン対戦)の調査

> 🔴 訂正(Ric 2026-11-17): CORE CONQUEST は **4 vs 4(8 機)**。本文の人数は直した(帯域と費用の概算は 10 機で出した物が残っている所があり、8 機ならその 8 割と読む)。

- 起案: 調査担当(AI) / 読み手: Ric
- 調査日: 2026-11-17 / 対象: UE 5.7.4(C++)・CORE CONQUEST(4 vs 4)・PRISMFALL(最大 27 機)
- 注意: UE の網まわりは版ごとに変わる。各項に**情報の日付**を添える。公式文書のページは今「5.9 版」表示で、5.7 と違う所があり得る。

---

## 結論(5 行)

1. **サーバーが正(サーバー権威)+自機だけ手元で先読み(予測)+他機は補間**、が基本形。UE は元々この形で、P2P の同期(ロックステップ)は Chaos 物理が決定的でないので向かない。
2. 移動の土台は **「自前の運動(キネマティック)+入力を構造体で送る形」に今すぐ寄せる**。Mover 2.0 は Epic が「将来の本命」と言うが 5.8 でも**実験的(Experimental)のまま**。Chaos の物理予測(再計算)は 1 機ごとに重く、27 機には向かない。
3. 置換えの手段は **標準のアクター複製で足りる**。Iris(新しい複製の仕組み)は 5.7 でベータ扱いだが既定は OFF。10〜27 機の規模なら急ぐ理由は薄い。
4. 最初の公開は **Steam のリッスンサーバー(誰かの PC が親)+Steam 中継(SDR)+ボット埋め** が最安。競技性が要るなら Edgegap 等の**専用サーバー**へ。Hathora は 2026-05 に終了、Unity Multiplay も 2026-03 に終了済み。
5. 今すぐ効く手当て: **橋・ハッチは「サーバー時刻で決まる動き」にする/入力と運動を分ける/固定刻みで動かす/物理の衝突は自前で解く/ボットはサーバーだけで動かす**。最初の試作は「自機 1 機+遅延 100〜200ms で操作感が壊れないか」。

---

## 1. UE5.7 で使える網の手段

用語: **複製(Replication)** = サーバーの値をクライアントへ配る仕組み。**予測** = 返事を待たずに手元で先に動かすこと。**照合(Reconciliation)** = サーバーの答えとずれたら直して、残りの入力をやり直すこと。

| 手段 | 状態(日付) | この作品への向き不向き |
|---|---|---|
| 標準のアクター複製 | 正式。長く使われる。Epic は廃止の予定なし(2026-01 Epic 職員) | ◎ 既に 40 機で 15〜24KB/s を実測済み。まずはこれで良い |
| Iris(新複製) | 5.7 で実験→**ベータ**、標準で組込み・既定は OFF(2026-01 Epic 職員)。ただし公式文書(5.9 版表示)は今も「Experimental」と書く=**表記が食い違う** | △ 大人数・広い世界向け。27 機なら不要。後で切替可 |
| Network Prediction プラグイン(NPP) | 実験的。Mover の下回り。Iris 対応は **UE5/Main にだけ入った**(2026-09 Epic 職員) | △ 単体で使う例は少ない。Mover 経由で使う物 |
| Mover 2.0 | 5.4 から**実験的**。5.8 でベータを狙ったが**間に合わず**(2026-08 Epic 職員)。「早い段階の企画には勧める」「将来の移動の本命」とも言う。公式文書(5.9 版)も Experimental | ○ 自作の移動モード(ホバー・飛行)を作れ、巻戻し式の予測を持つ。ただし API がまだ変わる |
| Chaos 網物理(Networked Physics) | 3 方式: Default / Predictive Interpolation / **Resimulation(再計算)**。網物理全体が「まだ実験的」(2026-08 Epic 職員) | ✕(27 機) 再計算は CPU と帯域が重い。部品が「今はとても重い」(Epic 側の作者) |
| Chaos 車両+物理予測 | AI 車両が物理予測 ON で動かない不具合(5.8 で直す予定と回答、2026-08)。5.7.3 で再計算の見た目がカクつく不具合 → 5.7.4 で修正 | ✕ 車輪の車ではないホバー機には不要な重さ |
| Physics Replication LOD(距離で方式を切替) | 5.7 にあるが**未完成**。2024 末から開発止まり、2026 中に直す予定(2026-02 Epic) | ✕ 当てにしない |

**速い乗り物について Epic が勧める形**: 「速い乗り物ならこれ」と明言した公式文書は**見つからなかった**。読み取れるのは、(a) 移動は将来 Mover に寄せる、(b) 物理のまま予測したいなら Resimulation、(c) ただし重く実験的、の 3 点。
→ この作品では **「Mover の考え方(入力・同期状態・補助状態を分ける)を真似た自前の運動」** を軸にし、Mover は 5.8/5.9 で再評価、が手堅い。

**版の位置**: 5.8 は 2026-06-17 に出た。5.9 はプレビュー中で、Epic は「UE6 前の最後の版」と言う(2026-08)。Mover の改良(乗り物向けの「付着の複製」など)は main 側に入っている。

---

## 2. 速い機体の予測と、弾の当たり判定

### 2-1. 自機の動き(aim-to-steer)

- 送るのは**マウスの差分ではなく「狙っている向き(ヨー・ピッチ)」と「スロットル・ブースト・射撃・Shift」**。同じ入力列からサーバーと手元が同じ動きを作れることが要。
- **Shift の自由視点はカメラだけの話**にする。進行方向の固定は「入力の 1 ビット」として送る。カメラ自体は複製しない。
- 毎回の送信に**直近の入力を数個重ねて送る**(落ちた包みを補う)。Gaffer 記事・Overwatch 共通の手。
- ずれたら**物理の状態はすぐ直し、見た目だけを数フレームかけて寄せる**(Gaffer)。これで「ガクッ」と戻る見た目を隠す。
- 速度 18.8〜27m/s だと 100ms の遅れで 2〜3m ずれる。旋回半径 5.9m に比べ大きいので、**他機の「補間の遅れ」をどう見せるかが体感の要**。

### 2-2. 弾の当たり判定

| 方式 | 中身 | 向き |
|---|---|---|
| サーバーだけで弾を出す | 撃った人に弾が 1 往復遅れて見える | 簡単だが手応えが悪い |
| 手元に「見せ弾」+サーバーに本物 | 手元で即座に見せ弾。サーバーは遅れの分だけ弾を先へ進めて出す。番号で 2 つを結んで寄せる。**ダメージはサーバーだけが決める** | ◎ まずこれ(Steve Streeting 2024-12) |
| サーバー巻戻し(ラグ補償) | サーバーが各機の過去位置を持ち、撃った人の見ていた時刻に戻して判定 | 速い機体に弾が当たらない不満が出たら足す |

- Overwatch は約 0.5 秒分の位置を持ち、**往復 220ms を超えたら巻戻しを止める**(遮蔽物の陰で倒される理不尽を防ぐ)。上限を決めることが大事。
- 弾速が遅い弾(見える弾)は巻戻しより「見せ弾+先送り」が素直。即着弾の武器だけ巻戻しが要る。

### 2-3. 刻み(Tick)と帯域

| 項目 | 値 | 出典・確度 |
|---|---|---|
| UE サーバーの既定の網刻み | 30Hz(と言われる)。`NetServerMaxTickRate` 等で上げる | 2023 年の利用者情報。Epic 公式の明言は未確認 |
| 1 接続あたり既定の上限 | 100,000 B/s(MaxClientRate 等。上げられる) | Epic 職員 2025-04 |
| Overwatch | 60Hz の固定刻み(大会は約 128Hz) | 2026 記事 |
| 試作の実測 | 40 機で 15〜24KB/s/人 | 本プロジェクト |

**概算(自作の見積もり。実測で確かめる)**: 1 機の 1 回の更新 ≒ 位置+向き+速度で 15〜25 バイト。30Hz なら 1 機 ≒ 0.5〜0.75KB/s。
- CORE CONQUEST 8 機: 約 5〜8KB/s/人+弾・状態 → **10〜20KB/s/人** の見込み。
- PRISMFALL 27 機: 約 14〜20KB/s/人+弾 → **20〜40KB/s/人** の見込み。
- 親(サーバー)の上りは「人数 × 上の値」。9 人に配ると **約 0.2〜0.4MB/s(1.5〜3Mbps)**。リッスンサーバーの親の回線で問題になり得る。

---

## 3. 専用サーバー・リッスンサーバー・中継

| 形 | 費用 | 良い所 | 悪い所 |
|---|---|---|---|
| リッスンサーバー(1 人の PC が親) | ほぼ 0 | 簡単。ボットで空きを埋めやすい | 親が有利。親が抜けると試合終了(UE 標準に親の引継ぎは無い・一般知識)。親の上り回線と CPU 次第 |
| リッスン+Steam 中継(SDR) | 料金の記載は見つからず(要確認) | IP を隠す(DoS 対策)。NAT 越え | 中継で遅延が増える例(27ms→150ms、UE5.6/5.7、2025-12/2026-03)。中継なし直結が 5.6 以降壊れているとの報告あり |
| 専用サーバー(雲) | 下表 | 公平。親抜けなし。不正に強い | 運用・費用・Linux ビルドの手間 |

**専用サーバーの借り先(2026-11 時点)**

| 業者 | 状態 | 値段の目安 |
|---|---|---|
| Edgegap | 継続。UE 対応 | 約 $0.069/vCPU 時(分課金)、転送 $0.10/GB。無料試用あり(1 本・60 分上限) |
| AWS GameLift Servers | 継続 | 例: c6a.large $0.099/時(オハイオ)。第 6 世代以降は転送無料。東京値は未確認 |
| Hathora | **終了**(Fireworks AI が買収、2026-05-05 終了。移行先は Nitrado GameFabric) | — |
| Unity Multiplay | **終了**(2026-03-31)。別会社が引継ぎ予定 | — |
| EOS(Epic Online Services) | 継続。ロビー・セッション等は無料 | サーバー自体の貸出は無い |

**概算(自作)**: 8 人・10 分の試合を 1vCPU で回すと、計算 ≒ $0.012+転送(8 人 × 20KB/s × 600 秒 ≒ 96MB)≒ $0.012 → **1 試合 約 3 円前後**。待機中の台数次第で大きく変わる。

**ロビー・マッチング**: Steam のロビー(ISteamMatchmaking)は Steamworks に含まれる。EOS のロビーも無料で Steam と併用可。

**不正対策**: Easy Anti-Cheat は EOS の一部として**無料の段**がある(上位は有料)。Steam Deck/Linux の扱いは今回未確認。**一番効く不正対策は「ダメージ・得点・占領はサーバーだけが決める」設計そのもの**。リッスンサーバーでは親が不正できるので、ここは限界がある。

---

## 4. 網が「今あるもの」に課す制約

| 仕組み | 問題 | 今の手当て |
|---|---|---|
| 動く跳ね橋(終盤に落ちる) | 橋の位置が手元とサーバーでずれると、自機の予測が橋に当たる/当たらないで食い違い、戻される | 橋は**「開始時刻+曲線」だけを複製**し、各自が `GetServerWorldTimeSeconds` で同じ位置を計算する。物理で落とさない |
| 落下ハッチ・中空コアへの自由落下 | 開閉の時刻ずれ。落下中の動きも予測が要る | 開閉は**サーバーが時刻付きで決める**。落下は移動モードの 1 つとして同じ運動コードで計算 |
| 飛べる役(OPERATOR) | 別の動き方 | **同じ移動部品の「飛行モード」**として作る。途中で別クラスに乗せ替えない |
| 物理風の衝突・ノックバック | Chaos の剛体同士の衝突は予測とかみ合わない。決定的でない | 衝突と押し返しは**自前の計算(速度に加える力)**にし、サーバーで決めて「衝撃イベント」として配る。自機は先に押されて見せてよい |
| ボット | 手元でしか動かない作りだと網で壊れる | **ボットはサーバーだけで考え、操作は人と同じ入力構造体で渡す**。表示は人の機体と同じ複製 |
| 決定的か否か | Chaos は端末間で同じ結果にならない前提 | **全員で同じ計算をする方式(ロックステップ)は採らない**。サーバー権威+状態の送信 |
| PRISMFALL 27 機 | 今 9 ボットで 5〜6ms。サーバーは全機+判定を持つ | 1 機あたりの運動計算を軽く保つ。**予測は自機だけ**、他は補間。遠い機体の更新頻度を下げる(優先度) |
| 網に乗せる捕獲網(capture-by-net) | 捕まえた判定のずれ | 判定はサーバー。手元は「投げた見た目」だけ |

---

## 今の盤面と仕組みへの帰結(早く決めるほど手戻りが減る物)

1. 🔴 **入力と運動を分ける**: 運動コードは「入力構造体+前の状態+刻み幅 → 次の状態」だけで動く形にする。中で直接マウスやキーを読まない。
2. 🔴 **固定刻み**: 運動を描画のフレームから切り離し、例えば 60Hz の固定刻みで回す。FPS で挙動が変わると照合が合わない。
3. 🔴 **状態を小さく数える**: 1 機の状態(位置・向き・速度・ブースト残・モード)を構造体 1 つにまとめる。何バイトか言えるようにする。
4. 🔴 **動く地形は時刻で決める**: 跳ね橋・ハッチ・その他の可動物は「サーバー時刻の関数」にする。
5. 🔴 **衝突は自前**: 機体同士・ノックバックは Chaos 剛体任せにしない。
6. **得点・HP・占領・捕獲はサーバーだけが書く**: 手元は表示とお知らせだけ。
7. **ボットも入力構造体で動かす**: 人と同じ道を通す。
8. **見た目と判定を分ける**: 機体の見た目の位置(なめらかに寄せる)と判定の位置を別に持てる形に。
9. **盤面の広さ**: 数百 m なら 1 マップで全員を常時配って良い。遠い機体の頻度を下げる余地だけ残す。

---

## 推す進め方(段階)

| 段階 | 作る物 | 測る物 | 合格の目安(仮) |
|---|---|---|---|
| S0 下ごしらえ | 上の 1〜3(入力・固定刻み・状態の構造体)を今の 1 台用コードに入れる | 1 台での挙動が変わらないか。運動 1 回の時間 | 体感が今と同じ |
| S1 自機 1 機 | 専用サーバー+クライアント 2(PIE)。自前の予測+照合。網の模擬(遅延 50/100/200ms、損失 1〜5%) | 照合で戻される回数と距離。操作感 | 100ms で違和感なし、200ms で遊べる |
| S2 弾 | 見せ弾+本物の先送り。ダメージはサーバー | 「当たったのに当たらない」率 | 100ms で不満が少ない。足りなければ巻戻し追加 |
| S3 盤面 | 跳ね橋・ハッチ・落下・飛行・衝突 | 橋の上での戻され方、落下時のずれ | 橋の落下時も戻されない |
| S4 人数 | CORE CONQUEST 8 機(ボット込み) → PRISMFALL 27 機 | 帯域(Networking Insights)、サーバーの刻み時間、クライアントの CPU | 1 人 40KB/s 未満、サーバー 1 刻み 33ms 未満 |
| S5 外へ | Steam のリッスンサーバー+SDR で友人と試す。次に Edgegap 試用で専用サーバー | 実回線の遅延、親の上り帯域、切断率 | 日本国内で快適。海外は別判断 |
| S6 版の判断 | Mover(5.8/5.9)を小さく試し、自前運動と比べる | 実装の手間、バグ、帯域 | 明らかに楽なら移す |

**危ない所**
- Mover・NPP・網物理が**実験的**で、版上げで API が変わる。5.7.4 → 5.8/5.9 の移行も手間。
- 中継(SDR)で遅延が増える報告。日本の利用者同士なら直結のほうが速い可能性。
- リッスンサーバーは親の回線と PC に左右され、親抜けで試合が消える。
- 27 機の衝突と捕獲網は、予測のずれが一番見えやすい所。
- AI の実装担当は網のバグを「1 台では再現しない」形で生みやすい。**毎段階で網の模擬を ON にして試す**決まりが要る。

---

## 未確定・確かめが要る所

- Iris の正式な状態: Epic 職員は「5.7 でベータ」(2026-01)、公式文書(5.9 版表示)は「Experimental」。どちらが正しいか未確定。
- Mover が 5.9 正式版でベータになるか(Epic は「2026 年中にベータを狙う」と言ったが 5.8 は逃した)。
- Mover の Iris 対応が 5.8.x/5.9 に入るか(main にだけある、2026-09)。
- 「速い乗り物にはこれ」という Epic の公式推奨は見つからなかった。
- UE5 の既定サーバー刻み 30Hz は利用者の話で、Epic の明言は未確認。
- Steam 中継(SDR)の費用は Steam のページに書かれていない(無料と広く言われるが未確認)。
- SDR を専用サーバーで使うには既知のデータセンターが要る。Edgegap 等が対象かは未確認。
- GameLift の東京の値段、Edgegap の日本の拠点は未確認。
- EAC の Steam Deck/Linux 対応の現状は未確認。
- Rocket League の網物理の講演(GDC 2018)は中身を確かめられなかった(ページは要約のみ)。
- 帯域と 1 試合の費用は**自作の概算**。S1・S4 で実測して置き換える。
- Crux の記事(Hathora/Multiplay の終了日)は競合業者の記事。Hathora 終了は TechSpot でも確認。

---

Sources:
- [Mover in Unreal Engine (Epic 公式, 5.9 版表示)](https://dev.epicgames.com/documentation/unreal-engine/mover-in-unreal-engine)
- [Networked Physics Overview (Epic 公式)](https://dev.epicgames.com/documentation/en-us/unreal-engine/networked-physics-overview)
- [Introduction to Iris in Unreal Engine (Epic 公式)](https://dev.epicgames.com/documentation/unreal-engine/introduction-to-iris-in-unreal-engine)
- [5.7 Iris Strategy (Epic フォーラム, 2026-01)](https://forums.unrealengine.com/t/5-7-iris-strategy/2699685)
- [Any roadmap updates on Mover? (Epic フォーラム, 2026-08)](https://forums.unrealengine.com/t/any-roadmap-updates-on-mover/2833898)
- [Question about the next steps for chaos Mover (Epic フォーラム)](https://forums.unrealengine.com/t/question-about-the-next-steps-for-chaos-mover/2743117)
- [Requesting an ETA on Iris / Mover / NPP compatibility (Epic フォーラム, 2026-09)](https://forums.unrealengine.com/t/requesting-an-eta-on-iris-mover-network-prediction-plugin-compatibility-ue-5-8-2/2841863)
- [Tutorial: Networked Physics - Pawn Tutorial (Epic フォーラム, 2025-11〜12)](https://forums.unrealengine.com/t/tutorial-networked-physics-pawn-tutorial/2657596?page=2)
- [Follow UE Fest Stockholm on Physics Replication LOD (Epic フォーラム, 2026-02)](https://forums.unrealengine.com/t/follow-ue-fest-stockholm-on-physics-replication-lod/2704896)
- [AI controlled vehicles stop working when Physics Prediction is enabled (Epic フォーラム, 2026-08)](https://forums.unrealengine.com/t/ai-controlled-vehicles-stop-working-when-physics-prediction-is-enabled/2835577)
- [Chaos modular vehicle stuttering with resimulation (Epic フォーラム, 2026-03)](https://forums.unrealengine.com/t/chaos-modular-vehicle-stuttering-whis-resimulation/2704763)
- [Mover 2.0 vs Character Movement Component (StraySpark, 2026-04)](https://www.strayspark.studio/blog/mover-2-0-vs-character-movement-component-ue5-7-2026)
- [Unreal Engine 5.8 Released (GameFromScratch, 2026-06)](https://gamefromscratch.com/unreal-engine-5-8-released/)
- [Unreal Engine 5.9 Preview Release Notes (Epic 公式)](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-5-9-release-notes)
- [Networking Overview for Unreal Engine (Epic 公式)](https://dev.epicgames.com/documentation/unreal-engine/networking-overview-for-unreal-engine)
- [Tips on keeping Mover bandwidth down (Epic フォーラム, 2025-04)](https://forums.unrealengine.com/t/do-you-have-any-tips-on-keeping-mover-bandwidth-down/2521019/2)
- [Max server and client tick rate can't be more than 30 (Epic フォーラム, 2023)](https://forums.unrealengine.com/t/max-server-and-client-tick-rate-in-defaultengine-ini-cant-be-more-than-30/1228138)
- [Unreal Network Prediction for Projectiles (Steve Streeting, 2024-12)](https://www.stevestreeting.com/2024/12/12/unreal-network-prediction-for-projectiles/)
- [Game Backend Deep Dive - Overwatch netcode (Edgegap, 2026-03)](https://edgegap.com/blog/game-backend-deep-dive-overwatch-2016-netcode-architecture-rollback)
- [State Synchronization (Gaffer On Games, 2015)](https://gafferongames.com/post/state_synchronization/)
- [Using Steam Sockets in Unreal Engine (Epic 公式)](https://dev.epicgames.com/documentation/unreal-engine/using-steam-sockets-in-unreal-engine)
- [Steam Networking (Steamworks 文書)](https://partner.steamgames.com/documentation/networking)
- [Steam Datagram Relay (Steamworks 文書)](https://partner.steamgames.com/doc/features/multiplayer/steamdatagramrelay)
- [Steam Datagram Relay (Valve Developer Wiki)](https://developer.valvesoftware.com/wiki/Steam_Datagram_Relay)
- [Steam Networking Without Relays Is Broken in UE5.6 (Epic フォーラム, 2025-12/2026-03)](https://forums.unrealengine.com/t/steam-networking-without-relays-is-broken-in-ue5-6/2683846)
- [Edgegap Pricing](https://edgegap.com/pricing)
- [Amazon GameLift Servers Pricing](https://aws.amazon.com/gamelift/servers/pricing/)
- [State of Game Backends 2026 (Crux, 競合業者の記事)](https://crux.supercraft.host/blog/game-backend-2026-q2-state-of-the-stack/)
- [Stormgate servers go dark following AI-focused hosting (TechSpot)](https://www.techspot.com/news/111969-stormgate-servers-go-dark-following-ai-focused-hosting.html)
- [Licensing Easy Anti-Cheat (easy.ac)](https://easy.ac/licensing)
- [EOS Launches Free In-Game Voice and Easy Anti-Cheat (Epic)](https://www.epicgames.com/site/news/epic-online-services-launches-free-in-game-voice-and-easy-anti-cheat)
- [It IS Rocket Science! The Physics of Rocket League Detailed (GDC 2018)](https://www.gdcvault.com/play/1024972/)
