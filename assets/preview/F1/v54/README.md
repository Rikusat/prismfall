# v54 シェル 全画面の実写（たたき台 / Ric のデザイン評価用）

正典 = docs/53。実装 = **C++ 構築 UMG（.uasset なし）** = v42.1 の方式。
撮影 = `ready --lookdev --shell`（実 RHI・1600×900 相当のオフスクリーン）。

| ファイル | 画面 | 撮り方 |
|---|---|---|
| `01_TITLE.png` | TITLE | 通常フロー t=8s |
| `02_MODE_SELECT.png` | MODE_SELECT | `xgear.ShellGoto 2` |
| `03_LOBBY.png` | LOBBY（着席中） | 通常フロー t=24s |
| `04_MATCH.png` | GEAR_SELECT→MATCH の直前 | 通常フロー t=36s |
| `05_RESULT.png` | RESULT | **完全ループ**（`xgear.SessionSec 30` で試合を短縮）t=95s |
| `06_SETTINGS.png` | SETTINGS | `xgear.ShellGoto 7` |

任意の画面を実機で見るには: **`xgear.ShellGoto <1..7>`**
（1=TITLE 2=MODE_SELECT 3=LOBBY 4=GEAR_SELECT 5=MATCH 6=RESULT 7=SETTINGS）。

## 実装した共通言語（docs/53 §3 冒頭）

- **結晶ファセットのブラケット**（四隅・シアン 2px）
- **十二宮の装飾円**（12 目盛り・微速で回る = 0.055 rad/s）
- **暗い半透明の下地** + シアン発光
- **出現イージング**（0.45s の ease-out・下から 26px せり上がる）
  — 「静止した UI は安く見える」（§3a）への最小の答え
- 画面下端の **Traffic 光条**（7 本が流れる。UI に材を持ち込まないので Slate 線で
  同じ**言語**を再現している = .uasset なしの方針を崩さない）

## 🔴 Ric に見てほしいところ（デザインの裁定）

1. **TITLE の背景**（§7-3 の裁定待ち）: 今は「その場の走路」がそのまま背景。
   docs/53 §3a は「結晶の峡谷 or 王の蓋」を挙げている。**題材を選んでほしい**
   （選べば `xgear.ShellGoto 1` + カメラ位置の固定で作り込む）。
2. **ロゴ**（§7-1）: 今は既定どおり **PRISMFALL**（ゲーム名）+ 小さく X-GEAR（機体）。
   フォントはエンジン既定なので、**ロゴらしさは未着手**。専用の絵にするか字のままか。
3. **暗さ**: 下地の不透明度は 0.86。世界を見せたいならもっと薄く、
   メニューを読ませたいならもっと濃く。**どちらに寄せるか**。
4. **MODE_SELECT の COMING SOON 枠**: 2 枚置いた（§3b の任意要素）。
   製品感が出るか、それとも未完成に見えるか。
5. **LOBBY の席**: 7 席が縦に並ぶだけ。アイコンは今は文字 1 字のプレースホルダ。
