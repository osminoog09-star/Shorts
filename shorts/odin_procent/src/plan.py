import json,sys,os,re,math
LN=[l for l in json.load(open('/home/claude/shorts/shorts/odin_procent/lines.json')) if l['id']!='l09']
CH=dict(l01=["ОДИН ПРОЦЕНТ!","НИКОМУ|НЕ ДЫШАТЬ!"],l02=["РЕБЯТА!","МАМА ЗВОНИТ!"],l03=["НЕ БРАТЬ!","МЫ СДОХНЕМ!"],l04=["НЕ ВОЗЬМЁМ —","ОНА ПРИЕДЕТ!"],l05=["ДОСТУПНО","ВАЖНОЕ","ОБНОВЛЕНИЕ."],
 l06=["КАКОЕ","ОБНОВЛЕНИЕ?!","СЯДЬ!"],l07=["КТО СОЖРАЛ","ВЕСЬ ЗАРЯД?!"],l08=["А ЧЕГО","СРАЗУ Я?","Я ПРОСТО СВЕЧУ!"],l09=["И ДАВНО","ТЫ СВЕТИШЬ?"],l10=["С УТРА.","В КАРМАНЕ."],l11=["ОН ВЗЯЛ ТРУБКУ."],
 l12=["СЫНОЧЕК,","Я НА МИНУТОЧКУ!"],l13=["ТЫ ПОМНИШЬ","ТЁТЮ ГАЛЮ?"],l14=["ТЁТЮ ГАЛЮ","МЫ НЕ ПОТЯНЕМ!"],l15=["А Я","ЕЩЁ ГОРЮ!"],l16=["АЛЛО?","АЛЛО?!","ВСЁ,","Я ВЫЕЗЖАЮ!"])
CH['l01']=["ОДИН ПРОЦЕНТ!","НИКОМУ","НЕ ДЫШАТЬ!"]
fake=not os.path.exists('takes.json')
TK={} if fake else {(r['id'],r['take']):r for r in json.load(open('takes.json'))}
PICK=json.load(open('pick.json')) if os.path.exists('pick.json') else {}
def line(l):
    if fake:
        n=len(l['text'])/15+.15; w=l['text'].replace('— ','').split(); tot=sum(len(x) for x in w); a=.05; ww=[]
        for x in w: d=(n-.1)*len(x)/tot; ww.append([x,a,a+d]); a+=d
        env=[abs(math.sin(i*.55))*.12+.01 for i in range(int(n*30))]
        return dict(id=l['id'],voice=l['voice'],a=0,b=n,rate=1.0,words=ww,env=env,take=0)
    r=TK[(l['id'],PICK.get(l['id'],{}).get('take',0))]; p=PICK.get(l['id'],{}); rate=p.get('rate',1.0)
    r['words']=[['один процент',r['words'][0][1],r['words'][1][2]]]+r['words'][2:] if l['id']=='l01' else r['words']; e=r['env']; pk=max(e); on=[i for i,x in enumerate(e) if x>pk*.045]; a=max(0,on[0]/30-.05) if 'a' not in p else p['a']; b=min(r['dur'],(on[-1]+1)/30+.09) if 'b' not in p else p['b']
    cu=p.get('cut'); g=(cu[1]-cu[0]) if cu else 0; mp=lambda x:(x if not cu or x<=cu[0] else max(cu[0],x-g)); un=lambda x:(x if not cu or x<cu[0] else x+g)
    words=[[w,(max(mp(s),a)-a)/rate,(min(mp(t),b-g)-a)/rate] for w,s,t in r['words'] if t>a+.05 and s<b-.05]
    b2=b-g; N=int((b2-a)/rate*30)+1; env=[e[min(len(e)-1,int(un(a+i/30*rate)*30))] for i in range(N)]
    return dict(id=l['id'],voice=l['voice'],a=round(a,3),b=round(b,3),rate=rate,words=words,env=env,take=r['take'],cut=cu,len=round((b2-a)/rate,3))
R={l['id']:line(l) for l in LN}
for r in R.values():
    r.setdefault('len',(r['b']-r['a'])/r['rate']); q=sorted(r['env']); r['pk']=q[int(len(q)*.93)]
