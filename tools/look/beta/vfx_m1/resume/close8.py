# -*- coding: utf-8 -*-
"""判定の後（docs/78 §5z-13 判定 4・6）: 台帳の走査から assets/audio を外す + VFX の発注の置き場（assets/vfx_src）を分類する + 陰性対照 2 つ"""
import io, sys
sys.stdout.reconfigure(encoding="utf-8")
R = "C:/Users/佐藤　陸/prismfall/prismfall/"


def edit(rel, pairs):
    p = R + rel
    s = io.open(p, encoding="utf-8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (rel, s.count(a), a[:90])
        s = s.replace(a, b)
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)


edit("tools/asset_ledger.py", [
    ('    ("assets/fonts",        "build",   "font"),',
     '    ("assets/fonts",        "build",   "font"),\n'
     '    ("assets/vfx_src",      "archive", "vfx_order"),   # VFX の発注（Ric が画像 AI / 動画 AI で作る絵の元・docs/78 §5z-13・tools/look/beta/vfx_m1/ORDER_vfx_3.md）'),
    ('LEDGER_SKIP_DIRS = ("__pycache__", ".git")\n',
     'LEDGER_SKIP_DIRS = ("__pycache__", ".git")\n'
     '# 🔴 走査から外す置き場（Ric 2026-12-06・docs/78 §5z-13 判定 4 = 「資産の台帳の音 175 個 = 外す」）:\n'
     '#    assets/audio = 音。ゲームに取り込む WAV は、音の表（data/audio/cc_sfx_manifest*.json）を xgear_ready の音の突き合わせ\n'
     '#    （tools/audio/xgear_sfx_cpp.py --check ほか）で別に見ている = 欠けたら止まる。ほかは書き出しの控え・作業の出力・候補・聴く用\n'
     '#    = 設計（data/audio/）と道具から何度でも同じ物が出る中間物。1 MiB で切ると同じフォルダの一部だけが載り（cache2 = 634 個のうち 73 個）、\n'
     '#    音のキャッシュが無い機械では起動のたびに ⚠ が 175 行出た（素材の回の締め f7030ccc で入った）。\n'
     'LEDGER_SKIP_PREFIX = ("assets/audio/",)\n'),
    ('            rp = rel(p)\n            if rp in tracked:\n                continue\n',
     '            rp = rel(p)\n            if rp in tracked or rp.startswith(LEDGER_SKIP_PREFIX):\n                continue\n'),
    ('        print("  ⑧ update の握り潰し … " + ("✅ 🔴 で拒否" if hit else "🔴 素通り"))\n        shutil.move(keep + ".bak", keep)\n',
     '        print("  ⑧ update の握り潰し … " + ("✅ 🔴 で拒否" if hit else "🔴 素通り"))\n        shutil.move(keep + ".bak", keep)\n'
     '\n'
     '        # ---- ⑨ 走査から外した置き場（assets/audio）は拾わない（docs/78 §5z-13）/ ⑩ 外していない置き場は拾う（外し過ぎの陰性対照）----\n'
     '        snd = os.path.join(tmp, "assets", "audio", "cc", "cache2", "SELFTEST.wav")\n'
     '        os.makedirs(os.path.dirname(snd), exist_ok=True)\n'
     '        with io.open(snd, "wb") as fh:\n'
     '            fh.write(os.urandom(2 * 1024 * 1024))\n'
     '        rc, out = run_check()\n'
     '        hit = rc == 0 and "SELFTEST.wav" not in out\n'
     '        fails.append("⑨ assets/audio を拾った（走査から外せていない）") if not hit else None\n'
     '        print("  ⑨ 音の置き場 …… " + ("✅ 拾わない" if hit else "🔴 拾った"))\n'
     '        os.remove(snd)\n'
     '        vsrc = os.path.join(tmp, "assets", "vfx_src", "SELFTEST.png")\n'
     '        os.makedirs(os.path.dirname(vsrc), exist_ok=True)\n'
     '        with io.open(vsrc, "wb") as fh:\n'
     '            fh.write(os.urandom(2 * 1024 * 1024))\n'
     '        rc, out = run_check()\n'
     '        hit = "台帳未登録" in out and "SELFTEST.png" in out\n'
     '        fails.append("⑩ assets/vfx_src を拾わない（外し過ぎ）") if not hit else None\n'
     '        print("  ⑩ ほかの置き場 … " + ("✅ ⚠ が出た（拾う）" if hit else "🔴 出ない"))\n'
     '        os.remove(vsrc)\n'),
    ('    print("\\n✅ 陰性対照 8/8 — 台帳の検査は「壊れたら鳴る」ことが証明された")',
     '    print("\\n✅ 陰性対照 10/10 — 台帳の検査は「壊れたら鳴る」ことが証明された（⑨⑩ = 走査から外した置き場の確かめ）")'),
])
# 復旧の手順
p = R + "tools/asset_ledger.py"
s = io.open(p, encoding="utf-8").read()
i = s.index("RECOVER = {")
j = s.index('    "irreplaceable": (', i)
add = ('    "vfx_order": (\n'
       '        "Ric が画像 AI / 動画 AI で作り直す（物ごとの文・大きさ・受け入れの基準 = tools/look/beta/vfx_m1/ORDER_vfx_3.md）。"\n'
       '        "取り込んだ後の絵は UE の /Game/XGear/VFX2 に在る。CC が描いた代わり（tools/vfx/x2_textures.py）も在る = 欠けても前の絵で動く"\n'
       '    ),\n')
s = s[:j] + add + s[j:]
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("ok")
