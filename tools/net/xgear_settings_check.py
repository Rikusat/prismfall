#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_settings_check.py — 設定の保存と読み込み（docs/89 §8・段 6 ④-d）を 3 本のランで確かめる。
   T1 = 設定の画面を実クリック（照準 + ×2・自由 −・方式・戻り方・効果 +・知らせ +）→ 戻る = 保存 → CORE CONQUEST の盤面へ着いて当たる
   T2 = 新しい起動で同じファイルを読む → 盤面へ着いて当たる
   T3 = 陰性対照: 自動のラン（--settings-file なし = -XGearNoSavedSettings）。前のランの書き残し（既定でない値）を置いても既定から始まり、当てない
   + Ric の設定ファイル（Saved/XGearSettings.txt）の sha1 がランの前後で同じ。

   🔴 2026-11-24（Ric の指示 7〜9）: 下の T1 / ② は前の入口（PRISMFALL のタイトル → モード選択 → CORE CONQUEST）の台本 = `--field f2` を明示した
      （xgear_ready.py の既定がハローベイスン + CC のタイトルになった = 明示しないと CC のタイトルが起動して台本の口〔xgear.ShellSettingsTest・ShellCCTest〕が押されない）。
      CC の入口の設定の画面は導線のゲート（tools/net/xgear_flow_check.py の「設定」の段）が見る。前の入口のゲートは回すのを止めた（tools/look/beta/board/GATES.md）。
   回し方（1 本ずつ前景）:
     rm -f C:/xgear_tools/meas/settings_t.txt
     T1: MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field f2 --skip-content --skip-build --skip-pull --lookdev --kill --shell --lookdev-sec 40 --shots 2 --force-attack 0 \
             --settings-file C:/xgear_tools/meas/settings_t.txt --exec-extra "xgear.ShellSettingsTest 4, xgear.ShellCCTest 12"   → set1.log
     T2: ... --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --lookdev --lookdev-sec 20 --settings-file C:/xgear_tools/meas/settings_t.txt   → set2.log
     T3: Saved/XGearSettings_auto.txt に T1 の後のファイルを写す → T2 から --settings-file を除いた形   → set3.log
     py -3 -X utf8 tools/net/xgear_settings_check.py --t1 set1.log --file settings_t_after_t1.txt --t2 set2.log --t3 set3.log --ric-sha <前> --ric-file C:/UE/XGear5/Saved/XGearSettings.txt
   陰性対照（道具）: --neg = T2 のログの「効いている値」の照準を既定へ書き換えた写しで ❌ になる事を確かめる。"""
import hashlib
import io
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

# 台本の押す順（照準 +・照準 +・自由 −・方式・戻り方・効果 +・知らせ +）を既定から押したときの値
EXPECT = {"aim": 0.2000, "fl": 0.0864, "tog": 1, "ret": 0, "sfx": 0.00, "cue": 0.00}
DEFAULT = {"aim": 0.1600, "fl": 0.0960, "tog": 0, "ret": 2}
RE_EFF = re.compile(r"\[CC-SETTINGS\] 盤面へ着いた: (.*?) ｜ 保存 = .*? ｜ 効いている値 = 照準 ([\d.]+)°/カウント・自由アングル ([\d.]+)・方式 (\d+)・戻り方 (\d+)・音量 効果 ([\d.]+) / 知らせ ([\d.]+)")


def rd(path):
    return io.open(path, encoding="utf-8", errors="replace").read().splitlines()


def eff(lines):
    ms = [RE_EFF.search(l) for l in lines]
    ms = [m for m in ms if m]
    if not ms:
        return None
    m = ms[-1]
    return {"how": m.group(1), "aim": float(m.group(2)), "fl": float(m.group(3)), "tog": int(m.group(4)), "ret": int(m.group(5)),
            "sfx": float(m.group(6)), "cue": float(m.group(7))}


def same(e, want, keys):
    return e is not None and all(abs(float(e[k]) - float(want[k])) < 1e-3 for k in keys)


def fmt(e):
    return "未測定" if e is None else "照準 %.4f・自由 %.4f・方式 %d・戻り方 %d・効果 %.2f・知らせ %.2f（%s）" % (e["aim"], e["fl"], e["tog"], e["ret"], e["sfx"], e["cue"], e["how"])


def arg(name):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else None


def main():
    R = []
    keys_all = ["aim", "fl", "tog", "ret", "sfx", "cue"]
    if "--neg" in sys.argv:
        t2 = rd(arg("--t2"))
        bad = [l.replace("効いている値 = 照準 %.4f" % EXPECT["aim"], "効いている値 = 照準 %.4f" % DEFAULT["aim"]) for l in t2]
        e = eff(bad)
        ok = not same(e, EXPECT, keys_all)
        print("[SETTINGS-CHECK] 陰性対照（T2 の効いている照準を既定へ書き換えた写し）%s ｜ %s" % ("✅ 名指しした" if ok else "🔴 見逃した", fmt(e)))
        return 0 if ok else 1
    if arg("--t1"):
        t1 = rd(arg("--t1"))
        n = sum(1 for l in t1 if "[SHELL-RIG] 段 6: SETTINGS のボタン" in l)
        R.append((n == 8, "T1 台本が設定の画面のボタンを実クリック 8 回（7 つ変える + 戻る）", "%d 回" % n))
        sv = [l for l in t1 if "[PLATFORM] 設定 保存 OK" in l and "settings_t" in l]
        R.append((len(sv) >= 1, "T1 戻る = 保存 OK（指定のファイル）", "%d 行" % len(sv)))
        e1 = eff(t1)
        R.append((same(e1, EXPECT, keys_all) and "当てた" in (e1 or {}).get("how", ""), "T1 盤面へ着いて当たった（効いている値 = 台本で変えた値）", fmt(e1)))
        ft = [l for l in t1 if "[FEAT] v54 設定の往復" in l]
        R.append((bool(ft) and all("✅" in l for l in ft), "T1 保存 → 読み戻しの往復（新しい 6 項目を含む）", "%d / %d ✅" % (sum(1 for l in ft if "✅" in l), len(ft))))
    if arg("--file"):
        kv = dict(l.split("=", 1) for l in rd(arg("--file")) if "=" in l)
        got = {"aim": float(kv.get("aimSens", "nan")), "fl": float(kv.get("freeLookSens", "nan")), "tog": int(kv.get("freeLookToggle", "-9")),
               "ret": int(kv.get("freeLookReturn", "-9")), "sfx": float(kv.get("sfxVolume", "nan")), "cue": float(kv.get("cueVolume", "nan"))}
        R.append((same(got, EXPECT, keys_all), "T1 の後のファイルの中身 = 台本で変えた値", " ".join("%s=%s" % (k, kv.get(k, "無い")) for k in ("aimSens", "freeLookSens", "freeLookToggle", "freeLookReturn", "sfxVolume", "cueVolume"))))
    if arg("--t2"):
        t2 = rd(arg("--t2"))
        ld = [l for l in t2 if "[PLATFORM] 設定 読込" in l and "settings_t" in l]
        R.append((len(ld) >= 1, "T2 新しい起動でファイルを読んだ", "%d 行" % len(ld)))
        e2 = eff(t2)
        R.append((same(e2, EXPECT, keys_all) and "当てた" in (e2 or {}).get("how", ""), "T2 盤面へ着いて当たった（効いている値 = ファイルの値）", fmt(e2)))
    if arg("--t3"):
        t3 = rd(arg("--t3"))
        e3 = eff(t3)
        R.append((e3 is not None and "当てない" in e3["how"] and same(e3, DEFAULT, ["aim", "fl", "tog", "ret"]),
                  "T3 陰性対照: 自動のラン = 前の書き残しを置いても既定から始まり、当てない", fmt(e3)))
        au = [l for l in t3 if "[PLATFORM] 設定 既定を使用" in l and "XGearSettings_auto.txt" in l]
        R.append((len(au) >= 1, "T3 置き場 = 自動のランのファイル（Ric のファイルを読まない）", "%d 行" % len(au)))
    if arg("--ric-sha") and arg("--ric-file"):
        now = hashlib.sha1(open(arg("--ric-file"), "rb").read()).hexdigest()
        R.append((now == arg("--ric-sha"), "Ric の設定ファイルの sha1 がランの前後で同じ", "%s → %s" % (arg("--ric-sha")[:10], now[:10])))
    for ok, name, got_s in R:
        print("  %s %s ｜ %s" % ("✅" if ok else "❌", name, got_s))
    ng = sum(1 for r in R if not r[0])
    print("[SETTINGS-CHECK] %s %d / %d 行" % ("✅" if (ng == 0 and R) else "❌", len(R) - ng, len(R)))   # 2026-11-24: 0 行（ログを渡していない）は ❌（前は ✅ 0 / 0 と出た・rc は前から 1）
    return 0 if (ng == 0 and R) else 1


if __name__ == "__main__":
    sys.exit(main())
