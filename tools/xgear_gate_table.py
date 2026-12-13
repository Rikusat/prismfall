# -*- coding: utf-8 -*-
"""xgear_gate_table.py — 🔴 v140 §2: ゲート表を**ログから生成する**（手で書かない）。

  由来 = docs/56 §5.15。v139 で CC が `[GEARAXIS] ✅ ALL PASS（9/9）` を
  **測る前に**報告へ書いた（そのランでは GEARAXIS が 1 行も出ていなかった）。
  結果は偶然合っていたが、書いた時点で根拠が無かった。
  → 表を**人間が書く余地をなくす**。この道具の出力をそのまま貼る。

  🔴 出力は 3 値:
     ✅ 合格 / ❌ 不合格 / 🔴 未測定（該当行が 0 行 = そもそも測っていない）

  🔴 「未測定」を独立の値にしたことが本体である。
     従来の表は ✅ か ❌ の 2 値だったので、**測っていないものが ✅ に化けた**
     （docs/56 類型D「対象 0 件の合格」の、測定そのものが無い版）。

  🔴 不在で合格するゲート（例: [SCALEFAIL] が 0 件）は、**証人（witness）**を要求する。
     「無い」は「測っていない」と**原理的に区別できない**ため、
     その検査が走ったことを示す別の行が無ければ 🔴 未測定 とする。

使い方:
    py -3 tools/xgear_gate_table.py                      # 既定のログ
    py -3 tools/xgear_gate_table.py --log A.log --also tool_out.txt
    py -3 tools/xgear_gate_table.py --drop gearaxis      # 陰性対照（行を 1 つ消す）
"""
import argparse
import io
import json
import os
import re
import os as _os
import sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.abspath(os.path.dirname(__file__)))
DEF_LOG = r'C:\UE\XGear5\Saved\Logs\XGear5.log'
FLOORS = os.path.join(ROOT, 'data', 'gate_floors.json')


# ══════════════════════════════════════════════════════════════════════════
# ゲート登録簿 — 🔴 ここだけが人間の書く場所。**結果は書かない。探し方だけ書く。**
# ══════════════════════════════════════════════════════════════════════════
#   find    : その行を見つける正規表現（1 行も当たらなければ 🔴 未測定）
#   verdict : 当たった行から ✅/❌ を決める関数（None = 当たれば ✅）
#   witness : 不在で合格する型のゲートが「検査が走った」ことを示す行
#   floor   : data/gate_floors.json のキー（床と検出力を併記するため）
def _num(m, i=1):
    try:
        return float(m.group(i))
    except Exception:
        return None


def v_allpass(lines):
    ok = any('ALL PASS' in l for l in lines)
    ng = any(('FAIL' in l and 'ALL PASS' not in l) for l in lines)
    if ng:
        return False, 'FAIL を含む'
    return ok, 'ALL PASS' if ok else '合否行が読めない'


def v_zero(pat):
    def f(lines):
        vals = []
        for l in lines:
            m = re.search(pat, l)
            if m:
                vals.append(_num(m))
        vals = [v for v in vals if v is not None]
        if not vals:
            return None, '数値が読めない'
        mx = max(vals)
        return (mx == 0), '最大 %g（0 が条件 / 標本 %d）' % (mx, len(vals))
    return f


def v_fps_min(th, min_frames=30):
    """🔴 v146: **標本の少ない窓を判定に使わない**。

    v146 で `[PERFW-KING] t=300s 王の刻 **1 frame** / 平均 56 fps` を拾い、
    ゲートが ❌ を出した。1 フレームの窓は**性能の測定ではない**
    （王の刻が始まる瞬間 = 降臨・掃討・蓋が同じフレームに乗るだけ）。
    実際の窓（310/320/330s）は 101/96/90 fps で問題なかった。
    → **frame 数が読めて min_frames 未満の窓は、判定から外して参考値として出す**。
    """
    def f(lines):
        vals = []
        thin = 0
        for l in lines:
            mf = re.search(r'(\d+)\s*frame', l)
            if mf and int(mf.group(1)) < min_frames:
                thin += 1
                continue   # 🔴 標本が薄い窓は judge しない（分母が無い）
            for m in re.finditer(r'(\d+(?:\.\d+)?)\s*fps', l):
                vals.append(float(m.group(1)))
        if not vals:
            return None, 'fps が読めない'
        lo = min(vals)
        s = '最小 %.1f fps（≥%g が条件 / 標本 %d' % (lo, th, len(vals))
        s += ' / 🔴 標本 %d 未満の薄い窓 %d 件を除外）' % (min_frames, thin) if thin else '）'
        return (lo >= th), s
    return f


def v_prac_bar(lines):
    """確認部屋の帯: registry 件数と描いた枠が一致すること（増加耐性）。"""
    best = None
    for l in lines:
        m = re.search(r'registry\s*\**(\d+)\**.*?描いた枠\s*\**(\d+)\**', l)
        if m:
            best = (int(m.group(1)), int(m.group(2)), l)
    if not best:
        return None, '件数の対が読めない'
    r, d, l = best
    col = re.search(r'(\d+)\s*列\s*x\s*(\d+)\s*行', l)
    shape = ('・%s列x%s行' % col.groups()) if col else ''
    # 🔴 v168: この検査の目的は「**全品目に手が届くこと**」であって
    #   「1 ページに全部載ること」ではない（docs/65 §1.2 =「スクロール/ページを最初から持つ」）。
    #   v167 まで registry == 描いた枠 を要求していたが、それは **N が 1 ページに
    #   収まっていた間だけ正しかった**。14 件に増えた途端、**正しい実装（2 ページ）**を
    #   不合格と呼ぶようになった（docs/56 §5.40 と同型 = 仕様が変わったゲート）。
    #   → 判定を「1 ページ分は描けている」かつ「ページ数が全件を覆う」へ改める。
    #   🔴 これは緩和ではない。**届くか**という本来の問いに戻しただけで、
    #      届かない（ページが足りない / 1 ページ分すら描けていない）なら落ちる。
    pg = re.search(r'(\d+)\s*ページ', l)
    pages = int(pg.group(1)) if pg else 1
    per = (int(col.group(1)) * int(col.group(2))) if col else d
    ok = (d == min(r, per)) and (pages * per >= r)
    return ok, ('registry %d / 描いた枠 %d%s・%dページ（1ページ %d 件 = 全件に届く）'
                % (r, d, shape, pages, per))


def v_prac_fire(lines):
    """確認部屋のボタン: 押した品目が**観測量で**出ていること。

    🔴 即時行は**暫定**であって合否ではない（遅れて出る品目がある）。
       暫定を合否として読むと、再判定で出たものまで不合格に数える
       （v140 で実際にそうなった）。→ 品目ごとに**最後の判定**だけを採る。
    """
    verdict = {}   # 品目 -> True/False（後の行が前の行を上書きする）
    for l in lines:
        m = re.search(r'\[PRACTICE\]\s*(発動|🔴 \*\*何も出なかった\*\*)\s*\*\*(.+?)\*\*', l)
        if m:
            verdict[m.group(2)] = (m.group(1) == '発動')
            continue
        # 遅延の確定行（暫定を上書きする）
        m = re.search(r'\[PRACTICE\]\s*🔴\s*(.+?)\s*は押しても出ていません', l)
        if m:
            verdict[m.group(1)] = False
            continue
        m = re.search(r'\[PRACTICE\]\s*(.+?)\s*は即時には変化なし', l)
        if m:
            verdict.pop(m.group(1), None)   # 暫定を取り下げる（確定行を待つ）
    fired = [k for k, v in verdict.items() if v]
    dead = [k for k, v in verdict.items() if not v]
    if not fired and not dead:
        return None, '発火行が無い'
    # TEST_SLOT は「出ないのが正しい」ので不合格に数えない（docs/56 §3-E）
    real_dead = [d for d in dead if 'TEST_SLOT' not in d]
    ok = (len(real_dead) == 0)
    s = '発動 %d 件' % len(fired)
    if dead:
        s += ' / 出なかった %d 件（うち TEST_SLOT %d = 仕様）' % (
            len(dead), len(dead) - len(real_dead))
    if real_dead:
        s += ' 🔴 ' + '・'.join(real_dead[:4])
    return ok, s


def v_evo_rule(lines):
    """🔴 v190 §3: docs/73 §4 の絶対規則。ready が出す判定行を読む。

    🔴 「違反 0 色」でしか ✅ にしない。資産の受け入れ待ちは**正常な途中状態**だが、
       それは ❌（= まだ揃っていない）として表に出す。✅ に偽装しない。
    """
    hit = [l for l in lines if '[EVO-REG] 判定' in l]
    if not hit:
        return None, '判定行が無い（ready が回していない）'
    l = hit[-1]
    ok = '✅ 違反 0 色' in l
    m = re.search(r'違反 (\d+) 色\*\*: (.+?)\s*$', l)
    if ok:
        return True, '違反 0 色（採用した色はすべて段 1..3 が揃っている）'
    return False, ('🔴 違反 %s 色: %s' % (m.group(1), m.group(2).strip())
                   if m else '🔴 違反あり')


