"""How the game orders the pieces of its sprites: read from its table in work memory ($065D), for tools beside port/src/widescreen.c (ByOrder).
     STEADY=1 python3 tools/sprite_order.py START GAME_FRAMES      (WSL, Snes9x only, about 10 s a stage)
rank_ok: by height; same: pieces of one object, the first in front; tie_last: of two objects with the same rank the later one in the chain in front. 2026-12-31: always so."""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rules_off import *
g=Ref(god=True); held=json.load(open(g.path('whole_walk.s9x.json'))); rom=open(ROM,'rb').read(); rom=rom[len(rom)%1024:]
base,length=int(sys.argv[1]),int(sys.argv[2]); where=None; st=dict(same=0,tie_first=0,tie_last=0,other=0,frames=0); show=[]
s16=lambda v:(v&0xffff)-65536*((v&0xffff)>32767)
def pieces(m):
    W=lambda a:int(m[a])|int(m[a+1])<<8
    def R(b,a):
        a&=0xffff; return int(m[(b-0x7e)<<16|a]) if b in(0x7e,0x7f) else int(m[a]) if not b&0x40 and a<0x8000 else rom[((b&0x3f)<<16|a)%len(rom)]
    cx,cy,out=W(0x540)-16,W(0x544)-16,[]
    a=0x10300
    for k in range(128):
        if W(a)&0x8000: break
        out.append((1,-1,k,s16(W(a+2)-cx)-16,s16(W(a)-cy)-17,W(a+4))); a+=8
    o,n=W(0x87f),0
    while o and o<0x2000 and n<256:
        fl,look,rank,b,pic=W(o+4),W(o+8),W(o+6),int(m[o+12]),W(0x10012+o)
        if not fl&0x4000 and pic and not fl&0x8000 and not(W(0x1002e+o) and (o==W(0x649) or fl&0x20) and not m[0x30]&1):
            x,y=s16(W(o)-W(o+0x10)-cx),s16(W(o+2)-W(o+0x12)-cy); down=s16(W(o+2)-W(0x544)); od=2+(0 if rank&0x8000 else 0x1fe if rank&0x4000 else (255-min(max(down,0),255))*2)
            for k in range(R(b,pic)):
                p=pic+1+7*k; px,py=x+R(b,p+(2 if look&0x4000 else 1)),y+R(b,p+(4 if look&0x8000 else 3))
                if 0<=py<0xf0 and 0<=px<0x110: out.append((od,n,k,px-16,py-17,(R(b,p+5)|R(b,p+6)<<8)^look))
        o=W(o+0x2c); n+=1
    return out
def each(n,f):
    global where
    if (n-base)%7: return
    m=g.r.wram(); m=np.frombuffer(m,'u1'); L=pieces(m)
    if len(L)<20: return
    key=lambda p:bytes((p[3]&255,p[4]&255,p[5]&255,p[5]>>8&255)); ks=[key(p) for p in L]
    if where is None:
        raw=m[:0x2000].tobytes(); best=(0,0)
        for a in range(0,0x2000-512): 
            e=raw[a:a+4]
            if e in ks:
                t={raw[a+4*i:a+4*i+4] for i in range(len(L))}; c=len(t&set(ks)); best=max(best,(c,-a))
        if best[0]>=len(set(ks))*.8: where=-best[1]; print('table in work memory at',hex(where),best[0],'of',len(set(ks)))
        else: return
    t=[m[where+4*i:where+4*i+4].tobytes() for i in range(128)]; pos={}
    for i,e in enumerate(t): pos.setdefault(e,i)
    st['frames']+=1
    P=[(pos[k],p) for k,p in zip(ks,L) if k in pos and ks.count(k)==1]
    for i,(a,p) in enumerate(P):
        for b,q in P[i+1:]:
            if p[1]==q[1]: st['same']+=((a<b)==(p[2]<q[2])); st['other']+=((a<b)!=(p[2]<q[2]))
            elif p[0]==q[0]: st['tie_first' if (a<b)==(p[1]<q[1]) else 'tie_last']+=1
            else:
                good=(a<b)==(p[0]<q[0]); st['rank_ok' if good else 'rank_bad']=st.get('rank_ok' if good else 'rank_bad',0)+1
walk(g,held,base,length,each=each,step=10**7); print(base,st)
