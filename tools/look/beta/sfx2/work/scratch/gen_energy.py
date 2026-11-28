# -*- coding: utf-8 -*-
"""scratch generator: writes data/audio/specs2_parts/energy.json (the deliverable is the JSON; this file only keeps it consistent)."""
import json, os, sys
ROOT = r"C:\Users\佐藤　陸\prismfall\prismfall"
OUT = os.path.join(ROOT, "data", "audio", "specs2_parts", "energy.json")
NOTES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "notes.json")   # pick / pick_why / open（判定の後で書く）


def L(role, src, g=0.0, off=0.0, **kw):
    d = {"role": role, "src": src, "gain_db": g}
    if off:
        d["off_ms"] = off
    d.update(kw)
    return d


def S(role, kind, g=0.0, off=0.0, **kw):
    d = {"role": role, "syn": kind, "gain_db": g}
    if off:
        d["off_ms"] = off
    d.update(kw)
    return d


def sub(g, f0, len_ms, attack, decay, off=0.0, f1=None, h2=0.3, h3=0.0, drive=0.0, role="body", glide=60):
    d = S(role, "sub", g, off, f0=f0, f1=f1 if f1 else f0, glide_ms=glide, len_ms=len_ms, attack_ms=attack, decay_ms=decay, h2=h2)
    if h3:
        d["h3"] = h3
    if drive:
        d["drive"] = drive
    return d


def swell(g, f0, crest, tail, off=0.0, f1=None, h2=0.4, h3=0.0, role="body"):
    """low body that rises to its crest at off+crest and is gone tail ms later (sub: attack = decay = crest -> t*exp(-t/crest) peaks at crest)"""
    d = sub(g, f0, crest + tail, crest, crest, off=off, f1=f1, h2=h2, h3=h3, role=role, glide=max(60, crest))
    d["fade_out_ms"] = tail
    return d


def room(t60, wet=-15, pre=10):
    return {"t60_ms": t60, "wet_db": wet, "pre_ms": pre, "hpf": 400, "lpf": 5000}


SOUNDS = []
JIT = {"scope_in": {"pitch_pct": 1, "vol_db": 0.0}, "barrier_on": {"pitch_pct": 1, "vol_db": 0.5}, "ray_warn": {"pitch_pct": 0, "vol_db": 0.0}}   # 第 1 段の行のまま
N = json.load(open(NOTES, encoding="utf-8")) if os.path.isfile(NOTES) else {}


def snd(name, label, group, pri, target, lpf, len_ms, cands, jitter=None):
    n = N.get(name, {})
    SOUNDS.append({"name": name, "label": label, "group": group, "pri": pri, "target_lufs": target, "lpf_hz": lpf, "len_ms": len_ms,
                   "jitter": JIT.get(name, {"pitch_pct": 1, "vol_db": 0.3}), "variants": 1, "pick": n.get("pick", "A"), "cands": cands,
                   "pick_why": n.get("pick_why", ""), "open": n.get("open", "")})


EXC = {"gain": 0.7, "drive": 6.0, "hpf_hz": 2000}

# =====================================================================================================
# 技 4（光とエネルギー）
# =====================================================================================================
# ---------------- beam_repair（言葉 = 光・お手本 = 盾の展開 = 山 200〜400 ms）----------------
BLOOM = lambda g, d=0.55: L("top", "healing-spell-bloom", g, 0, dur=d)
snd("beam_repair", "リペアビーム（サポート Q）", "skill", 2, -22, 9000, 550, {
    "A": {"intent": "エネルギーの盾の録音の膨らみを芯に = 光が伸びて繋がる。低い胴（84 Hz）は頭から静かに入り 260 ms で山",
          "layers": [L("core", "energy-shield-collapse", -5.0, 95, lpf=5000),
                     swell(-5.0, 84, 250, 260, h2=0.6, h3=0.2),
                     BLOOM(0.0),
                     S("top", "ring", -16.0, 240, f=1320, ratios=[1.0, 1.5, 2.01, 3.02], decay_ms=180, len_ms=300)],
          "room": room(240), "bus": {"harm_db": -12, "len_ms": 550},
          "post": {"fade_in_ms": 30, "exciter": EXC}},
    "B": {"intent": "機体の電源の録音（低い電源の唸りが落ちる）を芯に = 機体から力が流れ出す。上に癒しの光と上がる唸り",
          "layers": [L("core", "hardware-mains-relay-power-off", -1.0, 60, lpf=3000, decay_ms=200, hold_ms=260),
                     swell(-11.0, 98, 220, 250, h2=0.25),
                     BLOOM(-2.0),
                     S("top", "whine", -15.0, 60, f0=660, f1=990, len_ms=430, curve=0.7, amp="flat", fade_in_ms=120, fade_out_ms=200)],
          "room": room(220), "bus": {"harm_db": -12, "len_ms": 550},
          "post": {"fade_in_ms": 30, "exciter": EXC}},
    "C": {"intent": "光が装甲に触れる録音（澄んだ中域の鳴り）を芯に = 繋がった瞬間の手応え。低い胴は盾の録音の低域 + 自作 110 Hz",
          "layers": [L("core", "bright-energy-impact-on-armor", -4.0, 170, fade_in_ms=70, decay_ms=160, hold_ms=120),
                     swell(-7.0, 110, 240, 250, f1=104, h2=0.4),
                     BLOOM(0.0),
                     L("body", "energy-shield-block", -9.0, 150, fade_in_ms=60, lpf=1200)],
          "room": room(240), "bus": {"harm_db": -12, "len_ms": 550},
          "post": {"fade_in_ms": 30, "exciter": EXC}},
})

