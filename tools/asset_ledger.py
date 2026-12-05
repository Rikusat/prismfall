#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""asset_ledger.py — **git 追跡外バイナリの台帳**（v26 / 規約 = docs/13 §16）

🔴 なぜ要るか:
   Ric 裁定（2026-08-20）で**バイナリアセットを git 管理から外した**。
   git が守るのはコード・docs・manifest・スクリプトであって、3D AI Studio で
   再取得できる生成物ではない。

   だが「git に無い」＝「壊れても誰も気づかない」ではいけない。
   本プロジェクトの事故 23 / 25 / 27 は**すべて**「資産が実行時に期待どおりでない」型で、
   しかも `02_import_ai_assets.py` は glb が無いと **"SKIP (glb なし)" と言って続行**していた
   （= 全機がプロキシのまま起動する = 不具合27 と同じ絵になる silent pass）。

   → **在るべきもの・大きさ・sha256 を台帳に持ち、欠けたらビルド前に 🔴 で止める。**

台帳 = `data/binary_ledger.json`（パス keyed / 生成物・手編集しない）

使い方:
  py -3 tools/asset_ledger.py --update          台帳を作り直す（全ファイル sha256。数十秒）
  py -3 tools/asset_ledger.py --check           高速検証（存在 + bytes + 先頭/末尾 1MiB）
  py -3 tools/asset_ledger.py --check --deep    全 sha256 で検証
  py -3 tools/asset_ledger.py --check --archive archive 級の欠落も 🔴 にする
  py -3 tools/asset_ledger.py --update --allow-removals  台帳から項目が消えることを許す
  py -3 tools/asset_ledger.py --selftest        陰性対照 8 本（壊して 🔴 が出ることを証明）

検査（docs/13 §12 の 4 条件）:
  ① 陰性対照 : --selftest が「欠落 / 切り詰め / 中身差し替え / 追跡違反 / 台帳未登録 /
               **--update による欠落の握り潰し**」の 6 型を実際に作って 🔴 が出ることを確認する
  ② 偽陽性なし: 正常な作業ツリーでは 0 件（--selftest が事前・事後に正常系も確認する）
  ③ 上限と下限: **欠落（下限）だけでなく「git に巨大バイナリが入った」（上限）も見る**
               — 下限だけの検査は異常を合格に変える（v15.2 の教訓）
  ④ 感度      : 1 バイト変えれば head/tail ハッシュが動く（--selftest で実証）
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import subprocess
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEDGER = os.path.join(REPO, "data", "binary_ledger.json")
MANIFEST = os.path.join(REPO, "data", "asset_manifest.json")

# 🔴 git に入れてよい 1 ファイルの上限（docs/13 §16）。
#    5 MiB は「空いている帯」に置いた値である（CLAUDE.md §7.1 の適用）:
#      残す側の最大 = concept/concept_05_ui_dome_hud.png 2.56 MB
#      外す側の最小 = kling_..._Third_pers_225_0.mp4     9.70 MB
#    2.56 と 9.70 の谷に置いてあるので、**どちらかが少し増減しても判定は変わらない**。
MAX_TRACKED_BYTES = 5 * 1024 * 1024

# 台帳の対象にする根。(相対パス, 級, 復旧の系統)
#   build   = これが無いとビルド/取り込みが成立しない → ready が止める
#   archive = 無くても動くが失うと痛い → 既定は ⚠、--archive で 🔴
LEDGER_ROOTS = [
    ("assets/ai_processed", "build",   "conform"),
    ("assets/field",        "build",   "ai_studio"),
    ("assets/crystals/ai3d", "build",  "ai_studio"),
    ("assets/ai_models",    "archive", "ai_studio"),
    ("assets/reference",    "archive", "irreplaceable"),
    ("assets/fonts",        "build",   "font"),
    ("assets/vfx_src",      "archive", "vfx_order"),   # VFX の発注（Ric が画像 AI / 動画 AI で作る絵の元・docs/78 §5z-13・tools/look/beta/vfx_m1/ORDER_vfx_3.md）   # 🔴 docs/78 §5k-1・§5l: HUD の日本語の書体（無ければ止める = 置き場の書体が黙って既定へ戻らない）
]

