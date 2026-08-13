"""
PRISMFALL v1.0 — Image to 3D 用の個体切り出し（docs/13 / Ric 指示 2026-08-14）

  uv run --isolated --no-project --with pillow --python 3.12 python tools/crop_source_images.py

カタログ・三面図から【1画像 = 1個体】を原寸で切り出す。
🔴 品質要件: ラベル文字・枠線・隣の個体・ポイント表記を含めない / 余白を少し残す /
   拡大しない（原寸のみ）/ 背景はカタログの暗背景のまま（透過処理なし）。
BOXES の座標が単一真実源。ズレの修正はここを直して再実行する。

■ 対応の裁定（Ric 2026-08-14 / 判断1）
  - MON_APEX_OVERLORD_src   ← ③ concept_03 下段の **BOSS: CRYSTAL LORD (300P)** の絵
  - MON_CRYSTAL_BEHEMOTH_src ← ③ 下段の **ELITE GUARDIAN (100P)** の絵
    （v0.7 統合時に両者は現4ボス体系へ吸収された経緯。最上位ボスの視覚は CRYSTAL LORD が正）
  - ④ concept_04 の B-01 / B-04 の切り出しは unmatched/ に退避保管（削除しない）
  - MON_ENERGY_ORB は破棄（CRYS_S 流用の確定を維持。3D 化しない）
  - MON_CRYSTAL_HARVESTER_src は専用モデルシートから保管用に切り出す
    （生成には使わない: AI 基準モデルがこの枠を使用中とのこと）
"""

import os

from PIL import Image, ImageDraw

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO, "assets", "source_images")
SHEET = os.path.join(OUT, "_crop_contact_sheet.png")

C04 = "concept/concept_04_catalog_monsters.png"
C03 = "concept/concept_03_catalog_machines_stages.png"
MS_SPIN = "concept/modelsheet/machines/GM_SPINNER_modelsheet.png"
MS_EXE = "concept/modelsheet/sentinels/SEN_EXECRATOR_modelsheet.png"
MS_WARD = "concept/modelsheet/sentinels/SEN_CRUSHER_WARDEN_modelsheet.png"
MS_HARV = "concept/modelsheet/monsters/MON_CRYSTAL_HARVESTER_modelsheet.png"


def std(i):
    """concept_04 標準モンスター列（8カード）。和名サブタイトル下〜POINT行上。"""
    x0 = 19.0 + 186.9 * i
    return C04, (int(x0 + 6), 165, int(x0 + 186.9 - 9), 320)


def mach(i):
    """concept_03 GEAR MACHINES 列（6カード）。和名下〜CLASS行上。刃先が枠際まで来るため inset 4。"""
    x0 = 19.0 + 249.4 * i
    return C03, (int(x0 + 4), 170, int(x0 + 249.4 - 4), 340)


# 出力ファイル名（source_images/ 相対） -> (元画像, (left, top, right, bottom))  ※原寸ピクセル
BOXES = {
    # --- concept_04 標準モンスター（ORB は裁定で破棄 = 切り出さない） ---
    "MON_CRYSTAL_SPIDER_src.png": std(0),
    "MON_SHARD_GOLEM_src.png": std(1),
    "MON_CORE_MINION_src.png": std(3),
    "MON_BLINK_WASP_src.png": std(4),
    "MON_DEFENSE_DRONE_src.png": std(5),
    "MON_SHIELD_CRAB_src.png": std(6),
    "MON_PLASMA_HOUND_src.png": std(7),
    # --- concept_04 ボス（B-02 / B-03 のみ。B-01/B-04 の視覚は裁定で③に差し替え） ---
    "MON_VOID_SENTINEL_src.png": (C04, (400, 552, 735, 664)),
    "MON_NEO_TYRANT_src.png": (C04, (774, 552, 1110, 666)),
    # --- ③ concept_03 下段 MONSTERS & POINTS（旧 v0.6 ロースター帯 / Ric 裁定の対応付け） ---
    "MON_CRYSTAL_BEHEMOTH_src.png": (C03, (490, 834, 598, 940)),   # ELITE GUARDIAN (100P) の絵
    "MON_APEX_OVERLORD_src.png": (C03, (603, 834, 740, 940)),      # BOSS: CRYSTAL LORD (300P) の絵
    # --- ④ の B-01/B-04 切り出しは退避保管（削除しない / 裁定 e の精神） ---
    "unmatched/MON_CRYSTAL_BEHEMOTH_catalog04.png": (C04, (26, 558, 380, 670)),
    "unmatched/MON_APEX_OVERLORD_catalog04.png": (C04, (1156, 556, 1500, 654)),
    # --- concept_03 機体 ---
    "GM_SPINNER_src_catalog.png": mach(0),
    "GM_TRIEDGE_src.png": mach(1),
    "GM_RINGBLADE_src.png": mach(2),
    "GM_CROSSGEAR_src.png": mach(3),      # カタログ表記 04. X-GEAR = 改名済み旧名
    "GM_STARBLADE_src.png": mach(4),
    "GM_COREDRILL_src.png": mach(5),
    # --- モデルシートの MAIN VIEW のみ（三面図・詳細図は含めない） ---
    "GM_SPINNER_src.png": (MS_SPIN, (292, 36, 692, 400)),
    "SEN_EXECRATOR_src.png": (MS_EXE, (278, 52, 532, 562)),
    "SEN_CRUSHER_WARDEN_src.png": (MS_WARD, (292, 44, 676, 545)),
    "MON_CRYSTAL_HARVESTER_src.png": (MS_HARV, (344, 60, 740, 590)),
}

os.makedirs(OUT, exist_ok=True)
os.makedirs(os.path.join(OUT, "unmatched"), exist_ok=True)
srcs = {}
rows = []
for name, (src, box) in BOXES.items():
    if src not in srcs:
        srcs[src] = Image.open(os.path.join(REPO, src))
    im = srcs[src].crop(box)
    path = os.path.join(OUT, name.replace("/", os.sep))
    im.save(path)
    rows.append((name, src, box, im.size))
    print("%-46s %-46s box=%s  size=%dx%d  short=%d" %
          (name, src, box, im.size[0], im.size[1], min(im.size)))

# --- コンタクトシート（検品用。成果物ではない） ---
TH = 200
cols = 6
rows_n = (len(rows) + cols - 1) // cols
sheet = Image.new("RGB", (cols * (TH + 8) + 8, rows_n * (TH + 26) + 8), (24, 22, 34))
d = ImageDraw.Draw(sheet)
for i, (name, src, box, size) in enumerate(rows):
    im = Image.open(os.path.join(OUT, name.replace("/", os.sep)))
    im.thumbnail((TH, TH))
    x = 8 + (i % cols) * (TH + 8)
    y = 8 + (i // cols) * (TH + 26)
    sheet.paste(im, (x, y))
    d.text((x, y + TH + 2), name.replace("_src.png", "").replace(".png", ""), fill=(200, 200, 220))
sheet.save(SHEET)
print("\ncontact sheet:", SHEET)
