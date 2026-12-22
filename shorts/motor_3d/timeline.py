import json,re,difflib
M=json.load(open('manifest.json')); U={u['id']:u for u in M['utterances']}; RATE=1.12  # same atempo goes to jobs/mux voice_af
for u in U.values(): u['words']=[[w,a/RATE,b/RATE] for w,a,b in u['words']]
nz=lambda w:re.sub(r'[^а-яa-z0-9]','',w.lower().replace('ё','е'))
gap={'m1':.25,'m2':.30,'m3':.28,'m4':.42,'m5':.28,'m6':.42,'m7':.30,'m8':.38}
W={}; at={}; t=0.; subs=[]
for i in range(1,9):
    k=f'm{i}'; u=U[k]; A=u['words']; tok=u['text'].replace('...','…').split(); a=[nz(x) for x in tok]; b=[nz(x[0]) for x in A]
    lead=A[0][1]; t=(t+gap[k]) if i>1 else gap[k]; at[k]=round(max(0,t-lead),3); T=[None]*len(tok)
    for tag,i1,i2,j1,j2 in difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes():
        if tag=='equal':
            for x,y in zip(range(i1,i2),range(j1,j2)): T[x]=[A[y][1],A[y][2]]
        elif i2>i1 and j2>j1:
            s,e=A[j1][1],A[j2-1][2]
            for n,x in enumerate(range(i1,i2)): T[x]=[s+(e-s)*n/(i2-i1),s+(e-s)*(n+1)/(i2-i1)]
    for x in range(len(T)):
        if T[x] is None: p=T[x-1][1] if x else lead; T[x]=[p,p+.12]
    W[k]=[[w,round(at[k]+q[0],2),round(at[k]+q[1],2)] for w,q in zip(tok,T)]; t=W[k][-1][2]
    ch=[];cur=[]
    for w in W[k]:
        cur.append(w)
        if w[0][-1] in '.!:?…' or len(w[0])>2 and len(' '.join(c[0] for c in cur))>=19: ch.append(cur);cur=[]
    if cur: ch.append(cur)
    c2=[]
    for c in ch:
        if c2 and len(c)==1 and len(c[0][0])<8 and c2[-1][-1][0][-1] not in '.!:?…' and len(' '.join(x[0] for x in c2[-1]))<26: c2[-1]+=c
        else: c2.append(c)
    for n,c in enumerate(c2): subs.append(dict(a=c[0][1],b=c2[n+1][0][1] if n+1<len(c2) else W[k][-1][2]+.25,w=[[x[0],x[1]] for x in c]))
for a,b in zip(subs,subs[1:]): a['b']=min(a['b'],b['a'])
def f(k,w,n=0,e=0):
    c=[x for x in W[k] if nz(x[0]).startswith(w)]; assert c,(k,w); return c[n][1+e]
END=round(W['m8'][-1][2]+1.15,2); N=int(END*30); END=N/30
C=[(0,0),(4.0,f('m2','разбер')),(7.1,f('m2','внизу')),(8.45,f('m2','шатун')),(9.25,f('m2','четыре')),(10.5,f('m3','сверху')),(11.4,f('m3','шестн')),(12.35,f('m3','свеч')),(12.95,f('m3','два')),(13.9,f('m3','а')),(15.2,f('m3','режем')),(16.35,f('m3','пополам',0,1)+.1),(17.45,f('m4','первый')),(18.4,f('m4','поршень')+.1),(21.55,W['m4'][-1][2]),(21.8,f('m5','второй')),(23.0,f('m5','поршень')+.2),(25.2,f('m5','и')),(26.2,f('m5','искра')),(26.74,f('m6','бах')),(28.0,f('m6','только')),(30.5,W['m6'][-1][2]),(30.75,f('m7','четвер')),(34.35,f('m7','новой',0,1)),(34.55,f('m7','цилиндр')-.08),(36.5,f('m7','один')),(37.0,f('m7','три')),(37.5,f('m7','четыре')),(38.05,f('m7','два')),(38.8,f('m8','поэтому')),(40.15,f('m8','ровно',0,1)+.12),(40.4,f('m8','спасибо')),(42.4,f('m8','ставь')),(45,END)]
o=[];n=[]
for a,b in C:
    if n and b<=n[-1]+.04: print('squeeze',a,b); b=n[-1]+.04
    o.append(a);n.append(round(b,3))
from scipy.interpolate import PchipInterpolator
g=[i/20 for i in range(int(END*20)+1)]+[END]; g=sorted(set(g)); q=PchipInterpolator(n,o)(g); json.dump(dict(n=[round(x,3) for x in g],o=[round(float(x),4) for x in q]),open('web/warp.json','w')); json.dump(subs,open('web/subs.json','w'),ensure_ascii=False)
json.dump(dict(at=at,N=N,W=W),open('tl.json','w'),ensure_ascii=False)
import numpy as np
cost=lambda x: 3.2 if x<4.4 or x>40.15 else 2.6 if x<16.4 else 1.05 if x<34.5 else 1.9
c=np.cumsum([cost(np.interp(i/30,n,o)) for i in range(N)]); K=36; e=[0]+[int(np.searchsorted(c,c[-1]*k/K)) for k in range(1,K)]+[N]
json.dump([[a,b] for a,b in zip(e,e[1:])],open('chunks.json','w'))
print('END',END,'N',N); print(at); print([(a,b,round((b-n[max(0,i-1)])/max(.01,a-o[max(0,i-1)]),2)) for i,(a,b) in enumerate(zip(o,n))]); print([' '.join(x[0] for x in s['w']) for s in subs]); print([b-a for a,b in zip(e,e[1:])])