# 🔴 走査は **assets/ 全体**を見る。LEDGER_ROOTS は「分類」にだけ使う。
#    根を列挙する方式だと、**新しい種別（音資産・柱の変種・KEEPER/LANCER のモーション）を
#    別フォルダに置いた瞬間に台帳から漏れる**（= 静かに保護対象外になる）。
#    分類の当たらないものは archive/unknown として**必ず台帳に載せ、⚠ で分類の追加を促す**。
SCAN_ROOT = "assets"

# 走査から外すもの（**中間生成物であって資産ではない**）:
#   .blend / .blend1 = プレビュー用一時シーン（docs/13「出荷物ではない」/ 実測 2.6 GB）
LEDGER_SKIP_SUFFIX = (".blend", ".blend1", ".pyc", ".tmp")
LEDGER_SKIP_DIRS = ("__pycache__", ".git")
# 🔴 走査から外す置き場（Ric 2026-12-06・docs/78 §5z-13 判定 4 = 「資産の台帳の音 175 個 = 外す」）:
#    assets/audio = 音。ゲームに取り込む WAV は、音の表（data/audio/cc_sfx_manifest*.json）を xgear_ready の音の突き合わせ
#    （tools/audio/xgear_sfx_cpp.py --check ほか）で別に見ている = 欠けたら止まる。ほかは書き出しの控え・作業の出力・候補・聴く用
#    = 設計（data/audio/）と道具から何度でも同じ物が出る中間物。1 MiB で切ると同じフォルダの一部だけが載り（cache2 = 634 個のうち 73 個）、
#    音のキャッシュが無い機械では起動のたびに ⚠ が 175 行出た（素材の回の締め f7030ccc で入った）。
LEDGER_SKIP_PREFIX = ("assets/audio/",)

# 台帳に載せる下限。これ未満の小物は git 側に残っている（= 台帳の対象外）
LEDGER_MIN_BYTES = 1024 * 1024

HEAD_TAIL = 1024 * 1024   # 先頭/末尾それぞれ 1 MiB

RECOVER = {
    "conform": (
        "raw を 3D AI Studio から再取得 → conform を再実行"
        "（GM_* = tools/conform_gear_axis.py / それ以外 = tools/conform_static_front.py）。"
        "手順 = docs/13 §16.3"
    ),
    "ai_studio": (
        "3D AI Studio で再生成（元画像 = assets/source_images/ は git に在る。"
        "発注文 = docs/17）。手順 = docs/13 §16.3"
    ),
    "vfx_order": (
        "Ric が画像 AI / 動画 AI で作り直す（物ごとの文・大きさ・受け入れの基準 = tools/look/beta/vfx_m1/ORDER_vfx_3.md）。"
        "取り込んだ後の絵は UE の /Game/XGear/VFX2 に在る。CC が描いた代わり（tools/vfx/x2_textures.py）も在る = 欠けても前の絵で動く"
    ),
    "irreplaceable": (
        "🔴 再取得の当てが無い（Kling 生成物 / 実走録画）。Ric ローカル + 外部バックアップが唯一の保全。"
        "抽出フレームは git に在る（assets/reference/target/frames_*）"
    ),
    "motion": (
        "3D AI Studio から再取得（raw とバイト一致）→ 正規名へ改名。手順 = docs/24 §7.2 / docs/13 §16.3"
    ),
    "font": (
        "Google Fonts の Noto Sans JP（static/NotoSansJP-Regular.ttf と static/NotoSansJP-Light.ttf〔名札の字 = docs/78 §5p〕・SIL OFL 1.1）を再取得し、同じ包みの OFL.txt と assets/fonts/ へ。手順 = assets/fonts/README.md"
    ),
    "unknown": (
        "🔴 分類未登録 — `tools/asset_ledger.py` の LEDGER_ROOTS に行を足し、"
        "docs/13 §16.2 の表にも載せること（復旧手順が空のまま運用しない）"
    ),
}


