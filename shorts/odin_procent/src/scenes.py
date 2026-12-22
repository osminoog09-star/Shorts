import json,math,random,functools
import numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
from knit import *; from chars import *
P=json.load(open('plan.json')); L={l['id']:l for l in P['lines']}; DUR=P['dur']
for l in P['lines']: l['s']=l['start']; l['e']=l['start']+l['len']
ph=lambda t:math.floor(t*15+1e-6)/15
cl=lambda x,a=0,b=1:max(a,min(b,x))
ease=lambda x:1-(1-cl(x))**3
sm=lambda x:(lambda x:x*x*(3-2*x))(cl(x))
def back(x): x=cl(x)-1; return 1+2.7*x**3+1.7*x**2
def env(i,t):
    l=L[i]; k=int((t-l['s'])*30); e=l['env']
    if k<0 or k>=len(e): return 0
    v=max(e[max(0,k-1):k+2]); q=cl(v/l['pk']*1.25); return 0 if q<.1 else .22+.78*q
def m(i,t):
    v=env(i,ph(t)); return v*(.72+.28*math.sin(ph(t)*31))
def blink(t,p=2.3,o=0): return 1. if (t+o)%p<.12 else 0
def u(t,a,b): return cl((t-a)/(b-a))
def ktext(c,txt,x,y,size,k,font='Montserrat Black'):
    c.select_font_face('Montserrat',cairo.FONT_SLANT_NORMAL,cairo.FONT_WEIGHT_BOLD); c.set_font_size(size)
    fo=c.get_font_options(); fo.set_antialias(cairo.ANTIALIAS_NONE); c.set_font_options(fo)
    e=c.text_extents(txt); c.move_to(x-e[2]/2-e[0],y); c.text_path(txt); col(c,k); c.fill_preserve(); c.set_line_width(size*.055); c.stroke()
def cone(x,y,ang,spread,ln_,pw=1.):
    dx,dy=gx-x,gy-y; r=np.hypot(dx,dy)+1; a=np.arctan2(dy,dx)-ang; a=np.abs((a+math.pi)%(2*math.pi)-math.pi)
    return pw*np.clip(1-(a/spread)**2,0,1)**.8*np.clip(1-r/ln_,0,1)**.7
def glow(x,y,r,p=1.): return p*np.exp(-((gx-x)**2+(gy-y)**2)/(2*r*r))
WARM=np.array([.55,.92,1.1])
# каждая сцена: рисует в c, возвращает dict(z,cx,cy,dx,dy,rot,L,add,mask,over)
def s_hook(c,t,T):
    sweater(c,'red','dred','cream','bat',top=-400,bot=1690)
    on=(int(t*7)%2==0) or t<.12
    ktext(c,'1%',540,455,400,'white' if on else '#ff9a8f')
    sq=.05*math.sin(t*50)*(1-u(t,0,.5)); mm=m('l01',t)
    battery(c,540,1085,1.10,m=max(mm,.55 if t<.1 else 0),wide=1.1+.08*mm,brow=1.2,look=(.12*math.sin(t*19),0),squash=sq,arms=.9+.1*math.sin(t*26))
    return dict(z=1.14-.12*ease(t/.4)+.05*u(t,.4,1.4),cy=900,dx=9*math.sin(t*70)*(1-u(t,0,.6)),L=1+.18*np.sin(t*22)*glow(540,300,700))
def s_hold(c,t,T):
    sweater(c,'dred','ddred','cream','bat',top=20,bot=1690)
    jit=lambda k:5*math.sin(t*60+k); s0=L['l01']['s']; tt=s0+P['cut1']+t
    navi(c,215+jit(1),640,.70,hold=1,brow=-1,wide=1.25,look=(.5,.5)); upd(c,850+jit(2),620,.66,hold=1,lid=0,look=(-.6,.5))
    torch(c,850+jit(3),1190,.72,hold=1,look=(-.2,-.2)); 
    battery(c,400,1130,.88,m=m('l01',tt),brow=1.1,wide=1.05,look=(math.sin(t*9)*.7,-.1),arms=.75)
    return dict(z=1.12-.1*back(t/.3)+.03*t,cy=900,L=1+.12*np.sin(t*22)*glow(540,300,900))
