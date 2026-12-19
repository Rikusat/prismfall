> RI1 段 0 の調べ（2026-12-19・読むだけの調べ役の返りをそのまま保存・コードの行は 99e4e0de の時点）。親（CC）が読み直して確かめた所は DESIGN_ri1.md に書く。

# X-GEAR CC ストア（Redeem）の今の作りの調べ（読むだけ）

コード・docs・UE には触っていません。部品の zip は、スクラッチの空のフォルダ（`C:\Users\佐藤　陸\AppData\Local\Temp\claude\dc90ace8c32ba409\267517e0-2cb4-4a34-a600-61210131c463\scratchpad\z_store` と `...\scratchpad\z_role`）へ展開して画を読みました。`C:\xgear_tools\ref_private\` は開いていません。
以下、パスは特に書かない限り `C:\Users\佐藤　陸\prismfall\prismfall\` からの相対で、C++ は `tools/ue/cpp_src/XGear/` の下です。

**一言でまとめると**
- 今のストアはガワだけで、状態は全部 HUD のメンバー（手元だけ）に在ります。網に乗る物は 0 です。
- 品の番号（0〜2）と枠の番号が、全部の所で同じ数として使われています。循環にするには「枠 → 品」の対応表が要ります。
- 焼き込みの字は、6 枚中 5 枚が焼き直しか撤去です（説明の欄 3 枚・RESERVED の印・予約の口の見出し）。焼き直しが要らないのは STORE の帯だけです。
- UE が描く字にも「予約」が 1 か所在ります（`XGearCCHUDLook.cpp:4385`）。

---

## 1. 状態の持ち方

**状態の変数は全部 `AXGearCCHUD` のメンバー**（`XGearCCHUD.h:105-126`）です。GameMode・Pawn・GameState には在りません。

| 変数 | 置き場 | 中身 |
|---|---|---|
| `bStOpen` | `XGearCCHUD.h:107` | R の画面が開いているか |
| `StSel` / `StHov` | `:108` | 選んだ品 0〜2 / マウスが指す所（0〜2 = 品・10〜12 = 予約の口） |
| `StSelT` | `:109` | 選んだ時刻（閉じている時は 10 秒で外れる） |
| `bStKey[8]` / `StKeyT[8]` | `:110-111` | 1・2・3・R・G・Esc・左・右の、前のフレームの押し / 押した時刻 |
| `StItemR[3]` / `StSlotR[3]` | `:112` | 品の枠と予約の口の当たりの箱（マウスとリグが使う） |
| `StHoldKind` / `StHoldAt` / `StHoldT` / `bStHoldDone` | `:113-115` | 長押し（1 = 数字・2 = 左・3 = 右・4 = G） |
| `StFlashT` / `StFlashAt` | `:116-117` | 「買った見え」の仮の光 |
| `StRsv`（`TArray<int32>`） | `:118` | 予約の並び（品 0〜2・先頭 = #1） |
| `StFlyT0` / `StFlyItem` / `StFlySlot` | `:119-120` | 予約の弧の動き |
| `bStFund` / `StFundT0` / `StFundN` | `:121-123` | 基金の帯 |
| `StLogN[6]` | `:124` | 記録の数（開閉・選んだ・光った・予約・外した・基金） |
| `StRsvNowLast` | `:125` | 口 `xgear.CCStoreRsvNow` の前の値 |
| `StoreLogT` | `:126` | 10 秒ごとの記録の時刻 |

**HUD の外へ出している物は、static の小さな口だけです**（`XGearCCCfg.cpp`）。
- 開いているか: `GXGearCCStoreOpenFrame`（`:548`）。`StoreOpen()`（`:664`）は「2 フレーム以内に置かれたか」で答えます。置くのは `SetStoreOpen`（`:667`）で、HUD が毎フレーム呼びます（`XGearCCHUDLook.cpp:4313`）。
- Esc を食べたか: `GXGearCCStoreEscFrame`（`:549`）・`StoreEscEaten()`（`:666`）= 3 フレームの間。
- 練習の口のリグの間か: `GXGearCCStoreKeysOff`（`:550`・`:669-670`）。
- 当たりの箱 6 つ: `GXGearCCStoreRects[6]`（`:589`）・`SetStoreRect`／`StoreRect`（`:690-691`）。リグがカーソルを置く所に使います。

**R の画面は、描く層も別です。** 3 段目の層 `HudListStore`（`XGearCCHUD.h:168`）を使い、ウィジェットは `XGearCCHudWidget.h:67`・`:102`・`XGearCCHudWidget.cpp:650` で描きます。

**網には何も乗っていません。**
- 複製の変数・RPC は 0 です。GameState・TeamState・Net・Rules・Bot の各ファイルに、store・redeem・condenser・hourglass・HSH の字は在りません（grep で 0）。
- `XGearCCHUD.h:105` の注記も「手元だけ・購入の仕組みは無い」です。
- 網に関わる隣の物は 1 つだけです。開いている間、入力の `Move->bFire` と `Move->bSkillAlt` を偽にします（`XGearCCPawn.cpp:2458`・`:2498`）。この 2 つは刻みでサーバーへ届く入力（`XGearCCMovement.h:162`）なので、「止めた結果」だけが網に乗ります。
- 残高・シールド・買った品を持つ所は、どこにも在りません。

## 2. 入力

**読む所は HUD です。** PlayerController::InputKey でも、Pawn の束ねでもありません。
- `AXGearCCHUD::H4StoreInput`（`XGearCCHUDLook.cpp:4222-4314`）が、毎フレーム `PC->IsInputKeyDown` で 8 つのキーを読みます。
  - キーの表 = `:4263`（One, Two, Three, R, G, Escape, LeftMouseButton, RightMouseButton）
  - 押した瞬間・離した瞬間の割り出し = `:4264-4272`
- 呼ぶ順: `DrawH4Store`（`:4322`）の頭 `:4350` ← HUD4 の描き `:4209`。
- 実キーのリグだけは `PC->InputKey(FInputKeyParams(...))` で入れます（`XGearCCGameMode.cpp:5698-5699`・`:5712-5714`）。カーソルは `SetMouseLocation`（`:5722`）です。

**入力を止める門（`:4234-4247`）。** 次のどれかの間は、画面を閉じ、長押しを切り、`SetStoreOpen(false)` します。
- 操作の口が無い
- HUD4 でない
- 練習の口のキーのリグの間（`StoreKeysOff`）
- 確認部屋の練習の口で `xgear.CCStoreKeysPractice 0` の時
- 画面の段・抜ける確かめの間

**キーごとの働き**

| キー | 働き | 行 |
|---|---|---|
| R | 押した瞬間に開閉。開くと 1 番を選ぶ | `:4273` |
| Esc | 開いている時だけ閉じる + `SetStoreEscEaten()` | `:4274` |
| 1〜3 のタップ | その品を選ぶ（白い枠） | `:4275` |
| 開いている間のマウス | 品の上 = 選ぶ / 口の上 = `StHov` 10〜12 | `:4277-4286` |
| （閉じている間） | 選択は 10 秒で外れる | `:4287` |

**長押し（同時に 1 つ）**
- 種類の決め（`:4289-4294`、後に書いた方が勝つ）:
  - 数字キー（いつでも・閉じていても）= 1
  - 開いている間の左 + 品の上 = 2
  - 開いている間の右 + 品か口の上 = 3
  - G = 4（いちばん強い）
- 種類か指す先が変わると、やり直し（`:4295`）。
- **0.8 秒の測り方**: 時刻は `GetWorld()->GetRealTimeSeconds()`（`:4230`）= 時間の伸び縮みに依りません。`StHoldT = Now − StKeyT[i]`（`:4297`）が 0.8 以上になった時に 1 回だけ働きます（`bStHoldDone`・`:4298-4309`）。

| 種類 | 0.8 秒で起きる事 | 行 |
|---|---|---|
| 1・2 | 枠が光る（仮） | `:4301` |
| 3 | 予約の品・口の品 = 外す / ほか = `StRsv` に足して弧を始める（3 つまで） | `:4302-4307` |
| 4 | 基金の帯を出す | `:4308` |

- 基金の帯の間の G のタップ（0.8 秒未満で離す）= 区切りを 1 つ埋める（`:4310`）。帯は 20 秒で閉じる（`:4311`）。
- 口 `xgear.CCStoreRsvNow`（値が変わった時に予約を足す・外す）の処理 = `:4248-4262`。

**開いている間に止める所（Pawn）**
- 照準: `XGearCCPawn.cpp:1040`
- 射撃（左）: `:2458`
- 右クリックの技: `:2498`
- カーソルを出す・入力の形を GameAndUI へ: `:928-955`（`TickMouseCapture`）
- Esc の二重読みの防ぎ:
  - 試合の途中の「タイトルへ戻る？」: `XGearCCGameMode.cpp:2682`
  - 確認部屋の一段戻る: `XGearShell.cpp:1121`
- 開いている間に隠す・止める物:
  - 知らせの行とダメージの板: `XGearCCHUDLook.cpp:6305`
  - 帯の知らせ: `:5152`
  - 撃破の知らせ: `:5245`
  - リスポーン待ちの見出し: `:5345-5349`
  - 全体の地図: `:6858`

**確認部屋の練習の口とのぶつかり**
- 練習の口のキーの表は `XGearCCGameMode.cpp:2890-2891` です。
- `:2898` で、`!StoreKeysOff && StoreKeysPractice != 0 && Hud4Live` の間は 1・2・3・R・G（添字 0・1・2・6・14）を読み飛ばします。
- 練習の口でのキーの用（ぶつかる中身）:
  - 1〜3 = 青の候補（`:2938-2941`）
  - R = 役割の切り替え（`:2942-2945`）
  - G = 落とし口の練習（`:2900-2916`）
- HUD の側の門 = `XGearCCHUDLook.cpp:4238`。
- 練習の口のキーのリグは、間だけストアのキーを止めます（`XGearCCGameMode.cpp:5317`・`:5335`）。
- 口の定義 = `XGearCCCfg.cpp:551-552`（既定 1 = ストアが先）。

**右クリックの元の用**
- 元は **ロールの右クリックの技**（入力の `bSkillAlt`・`XGearCCMovement.h:162`）です。
  - アサルト = スコープ
  - ディフェンダー = バリア
  - サポート = マジックディメンション（docs/78 §5z-15 の後はリペアビーム = `XGearCCBotBrain.cpp:279`）
  - ジャマー = 透明
  - オペレーター = 飛行
  - 出典: `XGearCCCfg.cpp:830` の説明・`docs/94_UI_Order_Sheet.md:73`・`:195-199`
- ストアは「開いている間だけ」技の入力を止め（`XGearCCPawn.cpp:2498`）、右の長押しを予約に使っています（`XGearCCHUDLook.cpp:4293`）。閉じている間、右クリックはいつもの技です。

## 3. 描く所（全部 `XGearCCHUDLook.cpp` の `DrawH4Store`・`:4322-4580`）

部品の名前の読み方:
- `H4Part` / `H4Lines` の名前 = 部品の表 `XGearCCHudPartsGen.h` の添字（`H4I_item_slot` = 21・`_bought` = 22・`_selected` = 23・`H4I_gather_strip` = 20・`H4I_store_info_panel` = 46 = `:130-157`）
- `LTex` / `H4Img` / `H4Radial` の名前 = テクスチャ `T_CC_<名前>`（`XGearCCHudWidget.cpp:130-145` の `PartTex` が `/Game/XGear/UI/CC/T_CC_%s` を読む = `:135`）

**見えの状態の決め順**: 口（`xgear.CCStore*`）> 見本の場面（`xgear.CCHudMock`）> 入力の状態（`:4351-4369`）。
- Mock 1 と 3 以上 = 残高 650・2 番を選ぶ（`:4356`）
- **Mock 2 = 残高 950・1 番を予約（`Rsv={0}`）・開いた画面・2 番を左長押し 60 %**（`:4357`）

| 物 | 行 | 部品・テクスチャ |
|---|---|---|
| R の画面の暗い幕（#03050A を 60 %・3 段目の層へ切り替え） | `:4374-4380` | 板 Style 0（部品なし） |
| STORE の帯 | `:4389` | `H4S_store_store_banner` |
| 倒れている間の帯 | `:4381-4386` | 帯の上だけ（UV 70/120）+ **UE の字「リスポーンまで買い物と予約ができる ・ R / Esc で閉じる」（`:4385`）** |
| 品の表（3 固定） | `:4392-4394` | `Price[3]` = 300・800・1200 / `ItemId[3]` = `H4I_condenser`・`H4I_mega_condenser`・`H4I_respawn_hourglass` / `InfoId[3]` = `H4S_store_info_*` |
| 右上の枠 3 つ（`for k<3`・置き場 = 右から `2−k`） | `:4406-4469` | `item_slot` か `item_slot_bought`（`:4414`） |
| 品の絵（買えない = 暗い・飛んでいる間 = 25 %） | `:4415-4418` | `H4I_<品>` |
| 買った後のチェック | `:4420` | `item_slot_bought` の線（見えの元は `xgear.CCStoreBought` のビット `1<<k`・`:4412`） |
| 予約中: 後ろのぼかし（Slate の板 Style 8・帯 3 本か箱 1 つ） | `:4421-4444` | `H4MBand` / `H4MB[H4I_item_slot]` |
| 予約中: 濃いすりガラス | `:4445` | `H4S_item_slot_reserved_glass` |
| 予約中: 線をガラスの上へ | `:4446` | `item_slot` |
| 予約中: RESERVED の印 | `:4447` | `H4S_store_reserved_stamp` |
| 予約中: 順 `#n`（UE の字） | `:4448` | — |
| 白い選択の枠 | `:4450` | `H4S_item_slot_select_white` |
| 「買った」仮の光（0.35 秒） | `:4451-4458` | 同じ白い枠 + 絵を明るく |
| `[k] 値段` の字 | `:4460` | UE の字 |
| 右上の長押しの輪（左・数字 = 自チームの色 / 右 = 白・横に「0.8s」） | `:4461-4468` | `H4S_store_hold_ring_track`（`LTex`）+ `H4S_store_hold_ring_fill`（`H4Radial` = 材 `M_CC_UI_Radial`） |
| 残高の板（`%s HSH`・`+%d/s`） | `:4470-4477` | `currency_plate` |
| 説明の欄（開いていて選択が在る時） | `:4478-4487` | 枠 `store_info_panel`（`H4Part`・`:4483`）+ 焼き込みの字 `InfoId[Sel]`（`:4484`）+ 値段は UE の字（`:4486`） |
| 左下の予約の口（出す条件 = 開いているか予約が 1 つでも在る = `:4371`） | `:4488-4510` | — |
| 　口の見出し | `:4491` | `H4S_store_reserve_label` |
| 　口 3 つ（空 = 0.4） | `:4498` | `H4S_store_reserve_slot` |
| 　口の番号（UE） | `:4500` | — |
| 　口の品 | `:4502` | `H4I_<品>`（`ItemId[Rsv[i]]`） |
| 　口の上の白い輪（右長押しで外す） | `:4503-4508` | 輪の部品 2 つ |
| 予約の弧の動き（浮く 0〜150 ms → 弧 150〜550 ms・残像 4・光） | `:4511-4546` | `H4I_<品>` |
| 基金の帯（区切り 5・秒・`n / 5`） | `:4547-4569` | `gather_strip` + `H3Bar` で区切り |
| 10 秒ごとの記録 `[CC-STORE] ガワの状態` | `:4572-4579` | — |