# ---------------------------------------------------------------- 基本ユーティリティ
def rel(path: str) -> str:
    return os.path.relpath(path, REPO).replace("\\", "/")


def abs_(relpath: str) -> str:
    return os.path.join(REPO, relpath.replace("/", os.sep))


def human(n: int) -> str:
    return f"{n / 1048576:.2f} MB"


def _digest(fh, nbytes: int | None) -> str:
    h = hashlib.sha256()
    left = nbytes
    while True:
        want = 1 << 20 if left is None else min(1 << 20, left)
        if want <= 0:
            break
        b = fh.read(want)
        if not b:
            break
        h.update(b)
        if left is not None:
            left -= len(b)
    return h.hexdigest()


def hash_file(path: str, deep: bool) -> dict:
    """bytes / head / tail を必ず出す。deep のときだけ全体 sha256 も出す。

    head+tail にしているのは速度のためだけではない: glb は先頭が JSON チャンク
    （conform が触るのはここ）・後半が BIN チャンク（メッシュ本体）なので、
    **先頭と末尾を見れば conform 差分も切り詰めも捕まる**。
    """
    size = os.path.getsize(path)
    out = {"bytes": size}
    with io.open(path, "rb") as fh:
        out["head_sha256"] = _digest(fh, min(HEAD_TAIL, size))
        if size > HEAD_TAIL:
            fh.seek(max(0, size - HEAD_TAIL))
            out["tail_sha256"] = _digest(fh, HEAD_TAIL)
        else:
            out["tail_sha256"] = out["head_sha256"]
        if deep:
            fh.seek(0)
            out["sha256"] = _digest(fh, None)
    return out


def git_tracked() -> set[str]:
    r = subprocess.run(["git", "ls-files", "-z"], cwd=REPO,
                       capture_output=True)
    if r.returncode != 0:
        raise SystemExit("🔴 git ls-files に失敗した（リポジトリ内で実行すること）")
    return {p.replace("\\", "/") for p in r.stdout.decode("utf-8").split("\0") if p}