# ---------------- beam_stun（言葉なし・前打ち 240 ms・お手本 = 盾の展開）----------------
TICK_S = lambda g: L("top", "radial-menu-detent-short-tick", g, 0, dur=0.06, macros={"pitchShift": -5})
RISE_S = lambda g: L("top", "capacitor-charge-up", g, 30, dur=0.21, macros={"pitchShift": 6}, fade_in_ms=170, fade_out_ms=12)
GRAB = lambda g: L("body", "tractor-beam-grab", g, 240, dur=0.21, macros={"pitchShift": 4})
snd("beam_stun", "スタンビーム（サポート E）", "skill", 2, -22, 8500, 450, {
    "A": {"intent": "電線の弧（アーク）の録音を芯に = 電気が走って掴む。頭の一打 → 充電の上がり → 240 ms で掴む + 92 Hz の胴",
          "layers": [TICK_S(3.0), RISE_S(-8.0),
                     L("core", "decommissioned-conduit-arc", -1.0, 238, dur=0.21, lpf=6500),
                     GRAB(-3.0),
                     swell(-3.0, 92, 65, 150, off=175, h2=0.45, h3=0.15)],
          "room": room(160), "bus": {"harm_db": -10, "len_ms": 450}, "post": {}},
    "B": {"intent": "エネルギーの盾が受け止める録音（低い胴つき）を芯に = 帯が相手を掴んだ重さ。電気の弾けは自作",
          "layers": [TICK_S(5.0),
                     S("top", "whine", -12.0, 30, f0=300, f1=1100, len_ms=210, curve=1.4, amp="up", fade_out_ms=12),
                     L("core", "energy-shield-block", -2.0, 238, trim_ms=[0, 215], fade_in_ms=6, fade_out_ms=60),
                     GRAB(-5.0),
                     S("top", "crackle", -12.0, 240, rate=500, band=[2500, 7500], decay_ms=70, len_ms=200),
                     swell(-5.0, 96, 65, 150, off=175, h2=0.4)],
          "room": room(160), "bus": {"harm_db": -10, "len_ms": 450}, "post": {}},
    "C": {"intent": "金属の締め具が噛む録音を芯に = 機械の腕が掴む（機体の金属）。上に短い金属の鳴り",
          "layers": [TICK_S(5.0), RISE_S(-8.0),
                     L("core", "tripod-leg-clamp-lock", -3.0, 238, trim_ms=[0, 215], fade_out_ms=60),
                     GRAB(-3.0),
                     S("top", "ring", -12.0, 240, f=960, decay_ms=70, len_ms=200),
                     swell(-7.0, 88, 65, 150, off=175, h2=0.5, h3=0.2)],
          "room": room(160), "bus": {"harm_db": -10, "len_ms": 450}, "post": {}},
})