def v_boot(lines):
    """🔴 v141 §3: **起動する**こと。表の筆頭行。

    v140 の表は ✅ 7 / ❌ 0 / 未測定 0 だったのに、**そのビルドは Ric 環境で起動しなかった**。
    = 全ゲート合格で起動しないなら、**表の分母が間違っている**（docs/56 §5.19）。
    """
    # 完走 = 最終工程（6/6 = 起動）が OK で終わっていること
    ok = any(re.search(r'\[READY 6/6\]\s*OK', l) for l in lines)
    ng = [l for l in lines if re.search(r'\[READY[^\]]*\]\s*FAIL', l)]
    if ng:
        m = re.search(r'FAIL\s+(.+)$', ng[0])
        return False, '🔴 %s で落ちた（%d 件）' % (
            (m.group(1).strip() if m else '不明'), len(ng))
    if ok:
        # 🔴 v142 §5.23: **どの経路で通ったか**を併記する。
        #   `--force` の合格は SKIP 経路の保証にならない（逆も真）。
        n_skip = len([l for l in lines if re.search(r'\[READY[^\]]*\]\s*SKIP', l)])
        n_run = len([l for l in lines if re.search(r'\[READY[^\]]*\]\s*実行\s', l)])
        skipped_content = any('content' in l and 'スキップ' in l for l in lines)
        if skipped_content:
            how = '🔴 **content 段を丸ごと飛ばしている**（--skip-content = content について何も言っていない）'
        elif n_skip:
            how = '⚠ SKIP %d 件 / 実行 %d 件（SKIP 経路）' % (n_skip, n_run)
        else:
            how = '✅ SKIP 0 件 / 実行 %d 件（全工程が走った）' % n_run
        # 🔴 v195 §1(a): **製品起動直後の HUD CFG の実値**を起動行に併記する。
        #   v194 の既定 0 が製品起動で効いていたかは、推測ではなく [HUD-CFG] 行（BeginPlay）で言う。
        cfg = [l for l in lines if '[HUD-CFG]' in l]
        mh = re.search(r'xgear\.HudLegacy=(\d+)', cfg[-1]) if cfg else None
        # 🔴 v196 §1: 開始の注視カメラ / 留めの既定（0 / 0）も起動直後の実値で併記する
        mc = re.search(r'xgear\.StartRiftCam=(\d+)', cfg[-1]) if cfg else None
        ms = re.search(r'xgear\.StartHoldSec=(-?[\d.]+)', cfg[-1]) if cfg else None
        # 🔴 v197 §2/§3: 生存ゲージと光量の既定も起動直後の実値で併記する
        me = re.search(r'EvoGaugeOn=(\d+) / EvoGaugeSec2=(\d+) / EvoGaugeSec3=(\d+) / EvoGaugeDebrisSec=(\d+)'
                       r' / EvoDeathRule=(\d+) / EvoGlow=([\d.]+)/([\d.]+)/([\d.]+) / HoardGlow=(\d+)', cfg[-1]) if cfg else None
        evo = ((' / EvoGauge=%s（段2 %ss / 段3 %ss / 破片 %ss / 執行 %s）/ EvoGlow=%s/%s/%s / HoardGlow=%s'
                % me.groups()) if me else ' / 🔴 EVO の CFG が読めない')
        # 🔴 v198: RELIC / F-1 の尖塔 / 段の発光倍率の既定（OFF）も併記
        mr = re.search(r'Relic=(\d+) / RelicRespawnSec=(\d+) / F1Towers=(\d+) / EvoGlowMul=(\d+)', cfg[-1]) if cfg else None
        evo += ((' / Relic=%s（再出現 %ss）/ F1Towers=%s / EvoGlowMul=%s' % mr.groups()) if mr else ' / 🔴 RELIC の CFG が読めない')
        # 🔴 v199 §1〜§3: ふっとばし倍率 / 上限 / ブースト持続 / 陰性対照 / 尖塔 RELIC の静止 の既定も併記
        mk = re.search(r'EvoKnock=([\d.]+)/([\d.]+)/([\d.]+) / KnockCapMps=(\d+) / KnockWallProbeM=(\d+) / EvoBoostSec=([\d.]+)/([\d.]+)/([\d.]+)'
                       r' / EvoFlatProbe=(\d+) / RelicDecorMotion=(\d+)', cfg[-1]) if cfg else None
        evo += ((' / EvoKnock=%s/%s/%s（上限 %sm/s・壁 %sm）/ EvoBoostSec=%s/%s/%s / EvoFlatProbe=%s / RelicDecorMotion=%s' % mk.groups())
                if mk else ' / 🔴 v199 の CFG が読めない')
        # 🔴 v200 §2: カメラの実値（BeginPlay = コンパイル既定 + ini）と、走り出した後の実値（-ExecCmds の後）を併記する。
        #   食い違えば、ハーネスの上書きが製品の値を隠している（v194 の CamPitch 型 / docs/56 §5.53）。
        cc = [l for l in lines if '[CAM-CFG]' in l]
        mcc = re.search(r'CamPreset=(\d+) / arm=([\d.]+)m / 高さ=(-?[\d.]+)m / 腕=(-?[\d.]+)度 / Lift=(-?[\d.]+)度 / 視線=(-?[\d.]+)度'
                        r' / ArmEvo=([\d.]+) / FOV=(\d+)-(\d+)\+(\d+) / lag=([\d.]+)-([\d.]+)(?: / LagComp=[\d.]+)? / CamPitch=(-?\d+)', cc[-1]) if cc else None
        mlc = re.search(r' / LagComp=([\d.]+)', cc[-1]) if cc else None
        cam_s = ' / [CAM] 🔴 CAM-CFG 行なし'
        if mcc:
            g = mcc.groups()
            cam_s = (' / [CAM] preset=%s arm=%sm 高さ=%sm 腕=%s° Lift=%s° 視線=%s° ArmEvo=%s FOV=%s-%s+%s lag=%s/%s CamPitch=%s'
                     % g) + (' LagComp=%s' % mlc.group(1) if mlc else '')
            cam_rows = [l for l in lines if '[CAM] t=' in l]
            mr1 = re.search(r'preset=(\d) .*視線=(-?[\d.]+) .*CamPitch=(-?\d+)', cam_rows[-1]) if cam_rows else None
            if not mr1:
                cam_s += ' / 🔴 走行中の [CAM] 行なし'
            elif mr1.group(1) != g[0] or mr1.group(3) != g[12]:
                cam_s += ' / 🔴 **走行中は preset=%s CamPitch=%s = 起動後に上書きされた**' % (mr1.group(1), mr1.group(3))
            else:
                cam_s += ' / 走行中も同じ（上書きなし）'
            # 🔴 v201 §0: 最後の [CAM] の実値（部屋なら部屋で実際に効いている値）= アーム・高さ・腕・FOV・ラグ・速さ・実速 → 3 値
            if cam_rows:
                import xgear_cam_measure as _cm
                _d = _cm.parse_cam_line(cam_rows[-1])
                if _d:
                    cam_s += (' / 最後の [CAM]（%s t=%.0f）: arm %.2fm 距離 %.2fm 高さ %s 腕 %.1f° FOV %.1f lag %s comp %s 速 %.2f 実速 %s → 地平線 %.1f%% 幅 %.1f%% 中心y %.1f%%'
                              % (_d['map'].replace('XGear_', ''), _d['t'], _d['arm'], _d['dist'],
                                 ('%.2fm' % _d['height']) if _d['height'] is not None else '?', _d['armp'], _d['fov'],
                                 ('%.2fs' % _d['lag']) if _d['lag'] is not None else '?',
                                 ('%.2f' % _d['comp']) if _d['comp'] is not None else '?', _d['sp'],
                                 ('%.2f' % _d['real']) if _d['real'] is not None else '?', _d['hor'], _d['width'], _d['cy']))
                else:
                    cam_s += ' / 🔴 最後の [CAM] 行が読めない'
        evo += cam_s
        # 🔴 v201: 質感の版の実効値（どちらの質感で起動したか）
        lk = [l for l in lines if '[LOOK-CFG]' in l]
        evo += (' / [LOOK] ' + lk[-1][lk[-1].index('[LOOK-CFG]') + len('[LOOK-CFG]'):].strip()) if lk else ' / [LOOK] 🔴 LOOK-CFG 行なし'
        hud = ('🔴 HUD-CFG 行なし（起動直後の値を読めていない）' if not cfg
               else ('HudLegacy=%s / StartRiftCam=%s / StartHoldSec=%s%s（起動直後の実値）'
                     % (mh.group(1), mc.group(1) if mc else '?', ms.group(1) if ms else '?', evo) if mh
                     else '🔴 HUD-CFG 行はあるが値が読めない'))
        # 🔴 v195 追記 §2: 開始の操作ロックの**解除時刻**も起動行に併記する（[START-HOLD] 解除 t=…）
        sh = [l for l in lines if '[START-HOLD]' in l]
        mu = None
        for l in sh:
            m2 = re.search(r'解除 t=([\d.]+)s', l)
            if m2:
                mu = m2.group(1)
        if not sh:
            hold = '🔴 START-HOLD 行なし'
        elif any('留めない' in l for l in sh):
            hold = '操作ロックなし（StartHoldSec=0 = v196 既定〔保留〕）'
        elif mu:
            hold = '操作ロック解除 t=%ss' % mu
        else:
            hold = '🔴 操作ロックの解除行なし（開始はあるが解けていない）'
        # 🔴 v196 §2: PRACTICE 経由なら**入室したステージ名**（[PRAC-STAGE] 入室 **name**）を起動行に併記する。
        #   観測量はクリック回数ではなく入室したステージ名（§5.31）。
        ps = [l for l in lines if '[PRAC-STAGE]' in l]
        names = []
        for l in ps:
            mp = re.search(r'入室 \*\*(.+?)\*\*', l)
            if mp:
                names.append(mp.group(1))
        if names:
            stage = '入室 = ' + '・'.join(names)
        elif ps:
            stage = '🔴 PRAC-STAGE 行はあるが入室していない'
        else:
            stage = 'ステージ選択なし（試合ラン）'
        # 🔴 v197 §1: 入室時の明るさ（[PRAC-LIGHT] xgear.PracticeT=N）と入室 +3s のカメラ（[PRAC-CAM] pitch / 距離）を併記
        pl = [l for l in lines if '[PRAC-LIGHT]' in l]
        ml = re.search(r'xgear\.PracticeT=(\d+)', pl[-1]) if pl else None
        pc = [l for l in lines if '[PRAC-CAM]' in l and '+3.0s' in l]
        mc2 = re.search(r'pitch \*\*(-?[\d.]+)°\*\* / 自機との距離 \*\*([\d.]+)m\*\*', pc[-1]) if pc else None
        if names:
            light = ('明るさ T=%s' % ml.group(1)) if ml else '🔴 PRAC-LIGHT 行なし'
            cam = ('カメラ pitch %s° / 距離 %sm' % (mc2.group(1), mc2.group(2))) if mc2 else '🔴 PRAC-CAM 行なし'
            stage = '%s ｜ %s ｜ %s' % (stage, light, cam)
        return True, 'xgear_ready が完走した ｜ %s ｜ %s ｜ %s ｜ %s' % (how, hud, hold, stage)
    return None, '完走も失敗も読めない（ready の出力を --also で渡すこと）'