def shake(t,f=46,a=14): return a*math.sin(t*f*2*math.pi/6.28*2)
def s_nav1(c,t,T):
    sweater(c,'teal','dteal','lteal','pin',t); tt=T
    b=back(t/.22); navi(c,540+6*math.sin(t*90),900+240*(1-b),1.24,m=m('l02',tt),brow=-1.2,wide=1.2,look=(.1,-.1),squash=-.05*(1-b),rot=.05*math.sin(t*14))
    return dict(z=1.05,cy=850,dx=8*math.sin(t*120))
def s_call(c,t,T):
    sweater(c,'#1d8a63','#146448','#b8f0cf','heart',t*3,top=-10,bot=1760)
    j=10*math.sin(t*150)
    ktext(c,'МАМА',540+j,1345,250,'white')
    c.save(); ell(c,540+j,690,410,410,'ink'); c.arc(540+j,690,384,0,2*PI); c.clip(); fill(c,'pink'); mom(c,540+j,760,.98,m=0,happy=1,rot=.05*math.sin(t*20)); c.restore()
    for r in(0,): c.arc(540+j,690,398,0,2*PI); col(c,'white'); c.set_line_width(26); c.stroke()
    return dict(z=1.0+.1*(1-ease(t/.2))+.02*math.sin(t*40),cy=850,dx=14*math.sin(t*170),dy=6*math.sin(t*140),rot=.012*math.sin(t*160))
def s_bat_no(c,t,T):
    sweater(c,'red','dred','cream','bat',t*2); mm=m('l03',T)
    battery(c,540,900,1.4,m=mm,wide=1.15,brow=1.4,look=(0,0),rot=.05*math.sin(t*21),arms=1.0+.2*math.sin(t*30))
    return dict(z=1.12+.1*ease(t/.15)+.06*t,cy=830,dx=10*mm*math.sin(t*110),dy=8*mm*math.sin(t*90))
def s_nav2(c,t,T):
    sweater(c,'teal','dteal','lteal','pin',t)
    navi(c,540,880,1.3,m=m('l04',T),brow=-.8,wide=1.05,look=(-.1,.0),lid=blink(t,9,-.4))
    return dict(z=1.04+.10*u(t,0,.9),cy=800)
def s_moms(c,t,T):
    fill(c,'navy')
    for j in range(4):
        y=60+j*600; bar(c,y+285,2,'snow'); d=1 if j%2==0 else -1
        for i in range(-2,6):
            x=i*430+d*((t*640)%430)+(j%2)*215; hop=(int(t*8+i)%2)*2*SH
            motif(c,'mom',x,y-hop,{'1':'red' if (i+j)%2 else 'pink','2':'skin','3':'hair','4':'lip','5':'yel','6':'ink','7':'ink'},3,flip=d<0)
    return dict(z=1.15-.13*ease(t/.4),cy=900,dy=10*abs(math.sin(t*25)))
def s_upd(c,t,T):
    sweater(c,'slate','dslate','mint','gear',t)
    y=880+900*(1-ease(t/.35)); upd(c,540,y,1.16,m=m('l05',T),spin=t*.5,lid=.46,look=(0,.1))
    w=round(60*cl(t/T_['upd']))*SW*.0+int(52*u(t,.3,T_['upd']))*SW
    if t>.3: rr(c,204,1328,672,78,20,'ink'); rr(c,216,1340,648,54,12,'dslate'); rr(c,216,1340,max(24,648*.03+w*.18),54,12,'mint')
    return dict(z=1.02+.06*u(t,.2,2.2),cy=820)
