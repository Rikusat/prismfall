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


def load_floors():
    try:
        with io.open(FLOORS, encoding='utf-8') as f:
            return json.load(f).get('floors', {})
    except Exception:
        return {}


def run(sources, drop=None):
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
    for g in GATES:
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
    a = ap.parse_args()

    srcs = [a.log] + list(a.also)
    rows, floors = run(srcs, a.drop)

    W = 104
    print('=' * W)
    print('[GATE-TABLE] ゲート表（🔴 ログから生成 / 手で書かない = docs/56 §5.15）')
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
    n_registry = len([g for g in GATES if g['key'] != a.drop])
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
