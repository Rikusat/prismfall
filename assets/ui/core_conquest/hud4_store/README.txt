XGEAR_HUD4_store_v1(2026-12-14・設計ディレクター作)= 説明の欄の焼き込みの字(旧 store_text_v1)+ ガワの部品(shell/)
=======================================================

由来: Ric 2026-12-14 00:56「説明文の文字も UE 製ではなくこのパーツの中に」= ストアの説明の欄の字を、UE で描かずに画に焼き込む。
操作の決まり = docs/100 §9.6(R のストア画面・承認 2026-12-14 00:42)。

大きさ: 全部 2 倍(1672 幅の見本の 2 倍)で作った。UE では 0.5 倍(1080p なら約 0.57 倍)で置く。layout.json に 1 倍の寸法。

frame/(説明の欄の枠・HUD4 の部品と同じ層の分け方)
- XGEAR_HUD4_store_info_panel.png        線・節(白)
- XGEAR_HUD4_store_info_panel_mask.png   板の形(ここにすりガラス = HUD4 の README の口)
- XGEAR_HUD4_store_info_panel_glint.png  上の縁の照り

text/(焼き込みの字・背景は透明・字に細い影つき)
- XGEAR_HUD4_store_info_<品>.png  品ごとの説明の欄の中身(frame と同じ大きさ・同じ原点。重ねるだけ)
  名前・効き目・購入の条件・発動の条件(図つき)・使える回数・マウスの案内(左長押し 購入 / 右長押し 予約)・キーの案内(1-3 選ぶ / G 長押し 基金 / R 閉じる / Esc 閉じる)
  品 = condenser / mega_condenser / respawn_hourglass
- XGEAR_HUD4_store_store_banner.png    R の画面の真ん中の「STORE」と案内
- XGEAR_HUD4_store_reserved_stamp.png  予約中の品の上の「RESERVED」と線(枠 item_slot の線の箱 121 × 121 に合わせた)
- XGEAR_HUD4_store_reserve_label.png   左下の予約の口の見出し

UE が描く物(変わる数・焼き込まない)
- 説明の欄の右上の値段(Chakra Petch Italic Bold・右そろえ・欄の右端から 18 / 上から 18)
- RESERVED の線の下の予約の順(#1〜#3)
- 残高・+50/s・枠の下の値段・基金の秒とベットの数・長押しの輪
- 値段は焼き込みの字の中にも出てくる(購入の条件の「残高 300 以上」など)。値段を変えたら、ディレクターが焼き直す。

注意
- 日本語だけ。ほかの言葉にする時は焼き直す。
- 書体 = Noto Sans CJK(SIL OFL 1.1)・Chakra Petch(SIL OFL 1.1)。


shell/(ガワの部品・Ric 2026-12-14 08:32「ストア(R や G)はまだ購入システムがないのでとりあえずガワだけ用意してください。アイテムの選択枠なども用意して下さい。」)
- XGEAR_HUD4_item_slot_select_white.png   選んだ品の白い枠(数字キーのタップ・R の画面でマウスが指す品)。形は HUD4 の item_slot と同じ(142 × 149・線の箱 121 × 121)。
                                           HUD4 の item_slot_selected(自チームの色)は使わず、こちらを使う(docs/100 §9:「選択状態(白枠)」)。
- XGEAR_HUD4_item_slot_reserved_glass.png  予約中の品の上に当てる濃いすりガラス(item_slot の板の形・#0A0E16 72 %)。UE で後ろのぼかしを足す。上に text/ の RESERVED の印と予約の順(#1〜#3・UE)。
- XGEAR_HUD4_store_reserve_slot.png        左下の予約の口の小さな枠(item_slot の 0.62 倍)。3 つ横に並べ、上に text/ の reserve_label。空の口は不透明度 0.4。口の番号(1〜3)は UE。
- XGEAR_HUD4_store_hold_ring_track.png / _fill.png  長押しの輪(2 倍・半径 44・太さ 10)。fill を材で 12 時から時計回りに 0.8 秒で満たす。
                                           左長押し(買う)= 自チームの色 / 右長押し(予約)= 白。輪の中心 = 品の枠の右下寄り(線の箱の 68 % / 60 % の所)。
- 確かめの画 = ref/XGEAR_HUD4_store_shell_check.jpg

アイテムの絵 = XGEAR_HUD4_item_icons_v5(線の箱の中央に一辺の約 95 %)。ref/ の R の画面の見本は前の版の絵(v4)なので、絵だけ v5 に替えて見る。

R の画面の暗さ = 画面全体に #03050A を 60 %(見本 hud4_store_rmode_mock と同じ)。ストア・説明の欄・予約の口・STORE の帯はその上。

ガワでの動き(購入の仕組みはまだ無い = 残高・シールド・復帰の時間には何も効かない)
- 数字キーのタップ = 白い枠・10 秒で外れる。数字キーの長押し = 輪が満ちて、枠が 1 回だけ光る(買った時の見えの仮)。
- R = 画面を暗く・STORE の帯・1 番を選んだ状態・選んだ品の説明の欄(text/ の焼き込み)。マウスで指した品が白い枠。R / Esc で閉じる。移動はできる・照準と射撃は止まる。
- R の画面で左長押し = 自チームの色の輪 → 満ちたら枠が光る(仮)。右長押し = 白い輪 → 満ちたら品が弧を描いて左下の予約の口へ(ref/hud4_store_reserve_motion)+ 枠に濃いすりガラスと RESERVED #n。予約中の品か口の品を右長押しで外す。
- G 長押し = 基金の帯(HUD4 の gather_strip・区切り 5)が出て 20 秒の秒読み。G タップで区切りが 1 つ埋まる(仮・お金は動かない)。
- 確認部屋で全部の見えを見られるように、状態を切り替える口を持つ(残高・買える/買えない・買った後・予約・基金の埋まり)。