# ---------------- scan（言葉 = 光・前打ち 200 ms・お手本 = 盾の展開）----------------
PING0 = lambda g: L("top", "hologram-scan-ping", g, 0, dur=0.12)
SPOOL_N = lambda g: L("top", "power-core-spool-up", g, 30, dur=0.17, macros={"pitchShift": 7}, fade_in_ms=140, fade_out_ms=12)
PING1 = lambda g: L("top", "hologram-scan-ping", g, 200, dur=0.3)
snd("scan", "リコンスキャン（オペレーター Q）", "skill", 2, -22, 8500, 500, {
    "A": {"intent": "レーダー卓の走査の録音（澄んだ鳴り）を芯に = 走査の波面が出る。低い胴（96 Hz）が床を広がる",
          "layers": [PING0(2.0), SPOOL_N(-6.0),
                     L("core", "radar-console-sweep-contacts", -5.0, 200, pitch_st=-12, fade_out_ms=60),
                     PING1(0.0),
                     swell(-4.0, 96, 90, 200, off=170, h2=0.5, h3=0.15)],
          "room": room(220), "bus": {"harm_db": -12, "len_ms": 500}, "post": {"fade_in_ms": 28}},
    "B": {"intent": "トンネルに響くエネルギーの録音（低い響き）を芯に = 波面が空間を渡る。上に走査の鳴り",
          "layers": [PING0(-1.0), SPOOL_N(-6.0),
                     L("core", "clipped-energy-shot-in-a-tunnel", -9.0, 150, trim_ms=[0, 350], lpf=1500, fade_in_ms=40, fade_out_ms=150),
                     PING1(0.0),
                     swell(-7.0, 90, 90, 200, off=170, h2=0.5)],
          "room": room(220), "bus": {"harm_db": -12, "len_ms": 500}, "post": {"fade_in_ms": 28}},
    "C": {"intent": "エネルギーの盾の録音（低い胴つきの澄んだ打ち）を芯に = 波面が床を打って出る。上に走査の鳴りと高い鳴り",
          "layers": [PING0(2.0), SPOOL_N(-6.0),
                     L("core", "energy-shield-block", -4.0, 195, trim_ms=[0, 300], fade_in_ms=12, fade_out_ms=120),
                     PING1(-1.0),
                     S("top", "ring", -14.0, 200, f=1760, ratios=[1.0, 1.5, 2.24], decay_ms=120, len_ms=280),
                     swell(-7.0, 100, 90, 200, off=170, h2=0.4)],
          "room": room(220), "bus": {"harm_db": -12, "len_ms": 500}, "post": {"fade_in_ms": 28}},
})

# ---------------- drone（言葉なし・お手本 = 盾の展開）----------------
BAY = lambda g: L("top", "survey-drone-bay-connects", g, 0, dur=0.5)
snd("drone", "追尾ドローン（オペレーター E）", "skill", 2, -22, 8500, 500, {
    "A": {"intent": "ドローンのモーターが入る録音を芯に = 小さな機影が起きて飛び出す。回転翼の録音の上がりと 112 Hz の胴",
          "layers": [BAY(-3.0),
                     L("top", "drone-motor-arms-click", 1.0, 0, trim_ms=[0, 70], fade_out_ms=20),
                     L("core", "drone-motor-arms-click", -1.0, 170, trim_ms=[90, 330], fade_in_ms=10, fade_out_ms=60),
                     L("top", "survey-quadcopter-vertical-launch", -8.0, 250, trim_ms=[850, 1100], fade_in_ms=40, fade_out_ms=150),
                     swell(-4.0, 112, 70, 150, off=215, f1=118, h2=0.4)],
          "room": room(200), "bus": {"harm_db": -10, "len_ms": 500}, "post": {}},
    "B": {"intent": "空気の発射機の録音を芯に = 筒から射出される「ボッ」。前に脚の機構の録音・低い胴は録音の中 + 108 Hz",
          "layers": [BAY(-5.0),
                     L("top", "drone-landing-gear-deploy", -5.0, 0, trim_ms=[0, 200], decay_ms=50, hold_ms=30, fade_out_ms=40),
                     L("core", "pneumatic-launcher-practice-report", 0.0, 268, lpf=6000, decay_ms=70, hold_ms=60, trim_ms=[0, 230]),
                     swell(-7.0, 108, 70, 150, off=205, h2=0.4)],
          "room": room(200), "bus": {"harm_db": -10, "len_ms": 500}, "post": {}},
    "C": {"intent": "装甲のハッチの掛け金の録音を芯に = 機体の腹が開いて出る（機体の金属）。ダクトファンの録音の上がりと 104 Hz の胴",
          "layers": [BAY(-4.0),
                     L("top", "armored-hatch-latch-dogs-engage", 0.0, 0, trim_ms=[0, 60], fade_out_ms=20),
                     L("core", "armored-hatch-latch-dogs-engage", -2.0, 240, trim_ms=[440, 640], fade_out_ms=60),
                     L("top", "ducted-fan-scout-lifts-into-transit", -9.0, 240, trim_ms=[100, 360], fade_in_ms=50, fade_out_ms=150),
                     swell(-4.0, 104, 70, 150, off=180, h2=0.45)],
          "room": room(200), "bus": {"harm_db": -10, "len_ms": 500}, "post": {}},
})

