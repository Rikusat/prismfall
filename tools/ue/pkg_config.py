# -*- coding: utf-8 -*-
"""pkg_config.py — 配る版（Cook と梱包）の設定 = UE の Config の 2 つの ini（Ric 2026-11-24 指示 7 = CORE CONQUEST・ハローベイスンだけを配る）。UE なし・数秒。

  py -3 -X utf8 tools/ue/pkg_config.py --show       今の設定（起動のマップ・Cook のマップ）を出す
  py -3 -X utf8 tools/ue/pkg_config.py --cc-only    配る版 = ハローベイスンだけ（起動のマップ = ハローベイスン・Cook のマップ = ハローベイスン 1 つ）
  py -3 -X utf8 tools/ue/pkg_config.py --restore    前へ戻す（--cc-only の前に取った控え *.pre_cc_only から）
  py -3 -X utf8 tools/ue/pkg_config.py --cook-audio CC の音の資産の置き場を「必ず Cook する」一覧に足す（docs/59 C-359 の音の分・音の第 2 段 2026-11-28）
                                                    = C++ が文字列で読む資産（/Game/XGear/Audio/CC = 第 1 段 74 個・/Game/XGear/Audio/CC2 = 第 2 段の芯の音）は、
                                                      マップから辿れない = 一覧に無いと配る版に入らず、前のコード合成で鳴る（無音にはならないが、作った音が出ない）

🔴 UE のプロジェクト（C:\\UE\\XGear5）はリポジトリの外 = この道具が、何をどう書いたかを印字する（黙って書かない）。控えは 1 回だけ取る（上書きしない）。
🔴 切り離す = 消さない（Ric）: PRISMFALL とほかのフィールドのマップ・資産は Content に残る。Cook のマップの一覧から外すだけ。
前（2026-11-24 まで）= 起動のマップ = UE のひな形（/Game/ThirdPerson/Lvl_ThirdPerson）・Cook のマップの指定なし
  = Cook はひな形の起動のマップだけを焼いた（CORE CONQUEST も PRISMFALL も入らない）= 配る版の設定は無かった。
"""
import argparse
import os
import re
import shutil
import sys

CFG = r"C:\UE\XGear5\Config"
ENGINE = os.path.join(CFG, "DefaultEngine.ini")
GAME = os.path.join(CFG, "DefaultGame.ini")
HALO = "/Game/XGear/Maps/XGear_CCK_HaloB"
MARK = "; 🔴 tools/ue/pkg_config.py --cc-only（Ric 2026-11-24 指示 7 = CORE CONQUEST・ハローベイスンだけを配る）"
MARK_A = "; 🔴 tools/ue/pkg_config.py --cook-audio（docs/59 C-359 = C++ が文字列で読む音の資産を必ず Cook する）"
AUDIO_DIRS = ["/Game/XGear/Audio/CC", "/Game/XGear/Audio/CC2", "/Game/XGear/Audio/CC3", "/Game/XGear/Audio/Voice", "/Game/XGear/Audio/Amb"]   # 🔴 Amb = 環境音の一新（2026-12-09・無いと配る版は環境音が無音 = 前の環境音も口で止めている）  #   # 🔴 CC3 = 音の第 3 段（2026-11-29）
MARK_V = "; 🔴 tools/ue/pkg_config.py --cook-vfx（docs/59 C-359 = C++ が文字列で読む効果の資産を必ず Cook する・P1 VFX 2026-12-03）"
VFX_DIRS = ["/Game/XGear/VFX", "/Game/XGear/VFX2"]   # VFX = 前の効果（NS_CC_*）・VFX2 = P1 VFX の新しい効果（NS_X1_*・材・メッシュ）


def read(p):
    with open(p, encoding="utf-8-sig") as fh:
        return fh.read()


def write(p, s):
    with open(p, "w", encoding="utf-8", newline="\r\n") as fh:
        fh.write(s.replace("\r\n", "\n"))


