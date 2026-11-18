# 依頼: C-4H 段 8 機体 3 体の受け入れの下ごしらえ（新しいディフェンダー・サポート・ジャマー〔前のディフェンダー〕）= UE を使わない部分

リポジトリ = `C:\Users\佐藤　陸\prismfall\prismfall`。あなたは「資産の役」。私（実装役）は同じ時間に C++（5 つ目のロール・カメラの柱）と UE のランを回している。
前の版の同じ形の仕事 = C-4H 段 4 の資産の役（`tools/look/c4h/assets_report3.md`・`tools/look/c4h/assets3/`〔measure10.py・emis_color.py・op_eye_out.py・run_gear_shadow.py・gear_conform_sha.txt〕）= OPERATOR_01 の受け入れ。**手順と道具はそれに倣う**。

## Ric の指示（2026-11-19・原文の要旨）
- 今の `assets/ai_models/core_conquest/gears/DEFENDER_01.glb` はジャマーの機体にする → `JAMMER_01.glb` に名前を付け替える（受け入れの記録・参照もすべて付け替える）。
- Ric が新しいディフェンダーを `gears/DEFENDER_NEW.glb` として置いた → 受け入れて `DEFENDER_01.glb` の名前にする。**前の向き = 大きな結晶の盾が左右に開き、中央に尖った結晶がある側（正面の画の側）**。
- Ric がサポートを `gears/SUPPORT_01.glb` として置いた → 受け入れる。**前の向き = 尖った銀の刃の先が向く側（Ric の判断）**。今アサルトの形を借りているサポートの仮の機体を置き換える。
- 3 体ともキー 4 の役割の切り替えで乗れるところまで（C++ = 私）。挙動は今の採用の組のまま。**大きさはオペレーターと同じ作法（乗っているときの画面の大きさ）で合わせ、前後の数を出す**（UE の画面の数は私が測る）。
- 🔴 新しいディフェンダーは発光が青、サポートは黄緑。チーム色（青 / 赤）とぶつからないか（赤チームのディフェンダーが味方に見えないか）を測って書く（UE の枚で測るのは私。あなたは材から読む見込み）。
- 正典 = `docs/78` §5f（Ric の物 = 読むだけ）・§5e（オペレーター）・§5b。

