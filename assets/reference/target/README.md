# assets/reference/target/ — 完成形の北極星（docs/21・25 の分析対象）

## 中身

| ファイル | git | 役割 |
|---|---|---|
| `frames_real_third/f_001..015.png` | ✅ **追跡** | `..._VIDEO_Real_third_855_0.mp4` の毎秒フレーム。**docs/25 が仕様の根拠として引用しているのはこれ**（走路要素 a〜h） |
| `frames_ric_demo/rd_01..07.png` | ✅ **追跡** | `ric_demo_angle_20260816.mp4` のフレーム。CAM_V10 の構図根拠 |
| `ric_demo_angle_20260816.mp4`（3.65 MB） | ✅ **追跡** | Ric 自身の録画。アングル「100 点」の一次資料。5 MiB 未満 |
| `kling_20260813_*.mp4`（3 本 / 83 MB） | ❌ 追跡外 | Kling 生成の北極星動画。docs/21 の分析対象 |

## 🔴 v26（2026-08-20 / Ric 裁定）— `kling_*.mp4` は git に入っていない

規約 = **docs/13 §16**。台帳 = `data/binary_ledger.json`（sha256 記録済み）。

- **ファイルは手元に在る。消していない。** 🔴 **`git clean -x` 系を使わないこと。**
- **設計正典は失われていない**: docs が実際に引用しているのは**抽出フレーム**であり、
  それは追跡され続けている（= 可読な形で git に在る）。
- 🔴 **ただしこの 3 本は本リポジトリで唯一「再取得の当てが無い」資産である。**
  Kling 生成物であり、`source_images/` のような種も無い。
  → **外部バックアップ（Drive 等）が唯一の保全** = docs/13 §16.5 の Ric 宿題。

## 追加するとき

- 動画を足したら **`py -3 tools/asset_ledger.py --update`** を回して台帳を更新しコミットする。
- 動画から判断の根拠を取ったら、**そのフレームを切り出して追跡側に置く**
  （`frames_*/`）。動画は一次資料、フレームが正典の可読な形。
- 抽出コマンドの例（ffmpeg は `imageio_ffmpeg` に同梱 = `assets/reference/bugs/README.md` §CC の扱い）:

      ffmpeg -i <video> -vf "fps=1,scale=1280:-1" frames_xxx/f_%03d.png
