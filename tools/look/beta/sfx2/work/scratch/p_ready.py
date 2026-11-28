# -*- coding: utf-8 -*-
# 音の第 2 段: content の列（28）・省略の宣言（入力と成果物）・ready の音の確かめ
import io


def patch(p, pairs):
    raw = io.open(p, encoding="utf-8", newline="").read()
    crlf = "\r\n" in raw
    t = raw.replace("\r\n", "\n")
    for a, b in pairs:
        assert t.count(a) == 1, (p, a[:90], t.count(a))
        t = t.replace(a, b)
    if crlf:
        t = t.replace("\n", "\r\n")
    io.open(p, "w", encoding="utf-8", newline="").write(t)
    print("ok", p, "CRLF" if crlf else "LF")


patch("tools/xgear_cache.py", [
    ('''    "27_import_cc_sfx.py": ["assets/audio/cc/new/*.wav", "data/audio/cc_sfx_manifest.json", "tools/ue/27_import_cc_sfx.py"],   # β 音の作り直し: 効果音の WAV
''', '''    "27_import_cc_sfx.py": ["assets/audio/cc/new/*.wav", "data/audio/cc_sfx_manifest.json", "tools/ue/27_import_cc_sfx.py"],   # β 音の作り直し: 効果音の WAV
    # 🔴 音の第 2 段（docs/78 §5z-4）: 芯の音 37 個の WAV（版つき）+ 突合の表 + 設計（版の数の出どころ）+ スクリプト自身
    "28_import_cc_sfx2.py": ["assets/audio/cc/new2/*.wav", "data/audio/cc_sfx_manifest2.json", "data/audio/cc_sfx_specs2.json", "tools/ue/28_import_cc_sfx2.py"],
'''),
    ('''    "27_import_cc_sfx.py": ["Audio/CC/*.uasset"],   # β 音の作り直し: /Game/XGear/Audio/CC の SoundWave
''', '''    "27_import_cc_sfx.py": ["Audio/CC/*.uasset"],   # β 音の作り直し: /Game/XGear/Audio/CC の SoundWave
    "28_import_cc_sfx2.py": ["Audio/CC2/*.uasset"],  # 音の第 2 段: /Game/XGear/Audio/CC2 の SoundWave（第 1 段の置き場とは別）
'''),
])

patch("tools/xgear_ready.py", [
    ('''              "27_import_cc_sfx.py"]           # 🔴 β 音の作り直し（Ric 2026-11-28）: 新しい効果音の WAV → /Game/XGear/Audio/CC（入力 = tools/audio/xgear_sfx_render.py の生成物）
''', '''              "27_import_cc_sfx.py",           # 🔴 β 音の作り直し（Ric 2026-11-28）: 新しい効果音の WAV → /Game/XGear/Audio/CC（入力 = tools/audio/xgear_sfx_render.py の生成物）
              "28_import_cc_sfx2.py"]          # 🔴 音の第 2 段（docs/78 §5z-4）: 芯の音 37 個（版つき）の WAV → /Game/XGear/Audio/CC2（入力 = tools/audio/xgear_sfx_render2.py の生成物・第 1 段は上書きしない）
'''),
    ('''            step(3, "効果音の WAV の突合（xgear_sfx_render.py --check）", False)
    mark("sfx_check", time.time() - _t_sx)
''', '''            step(3, "効果音の WAV の突合（xgear_sfx_render.py --check）", False)
        # 🔴 音の第 2 段（docs/78 §5z-4）: 芯の音 37 個（版つき）の WAV が設計・表と合うか。無いまま content を回すと 28 が止まる
        #    + 新しい環境で黙って第 1 段の音になる（口 2 は無い音を第 1 段で鳴らす）→ ここで止める。
        _sw2 = run([sys.executable, "-X", "utf8", os.path.join(REPO, "tools", "audio", "xgear_sfx_render2.py"), "--check"], timeout=300, cwd=REPO)
        for _l in ((_sw2.stdout or "").splitlines() + (_sw2.stderr or "").splitlines()[-6:]):
            print("  " + _l, flush=True)
        if _sw2.returncode != 0:
            print("  → 音の第 2 段の WAV（assets/audio/cc/new2・git に入っていない）が設計・表（data/audio/cc_sfx_manifest2.json）と合わない。"
                  "書き出す = py -3 -X utf8 tools/audio/xgear_sfx_render2.py（設計 = data/audio/specs2_parts → xgear_sfx_merge2.py）", flush=True)
            step(3, "音の第 2 段の WAV の突合（xgear_sfx_render2.py --check）", False)
    mark("sfx_check", time.time() - _t_sx)
'''),
])