def manifest_sources() -> dict[str, str]:
    """asset_manifest.json が指す glb パス → 由来（ai_source_file）の対応。

    台帳の `from` に入れて「どの raw から作られたか」を機械が持つ。
    人間の記憶に依存させない。
    """
    src: dict[str, str] = {}
    try:
        d = json.load(io.open(MANIFEST, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return src

    def rec(o):
        if isinstance(o, dict):
            g = o.get("glb") or o.get("processed_file")
            a = o.get("ai_source_file") or o.get("raw_file")
            if isinstance(g, str) and isinstance(a, str) and a.startswith("assets/"):
                src[g.replace("\\", "/")] = a.replace("\\", "/")
            for v in o.values():
                rec(v)
        elif isinstance(o, list):
            for v in o:
                rec(v)

    rec(d)
    return src


def manifest_paths() -> set[str]:
    """manifest が実在を前提にしている全 glb パス（追跡外検知の突合に使う）。"""
    out: set[str] = set()

    def rec(o):
        if isinstance(o, dict):
            for k in ("glb", "processed_file", "ai_source_file", "raw_file"):
                v = o.get(k)
                if isinstance(v, str) and v.startswith("assets/") and v.endswith(".glb"):
                    out.add(v.replace("\\", "/"))
            for v in o.values():
                rec(v)
        elif isinstance(o, list):
            for v in o:
                rec(v)

    try:
        rec(json.load(io.open(MANIFEST, encoding="utf-8")))
    except Exception:  # noqa: BLE001
        pass
    return out


def classify(relpath: str) -> tuple[str, str]:
    """(級, 復旧系統) を**置き場所から機械的に**決める。手で分類しない。"""
    for root, klass, recover in LEDGER_ROOTS:
        if relpath == root or relpath.startswith(root + "/"):
            if "/guardian_motions/" in relpath:
                return klass, "motion"
            return klass, recover
    # 🔴 分類が当たらない = 新種別。**黙って ai_studio 扱いにしない**（嘘の復旧手順になる）。
    return "archive", "unknown"


def scan_disk(tracked: set[str]) -> list[str]:
    """**assets/ 全体**から「追跡外 かつ 1MiB 超 かつ 中間生成物でない」実ファイルを列挙する。

    根を列挙する方式にしないのは、新しい種別を別フォルダに置いた瞬間に
    台帳から漏れるため（音資産・柱の変種・KEEPER/LANCER のモーションが該当しうる）。
    """
    found = []
    base = abs_(SCAN_ROOT)
    if not os.path.isdir(base):
        return found
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = [d for d in dirnames if d not in LEDGER_SKIP_DIRS]
        for fn in filenames:
            if fn.endswith(LEDGER_SKIP_SUFFIX):
                continue
            p = os.path.join(dirpath, fn)
            rp = rel(p)
            if rp in tracked or rp.startswith(LEDGER_SKIP_PREFIX):
                continue
            try:
                if os.path.getsize(p) < LEDGER_MIN_BYTES:
                    continue
            except OSError:
                continue
            found.append(rp)
    return sorted(found)


# ---------------------------------------------------------------- --update
def cmd_update(args) -> int:
    tracked = git_tracked()
    src_map = manifest_sources()
    files = scan_disk(tracked)
    if not files:
        print("🔴 台帳の対象になるファイルが 1 件も無い。"
              "根の設定（LEDGER_ROOTS）か作業ツリーを疑うこと")
        return 1

    # 🔴 --update は「今ディスクに在るもの」で台帳を作り直す。
    #    つまり**資産を失ったあとに --update を回すと、欠落が台帳から消えて無かったことになる**
    #    （検査が自分で証拠を消す = 最悪の silent pass）。
    #    → **消える項目があるときは既定で止める。** 消すのは意図した時だけ。
    old: dict = {}
    if os.path.exists(LEDGER):
        try:
            old = json.load(io.open(LEDGER, encoding="utf-8")).get("entries", {})
        except Exception:  # noqa: BLE001
            old = {}
    removed = sorted(set(old) - set(files))
    if removed and not getattr(args, "allow_removals", False):
        print(f"🔴 台帳から {len(removed)} 件が消える（ディスクに実体が無い）:")
        for rp in removed[:20]:
            print(f"   - {rp}  ({human(old[rp]['bytes'])} / {old[rp].get('class')})")
        if len(removed) > 20:
            print(f"   … 他 {len(removed) - 20} 件")
        print("   → 資産を**失った**なら復旧すること（docs/13 §16.4）。")
        print("   → 意図的に整理したのなら `--update --allow-removals` を付ける。")
        print("   🔴 このまま --update を回すと**欠落が台帳から消えて検知できなくなる**")
        return 1

    entries = {}
    total = 0
    for i, rp in enumerate(files, 1):
        klass, recover = classify(rp)
        info = hash_file(abs_(rp), deep=True)
        total += info["bytes"]
        e = {
            "bytes": info["bytes"],
            "sha256": info["sha256"],
            "head_sha256": info["head_sha256"],
            "tail_sha256": info["tail_sha256"],
            "class": klass,
            "recover": recover,
        }
        if rp in src_map:
            e["from"] = src_map[rp]
        entries[rp] = e
        if i % 10 == 0 or i == len(files):
            print(f"  ... {i}/{len(files)}  ({human(total)})", flush=True)

    doc = {
        "_meta": {
            "version": "1.0.0",
            "purpose": "git 追跡外バイナリの台帳。**在るべきもの**を機械が知っているための単一真実源。",
            "policy": "docs/13 §16（バイナリは git に入れない）",
            "generated_by": "py -3 tools/asset_ledger.py --update",
            "hand_edit": "🔴 手で編集しない（生成物）。資産を足したら --update を回す",
            "max_tracked_bytes": MAX_TRACKED_BYTES,
            "ledger_min_bytes": LEDGER_MIN_BYTES,
            "head_tail_bytes": HEAD_TAIL,
            "roots": [{"path": r, "class": k, "recover": v} for r, k, v in LEDGER_ROOTS],
            "recover_howto": RECOVER,
            "count": len(entries),
            "total_bytes": total,
        },
        "entries": dict(sorted(entries.items())),
    }
    os.makedirs(os.path.dirname(LEDGER), exist_ok=True)
    with io.open(LEDGER, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1, sort_keys=False)
        fh.write("\n")
    by = {}
    for e in entries.values():
        by[e["class"]] = by.get(e["class"], 0) + e["bytes"]
    print(f"✅ 台帳を更新: {len(entries)} 件 / {human(total)} → {rel(LEDGER)}")
    for k, v in sorted(by.items()):
        print(f"   {k:8s} {human(v)}")
    # 🔴 分類の当たらない新種別は必ず名指しする（復旧手順の空白を放置しない）
    unk = [p for p, e in entries.items() if e["recover"] == "unknown"]
    if unk:
        print(f"   ⚠ 分類未登録 {len(unk)} 件 — LEDGER_ROOTS と docs/13 §16.2 に行を足すこと:")
        for p in unk[:10]:
            print(f"     ? {p}")
    # 差分も必ず数字で出す（黙って書き換えない）
    added = sorted(set(entries) - set(old))
    changed = [p for p in entries if p in old and entries[p]["sha256"] != old[p].get("sha256")]
    if old:
        print(f"   差分: 追加 {len(added)} / 内容変更 {len(changed)} / 削除 {len(removed)}")
        for rp in (added + changed)[:10]:
            print(f"     {'+' if rp in added else '~'} {rp}")
    return 0


# ---------------------------------------------------------------- --check
def cmd_check(args) -> int:
    if not os.path.exists(LEDGER):
        print(f"🔴 台帳が無い: {rel(LEDGER)} — `py -3 tools/asset_ledger.py --update` を先に")
        return 1
    doc = json.load(io.open(LEDGER, encoding="utf-8"))
    entries: dict = doc.get("entries", {})
    tracked = git_tracked()

    bad: list[str] = []     # 🔴 = ビルドさせない
    warn: list[str] = []    # ⚠ = 報告のみ
    ok = 0

    # ---- ① 台帳の各件が在るか・同じか（下限）--------------------------------
    for rp, e in entries.items():
        klass = e.get("class", "build")
        p = abs_(rp)
        hard = (klass == "build") or args.archive
        if not os.path.exists(p):
            msg = (f"欠落: {rp}  ({human(e['bytes'])} / {klass})\n"
                   f"        復旧 = {RECOVER.get(e.get('recover', ''), '不明')}")
            (bad if hard else warn).append(msg)
            continue
        try:
            got = hash_file(p, deep=args.deep)
        except OSError as ex:
            (bad if hard else warn).append(f"読めない: {rp}  ({ex})")
            continue
        why = []
        if got["bytes"] != e["bytes"]:
            why.append(f"bytes {e['bytes']} → {got['bytes']}")
        if got["head_sha256"] != e.get("head_sha256"):
            why.append("先頭 1MiB 不一致")
        if got["tail_sha256"] != e.get("tail_sha256"):
            why.append("末尾 1MiB 不一致")
        if args.deep and got.get("sha256") != e.get("sha256"):
            why.append("sha256 不一致")
        if why:
            (bad if hard else warn).append(f"内容が違う: {rp}  ({' / '.join(why)})")
        else:
            ok += 1

    # ---- ② git に巨大バイナリが入っていないか（上限。**ここが再発防止の本体**）----
    # v51 拡張: **ステージ済み（インデックス）も検査** — v50.1/v51 の事故は「check → add」の
    # 順序穴で 2 度起きた。第一防壁は tools/git_hooks/pre-commit（コミット瞬間のインデックス検査）。
    staged = set()
    rs = subprocess.run(["git", "diff", "--cached", "--name-only", "-z"], cwd=REPO,
                        capture_output=True)
    if rs.returncode == 0:
        staged = {q.replace(chr(92), "/") for q in rs.stdout.decode("utf-8").split(chr(0)) if q}
    viol = []
    for rp in sorted(tracked | staged):
        p = abs_(rp)
        try:
            sz = os.path.getsize(p)
        except OSError:
            continue           # 未チェックアウト（sparse 等）は対象外
        if sz > MAX_TRACKED_BYTES:
            viol.append((sz, rp))
    for sz, rp in sorted(viol, reverse=True):
        bad.append(f"規約違反（docs/13 §16）: git 追跡下に {human(sz)} のファイル — {rp}\n"
                   f"        上限 {human(MAX_TRACKED_BYTES)}。`git rm --cached` して .gitignore へ")

    # ---- ③ 台帳に載っていない大物がディスクに在る（新資産の登録漏れ）------------
    unknown = [rp for rp in scan_disk(tracked) if rp not in entries]
    for rp in unknown:
        warn.append(f"台帳未登録: {rp} ({human(os.path.getsize(abs_(rp)))}) "
                    f"— 新しい資産なら `--update` を回す")

    # ---- ④ manifest が指す glb が「追跡下にも台帳にも無い」（両方から落ちた）------
    for mp in sorted(manifest_paths()):
        if mp in tracked or mp in entries:
            continue
        if os.path.exists(abs_(mp)):
            warn.append(f"manifest が指すが台帳にも git にも無い: {mp}（--update を回す）")
        else:
            bad.append(f"manifest が指す glb が**どこにも無い**: {mp}\n"
                       f"        manifest の記述か資産のどちらかが嘘 — 止まって確認すること")

    # ---- 報告 --------------------------------------------------------------
    mode = "deep(全 sha256)" if args.deep else "fast(bytes + 先頭/末尾 1MiB)"
    print(f"[台帳] {len(entries)} 件を検証（{mode}） / 追跡ファイル {len(tracked)} 件の上限も検査")
    for m in warn:
        print(f"  ⚠ {m}")
    for m in bad:
        print(f"  🔴 {m}")
    if bad:
        print(f"[台帳] 🔴 {len(bad)} 件 NG / ⚠ {len(warn)} 件 / OK {ok} 件")
        print("       → 復旧手順 = docs/13 §16.3。ビルドしても**中身の無い版**が出来るだけ")
        return 1
    # 🔴 成功も必ず数字で出す。黙って通る検査は「回っていない検査」と区別が付かない
    print(f"[台帳] ✅ OK {ok} 件 / ⚠ {len(warn)} 件 / 規約違反 0 件")
    return 0


# ---------------------------------------------------------------- --selftest
def cmd_selftest(args) -> int:
    """陰性対照。**実際に壊して 🔴 が出ることを証明する**（docs/13 §12.1 ①）。

    作業ツリーは触らない — 台帳とダミーを scratch にコピーして検査ロジックを回す。
    """
    import shutil
    import tempfile

    global REPO, LEDGER
    real_repo, real_ledger = REPO, LEDGER
    fails = []

    def run_check(deep=False, archive=False) -> tuple[int, str]:
        buf = io.StringIO()
        old = sys.stdout
        sys.stdout = buf
        try:
            rc = cmd_check(argparse.Namespace(deep=deep, archive=archive))
        finally:
            sys.stdout = old
        return rc, buf.getvalue()

    tmp = tempfile.mkdtemp(prefix="ledger_selftest_")
    try:
        # 最小の偽リポジトリ: git 管理下に置かず、git_tracked をスタブする
        REPO = tmp
        LEDGER = os.path.join(tmp, "data", "binary_ledger.json")
        os.makedirs(os.path.join(tmp, "assets", "ai_processed"), exist_ok=True)
        os.makedirs(os.path.join(tmp, "data"), exist_ok=True)
        keep = os.path.join(tmp, "assets", "ai_processed", "SELFTEST_ai.glb")
        with io.open(keep, "wb") as fh:
            fh.write(b"glTF" + os.urandom(3 * 1024 * 1024))

        tracked_stub: set[str] = set()
        globals()["git_tracked"] = lambda: set(tracked_stub)   # noqa: E731
        globals()["manifest_paths"] = lambda: set()            # noqa: E731
        globals()["manifest_sources"] = lambda: {}             # noqa: E731

        cmd_update(argparse.Namespace())

        # ---- 正常系（偽陽性なし。docs/13 §12.1 ②）------------------------
        rc, out = run_check()
        if rc != 0:
            fails.append(f"正常系で NG が出た（偽陽性）:\n{out}")
        print("  ① 正常系 …… " + ("✅ 0 件" if rc == 0 else "🔴 偽陽性"))

        # ---- 陰性対照 1: 欠落 ---------------------------------------------
        shutil.move(keep, keep + ".bak")
        rc, out = run_check()
        hit = rc != 0 and "欠落" in out
        fails.append("陰性対照1(欠落) が発火しない") if not hit else None
        print("  ② 欠落 …………… " + ("✅ 🔴 が出た" if hit else "🔴 出ない"))
        shutil.move(keep + ".bak", keep)

        # ---- 陰性対照 2: 切り詰め（bytes が変わる）-------------------------
        orig = io.open(keep, "rb").read()
        with io.open(keep, "wb") as fh:
            fh.write(orig[:-4096])
        rc, out = run_check()
        hit = rc != 0 and "bytes" in out
        fails.append("陰性対照2(切り詰め) が発火しない") if not hit else None
        print("  ③ 切り詰め ……… " + ("✅ 🔴 が出た" if hit else "🔴 出ない"))

        # ---- 陰性対照 3: 同じ大きさで中身だけ差し替え（= 感度。§12.1 ④）----
        tampered = bytearray(orig)
        tampered[64] ^= 0xFF          # 先頭側を 1 バイトだけ反転
        with io.open(keep, "wb") as fh:
            fh.write(bytes(tampered))
        rc, out = run_check()
        hit = rc != 0 and "先頭" in out
        fails.append("陰性対照3(1バイト改変) が発火しない") if not hit else None
        print("  ④ 1 バイト改変 … " + ("✅ 🔴 が出た" if hit else "🔴 出ない"))
        with io.open(keep, "wb") as fh:
            fh.write(orig)

        # ---- 陰性対照 4: git に巨大バイナリが入った（上限。§12.1 ③）--------
        big = os.path.join(tmp, "assets", "BIG_TRACKED.bin")
        with io.open(big, "wb") as fh:
            fh.write(os.urandom(MAX_TRACKED_BYTES + 1024))
        tracked_stub.add("assets/BIG_TRACKED.bin")
        rc, out = run_check()
        hit = rc != 0 and "規約違反" in out
        fails.append("陰性対照4(追跡下の巨大バイナリ) が発火しない") if not hit else None
        print("  ⑤ 追跡下の巨大 … " + ("✅ 🔴 が出た" if hit else "🔴 出ない"))
        tracked_stub.discard("assets/BIG_TRACKED.bin")
        os.remove(big)

        # ---- 陰性対照 5: 台帳未登録の大物が現れた ---------------------------
        newf = os.path.join(tmp, "assets", "ai_processed", "NEW_ai.glb")
        with io.open(newf, "wb") as fh:
            fh.write(os.urandom(2 * 1024 * 1024))
        rc, out = run_check()
        hit = "台帳未登録" in out
        fails.append("陰性対照5(台帳未登録) が発火しない") if not hit else None
        print("  ⑥ 台帳未登録 …… " + ("✅ ⚠ が出た" if hit else "🔴 出ない"))
        os.remove(newf)

        # ---- 事後の正常系（壊し戻しが効いているか = 検査自体の健全性）------
        rc, out = run_check(deep=True)
        if rc != 0:
            fails.append(f"復元後の deep 検査で NG:\n{out}")
        print("  ⑦ 復元後 deep … " + ("✅ 0 件" if rc == 0 else "🔴 残留 NG"))

        # ---- 陰性対照 6: **検査が自分で証拠を消さないこと** ------------------
        #    資産を失ったあとに --update を回すと、欠落が台帳から消えて無かったことになる。
        #    ここが黙って通ると、台帳という仕組み自体が silent pass になる。
        shutil.move(keep, keep + ".bak")
        buf = io.StringIO()
        _old = sys.stdout
        sys.stdout = buf
        try:
            rc = cmd_update(argparse.Namespace(allow_removals=False))
        finally:
            sys.stdout = _old
        out = buf.getvalue()
        hit = rc != 0 and "台帳から" in out
        fails.append("陰性対照6(--update が欠落を握り潰す) が発火しない") if not hit else None
        print("  ⑧ update の握り潰し … " + ("✅ 🔴 で拒否" if hit else "🔴 素通り"))
        shutil.move(keep + ".bak", keep)

        # ---- ⑨ 走査から外した置き場（assets/audio）は拾わない（docs/78 §5z-13）/ ⑩ 外していない置き場は拾う（外し過ぎの陰性対照）----
        snd = os.path.join(tmp, "assets", "audio", "cc", "cache2", "SELFTEST.wav")
        os.makedirs(os.path.dirname(snd), exist_ok=True)
        with io.open(snd, "wb") as fh:
            fh.write(os.urandom(2 * 1024 * 1024))
        rc, out = run_check()
        hit = rc == 0 and "SELFTEST.wav" not in out
        fails.append("⑨ assets/audio を拾った（走査から外せていない）") if not hit else None
        print("  ⑨ 音の置き場 …… " + ("✅ 拾わない" if hit else "🔴 拾った"))
        os.remove(snd)
        vsrc = os.path.join(tmp, "assets", "vfx_src", "SELFTEST.png")
        os.makedirs(os.path.dirname(vsrc), exist_ok=True)
        with io.open(vsrc, "wb") as fh:
            fh.write(os.urandom(2 * 1024 * 1024))
        rc, out = run_check()
        hit = "台帳未登録" in out and "SELFTEST.png" in out
        fails.append("⑩ assets/vfx_src を拾わない（外し過ぎ）") if not hit else None
        print("  ⑩ ほかの置き場 … " + ("✅ ⚠ が出た（拾う）" if hit else "🔴 出ない"))
        os.remove(vsrc)
    finally:
        REPO, LEDGER = real_repo, real_ledger
        shutil.rmtree(tmp, ignore_errors=True)

    if fails:
        print("\n🔴 陰性対照 NG:")
        for f in fails:
            print("   - " + f)
        return 1
    print("\n✅ 陰性対照 10/10 — 台帳の検査は「壊れたら鳴る」ことが証明された（⑨⑩ = 走査から外した置き場の確かめ）")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="git 追跡外バイナリの台帳（docs/13 §16）")
    ap.add_argument("--update", action="store_true", help="台帳を作り直す")
    ap.add_argument("--check", action="store_true", help="台帳と実体を突合する")
    ap.add_argument("--deep", action="store_true", help="全 sha256 で検証（遅い）")
    ap.add_argument("--archive", action="store_true", help="archive 級の欠落も 🔴 にする")
    ap.add_argument("--allow-removals", action="store_true",
                    help="--update で項目が消えることを許す（資産を意図的に整理した時だけ）")
    ap.add_argument("--selftest", action="store_true", help="陰性対照を回す")
    a = ap.parse_args()
    if a.selftest:
        return cmd_selftest(a)
    if a.update:
        return cmd_update(a)
    if a.check:
        return cmd_check(a)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