# =====================================================================================================
# 右クリック 5
# =====================================================================================================
# ---------------- scope_in（言葉なし・多く鳴る = 短く静かに）----------------
ZOOM = lambda g: L("top", "macro-zoom-in-focus", g, 0, dur=0.3)
snd("scope_in", "スコープ 入（アサルト右クリック）", "alt", 3, -23, 9000, 300, {
    "A": {"intent": "レンズの輪を回す録音を芯に = 光学が寄る手触り。低い胴は短い 118 Hz（構えの締まり）",
          "layers": [L("core", "lens-ring-short-focus-turn", -2.0, 0, trim_ms=[40, 300], lpf=5500, fade_out_ms=60),
                     ZOOM(0.0),
                     sub(-6.0, 118, 240, 50, 80, off=20, h2=0.35)],
          "room": room(140, -16), "bus": {"harm_db": -12, "len_ms": 300}, "post": {}, },
    "B": {"intent": "砲の俯仰モーターの録音を芯に = 機体の砲が構える（低い胴は録音の中）。終わりに焦点の輪の録音のカチ",
          "layers": [L("core", "armored-elevation-motor-free-play", 0.0, 0, trim_ms=[30, 290], fade_in_ms=10, fade_out_ms=90),
                     ZOOM(-6.0),
                     L("top", "prism-emitter-focus-ring-click", -8.0, 190, dur=0.1, lpf=7000),
                     sub(-14.0, 110, 240, 50, 80, off=20, h2=0.35)],
          "room": room(140, -16), "bus": {"harm_db": -12, "len_ms": 300}, "post": {}},
    "C": {"intent": "電動の折りたたみ機構の録音（澄んだサーボの唸り）を芯に = 精密な機構が寄る。終わりにレンズの留め具の録音",
          "layers": [L("core", "electric-mirror-folding", 0.0, 0, trim_ms=[20, 290], fade_out_ms=90),
                     ZOOM(-6.0),
                     L("top", "lens-hood-bayonet-click", -2.0, 170, trim_ms=[190, 320]),
                     sub(-3.0, 104, 240, 50, 80, off=20, h2=0.45)],
          "room": room(140, -16), "bus": {"harm_db": -12, "len_ms": 300}, "post": {}},
})

# ---------------- barrier_on（言葉なし・お手本 = 盾の展開）----------------
EDGE = lambda g: L("top", "glass-edge-match-cut", g, 0, dur=0.09)
FRAME = lambda g: L("top", "ceramic-shield-frame-connects", g, 0, dur=0.42)
snd("barrier_on", "バリア 入（ディフェンダー右クリック）", "alt", 3, -23, 9000, 420, {
    "A": {"intent": "エネルギーの盾が受け止める録音（低い胴つき）を芯に = 六角の板が立って張る。板の鳴りは自作・86 Hz の胴",
          "layers": [EDGE(3.0), FRAME(-3.0),
                     L("core", "energy-shield-block", -1.0, 262, trim_ms=[0, 160], fade_in_ms=6, fade_out_ms=50),
                     S("top", "ring", -12.0, 268, f=740, ratios=[1.0, 2.76, 5.4], decay_ms=90, len_ms=150),
                     swell(-3.0, 86, 65, 110, off=200, h2=0.5, h3=0.2)],
          "room": room(170), "bus": {"harm_db": -10, "len_ms": 420}, "post": {}},
    "B": {"intent": "金属の締め具が掛かる録音を芯に = 硬い板が金具ではまる（機体の金属）。板の鳴りは自作",
          "layers": [EDGE(2.0), FRAME(-3.0),
                     L("core", "tripod-leg-clamp-lock", 0.0, 265, trim_ms=[0, 155], fade_out_ms=50),
                     S("top", "ring", -10.0, 268, f=620, ratios=[1.0, 2.76, 5.4], decay_ms=80, len_ms=150),
                     swell(-4.0, 90, 65, 110, off=202, h2=0.5, h3=0.2)],
          "room": room(170), "bus": {"harm_db": -10, "len_ms": 420}, "post": {}},
    "C": {"intent": "重い金属の扉が閉まる録音（短く切る）を芯に = 板が重く立つ。上に電源の唸りの録音",
          "layers": [EDGE(2.0), FRAME(-4.0),
                     L("core", "heavy-metal-door-slam", 0.0, 262, trim_ms=[0, 158], decay_ms=55, hold_ms=50, lpf=3500),
                     L("top", "relay-panel-brownout-warning", -8.0, 268, trim_ms=[0, 150], fade_out_ms=80),
                     swell(-5.0, 84, 65, 110, off=200, h2=0.5, h3=0.2)],
          "room": room(170), "bus": {"harm_db": -10, "len_ms": 420}, "post": {}},
})