def s_sit(c,t,T):
    sweater(c,'red','dred','cream','bat',t*2); mm=m('l06',T); k=T-L['l06']['s']; ks=L['l06'].get('hit',.95)
    hit=u(k,ks,ks+.12); 
    upd(c,800,1000+1300*hit**2,.92,m=0,lid=.3 if k<ks else 0,look=(-.8,-.2),squash=.25*(hit>0)*(hit<1))
    battery(c,370,900,1.12,m=mm,wide=1.12,brow=1.5,look=(.8,.1),rot=.06+.12*hit*(1-u(k,ks+.12,ks+.5)),arms=.8+.3*math.sin(t*28))
    q=1-u(k,ks,ks+.35); q=q if k>ks else 0
    return dict(z=1.08+.05*t,cy=860,dx=16*q*math.sin(t*120),dy=26*q*math.sin(t*100))
def s_who(c,t,T):
    sweater(c,'dred','ddred','cream','bat',t*2)
    battery(c,540,900,1.42,m=m('l07',T),wide=1.0,brow=1.5,look=(math.sin(t*7.5)*.9,0),lid=.12,rot=.04*math.sin(t*7.5))
    return dict(z=1.05+.12*u(t,0,1.3),cy=820)
def torch_bg(c,t,lt=True): sweater(c,'pur','dpur','lpur','bolt',t,top=1690+400,bot=1590)
def s_torch(c,t,T):
    torch_bg(c,t); a=.10*math.sin(t*5)
    poly(c,[(300,500),(780,500),(1300,-200),(-220,-200)],'#fff0a0'); poly(c,[(380,500),(700,500),(900,-200),(180,-200)],'#fffbe0')
    torch(c,540,960,1.14,m=m('l08',T),look=(.1*math.sin(t*6),0),rot=a*.35,squash=-.05*math.sin(t*10)*env('l08',ph(T)))
    return dict(z=1.02+.06*u(t,0,2),cy=880,L=1+.55*cone(540,470,-math.pi/2,.75,1100)[...,None]*WARM+.0)
def s_two(c,t,T):
    sweater(c,'dred','ddred','cream','bat',t)
    battery(c,345,900,1.08,m=0,wide=.95,brow=1.5,look=(.95,.05),lid=.3,rot=.05)
    torch(c,815,1000,.86,m=m('l10',T),look=(-.4,-.1),rot=.03*math.sin(t*30))
    ell(c,985,745+90*u(t,.3,1.2),18,26,'#8fd3ff')
    return dict(z=1.02+.07*u(t,0,1.2),cy=880,L=1+.35*cone(850,680,-math.pi/2,.6,800)[...,None]*WARM)
def s_morn(c,t,T):
    torch_bg(c,t); poly(c,[(200,420),(880,420),(1400,-300),(-320,-300)],'#fff0a0')
    torch(c,540,960,1.36,m=m('l10',T),look=(0,0),squash=.03*math.sin(t*12))
    return dict(z=1.05,cy=880,L=1+.4*cone(540,470,-math.pi/2,.9,1100)[...,None]*WARM)