## 先に読む物
- `tools/cc_gear_intake.py`（受け入れ = 1 機ずつ機首を測り、回転だけで +Z へそろえる・`FRONT_BY_EYE` = 形の推定でなく目印で前を決める表）・`tools/conform_static_front.py`・`tools/ue/02_import_ai_assets.py`（`_cc_gear_keys` = gears/ のファイル名が登録簿 = 鍵 `CC_<名>`）・`tools/ue/17_build_cc_basin.py`（`FRONT_BY_EYE` を読む所）。
- C++ は読むだけ: `tools/ue/cpp_src/XGear/XGearCCPawn.cpp` の `ApplyGear`（最長の辺を `HullLongestM × 倍率` にそろえる・`GearYawFix`）・`ApplyCameraCfg`（アーム = 1.5 × max(船幅, 0.6 × 船長)・注視点）・`XGearCCGameMode.cpp` の `GearKeyForRole`・`GearYawFix` の元。
- 前の版: `tools/look/c4h/assets_report3.md`（§2 オペレーターの向き・§3 発光の色・§4 キー 4）・`REPORT_C1.txt` §1.6（ASSAULT = +Z / DEFENDER = +X の形の推定）。
- メモリの教訓（読むだけ）: `C:\Users\佐藤　陸\.claude\projects\C--Users------prismfall-prismfall\memory\` の `c4h-handling-aim-lessons.md`（段 5 の大きさ・カメラは寸法に付く）・`visible-collision-and-camera.md`。

## やる事
1. **3 体を測る**（原本は読むだけ）: 外形（glTF の軸ごとの長さ）・三角形・材・テクスチャの発光の色（`assets3/emis_color.py` の作法 = 色相の分布）。前の DEFENDER_01（= ジャマー）も同じ表に。
2. **前の向き**: Ric の言葉で決める（形の推定ではない）。新しいディフェンダー = 盾が左右に開き中央に尖った結晶がある側 / サポート = 尖った銀の刃の先が向く側 / ジャマー = 前のディフェンダーの受け入れのとき決まっていた向き（`cc_gear_intake.py` の測り = REPORT_C1 §1.6 の +X）のまま。
   測り方を書く（例: 水平 8 方向から描いて目印の画素を数える = 段 4 の op_eye の作法）。🔴 前後 180° の取り違えは機械では決まらない = **そろえた後の glb を前・後・左・右から描いた 4 枚 × 3 体**を 1 枚に並べて `assets/preview/CC/C4H8_gears_views.jpg`（参照の画素は入れない・私がコミットする）。前の機体（ASSAULT・OPERATOR）も同じ向きで 1 列ずつ添える（比べるため）。
3. **影の写しで受け入れを通す**: scratch に影の写し（前の版の mk_shadow の作法）を作り、付け替え後の名前（`JAMMER_01.glb`・`DEFENDER_01.glb`〔= 新しい〕・`SUPPORT_01.glb`）で `cc_gear_intake.py` を回し、出力（`CC_<名>_01_ai.glb`）の機首が +Z か・外形が測りと合うかを確かめる。🔴 **原本のファイルはハードリンク**（前の影の写しが同じ中身を指している）= 影の写しの原本へ**書き込まない**（読むだけ・写すならコピー）。
4. **大きさの見込み**: C++ の式（最長の辺 = `HullLongestM` × 倍率・カメラのアーム = 倍率の前の船体）で、乗っているカメラから見た幅・高さ・面積を OPERATOR と比べる見込み（前の版の ride_size の作法・【導】と書く）。**幅を OPERATOR にそろえる倍率**の見込みと、その倍率での実寸（半幅が OPERATOR の 1.60 m を越えないか = 書き出しの柵の余白の検査 1.9 m に効く）。UE の画面の数は私が測る。
5. **付け替えの当て物** `tools/look/c4h/apply_gears8.py`（`--check` / 当てる / `--revert`・前の版の作法 = 前の形が在ることを確かめてから書く）:
   - 原本の付け替え（順 = ① `DEFENDER_01.glb` → `JAMMER_01.glb` ② `DEFENDER_NEW.glb` → `DEFENDER_01.glb`）。証人 = sha（後の JAMMER_01 = 前の DEFENDER_01 `b17f03cf…`・後の DEFENDER_01 = DEFENDER_NEW `f41ca943…`・SUPPORT_01 = `91a2ac58…`）。
   - `cc_gear_intake.py` の `FRONT_BY_EYE`（新しいディフェンダー・サポート・必要ならジャマー）。🔴 向きの記録が他にもあるか（17・`GearYawFix` の元・前の受け入れの記録）を探し、鍵 `CC_DEFENDER_01` に前の機体の向きが残らない作りにする。
   - 「今も読まれる記録」（台帳 `data/binary_ledger.json` は私が `asset_ledger.py --update` で直す = 当て物では触らない / 受け入れの記録・docs/81 の棚など）の DEFENDER_01 → JAMMER_01 の付け替えの一覧と案。日付つきの過去の報告は書き換えない（対応の 1 行を足す案だけ）。
6. **発光の色の見込み**: 新しいディフェンダー（青）・サポート（黄緑）・ジャマー（前のディフェンダー）の材の色相と、チーム色（青 / 赤 = `XGearCCTuning.h` の色）との近さ。答えは UE の枚（私）= 見込みと書く。

## 🔴 守る事
- **UE を起動しない**。本物の原本を付け替えない・書き換えない（当て物の中だけ）。`assets/ai_processed/` の本物を書かない（影の写しへ）。C++・docs・`data/`・git に触れない。
- Blender で描くなら STATE に始めと終わりの時刻を書く（私の性能のランと重ねないため）。描画は軽く（解像度は小さく）。
- 報告の数は測った物だけ（【測】【導】【推し量った】を分ける）。報告は日本語。途中経過は `tools/look/c4h/STATE_gears8.md` に 1 行ずつ。

## 返す物
- `tools/look/c4h/gears_report8.md`: 測りの表・前の向きと測り方・4 方向の枚の場所・影の写しの受け入れの結果・大きさの見込み（倍率・実寸・半幅）・発光の色の見込み・付け替えの一覧・当て物の使い方・私が回す手順・未測定の一覧。
- `tools/look/c4h/apply_gears8.py`・`tools/look/c4h/gears8/`（道具と記録）・`assets/preview/CC/C4H8_gears_views.jpg`。
最後の返答は場所と要点だけを日本語で短く。