def show():
    e, g = read(ENGINE), read(GAME)
    gm = re.search(r"^GameDefaultMap=(.*)$", e, re.M)
    maps = re.findall(r"^\+MapsToCook=\(FilePath=\"([^\"]+)\"\)", g, re.M)
    print("[PKG-CFG] 起動のマップ（GameDefaultMap）= %s" % (gm.group(1).strip() if gm else "（無い）"))
    print("[PKG-CFG] Cook のマップ（MapsToCook）= %s" % (", ".join(maps) if maps else "指定なし（= 起動のマップとそこから辿れる物だけ）"))
    dirs = re.findall(r'^\+DirectoriesToAlwaysCook=\(Path="([^"]+)"\)', g, re.M)
    print("[PKG-CFG] 必ず Cook する置き場（DirectoriesToAlwaysCook）= %s" % (", ".join(dirs) if dirs else "指定なし"))
    missv = [d for d in VFX_DIRS if d not in dirs]
    print("[PKG-CFG] CC の効果の置き場 %s" % ("✅ 2 つとも一覧に在る" if not missv else "🔴 一覧に無い: %s（--cook-vfx で足す = 無いと配る版に効果が入らない恐れ）" % ", ".join(missv)))
    miss = [d for d in AUDIO_DIRS if d not in dirs]
    print("[PKG-CFG] CC の音の置き場 %s" % ("✅ 2 つとも一覧に在る" if not miss else "🔴 一覧に無い: %s（--cook-audio で足す = 無いと配る版は前のコード合成で鳴る）" % ", ".join(miss)))
    raws = re.findall(r'^\+DirectoriesToAlwaysStageAsUFS=\(Path="([^"]+)"\)', g, re.M)
    print("[PKG-CFG] 必ず梱包に入れる生のファイルの置き場（DirectoriesToAlwaysStageAsUFS）= %s" % (", ".join(raws) if raws else "🔴 指定なし（--stage-cc-raw で足す = 無いと配る版はタイトルへ入らず、自機が仮の箱）"))
    print("[PKG-CFG] 控え: %s / %s" % ("在る" if os.path.exists(ENGINE + ".pre_cc_only") else "無い", "在る" if os.path.exists(GAME + ".pre_cc_only") else "無い"))
    return 0


def cc_only():
    for p in (ENGINE, GAME):
        b = p + ".pre_cc_only"
        if not os.path.exists(b):
            shutil.copy2(p, b)
            print("[PKG-CFG] 控えを取った: %s" % b)
    e = read(ENGINE)
    new_gm = "GameDefaultMap=%s.%s" % (HALO, HALO.rsplit("/", 1)[-1])
    if re.search(r"^GameDefaultMap=.*$", e, re.M):
        e = re.sub(r"^GameDefaultMap=.*$", new_gm, e, count=1, flags=re.M)
    else:
        e = e.replace("[/Script/EngineSettings.GameMapsSettings]", "[/Script/EngineSettings.GameMapsSettings]\n" + new_gm, 1)
    write(ENGINE, e)
    g = read(GAME)
    sec = "[/Script/UnrealEd.ProjectPackagingSettings]"
    line = '+MapsToCook=(FilePath="%s")' % HALO
    if line not in g:
        if sec in g:
            g = g.replace(sec, sec + "\n" + MARK + "\n" + line, 1)
        else:
            g = g.rstrip("\n") + "\n\n" + sec + "\n" + MARK + "\n" + line + "\n"
    write(GAME, g)
    print("[PKG-CFG] 書いた: 起動のマップ = %s / Cook のマップ = %s だけ" % (HALO, HALO))
    return show()


def cook_dirs(dirs, mark, tag):
    b = GAME + ".pre_cook_" + tag
    if not os.path.exists(b):
        shutil.copy2(GAME, b)
        print("[PKG-CFG] 控えを取った: %s" % b)
    g = read(GAME)
    sec = "[/Script/UnrealEd.ProjectPackagingSettings]"
    want = ['+DirectoriesToAlwaysCook=(Path="%s")' % d for d in dirs]
    add = [w for w in want if w not in g]
    if add:
        blk = ("" if mark in g else mark + "\n") + "\n".join(add)
        if sec in g:
            g = g.replace(sec, sec + "\n" + blk, 1)
        else:
            g = g.rstrip("\n") + "\n\n" + sec + "\n" + blk + "\n"
        write(GAME, g)
        print("[PKG-CFG] 書いた: 必ず Cook する置き場に %s" % ", ".join(w.split('"')[1] for w in add))
    else:
        print("[PKG-CFG] もう在る（何も書いていない）")
    return show()