置き場の数:
- 予約の口 = `SlotX0 = (44.9 + 84i)·Kp`・`SlotY0 = 621.9·Kp`（`:4399-4402`）
- 右上の枠 = `Si = 0.94·U·Ks`・`Pitch = 129·U·Ks`（`:4396`）

輪の先読みの口・関数:
- `xgear.CCH4RadialWarm` = `:4316-4348`
- `XGearCCHudRadialEnsure` = `XGearCCHudWidget.cpp:22-57`・`:4349`

使っていない部品: `item_slot_selected`（自チームの色の枠）と `purchase_strip` は、ストアのコードでは使っていません（grep。`purchase_strip` は撮る口 16 の名前の表 `XGearCCGameMode.cpp:1235` にだけ出ます）。

## 4. 部品 `XGEAR_HUD4_store_v1.zip`（25 個 = フォルダ 5 + ファイル 20）

字の中身は、展開した画を開いて読みました。

| ファイル | 大きさ | 種類 |
|---|---|---|
| text/XGEAR_HUD4_store_info_condenser.png | 886×644 | 字の焼き込み |
| text/XGEAR_HUD4_store_info_mega_condenser.png | 886×644 | 字の焼き込み |
| text/XGEAR_HUD4_store_info_respawn_hourglass.png | 886×644 | 字の焼き込み |
| text/XGEAR_HUD4_store_store_banner.png | 1040×120 | 字の焼き込み |
| text/XGEAR_HUD4_store_reserved_stamp.png | 242×242 | 字の焼き込み |
| text/XGEAR_HUD4_store_reserve_label.png | 600×44 | 字の焼き込み |
| frame/XGEAR_HUD4_store_info_panel.png・_mask・_glint | 886×644 ×3 | 字の無いガワ（panel は画で確かめた。mask・glint は README による） |
| shell/XGEAR_HUD4_item_slot_select_white.png | 142×149 | 字の無いガワ |
| shell/XGEAR_HUD4_item_slot_reserved_glass.png | 142×149 | 字の無いガワ |
| shell/XGEAR_HUD4_store_reserve_slot.png | 88×92 | 字の無いガワ（画で確かめた） |
| shell/XGEAR_HUD4_store_hold_ring_track.png・_fill.png | 108×108 ×2 | 字の無いガワ |
| README.txt・layout.json | — | 文書（layout = 欄 403×282 の 1 倍・値段は UE が描く） |
| ref/XGEAR_HUD4_store_text_check.jpg・XGEAR_HUD4_store_shell_check.jpg・hud4_store_reserve_motion_20261213.jpg・hud4_store_rmode_mock_20261213.jpg | — | 見本 |