def v_evoflat4(lines):
    """🔴 v199 §2（docs/74 §4.2）: 段をまたいで**能力値 4 値**（最高速・旋回・質量・HP）が変わらないこと。
    v171 の [EVOFLAT] は xgear.ProfileTest > 0 のときだけ出ていて、表にも無かった（= 在るのに呼ばれないゲート 2 例目）。
    v199 から起動 census として毎ランに出る。式は行に書いてある（走りと同じ関数を呼んだ値）。"""
    ls = [l for l in lines if '[EVOFLAT]' in l and '4 値' in l]
    if not ls:
        return None, '🔴 [EVOFLAT] 4 値の行なし（起動 census が出ていない）'
    l = ls[-1]
    m = re.search(r'v_max ([\d.]+)/([\d.]+)/([\d.]+).*?旋回 ω0 ([\d.]+)/([\d.]+)/([\d.]+).*?質量 ([\d.]+)/([\d.]+)/([\d.]+).*?HP上限 ([\d.]+)/([\d.]+)/([\d.]+)', l)
    vals = ('v_max %s/%s/%s ｜ ω0 %s/%s/%s ｜ 質量 %s/%s/%s ｜ HP %s/%s/%s' % m.groups()) if m else '値が読めない'
    probe = re.search(r'Probe=(\d+)', l)
    # 🔴 式を併記（docs/74 §4.2）。HP は定数 = 段の経路が無いので測っても情報量ゼロ = 証拠に数えない（自明と明記する）
    formula = '式 v_max=VMaxEff() / 旋回=Omega0Eff() / 質量=MassEff()（走りと同じ関数を段 1〜3 で呼ぶ）/ HP=HpMax 定数（⚪ 段の経路なし = 自明）'
    if 'ALL PASS' in l:
        return True, '4 値とも段で不変（%s）｜ %s%s' % (vals, formula, '〔🔴 Probe=1 なのに ✅ = 陰性対照が効いていない〕' if (probe and probe.group(1) != '0') else '')
    return False, '🔴 段で能力値が変わる（%s）｜ %s%s' % (vals, formula, '〔陰性対照 Probe=1 = 想定どおり ❌〕' if (probe and probe.group(1) != '0') else '')


def v_evoboost(lines):
    """🔴 v199 §2（docs/74 §4.2）: ブースト持続は段ごとに**違う**こと（同じなら ❌）。走りと同じ BoostDrainPerSec から導いた秒。"""
    ls = [l for l in lines if '[EVO-BOOST]' in l and '段差' in l]
    if not ls:
        return None, '🔴 [EVO-BOOST] の行なし'
    l = ls[-1]
    m = re.search(r'段1 \*\*([\d.]+)s\*\*.*?段2 \*\*([\d.]+)s\*\*.*?段3 \*\*([\d.]+)s\*\*', l)
    vals = ('%s / %s / %s s' % m.groups()) if m else '値が読めない'
    if '段差 ✅' in l:
        return True, '段 1 < 2 < 3（%s）' % vals
    return False, '🔴 段で同じ（%s）' % vals


GATES = [
    # 🔴 v141 §3: **筆頭行 = 起動する**。これが無い表は分母が間違っている。
    # 🔴 v195 §1(a): [HUD-CFG]（UE ログ）も拾い、起動行に HudLegacy の実値を併記する
    dict(key='boot', title='🔴 起動する（筆頭）',
         find=r'\[READY|\[HUD-CFG\]|\[CAM-CFG\]|\[CAM\] t=|\[START-HOLD\]|\[PRAC-STAGE\]|\[PRAC-LIGHT\]|\[PRAC-CAM\]|\[LOOK-CFG\]',
         verdict=v_boot),
    dict(key='gearaxis', title='機体の円盤軸', find=r'\[GEARAXIS\]',
         verdict=v_allpass, floor='gearaxis.tilt'),
    dict(key='nan', title='NaN リセット', find=r'NaNResets',
         verdict=v_zero(r'NaNResets[:：]\s*(\d+)')),
    # 🔴 v144: `[PERFW]` だけを見ていたため **`[PERFW-KING]`（王の刻の実測）を取りこぼしていた**。
    #   接頭辞で拾う（タグを足したときに黙って未測定にならないように）。
    # 🔴 v193 §2: **完全一致**にする（v144 の前方一致は診断まで食っていた）。
    #   v192 で床の診断を [PERFW-RIFT] と名付けたら、このゲートがそれを
    #   **製品の fps 判定として読み**、22/22 落ちた（= 嘘の退行）。
    #   拾いたいのは [PERFW] と [PERFW-KING] の 2 つだけなので、明示的に列挙する。
    #   🔴 新しい診断タグを足すときに、ここへ勝手に混ざらないことが条件。
    dict(key='perfw', title='性能（絶対判定）', find=r'\[PERFW\]|\[PERFW-KING\]',
         verdict=v_fps_min(60.0), floor='perf.fps'),
    dict(key='prac_bar', title='確認部屋の帯（増加耐性）', find=r'\[PRACTICE-BAR\]',
         verdict=v_prac_bar),
    dict(key='prac_fire', title='確認部屋のボタン（押して出る）', find=r'\[PRACTICE\] (発動|🔴)',
         verdict=v_prac_fire),
    dict(key='tree', title='ツリー', find=r'\[TREE-CHK\]|\[TREE\].*(PASS|FAIL)',
         verdict=v_allpass),
    # ══════ 🔴 v190 §3: EVO の絶対規則（docs/73 §4「1 色につき 3 機」）══════
    #   この検査は v170 から在り、未登録の色をちゃんと ❌ にしていた。
    #   🔴 **表に載っていなかったので、一度も回っていなかった**（v189 の 8 ゲートに不在）。
    #   = 「甘いゲート」ではなく「**在るのに呼ばれないゲート**」。ここに載せて初めてゲートになる。
    dict(key='evorule', title='EVO 絶対規則（1 色 3 機）', find=r'\[EVO-REG\] 判定',
         verdict=v_evo_rule),
    # ══════ 🔴 v199 §2: EVOFLAT の境界（docs/74 §4.2）= 能力値 4 値は不変 / ブースト持続は段差あり ══════
    #   分母 9 → 11。[EVOFLAT] は v171 から在ったが xgear.ProfileTest のときだけ出て表にも無かった（在るのに呼ばれないゲート 2 例目）。
    dict(key='evoflat', title='EVOFLAT（段で能力値 4 値が不変）', find=r'\[EVOFLAT\] 🔴 段をまたいだ能力値 4 値',
         verdict=v_evoflat4),
    dict(key='evoboost', title='ブースト持続 = 段（段差あり）', find=r'\[EVO-BOOST\] 🔴 ブースト持続',
         verdict=v_evoboost),
    # 🔴 不在で合格する型 = 証人を要求する（「無い」≠「測っていない」）
    dict(key='scalefail', title='機体スケール', find=r'\[SCALEFAIL\]',
         absent_ok=True,
         witness=r'\[FEAT\].*スロット正体|\[GEARSIZE\]',
         witness_name='資産スロットの同定行'),
]


# ══════════════════════════════════════════════════════════════════════════════════════════
# 🔴 C-2: CORE CONQUEST の表（--mode cc）。**別の分母**で始める（docs/78:161「モード別に分母を持つ」）。
#   上の GATES（PRISMFALL・11 行）には 1 行も足していない = PRISMFALL の表は C-2 の前後で同じ形。
#   CC の行は「CC で PRISMFALL の規則が走っていない」（クラス・タグ・自転）と「盤面と舵が設計どおり」を読む。
#   許可表と正規表現は tools/xgear_cc_guard.py と同じ物を使う（表を 2 か所に持たない）。
# ══════════════════════════════════════════════════════════════════════════════════════════
import xgear_cc_guard as _ccg   # noqa: E402

_F = r'(-?\d+(?:\.\d+)?)'


def v_cc_boot(lines):
    boot = [l for l in lines if '[CC] mode=CoreConquest' in l]
    if not boot:
        return None, '[CC] mode=CoreConquest の起動行が無い = CORE CONQUEST のランではない'
    b = boot[-1]
    ok = ('gm=XGearCCGameMode' in b) and ('pawn=XGearCCPawn' in b)
    m = re.search(r'players=(\d+)', b)
    # 🔴 C-4H 段 7（4 対 4 = docs/78 §5d-2）: 起動の行の teamsize（1 チームの機体の数）があれば players = 2 × teamsize（自機だけのラン = teamsize 0 は見ない）
    tz = re.search(r'teamsize=(\d+)', b)
    team_ok = (not tz) or int(tz.group(1)) == 0 or (m is not None and int(m.group(1)) == 2 * int(tz.group(1)))
    ok = ok and team_ok
    # 🔴 機体が資産の形で立っているか（全機が仮の箱でも起動行は出る = 不具合27 と同じ絵）。[CC-GEAR-SUM] の全部の行で 仮の箱 0
    gs = [re.search(r'\[CC-GEAR-SUM\] .*CC の機体 (\d+) 機 ｜ 資産の形 (\d+) 機 / 仮の箱 (\d+) 機', l) for l in lines]
    gs = [g for g in gs if g]
    if not gs:
        return None, '[CC-GEAR-SUM]（機体が資産の形で立っているか）の行が無い'
    box = max(int(g.group(3)) for g in gs)
    ok = ok and box == 0 and all(int(g.group(1)) > 0 for g in gs)
    ready = [l for l in lines if '[READY' in l]
    skip = len([l for l in ready if re.search(r'\[READY [^\]]+\] SKIP', l)])
    ran = len([l for l in ready if re.search(r'\[READY [^\]]+\] 実行', l)])
    tail = ('ready: SKIP %d 件 / 実行 %d 件' % (skip, ran)) if ready else 'ready の出力は表の入力に無い（SKIP は不明）'
    # 🔴 C-2: ready の完走（PRISMFALL の v_boot と同じ = [READY 6/6] OK・FAIL 0）。解像度を枚の実寸で確かめて違えば ready が FAIL する。
    #   これが無いと、解像度で落ちたランでも UE のログは揃うので ✅ になっていた
    if ready:
        ng = [l for l in ready if re.search(r'\[READY[^\]]*\]\s*FAIL', l)]
        if ng:
            mm = re.search(r'FAIL\s+(.+)$', ng[0])
            return False, '🔴 ready が %s で落ちた（%d 件）' % ((mm.group(1).strip() if mm else '不明'), len(ng))
        if not any(re.search(r'\[READY 6/6\]\s*OK', l) for l in ready):
            return False, '🔴 ready が完走していない（[READY 6/6] OK が無い）'
        res = [re.search(r'解像度 (.+?)（', l) for l in ready]
        res = [x.group(1) for x in res if x]
        tail += ' ｜ 解像度 %s' % (res[-1] if res else '🔴 行が無い')
        ok = ok and bool(res) and res[-1] == '1600 x 900'
    return ok, 'gm=XGearCCGameMode / pawn=XGearCCPawn / players=%s%s ｜ 機体 %s 機とも資産の形（仮の箱 %d）｜ %s' % (
        m.group(1) if m else '?', (' = %s 対 %s' % (tz.group(1), tz.group(1)) + ('' if team_ok else '（🔴 players ≠ 2 × teamsize）')) if tz else '',
        gs[-1].group(1), box, tail)


