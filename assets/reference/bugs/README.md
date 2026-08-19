# assets/reference/bugs/ — 実走録画によるバグ報告の置き場（正典 / 2026-08-18 制定）

## 役割の違い
| 置き場 | 役割 |
|--------|------|
| `assets/reference/target/` | **完成形の北極星**（目標の動画・画像。docs/21 の分析対象） |
| **`assets/reference/bugs/`** | **実走録画によるバグ報告**（Ric が撮った「おかしい」の一次資料） |

## 命名規約
`<版数>_<症状>.mp4` — 例 `v12_guardian_anomaly.mp4` / `v12.1_mine_knockback.mp4`

## CC の扱い（義務）
1. **必ず自分で解析する**（設計ディレクターの所見は出発点であり断定ではない）。
   ffmpeg は PATH に無いが `imageio_ffmpeg` に同梱されている:
   `py -3 -c "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())"`
2. **暗所は明度補正して見る**。素のフレームでは黒に沈んで判定できない:
   `-vf "fps=1/1.5,eq=brightness=0.30:contrast=1.9,scale=960:-1"`
   判定箇所は `crop` して更に強く（`eq=brightness=0.42:contrast=2.4`）。
3. 報告は **一致 / 相違 / 追加発見** の三段階で書く。
4. **HUD を時刻の根拠に使う**（残時間・フェーズ名・SCORE・EVO/ORB が写っているので、
   録画の尺と実セッション秒がズレていても位置を特定できる）。
   ⚠ 実例: 所見の「t≈103〜108s」に対し実ファイルは 30.7s だった。**尺は必ず ffprobe で確認する**。
5. 抽出フレームは巨大なのでリポジトリに入れず `C:\UE\XGear5\Saved\bugvid\` へ出す。
   判定の証跡だけ `assets/preview/` に残す。
6. mp4 本体は `.gitignore` 済み（数十 MB）。**このフォルダに置いたこと自体を報告に書く**。
   ⚠ **2026-08-19 是正**: 本行はそう書いてあったが**実際には規則が無かった**。
   `assets/reference/bugs/*.mp4` を `.gitignore` へ追加した。
   なお `v12_guardian_anomaly.mp4`（70MB）は規則が無かった期間に**既にコミット済み**。
   履歴から除くかは Ric 裁定（CC は履歴を書き換えない）。