SN=[(random.Random(i).uniform(-60,1140),random.Random(i+99).uniform(0,2000),random.Random(i+7).uniform(180,360)) for i in range(60)]
def s_pocket(c,t,T):
    fill(c,'navy'); ell(c,850,330,120,120,'#ffe9a8')
    for i,(x,h,k) in enumerate(((-20,760,'#1c2f5e'),(230,560,'#22386e'),(700,680,'#1c2f5e'),(930,520,'#22386e'))):
        rr(c,x-30*t,1380-h,250,h+40,6,k)
        for a in range(3):
            for b in range(int(h//150)):
                if (a*3+b*5+i)%4!=0: c.rectangle(x-30*t+36+a*68,1380-h+50+b*130,40,60); col(c,'#ffd76a' if (a+b+i)%3 else '#31508f'); c.fill()
    bar(c,1380,60,'snow'); 
    for i in range(4): motif(c,'fir',60+i*330-70*t,1330,{'1':'green','2':'brown'},2)
    st=ph(t)*9; x=520; poly(c,[(570,1180),(1500,120),(1500,900)],'#c9b98a'); poly(c,[(570,1180),(1500,300),(1500,700)],'#f2e2a4')
    y=20-14*abs(math.sin(st))
    a=math.sin(st)*.32
    for sg in(1,-1):
        with at(c,x-30*sg*.0,1090+y,1,1,a*sg):
            rr(c,-62,-30,124,420,40,'ink'); rr(c,-46,-14,92,390,30,'#34518c' if sg>0 else '#2a4274'); rr(c,-66,350,170,74,30,'ink'); rr(c,-52,362,144,50,22,'brown')
    with at(c,x+150,690+y,1,1,-a*1.1): rr(c,-50,0,100,330,46,'ink'); rr(c,-36,12,72,300,36,'dcoral')
    rr(c,x-190,620+y,380,520,110,'ink'); rr(c,x-172,636+y,344,488,96,'jacket'); ln(c,[(x+30,650+y),(x+30,1110+y)],14,'dred')
    with at(c,x-120,690+y,1,1,a*1.1): rr(c,-54,0,108,340,48,'ink'); rr(c,-40,12,80,310,38,'coral'); ell(c,0,330,44,44,'skin')
    ell(c,x+20,440+y,190,196,'ink'); ell(c,x+20,440+y,172,178,'skin'); rr(c,x-172,226+y,384,150,70,'ink'); rr(c,x-156,240+y,352,122,58,'green'); rr(c,x-172,326+y,384,62,28,'dgreen'); ell(c,x+20,216+y,50,50,'white')
    for ex in(20,120): ln(c,[(x+ex-26,440+y),(x+ex,428+y),(x+ex+26,440+y)],16,'ink')
    ell(c,x+84,520+y,20,20,'ink'); ell(c,x+182,460+y,34,28,'dskin')
    rr(c,x-10,1120+y,130,110,24,'#fff6c0')
    for i,(sx,sy,v) in enumerate(SN): c.rectangle(sx+14*math.sin(t*3+i),(sy+v*t)%2050-60,SW,SH*(1+i%2)); col(c,'white'); c.fill()
    px,py=x+60,1160+y
    l=.95+0*gx; Lm=l[...,None]*np.array([1.1,.98,.92])+ (1.0*cone(px,py,-.62,.42,1300)+.9*glow(px,py,130))[...,None]*WARM
    return dict(z=1.0+.05*t,cy=1000,L=Lm)
def s_took(c,t,T):
    sweater(c,'dteal','#063640','lteal','pin',t*.4)
    navi(c,540,890,1.3,m=m('l11',T),brow=-1,wide=.95,look=(0,-.25 if t<.45 else .1),lid=blink(t,9,-.55))
    return dict(z=1.02+.14*u(t,0,1.4),cy=800,L=1-.25*u(t,0,1.2)*(1-glow(540,800,420)))
def s_mom1(c,t,T):
    sweater(c,'pink','dpink','lpink','heart',t*2)
    b=back(t/.25); mom(c,520,850+260*(1-b),1.18,m=m('l12',T),happy=1,rot=.05*math.sin(t*6),squash=.03*math.sin(t*12))
    return dict(z=1.04+.05*t,cy=780)
def crowd(c,t,scared=1):
    jit=lambda k:7*math.sin(t*75+k)
    navi(c,215+jit(1),640,.72,m=.5,brow=-1.3,wide=1.3,look=(.4,.2)); upd(c,850+jit(2),620,.68,m=.7,lid=0,look=(-.5,.3),spin=t*3)
    torch(c,850+jit(3),1190,.74,m=0,look=(-.2,-.2)); battery(c,400+jit(4),1130,.9,m=.9,brow=-1.1,wide=1.2,look=(0,0),lvl=.02,arms=1.1+.15*math.sin(t*40))
def s_scream(c,t,T):
    sweater(c,'dred','ddred','cream','bat',t*4,top=20,bot=1690); crowd(c,t)
    return dict(z=1.15-.12*ease(t/.2),cy=900,dx=12*math.sin(t*130),dy=9*math.sin(t*113))
def s_mom2(c,t,T):
    sweater(c,'pink','dpink','lpink','heart',t*2)
    mom(c,520,880,1.42,m=m('l13',T),look=(.2,-.3),brow=-.5,lid=0,rot=-.04+.05*math.sin(t*5))
    return dict(z=1.0+.1*u(t,0,1.4),cy=780)
def edge(r,t):
    """край роспуска: строка, столбец (по петлям), всё выше снято"""
    row=int(r); fr=r-row; cc=fr if row%2==0 else 1-fr
    ma=np.ones((NR,NC),bool); ma[:row]=False; k=int(fr*NC)
    if row<NR:
        if row%2==0: ma[row,:k]=False
        else: ma[row,NC-k:]=False
    x=(k if row%2==0 else NC-k)*SW-MX; y=(row+.4)*SH-MY
    return ma,x,y
def s_dead(c,t,T):
    sweater(c,'red','dred','cream','bat',0); k0,k1=T_['un0'],T_['un1']
    q=u(T,k0,k1); r=4+ (NR-4)*(.60*q**1.5+.40*q**7)
    mm=m('l14',T); battery(c,540,900,1.42,m=mm,wide=1.2,brow=-1.2,look=(.15*math.sin(t*20),-1*u(t,.5,.8)),rot=.03*math.sin(t*25),lvl=.0,arms=.9+.1*math.sin(t*30))
    d=dict(z=1.02+.03*t,cy=850,dx=5*q*math.sin(t*140))
    if T>k0:
        ma,x,y=edge(r,t); d['mask']=ma
        def over(cx,x=x,y=y,t=t):
            tx,ty=1240,-120; n=26; pts=[]
            for i in range(n+1):
                a=i/n; w=(1-a)*a*4
                pts.append((x+(tx-x)*a+w*26*math.sin(a*16+t*40)+(1-a)*9*math.sin(i*2.2),y+(ty-y)*a+w*30*math.cos(a*13+t*34)+w*60))
            yarn(cx,pts,19,'#e2404c' if r<60 else '#f6e8cf')
        d['over']=over
    return d
def s_black(c,t,T):
    fill(c,'ink'); ma=np.zeros((NR,NC),bool)
    def over(cx):
        y=-200+2600*t*t*1.6; pts=[(560+70*math.sin(i*.9+t*9)+i*8,y-i*34) for i in range(12)]; yarn(cx,pts,19,'#e2404c')
    return dict(mask=ma,over=over,wob=.3)
def s_alone(c,t,T):
    fill(c,'dpur'); sw=.05*math.sin(t*2.6); x=560+30*math.sin(t*2.6); y=800+30*(1-back(t/.3))
    poly(c,[(x-240,y-440),(x+240,y-440),(x+700,-200),(x-700,-200)],'pur')
    torch(c,x,y,1.0,m=m('l15',T),look=(.0,.1),rot=sw,on=1)
    s2,c2=art(); fill(c2,'#000000')
    with at(c2,x,y,1,1,sw): rr(c2,-330,-560,660,1090,150,'#ffffff')
    e=int(3.2<0)
    look=(.85,-.45); lid=blink(t,1.9,.6)
    rr(c,130,1270,380,190,80,'#5b2334'); rr(c2,130,1270,380,190,80,'#ffffff')
    for ex in(232,408): eye(c,ex,1368,58,look,lid,.45,'#5b2334')
    for q in(1,-1): ln(c,[(320+q*140,1290),(320+q*40,1300)],22,'gray')
    ma=cells(s2)[...,0]>100
    R=np.random.default_rng(5).integers(0,3,NR)
    d=dict(mask=ma,z=1.0+.05*u(t,0,1.6),cy=900,wob=.5)
    f=1. if t>.16 or .04<t<.09 else .12
    d['L']=(.20+0*gx)[...,None]+f*(1.25*cone(x,y-430,-math.pi/2+sw,.9,1500)+1.15*glow(x,y,430)+.75*glow(320,1368,230))[...,None]*np.array([.80,.97,1.08])
    d['ray']=(x,y-440,sw,f)
    def over(cx):
        tx=x+math.sin(sw)*560; yarn(cx,[(tx+40*math.sin(i*.5+t*2)*(i/14)*(1-i/14)*2+(620-tx)*i/14,y-555-i*62) for i in range(15)],17,'#8f58bd')
        for k,(ox,oy,l) in enumerate(((-60,522,150),(120,528,260),(290,505,130))):
            yarn(cx,[(x+ox+14*math.sin(i*1.1+t*4+k),y+oy+i*l/8) for i in range(9)],17,'#6a3a97')
    d['over']=over; return d
def s_allo(c,t,T):
    sweater(c,'pink','dpink','lpink','heart',0)
    mom(c,520,860,1.26,m=m('l16',T),look=(.9 if t<.5 else .3,.0),brow=-1.2,rot=-.05+.03*math.sin(t*9))
    return dict(z=1.02+.08*u(t,0,1),cy=780,L=1-.18*u(t,.2,1)*(1-glow(540,800,460)))
def s_go(c,t,T):
    sweater(c,'navy','dnavy','snow','snow',t*6)
    b=back(t/.2); mom(c,520,880,1.40,m=m('l16',T),look=(0,0),brow=1.3,coat=1,phone=0,rot=.03*math.sin(t*16),squash=.10*(1-b))
    for sg,xx in((1,130),(-1,960)):
        pass
    return dict(z=1.22-.18*back(t/.22)+.10*u(t,.3,1.4),cy=800,dy=20*(1-u(t,0,.25))*math.sin(t*90))
T_=P['marks']
SH_=[(a,b,globals()[f]) for a,b,f in P['shots']]
FNT='/usr/share/fonts/truetype/google-fonts/ofl/'
import glob
fp=[p for p in glob.glob(FNT+'rubik/Rubik*.ttf') if 'Italic' not in p] or glob.glob(FNT+'montserrat/Montserrat[[]*')
CC=dict(fn='#fff3dc',fl='#ffb59e',fd='#a9ecc9',fk='#ffd94a',ff='#ffb3cf')
@functools.lru_cache(200)
def cap(txt,k):
    sz=118
    while 1:
        f=ImageFont.truetype(fp[0],sz)
        try: f.set_variation_by_axes([900])
        except Exception: pass
        b=f.getbbox(txt)
        if b[2]-b[0]<=850: break
        sz-=4
    w,h=b[2]-b[0]+120,b[3]-b[1]+120
    im=Image.new('L',(w,h)); ImageDraw.Draw(im).text((60-b[0],60-b[1]),txt,font=f,fill=255); a=np.array(im)
    Y,X=np.mgrid[0:h,0:w]; dt=cv2.distanceTransform((a>127).astype(np.uint8),cv2.DIST_L2,5); bev=np.clip(dt/9,0,1)
    st=.80+.20*np.sin((X*.42+Y*1.0)*1.25); g=cv2.GaussianBlur(dt,(0,0),2); lit=np.clip(.72+.34*bev+.10*(cv2.Sobel(g,cv2.CV_32F,0,1)),.4,1.12)
    rgb=np.array(hexc(k))[::-1]*255; colr=np.clip(rgb*(st*lit)[...,None],0,255)
    felt=cv2.GaussianBlur((cv2.distanceTransform((a<128).astype(np.uint8),cv2.DIST_L2,5)<25).astype(np.float32),(0,0),1.1)
    d2=cv2.distanceTransform((a<128).astype(np.uint8),cv2.DIST_L2,5); run=((d2>15)&(d2<19)&(((X+Y)//11)%2==0)).astype(np.float32)
    n=np.random.default_rng(1).normal(1,.12,(h,w)); base=np.array([38,22,30])*n[...,None]; base=base*(1-cv2.GaussianBlur(run,(0,0),.7)[...,None])+np.array([120,96,112])*cv2.GaussianBlur(run,(0,0),.7)[...,None]
    A=a[...,None]/255.; return (base*(1-A)+colr*A).astype(np.float32),felt
def put(img,sp,cx,cy,s,rot=0):
    rgb,al=sp; h,w=al.shape; M_=cv2.getRotationMatrix2D((w/2,h/2),rot,s); W2,H2=int(w*s+40),int(h*s+40); M_[0,2]+=W2/2-w/2; M_[1,2]+=H2/2-h/2
    r=cv2.warpAffine(rgb,M_,(W2,H2),flags=cv2.INTER_AREA if s<1 else cv2.INTER_LINEAR); a=cv2.warpAffine(al,M_,(W2,H2))
    x0,y0=int(cx-W2/2),int(cy-H2/2); xa,ya=max(0,x0),max(0,y0); xb,yb=min(W,x0+W2),min(H,y0+H2); r=r[ya-y0:yb-y0,xa-x0:xb-x0]; a=a[ya-y0:yb-y0,xa-x0:xb-x0]
    sh=cv2.GaussianBlur(a,(0,0),9)*.45; Z=img[min(H-1,ya)+0:yb,xa:xb].astype(np.float32)
    Z=Z*(1-np.roll(sh,(9,5),(0,1))[...,None]); Z=Z*(1-a[...,None])+r*a[...,None]; img[ya:yb,xa:xb]=np.clip(Z,0,255)
def frame(T):
    a,b,f=next(((a,b,f) for a,b,f in SH_ if a<=T<b),SH_[-1]); t=T-a
    s,c=art(); d=f(c,t if f in(s_pocket,) else t,T)
    img=cloth(cells(s),d.get('mask'),(20,11,15))
    im,l=lens(img,T,d.get('z',1),540,d.get('cy',900),d.get('dx',0),d.get('dy',0),d.get('rot',0),d.get('wob',1))
    LL=d.get('L',1); l=l*VG*1.14; l=l[...,None]*LL if getattr(LL,'ndim',0)==3 else l*LL
    im=light(im,l)
    if 'ray' in d:
        x,y,sw,fl=d['ray']; q=cone(x,y+120,-math.pi/2+sw,.62,1500,.34*fl); q=cv2.resize(q.astype(np.float32),((W//8+2)*8,(H//8+2)*8))[4:H+4,4:W+4]
        im=cv2.add(im,np.clip(q[...,None]*np.array([120,215,255]),0,255).astype(np.uint8))
    if 'over' in d:
        A,su,cx=full(im); d['over'](cx); su.flush(); im=A[...,:3].copy()
    for w in P['caps']:
        if w[1]<=T<w[2]:
            z=.72+.28*back((T-w[1])/.13); put(im,cap(w[0],CC[w[3]]),540,w[4],z,(-1.5 if len(w[0])%2 else 1.5)); break
    return im
if __name__=='__main__':
    import sys,time
    ts=[float(x) for x in sys.argv[2:]]; t0=time.time(); F=[cv2.resize(frame(t),None,fx=.36,fy=.36,interpolation=cv2.INTER_AREA) for t in ts]; print((time.time()-t0)/len(ts),'s/frame')
    n=6; F+= [np.zeros_like(F[0])]*((-len(F))%n); cv2.imwrite(sys.argv[1],np.vstack([np.hstack(F[i:i+n]) for i in range(0,len(F),n)]),[1,88])