def v_cc_class(lines):
    viol, seen, n = {}, set(), 0
    for l in lines:
        m = _ccg.CENSUS_RE.search(l)
        if not m:
            continue
        n += 1
        if m.group(3) != 'XGearCCGameMode':
            return None, 'CORE CONQUEST のランではない（gm=%s）' % m.group(3)
        for part in m.group(4).strip().split(' / '):
            q = part.strip().rsplit(' ', 1)
            if len(q) == 2 and q[1].isdigit():
                seen.add(q[0])
                if q[0] not in _ccg.CC_CLASSES and int(q[1]) > 0:
                    viol[q[0]] = max(viol.get(q[0], 0), int(q[1]))
    if n == 0:
        return None, '[CLASS-CENSUS] を読めない'
    if viol:
        return False, '🔴 許可表の外のクラス: ' + ', '.join('%s %d 体' % kv for kv in sorted(viol.items()))
    return True, 'XGear* のクラス %d 種 = 全部 許可表の内（%s）｜ 標本 %d' % (len(seen), ' / '.join(sorted(seen)), n)


def v_cc_tags(lines):
    rule = {}
    try:
        with io.open(os.path.join(ROOT, 'data', 'guard_tags_cc.txt'), encoding='utf-8') as f:
            for ln in f:
                if ln.strip() and not ln.startswith('#') and '|' in ln:
                    k, v = ln.strip().split('|', 1)
                    rule[k] = int(v)
    except Exception:
        pass
    if not rule:
        return None, 'data/guard_tags_cc.txt が無い = 証人なし（xgear_cc_guard.py --f2 <F-2 のログ> --write で作る）'
    out, n = {}, 0
    for l in lines:
        m = _ccg.TAG_RE.search(l)
        if not m:
            continue
        n += 1
        if not _ccg.tag_allowed(m.group(1), l):
            out[m.group(1)] = out.get(m.group(1), 0) + 1
    if n == 0:
        return None, 'LogTemp のタグが 0 行'
    if out:
        return False, '🔴 許可表の外のタグ: ' + ', '.join('%s×%d' % kv for kv in sorted(out.items()))
    return True, 'PRISMFALL の規則のタグ %d 種（F-2 で %d 行 = 証人）が 0 行 ｜ 許可表の外のタグ 0 種（LogTemp のタグ %d 行を読んだ）' % (
        len(rule), sum(rule.values()), n)


def v_cc_spin(lines):
    vals = [_ccg.SPIN_RE.search(l) for l in lines]
    vals = [m for m in vals if m]
    if not vals:
        return None, '[SPIN-CHK] を読めない'
    mx = max(float(m.group(3)) for m in vals)
    return (mx <= 0.5), '胴体が箱に対して回った量 最大 %.1f°（0.5° 以下が条件 / 機体 %s 機 / 標本 %d）' % (mx, vals[-1].group(1), len(vals))


def v_cc_grid(lines):
    l = lines[-1]
    m = re.search(r'一致 (\d+)（([\d.]+)%）｜ 壁の抜け (\d+) ｜ 余計な塞ぎ (\d+) ｜ UE の中の鏡映の食い違い (\d+)', l)
    if not m:
        return None, '[CC-GRID] 突き合わせ を読めない'
    ok = (m.group(3) == '0' and m.group(4) == '0' and m.group(5) == '0')
    return ok, '設計の格子と一致 %s%% ｜ 壁の抜け %s / 余計な塞ぎ %s / 鏡映の食い違い %s（全部 0 が条件）' % (m.group(2), m.group(3), m.group(4), m.group(5))


def v_cc_routes(lines):
    by = {}
    for l in lines:
        m = re.search(r'到達 route=(\w+) team=(\w): (\S+) ' + _F + r's .*壁 (\d+) 回', l)
        if m:
            by.setdefault(m.group(1), {})[m.group(2)] = (m.group(3), float(m.group(4)), int(m.group(5)))
    if not by:
        return None, '[CC-RIG] 到達 を読めない'
    bad, parts = [], []
    for rt, d in sorted(by.items()):
        if 'A' not in d or 'B' not in d:
            return None, '%s が片側だけ（A・B の両方が要る）' % rt
        (sa, ta, _ha), (sb, tb, _hb) = d['A'], d['B']
        diff = (ta - tb) / ((ta + tb) / 2) * 100.0
        parts.append('%s A %.2f / B %.2f s（%+.1f%%）' % (rt, ta, tb, diff))
        if abs(diff) > 5.0 or sa != '✅' or sb != '✅':
            bad.append(rt)
    return (not bad), '%d レーン・両陣営 ±5%% が条件 ｜ %s' % (len(by), ' ｜ '.join(parts))


def v_cc_rudder(lines):
    # 🔴 C-4H: 止まったままの舵の利きは挙動の組で変わる（組 0 = 0 = 曲がれない / 組 1 以降 = 設計の値）。
    #    前の判定（0.5° 以下）は「止まると曲がれない」に溶接されていた → ログの「設計」の値と比べる（設計の行が無い古いログ = 0 と置く）。
    #    旋回半径 = 役割 × 速さの点（アイドリング前進・最高速・ブースト）の全部の行が設計 ±10%・壁 0 回
    # 🔴 C-4H: 同じ行の後ろに「設計: … → 向きの変化 X°」が在る = 貪欲な .* は設計の値を実測として読む（1 回目 = 実測 −346.4° を 346.9° と読み、設計と設計を比べて必ず通った）
    #    → 最初の「向きの変化」（実測）を読む = 非貪欲 .*?
    st = [re.search(r'停止時の舵 .*?向きの変化 ' + _F + '°', l) for l in lines]
    st = [m for m in st if m]
    sd = [re.search(r'設計: 止まったままの舵の利き ' + _F + r'°/s → 向きの変化 ' + _F + '°', l) for l in lines]
    sd = [m for m in sd if m]
    # 🔴 C-4H: 設計の半径の後ろは「 ｜」（前のログ）か「（横すべり込みの式。…）」（C-4H のログ）= 空白を要求しない。
    #    空白を要求した 1 回目は C-4H の 13 行を 1 行も読めず「未測定」になった（盤面 A の表の空走りで見つけた）
    tr = [re.search(r'旋回 role=(\w+) (?:点=(\S+) )?.*半径 v/ω = ' + _F + r' m .*設計: .*半径 ' + _F + r' m.*壁 (\d+) 回', l) for l in lines]
    tr = [m for m in tr if m]
    if not st or not tr:
        return None, '停止時の舵 %d 行 / 旋回 %d 行（両方が要る）' % (len(st), len(tr))
    dy = max(abs(float(m.group(1))) for m in st)
    dsg = abs(float(sd[-1].group(2))) if sd else 0.0
    st_ok = abs(dy - dsg) <= max(0.5, 0.03 * dsg)   # 設計 = 閉じた式（舵の遅れ込み）= 最高速と同じ ±3%
    worst = max(abs(float(m.group(3)) / float(m.group(4)) - 1.0) for m in tr)
    # 設計 = 横すべり込みの式（C-4H のログ）なら ±5%・前のログ（横すべり無しの式 11.57m）は ±10% のまま
    tol = 0.05 if any('横すべり込みの式' in l for l in lines) else 0.10
    hits = sum(int(m.group(5)) for m in tr)   # 🔴 旋回の間に壁へ触れた回 = 測定ではない（1 回目のリグは炉座に当たっていた）
    ok = st_ok and worst <= tol and hits == 0
    pts = {}
    for m in tr:
        pts.setdefault(m.group(2) or '最高速', []).append('%s %.2f/%.2f' % (m.group(1)[:1], float(m.group(3)), float(m.group(4))))
    return ok, '止まったまま舵いっぱい → 向きの変化 実測 %.3f°（設計 %.3f°・差 0.5° か 3%% 以内）｜ 旋回半径 v/ω ÷ 設計 m（±%.0f%%・最大のずれ %.1f%%・旋回の間の壁 %d 回 = 0 が条件・%d 行）: %s' % (
        dy, dsg, tol * 100.0, worst * 100.0, hits, len(tr), ' ｜ '.join('%s = %s' % (k, ' '.join(v)) for k, v in pts.items()))


def v_cc_vmax(lines):
    vm = [re.search(r'最高速 role=(\w+) .*設計 ' + _F + r' m/s ｜ 実測 ' + _F + r' m/s.*壁 (\d+) 回', l) for l in lines]
    vm = [m for m in vm if m]
    if not vm:
        return None, '[CC-RIG] 最高速 を読めない'
    worst = max(abs(float(m.group(3)) / float(m.group(2)) - 1.0) for m in vm)
    hits = sum(int(m.group(4)) for m in vm)
    return (worst <= 0.03 and hits == 0), '%d 役割: %s m/s（設計 ±3%%・最大のずれ %.1f%%・壁 %d 回）' % (
        len(vm), ' / '.join('%s %.2f' % (m.group(1)[:1], float(m.group(3))) for m in vm), worst * 100.0, hits)


