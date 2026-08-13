"""
PRISMFALL v1.0 — Image to 3D 用の個体切り出し（docs/13 / Ric 指示 2026-08-14）

  uv run --isolated --no-project --with pillow --python 3.12 python tools/crop_source_images.py

カタログ・三面図から【1画像 = 1個体】を原寸で切り出す。
🔴 品質要件: ラベル文字・枠線・隣の個体・ポイント表記を含めない / 余白を少し残す /
   拡大しない（原寸のみ）/ 背景はカタログの暗背景のまま（透過処理なし）。

BOXES の座標が単一真実源。ズレの修正はここを直して再実行する。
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


def std(i):
    """concept_04 標準モンスター列（8カード）。和名サブタイトル下〜POINT行上。"""
    x0 = 19.0 + 186.9 * i
    return C04, (int(x0 + 6), 165, int(x0 + 186.9 - 9), 320)


# concept_04 ボス列（4カード）。🔴 ラベル・POINT 行の縦位置がカードごとに数〜十数 px ずれている
# ため個別ボックス（和名下〜POINT行上を実測）。
# ⚠ ボスは絵とステータス文字がカード内で重なるため、文字を含めない範囲では
#   下へ伸びる結晶肢の下端が少し切れる（要件「文字・表記を含めない」を優先）。
BOSS_BOXES = {
    0: (26, 558, 380, 670),
    1: (400, 552, 735, 664),
    2: (774, 552, 1110, 666),
    3: (1156, 556, 1500, 654),
}


def boss(i):
    return C04, BOSS_BOXES[i]


def mach(i):
    """concept_03 GEAR MACHINES 列（6カード）。和名下〜CLASS行上。刃先が枠際まで来るため inset 4。"""
    x0 = 19.0 + 249.4 * i
    return C03, (int(x0 + 4), 170, int(x0 + 249.4 - 4), 340)


# 識別子 -> (元画像, (left, top, right, bottom))    ※すべて原寸ピクセル
BOXES = {
    # --- concept_04 標準モンスター（カタログ番号順。対応は名前で照合） ---
    "MON_CRYSTAL_SPIDER": std(0),     # 01. CRYSTAL SPIDER
    "MON_SHARD_GOLEM": std(1),        # 02. SHARD GOLEM
    "MON_ENERGY_ORB": std(2),         # 03. ENERGY ORB
    "MON_CORE_MINION": std(3),        # 04. CORE MINION
    "MON_BLINK_WASP": std(4),         # 05. BLINK WASP
    "MON_DEFENSE_DRONE": std(5),      # 06. DEFENSE DRONE
    "MON_SHIELD_CRAB": std(6),        # 07. SHIELD CRAB
    "MON_PLASMA_HOUND": std(7),       # 08. PLASMA HOUND
    # --- concept_04 ボス ---
    "MON_CRYSTAL_BEHEMOTH": boss(0),  # B-01
    "MON_VOID_SENTINEL": boss(1),     # B-02
    "MON_NEO_TYRANT": boss(2),        # B-03
    "MON_APEX_OVERLORD": boss(3),     # B-04
    # --- concept_03 機体（04. X-GEAR は改名済みの GM_CROSSGEAR に対応 / HANDOFF 決着済み） ---
    "GM_SPINNER_src_catalog": mach(0),   # 01. SPINNER（正式 _src は下のモデルシート版）
    "GM_TRIEDGE": mach(1),            # 02. TRI-EDGE
    "GM_RINGBLADE": mach(2),          # 03. RING BLADE
    "GM_CROSSGEAR": mach(3),          # 04. X-GEAR（旧名）
    "GM_STARBLADE": mach(4),          # 05. STAR BLADE
    "GM_COREDRILL": mach(5),          # 06. CORE DRILL
    # --- モデルシートの MAIN VIEW のみ（三面図・詳細図は含めない） ---
    # ⚠ SPINNER の MAIN VIEW は説明文(上左)・SPEC枠(左)・DETAIL UPバー(下)に囲まれており、
    #   文字・枠ゼロの矩形では左刃先(-48px)と下刃先(y>400)が部分的に切れる。
    #   要件「文字を含めない」を優先し、クリーンな catalog 版を併給する（GM_SPINNER_src_catalog）。
    "GM_SPINNER": (MS_SPIN, (292, 36, 692, 400)),
    "SEN_EXECRATOR": (MS_EXE, (278, 52, 532, 562)),
    "SEN_CRUSHER_WARDEN": (MS_WARD, (292, 44, 676, 545)),
}

os.makedirs(OUT, exist_ok=True)
srcs = {}
rows = []
for key, (src, box) in BOXES.items():
    if src not in srcs:
        srcs[src] = Image.open(os.path.join(REPO, src))
    im = srcs[src].crop(box)
    name = key if key.endswith("_catalog") else key + "_src"
    path = os.path.join(OUT, name.replace("_src_catalog", "_src_catalog") + ".png") \
        if key.endswith("_catalog") else os.path.join(OUT, key + "_src.png")
    im.save(path)
    rows.append((os.path.basename(path), src, box, im.size))
    print("%-36s %-46s box=%s  size=%dx%d  short=%d" %
          (os.path.basename(path), src, box, im.size[0], im.size[1], min(im.size)))

# --- コンタクトシート（検品用。成果物ではない） ---
TH = 200
cols = 6
n = len(rows)
rows_n = (n + cols - 1) // cols
sheet = Image.new("RGB", (cols * (TH + 8) + 8, rows_n * (TH + 26) + 8), (24, 22, 34))
d = ImageDraw.Draw(sheet)
for i, (name, src, box, size) in enumerate(rows):
    im = Image.open(os.path.join(OUT, name))
    im.thumbnail((TH, TH))
    x = 8 + (i % cols) * (TH + 8)
    y = 8 + (i // cols) * (TH + 26)
    sheet.paste(im, (x, y))
    d.text((x, y + TH + 2), name.replace("_src.png", ""), fill=(200, 200, 220))
sheet.save(SHEET)
print("\ncontact sheet:", SHEET)