# ---------------- road（言葉 = 光・溜め 250 ms・前打ち 220 ms）----------------
PING_R = lambda g: L("top", "hologram-scan-ping", g, 0, dur=0.12, macros={"pitchShift": -3})
SPOOL_R = lambda g: L("top", "power-core-spool-up", g, 30, dur=0.19, macros={"pitchShift": 2}, fade_in_ms=45, fade_out_ms=12)
STRETCH = lambda g: S("top", "whine", g, 215, f0=880, f1=1760, len_ms=200, curve=0.8, amp="down", fade_in_ms=20, fade_out_ms=100)
snd("road", "マジックディメンション（サポート右クリック）", "alt", 3, -23, 6500, 420, {
    "A": {"intent": "門がひらく録音（第 1 段の芯）の膨らみの山を芯に = 光の道が開く。前へ伸びる上がる唸りと 96 Hz の胴",
          "layers": [PING_R(-5.0), SPOOL_R(-3.0),
                     L("core", "portal-unfold", 0.0, 215, trim_ms=[860, 990], fade_in_ms=30, fade_out_ms=85),
                     STRETCH(-6.0),
                     S("top", "ring", -13.0, 225, f=2640, ratios=[1.0, 1.5, 2.02], decay_ms=110, len_ms=180),
                     swell(-7.0, 96, 220, 90, off=30, h2=0.4)],
          "room": room(200), "bus": {"harm_db": -12, "len_ms": 420}, "post": {"fade_in_ms": 35}},
    "B": {"intent": "風が窓に立ち上がる録音を芯に = 追い風の道が吹き抜ける。上がる唸りと 92 Hz の胴",
          "layers": [PING_R(-5.0), SPOOL_R(-6.0),
                     L("core", "wind-rising-against-a-sash", -6.0, 50, trim_ms=[230, 550], fade_in_ms=190, fade_out_ms=110, lpf=2200),
                     STRETCH(-3.0),
                     swell(-7.0, 92, 220, 90, off=30, h2=0.4)],
          "room": room(200), "bus": {"harm_db": -12, "len_ms": 420}, "post": {"fade_in_ms": 35}},
    "C": {"intent": "エネルギーの盾の録音の膨らみを芯に = 光の帯が膨らんで伸びる。100 Hz の胴",
          "layers": [PING_R(-5.0), SPOOL_R(-3.0),
                     L("core", "energy-shield-collapse", 0.0, 60, trim_ms=[0, 300], lpf=4500, fade_out_ms=90),
                     STRETCH(-10.0),
                     swell(-7.0, 100, 220, 90, off=30, h2=0.4)],
          "room": room(200), "bus": {"harm_db": -12, "len_ms": 420}, "post": {"fade_in_ms": 35}},
})

# ---------------- fly_up（言葉 = 光・お手本 = ブースト = 山 ≤ 200 ms）----------------
DISCH_F = lambda g: L("top", "prism-repeater-clear-energy-discharge", g, 0, dur=0.32, macros={"pitchShift": 3})
SPOOL_F = lambda g: L("top", "power-core-spool-up", g, 0, dur=0.32, macros={"pitchShift": 5})
snd("fly_up", "飛ぶ（オペレーター右クリック 入）", "alt", 3, -23, 8500, 320, {
    "A": {"intent": "回転翼機が真上へ出る録音を芯に = 推進が立ち上がって浮く。少し上がる 94→110 Hz の胴",
          "layers": [L("core", "survey-quadcopter-vertical-launch", -8.0, 0, trim_ms=[880, 1200], fade_in_ms=30, fade_out_ms=120),
                     DISCH_F(0.0), SPOOL_F(-12.0),
                     S("top", "whine", -6.0, 0, f0=330, f1=660, len_ms=300, curve=0.8, amp="flat", fade_in_ms=30, fade_out_ms=120),
                     sub(-2.0, 94, 300, 35, 150, f1=110, glide=120, h2=0.4)],
          "room": room(170), "bus": {"harm_db": -12, "len_ms": 320}, "post": {"fade_in_ms": 20}},
    "B": {"intent": "小さなロケットの点火の録音（低い胴つき）を芯に = 噴いて持ち上がる。上がる唸りは自作",
          "layers": [L("core", "arcade-missile-compact-ignition-snap", -8.0, 0, trim_ms=[0, 320], lpf=1600, fade_in_ms=18, decay_ms=110, hold_ms=40),
                     DISCH_F(0.0),
                     S("top", "whine", -3.0, 0, f0=260, f1=780, len_ms=300, curve=0.8, amp="flat", fade_in_ms=30, fade_out_ms=120),
                     sub(-2.0, 98, 300, 35, 150, f1=112, glide=120, h2=0.4)],
          "room": room(170), "bus": {"harm_db": -12, "len_ms": 320}, "post": {"fade_in_ms": 20}},
    "C": {"intent": "砲の俯仰モーターの録音（澄んだモーターの唸り）を芯に = 機体のモーターが唸って持ち上げる。100→116 Hz の胴",
          "layers": [L("core", "armored-elevation-motor-free-play", -6.0, 0, trim_ms=[40, 360], pitch_st=3, fade_in_ms=20, fade_out_ms=120),
                     DISCH_F(0.0), SPOOL_F(-12.0),
                     S("top", "whine", -6.0, 0, f0=392, f1=588, len_ms=300, curve=1.0, amp="flat", fade_in_ms=30, fade_out_ms=120),
                     sub(-5.0, 100, 300, 35, 150, f1=116, glide=120, h2=0.4)],
          "room": room(170), "bus": {"harm_db": -12, "len_ms": 320}, "post": {"fade_in_ms": 20}},
})