**取り込みの流れ**
1. `tools/look/beta/hud4/scripts/h4_place.py:12-13`（zip 名 → 置き場の表）で、展開した物を `assets/ui/core_conquest/hud4_store/` へ写す。置き場がもう在ると止まる（`:24-26`）。
2. `tools/ui/xgear_ui_prep_h4.py` が生成物へ。
   - text・frame・shell → `T_CC_H4S_<名>`（`:9`・`:318-328`・大きさそのまま・ミップなし）
   - frame の 3 枚は `H4_store_info_panel*` にも（`:313-317`）
   - shell の 2 倍の版 = `assets/ui/core_conquest/hud4/x2/store/`（reserved_glass・select_white・reserve_slot の 3 つ）→ `_x2`（`:345-348`）
3. 生成物の置き場 = `assets/ui/core_conquest/_game/`。
4. `tools/ue/25_import_cc_ui_parts.py`（`:23-24`）が `/Game/XGear/UI/CC` へ。輪の材 `M_CC_UI_Radial` は fill の絵から作る（`:401-405`）。
5. UE の中に在る事を確かめた物: `C:\UE\XGear5\Content\XGear\UI\CC\T_CC_H4S_*`（15 個・`_x2` を含む）・`T_CC_H4_store_info_panel*`・`M_CC_UI_Radial`。

焼き込みの字の中身 → 下の表「焼き込みの字の部品」。

## 5. アイテムの絵

**item_icons_v5（3 つ）**
- 置き場: `assets/ui/core_conquest/hud4_items/XGEAR_HUD4_item_<品>.png`（512・_128・_64・シート）。
- 取り込み: `xgear_ui_prep_h4.py:309-312` で `T_CC_H4I_condenser`・`T_CC_H4I_mega_condenser`・`T_CC_H4I_respawn_hourglass`（512 → 256 四方・ミップあり = `:8`）。品の表 `ITEMS`（`:23`）は 3 つ固定です。
- UE の中に在る: `Content/XGear/UI/CC/T_CC_H4I_*.uasset` の 3 つ。
- 置く所: `XGearCCHUDLook.cpp:4393`（`ItemId[3]`）→ 枠 `:4418`・予約の口 `:4502`・弧 `:4539`・`:4544-4545`・光 `:4457`。