def v_cc_idle(lines):
    m = [re.search(r'機体の向き .*（差 ' + _F + r'°）｜ 胴体の相対ヨー .*（差 ' + _F + '°）', l) for l in lines]
    m = [x for x in m if x]
    if not m:
        return None, '[CC-RIG] 自転 を読めない'
    dy = max(abs(float(x.group(1))) for x in m)
    db = max(abs(float(x.group(2))) for x in m)
    return (dy <= 0.1 and db <= 0.1), '入力なしで 機体の向きの変化 %.3f° / 胴体の相対ヨーの変化 %.3f°（0.1° 以下が条件）' % (dy, db)


def v_cc_boost(lines):
    # 🔴 C-4H: ブーストの計器のリグ（段 16）= 役割ごとに 4 行（切れる・再点火しない・点火の下限・回復）
    m = [re.search(r'\[CC-BOOST-RIG\] 判定 (\S+) ブーストの計器 (\d+) / (\d+) 行 ｜ 挙動の組 (\d+)', l) for l in lines]
    m = [x for x in m if x]
    if not m:
        return None, '[CC-BOOST-RIG] 判定 の行が無い（xgear.CCRig 16 か 9 で走る）'
    x = m[-1]
    if x.group(3) == '0':
        return None, '挙動の組 %s = ブースト無し = 測る物が無い' % x.group(4)
    bad = [l.split('[CC-BOOST-RIG] ', 1)[1] for l in lines if '[CC-BOOST-RIG] 🔴' in l]
    d = [re.search(r'押し続けて切れるまで ([\d.]+) 秒（設計 ([\d.]+) 秒', l) for l in lines]
    r = [re.search(r'切れてから満になるまで ([\d.]+) 秒（設計 = 待ち [\d.]+ \+ 回復 [\d.]+ = ([\d.]+) 秒', l) for l in lines]
    # 🔴 C-4H 段 8（5 つ目のロール）: 役割の数 × 4 行と一致すること（前 = 16 行以上 = 1 役割が欠けても通っていた）
    roles = sorted(set(re.findall(r'\[CC-BOOST-RIG\] \S+ 役割 (\w+):', '\n'.join(lines))))
    ok = (x.group(1) == '✅') and x.group(2) == x.group(3) and len(roles) >= 4 and int(x.group(3)) == 4 * len(roles) and not bad
    return ok, '%s / %s 行（%d 役割〔%s〕× 切れる・再点火しない・点火の下限・回復）・挙動の組 %s ｜ 切れるまで 実測 / 設計 秒: %s ｜ 満になるまで: %s%s' % (
        x.group(2), x.group(3), len(roles), '・'.join(r_[:1] for r_ in roles), x.group(4), ' '.join('%s/%s' % (y.group(1), y.group(2)) for y in d if y), ' '.join('%s/%s' % (y.group(1), y.group(2)) for y in r if y),
        '' if ok else ' ｜ 🔴 ' + ' / '.join(b[:70] for b in bad))


def v_cc_aim(lines):
    # 🔴 C-4H: エイムのリグ（段 14 = 合成のマウス入力を PlayerController の入力の口へ）。判定の行 + 外れた段 0
    m = [re.search(r'\[CC-AIM-RIG\] 判定 (\S+) エイム (\d+) / (\d+) 段 ｜ 組 (\d+)', l) for l in lines]
    m = [x for x in m if x]
    if not m:
        return None, '[CC-AIM-RIG] 判定 の行が無い（xgear.CCRig 14 か 9 で走る）'
    x = m[-1]
    bad = [l.split('[CC-AIM-RIG] ', 1)[1] for l in lines if '[CC-AIM-RIG] 🔴' in l]
    ok = (x.group(1) == '✅') and x.group(2) == x.group(3) and not bad
    # 段 0 = エイムの組 0（無し）のランは合格にしない（測っていない）
    if x.group(3) == '0':
        return None, 'エイムの組 0（無し）のラン = 測る物が無い'
    # 🔴 C-4H 段 2: 自由アングル（Shift）の段の証人。どの組でも 5 行・照準へ舵（組 3）は + 向き直る 1 行 + 芯 4 行（挙動 2・3 × 右・左）
    WIT = ['自由アングル（押している間', '離す（なめらか', '切り替え式', '離す（すぐ', '固定が残らない']
    WIT3 = ['離す（船体がその向きへ向き直る']
    rows = [l.split('[CC-AIM-RIG] ', 1)[1] for l in lines if '[CC-AIM-RIG] ✅' in l or '[CC-AIM-RIG] 🔴' in l]
    miss = [w for w in WIT + (WIT3 if x.group(4) == '3' else []) if not any(w in r for r in rows)]
    nflick = sum(1 for r in rows if '照準へ舵の芯' in r)
    if x.group(4) == '3' and nflick != 4:
        miss.append('照準へ舵の芯 %d 行（4 行が条件）' % nflick)
    ok = ok and not miss
    return ok, '合成のマウス入力で %s / %s 段（中立・カウント・左右の角・視点が定まる・船体を回す・上下・限り・中クリック・付き直し ＋ 自由アングル: 押している間・なめらかに戻る〔舵はすぐ返る〕・切り替え式・すぐ戻る・固定が残らない%s）・エイムの組 %s%s%s' % (
        x.group(2), x.group(3), '・船体が向き直る・照準へ舵の芯 %d 行' % nflick if x.group(4) == '3' else '', x.group(4),
        '' if not miss else ' ｜ 🔴 証人の行が無い: ' + ' / '.join(miss),
        '' if not bad else ' ｜ 🔴 ' + ' / '.join(r[:70] for r in bad))


def v_cc_keys(lines):
    m = [re.search(r'\[CC-KEY-RIG\] 判定 (\S+) 実キーの経路 (\d+) / (\d+) 段', l) for l in lines]
    m = [x for x in m if x]
    if not m:
        return None, '[CC-KEY-RIG] 判定 の行が無い（xgear.CCRig 7 か 9 で走る）'
    x = m[-1]
    rows = [l.split('[CC-KEY-RIG] ', 1)[1] for l in lines if '[CC-KEY-RIG] ' in l and ('✅ ' in l or '🔴 ' in l) and '判定' not in l]
    bad = [r for r in rows if r.startswith('🔴')]
    # 🔴 C-4H 段 2: 付け替えたキー（B・Space）・Alt で止まらない・自由アングル（Shift）・T Y U の段の証人
    WIT = ['ブレーキ（B）', 'ブースト（W + Space）', 'Alt では止まらない', '自由アングル = 進行方向を固定', '自由アングルの方式（T）', '自由アングルの戻り方（Y）', '自由アングルの数（U）']
    miss = [w for w in WIT if not any(w in r for r in rows)]
    ok = (x.group(1) == '✅') and x.group(2) == x.group(3) and not bad and not miss
    if miss:
        bad = bad + ['証人の行が無い: ' + w for w in miss]
    return ok, '実キーを PlayerController の入力の口へ入れて %s / %s 段（B・W・D・A・S・Space・Alt〔止まらない〕・Shift〔進行方向を固定〕・R・4・2・1・6・5・5・7・8・9・0・T・Y・U）%s' % (
        x.group(2), x.group(3), '' if ok else ' ｜ 🔴 ' + ' / '.join(r[:60] for r in bad))


GATES_CC = [
    dict(key='cc_boot', title='🔴 起動する（筆頭・CC）', find=r'\[CC\] mode=|\[READY|\[CC-GEAR-SUM\]', verdict=v_cc_boot),
    dict(key='cc_class', title='PRISMFALL のクラス 0 体', find=r'\[CLASS-CENSUS\]', verdict=v_cc_class),
    dict(key='cc_tags', title='PRISMFALL の規則のタグ 0 行', find=r'LogTemp: ', verdict=v_cc_tags),
    dict(key='cc_spin', title='胴体の自転 0°', find=r'\[SPIN-CHK\]', verdict=v_cc_spin),
    dict(key='cc_idle', title='入力なしで向きが変わらない', find=r'\[CC-RIG\] 自転', verdict=v_cc_idle),
    dict(key='cc_rudder', title='舵（停止時・旋回半径）', find=r'\[CC-RIG\] (停止時の舵|旋回 role=)', verdict=v_cc_rudder),
    dict(key='cc_vmax', title='役割ごとの最高速', find=r'\[CC-RIG\] 最高速', verdict=v_cc_vmax),
    dict(key='cc_grid', title='盤面の実寸（設計の格子）', find=r'\[CC-GRID\] 突き合わせ', verdict=v_cc_grid),
    dict(key='cc_routes', title='到達時間（両陣営 ±5%）', find=r'\[CC-RIG\] 到達', verdict=v_cc_routes),
    dict(key='cc_keys', title='実キーの経路（機体と確認部屋のキー）', find=r'\[CC-KEY-RIG\]', verdict=v_cc_keys),
    dict(key='cc_aim', title='エイム（合成のマウス入力）', find=r'\[CC-AIM-RIG\]', verdict=v_cc_aim),
    dict(key='cc_boost', title='ブーストの計器（切れる・再点火しない・点火の下限・回復）', find=r'\[CC-BOOST-RIG\]', verdict=v_cc_boost),
    dict(key='cc_fall', title='降下は落とし口から・内部の床へ（盤面 A = 降下 0）', find=r'\[CC-FALL\]|\[CC\] mode=CoreConquest|\[PERFW2\]|LogExit: Exiting|\[CC-(SLOPE|CORE|RIG)\] 開始', verdict=lambda L: v_cc_fall(L, False)),
    dict(key='cc_perf', title='性能（絶対判定）', find=r'\[PERFW\]', verdict=v_fps_min(60.0)),
]
HATCH_CODES = ['slow3', 'v4', 'v5', 'lane', 'diag', 'boost', 'side', 'out', 'keys', 'hkey', 'tip', 'sideedge', 'corner', 'parapet']