# ---------------- cloak_on（言葉なし・前打ち 230 ms・お手本 = 盾の展開）----------------
TICK = lambda g: L("top", "settings-focus-felt-tick", g, 0, dur=0.055, macros={"pitchShift": 3})
DISS = lambda g: L("top", "thin-shield-dissolve", g, 230, dur=0.17)
snd("cloak_on", "透明 入（ジャマー右クリック）", "alt", 3, -23, 10500, 400, {
    "A": {"intent": "エネルギーの盾が崩れる録音を芯に = 体の光がほどける。頭の一打 → 吸い上げ → 230 ms で溶ける + 溶ける時の短い胴（112→104 Hz）",
          "layers": [TICK(3.0),
                     L("top", "silk-title-rise", -15.0, 30, dur=0.2, fade_in_ms=150, fade_out_ms=20),
                     L("core", "energy-shield-collapse", -2.0, 196, trim_ms=[150, 400], fade_in_ms=35, fade_out_ms=120, lpf=5000),
                     DISS(-4.0),
                     S("top", "crackle", -8.0, 228, rate=900, band=[4000, 9500], decay_ms=110, len_ms=170),
                     swell(-3.0, 112, 60, 110, off=172, f1=104, h2=0.5, h3=0.2)],
          "room": room(180, -15, 8), "bus": {"harm_db": -12, "len_ms": 400}, "post": {}},
    "B": {"intent": "電源が落ちる録音（刃の非常停止）を芯に = 機体の灯が消えて姿が消える。低い胴は自作の短い膨らみ（108 Hz）",
          "layers": [TICK(3.0),
                     L("top", "silk-title-rise", -15.0, 30, dur=0.2, fade_in_ms=150, fade_out_ms=20),
                     L("core", "fictional-arc-blade-emergency-power-down", -1.0, 180, pitch_st=7, trim_ms=[280, 620], hpf=500, fade_in_ms=40, fade_out_ms=120),
                     DISS(-5.0),
                     swell(-4.0, 108, 60, 110, off=172, h2=0.5, h3=0.2),
                     S("top", "crackle", -8.0, 228, rate=900, band=[4000, 9500], decay_ms=110, len_ms=170)],
          "room": room(180, -15, 8), "bus": {"harm_db": -8, "len_ms": 400}, "post": {}},
    "C": {"intent": "気密が抜ける空気の録音を芯に = 姿が空気に吸われる。低い胴は自作の短いうねり（116→106 Hz）",
          "layers": [TICK(3.0),
                     L("core", "habitat-airlock-pressure-equalize", -3.0, 188, trim_ms=[110, 330], lpf=4500, hpf=300, fade_in_ms=35, fade_out_ms=120),
                     DISS(-4.0),
                     swell(-2.0, 116, 60, 110, off=172, f1=106, h2=0.55, h3=0.2),
                     S("top", "whine", -16.0, 40, f0=420, f1=1500, len_ms=200, curve=1.6, amp="up", fade_out_ms=15)],
          "room": room(180, -15, 8), "bus": {"harm_db": -8, "len_ms": 400}, "post": {}},
})