**品の数 3（品の番号 = 枠の番号）を固定で持っている所**

| 所 | 行 |
|---|---|
| 当たりの箱の数 | `XGearCCHUD.h:112`（`StItemR[3]` / `StSlotR[3]`） |
| 品 0〜2 の注記 | `XGearCCHUD.h:108`・`:118` |
| 数字キー → 品 | `XGearCCHUDLook.cpp:4275`・`:4291` |
| マウスの当たり | `:4282-4285` |
| 長押しの品 | `:4292`・`:4304` |
| 口 xgear.CCStoreRsvNow の 1〜3 | `:4254-4256` |
| 口 xgear.CCStoreRsv の読み（0..2） | `:4363` |
| 口 xgear.CCStoreSel の上限 2 | `:4366` |
| 品の表 3 つ | `:4392-4394` |
| 枠のループと置き場 `2−k` | `:4406-4408` |
| 買った後のビット `1<<k` | `:4412` |
| 予約の口 | `:4492` |
| 弧の着地の Clamp 0..2 | `:4515`・`:4518` |
| 当たりの箱 6 つ（品 3 + 口 3） | `XGearCCCfg.cpp:589`・`:690-691` |
| 口の説明（0〜2 / 1・2・4 / "21"） | `XGearCCCfg.cpp:558`・`:560`・`:564` |
| リグの指す先 `At` = 0〜2・10 | `XGearCCGameMode.cpp:5676-5688` |
| 取り込みの品の表 | `xgear_ui_prep_h4.py:23` |

**role_items_v1.zip（まだ取り込んでいない）**
- `assets/` にも UE の Content にも、boost_pad・breacher などは在りません（find で 0）。`h4_place.py` の表（`:12-13`）にも在りません。
- 中身 21 個（フォルダ 2 + ファイル 19）。大きさは PNG の頭を読んで確かめました。

| 名前 | 512 | 128 | 64 |
|---|---|---|---|
| boost_pad（加速パネル） | 512×512 | 128×128 | 64×64 |
| breacher（防御崩し） | 512×512 | 128×128 | 64×64 |
| slow_crystal（減速の結晶） | 512×512 | 128×128 | 64×64 |
| noise_beacon（ノイズビーコン） | 512×512 | 128×128 | 64×64 |
| watch_sensor（監視センサー） | 512×512 | 128×128 | 64×64 |

- ほか: `XGEAR_HUD4_role_items_sheet_v1.png`（2172×724）・`ref/XGEAR_HUD4_role_items_check.png`（1620×320）・`ref/XGEAR_HUD4_role_items_store_mock.jpg`・README.txt。
- 🔴 **このうち 2 つは古い**: `docs/100_Energy_Shield_and_Redeem.md:480-481`（§10.5・2026-12-18 23:12 / 23:28）で、slow_crystal → 補修キット（淡い氷の水色）に替わり、noise_beacon の色も替わる（紫寄りのマゼンタ）。「アイコン 2 つを作り直す」と書いてあります。

**循環（4 つ以上の品が 3 枠を回る）にした時に動く所**
- 上の「3 固定」の全部。品の番号 = 枠の番号を前提にした所が全部です（`ItemId/Price/InfoId[k]`・`StSel`・`StFlashAt`・買った後のビット・`StoreRect` の K・リグの `At`・口 `CCStoreSel`/`CCStoreRsv` の読み）。
- 「枠 → 品」の対応表と、ロールで替わる品（3 枠目に出る専用アイテム = docs/100 §11.5 の並び・`docs/100:467`）が要ります。
- **説明の欄が無い品**: 専用アイテム 5 つ（または補修キットを入れた 5 つ）の `store_info_*` は在りません（`InfoId[3]` = `:4394`）。

## 6. 口（cvar）の一覧

- どれも **`#if XGEAR_WITH_PROBE` の中ではありません**。`XGearCCCfg.cpp` の最初の `#if` は `:617` です。`XGearCCGameMode.cpp` は全部の `#if` の行を出して、`:5600` を囲む物が無いのを確かめました。
- **ECVF_Cheat が付いているのは `xgear.CCStoreRig` だけ**です。
- 計器の許可表（`XGearCCProbe.cpp`）に在るのは `xgear.CCH4RadialWarm`（`:79`）と `xgear.CCHudMock`（`:86`）だけです。

| 名前 | 既定 | 何をするか | 場所 | Cheat | 予約に関わる |
|---|---|---|---|---|---|
| xgear.CCHud4StoreK | 0.75 | 右上の板と品と字の倍率 | `XGearCCCfg.cpp:494-495`（読み `:626`） | なし | — |
| xgear.CCHud4StoreInfoK | 1 | 説明の欄の倍率 | `:526`・`:540`（`:627`） | なし | — |
| xgear.CCStoreKeysPractice | 1 | 確認部屋の 1・2・3・R・G をストアへ / 0 = 練習の口 | `:551-552` | なし | — |
| xgear.CCStoreBal | −1 | 残高の見え | `:553-554` | なし | — |
| xgear.CCStoreRate | 0 | +N/s の見え | `:555-556` | なし | — |
| xgear.CCStoreBought | −1 | 買った後の見え（ビット） | `:557-558` | なし | 循環で要らなくなる |
| xgear.CCStoreRsv | 空 | 予約の並びの見え（"21" など） | `:559-560` | なし | **予約** |
| xgear.CCStoreFund | −1 | 基金の帯の埋まり | `:561-562` | なし | — |
| xgear.CCStoreSel | −1 | 選ぶ品の見え | `:563-564` | なし | — |
| xgear.CCStoreOpen | 0 | R の画面を開いたままの見え | `:565-566` | なし | — |
| xgear.CCStoreHold | −1 | 輪の満ちの見え | `:567-568` | なし | — |
| xgear.CCStoreHoldKind | 2 | 輪の種類（2 = 左 / 3 = 右 = 予約の白い輪） | `:585-586`（`:679`） | なし | **予約（3）** |
| xgear.CCStoreRsvNow | 0 | 1〜3 = 予約を足す・外す（弧を見る） | `:587-588` | なし | **予約** |
| xgear.CCStoreFlySlow | 1 | 予約の弧の長さの倍率 | `:590-591` | なし | **予約の動き**（ポーチへ飛ぶ動きに使い回すなら残す） |
| xgear.CCStoreRig | 0 | 1 = 実キーで 1 巡 / 2 = 倒れて 1 巡 / 3 = 地図のリグ | `XGearCCGameMode.cpp:5600-5602` | **あり** | 台本に右長押し 2 つ（`:5684`・`:5688`） |
| （隣）xgear.CCH4RadialWarm | 0 | 輪の先読み（測った記録） | `XGearCCHUDLook.cpp:4320-4321` | なし | — |
| （隣）xgear.CCH4RadialEnsure | 1 | 開発の版だけ輪の材の影を先に揃える | `XGearCCHudWidget.cpp:25-26` | なし | — |
| （隣）xgear.CCHud4BlurBand | 1 | ぼかしの形（説明に「ストアの予約中の品」） | `XGearCCCfg.cpp:545-546` | なし | 説明の字だけ |
| （隣）xgear.CCHudMock | 0 | 2 = R のストアの見本の場面（予約 #1 を含む） | `XGearCCCfg.cpp:488` | **あり**（製品の版は計器の時だけ = `:616-622`） | Mock 2 の中身 |

