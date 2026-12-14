XGEAR_HUD4_parts_v2(2026-12-13・設計ディレクター作)
================================================

v1 からの変更(Ric 2026-12-13 21:44「少しずれてるのを直してください」)
- ストアの枠 3 つ(item_slot / item_slot_selected / item_slot_bought)は、元の画では別々に描かれていて、線の箱の大きさ(120×111 / 114×110 / 115×110)と位置がそろっていなかった。
  → 普通の枠を 1 つの型にし、選択中(自チームの色に塗って淡い光)と買った後(チェックの印を足す)をそこから作り直した。3 つとも PNG の大きさ・線の位置・板の形・照りが同じ。
- 枠の中を正方形にそろえた(線の箱 121 × 121・縦を約 8 % 伸ばした)。
- item_slot_selected の赤の版 = parts_red/XGEAR_HUD4_item_slot_selected_red.png(#ff4a6a)。買った後の赤の版は要らない(チームの色を持たない)。
- 置き方: 枠どうしは「線の箱」で等間隔に並べる(PNG の端ではなく)。アイコンは線の箱の中央に、一辺の約 80 %。[キー] と値段は枠の下(見本 = item_icons の ref)。


由来
- 見本 = ref/XGEAR_HUD4_goal_roughG.png(ラフ G・Ric 採用 2026-12-13 20:55)。記録 = docs/94 §2.15。
- 部品の元 = ref/XGEAR_HUD4_parts_sheet_source_v1.png(部品の一覧 v1・Ric「OK です」2026-12-13 19:59・ChatGPT のチャット「HUDデザイン調整」で作った自社の画)。
- 元の画は金寄りだったので、配色を白(と透明)に直した(Ric 2026-12-13 20:15)。形は元のまま。
- 字・数・文字は入っていない(UE が描く)。書体は HUD3 と同じ Chakra Petch Italic。

層(1 つの部品 = 最大 4 枚)
- parts/XGEAR_HUD4_<名>.png       線・節・色の帯。白(わずかに冷たい白)。板の中は透明。
- masks/XGEAR_HUD4_<名>_mask.png  板の形(白)。ここに UE で「すりガラス」を掛ける。
- glints/XGEAR_HUD4_<名>_glint.png 板の上の縁の細い照り(白)。強さは UE の口で。
- parts_red/XGEAR_HUD4_<名>_red.png 自チームが赤の時の版(青の帯 → 赤 #ff4a6a 寄り)。
  重ねる順(下から): 景色 → mask の所にすりガラス → glint → parts(線)→ 字。

すりガラス(Ric の判定 = D「すりガラス + 縁の照り」・透明感はラフ G)
- UE で口(数)を持ち、確認部屋で詰める。下見の数(ref/XGEAR_HUD4_glass_preview.jpg を作った数・1672 px 幅の画で)= 既定の案:
  1. 後ろのぼかしの強さ   ガウスの半径 6 px(1920 幅なら約 7)
  2. 板の白の混ぜ         6 %(ラフ F は約 12 %・上限の見本)
  3. 板の暗い色           #0A0E16 を 18 %
  4. 上の縁の照り         55 %
  5. 斜めの淡い反射       5 %
  6. 字の後ろの淡い影     既定 0(明るい昼の空で字が沈む時に上げる)
- 作り方(後ろのぼかしの処理・部品ごとか 1 枚にまとめるか)は CC が ms を測って決める。盤面 B の最低 75 fps の線を守る。

色の決まり
- 線・節・照り = 白。金は使わない。
- チームの色(青・赤)= 情報の所だけ(味方の行・自分の枠の選択・シールドの棒・復帰の輪の弧)。自チームが赤なら parts_red。
- 固定の色(赤の版を作らない): coremark_blue / coremark_neutral / coremark_red、score_emblem(左 = 青・右 = 赤の筋)、bar_fill_green(HP)。
- 残高の印(currency_plate の六角)は白にした。金色に戻すかは見本の判定で決める。

部品の一覧(名前・大きさは PNG を見る・parts_manifest.json にも)
- 試合の上: score_emblem(時計と両チームの得点の紋)/ capture_bar(捕り合いの棒)/ coremark_blue・neutral・red
- 左上: ally_list4(味方 4 行の束)/ ally_row(味方 1 行)
- 左下: player_panel(HP とシールド)/ bar_track(空の棒)/ bar_fill_blue / bar_fill_green
- 下の中: purchase_strip(購入と予約の帯)/ skill_slot・skill_slot_selected(Q・E・F・右クリックの 4 つで使い回す)/ keycap・keycap_selected / ult_ring(奥の手の溜まり)/ boost_gauge(ブーストの計器・飛行と突進の時だけ)
- 右上: currency_plate(残高)/ item_slot・item_slot_selected・item_slot_bought(ストアの正方形の枠)/ relic_tag(レリックの札)
- 右下: minimap_frame
- 復帰: respawn_ring(輪と印の台)/ respawn_ring_fill(輪の弧の見本・弧は UE で描く)
- Gather: gather_strip(区切り 5 つ)/ gather_segment(1 区切りの形・UE で埋める)
- 飾り: corner_tl・tr・bl・br(角の金具)/ node_line_short・long(節の丸で終わる線)/ accent_segment(短い差し線・元は金 → 白)

直した所(ディレクター)
- gather_strip: 元の画は区切りが 4 つ → 5 つに描き直した(決まり = 5 ゲージ・docs/100 の Gather)。
- 部品の箱の外にはみ出していた、となりの部品の線を消した。
- mask: 節の丸や細い線の出っ張りを外した。角の節の所は、板の形に少し丸みが残る(線が上に乗るので見えにくい)。

大きさ
- 元の画(1672 × 941)の大きさのまま。ラフ G(同じ 1672 幅)では左下のパネルが約 470 px 幅 = ほぼ 1:1。
  1920 × 1080 では約 1.15 倍、2560 × 1440 では約 1.5 倍に伸ばすことになる。大きく伸ばすとぼけるので、2560 で読めるかは CC が画素で測り、足りない部品は作り直しの一覧に書く(HUD3 の時からの宿題: 左下のパネルと復帰の輪の大きい版)。

守ること
- UI に「PRISMFALL」を書かない。他のゲームの画を写さない・リポジトリに置かない(この zip の画は全部自社のチャットで作った物)。