# =====================================================================================================
# 育つ・包む奥の手 3（大事な音 = 真の最大 −1 dBTP まで）
# =====================================================================================================
# ---------------- ray_warn（溜め 1.5 秒 = 上り坂・頭に一打）----------------
RAMP = {"ramp": True, "ramp_start_db": -22, "ramp_curve": 2.2, "harsh_cut_db": 4, "ramp_onset_ms": 80, "ramp_onset_db": -7,
        "shape_db": [[0, 0], [1360, 0], [1420, -5], [1520, -5]]}
CAP = lambda g: L("top", "capacitor-charge-up", g, 0, pitch_st=-2.4, fade_out_ms=20)   # 1.29 秒 → 1.48 秒（速さで伸ばす = 第 1 段の fitSec の代わり）
snd("ray_warn", "サテライトレイ 前触れ（オペレーター F）", "ult", 1, -17, 7500, 1480, {
    "A": {"intent": "電気モーターが加速する録音を芯に = 砲が力を溜める。低い胴は 52→104 Hz の上がる唸り（脈つき）・終わりへ弾け",
          "layers": [L("core", "electric-delivery-van-traffic-light-pullaway", -3.0, 0, trim_ms=[350, 1830], fade_out_ms=20),
                     CAP(0.0),
                     S("body", "whine", -7.0, 0, f0=52, f1=104, len_ms=1480, curve=1.3, trem_hz=7, trem_depth=0.35, amp="up", fade_out_ms=20),
                     S("top", "crackle", -15.0, 800, rate=120, band=[2500, 6500], decay_ms=3000, len_ms=680, fade_in_ms=300, fade_out_ms=20)],
          "bus": {"harm_db": -10, "len_ms": 1480}, "post": dict(RAMP)},
    "B": {"intent": "タービンが回り出す録音を芯に = 上空の砲が回り出す。低い胴は動かない 62 Hz（倍音つき）= 腹に居続ける",
          "layers": [L("core", "interceptor-turbofan-turbine-spool-to-takeoff", -3.0, 0, trim_ms=[0, 1480], fade_out_ms=20),
                     CAP(0.0),
                     sub(-8.0, 62, 1480, 1300, 6000, h2=0.6, h3=0.3),
                     S("top", "crackle", -14.0, 700, rate=140, band=[2500, 6500], decay_ms=3000, len_ms=780, fade_in_ms=300, fade_out_ms=20)],
          "bus": {"harm_db": -10, "len_ms": 1480}, "post": dict(RAMP)},
    "C": {"intent": "回転翼が立ち上がる録音（低い鼓動）を芯に = 空から迫る圧。低い胴は 70→105 Hz の上がる唸り",
          "layers": [L("core", "rescue-helicopter-collective-up-to-hover", -2.0, 0, trim_ms=[900, 2380], fade_out_ms=20),
                     CAP(-1.0),
                     S("body", "whine", -9.0, 0, f0=70, f1=105, len_ms=1480, curve=1.2, amp="up", fade_out_ms=20)],
          "bus": {"harm_db": -10, "len_ms": 1480}, "post": dict(RAMP)},
})

# ---------------- recovery_field（言葉 = 光・お手本 = 大技 = 山 ≤ 250 ms）----------------
HUM = lambda g: L("body", "energy-blade-hum-loop", g, 0, dur=0.95, macros={"pitchShift": 7}, fade_in_ms=50, fade_out_ms=150)
snd("recovery_field", "リカバリーフィールド（サポート F）", "ult", 1, -16, 8500, 950, {
    "A": {"intent": "盾が過負荷で膨らむ録音（低く豊かな膨らみ）を芯に = 床の輪が開き光が上がる。低い胴は 66 Hz の膨らみ",
          "layers": [L("core", "energy-shield-overload-collapse", 0.0, 0, trim_ms=[130, 1080], fade_in_ms=40, fade_out_ms=250),
                     HUM(-8.0),
                     BLOOM(-6.0, 0.6),
                     sub(0.5, 66, 900, 150, 330, h2=0.5, h3=0.15)],
          "room": room(320, -14, 12), "bus": {"harm_db": -10, "drive": 0.4, "len_ms": 950},
          "post": {"fade_in_ms": 30, "exciter": EXC}},
    "B": {"intent": "トンネルに響くエネルギーの録音（低い包む響き）を芯に = 場が辺りを包む。上に温かい和音の鳴り（自作）",
          "layers": [L("core", "clipped-energy-shot-in-a-tunnel", -9.0, 0, trim_ms=[0, 950], lpf=1800, fade_in_ms=40, fade_out_ms=250),
                     HUM(-8.0),
                     BLOOM(-2.0, 0.6),
                     S("top", "ring", -7.0, 60, f=392, ratios=[1.0, 1.5, 2.0, 2.52, 3.0], decay_ms=420, len_ms=850),
                     sub(-1.0, 72, 900, 140, 300, h2=0.45)],
          "room": room(340, -14, 12), "bus": {"harm_db": -10, "drive": 0.4, "len_ms": 950},
          "post": {"fade_in_ms": 30, "exciter": EXC}},
    "C": {"intent": "機体の電源の低い唸りの録音を芯に = 機体が場を張る。上に電源の揺らぎの録音と癒しの光",
          "layers": [L("core", "hardware-mains-relay-power-off", 0.0, 0, trim_ms=[90, 1040], fade_in_ms=40, fade_out_ms=250),
                     HUM(-15.0),
                     BLOOM(-2.0, 0.6),
                     L("top", "relay-panel-brownout-warning", -11.0, 40, fade_in_ms=80, fade_out_ms=200),
                     sub(-5.0, 60, 900, 150, 320, h2=0.5)],
          "room": room(320, -14, 12), "bus": {"harm_db": -10, "drive": 0.4, "len_ms": 950},
          "post": {"fade_in_ms": 30, "exciter": EXC}},
})