def wt(i,sub,frac):
    for w in R[i]['words']:
        if sub in w[0].lower().replace('ё','е'): return R[i]['start']+w[1]
    return R[i]['start']+R[i]['len']*frac
t=0; shots=[]; 
def say(i,gap=0):
    global t; R[i]['start']=round(t+gap,3); t=R[i]['start']+R[i]['len']
def sh(a,b,f): shots.append([round(a,3),round(b,3),f])
cut=PICK.get('cut',{})
def at(i,sub,fr): return R[i]['start']+cut[i] if i in cut else wt(i,sub,fr)-.04
say('l01',.0); c1=at('l01','не',.7); sh(0,c1,'s_hook'); e=t+.10; sh(c1,e,'s_hold')
t=e; say('l02',.04); c=at('l02','мам',.45); sh(e,c,'s_nav1'); e=t+.32; sh(c,e,'s_call')
t=e; say('l03',.0); e=t+.05; sh(R['l03']['start'],e,'s_bat_no')
t=e; say('l04',.02); c=at('l04','она',.5); sh(e,c,'s_nav2'); e=t+.22; sh(c,e,'s_moms')
t=e; u0=e; say('l05',.22); e=t+.06; sh(u0,e,'s_upd'); upd=e-u0
t=e; say('l06',.0); R['l06']['hit']=at('l06','сяд',.7)-R['l06']['start']+.04; e=t+.22; sh(R['l06']['start'],e,'s_sit')
t=e; say('l07',.02); e=t+.12; sh(R['l07']['start']-.02,e,'s_who')
t=e; say('l08',.08); e=t+.10; sh(R['l08']['start']-.08,e,'s_torch')
t=e; say('l10',.16); c=at('l10','карман',.5)-.10; sh(e,c,'s_two'); e=t+.5; sh(c,e,'s_pocket')
t=e; say('l11',.04); e=t+.12; sh(R['l11']['start']-.04,e,'s_took')
t=e; say('l12',.08); e=t+.08; sh(R['l12']['start']-.08,e,'s_mom1'); sc=e; e+=.62; sh(sc,e,'s_scream')
t=e; say('l13',.04); e=t+.12; sh(R['l13']['start']-.04,e,'s_mom2')
t=e; say('l14',.0); e=t+.12; sh(R['l14']['start'],e,'s_dead'); un0=R['l14']['start']+R['l14']['len']*.30; un1=e
bl=e; e+=.62; sh(bl,e,'s_black')
al=e; t=e; say('l15',.42); e=t+.38; sh(al,e,'s_alone')
t=e; say('l16',.05); c=at('l16','вс',.55); sh(e,c,'s_allo'); e=t+.32; sh(c,e,'s_go')
dur=round(e*30)/30; shots[-1][1]=dur+.1
caps=[]
YC=dict(l02=1500,l15=1560)
for i,r in R.items():
    ws=r['words']; ch=CH[i]; n=[1 if c=='ОДИН ПРОЦЕНТ!' else len([x for x in c.split() if x!='—']) for c in ch]; k=0; st=[]
    if sum(n)==len([w for w in ws if re.search('[а-яёa-z0-9]',w[0].lower())]):
        for m in n: st.append(ws[k][1]); k+=m
    else:
        tot=sum(len(c) for c in ch); a=0
        for c in ch: st.append(a/tot*r['len']); a+=len(c)
        print('пропорционально:',i,[w[0] for w in ws])
    st[0]=0
    for j,c in enumerate(ch):
        a=r['start']+st[j]-(.03 if j else 0); b=r['start']+(st[j+1]-.03 if j+1<len(ch) else r['len']+.12)
        caps.append([c,round(a,3),round(b,3),r['voice'],YC.get(i,1470)])
json.dump(dict(voice_folders=[open(f'vf{k}.txt').read().strip() for k in range(4)],body='shorts/odin_procent/body.mp4',bed_gain=1,lines=list(R.values()),dur=dur,cut1=c1-R['l01']['start'],shots=shots,caps=caps,marks=dict(upd=upd,un0=un0,un1=un1,black=bl,alone=al,scream=sc)),open('plan.json','w'),ensure_ascii=False)
print('dur',dur); print(*[f"{a:.2f}-{b:.2f} {b-a:.2f} {f}" for a,b,f in shots],sep='\n')