配る版で console からこれらの口が打てるかは **未確認** です。

## 7. 確かめの道具

**`tools/look/beta/hud4/scripts/h4_store_check.py`**
- 数える所: リグの始め〜終わり（`[CC-STORE-RIG] 始め` / `終わり`・`:42-47`）の間の `[CC-STORE]` の行です。
- `ROWS` の 13 行（`:14-28`）が、この順に 1 つずつ現れるかを見ます。
- 予約に関わる行:
  - 7「右の長押し → 3 番を予約」（`:21`）
  - 10「口の品を右の長押し → 予約を外す」（`:24`）
- ほかの判定:
  - 14 = 開いている間の射撃と右クリックの技が 0（`:76-82`）。予約を消しても右クリックの技を止め続けるかで意味が変わります。
  - 15 = 開いている間の Esc で「戻る？」が出ない（`:86-93`）
  - 16 = 陽性対照（`:94-98`）
  - `--resp` = 「倒れ中 はい」がキーの段 13 個（`:115` の `len(dd) == 13`）。右長押し 2 つを抜くと 11 になります。
- 陰性対照 = `--neg N`（`:48-65`）。

**画素の基準（`tools/xgear_cc_hudfreeze.py`）**
- 撮る口 17 の項目の作り = `XGearCCGameMode.cpp:1242-1254`（待ち `sl_w0..2` の後に `xgear.CCShotList` の項目）。
- day の組（`:58-68`）の並び: 1 hud_blue / 2 lowhp / 3 rows3 / **4 store**（`xgear.CCHudMock=2` = R の画面・`:63`）/ 5 map / 6 meet / 7 hud_blue_b / 8 hud_red。
  - **予約（RESERVED #1・左下の口・弧の着地の口）が写るのは day/store だけ**です（Mock 2 = `XGearCCHUDLook.cpp:4357`）。
  - 陰性対照の箱 = 説明の欄 (1500,180,1920,460)（`:92`）。
- 閉じたストア（650 HSH・2 番の白い枠）は、day・night の全部の場面と、resp の 8 場面（Mock 3 = `:4356`・`:77-86`）に写ります。
- resp の r600_red の陰性対照 = 案内「ストアで出撃の準備ができます」（`:96`）。
- 登録 = `data/cc_hud_freeze.json` の `scenes/day/store`（2026-12-19 04:29・build_k3 で登録し直し）。

**RUNBOOK_Ric.md のストアの行**

| BP | 中身 | 予約の字 |
|---|---|---|
| BP127（`:1309`） | 右上のストア | — |
| BP129（`:1311`） | 数字キー | — |
| BP130（`:1312`） | R | — |
| **BP131**（`:1313`） | 右長押しの予約・RESERVED | **在る** |
| BP132（`:1314`） | G | — |
| **BP133**（`:1315`） | 口 `CCStoreRsv 21`・`CCStoreRsvNow`・`CCStoreFlySlow`・`HoldKind 3` | **在る** |
| BP134（`:1316`） | チームの色 | — |
| BP135（`:1317`） | リスポーン待ち | — |
| **BP136**（`:1318`） | 待ちの間に R・「リスポーンまで買い物と予約ができる」 | **在る** |
| BP145（`:1327`） | 0.75 倍・「右の長押しで品が飛ぶ先」 | **在る** |
| BP151（`:1333`） | ダメージの板 | — |
| **BP160**（`:1342`） | 予約の濃いすりガラス・予約の口 | **在る** |
| BP168（`:1350`） | 基金の帯 | — |
| BP187（`:1369`） | 輪 | — |
| BP193（`:1375`） | 輪 | — |
| BP195（`:1377`） | 節の丸 | — |
| BP203（`:1385`） | 配る版 | — |

**梱包の確かめ**
- `tools/net/xgear_pkg_check.py`（`tools/` の直下ではなく `tools/net/`）: ストアの部品を名前では見ていません。B（コードの `/Game/…` の字）の書式の型として `PartTex` の `/Game/XGear/UI/CC/T_CC_%s.T_CC_%s`（`XGearCCHudWidget.cpp:135`）が拾われ、`T_CC_*` の全部が要る物に入る、という作りです（`xgear_pkg_check.py:180-240` の型の照合）。
- `tools/net/xgear_cook_check.py`（同じく `tools/net/`）: ストアを名前では見ていません。計器の CSV の読み込みの行（L）だけで数えます。
- `tools/net/xgear_probe_allow.py:76`: 陽性対照で `T_CC_H4S_store_hold_ring_fill` を読みます。`:73-74`・`:81` も `CCHudMock=2`・`CCH4RadialWarm` を使います。

## 8. 音

**ストアの操作で鳴る音は 1 つも在りません。**
- `H4StoreInput` と `DrawH4Store` の全部（`XGearCCHUDLook.cpp:4222-4580`）に `XGearCCSound::Play` は無く、ファイルの全部でも 0 です。
- 音の表に、ストア・購入・予約・基金の EId は在りません（`XGearCCSound*` に store・購入・予約などの字は 0）。
- 仮に使える在る EId（候補）= `XGearCCSoundGen.h` の `Confirm`（`:50`「画面の決定」）・`UiBack`（`:79`）・`UiMove`（`:80`）・`UiTick`（`:81`）・`UiOpen`（`:82`）・`UiDeny`（`:83`）。
- 関わる鳴らす所は 1 つだけです: 開いていない時の Esc =「タイトルへ戻る？」の `UiOpen`（`XGearCCGameMode.cpp:2682`）。ストアが開いている間と、Esc を食べた後は鳴らしません。
- 前の設計書の音の案 = DESIGN_redeem §9（下）。

## 9. 前の設計書 `tools/look/beta/tune5/DESIGN_redeem.md` v2.2 の要点

前提: HUD3 の部品・R の長押しで買う・予約 3 つの頃の設計で、実装はまだです。

**頭（`:1-55`）**
- 版と読んだ物、v1 → v2 → v2.1 → v2.2 の変わり目の表。
- 上りの口 `ServerRedeem` をやめて、入力のビットに載せた。

