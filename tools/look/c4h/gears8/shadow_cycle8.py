# -*- coding: utf-8 -*-
"""C-4H 段 8: 当て物の一巡りを影の写しで試す（当て済みの影から始める）。
   ① content の模型（UE の Content に新しい 3 鍵のフォルダの名前だけ + 17 が書くはずの gen.txt の行）→ --verify-ue が ✅
   ② 陰性対照: CC_DEFENDER_01 を前の機体の模型 + gen.txt に前の行 → --verify-ue が 🔴
   ③ --revert → 原本・コード・conform・UE の模型が「前」の状態へバイトのまま戻るか（作った時の写しと照らす）
   ④ もう一度当てて intake を回す（影を当て済みの状態に戻す = 4 方向の枚の元）
   py -3 -B -X utf8 shadow_cycle8.py <影の dir>"""
import hashlib
import os
import shutil
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
UE_REAL = r"C:\UE\XGear5"
SH = sys.argv[1]
UE = os.path.join(SH, "UE")
APPLY = os.path.join(os.path.dirname(HERE), "apply_gears8.py")
UID = {"CC_DEFENDER_01": "bc9d3ace-b8c0-4df3-8f8c-47fbb6c47770", "CC_JAMMER_01": "5b59c91b-c28b-4386-8f85-03ab108c8923",
       "CC_SUPPORT_01": "13eec03c-dc10-46f0-8c0f-f42f8cee92c0"}
GEN_HEAD = "# 生成物（17_build_cc_basin.py が UE の中でメッシュを測って書く）。手で直さない\n# 鍵 | 機首を +X へ向ける回転° | 寸法 X cm | Y cm | Z cm | 機首（UE のローカル）| 両端の断面の比\n"
GEN_NEW = GEN_HEAD + ("CC_ASSAULT_01|-90|62.5|98.3|26.3|+Y|27.6\nCC_DEFENDER_01|-90|97.9|87.5|52.9|+Y|1.8\nCC_JAMMER_01|-90|93.1|98.1|23.4|+Y|2.4\n"
                      "CC_OPERATOR_01|-90|98.6|78.9|39.0|+Y|15.3\nCC_SUPPORT_01|-90|91.0|97.7|70.9|+Y|13.5\n")


