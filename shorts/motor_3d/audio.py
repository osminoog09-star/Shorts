import numpy as np,soundfile as sf
from scipy.signal import butter,sosfilt,resample_poly
import json
wp=json.load(open('web/warp.json'));DUR=wp['n'][-1];R=44100;N=int(DUR*R);m=lambda t:float(np.interp(t,wp['o'],wp['n']))
rg=np.random.default_rng(4);T=np.arange(N)/R
def flt(x,k,f): return sosfilt(butter(2,f,k,fs=R,output='sos'),x)
def env(n,a,d): t=np.arange(n)/R; return np.minimum(1,t/a)*np.exp(-t/d)
def put(b,x,t,g=1.):
    i=int(t*R); n=min(len(x),len(b)-i)
    if n>0:b[i:i+n]+=x[:n]*g
eng=np.zeros(N)
# firing rate over time (Hz)
f=np.zeros(N)
def seg(a,b,v0,v1,p=1): a,b=m(a),m(b); i=(T>=a)&(T<b); u=(T[i]-a)/(b-a); f[i]=v0+(v1-v0)*u**p
seg(0,.5,55,100);seg(.5,4.2,100,100);seg(4.2,5.9,100,12,.7)
seg(40.0,40.5,25,45);seg(40.5,43.0,45,48);seg(43.0,43.7,48,135);seg(43.7,45,135,90)
ph=np.cumsum(f)/R; k=np.floor(ph); fr=ph-k; on=f>0
cyl=np.array([1.,.86,.94,.8])[(k.astype(int))%4]
puls=np.where(on,np.exp(-fr*5.5)*np.sin(2*np.pi*fr*1.0+.3)*cyl,0)
nz=flt(rg.normal(size=N),'low',2600)
x=puls*1.+puls*nz*.9; body=flt(x,'band',[55,240])*1.6+flt(x,'band',[240,900])*.9+flt(x,'band',[900,3500])*.45
body=np.tanh(body*2.2); ga=np.interp(T,[m(x) for x in[0,.08,3.4,4.2,5.7,5.95,40.0,40.15,43,43.5,44.4,45]],[0,1,1,.8,.4,0,0,.9,.75,1.05,.8,0]); eng=body*ga*.34
fx=np.zeros(N)
def whoosh(d,lo,hi,up=True):
    n=int(d*R);w=rg.normal(size=n);t=np.linspace(0,1,n);o=np.zeros(n);B=8
    for j in range(B):
        c=lo*(hi/lo)**((j+.5)/B);y=flt(w,'band',[c*.75,min(c*1.35,20000)]);p=(j+.5)/B if up else 1-(j+.5)/B;o+=y*np.exp(-((t-p)/.16)**2)
    return o*np.sin(np.pi*t)**.6