# 🔴 PKG1 の続き（2026-12-18）: L-A の色の LUT（XGearLookLA.cpp が字で読む /Game/XGear/Look/T_LA_LUT_CC）が梱包に無かった（REPORT_pkg1.md §12b）。
#    確かめる道具 = tools/net/xgear_pkg_check.py の B2（CC の名前でない C++ の字）
MARK_L = "; 🔴 tools/ue/pkg_config.py --cook-look（XGearLookLA.cpp が字で読む色の LUT の置き場を必ず Cook する・PKG1）"
LOOK_DIRS = ["/Game/XGear/Look"]


def cook_look():
    return cook_dirs(LOOK_DIRS, MARK_L, "look")


def cook_audio():
    return cook_dirs(AUDIO_DIRS, MARK_A, "audio")


def cook_vfx():
    return cook_dirs(VFX_DIRS, MARK_V, "vfx")


# 🔴 tune6（2026-12-11）: 空の材の置き場（軽い雲 M_CC_SkyCloud・電光の輪 M_CC_NeonRing・稲光 M_CC_Lightning と値の入れ物）= C++ が文字列で読む = 一覧に無いと配る版に入らない。
#    軽い雲（2026-11-28）の時から一覧に無かった = 配る版で軽い雲が出ていたかは未確認（パッケージの証人は取っていない）
MARK_S = "; 🔴 tools/ue/pkg_config.py --cook-sky（C++ が文字列で読む空の材 = 軽い雲・電光の輪・稲光を必ず Cook する・tune6 2026-12-11）"
SKY_DIRS = ["/Game/XGear/CC/Sky"]


def cook_sky():
    return cook_dirs(SKY_DIRS, MARK_S, "sky")


def restore():
    n = 0
    for p in (ENGINE, GAME):
        b = p + ".pre_cc_only"
        if os.path.exists(b):
            shutil.copy2(b, p)
            n += 1
            print("[PKG-CFG] 戻した: %s ← %s" % (p, b))
    if n == 0:
        print("[PKG-CFG] 🔴 控えが無い = 戻せない（--cc-only を回していない）")
        return 1
    return show()


# 🔴 LOAD1（2026-12-17・docs/78 §5z-48）: 製品の版を初めて梱包して計器（XGearCCFrameRec）で読んだ = C++ が文字列で読む材が 3 つ梱包に無かった:
#    /Game/XGear/Materials/M_XG_CCViewEmissive（帯・見せ弾・結晶の壁の材 = 毎フレーム読み直していた）・/Game/XGear/CC/Materials/MPC_XGearCC（材の値の入れ物）・
#    /Game/XGear/CC/KitMaterials/M_CCK_MARK（印の材）。置き場ごと「必ず Cook する」一覧に足す
MARK_M = "; 🔴 tools/ue/pkg_config.py --cook-cc-mats（C++ が文字列で読む CC の材 = M_XG_CCViewEmissive・MPC_XGearCC・M_CCK_MARK を必ず Cook する・LOAD1 2026-12-17）"
MAT_DIRS = ["/Game/XGear/Materials", "/Game/XGear/CC/Materials", "/Game/XGear/CC/KitMaterials"]


def cook_cc_mats():
    return cook_dirs(MAT_DIRS, MARK_M, "cc_mats")


# 🔴 LOAD1（2026-12-17・REPORT_load1.md §4b）: 開発の版のクライアントが読んだ名前（計器の読み込みの行）を、焼いた物の置き場と突き合わせた = 元に在るのに梱包に無い 184 個:
#    /Game/XGear/UI（HUD の部品の絵と UI の材 = 元 568 / 焼いた 0）・/Game/XGear/AI/CC_<ロール>_01 の機体のメッシュと材（絵だけ焼かれていた）。
#    コードの読みで同じ形: /Game/XGear/CC/Look/M_CC_HullHole・/Game/XGear/AI/RELIC_01。どれも C++ が文字列（か資産の台帳の置き場）で読む = マップから辿れない。
#    機体の置き場は Content に在る CC_* を全部（ロールを足した時に書き直さなくてよい = もう一度この口を回す）。確かめる道具 = tools/net/xgear_cook_check.py
MARK_T = "; 🔴 tools/ue/pkg_config.py --cook-cc-strings（C++ が文字列で読む HUD の部品・機体のメッシュ・船体の穴の材・レリックを必ず Cook する・LOAD1 2026-12-17）"
CONTENT_AI = r"C:\UE\XGear5\Content\XGear\AI"


