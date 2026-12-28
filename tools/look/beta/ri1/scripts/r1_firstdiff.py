# -*- coding: utf-8 -*-
"""同じ種の 2 本の server.log を頭から比べ、時刻の頭（[年月日-時刻:ミリ秒][フレーム]）と実時間・メモリ・置き場の字を除いた最初の違いと、その前後の [CC-PANFOE] を出す。"""
import io,re,sys
A,B=sys.argv[1],sys.argv[2]
hd=re.compile(r"^\[[0-9.\-:]+\]\[[ 0-9]+\]")
drop=re.compile(r"CC-CLKRAW|ms\b.*(実時間|平均)|\[PERF|CC-PERF|CC-WPERF|CC-HITCH|MiB|MB|LogStreaming|LogNet|LogInit|LogConfig|LogWindows|LogPakFile|LogPackageName|LogAssetRegistry|LogShader|LogMaterial|LogRender|LogAudio|LogSlate|LogD3D|LogRHI|LogCsv|LogMemory|LogContentStreaming|LogConsoleManager|LogTargetPlatform|LogTelemetry|LogDerivedData|LogVirtual|CC-BATCH|起動|フレーム|fps")
tm=re.compile(r"t=\s*(-?[0-9.]+)")
def rd(p):
    o=[]
    for l in io.open(p,encoding="utf-8",errors="replace"):
        l=l.rstrip("\r\n"); m=hd.match(l)
        if not m: continue
        x=l[m.end():]
        if "LogTemp" not in x or drop.search(x): continue
        if not re.search(r"\[CC-[A-Z0-9-]+\] t=", x): continue   # 試合の時刻を持つ行だけ（実時間の間隔で出る行は、同じ試合でも並びが揺れる）
        o.append(x)
    return o
a,b=rd(A),rd(B)
print("行",len(a),len(b))
pf=[x for x in b if "CC-PANFOE" in x]
print("B の [CC-PANFOE] の頭 3 行:"); [print("  ",x[:330]) for x in pf[:3]]
print("A の [CC-PANFOE] の行",sum("CC-PANFOE" in x for x in a))
i=0
while i<min(len(a),len(b)) and a[i]==b[i]: i+=1
print("最初の違い = %d 行目"%i)
def last_t(L,i):
    for k in range(i,-1,-1):
        m=tm.search(L[k])
        if m: return m.group(1)
print("その直前の試合の時刻 t =",last_t(a,i-1))
for k in range(i-1,min(i+4,len(a),len(b))):
    print(" A",a[k][:300]); print(" B",b[k][:300])
