# assets/vfx_src — VFX の発注の絵の元（Ric が画像 AI / 動画 AI で作って置く）

- 何を置くか・文・大きさ・受け入れの基準 = `tools/look/beta/vfx_m1/ORDER_vfx_3.md` の ①（結晶が砕けるコマ送り）。
- 名前 = `CC_VFX_BURST_A.mp4`（軽い）・`CC_VFX_BURST_H.mp4`（重い）。画像 AI で並べた画にした時は同じ名前の `.png`（4 × 4 = 16 コマ）。
- 置いたら（CC が止まっている時に）: `py -3 -X utf8 tools/vfx/vfx_order_accept.py` = 置き場を全部測る（背景・真ん中・縁・終わり・色）。下見の画 = `C:/xgear_tools/vfx_accept/<名前>_view.png`。
- 動画（mp4・mov）は git に入れない（`.gitignore`）。1 MiB 以上の物は資産の台帳（`data/binary_ledger.json`・級 archive・復旧 = vfx_order）が守る = 置いたら `py -3 tools/asset_ledger.py --update`。
- 3D（② 壁の板・③ 縁の結晶）は ここではなく `assets/ai_models/cc_vfx/`（git の外・台帳が守る）。🔴 `assets/ai_models/core_conquest/` の下に置かない = 盤面の資産の取り込み（工程 20）が拾い、形を整えていない原本で取り込みが止まる。