**§1 全体の形（`:56-83`）**
- 残高・予約・購入済み = サーバーの機体の欄で、持ち主だけへ配る。
- レリック = 全員へ。Gather = 味方だけの器。
- 前提はエナジーシールド（今のコードに無い）。

**§2 数の表（`:84-120`）**
- 口 `xgear.CCRedeemP <名前>=<値>` の表: HashPerSec 50・倍率・レリック・ボーナス・`HoldSec` 0.8 = 96 刻み・`AutoDelaySec`・`ResvMax` 3・`PerSortie`・値段・シールド 600 / 3 区切り・復帰の短縮 3 秒・Gather 10 秒。
- 秒の境目の足し方の端。

**§3 ハッシュの出入りの試算（`:122-160`）**
- 1 人の入り 24,000〜54,000。
- 300 は 6 秒で買える = 「約 1 分」と食い違う。調整案 4 つ（10 倍・上限・半減・高い品）。

**§4 レリックの出方（`:162-191`）**
- 時計どおり・東西交互・延長の数え方・落ちる場所・分身が台座を通った時 = 本体が取った事にする（`DecoyPick`）。

**§5 予約の状態の表（`:193-232`）**
- 状態 A〜E と G:
  - A 無点灯 / B 点灯 / C 長押し中（`RdmHold*`・配らない）
  - D 予約中 `Resv[3]` / D2 自動購入の輪 `AutoAt`
  - E この出撃で購入済み `BoughtMask`
  - G Gather
- 長押しの決めの順: 取り消し → 購入済みは退ける → 買う → 予約。
- 読みが割れる所（予約は常設か・先頭の見張り・「1 出撃 1 回」の区切り = 復帰）。
- 倒れている間に買う流れ（シールド 0・`Kill()` の中で 0・キーのぶつかり）。

**§6 網の設計（`:234-415`）**
- §6.1 上り: 新しい口を作らず、`ServerMove` の `Bits2` に載せる（2 = R・4/8/16 = 番号・32 = G）。0.8 秒はサーバーが 96 刻みで数え、手元の輪は見えだけ。倒れている間の入力も届く読み（形 A の実走は未確認）。
- §6.1b 長押しの決め a〜g:
  - a 決めたら離すまで数えない
  - b 本物の入力でない刻みは数えない
  - c 撃破・復帰で 0
  - d 運動の状態に入れない
  - e `FCCInput` の出し入れ
  - f G の番号の留め
  - g 0.68 秒まで縮みうる
- §6.2 複製の変数:
  - 持ち主だけの器 `FXGearCCNetSkill` に `Hash`・`Shield`・`RdmResv`・`RdmBought`・`RdmSeq/Deny`・`RdmAutoAt`・`RdmCutLeft`
  - 試合の状態に `Relic*[4]`・保有の印 = `StatusBits` の 64
  - 味方だけの器に `Gather*`・`AllyHP.Sh`
  - `ClientFoeHP` の詰め・`TargetSh`
- §6.3 敵に配らない値:
  - 残高・予約・購入済み = 持ち主だけ
  - Gather = 味方だけ
  - 本物の保有者 = サーバーだけ
  - 帰結 7 つ（分身・透明・bot の目・敵の収入）
- §6.4 決めるのはサーバー。手元は輪と光だけ先に出す。確かめの一覧。案のファイル `XGearCCRedeem.cpp`。
- §6.4b シールドが吸った時の門の行ごとの表。
- §6.4c 同じ回りの順（入り → レリック → 機体ごとに 長押し → 予約の自動購入 → Gather）。
- §6.4d Gather の帳簿: 預かり・選び先・集まった刻みの再確認・保存の式・消えた機体の項・足りない残りの数え直し。
- §6.5 帯域は式だけ（未測定）。
- §6.6 台帳に足す行（`ServerMove` の checks・replicated・`team_only` の錨つき型 `^Hash$`・`^Shield`・`^Rdm`）。
- §6.7 N-1〜N-17 の表。

**§7 bot の買い方（`:417-433`）**
- 乱数を引かない。
- 買うのは予約の自動購入だけ（試合の始めに 3 つ予約・復帰のたびに直す）。
- Gather に 1.0 秒後に応える。レリックを目的の 8 つ目に。倒れている間は押さない。

**§8 HUD（`:435-473`）**
- HUD3 の部品（`currency_plate`・`item_slot`・`cart_strip` = 予約の並び・`gather_strip`・`relic_icon`）の置き方と足りない部品の表。今の HUD4 とは別物です。

**§9 音と VFX（`:475-508`）**
- 音の表: 選ぶ = `ui_move`・`ui_tick` / 長押し = 新 / 購入 = `confirm` 仮 / 予約・取り消し = `ui_open`・`ui_back` / 自動購入 / 退けた / シールド / レリック / Gather。新しく要る 13〜15。
- VFX の表。

**§10 段の切り方（`:510-534`）**
- R1 シールド → R2 ハッシュ + ストア + 長押し + 3 品（予約なし）→ R3 予約 + 自動購入 + 復帰待ち → R4 レリック → R5 Gather → R6 bot → R7 釣り合い。
- 口 `xgear.CCRedeem` のビットで切る。穴を入れてから入る段の表。

**§11 Ric が決めること（`:536-608`）**
- v1 の 10 件の今と、1〜38 の表。
- 予約に関わる番号: 2（1 出撃 1 回の区切り）・5（予約の常設）・6（先頭の止め）・7（予約中を手で買えない）・9（Gather と予約）・27（長押しの決め）・34（bot の予約）。

**§12 監査の指摘（`:610-696`）**
- 1 回目の 12 件・2 回目の穴 1〜8 の行き先の表。
- 2 回目の結論 =「段 R1 に入ってよい」。
- 実装の罠（`TeamState.cpp:133` の比べ・`:139` の印の HP）。

**予約が無くなると要らなくなる節 / 直して使える節 / そのまま使える節**

| 区分 | 節 |
|---|---|
| 要らなくなる・大きく書き直し | §5 の D・D2 と長押しの決めの 1・4、「読みが割れる所」の予約の 3 つ / §2 の `AutoDelaySec`・`ResvMax`・`PerSortie`・予約の条件の行 / §6.2 の `RdmResv`・`RdmAutoAt`（`RdmBought` も循環で「1 出撃 1 回」が無くなるので不要か形が変わる）/ §6.4c の「予約の自動購入」/ §7 の 1・2（bot は予約で買う）/ §8 の `cart_strip`（予約の並び）と HUD3 の置き方の全部（HUD4 に替わった）/ §10 の R3 / §11 の 2・5・6・7・9・34 / §9 の「予約した・取り消した・予約が働いた」の音 |
| 直して使える（予約の代わりに「ポーチ」の状態と「発動条件で自動で使う」が入る） | §5 の状態表（A・B・C・E の形）/ §6.1 の上り（ただし R の長押しは無くなり、番号の長押しと左クリックの長押しになる = ビットの割り当てを直す）/ §6.1b の a〜g（長押しの決め）/ §6.2 の器と `Hash`・`Shield`・`RdmSeq/Deny` / §6.4c の順（「予約の自動購入」→「ポーチの自動発動」）/ §7 の 3〜6 |
| そのまま使える | §1 の配る相手の考え / §3 の試算 / §4 レリック / §6.3（予約をポーチに読み替え）/ §6.4・§6.4b・§6.4d（Gather の帳簿）/ §6.5〜6.7 / §10 の R1・R4・R5 / §11 の予約以外 / §12 の監査の穴 |

