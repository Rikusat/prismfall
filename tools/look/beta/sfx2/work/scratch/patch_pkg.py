# -*- coding: utf-8 -*-
import io

p = "C:/Users/佐藤　陸/prismfall/prismfall/tools/ue/pkg_config.py"
s = io.open(p, encoding="utf-8", newline="").read()
crlf = "\r\n" in s
t = s.replace("\r\n", "\n")
NL = "\\n"   # ファイルに書く「バックスラッシュ + n」
rep = [
    ('  py -3 -X utf8 tools/ue/pkg_config.py --restore    前へ戻す（--cc-only の前に取った控え *.pre_cc_only から）\n',
     '  py -3 -X utf8 tools/ue/pkg_config.py --restore    前へ戻す（--cc-only の前に取った控え *.pre_cc_only から）\n'
     '  py -3 -X utf8 tools/ue/pkg_config.py --cook-audio CC の音の資産の置き場を「必ず Cook する」一覧に足す（docs/59 C-359 の音の分・音の第 2 段 2026-11-28）\n'
     '                                                    = C++ が文字列で読む資産（/Game/XGear/Audio/CC = 第 1 段 74 個・/Game/XGear/Audio/CC2 = 第 2 段の芯の音）は、\n'
     '                                                      マップから辿れない = 一覧に無いと配る版に入らず、前のコード合成で鳴る（無音にはならないが、作った音が出ない）\n'),
    ('MARK = "; 🔴 tools/ue/pkg_config.py --cc-only（Ric 2026-11-24 指示 7 = CORE CONQUEST・ハローベイスンだけを配る）"\n',
     'MARK = "; 🔴 tools/ue/pkg_config.py --cc-only（Ric 2026-11-24 指示 7 = CORE CONQUEST・ハローベイスンだけを配る）"\n'
     'MARK_A = "; 🔴 tools/ue/pkg_config.py --cook-audio（docs/59 C-359 = C++ が文字列で読む音の資産を必ず Cook する）"\n'
     'AUDIO_DIRS = ["/Game/XGear/Audio/CC", "/Game/XGear/Audio/CC2"]\n'),
    ('    print("[PKG-CFG] 控え: %s / %s" % (',
     '    dirs = re.findall(r\'^\\+DirectoriesToAlwaysCook=\\(Path="([^"]+)"\\)\', g, re.M)\n'
     '    print("[PKG-CFG] 必ず Cook する置き場（DirectoriesToAlwaysCook）= %s" % (", ".join(dirs) if dirs else "指定なし"))\n'
     '    miss = [d for d in AUDIO_DIRS if d not in dirs]\n'
     '    print("[PKG-CFG] CC の音の置き場 %s" % ("✅ 2 つとも一覧に在る" if not miss else "🔴 一覧に無い: %s（--cook-audio で足す = 無いと配る版は前のコード合成で鳴る）" % ", ".join(miss)))\n'
     '    print("[PKG-CFG] 控え: %s / %s" % ('),
    ('def restore():',
     'def cook_audio():\n'
     '    b = GAME + ".pre_cook_audio"\n'
     '    if not os.path.exists(b):\n'
     '        shutil.copy2(GAME, b)\n'
     '        print("[PKG-CFG] 控えを取った: %s" % b)\n'
     '    g = read(GAME)\n'
     '    sec = "[/Script/UnrealEd.ProjectPackagingSettings]"\n'
     '    want = [\'+DirectoriesToAlwaysCook=(Path="%s")\' % d for d in AUDIO_DIRS]\n'
     '    add = [w for w in want if w not in g]\n'
     '    if add:\n'
     '        blk = ("" if MARK_A in g else MARK_A + "' + NL + '") + "' + NL + '".join(add)\n'
     '        if sec in g:\n'
     '            g = g.replace(sec, sec + "' + NL + '" + blk, 1)\n'
     '        else:\n'
     '            g = g.rstrip("' + NL + '") + "' + NL + NL + '" + sec + "' + NL + '" + blk + "' + NL + '"\n'
     '        write(GAME, g)\n'
     '        print("[PKG-CFG] 書いた: 必ず Cook する置き場に %s" % ", ".join(w.split(\'"\')[1] for w in add))\n'
     '    else:\n'
     '        print("[PKG-CFG] もう在る（何も書いていない）")\n'
     '    return show()\n'
     '\n\n'
     'def restore():'),
    ('    g.add_argument("--restore", action="store_true")',
     '    g.add_argument("--restore", action="store_true")\n    g.add_argument("--cook-audio", action="store_true")'),
    ('    if a.cc_only:\n        return cc_only()',
     '    if a.cc_only:\n        return cc_only()\n    if a.cook_audio:\n        return cook_audio()'),
]
for a_, b_ in rep:
    assert t.count(a_) == 1, a_[:60]
    t = t.replace(a_, b_)
if crlf:
    t = t.replace("\n", "\r\n")
io.open(p, "w", encoding="utf-8", newline="").write(t)
print("ok")
