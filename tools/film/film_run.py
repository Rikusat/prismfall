# -*- coding: utf-8 -*-
"""紹介映像（序章）の UE 撮影（docs/95・F2 = C:/Users/佐藤　陸/Downloads/XGEAR_film_F2/F2_UE_Shot_Request.md・Ric 2026-11-27）: 1 カットを撮る。1 本 = 1 ジョブ。
   🔴 撮影用。試合の設定・content・既定の見えは変えない（口 xgear.CCFilm は既定で空 = 何もしない・ここで流す命令はこの起動の間だけ）。

   台本 = tools/film/shots/<カット>.txt（行 = 「キー | 値」。include | <ファイル> で共通の行を読む）:
     name / frames / fps / warm（慣らしのフレーム）/ ease（ゆっくり入って出る割合 0〜1）/ blur | 量 | 最大 / sensor（mm）/ sun | 方位 | 仰角（撮影の間だけ太陽の向き）
     exec | <命令>（その起動の間だけ）/ hide | 類:類（隠す類 = タグ CCK_CLS_<類>）/ hidetag | タグ:タグ / mat | 類:類 | 材（撮影の間だけその類へ掛ける材。例 = 光の線の類を「高い所だけ残す材」へ = 床の光の線を消してコアの上の光の輪を残す）
     key | 秒 | x,y,z（カメラ・盤面の m）| x,y,z（見る点）| 画角° | ピントの距離 m（0 = 被写界深度なし）| F
     pre | <命令>（起動の引数の -ExecCmds に足す = 起動の頭で流す物）/ still | 1（静止画 = 動画にしない・最後の 1 枚を <name>.png に書く）
     at | フレーム | <命令>（撮っている途中のそのコマで流す = 例: 前の余白 1 秒の後に可動橋を倒し始める）
     prop | 機体の鍵 | x,y,z | 機首の方位,ピッチ,ロール | 最長辺 m | 発光の倍率（置くだけの置き物 = 機体の形だけ・当たり無し・動かさない。最長辺 0 = 試合の実寸・発光は省く = 資産のまま / 0 = 光の消えた姿）
     hold | 1（キーの間を補間しない = その秒までの最後のキーに止まる）+ shots | a:47,b:95（そのコマを <name>_a.png・<name>_b.png に書く = 1 本のランで向きを何通りか）
   流れ: 台本を C:/xgear_tools/film/<name>.txt へ写す（out を足す）→ ready --lookdev を XGEAR_FILM=1 で起こす（1920 × 1080・-UseFixedTimeStep -FPS=24）→ 枚の数と実寸と固定の刻みの行を確かめる
        → ffmpeg で mp4（H.264・crf 14）+ 頭・中・尻の 3 コマ → Saved/FilmShots と Downloads/XGEAR_film_F2/out へ（--no-out で写さない）。
   py -3 -X utf8 tools/film/film_run.py tools/film/shots/1-2_v01.txt [--no-encode] [--no-out] [--sec 400] [--set key=value ...]"""
import argparse
import glob
import io
import os
import re
import shutil
import struct
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
STAGE = "C:/xgear_tools/film"
SHOTS = "C:/UE/XGear5/Saved/FilmShots"
OUT2 = r"C:\Users\佐藤　陸\Downloads\XGEAR_film_F2\out"
FFMPEG = "C:/xgear_tools/ffmpeg.exe"
UE_LOG = "C:/UE/XGear5/Saved/Logs/XGear5.log"
MAP = "/Game/XGear/Maps/XGear_CCK_HaloB"


def read_shot(path, seen=None):
    seen = seen or set()
    rows = []
    for ln in io.open(path, encoding="utf-8").read().splitlines():
        s = ln.strip()
        if not s or s.startswith("#"):
            continue
        f = [x.strip() for x in s.split("|")]
        if f[0] == "include":
            p = os.path.join(os.path.dirname(path), f[1])
            assert p not in seen, "include が輪になっている: %s" % p
            rows += read_shot(p, seen | {p})
        else:
            rows.append(f)
    return rows