---

## 表「予約 → ポーチ・循環で変わる所」

| ファイル（関数・行） | 今の中身 | 何に変えるか |
|---|---|---|
| `XGearCCHUD.h:108` `StHov` 10〜12 | 予約の口を指す | ポーチの口（指して何かする操作が無くなるなら当たりごと消す） |
| `XGearCCHUD.h:112` `StSlotR[3]` | 予約の口の当たり | ポーチの口（置き場だけなら当たりは消す） |
| `XGearCCHUD.h:118` `StRsv` | 予約の並び | 名前を替える = ポーチの中身（入れた順） |
| `XGearCCHUD.h:119-120` `StFly*` | 予約の弧 | 名前を替える = ポーチへ飛ぶ動き（残すなら） |
| `XGearCCHUD.h:124` `StLogN` の「予約・外した」 | 記録 | 消す・「ポーチへ入れた・自動で使った」へ |
| `XGearCCHUD.h:125` `StRsvNowLast` | 口の前の値 | 消すか、ポーチの口へ |
| （足す）`XGearCCHUD.h` | 無し | 枠 → 品の対応（3 枠の今の品・並びの位置）・ロールで替わる品 |
| `XGearCCHUDLook.cpp:4226-4227` の注記 | 右 0.8 秒 = 予約 | 書き直す |
| `H4StoreInput:4248-4262` | 口 `CCStoreRsvNow` の処理 | 消す（ポーチの見えを出す口に替えるなら名前を替える） |
| `H4StoreInput:4263` のキーの表 | 右クリックを読む | 右クリックを消す（8 → 7。`bStKey[8]`・`StKeyT[8]` = `XGearCCHUD.h:110-111` も） |
| `H4StoreInput:4275`・`:4291` | 数字キー k = 品 k | 数字キー k = 枠 k の今の品 |
| `H4StoreInput:4283` | 口の当たり | 消す |
| `H4StoreInput:4293` | Kind 3 = 右長押し | 消す |
| `H4StoreInput:4298-4307` | 1・2 = 光る（仮）/ 3 = 予約・外す | 1・2 = 買う（買えなければ何もしない）→ 条件を満たせば使う / 満たさなければポーチへ（3 つ埋まっていれば買えない）→ 枠に次の品を回す。3 は消す |
| `H4StoreInput:4312` | 弧の終わり | 残すならポーチへの動き |
| `DrawH4Store:4351-4355` | `Rsv`・`HoldKind 3` | ポーチの中身・`HoldKind` は 1・2・4 だけ |
| `DrawH4Store:4357` Mock 2 | `Rsv.Add(0)` = RESERVED #1 | ポーチに 1 つ入った見えに替える（画素の基準 day/store を登録し直す） |
| `DrawH4Store:4360` | `CCStoreBought` | 消す（循環で「買った後」の見えが無い） |
| `DrawH4Store:4362-4363` | `CCStoreRsv` の読み | 名前を替える = ポーチの見えの口 |
| `DrawH4Store:4371` `bShowRsv` | 予約の口の出る条件 | ポーチは常に出す（§9.6 の承認 4「空でも常に出る」を受けるなら） |
| `DrawH4Store:4385`（UE の字） | 「リスポーンまで買い物と予約ができる ・ R / Esc で閉じる」 | 字を替える（「予約」を消す） |
| `DrawH4Store:4392-4394` 品の表 3 つ | 品 = 枠 | 品の表（並び = コンデンサ → メガコンデンサ → ロール専用 → 砂時計）+ 枠 → 品 |
| `DrawH4Store:4404` `bFly` | 予約の弧 | 名前を替える |
| `DrawH4Store:4412-4414`・`:4420` | 買った後（`item_slot_bought`・チェック） | 消す（循環） |
| `DrawH4Store:4413`・`:4421-4449` | 予約中のぼかし・濃いすりガラス・RESERVED・#n | 消す |
| `DrawH4Store:4450-4458` | 白い枠・光る（仮） | 白い枠は残す / 光る = 買った見え（本物）へ |
| `DrawH4Store:4460` `[k] 値段` | `Price[k]` | `Price[枠の品]` |
| `DrawH4Store:4462-4468` 輪 | `HoldKind 3` = 白 | 白の枝を消す |
| `DrawH4Store:4479-4486` 説明の欄 | `InfoId[Sel]`・`Price[Sel]` | 枠の品の説明（新しい焼き込みの欄 5 つが要る） |
| `DrawH4Store:4488-4510` 予約の口 | 見出し `H4S_store_reserve_label`・口 3 つ・右長押しの輪 | 名前を替える = ポーチ（見出しの部品を替える・右長押しの輪を消す・口の品の絵は残す） |
| `DrawH4Store:4511-4546` 弧 | 予約の動き | 消すか、ポーチへ入る動きへ |
| `DrawH4Store:4576-4578` 記録 | 予約・外した | ポーチ・自動で使った・枠の品 |
| `XGearCCCfg.cpp:557-560`・`:585-588`・`:590-591`（`XGearCCCfg.h:125-126`・`:139-142`） | 口 `CCStoreBought`・`CCStoreRsv`・`CCStoreHoldKind`・`CCStoreRsvNow`・`CCStoreFlySlow` | 消す・名前を替える（ポーチの見え） |
| `XGearCCCfg.cpp:589`・`:690-691` | 当たりの箱 6（品 3 + 口 3） | 口の分を消すか残す |
| `XGearCCCfg.cpp:546` の説明の字 | 「ストアの予約中の品」 | 字だけ直す |
| `XGearCCPawn.cpp:2498` | 開いている間は右クリックの技を止める（注記「右長押し = 予約の見え」） | 止め続けるか決める（左クリックで買う間の射撃止め `:2458` は残る） |
| `XGearCCGameMode.cpp:5677-5695` リグの台本 | 右長押し 2 つ・口へのカーソル | 消す・ポーチの確かめへ |
| `XGearCCGameMode.cpp:5729` | 「右クリックの技の入力」 | 意味を決め直す |
| `h4_store_check.py:21`・`:24`・`:76-82`・`:115` | 行 7・10・右クリックの技 0・13 段 | 行を替え・段の数を 11 へ（または新しい台本の数） |
| `xgear_cc_hudfreeze.py:63` と `data/cc_hud_freeze.json` scenes/day/store | Mock 2 = RESERVED #1 | 登録し直す（Ric の合格の後） |
| `xgear_ui_prep_h4.py:23` `ITEMS` | 3 つ | 品を足す（role items）。取り込みの道を足す（`h4_place.py:12-13` の表に role_items を足す。`:24-26` は在る置き場で止まる） |
| `RUNBOOK_Ric.md:1313`・`:1315`・`:1318`・`:1327`・`:1342` | 予約の BP | 書き直す |
| `docs/100`（§11 が正）・`DESIGN_redeem.md` §5 ほか | 予約の作り | 上の 9 節の区分のとおり |

