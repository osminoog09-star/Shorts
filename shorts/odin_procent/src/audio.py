import json,math,subprocess,numpy as np,mido,soundfile as sf
from scipy.signal import butter,sosfilt
P=json.load(open('plan.json')); D=P['dur']; SR=48000; N=int((D+.02)*SR); K=P['marks']; L={l['id']:l for l in P['lines']}
SH={f:(a,b) for a,b,f in P['shots']}
FX='/home/claude/shorts/skills/ext/media-use/audio/assets/sfx/'
rng=np.random.default_rng(3); ev=[]
def n(ch,p,t,d,v): 
    if t<D: ev.append((t,1,ch,p,v)); ev.append((min(t+d,D),0,ch,p,0))
PR={0:45,1:70,2:12,3:108,4:21,5:4,6:78,7:44,8:10,10:61,11:48,12:13,13:32,14:55,15:58}
def nt(s):
    m={'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}; o=int(s[-1]); a=s[1:-1]; return 12*(o+1)+m[s[0]]+(1 if a=='#' else -1 if a=='b' else 0)
B=60/152
def caper(a,b,v=1,mel=True,phase=0):
    """плутовская тема: контрабас-пиццикато, фагот, калимба, щётки"""
    ch=[('A2','E2',('A3','C4','E4')),('A2','E2',('A3','C4','E4')),('D2','A2',('F3','A3','D4')),('E2','B2',('G#3','B3','D4'))]
    ml=[['A4',0,'C5','B4',0,'A4','G#4','A4'],['E5',0,'D#5','E5',0,'C5',0,0],['F5',0,'E5','D5',0,'A4','F4',0],['G#4','B4','D5','B4','G#4',0,'E4',0]]
    t=a;k=phase*8
    while t<b-.05:
        bar,s=(k//8)%4,k%8; c=ch[bar]
        if s%4==0: n(0,nt(c[0] if s==0 else c[1]),t,.2,int(104*v)); n(9,36,t,.1,int(72*v))
        if s%4==2: [n(0,nt(x),t,.12,int(74*v)) for x in c[2]]; n(9,37,t,.1,int(66*v))
        n(9,42 if s%2 else 70,t,.05,int((46 if s%2 else 34)*v))
        if mel and ml[bar][s]: p=nt(ml[bar][s]); n(1,p-12,t,B*.32,int(88*v)); n(2,p,t,B*.3,int(64*v))
        k+=1; t+=B/2*(1.06 if s%2==0 else .94)
def waltz(a,b,v=1,box=False,sp=1):
    q=.27*sp; ml=['E5','G5','C6','B5','A5','G5','A5','F5','D5','G5','E5','C5']; bs=['C3','C3','F2','G2']; cd=[('E4','G4','C5')]*2+[('F4','A4','C5'),('F4','G4','B4')]
    t=a;k=0
    while t<b-.04:
        if box: n(8,nt(ml[k%12])+12,t,.8,int(84*v))
        else:
            n(4,nt(ml[k%12]),t,q*.95,int(84*v)); bar=(k//3)%4
            if k%3==0: n(0,nt(bs[bar]),t,.2,int(98*v))
            else: [n(4,nt(x)-12,t,q*.4,int(56*v)) for x in cd[bar]]
            n(2,nt(ml[k%12])+12,t,.2,int(40*v))
        k+=1; t+=q
def hit(t,ps,ch=14,v=112,d=.35): [n(ch,nt(p),t,d,v) for p in ps]
def ring(a,b,v=100):
    r=['E6','C6','G5','C6','E6','C6','G5',0,'D6','B5','G5','B5','D6','B5','G5',0]
    t=a;k=0
    while t<b: 
        if r[k%16]: n(12,nt(r[k%16])-12,t,.12,v); n(2,nt(r[k%16]),t,.1,int(v*.6))
        k+=1;t+=.082
# --- партитура
h=SH['s_hook']; hit(0,['A2','E3','A3','C4','E4'],14,118,.3); hit(0,['A1','A2'],10,105,.35)
t=B; 
while t<h[1]-.1: n(0,nt('A2'),t,.12,92); n(7,nt('A4'),t,.2,50); n(7,nt('Bb4'),t,.2,46); t+=B/2
t=SH['s_hold'][0]; 
while t<SH['s_hold'][1]: n(9,76,t,.05,64); n(9,77,t+.2,.05,46); t+=.4
ring(L['l02']['start']+.08,SH['s_call'][0],62); ring(SH['s_call'][0],SH['s_call'][1]-.03,112)
caper(L['l03']['start'],SH['s_nav2'][1],1.0)
a,b=SH['s_moms']; t=a;k=0
while t<b-.03: 
    n(13+2,nt('A2' if k%2==0 else 'E2')-0,t,.13,108); n(10,nt(['A3','C4','E4','C4'][k%4]),t,.11,96); n(9,38,t,.05,82); n(9,38,t+.1,.05,48); k+=1;t+=B/2
a,b=SH['s_upd'][0],L['l06']['start']+L['l06']['hit']; bo=[('C3',('E4','G4','B4')),('A2',('E4','G4','C5')),('D3',('F4','A4','C5')),('G2',('F4','A4','B4'))]; t=a+.05;k=0
ml=['G5',0,'E5','B5',0,'A5','G5',0,'E5',0,'C5','D5','E5',0,'G5',0]
while t<b-.03:                                      # музыка из лифта
    c=bo[(k//6)%4]
    if k%6 in(0,3): n(13,nt(c[0])+(7 if k%6==3 else 0),t,.3,88)
    if k%6 in(1,3,4): [n(5,nt(x),t,.2,56) for x in c[1]]
    if ml[k%16]: n(6,nt(ml[k%16]),t,.17,50); n(2,nt(ml[k%16]),t,.17,50)
    n(9,70,t,.05,38); 
    if k%3==1: n(9,37,t,.05,42)
    k+=1;t+=.175
hit(b,['A2','D#3','A3'],14,120,.25); n(9,49,b,.6,70); n(9,36,b,.2,120)
caper(SH['s_who'][0],SH['s_torch'][1],.95,phase=1)
t=SH['s_two'][0]; n(0,nt('E3'),t,.2,100); n(0,nt('D#3'),t+.42,.2,88); n(0,nt('D3'),t+.84,.2,80); n(7,nt('D4'),t+.84,1,50)
a,b=SH['s_pocket']; w=['C6','E6','G6','E6','F6','D6','G6','C7','E6','C6','D6','G5']; t=a;k=0
while t<b-.05: n(6,nt(w[k%12]),t,.17,82); (n(0,nt(['C3','G2'][k//2%2]),t,.15,92) if k%2==0 else [n(4,nt(x),t,.08,46) for x in('E4','G4')]); k+=1;t+=.19
a,b=SH['s_took']; [n(7,nt(x),a,b-a,int(70)) for x in('A2','E3','A3','Bb3')]; n(11,nt('A1'),a,b-a,90); n(9,36,a,.2,110)
waltz(SH['s_mom1'][0],SH['s_mom1'][1],1.0)
a,b=SH['s_scream']; hit(a,['C3','F#3','A3','C4','D#4'],14,122,.5); hit(a,['A1','D#2'],10,115,.5); [n(7,nt(x),a,b-a,96) for x in('A4','Bb4','E5')]; n(9,49,a,.6,92)
waltz(SH['s_mom2'][0],SH['s_mom2'][1],1.0,sp=.94)
a,b=SH['s_dead']; [n(7,nt(x),a,b-a,84) for x in('A3','C4','D#4')]; t=a;k=0
while t<b-.06: n(0,nt('A2')+k,t,.1,98); n(9,47,t,.1,min(110,64+k*5)); k+=1; t+=max(.075,.2-k*.012)
a,b=SH['s_alone']; waltz(a+.22,b,.9,box=True,sp=1.25)
a,b=SH['s_go']; hit(a,['A2','E3','A3','C4','E4'],14,122,.35); n(9,49,a,.7,96); t=a+B;k=0
while t<D-.12: n(15,nt('A2' if k%2==0 else 'E2'),t,.13,110); n(10,nt(['A3','C4','E4','A4'][k%4]),t,.12,104); n(9,38,t,.05,92); n(9,36,t,.05,100); k+=1;t+=B/2
mf=mido.MidiFile(ticks_per_beat=1000); tr=mido.MidiTrack(); mf.tracks.append(tr); tr.append(mido.MetaMessage('set_tempo',tempo=1000000))
for c,p in PR.items(): tr.append(mido.Message('program_change',channel=c,program=p))
pan={1:44,2:84,4:58,6:76,10:52,12:64}; [tr.append(mido.Message('control_change',channel=c,control=10,value=v)) for c,v in pan.items()]
[tr.append(mido.Message('control_change',channel=c,control=91,value=34)) for c in range(16)]
ev.sort(key=lambda e:(e[0],e[1])); last=0
for t,on,c,p,v in ev:
    k=int(round(t*1000)); tr.append(mido.Message('note_on' if on else 'note_off',channel=c,note=p,velocity=max(0,min(127,v)),time=max(0,k-last))); last=max(last,k)
mf.save('m.mid'); subprocess.run(['fluidsynth','-ni','-q','-g','0.7','-r',str(SR),'-F','m.wav','/usr/share/sounds/sf2/FluidR3_GM.sf2','m.mid'],check=True,capture_output=True)
mus,_=sf.read('m.wav'); mus=np.vstack([mus,np.zeros((N,2))])[:N]
g=np.ones(N); 
def mute(a,b): i,j=int(a*SR),int(b*SR); r=int(.02*SR); g[i:j]=0; g[max(0,i-r):i]*=np.linspace(1,0,min(r,i)) if i else 1
hb=L['l06']['start']+L['l06']['hit']; mute(hb-.02,hb); mute(K['black']+.02,K['alone']+.2)
mute(SH['s_hold'][0]-.01,SH['s_hold'][0]+.0)
mus*=g[:,None]; mus/=np.percentile(np.abs(mus),99.7); mus=np.tanh(mus*.9)
sfx=np.zeros((N,2))
def add(x,t,v,pan=0):
    x=np.asarray(x,float); x=x if x.ndim==1 else x.mean(1); i=int(t*SR); 
    if i<0: x=x[-i:]; i=0
    x=x[:max(0,N-i)]; sfx[i:i+len(x),0]+=x*v*(1-max(0,pan)); sfx[i:i+len(x),1]+=x*v*(1+min(0,pan))
def fx(nm,t,v,st=0,ln_=None,sp=1.,pan=0):
    r=subprocess.run(['ffmpeg','-v','error','-i',FX+nm+'.mp3','-af',f'asetrate=48000*{sp},aresample=48000' if sp!=1 else 'anull','-ac','1','-ar','48000','-f','f32le','-'],capture_output=True,check=True).stdout
    x=np.frombuffer(r,'<f4').copy(); x/=np.abs(x).max(); x=x[int(st*SR):]; 
    if ln_: x=x[:int(ln_*SR)]; x[-int(.03*SR):]*=np.linspace(1,0,int(.03*SR))
    add(x,t,v,pan)
def bp(x,a,b): return sosfilt(butter(2,[a,b],'band',fs=SR,output='sos'),x)
def T(d): return np.arange(int(d*SR))/SR
def buzz(d):
    t=T(d); x=np.sign(np.sin(2*np.pi*168*t))*.5+np.sin(2*np.pi*84*t); x=bp(x+.25*rng.normal(size=len(t)),70,2600)*(.75+.25*np.sin(2*np.pi*27*t)); e=np.minimum(1,np.minimum(t/.015,(d-t)/.03)); return x*e/np.abs(x).max()
def alarm(t0): 
    t=T(.16); add((np.sin(2*np.pi*880*t)+.4*np.sin(2*np.pi*1760*t))*np.minimum(1,(.16-t)/.02)*np.minimum(1,t/.004),t0,.16)
for q in(.0,.34,.68): 
    if q<SH['s_hook'][1]-.1: alarm(q)
fx('impact-bass-1',0,.5); fx('whoosh-short',SH['s_hold'][0]-.12,.35)
a,b=SH['s_nav1'][0],SH['s_call'][1]; t=a
while t<b-.1: d=min(.42,b-t); add(buzz(d),t,.30); t+=.56
fx('whoosh-short',SH['s_call'][0]-.1,.3); fx('whoosh',SH['s_moms'][0]-.15,.3)
a,b=SH['s_moms']; t=a
while t<b: x=rng.normal(size=int(.07*SR))*np.exp(-T(.07)/.018); add(bp(x,120,900),t,.55); t+=.098
fx('pop',SH['s_upd'][0]+.04,.5,sp=.8); fx('ping',SH['s_upd'][0]+.12,.28)
fx('impact-bass-2',hb-.02,.62); fx('pop',hb,.5,sp=.6); t=T(.5); add(np.sin(2*np.pi*(900*t-700*t*t))*np.exp(-t/.25),hb+.05,.10)
fx('click',SH['s_torch'][0]+.02,.5); fx('whoosh-short',SH['s_torch'][0]-.05,.2)
fx('whoosh',SH['s_pocket'][0]-.18,.35)
a,b=SH['s_pocket']; t=a+.05
while t<b: 
    e=T(.16); x=rng.normal(size=len(e))*np.exp(-((e-.05)/.04)**2)*(1+.8*np.sign(np.sin(e*2*np.pi*95))); add(bp(x,900,5200),t,.30,.2); t+=.35
fx('click-soft',SH['s_took'][0]+.0,.6); fx('impact-bass-1',SH['s_took'][0],.4)
fx('sparkle',SH['s_mom1'][0],.22); fx('impact-bass-2',SH['s_scream'][0],.6)
u0,u1=K['un0'],K['un1']; q=0                             # нитка: частые щелчки петель, всё быстрее
z=np.zeros(int((u1-u0)*SR)+1); t=0
while t<u1-u0-.01:
    q=t/(u1-u0); m=int(.012*SR); c=rng.normal(size=m)*np.exp(-np.arange(m)/(.0022*SR)); i=int(t*SR); c=c[:len(z)-i]; z[i:i+len(c)]+=c*(.4+.6*q); t+=.028*(1-q)**1.5+.0035
z=bp(z,700,6500); add(z/np.abs(z).max(),u0,.42); fx('riser',u1-1.0,.35,ln_=1.0) 
t=T(.55); ff=520*np.exp(-t*5.5)+38; x=np.sin(2*np.pi*np.cumsum(ff)/SR); x=np.tanh(2*x)*np.exp(-t/.28); add(x,K['black']-.02,.40)
fx('click',K['alone']+.04,.55); fx('click',K['alone']+.16,.75)
a=SH['s_allo'][0]
for k in range(3): 
    t=T(.17); add(np.sin(2*np.pi*425*t)*np.minimum(1,np.minimum(t/.005,(.17-t)/.01)),a+.02+k*.34,.10) if a+k*.34<SH['s_go'][0] else None
fx('whoosh-cinematic',SH['s_go'][0]-.35,.35,ln_=.6); fx('impact-bass-2',SH['s_go'][0],.7); fx('impact-bass-1',D-.25,.4)
# приглушение музыки под речь
v=np.zeros(int(D*100)+5)
for l in P['lines']:
    e=np.array(l['env'])/l['pk']
    for i in range(int(l['len']*100)): v[int(l['start']*100)+i]=max(v[int(l['start']*100)+i],1. if e[min(len(e)-1,int(i*.3))]>.10 else 0)
dk=np.zeros_like(v);c=0
for i,x in enumerate(np.maximum(v,np.r_[v[6:],np.zeros(6)])): c=c+(x-c)*(.10 if x>c else .035); dk[i]=c
dk=np.interp(np.arange(N)/SR,np.arange(len(dk))/100,dk)
bed=mus*(.20*(1-.45*dk))[:,None]+sfx*(.42*(1-.38*dk))[:,None]
bed=np.tanh(bed*1.1)/1.1; j=int(.05*SR); bed[-j:]*=np.linspace(1,0,j)[:,None]
sf.write('bed.wav',bed,SR,subtype='PCM_16'); r=lambda x:20*np.log10(np.sqrt((x**2).mean())+1e-9)
msk=v[np.minimum(len(v)-1,(np.arange(N)/SR*100).astype(int))]>0; mu=mus*(.20*(1-.45*dk))[:,None]; print('музыка под речью',round(r(mu[msk]),1),'вне',round(r(mu[~msk]),1),'шумы под речью',round(r((bed-mu)[msk]),1)); print('bed rms',round(r(bed),1),'peak',round(np.abs(bed).max(),2),'mus',round(r(mus*.42),1),'sfx',round(r(sfx*.42),1))