def png_size(p):
    with open(p, "rb") as fh:
        h = fh.read(24)
    return struct.unpack(">II", h[16:24])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("shot")
    ap.add_argument("--no-encode", action="store_true")
    ap.add_argument("--no-out", action="store_true")
    ap.add_argument("--sec", type=int, default=0)
    ap.add_argument("--set", nargs="*", default=[])
    a = ap.parse_args()
    rows = read_shot(os.path.abspath(a.shot))
    for kv in a.set:      # 上書き（下見の値振り）: key=value は同じキーの行を置き換える・exec+=命令 は足す
        if "+=" in kv:
            k, v = kv.split("+=", 1)
            rows.append([k] + [x.strip() for x in v.split("|")])
        else:
            k, v = kv.split("=", 1)
            rows = [r for r in rows if r[0] != k] + [[k] + [x.strip() for x in v.split("|")]]
    get = lambda k, d=None: next((r[1] for r in rows if r[0] == k), d)
    name = get("name")
    frames, fps, warm = int(get("frames")), float(get("fps", "24")), int(get("warm", "48"))
    still = get("still", "0") == "1"
    out_dir = "%s/%s" % (SHOTS, name)
    fr_dir = out_dir + "/frames"
    if os.path.isdir(fr_dir):
        shutil.rmtree(fr_dir)
    os.makedirs(fr_dir, exist_ok=True)
    os.makedirs(STAGE, exist_ok=True)
    staged = "%s/%s.txt" % (STAGE, name)
    pre = [r[1] for r in rows if r[0] == "pre"]
    body = [r for r in rows if r[0] not in ("pre", "out", "still", "shots")] + [["out", fr_dir], ["quit", "1"]]
    io.open(staged, "w", encoding="utf-8", newline="\n").write("\n".join(" | ".join(r) for r in body) + "\n")
    # 起動の頭で流す命令: 試合の導線と HUD を出さない + 台本の pre + 撮影の口
    ex = ["xgear.CCHud 0", "DisableAllScreenMessages", "xgear.CCRidgeHide 1", "xgear.CCMesaFar 1"] + pre + ["xgear.CCFilm %s" % staged]
    sec = a.sec or int(60 + (frames + warm) * 1.2)
    env = dict(os.environ, XGEAR_FILM="1", XGEAR_FILM_RES=get("res", "1920x1080"), XGEAR_FILM_ARGS="-UseFixedTimeStep -FPS=%d" % round(fps), MSYS_NO_PATHCONV="1", XGEAR_RUN_BY="cc")
    cmd = ["py", "-3", os.path.join(REPO, "tools", "xgear_ready.py"), "--field", "cc", "--map", MAP, "--skip-content", "--skip-build", "--skip-pull", "--lookdev", "--kill",
           "--lookdev-sec", str(sec), "--shots", "0", "--force-attack", "0", "--exec-extra", ", ".join(ex)]
    t0 = time.time()
    log_ready = "%s/%s_ready.txt" % (STAGE, name)
    with open(log_ready, "w", encoding="utf-8") as fh:
        rc = subprocess.run(cmd, cwd=REPO, env=env, stdout=fh, stderr=subprocess.STDOUT).returncode
    dur = time.time() - t0
    shutil.copy2(UE_LOG, "%s/%s_ue.log" % (STAGE, name))
    log = io.open(UE_LOG, encoding="utf-8", errors="replace").read()
    film = [ln.split("LogTemp: ", 1)[-1] for ln in log.splitlines() if "[CC-FILM]" in ln]
    for ln in film[:2] + film[-1:]:
        print("  " + ln[:300])
    pngs = sorted(glob.glob(fr_dir + "/%s_*.png" % name))
    sizes = sorted({png_size(p) for p in pngs})
    w, h = (int(x) for x in get("res", "1920x1080").split("x"))
    ok = len(pngs) == frames and sizes == [(w, h)] and any("固定の刻み ✅" in ln for ln in film) and any("終了" in ln for ln in film) and "=== Critical error:" not in log
    print("[FILM] %s: ready rc %d・%.0f 秒 ｜ 枚 %d / %d・実寸 %s・固定の刻み %s・終了の行 %s → %s" % (
        name, rc, dur, len(pngs), frames, sizes, "✅" if any("固定の刻み ✅" in ln for ln in film) else "🔴", "✅" if any("終了" in ln for ln in film) else "🔴", "✅" if ok else "🔴"))
    if not ok:
        return 1
    if a.no_encode:
        return 0
    picks_s = get("shots")
    if picks_s:
        from PIL import Image
        outs = []
        for it in picks_s.split(","):
            suf, idx = it.strip().split(":")
            dst = "%s/%s_%s.png" % (SHOTS, name, suf)
            Image.open(pngs[int(idx)]).convert("RGB").save(dst)
            outs.append(dst)
        print("[FILM] %s: 静止画 %d 枚 → %s" % (name, len(outs), ", ".join(os.path.basename(p) for p in outs)))
        if not a.no_out:
            os.makedirs(OUT2, exist_ok=True)
            for p in outs:
                shutil.copy2(p, os.path.join(OUT2, os.path.basename(p)))
            print("[FILM] 写した → %s（%d 個）" % (OUT2, len(outs)))
        return 0
    if still:
        # 静止画（撮影 第 2 段・監督 2026-11-27 = UE は形と位置の下絵）: 最後の 1 枚（慣らしの後 = 影と露出が落ち着いた枚）を RGB の PNG で
        from PIL import Image
        dst = "%s/%s.png" % (SHOTS, name)
        Image.open(pngs[-1]).convert("RGB").save(dst)
        print("[FILM] %s: 静止画 → %s（%d 枚目）" % (name, dst, len(pngs) - 1))
        if not a.no_out:
            os.makedirs(OUT2, exist_ok=True)
            shutil.copy2(dst, os.path.join(OUT2, os.path.basename(dst)))
            print("[FILM] 写した → %s" % OUT2)
        return 0
    mp4 = "%s/%s.mp4" % (SHOTS, name)
    r = subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-framerate", str(round(fps)), "-i", fr_dir + "/%s_%%04d.png" % name,
                        "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-pix_fmt", "yuv420p", "-movflags", "+faststart", mp4])
    pad = int(round(fps))      # 前後 1 秒の余白
    picks = {"head": min(pad, frames - 1), "mid": frames // 2, "tail": max(0, frames - 1 - pad)}
    outs = [mp4]
    for k, i in picks.items():
        dst = "%s/%s_%s.png" % (SHOTS, name, k)
        from PIL import Image      # UE の枚は RGBA（不透明度は全部 255）= 渡す静止画は RGB にする
        Image.open(pngs[i]).convert("RGB").save(dst)
        outs.append(dst)
    print("[FILM] %s: mp4 rc %d・%.1f MB・%d フレーム（%.2f 秒）｜ 頭 = %d・中 = %d・尻 = %d 枚目（前後 1 秒の余白の内側）" % (
        name, r.returncode, os.path.getsize(mp4) / 1e6 if os.path.exists(mp4) else 0, frames, frames / fps, picks["head"], picks["mid"], picks["tail"]))
    if not a.no_out:
        os.makedirs(OUT2, exist_ok=True)
        for p in outs:
            shutil.copy2(p, os.path.join(OUT2, os.path.basename(p)))
        print("[FILM] 写した → %s（%d 個）" % (OUT2, len(outs)))
    return 0 if r.returncode == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