## 表「焼き込みの字の部品」

| 部品 | 書いてある字（画を開いて読んだ） | 焼き直しが要るか | UE で使っている所 |
|---|---|---|---|
| `text/XGEAR_HUD4_store_info_condenser.png` | 「コンデンサ」「シールドを 1 ゲージ回復する」／ 購入の条件「残高 300 以上 ・ シールドが減っている」／ 発動の条件「購入できる かつ 回復の余地が 10% 以上」+ 棒の図 +「ここまで減ると自動で回復(予約の時)」／ 使える回数「1 出撃に 1 回 ・ 予約できる」／ マウスの絵「左長押し 購入」「右長押し 予約」／ キー「1-3 選ぶ」「G 長押し 基金」「R 閉じる」「Esc 閉じる」 | **要る**: 予約（2 か所）・右長押し・1 出撃に 1 回。🔴 要確認: 購入の条件の「シールドが減っている」と、発動の条件の「購入できる かつ」が §11.3（`docs/100:447`・`:454`）とずれる | `T_CC_H4S_store_info_condenser` ← `XGearCCHUDLook.cpp:4394`・`:4484` |
| `text/XGEAR_HUD4_store_info_mega_condenser.png` | 「メガコンデンサ」「シールドを全回復する」／「残高 800 以上 ・ シールドが減っている」／「購入できる かつ 回復の余地が 90% 以上」+ 棒 +「ここまで減ると自動で回復(予約の時)」／「1 出撃に 1 回 ・ 予約できる」／「左長押し 購入」「右長押し 予約」／ キーの行は同じ | **要る**（同じ理由と要確認） | `T_CC_H4S_store_info_mega_condenser` ← 同じ |
| `text/XGEAR_HUD4_store_info_respawn_hourglass.png` | 「リスポーン砂時計」「復帰までの待ちを短くする」／ 購入の条件「残高 1,200 以上」／ 発動の条件「残高が届いた時に自動で購入」「生きている間に買う → 次の待ちが短くなる」「待っている間に買う → 残りの待ちが短くなる」／「1 出撃に 1 回 ・ 予約できる」／「左長押し 購入」「右長押し 予約」／ キーの行は同じ | **要る**: 予約・右長押し・1 出撃に 1 回 +「残高が届いた時に自動で購入」（予約の働き。§11.3 の発動 = 倒された時 = `docs/100:454`） | `T_CC_H4S_store_info_respawn_hourglass` ← 同じ |
| `text/XGEAR_HUD4_store_reserved_stamp.png` | 「RESERVED」+ 下の線（#n は UE） | **消す**（予約の見えが無くなる）。焼き直しでなく撤去 | `T_CC_H4S_store_reserved_stamp` ← `:4447` |
| `text/XGEAR_HUD4_store_reserve_label.png` | 「RESERVE」「予約の口(先頭から自動で働く)」 | **要る**（ポーチの見出しへ） | `T_CC_H4S_store_reserve_label` ← `:4491` |
| `text/XGEAR_HUD4_store_store_banner.png` | 「STORE」「移動はできる ・ 照準と射撃は止まる ・ R / Esc で閉じる」 | 要らない | `T_CC_H4S_store_store_banner` ← `:4383`（上 70/120 だけ）・`:4389` |
| （別の zip）`T_CC_H4R_respawn_hint_store` | 「[R] ストアで出撃の準備ができます」 | 要らない | `XGearCCHUDLook.cpp:5619` |
| （新しく要る）専用アイテム 5 つの説明の欄 | 無い | 新しく作る（値段 600 = `docs/100:418`・「買った瞬間に発動」= `:455`） | 置き場 = `InfoId` の表を広げる |
| （UE の字・部品でない） | 「リスポーンまで買い物と予約ができる ・ R / Esc で閉じる」 | コードの字を替える | `XGearCCHUDLook.cpp:4385` |

- 字の無いガワ（焼き直しは要らない。使うかどうかだけ）:
  - `item_slot_select_white` = 残す
  - `item_slot_reserved_glass` = 使わなくなる（`:4445`）
  - `store_reserve_slot` = ポーチの口に使い回せる（`:4498`）
  - `hold_ring_track/_fill` = 残す（白の用は無くなる）
  - `store_info_panel*` = 残す
- 値段は焼き込みの中にも在ります（README の注「値段を変えたら焼き直す」）。

## 読み切れなかった所・未確認の所

1. 配る版（製品の版・計器なし）で、console から `xgear.CCStore*` の口が打てるか（Cheat の無い口が配る版に入っている事までは読んだ）。
2. 部品の画のうち `frame/…_mask.png`・`_glint.png`・`shell/` の reserved_glass・select_white・hold_ring の 2 つは、開いていません（README と確かめの画 `XGEAR_HUD4_store_shell_check.jpg` で字が無いと読んだだけ）。
3. role_items_v1 は、どの取り込みの道で入れるか（置き場の名前・`ITEMS` に足すか別の表か）が決まっていません。
4. 補修キットの絵と、ノイズビーコンの色の作り直しが出来ているか（`docs/100:480-481` の後の zip は `incoming` に在りません）。
5. `XGearCCFrameRec.cpp` の store の字の数 1（grep の数）は、中を見ていません（`store` の字では 0 行 = 「Reserve」などと思われるが未確認）。`XGearCCVfxBuild.cpp` の当たりは Niagara の `ParameterStore` と `Reserve` で、ストアと関係ありません（確かめた）。
6. 画素の基準のうち、ストアを閉じた見えの場面（day・night・resp）が、循環の見え（品の並び・ロールで替わる 3 枠目）でどう変わるかは、作りが決まってからの事で未確認です。
7. DESIGN_redeem の §3・§4 は流し読み（行の頭だけ）。§6・§11・§12 は全部読みました。
8. `XGearHUD.cpp`・`XGearTuning.h` の store・予約の当たりは、前のモード（v113 のストア・F1）の物で CC ではない、と読みました（中は開いていない）。