def run(*args):
    r = subprocess.run([sys.executable, "-B", "-X", "utf8", APPLY, "--root", SH, "--ue", UE] + list(args), capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = (r.stdout or "") + (r.stderr or "")
    print("$ apply_gears8.py %s → rc=%d" % (" ".join(args), r.returncode))
    print("\n".join("   " + ln for ln in out.splitlines() if not ln.startswith("[C4H8-GEAR] 木 =")))
    return r.returncode


def mock_key(key, uid):
    d = os.path.join(UE, "Content", "XGear", "AI", key)
    if os.path.exists(d):
        shutil.rmtree(d)
    for sub, fn in (("Textures", "Color_%s.uasset" % uid), ("Textures", "ORM_%s.uasset" % uid), ("StaticMeshes", "%s_ai.uasset" % key),
                    ("Materials", "tripo_material_%s.uasset" % uid)):
        os.makedirs(os.path.join(d, key + "_ai", sub), exist_ok=True)
        open(os.path.join(d, key + "_ai", sub, fn), "w", encoding="utf-8").write("模型（content の後のつもり）\n")
    open(os.path.join(d, "MI_XGear_%s.uasset" % key), "w", encoding="utf-8").write("模型\n")


def tree(d):
    out = []
    for dp, _dn, fn in os.walk(d):
        for f in fn:
            p = os.path.join(dp, f)
            out.append((os.path.relpath(p, d).replace(os.sep, "/"), hashlib.sha256(open(p, "rb").read()).hexdigest()[:12]))
    return sorted(out)


gen = os.path.join(UE, "Content", "XGear", "Data", "cc_gears.gen.txt")
print("== ① content の模型 → --verify-ue（✅ のはず）")
for k, u in UID.items():
    mock_key(k, u)
open(gen, "w", encoding="utf-8", newline="\n").write(GEN_NEW)
rc1 = run("--verify-ue")
print("== ② 陰性対照: CC_DEFENDER_01 = 前の機体の模型 + gen.txt に前の行 → --verify-ue（🔴 のはず）")
mock_key("CC_DEFENDER_01", UID["CC_JAMMER_01"])
open(gen, "w", encoding="utf-8", newline="\n").write(GEN_NEW.replace("CC_DEFENDER_01|-90|97.9|87.5|52.9|+Y|1.8", "CC_DEFENDER_01|-90|93.1|98.1|23.4|+Y|2.4"))
rc2 = run("--verify-ue")
print("== ③ 新しい模型に戻して --revert")
mock_key("CC_DEFENDER_01", UID["CC_DEFENDER_01"])
open(gen, "w", encoding="utf-8", newline="\n").write(GEN_NEW)
rc3 = run("--revert")
# 照らす: 原本の sha・コード・conform・UE の模型
g = os.path.join(SH, "assets", "ai_models", "core_conquest", "gears")
real_g = os.path.join(REPO, "assets", "ai_models", "core_conquest", "gears")
ok = True
for f in sorted(os.listdir(real_g)):
    a = hashlib.sha256(open(os.path.join(real_g, f), "rb").read()).hexdigest()
    p = os.path.join(g, f)
    b = hashlib.sha256(open(p, "rb").read()).hexdigest() if os.path.exists(p) else None
    print("   原本 %-17s 本物 %s… ｜ 影（戻した後）%s… → %s" % (f, a[:12], (b or "（無い）")[:12], "✅" if a == b else "🔴"))
    ok &= a == b
extra = sorted(set(os.listdir(g)) - set(os.listdir(real_g)))
print("   影にだけ在る原本: %s %s" % (extra or "無し", "✅" if not extra else "🔴"))
ok &= not extra
a = open(os.path.join(REPO, "tools", "cc_gear_intake.py"), "rb").read()
b = open(os.path.join(SH, "tools", "cc_gear_intake.py"), "rb").read()
print("   tools/cc_gear_intake.py 本物とバイト一致 = %s" % (a == b))
ok &= a == b
for f in ("CC_DEFENDER_01_ai.glb", "CC_JAMMER_01_ai.glb"):
    p = os.path.join(SH, "assets", "ai_processed", f)
    print("   ai_processed/%s = %s" % (f, hashlib.sha256(open(p, "rb").read()).hexdigest()[:16] if os.path.exists(p) else "（無い）"))
ok &= hashlib.sha256(open(os.path.join(SH, "assets", "ai_processed", "CC_DEFENDER_01_ai.glb"), "rb").read()).hexdigest().startswith("d10002698a5e")
ok &= not os.path.exists(os.path.join(SH, "assets", "ai_processed", "CC_JAMMER_01_ai.glb"))
# UE の模型: CC_DEFENDER_01 = 作った時の模型（前の機体の名前）と同じか・CC_JAMMER_01 が Content に無いか
mk = tree(os.path.join(UE, "Content", "XGear", "AI", "CC_DEFENDER_01"))
names = sorted(os.path.relpath(os.path.join(dp, f), os.path.join(UE_REAL, "Content", "XGear", "AI", "CC_DEFENDER_01")).replace(os.sep, "/")
               for dp, _dn, fn in os.walk(os.path.join(UE_REAL, "Content", "XGear", "AI", "CC_DEFENDER_01")) for f in fn)
same = [n for n, _h in mk] == names
print("   UE の模型 Content/XGear/AI/CC_DEFENDER_01 のファイルの名前 = 本物の UE の今のフォルダと同じ（前の機体）= %s（%d ファイル）" % (same, len(mk)))
ok &= same
jam = os.path.exists(os.path.join(UE, "Content", "XGear", "AI", "CC_JAMMER_01"))
print("   UE の模型 Content/XGear/AI/CC_JAMMER_01 が Content に残っていない = %s（Saved/cc_gear_after8 へ）" % (not jam))
ok &= not jam
mi = os.path.exists(os.path.join(UE, "Content", "XGear", "Materials", "MI_GearCore4_CC_DEFENDER_01_ai.uasset"))
print("   UE の模型 MI_GearCore4_CC_DEFENDER_01_ai.uasset が Content に戻った = %s" % mi)
ok &= mi
print("== ③ の照らし: %s" % ("✅ 前の状態へ戻った" if ok else "🔴"))
print("== ④ もう一度当てる（影を当て済みに）")
# 戻した後の Saved の控えと後の物を片付けてから（もう一度当てると、同じ退避先に前の物が在れば止まる = 正しい止まり方）
for d in ("cc_gear_before8", "cc_gear_after8"):
    p = os.path.join(UE, "Saved", d)
    if os.path.exists(p):
        print("   片付け（影だけ）: %s の %d ファイル → 名前を変えて脇へ（rmtree は影の長い道で 260 字を越えて落ちる）" % (p, sum(len(fn) for _dp, _dn, fn in os.walk(p))))
        k = 1
        while os.path.exists("%s_old%d" % (p, k)):
            k += 1
        os.rename(p, "%s_old%d" % (p, k))
rc4 = run()
print("== まとめ: ① rc=%d（0 のはず）・② rc=%d（1 のはず）・③ rc=%d・照らし %s・④ rc=%d" % (rc1, rc2, rc3, "✅" if ok else "🔴", rc4))
