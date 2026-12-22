# VFX の磨き込みの下調べ（2026-12-23・CC・Opus 5.6）

Rb の依頼（2026-12-23 02:19）の A。公開されている記事と講演の要約を読んで、**描き方・層・時間の付け方だけ**を取った。画と動画は 1 つも保存していない。形の柄と色の組は写さない。
対象 = スローフィールド（杭と床）/ オーバードライブの金のオーラ / ディフェンダーの壁 / 回復の弾。

## 1. 全部に効く決まり（取る物）

| # | 決まり | どこで読んだか | うちの 4 つに当てると |
|---|---|---|---|
| 1 | **主は 1 つ**。主 = 明るい・輪郭がはっきり・濃い。副 = 暗い・薄い・形がぼけて単純・動きも小さい | LoL の VFX の決まりの紹介（VFX Apprentice）| 場 = 杭が主・床は副・もやは地。オーラ = 帯の先が主。壁 = 立ち上がる刃が主。弾 = 頭が主 |
| 2 | 真っ黒・真っ白を使わない。体は中くらいの明るさ・**いちばん明るい所は一瞬だけ** | 同上 | 場の床の白が明るすぎないか・杭の白飛び |
| 3 | 直線の時間は使わない。**山は寿命の始めの 1/4**・後は滑らかに引く。大きくなる物は log の曲線（すぐ大きく → ゆっくり）= 大きさを読む時間ができる | 同上・Game Developer（God of War / Halo）| 杭の飛び出し・床の広がり・オーラの立ち上がり・壁の割れ |
| 4 | 消える時は**侵食**（しきい値で食っていく）。透明度だけで消さない = 縁が鋭いまま欠ける | WoW の VFX の話（80.lv）・LoL の決まり | 4 つ全部の消え方 |
| 5 | 層は奥から暗い順・手前が明るい・**細かい粒は最後に少しだけ** | WoW・Destiny 2（80.lv）| オーラ・場 |
| 6 | 面の柄は、同じ絵を違う大きさと速さで 2 回重ねて掛ける。見る人に「型紙」が見えたら負け | Destiny 2 | 床・帯・弾の殻 |
| 7 | 急に現れる・急に消える（ポップ）を作らない | Destiny 2 | 4 つ全部の始めと終わり・遠い所の省略 |
| 8 | 白黒にして明るさだけで見る。10 人が同時に出したらどう見えるか | WoW | 試合の距離の画を白黒で |
| 9 | 光（動的ライト）・画面の揺れ・ぼかしは「地面に着いている」事を伝える | Destiny 2 | 場の光が床に落ちるか（Rb の言う「夜に床が光を受けない」）|
| 10 | 形は手で描いたような大きな塊 + 柔らかい所と硬い所を混ぜる。細かいノイズを一面に敷くと安く見える | LoL の決まり・Riot のコンテストの話（80.lv）| 床のシャーベットの粒・帯の筋 |

## 2. 氷・結晶（場の杭と床・壁）

- **ゼリーに見える元 = 雲の柄**。氷に見せたのは「凍った湖の割れ目の柄」。割れ目の絵 1 枚を 3 つに使う = ① 泡を出す所 ② 粗さを変える所 ③ 少しずらした写しを下に敷く（中の割れ目）（UE4 の氷・80.lv 2017-05）。
- 奥行き: 中の層は**表面の下に見える**こと。上に乗って見えると「ほこり」になる（UE4 の割れた氷・80.lv 2017-09）。中を 2 層にして、見る角度で片方がもう片方の後ろから出てくるようにする。層のずれは反射の向きから作る（結晶の材・80.lv 2026-07）。
- 不透明のまま宝石に見せる組み立て（UE5・80.lv 2025-11）: 地の色を暗くして、光る色を重ねて作る = 面の明暗（暗い側の明るさ = 透けて見える量）→ 2 枚目の割れ目（ずらし）→ 2 枚目の法線のきらめき（割れ目の所だけ）→ 空の写り込み（見る向きを面で曲げて空を見る）→ 太陽の向きの透け。
- 縁: 塊ごとに**丸めた縁の法線** = 反射がきれいに割れる。縁は中より粗く = ガラスの光り方（80.lv 2017-09）。見る向きの浅い所は透けさせない（浮いて見える）。
- 反射が弱いと氷に見えない（同じ記事の作者が受けた指摘）。画面の中の反射だけだと、見下ろす時に何も映らない → 空の写り込みを別に足す。
- 杭の出し方（Houdini + UE4・80.lv 2019）: 大きい動きを先に決め、**束ごとにずらして波に見せる**。床が先に割れて持ち上がり、少し遅れて杭。もやと雪の小さい吹き出しを床の動きに合わせる。主の瞬間に**もう 1 枚 大きい跡**を足すと重みが出る。**一部の床は壊さない** = 壊れた所が目立つ。
- 立てた形の根元: 床と杭の間をつなぐ形（盛り上がり・雪の山）を置く。跡の縁はしきい値で欠けさせる（Destiny 2 の床の跡）。

## 3. 雪とシャーベット（床）