def cook_cc_strings():
    gears = sorted(d for d in os.listdir(CONTENT_AI) if d.startswith("CC_") and os.path.isdir(os.path.join(CONTENT_AI, d)))
    if not gears:
        print("[PKG-CFG] 🔴 機体の置き場（%s\\CC_*）が 1 つも無い = 書かない" % CONTENT_AI)
        return 1
    dirs = ["/Game/XGear/UI", "/Game/XGear/CC/Look", "/Game/XGear/AI/RELIC_01"] + ["/Game/XGear/AI/%s" % d for d in gears]
    return cook_dirs(dirs, MARK_T, "cc_strings")


# 🔴 PKG1（2026-12-18・REPORT_pkg1.md §3）: 製品の版（BP185）で自機が仮の箱・タイトルへ入らない = C++ が Content の下から **生のファイル**（資産でない .txt・.ttf）で読む物が
#    梱包に 1 つも無かった: Content/XGear/Data（盤面の配置 cc_*.txt・機体の表 cc_gears.gen.txt・ステージの登録簿 stages.txt ほか 19 個）・Content/XGearFonts（HUD の書体と許諾の文 43 個）。
#    生のファイルは Cook の対象でない = 「必ず Cook する置き場」では入らない → 「必ず梱包に入れる置き場（pak の中）」DirectoriesToAlwaysStageAsUFS に足す（道は Content からの相対）。
#    確かめる道具 = tools/net/xgear_pkg_check.py の A（C++ の読み口から要る物を作り、梱包の一覧と照合する）。C++ に新しい生の置き場を足したら、ここの RAW_DIRS にも足す
MARK_R = "; 🔴 tools/ue/pkg_config.py --stage-cc-raw（C++ が生のファイルで読む置き場 = 盤面の配置・機体の表・ステージの登録簿・書体を梱包に入れる・PKG1 2026-12-18）"
RAW_DIRS = ["XGear/Data", "XGearFonts"]


def stage_cc_raw():
    b = GAME + ".pre_stage_cc_raw"
    if not os.path.exists(b):
        shutil.copy2(GAME, b)
        print("[PKG-CFG] 控えを取った: %s" % b)
    for d in RAW_DIRS:
        if not os.path.isdir("C:/UE/XGear5/Content/" + d):
            print("[PKG-CFG] 🔴 置き場が無い: Content/%s = 書かない" % d)
            return 1
    g = read(GAME)
    sec = "[/Script/UnrealEd.ProjectPackagingSettings]"
    want = ['+DirectoriesToAlwaysStageAsUFS=(Path="%s")' % d for d in RAW_DIRS]
    add = [w for w in want if w not in g]
    if add:
        blk = ("" if MARK_R in g else MARK_R + "\n") + "\n".join(add)
        if sec in g:
            g = g.replace(sec, sec + "\n" + blk, 1)
        else:
            g = g.rstrip("\n") + "\n\n" + sec + "\n" + blk + "\n"
        write(GAME, g)
        print("[PKG-CFG] 書いた: 必ず梱包に入れる置き場（生のファイル）に %s" % ", ".join(w.split('"')[1] for w in add))
    else:
        print("[PKG-CFG] もう在る（何も書いていない）")
    return show()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--show", action="store_true")
    g.add_argument("--cc-only", action="store_true")
    g.add_argument("--restore", action="store_true")
    g.add_argument("--cook-audio", action="store_true")
    g.add_argument("--cook-vfx", action="store_true")
    g.add_argument("--cook-sky", action="store_true")
    g.add_argument("--cook-cc-mats", action="store_true")
    g.add_argument("--cook-cc-strings", action="store_true")
    g.add_argument("--stage-cc-raw", action="store_true")
    g.add_argument("--cook-look", action="store_true")
    a = ap.parse_args()
    if a.show:
        return show()
    if a.cc_only:
        return cc_only()
    if a.cook_audio:
        return cook_audio()
    if a.cook_vfx:
        return cook_vfx()
    if a.cook_sky:
        return cook_sky()
    if a.cook_cc_mats:
        return cook_cc_mats()
    if a.cook_cc_strings:
        return cook_cc_strings()
    if a.cook_look:
        return cook_look()
    if a.stage_cc_raw:
        return stage_cc_raw()
    return restore()


if __name__ == "__main__":
    sys.exit(main())