def v_cck_hatch(lines):
    # 🔴 C-4H 段 3: 落とし口の入り方の行列（段 17）。Ric 2026-11-17「鎖の筒は撤去。自由落下でよい」
    m = [re.search(r'\[CC-HATCH-RIG\] 判定 (\S+) 落とし口の入り方 (\d+) / (\d+) 試し（未測定 (\d+)', l) for l in lines]
    m = [x for x in m if x]
    if not m:
        return None, '[CC-HATCH-RIG] 判定 の行が無い（xgear.CCRig 17 か 11 で走る）'
    x = m[-1]
    rows = [l.split('[CC-HATCH-RIG] ', 1)[1] for l in lines if re.search(r'\[CC-HATCH-RIG\] (✅|🔴|⚪)', l)]
    bad = [r for r in rows if not r.startswith('✅')]
    miss = [c for c in HATCH_CODES if not any('（%s）' % c in r for r in rows)]
    ok = (x.group(1) == '✅') and x.group(2) == x.group(3) and x.group(4) == '0' and not bad and not miss
    return ok, '%s / %s 試し（落とし口 4 × 9 通り〔3・4・5 m/s・車線から全開・中線から斜め・ブースト・横から・外向き・実キー〕+ 落とし口の練習のキー（G・仮）+ 落ちてはいけない 4 × 2 橋）・未測定 %s%s%s' % (
        x.group(2), x.group(3), x.group(4), '' if not miss else ' ｜ 🔴 証人の行が無い: ' + ' / '.join(miss),
        '' if not bad else ' ｜ 🔴 ' + ' / '.join(r[:60] for r in bad[:4]))


# 🔴 C-4H 段 4（Ric 2026-11-17 の判定 5・台帳 C-314）: 降下を機体ごとに対にする = 落ち始め → 着地 / 縁へ戻った。
#   着地も縁へ戻りもしない落ち始め（次の落ち始め・ランの終わりの 8 秒より前）= 🔴 着地しない（挟まって浮いたまま = 試合なら抜け出せない）。
#   落ち始めの無い着地 = 🔴 数え違い（リグの段の始めの二重の数え = C-312 の型）。ランの終わりの 8 秒の内の落ち始め = 落ちている途中 = 不合格にしない。
_FALL_TS = re.compile(r'^\[(\d{4})\.(\d\d)\.(\d\d)-(\d\d)\.(\d\d)\.(\d\d):(\d{3})\]')
_FALL_EV = re.compile(r'\[CC-FALL\] (落ち始め|着地(?= )|縁へ戻った) (\S+)')
# 🔴 C-4H 段 4: 段の始まり（リグが機体を置き直す）= そこで開いている落下は着地の前に切れる
_STAGE_START = re.compile(r'\[CC-(SLOPE|CORE|RIG)\] 開始')


def _fall_ts(l):
    import datetime as _dt
    m = _FALL_TS.match(l)
    if not m:
        return None
    y, mo, d, h, mi, s, ms = (int(x) for x in m.groups())
    return _dt.datetime(y, mo, d, h, mi, s, ms * 1000).timestamp()


def _fall_pairs(lines, inflight_sec=8.0, cut_sec=4.0, cut=None):
    open_, hung, orphan = {}, [], []
    ts_all = []
    for l in lines:
        t = _fall_ts(l)
        if t is not None:
            ts_all.append(t)
        if _STAGE_START.search(l) and open_:
            # 🔴 段の境: 落ち始めから cut_sec 以内 = 次の段の置き直しが着地より先（別に数える）/ それより古い = 着地しない
            for who, t0 in list(open_.items()):
                if t is not None and t0 is not None and t - t0 <= cut_sec:
                    if cut is not None:
                        cut.append((who, t0))
                else:
                    hung.append((who, t0))
            open_.clear()
            continue
        m = _FALL_EV.search(l)
        if not m:
            continue
        kind, who = m.group(1), m.group(2)
        if kind == '落ち始め':
            if who in open_:
                hung.append((who, open_[who]))
            open_[who] = t
        elif who in open_:
            del open_[who]
        else:
            orphan.append((who, t))
    end_t = max(ts_all) if ts_all else None
    inflight = []
    for who, t in open_.items():
        if end_t is not None and t is not None and end_t - t > inflight_sec:
            hung.append((who, t))
        else:
            inflight.append((who, t))
    return hung, orphan, inflight


# 🔴 C-4H 段 6（Ric 2026-11-18「落とし口の新しい振る舞い 2 つは受け入れる」）: 内部の段差（遮蔽の上・結晶の輪の根元）への着地 = ⚪ 保留。
#   同じ機体の「内部の床へ戻った」/「置き直しで保留が切れた」で閉じる。「🔴 内部の床へ戻らない」= 閉じ込め。閉じないままランの終わりの 8 秒より前 = 数え違い
_PEND_LAND = re.compile(r'\[CC-FALL\] 着地 (\S+) .*⚪')
_PEND_END = re.compile(r'\[CC-FALL\] (内部の床へ戻った|置き直しで保留が切れた|🔴 内部の床へ戻らない) (\S+)')


def _fall_pend(lines, inflight_sec=8.0):
    open_, n_land, n_ret, n_cut, n_no, left, inflight = {}, 0, 0, 0, 0, [], []
    ts_all = []
    for l in lines:
        t = _fall_ts(l)
        if t is not None:
            ts_all.append(t)
        m = _PEND_LAND.search(l)
        if m:
            n_land += 1
            if m.group(1) not in open_:
                open_[m.group(1)] = t
            continue
        m = _PEND_END.search(l)
        if m:
            kind, who = m.group(1), m.group(2)
            if kind == '内部の床へ戻った':
                n_ret += 1
            elif kind == '置き直しで保留が切れた':
                n_cut += 1
            else:
                n_no += 1
            open_.pop(who, None)
    end_t = max(ts_all) if ts_all else None
    for who, t in open_.items():
        if end_t is not None and t is not None and end_t - t > inflight_sec:
            left.append((who, t))
        else:
            inflight.append((who, t))
    return n_land, n_ret, n_cut, n_no, left, inflight


def v_cc_fall(lines, need_drop):
    # 🔴 C-4H 段 3: どの段の降下も「落とし口から・内部の床へ・着地の後に動ける」（[CC-FALL] = 機体が降下ごとに出す行の全部）
    starts = [l for l in lines if '[CC-FALL] 落ち始め' in l]
    outside = [l for l in starts if '落とし口の外' in l]
    lands = [l for l in lines if '[CC-FALL] 着地 ' in l]
    badl = [l for l in lands if '🔴' in l]
    post = [l for l in lines if '[CC-FALL] 着地の 1 秒後' in l or '[CC-FALL] 着地の 3 秒後' in l]   # 🔴 tune9 段 2 監査 s2b Lb2: 型 1 = 3 秒で 3 m の行（型 1 の 1 秒の行は ⚪ だけ = 赤にならない空振りだった）
    stuck = [l for l in post if '🔴' in l]
    lips = [l for l in lines if '[CC-FALL] 縁へ戻った' in l]
    if need_drop and not lands:
        return None, '[CC-FALL] 着地 の行が無い（落とし口を通る段が走っていない）'
    cut = []
    hung, orphan, inflight = _fall_pairs(lines, cut=cut)   # 🔴 段 4: 落ち始めと着地を機体ごとに対にする（C-314）・段の境で切れた落下は別（cut）

    def _who(evs):
        return ' / '.join('%s %s' % (w, (__import__('datetime').datetime.fromtimestamp(t).strftime('%H:%M:%S') + ' UTC' if t else '?')) for w, t in evs[:3])
    p_land, p_ret, p_cut, p_no, p_left, p_inflight = _fall_pend(lines)   # 🔴 段 6: 内部の段差への着地（⚪ 保留）を対にする
    ok = not outside and not badl and not stuck and not hung and not orphan and (need_drop or not starts) and not p_no and not p_left
    return ok, '落ち始め %d 回（落とし口の外 %d）・着地 %d 回（内部の床の外 %d）・着地の後に動けない %d（型 0 = 1 秒で 1 m・型 1 = 3 秒で 3 m）・縁へ戻った %d ｜ 着地しない落ち始め %d・落ち始めの無い着地 %d%s%s%s%s' % (
        len(starts), len(outside), len(lands), len(badl), len(stuck), len(lips), len(hung), len(orphan),
        (('・落ちている途中でランが終わった %d' % len(inflight)) if inflight else '') + (('・段の境で切れた %d（落ち始めから 4 秒以内に次の段が置き直した: %s）' % (len(cut), _who(cut))) if cut else ''),
        (' ｜ 🔴 着地しない: ' + _who(hung)) if hung else '', (' ｜ 🔴 落ち始めの無い着地: ' + _who(orphan)) if orphan else '',
        '' if need_drop else '（盤面 A = 落とし口が無い = 降下 0 が条件）') + (
        ' ｜ 内部の段差に着地 %d（内部の床へ戻った %d・置き直しで切れた %d・🔴 戻らない %d・閉じない %d%s）' % (
            p_land, p_ret, p_cut, p_no, len(p_left), ('・ランの終わりで保留 %d' % len(p_inflight)) if p_inflight else '')
        + ((' ｜ 🔴 閉じない保留: ' + _who(p_left)) if p_left else ''))


# 🔴 C-2N-B: 設計の道具で建てた新盤面（XGear_CCK_*）の表（--mode cck）。CC と同じ別の分母に、新盤面の行を足す（Ric「CC ゲートは新盤面に合わせて分母を足す」）。
def v_cck_boot(lines):
    ok, msg = v_cc_boot(lines)
    boot = [l for l in lines if '[CC] mode=CoreConquest' in l]
    if not boot:
        return None, msg
    m = re.search(r'map=(\S+) layout=(\S+)', boot[-1])
    good = bool(m) and m.group(1).startswith('XGear_CCK_') and m.group(2).startswith('cc_') and m.group(2).endswith('.txt')
    if ok is None:
        return None, msg
    return (ok and good), '%s ｜ 盤面 %s・配置 %s%s' % (msg, m.group(1) if m else '?', m.group(2) if m else '?',
                                                    '' if good else '（🔴 新盤面〔XGear_CCK_*〕のランではない）')