# ---------------- mirage（言葉 = 光・お手本 = 大技 = 山 ≤ 250 ms）----------------
DISCH_M = lambda g: L("top", "prism-repeater-clear-energy-discharge", g, 0, dur=0.3, macros={"pitchShift": 5})
FLUT = lambda g: S("top", "whine", g, 40, f0=740, f1=1480, len_ms=900, curve=0.6, trem_hz=9, trem_depth=0.6, amp="down", fade_in_ms=40, fade_out_ms=200)
snd("mirage", "ミラージュ（ジャマー F）", "ult", 1, -16, 8500, 1000, {
    "A": {"intent": "門がひらく録音（第 1 段の芯）を速めて芯に = 像が扇に開く。揺らぐ上がる唸りと 80 Hz の膨らみ",
          "layers": [L("core", "portal-unfold", -2.0, 0, pitch_st=9, fade_out_ms=200),
                     DISCH_M(0.0), FLUT(-12.0),
                     sub(-2.0, 80, 950, 90, 330, h2=0.5, h3=0.2)],
          "room": room(360, -14, 12), "bus": {"harm_db": -10, "drive": 0.4, "len_ms": 1000}, "post": {"limit_max_db": 8, "shape_db": [[0, 0], [350, 0], [1000, -6]]}},
    "B": {"intent": "盾が過負荷で膨らんで崩れる録音を芯に = 本体の殻が膨らんで消える。揺らぐ唸りと 76 Hz の膨らみ",
          "layers": [L("core", "energy-shield-overload-collapse", -3.0, 0, trim_ms=[130, 1130], fade_in_ms=30, fade_out_ms=250),
                     DISCH_M(-2.0), FLUT(-8.0),
                     sub(-4.0, 76, 950, 90, 330, h2=0.45, h3=0.15)],
          "room": room(360, -14, 12), "bus": {"harm_db": -10, "drive": 0.4, "len_ms": 1000}, "post": {"limit_max_db": 8, "shape_db": [[0, 0], [350, 0], [1000, -6]]}},
    "C": {"intent": "障壁の電源が落ちる録音（低く沈む）を芯に = 本体が消える。6 体の像 = 少しずつ高くなる 6 つの澄んだ鳴り（自作）",
          "layers": [L("core", "sci-fi-barricade-power-loss", -2.0, 0, trim_ms=[0, 1000], lpf=2500, fade_out_ms=250),
                     DISCH_M(-2.0)]
                    + [S("top", "ring", -9.0, 60 + 55 * i, f=round(1180 * (1.06 ** i)), ratios=[1.0, 2.4, 3.9], decay_ms=220, len_ms=480) for i in range(6)]
                    + [sub(-5.0, 84, 950, 90, 330, h2=0.45, h3=0.15)],
          "room": room(360, -14, 12), "bus": {"harm_db": -10, "drive": 0.4, "len_ms": 1000}, "post": {"limit_max_db": 8, "shape_db": [[0, 0], [350, 0], [1000, -6]]}},
})

os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump({"doc": "音の第 2 段・群 energy（光とエネルギーの技 4・右クリック 5・育つ奥の手 3）の設計の断片。書いた役 = 設計役（energy）。出来事と時刻は第 1 段（cc_sfx_specs.json）の行のまま",
           "sounds": SOUNDS}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("wrote", OUT, len(SOUNDS))
