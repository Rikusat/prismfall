# -*- coding: utf-8 -*-
"""HUD4l 手順 6（DIST1 への申し送り）: 丸ごとの梱包のための C: の空きの候補を数える（読むだけ・何も消さない・中身は開かない = 大きさだけ）。
  出す物: 置き場ごとの大きさ（固いリンクは 1 回だけ数える = 消して実際に空く量に近い）・誰の物・消してよいかの決まり（分かる物だけ）。
  使い方: py -3 -X utf8 free_cands.py <出すファイル>"""
import os
import sys
import time

U = r"C:\Users\佐藤　陸"
ROOTS = []
# CC の作業の置き場（C:\xgear_tools の直下を 1 つずつ）
for e in sorted(os.scandir(r"C:\xgear_tools"), key=lambda x: x.name):
    if e.is_dir(follow_symlinks=False):
        ROOTS.append((e.path, "CC（作業の置き場）"))
ROOTS += [
    (r"C:\UE\XGear5\Saved\Screenshots\XGearAuto\_archive", "CC（UE の撮影の控え）"),
    (r"C:\UE\XGear5\Saved\Screenshots", "CC（UE の撮影・基準の枚を含む）"),
    (r"C:\UE\XGear5\Saved\StagedBuilds", "CC（UE の梱包の出口）"),
    (r"C:\UE\XGear5\Saved\Logs", "CC（UE のログ）"),
    (r"C:\UE\XGear5\Saved\Crashes", "UE（落ちた時の記録）"),
    (r"C:\UE\XGear5\Intermediate", "UE（ビルドの途中の物 = 作り直せる）"),
    (r"C:\UE\XGear5\DerivedDataCache", "UE（計算の控え = 作り直せる・時間が掛かる）"),
    (r"C:\UE\XGear5\Binaries", "UE（建てた物）"),
    (U + r"\AppData\Local\UnrealEngine", "UE（エンジンの計算の控え = 作り直せる・時間が掛かる）"),
    (U + r"\AppData\Local\XGear5", "製品の版の保存の置き場（撮影の枚など）"),
    (U + r"\AppData\Local\Temp", "Windows とアプリの一時の物"),
    (U + r"\Videos", "Ric（動画）"),
    (U + r"\Downloads", "Ric（ダウンロード）"),
]
for e in os.scandir(U + r"\AppData\Local\Packages"):
    if "clipchamp" in e.name.lower():
        ROOTS.append((e.path, "Ric（動画の編集のアプリの置き場）"))


def size_of(root, seen):
    n_all, n_new, files, t0 = 0, 0, 0, time.time()
    stack = [root]
    while stack:
        d = stack.pop()
        try:
            it = os.scandir(d)
        except OSError:
            continue
        with it:
            for e in it:
                try:
                    if e.is_symlink():
                        continue
                    if e.is_dir(follow_symlinks=False):
                        stack.append(e.path)
                        continue
                    st = os.stat(e.path, follow_symlinks=False)   # 🔴 Windows の DirEntry.stat() は st_ino が 0 = 固いリンクを見分けられない（os.stat は番号を読む）
                except OSError:
                    continue
                files += 1
                n_all += st.st_size
                key = (st.st_ino, st.st_dev) if st.st_ino else (e.path, 0)
                if st.st_nlink <= 1:
                    n_new += st.st_size   # リンクが 1 つだけ = ほかと共有しない（番号を覚えない = 速い）
                    continue
                if key not in seen:
                    seen[key] = root
                    n_new += st.st_size
    return n_all, n_new, files, time.time() - t0


out = sys.argv[1]
L = []
# 守りの置き場（消さない）の実体を先に数える = ほかの置き場がそれと固いリンクで共有する分は「空かない」
sys.path.insert(0, r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue")
import pkg_guard  # noqa: E402
seen = {}
for q, why in pkg_guard.PROTECTED:
    a, n, f, dt = size_of(q, seen)
    L.append("守り|%s|%.2f|%.2f|%d|消さない（%s）" % (q, a / 2 ** 30, n / 2 ** 30, f, why))
for r, who in ROOTS:
    if any(os.path.normcase(r) == os.path.normcase(q) for q, _w in pkg_guard.PROTECTED):
        continue
    if not os.path.isdir(r):
        continue
    a, n, f, dt = size_of(r, seen)
    L.append("候補|%s|%.2f|%.2f|%d|%s" % (r, a / 2 ** 30, n / 2 ** 30, f, who))
    print("%-70s 見かけ %7.2f GB ｜ 消して空く量（ほかと共有しない分）%7.2f GB ｜ %d 個 ｜ %s（%.0f 秒）" % (r, a / 2 ** 30, n / 2 ** 30, f, who, dt), flush=True)
io_ = open(out, "w", encoding="utf-8")
io_.write("種類|置き場|見かけの GB|消して空く GB（固いリンクの共有を除く）|ファイルの数|誰の物・決まり\n" + "\n".join(L) + "\n")
io_.close()
print("→", out)