def v_cck_comp(lines):
    # 🔴 段 5（docs/90）: 新盤面の全段の編成 = 置いた機体から数えた行（[CC-COMP]）。8 機・1 チームでロールが被らない・どこかにジャマー（docs/89 §13.1）
    r = re.compile(r'\[CC-COMP\] 編成: 機体 (\d+)（A (\d+)・B (\d+)）｜ A = (.*?)（重なり (\d+)）｜ B = (.*?)（重なり (\d+)）｜ ジャマー (\d+) 機')
    m = [r.search(l) for l in lines]
    m = [x for x in m if x]
    if not m:
        return None, '[CC-COMP] 編成 の行が無い'
    g = m[-1].groups()
    n, na, nb, dup_a, dup_b, nj = int(g[0]), int(g[1]), int(g[2]), int(g[4]), int(g[6]), int(g[7])
    ok = (n == 8 and na == 4 and nb == 4 and dup_a == 0 and dup_b == 0 and nj >= 1)
    return ok, '機体 %d（A %d・B %d）｜ A = %s（重なり %d）｜ B = %s（重なり %d）｜ ジャマー %d 機（8 機・重なり 0・ジャマー 1 機以上が条件）' % (n, na, nb, g[3], dup_a, g[5], dup_b, nj)


def v_cck_slope(lines):
    # 🔴 C-2N-B: stall 0 だけでは足りない（1 回目の試験 = 長さ 0 の区間で機体がその場を回り続けても stall 0 だった）。
    #    区間が 8 秒進まない 0 回・全機が 1 周以上・坂の上で押している間の速さの下位 10% が這っていない（≥ 3.0 m/s =
    #    最も遅い役割 9.0 m/s の 1/3）・継ぎ目の超過（1 フレームの上下 − tan10°×水平）最大 ≤ 2cm・周回の道 8 本（口 8 本すべて）
    r = re.compile(r'\[CC-SLOPE\] 総括 (\d+) 秒・機体 (\d+) ｜ stall (\d+) 回（(\d+) 機）・落下 (\d+) 回・区間が進まない (\d+) 回（(\d+) 機）｜ '
                   r'周回 最少 ([\d.]+) 回 / 平均 ([\d.]+) 回 ｜ 坂の上の時間 計 (\d+)s・最高速 ([\d.]+) m/s・押している間の下位 10% ([-\d.]+) m/s・'
                   r'最低 ([-\d.]+) m/s（標本 (\d+)）｜ 旋回半径 平均 ([\d.]+)m / 最小 ([\d.]+)m（標本 (\d+)）｜ 継ぎ目の超過 最大 ([-\d.]+)cm・2cm 超 (\d+) フレーム ｜ '
                   r'周回の道 (\d+) 本 ｜ xgear.CCGroundFollow (\d)')
    m = [r.search(l) for l in lines]
    m = [x for x in m if x]
    if not m:
        return None, '[CC-SLOPE] 総括 の行が無い（xgear.CCRig 10 で走る）'
    # 🔴 C-2P: 総括の行が 2 行ある盤面（周回の道 14 本 > 機体 8 機〔4 対 4・前 10 機〕= 1 回目 + 2 回目〔増築の周回・可動橋 = 倒れた姿〕）= 全部の行が条件を満たすこと。
    #    周回の道が機体より多いのに 1 行しか無い = 走っていない周回がある = ❌（黙って甘くしない）
    oks, msgs = [], []
    for x in m:
        ok1, msg1 = _cck_slope_one(x.groups())
        oks.append(ok1)
        msgs.append(msg1)
    nloop_all = int(m[-1].groups()[19])
    npawn = int(m[-1].groups()[1])
    need = 2 if nloop_all > npawn else 1
    drops = [l for l in lines if '[CC-DROP] 降下 ' in l]
    ok = all(oks) and len(m) >= need
    extra = ''
    if need == 2:
        # 2 回目 = 葉の上の周回を走る = 落とし口の降下が 1 回以上あること（0 回 = 橋を渡っていない）
        ok = ok and len(drops) >= 1
        extra = ' ｜ 総括 %d 行（要 %d）・落とし口の降下 %d 回（要 1 以上）' % (len(m), need, len(drops))
    return ok, ' ｜｜ '.join('%d 回目: %s' % (i + 1, s) for i, s in enumerate(msgs)) + extra


def v_cck_core(lines):
    # 🔴 C-4H: コアの内部の試験（段 15 + 2 回目 = 段 18）。8 機（4 対 4）・stall 0・落下 0・区間が進まない 0・全機 1 周以上・周回 10 本（通り抜け 6 + 内部の円 4）を全部
    r = re.compile(r'\[CC-CORE\] 総括 (\d+) 秒・機体 (\d+) ｜ stall (\d+) 回（(\d+) 機）・落下 (\d+) 回・区間が進まない (\d+) 回（(\d+) 機）｜ 周回 最少 ([\d.]+) 回 / 平均 ([\d.]+) 回 ｜ 壁 (\d+) 回 ｜ '
                   r'最高速 ([\d.]+) m/s・押している間の下位 10% ([-\d.]+) m/s・最低 ([-\d.]+) m/s（標本 (\d+)）｜ 旋回半径 平均 ([\d.]+)m / 最小 ([\d.]+)m（標本 (\d+)）｜ 周回の道 (\d+) 本 ｜ 挙動の組 (\d+)')
    m = [r.search(l) for l in lines]
    m = [x for x in m if x]
    if not m:
        return None, '[CC-CORE] 総括 の行が無い（xgear.CCRig 15 か 11 で走る）'
    # 🔴 C-4H 段 7（4 対 4 = 8 機 < 周回の道 10 本）: 総括の行を全部読む（1 回目 = 段 15・2 回目 = 段 18）。走った周回（N 本目から 機体の数）の和で 10 本を全部覆うこと
    pas = re.compile(r'｜ (\d) 回目（走った周回 (\d+) 本目から (\d+) 本）')
    oks, msgs, cover, nloop_all, n_last = [], [], set(), 0, 0
    for x, line in [(r.search(l), l) for l in lines]:
        if not x:
            continue
        (sec, n, st, stn, fall, stuck, stuckn, lapmin, lapavg, wall, vmax, p10, vlow, vn, rmean, rmin, rn, nloop, hand) = x.groups()
        y = pas.search(line)
        frm, cnt = (int(y.group(2)), int(y.group(3))) if y else (0, int(n))   # 古いログ = 1 回目・0 本目から機体の数
        nloop_all, n_last = int(nloop), int(n)
        cover.update((frm + k) % max(1, int(nloop)) for k in range(cnt))
        oks.append(int(st) == 0 and int(fall) == 0 and int(stuck) == 0 and float(lapmin) >= 1.0 and int(n) >= 8 and int(nloop) >= 10 and int(vn) > 0)
        msgs.append('%s%s 秒・機体 %s ｜ stall %s 回・落下 %s 回・区間が進まない %s 回 ｜ 周回 最少 %s / 平均 %s 回 ｜ 壁 %s 回（報告）｜ 最高速 %s m/s・下位 10%% %s m/s（最低 %s）｜ '
                    '旋回半径 平均 %sm（最小 %sm）｜ 周回の道 %s 本 ｜ 挙動の組 %s' % (('%s 回目: ' % y.group(1)) if y else '', sec, n, st, fall, stuck, lapmin, lapavg, wall, vmax, p10, vlow,
                                                                   rmean, rmin, nloop, hand))
    need = 2 if nloop_all > n_last else 1
    full = len(cover) >= nloop_all
    ok = all(oks) and len(oks) >= need and full
    return ok, ' ／ '.join(msgs) + ' ｜ 総括 %d 行（要 %d）・走った周回 %d / %d 本%s' % (len(oks), need, len(cover), nloop_all, '' if full else '（🔴 走っていない周回がある）')


def _cck_slope_one(g):
    (sec, n, st, stn, fall, stuck, stuckn, lapmin, lapavg, rt, vmax, p10, vlow, vn, rmean, rmin, rn,
     seam, seamn, nloop, follow) = g
    ok = (int(st) == 0 and int(fall) == 0 and int(stuck) == 0 and float(lapmin) >= 1.0 and follow == '1'
          and int(n) >= 8 and int(rt) > 0 and float(p10) >= 3.0 and float(seam) <= 2.0 and int(seamn) == 0 and int(nloop) >= 8)   # 🔴 C-4H 段 7: 4 対 4 = 8 機（前 ≥ 10）
    return ok, ('%s 秒・機体 %s ｜ stall %s 回・落下 %s 回・区間が進まない %s 回 ｜ 周回 最少 %s / 平均 %s 回 ｜ 坂の上 計 %ss・最高速 %s m/s・'
                '押している間の下位 10%% %s m/s（最低 %s・標本 %s）｜ 旋回半径 平均 %sm（最小 %sm・標本 %s）｜ 継ぎ目の超過 最大 %scm（2cm 超 %s フレーム）｜ 周回の道 %s 本 ｜ 足元の追従 %s') % (
        sec, n, st, fall, stuck, lapmin, lapavg, rt, vmax, p10, vlow, vn, rmean, rmin, rn, seam, seamn, nloop,
        '有り' if follow == '1' else '🔴 無し（陰性対照のラン）')