- 雪の色は真っ白にしない（目安 = 明るい青灰）。くぼみほど青い（80.lv の UE5 の雪）。
- 浅く見る所はつやと色が付く（見る向きで粗さと色を変える）。
- **きらめき** = 粒ごとに「どの角度で光るか」を決めておき、見る向きと太陽の向きが合った時だけ光る。陰では光らせない。いつも光る点は「描いた点」に見える（同上）。止まっているカメラで明滅させない・カメラが動くと入れ替わる（Wang と Bowles 2016 の要旨）。
- 柔らかく見えるのは 2 段の凹凸（大きい起伏 + 細かい法線）。片方だけだと平たい。

## 4. オーラと帯

- 帯は網で作り、柄を**長さの向きへ**流す。網は曲げておく（平らな板は横から見ると消える）。両面で描く。網を長くしすぎると、終わりに消しにくい（帯の基本の話・realtimevfx）。
- 奥の細い帯を別の速さで流すと厚みが出る（Riot のコンテストの話）。
- 味方に付く強化の効果は「掛かった事・範囲・残り」を伝える。光の強さを残りの時間に合わせて引くと、残りが分かる（LoL の決まりの紹介）。
- ずっと光らせると「技の最中」に見える。強化の間だけ大きく変える（Clarity in League）。

## 5. 弾

- **先の縁がいちばん明るく・いちばん鋭い**。後ろはぼかす。止まった 1 枚でも進む向きが分かる（Clarity in League・LoL の決まり）。
- 先の明るい所のすぐ隣に、暗くて単純な色を置く（LoL の決まり）。
- 回復は緑の側（LoL の決まり）= うちの黄緑はそのまま。

## 6. 割れる・砕ける

- 割れる前に**一瞬の溜め**（光が割れ目を走る）→ 山（いちばん明るい・部品がいちばん多い）→ 大きい破片が先・細かい粉が遅れて落ちる。
- 破片は大小の差を大きく。中の小さすぎる破片は捨てて、輪郭を作る大きい破片を残す（80.lv の UE5 の衝撃）。
- 壊れた所の縁に光る線（割れ目の熱い縁）を残し、すぐ引く（Destiny 2 の交わりの線）。

## 7. 競技の読みやすさ（破ってはいけない側）

- 見える範囲 = 効く範囲。目を引く強さ = 大事さ。避けられる物ほど目立つ（Clarity in League）。
- 動きの無い時の画でも向きが分かる。
- 画質の設定で見え方が変わっても、遊びに効く縁は残す（VALORANT）。

## 8. 読めなかった物・足りない物

- Riot の VFX の決まりの原本（PDF）= リンクが会社の入口へ飛ばされて読めない → 上の「LoL の決まり」は**第三者の紹介記事**から取った。数（明るさや濃さの目安）は載っていない。
- Medium の UX の記事 = 閲覧を断られた。
- 割れる瞬間の長さ（コマ数）を書いた記事は見つからなかった → 長さは手元の決まり（技の発動 300〜600 ms・当たり 80〜150 ms・奥の手 600〜1200 ms）を使う。
- 記事の節の図（ノードの絵）は読んでいない（文だけ）。

## 9. 出典

- LoL の決まりの紹介: https://www.vfxapprentice.com/blog/10-league-of-legends-vfx-design-tips
- Clarity in League（2021-03-12）: https://www.leagueoflegends.com/en-gb/news/dev/clarity-in-league/
- VALORANT のシェーダーと読みやすさ（2020-06-30）: https://www.riotgames.com/en/news/valorant-shaders-and-gameplay-clarity
- God of War / Halo の VFX（2024-10-21）: https://gamedeveloper.com/design/vfx-as-game-design-tools-the-ludology-of-vfx-in-god-of-war-ragnarok-and-halo-infinite
- 氷の杭: https://80.lv/articles/ice-spikes-vfx-production-tips-and-tricks
- 形・色・動き: https://80.lv/articles/vfx-staples-shape-color-and-motion/
- 写実から様式へ: https://80.lv/articles/from-realism-to-stylization-game-vfx-production/
- 結晶の材: https://80.lv/articles/breakdown-how-to-create-an-optimized-and-realistic-crystal-material
- 割れた氷: https://80.lv/articles/how-to-build-cracked-ice-in-material-editor/
- 氷の表し方: https://80.lv/articles/developing-artistic-ice-in-unreal-engine-4/
- 不透明の宝石の肌: https://80.lv/articles/how-to-set-up-emma-frost-style-opaque-diamond-skin-from-fortnite-in-ue5
- 氷の壁（Arm）: https://developer.arm.com/community/arm-community-blogs/b/mobile-graphics-and-gaming-blog/posts/achieving-the-icy-wall-effect-in-the-ice-cave-demo
- 雪の材: https://80.lv/articles/setting-up-a-detailed-snow-shader-in-unreal-engine-5
- 網の帯: https://realtimevfx.com/t/vfx-basics-mesh-soulercoasters/1987
- Destiny 2 の VFX: https://80.lv/articles/destiny-2-vfx-production-tips/
- 雪の衝撃（UE5）: https://80.lv/articles/how-to-create-a-snow-based-impact-vfx-in-ue5
- WoW の VFX: https://80.lv/articles/world-of-warcraft-vfx-overview-from-luis-aguas/
- きらめきの論文の要旨（Wang・Bowles 2016）: https://diglib.eg.org/bitstream/handle/10.2312/sre20161209/049-054.pdf（検索の要旨だけ・本文は読んでいない）
