# -*- coding: utf-8 -*-
"""形 A の加速パネルの測りのまとめ: 踏んだ所（サーバーの [CC-PANFOE]）ごとに、前 0.3 秒〜後 1.6 秒の手元の戻し（[CC-NETCAUSE] 戻し）を並べる。使い方: pan_sum.py <置き場>…"""
import io,re,sys
for d in sys.argv[1:]:
    sv=io.open(d+"/server.log",encoding="utf-8",errors="replace").read().split("\n"); cl=io.open(d+"/client.log",encoding="utf-8",errors="replace").read().split("\n")
    st=[]
    for l in sv:
        m=re.search(r"\[CC-PANFOE\] t=([0-9.]+) .*?(加速が始まった|満へ戻った)（盤面 (-?[0-9.]+), (-?[0-9.]+)・前向きの速さ (-?[0-9.]+)",l)
        if m: st.append((float(m[1]),m[2],float(m[3]),float(m[4]),float(m[5])))
    co=[]
    for l in cl:
        if "CC-NETCAUSE] 戻し" in l:
            t=float(re.search(r" t=([0-9.]+)",l)[1]); c=float(re.search(r"cm=([0-9.]+)",l)[1]); k=re.search(r"札=(\S+)",l)[1]; co.append((t,c,k))
    hi=[l for l in cl if "長いフレーム " in l and re.search(r"長いフレーム \d+: ",l)]
    ty="型 "+("1" if any("CCMoveKind 1" in l for l in cl[:200]) else "0")
    used=set(); print("==",d.split("/")[-1],ty,"・手元の戻し",len(co),"・最大 %.1f cm"%max([c for _,c,_ in co] or [0]),"・30 cm 超",sum(c>30 for _,c,_ in co),"・手元の長いフレーム",len(hi))
    for i,(t,w,x,y,v) in enumerate(st):
        near=[(a,c,k) for a,c,k in co if t-0.3<=a<=t+1.6]; used|=set(near)
        print("  t=%6.2f %s 速さ %5.1f m/s（盤面 %.1f, %.1f）: 前 0.3〜後 1.6 秒の戻し %d 回・最大 %.1f cm %s"%(t,w,v,x,y,len(near),max([c for _,c,_ in near] or [0]),"・".join(sorted(set(k for _,_,k in near)))))
    rest=[z for z in co if z not in used]
    print("  踏んだ所と関係のない戻し:",("・".join("t=%.2f %.1f cm %s"%z for z in rest) or "無い"))