GATES_CCK = [
    dict(key='cck_boot', title='🔴 起動する（筆頭・新盤面）', find=r'\[CC\] mode=|\[READY|\[CC-GEAR-SUM\]', verdict=v_cck_boot),
    dict(key='cc_class', title='PRISMFALL のクラス 0 体', find=r'\[CLASS-CENSUS\]', verdict=v_cc_class),
    dict(key='cc_tags', title='PRISMFALL の規則のタグ 0 行', find=r'LogTemp: ', verdict=v_cc_tags),
    dict(key='cc_spin', title='胴体の自転 0°', find=r'\[SPIN-CHK\]', verdict=v_cc_spin),
    dict(key='cc_idle', title='入力なしで向きが変わらない', find=r'\[CC-RIG\] 自転', verdict=v_cc_idle),
    dict(key='cc_routes', title='到達時間（両陣営 ±5%・配置ファイルの経路の全部）', find=r'\[CC-RIG\] 到達', verdict=v_cc_routes),
    dict(key='cck_slope', title='坂の周回（8 機 = 4 対 4・stall 0・落下 0・進まない 0・全機 1 周以上・這わない・継ぎ目 ≤2cm・周回 8 本以上・周回が機体より多い盤面 = 2 回で全部）', find=r'\[CC-SLOPE\] 総括|\[CC-DROP\] 降下 ', verdict=v_cck_slope),
    dict(key='cck_comp', title='編成（8 機・ロールは 1 チームで被らない・ジャマーが居る）', find=r'\[CC-COMP\]', verdict=v_cck_comp),
    dict(key='cck_core', title='コアの内部（8 機 = 4 対 4・十字の入口の通り抜け 6 + 内部の円 4 = 10 本を 2 回で全部・stall 0・落下 0・進まない 0・全機 1 周以上）', find=r'\[CC-CORE\] 総括', verdict=v_cck_core),
    dict(key='cck_hatch', title='落とし口の入り方（段 17・筒なしの自由落下・45 試し）', find=r'\[CC-HATCH-RIG\]', verdict=v_cck_hatch),
    dict(key='cck_fall', title='降下は落とし口から・内部の床へ（[CC-FALL] の全部）', find=r'\[CC-FALL\]|\[PERFW2\]|LogExit: Exiting|\[CC-(SLOPE|CORE|RIG)\] 開始', verdict=lambda L: v_cc_fall(L, True)),
    dict(key='cc_perf', title='性能（絶対判定）', find=r'\[PERFW\]', verdict=v_fps_min(60.0)),
]
KINDS_CCK = {'cck_boot': '致命的', 'cc_class': '決定論的', 'cc_tags': '決定論的', 'cc_spin': '決定論的', 'cc_idle': '決定論的', 'cc_routes': '決定論的', 'cck_slope': '決定論的', 'cck_comp': '決定論的', 'cck_core': '決定論的', 'cck_hatch': '決定論的', 'cck_fall': '決定論的', 'cc_perf': '間欠的'}

KINDS_CC = {'cc_keys': '決定論的', 'cc_aim': '決定論的', 'cc_boost': '決定論的', 'cc_boot': '致命的', 'cc_class': '決定論的', 'cc_tags': '決定論的', 'cc_spin': '決定論的',
            'cc_idle': '決定論的', 'cc_rudder': '決定論的', 'cc_vmax': '決定論的', 'cc_grid': '決定論的',
            'cc_routes': '決定論的', 'cc_fall': '決定論的', 'cc_perf': '間欠的'}


def load_floors():
    try:
        with io.open(FLOORS, encoding='utf-8') as f:
            return json.load(f).get('floors', {})
    except Exception:
        return {}


def run(sources, drop=None, gates=None):
    gates = gates if gates is not None else GATES   # 🔴 C-2: 既定 = PRISMFALL の表（従来どおり）
    floors = load_floors()
    text = []
    origin = []          # 🔴 v142 §5.23: 行ごとの出所（合算を見えるようにする）
    for p in sources:
        try:
            with io.open(p, encoding='utf-8', errors='ignore') as f:
                ls = f.read().splitlines()
            text.extend(ls)
            origin.extend([os.path.basename(p)] * len(ls))
        except Exception as e:
            print('  ⚠ 読めないログ: %s (%s)' % (p, e))
    rows = []
    for g in gates:
        idxs = [i for i, l in enumerate(text) if re.search(g['find'], l)]
        lines = [text[i] for i in idxs]
        srcs = sorted(set(origin[i] for i in idxs)) if idxs else []
        g = dict(g, _src=('+'.join(srcs) if srcs else '—'))
        # 陰性対照: 指定のゲートの行を**消して**流す（= 未測定が出ることの確認）
        if drop and drop == g['key']:
            lines = []
        if g.get('absent_ok'):
            wit = [l for l in text if re.search(g['witness'], l)]
            if not wit:
                rows.append((g, '🔴 未測定',
                             '証人（%s）が 0 行 = 検査が走った証拠が無い' % g['witness_name']))
                continue
            ok = (len(lines) == 0)
            rows.append((g, '✅' if ok else '❌',
                         '%d 件（0 が条件 / 証人 %d 行）' % (len(lines), len(wit))))
            continue
        if not lines:
            rows.append((g, '🔴 未測定', '該当行が **0 行**'))
            continue
        ok, why = g['verdict'](lines)
        if ok is None:
            rows.append((g, '🔴 未測定', '%s（%d 行は在るが判定できない）' % (why, len(lines))))
        else:
            rows.append((g, '✅' if ok else '❌', why))
    return rows, floors


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--log', default=DEF_LOG)
    ap.add_argument('--also', nargs='*', default=[])
    ap.add_argument('--drop', default=None, help='陰性対照: このゲートの行を消して流す')
    ap.add_argument('--cmd', default='',
                    help='🔴 v164 §2: このランを作ったコマンド。表に併記する'
                         '（同じ版が ✅8/未測定0 にも ✅5/未測定3 にもなる = 分母はコマンドで変わる）')
    ap.add_argument('--n', type=int, default=1,
                    help='🔴 v164 §3: 反復ラン数。保証できる故障率の上限 3/n を併記する')
    ap.add_argument('--mode', default='prismfall', choices=['prismfall', 'cc', 'cck'],
                    help='🔴 C-2: cc = CORE CONQUEST の表（別の分母）/ C-2N-B: cck = 新盤面（XGear_CCK_*）の表。既定 = PRISMFALL の表（従来どおり）')
    a = ap.parse_args()

    gates = GATES_CC if a.mode == 'cc' else (GATES_CCK if a.mode == 'cck' else GATES)
    srcs = [a.log] + list(a.also)
    rows, floors = run(srcs, a.drop, gates)

    W = 104
    print('=' * W)
    print('[GATE-TABLE] ゲート表%s（🔴 ログから生成 / 手で書かない = docs/56 §5.15）'
          % ('【CORE CONQUEST・別の分母】' if a.mode == 'cc' else ('【CORE CONQUEST 新盤面・別の分母】' if a.mode == 'cck' else '')))
    for s in srcs:
        print('  ソース: %s' % s)
    if a.drop:
        print('  🔴 **陰性対照**: ゲート `%s` の行を消して流している' % a.drop)
    print('=' * W)
    # 🔴 v164 §3: ゲートは 3 種。行ごとに明記する。
    #   決定論的 n=1 / 間欠的 n≥20 / 致命的（起動・NaN・凍結）は大きく取るか決定論的に作り直す
    # 🔴 v194 §3（C-70）: 色距離は**人判定**。機械の合否にしない（8 回壊れた / §5.83b）。
    #   ゲートの種別に 3 値目を持たせる: 決定論的 / 間欠的 / 致命的 / **人判定（INSPECT）**
    KINDS = {'boot': '致命的', 'nan': '致命的', 'gearaxis': '決定論的', 'evorule': '決定論的',
             'evoflat': '決定論的', 'evoboost': '決定論的',   # 🔴 v199 §2: 定数と関数の値 = 毎回同じ
             'colordist': '人判定(INSPECT)',
             'perfw': '間欠的', 'prac_bar': '決定論的', 'prac_fire': '間欠的',
             'tree': '決定論的', 'scalefail': '決定論的'}
    KINDS.update(KINDS_CC)   # 🔴 C-2
    KINDS.update(KINDS_CCK)  # 🔴 C-2N-B
    # 3/n 則: n 回すべて成功したとき、真の故障率はおよそ 3/n を超えないと言える（95%）
    bound = (3.0 / a.n * 100.0) if a.n > 0 else 100.0
    if a.cmd:
        print('  🔴 コマンド: %s' % a.cmd)
    print('  🔴 反復 n=%d → この表が保証できる故障率の上限 **%.1f%%**（3/n 則）' % (a.n, bound))
    print('-' * W)
    print('  %-4s %-26s %-8s %-10s %s' % ('', 'ゲート', '種別', '判定', '根拠（ログから）'))
    print('-' * W)
    n_ok = n_ng = n_un = 0
    for g, verd, why in rows:
        if verd == '✅':
            n_ok += 1
        elif verd == '❌':
            n_ng += 1
        else:
            n_un += 1
        print('  %-4s %-26s %-8s %-10s %s'
              % ('', g['title'], KINDS.get(g['key'], '未分類'), verd, why))
        # 🔴 v142 §5.23: 出所を併記（合算が見えるようにする）
        if len(srcs) > 1:
            print('  %-4s %-26s %-10s   出所: %s' % ('', '', '', g.get('_src', '—')))
        fk = g.get('floor')
        if fk and fk in floors:
            f = floors[fk]
            pw = f.get('power')
            pw_s = ('検出力 %.1fx' % pw) if isinstance(pw, (int, float)) else '検出力 — （%s）' % (
                '対照不要' if f.get('negative_control') == 'not_needed' else '未測定')
            print('  %-4s %-26s %-10s   床 %.3f / しきい値 %s / %s'
                  % ('', '', '', f.get('floor', 0.0),
                     f.get('threshold'), pw_s))
    print('-' * W)
    # 🔴 v164 §2: **分母を 2 通りで数えて突き合わせる**（§1d）。
    #   登録簿の件数（設計）と、実際に印字した行数（実測）。食い違えば片方が間違っている。
    #   初版は行数だけで作り、未測定 3 行を取りこぼして「網羅率 100%」と嘘をついた。
    n_registry = len([g for g in gates if g['key'] != a.drop])
    n_printed = len(rows)
    agree = (n_registry == n_printed)
    print('  **分母 = %d ゲート**  ✅ %d / ❌ %d / 🔴 未測定 %d'
          % (n_printed, n_ok, n_ng, n_un))
    print('  🔴 分母の二重計上: 登録簿 **%d** / 印字 **%d** → %s'
          % (n_registry, n_printed,
             '✅ 一致' if agree else '🔴 **食い違う = どちらかが間違っている**'))
    print('  🔴 網羅率 **%.0f%%**（測れた %d / 分母 %d）'
          % (100.0 * (n_ok + n_ng) / max(1, n_printed), n_ok + n_ng, n_printed))
    if n_un:
        print('  🔴 **未測定が %d 件ある** — これは合格ではない。'
              '走らせるか、表から落とす理由を書くこと（docs/56 §5.15）' % n_un)
    print('[GATE-TABLE] %s' % ('❌ 不合格あり' if n_ng else
                               ('🔴 未測定あり' if n_un else '✅ 全ゲート合格')))
    print('=' * W)
    return 1 if n_ng else 0


if __name__ == '__main__':
    sys.exit(main())