def boom(g=1,d=.5,f0=120): n=int(1.6*R);t=np.arange(n)/R;s=np.sin(2*np.pi*(38*t+(f0-38)*.07*(1-np.exp(-t/.07))))*np.exp(-t/d);c=flt(rg.normal(size=n),'low',1800)*np.exp(-t/.16);h=flt(rg.normal(size=n),'high',2500)*np.exp(-t/.03);return np.tanh((s*1.5+c*1.1+h*.5)*1.4)*g
def tick(f=1900): n=int(.09*R);t=np.arange(n)/R;return np.sin(2*np.pi*f*t)*np.exp(-t/.014)+.4*rg.normal(size=n)*np.exp(-t/.004)
def clank(): n=int(.35*R);t=np.arange(n)/R;return sum(a*np.sin(2*np.pi*q*t)*np.exp(-t/d) for a,q,d in((.6,523,.09),(.5,1370,.07),(.4,2210,.05),(.3,3480,.03)))+.5*rg.normal(size=n)*np.exp(-t/.006)
def pf(x,t,g=1.): put(fx,x,m(t),g)
pf(whoosh(1.5,250,5000),3.9,.5)
for i in range(7): pf(clank(),4.45+i*.21,.10)
for t in(7.25,8.45,9.2,11.35,12.35,12.95): pf(tick(),t,.22)
pf(whoosh(1.0,300,3000),10.5,.28)
pf(whoosh(1.4,300,6000,False),13.8,.5)
for i in range(6): pf(clank(),14.35+i*.14,.13)
pf(boom(.5,.25),16.3,.45)
n=int(1.1*R);t=np.arange(n)/R;saw=(np.sin(2*np.pi*(900+500*t)*t*1.)*np.sign(np.sin(2*np.pi*220*t))*.35+flt(rg.normal(size=n),'high',3000)*.6)*np.sin(np.pi*t/1.1)**.5;pf(saw,15.75,.09)
for t in(17.45,21.75,25.2,30.72,34.5): pf(tick(1300),t,.3)
n=int((m(21.5)-m(18.3))*R);t=np.linspace(0,1,n);pf(flt(rg.normal(size=n),'band',[500,2600])*np.sin(np.pi*t)**1.2,18.3,.17)
L_=m(25.1)-m(22.1);n=int(L_*R);tt=np.arange(n)/R;u=tt/L_;pf((np.sin(2*np.pi*(70*tt+38*tt**2*3/L_))*.7+flt(rg.normal(size=n),'band',[300,1500])*.4)*u**2*(tt<L_-.02),22.1,.33)
n=int((m(26.72)-m(26.3))*R);t=np.arange(n)/R;pf(flt(rg.normal(size=n),'high',2500)*(np.sin(2*np.pi*47*t)>.3)*.9,26.3,.4)
pf(boom(1,.6,150),26.74,1.15);pf(whoosh(1.8,150,1500,False),26.9,.4)
n=int((m(34.0)-m(31.1))*R);t=np.linspace(0,1,n);pf(flt(rg.normal(size=n),'band',[250,1500])*np.sin(np.pi*t**.7)**1.1,31.1,.2)
for t in(36.5,37.0,37.5,38.05,38.62,39.2,39.75): pf(boom(.7,.2,130),t,.55)
pf(whoosh(.7,300,5000),39.7,.4)
n=int(.5*R);t=np.arange(n)/R;pf(flt(np.sign(np.sin(2*np.pi*24*t))*.5+rg.normal(size=n)*.2,'band',[200,2500]),39.95,.2)
pf(tick(1500),42.4,.35);pf(tick(2250),42.48,.35)
# original beat 100 bpm
mu=np.zeros(N);b=.6
def kick(): n=int(.35*R);t=np.arange(n)/R;return np.sin(2*np.pi*(45*t+60*.045*(1-np.exp(-t/.045))))*np.exp(-t/.13)
def hat(d=.03): n=int(.12*R);t=np.arange(n)/R;return flt(rg.normal(size=n),'high',7000)*np.exp(-t/d)
def snr(): n=int(.25*R);t=np.arange(n)/R;return flt(rg.normal(size=n),'band',[900,6000])*np.exp(-t/.07)+.5*np.sin(2*np.pi*190*t)*np.exp(-t/.05)
def bass(f0,d): n=int(d*R);t=np.arange(n)/R;y=sum(np.sin(2*np.pi*f0*h*t)/h**1.2 for h in(1,2,3,4,5));return np.tanh(flt(y,'low',420)*1.3)*np.minimum(1,t/.01)*np.minimum(1,(d-t)/.05)
K,Hh,S=kick(),hat(),snr();notes=[41.2,41.2,49.0,36.7]
i=0
tq=lambda t:float(np.interp(t,wp['n'],wp['o']))
while i*b<DUR:
    t=i*b;bar=(i//4)%4;z=tq(t);q=z<3.8 or 17<z<26.1 or 27.4<z<34.4 or 34.5<z
    if q and not 26.0<z<27.3:
        if i%2==0:put(mu,K,t,.8)
        if i%4==2:put(mu,S,t,.33)
        put(mu,Hh,t+b/2,.18);put(mu,Hh,t,.1);
        if i%4==3:put(mu,K,t+b/2,.55)
    if i%2==0 and not 25.9<z<27:put(mu,bass(notes[bar],b*1.7),t,.33);put(mu,bass(notes[bar]*2,b*.4),t+b*1.5,.18)
    i+=1
pad=np.zeros(N)
for j,ch in enumerate([(164.8,196,246.9),(164.8,196,246.9),(196,246.9,293.7),(146.8,185,220)]*8):
    t0=j*2.4
    if t0>=DUR:break
    n=int(2.6*R);t=np.arange(n)/R;y=sum(np.sin(2*np.pi*c*(1+dt)*t+p) for c in ch for dt,p in((0,0),(.003,1),(-.003,2)))/9;put(pad,y*np.minimum(1,t/.4)*np.minimum(1,(2.6-t)/.4).clip(0),t0,.22)
mu+=pad
def st(x,d): y=np.roll(x,d);y[:d]=0;return y
rms=lambda x:float(np.sqrt(np.mean(x[np.abs(x)>1e-3]**2)))
db=lambda v:10**(v/20)
VO=db(-17.5)                       # speech RMS after line gain
mu*=db(-20.5)*VO/rms(mu)           # AGENTS §4: music <= 10% RMS of the voice, constant, no ducking
eng*=db(-26)/rms(eng); fx*=.40
spk=np.zeros(N)
for a in json.load(open('tl.json'))['W'].values(): spk[int(a[0][1]*R):int(a[-1][2]*R)]=1
sm=np.convolve(np.interp(np.arange(0,N,441),np.arange(N),spk),np.hanning(41)/np.hanning(41).sum(),'same'); g=1+ (1-np.interp(np.arange(N),np.arange(0,N,441)[:len(sm)],sm))*.75   # engine breathes in speech gaps
fade=np.interp(T,[0,.02,DUR-.7,DUR],[0,1,1,0])
L=eng*g+fx+mu; Q=st(eng*g,11)+st(fx,17)+mu
o=np.stack([L,Q],1)*fade[:,None]; print('peak',np.abs(o).max(),'mus',20*np.log10(rms(mu)),'fx',20*np.log10(rms(fx))); o=np.tanh(o*1.1)/1.1
sf.write('body.wav',o,R)
