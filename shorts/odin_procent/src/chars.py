import math
from knit import hexc,SW,SH,MX,MY,W,H
PI=math.pi
C=dict(red='#c8202f',dred='#8e1220',ddred='#5c0b17',cream='#f6e8cf',white='#fffaf0',ink='#1c1420',brown='#5a3320',must='#3a2117',gray='#d9d3cc',
 coral='#ff6a4d',dcoral='#c9402f',teal='#0f6f78',dteal='#0a4c57',lteal='#36a7a6',mint='#8fd6b0',dmint='#4d9a7c',slate='#39465f',dslate='#283249',
 yel='#ffc928',dyel='#d9930c',lyel='#fff0a0',pur='#4a2470',dpur='#321550',lpur='#7d49ab',pink='#f0719a',dpink='#c43d70',lpink='#ffb3c8',
 skin='#f7bf98',dskin='#dd9670',lip='#d41f45',hair='#8a3d1f',dhair='#5f2712',navy='#14234a',dnavy='#0c1632',snow='#e9f1ff',green='#2f8f57',dgreen='#1d6040',blue='#3f7fd8',tong='#ee5d74',jacket='#d6452c')
def col(c,k): c.set_source_rgb(*hexc(C.get(k,k)))
def ell(c,x,y,rx,ry,k):
    c.save(); c.translate(x,y); c.scale(max(rx,.1),max(ry,.1)); c.arc(0,0,1,0,2*PI); c.restore(); col(c,k); c.fill()
def rr(c,x,y,w,h,r,k):
    r=min(r,w/2,h/2); c.new_sub_path(); c.arc(x+w-r,y+r,r,-PI/2,0); c.arc(x+w-r,y+h-r,r,0,PI/2); c.arc(x+r,y+h-r,r,PI/2,PI); c.arc(x+r,y+r,r,PI,1.5*PI); c.close_path(); col(c,k); c.fill()
def poly(c,p,k):
    c.move_to(*p[0]); [c.line_to(*q) for q in p[1:]]; c.close_path(); col(c,k); c.fill()
def ln(c,p,w,k):
    c.set_line_cap(1); c.set_line_join(1); c.move_to(*p[0]); [c.line_to(*q) for q in p[1:]]; col(c,k); c.set_line_width(w); c.stroke()
class at:
    def __init__(s,c,x,y,sx=1,sy=None,rot=0): s.a=(c,x,y,sx,sy if sy else sx,rot)
    def __enter__(s): c,x,y,sx,sy,r=s.a; c.save(); c.translate(x,y); c.rotate(r); c.scale(sx,sy); return c
    def __exit__(s,*a): s.a[0].restore()
def eye(c,x,y,r,look=(0,0),lid=0,pr=.42,lidk='cream',rim='ink',sq=1.12):
    ell(c,x,y,r+13,r*sq+13,rim); ell(c,x,y,r,r*sq,'white')
    ell(c,x+look[0]*r*.5,y+look[1]*r*.55,r*pr,r*pr*1.12,'ink')
    if r>45: ell(c,x+look[0]*r*.5-r*.14,y+look[1]*r*.55-r*.18,r*.13,r*.14,'white')
    if lid>0:
        c.save(); c.rectangle(x-r-16,y-r*sq-16,2*r+32,(2*r*sq+32)*lid); c.clip(); ell(c,x,y,r+13,r*sq+13,lidk); c.restore()
        yl=y-r*sq-16+(2*r*sq+32)*lid
        if lid<.95: ln(c,[(x-r*.95,yl),(x+r*.95,yl)],14,rim)
        else: ln(c,[(x-r,y),(x+r,y)],16,rim)
def mouth(c,x,y,w,o,smile=0,teeth=True,k='ink'):
    """o 0..1 раскрытие"""
    if o<.12: 
        ln(c,[(x-w*.5,y-smile*18),(x-w*.2,y+smile*10),(x+w*.2,y+smile*10),(x+w*.5,y-smile*18)],17,k); return
    h=26+o*w*.62; ww=w*(.62+.2*o)
    rr(c,x-ww/2-6,y-h*.35,ww+12,h+6,h*.48,k)
    if teeth and o>.3: rr(c,x-ww*.36,y-h*.35+9,ww*.72,min(24,h*.24),8,'white')
    if o>.4: ell(c,x,y+h*.5,ww*.28,h*.17,'tong')

def battery(c,x,y,s=1,m=0,look=(0,0),brow=1,lid=0,wide=1,squash=0,rot=0,lvl=.05,arms=0,hold=0,red=True):
    """Батя-рейка: 520x820, центр"""
    with at(c,x,y,s*(1+squash*.5),s*(1-squash),rot):
        if arms:
            for sg in(-1,1):
                a=arms; ln(c,[(sg*250,40),(sg*340,40-60*a),(sg*(330+30*a),60-250*a)],44,'cream'); ell(c,sg*(330+30*a),60-260*a,44,46,'cream')
        rr(c,-105,-478,210,110,34,'ink'); rr(c,-88,-462,176,100,26,'cream')
        rr(c,-282,-402,564,824,96,'ink'); rr(c,-262,-382,524,784,80,'cream'); rr(c,-212,-332,424,684,50,'#5b2334')
        h=640*lvl+14; rr(c,-190,332-h,380,h,16,'#ff2f3d')
        w=74*wide
        ex=108
        if hold:
            ell(c,-150,90,80,66,'#ff8a7a'); ell(c,150,90,80,66,'#ff8a7a')
        eye(c,-ex,-118,w,look,lid,.36 if wide>1 else .42,'cream'); eye(c,ex,-118,w,look,lid,.36 if wide>1 else .42,'cream')
        by=-118-w*1.12-34
        ln(c,[(-ex-72,by-26*brow),(-ex+62,by+34*brow)],36,'gray'); ln(c,[(ex+72,by-26*brow),(ex-62,by+34*brow)],36,'gray')
        if hold: ell(c,0,150,26,22,'ink')
        else: mouth(c,0,140,250,m,-1)
        ell(c,0,18,48,38,'#ff9a86')
        lift=m*18
        poly(c,[(0,42-lift*.3),(-70,30-lift),(-168,96-lift),(-204,64-lift),(-196,128-lift),(-90,128-lift*.5),(0,92-lift*.3),(90,128-lift*.5),(196,128-lift),(204,64-lift),(168,96-lift),(70,30-lift)],'gray')
def navi(c,x,y,s=1,m=0,look=(0,0),brow=0,lid=0,squash=0,rot=0,wide=1,hold=0):
    with at(c,x,y,s*(1+squash*.5),s*(1-squash),rot):
        for k,d in(('ink',20),('coral',0)):
            c.new_path(); c.arc(0,-90,300+d,PI*.86,PI*2.14); c.line_to(0,470+d*1.6); c.close_path(); col(c,k); c.fill()
        ell(c,0,-90,232,226,'cream')
        # чёлка и гарнитура
        c.save(); c.arc(0,-90,236,0,2*PI); c.clip(); poly(c,[(-260,-400),(260,-400),(260,-190),(120,-236),(10,-190),(-90,-240),(-260,-170)],'dcoral'); c.restore()
        c.arc(0,-90,268,PI*1.02,PI*1.98); col(c,'ink'); c.set_line_width(26); c.stroke()
        rr(c,-318,-150,74,130,30,'ink'); rr(c,244,-150,74,130,30,'ink'); ln(c,[(-280,-20),(-250,90),(-120,128)],15,'ink'); ell(c,-112,128,24,20,'ink')
        w=60*wide
        for sg in(-1,1):
            eye(c,sg*92,-100,w,look,lid,.5,'cream')
            for j,(a,b) in enumerate(((44,-52),(66,-26))): ln(c,[(sg*(92+a),-100+b),(sg*(92+a+32),-100+b-26)],13,'ink')
            ln(c,[(sg*150,-205-brow*24),(sg*48,-205+brow*22)],20,'ink')
        ell(c,-160,-10,34,22,'lpink'); ell(c,160,-10,34,22,'lpink')
        if hold: ell(c,0,40,20,18,'lip')
        else:
            if m<.12: ln(c,[(-46,32),(0,42),(46,32)],22,'lip')
            else: mouth(c,0,42,170,m,0,k='lip')
def upd(c,x,y,s=1,m=0,look=(0,0),lid=.45,spin=0,rot=0,hold=0,prog=None,squash=0):
    with at(c,x,y,s*(1+squash*.5),s*(1-squash),rot):
        for k,d in(('ink',18),('dmint',0)):
            for i in range(10):
                a=spin+i*PI/5; c.save(); c.rotate(a); rr(c,-52-d,-372-d,104+2*d,120+2*d,20,k); c.restore()
            ell(c,0,0,290+d,284+d,k)
        ell(c,0,0,262,256,'mint')
        for sg in(-1,1): eye(c,sg*98,-50,62,look,lid,.42,'mint')
        for sg in(-1,1):
            c.arc(sg*98,-50,88,0,2*PI); col(c,'ink'); c.set_line_width(17); c.stroke()
        ln(c,[(-14,-54),(14,-54)],16,'ink'); ln(c,[(-160,-164),(-40,-158)],18,'ink'); ln(c,[(160,-164),(40,-158)],18,'ink')
        if hold: ell(c,-120,60,46,36,'#ffb3a0'); ell(c,120,60,46,36,'#ffb3a0'); ell(c,0,96,18,16,'ink')
        else: mouth(c,0,86,150,m*.8,0)
        poly(c,[(-34,268),(34,268),(20,308),(48,430),(0,480),(-48,430),(-20,308)],'red')
def torch(c,x,y,s=1,m=0,look=(0,0),squash=0,rot=0,hold=0,lid=0,smile=1,on=1):
    with at(c,x,y,s*(1+squash*.5),s*(1-squash),rot):
        for k,d in(('ink',20),('yel',0)):
            poly(c,[(-250-d,-400-d),(250+d,-400-d),(190+d,-190),(190+d,400),(-190-d,400),(-190-d,-190)],k); rr(c,-190-d,300,380+2*d,130+d,60,k)
        rr(c,-262,-470,524,96,30,'ink'); rr(c,-240,-452,480,62,20,'lyel' if on else 'slate')
        poly(c,[(-190,-206),(190,-206),(190,-172),(-190,-172)],'dyel')
        rr(c,-58,232,116,130,34,'ink'); rr(c,-40,250,80,64,20,'red')
        eye(c,-86,-66,76,(look[0]-.25,look[1]+.2),lid,.34,'yel'); eye(c,92,-78,60,(look[0]+.45,look[1]-.35),lid,.38,'yel')
        ln(c,[(-150,-196),(-40,-182)],20,'brown'); ln(c,[(44,-190),(150,-176)],20,'brown')
        if hold: ell(c,-120,80,54,46,'#ff9d3a'); ell(c,120,80,54,46,'#ff9d3a'); ell(c,0,100,18,16,'ink')
        elif m<.12:
            ln(c,[(-100,70),(-50,112),(50,112),(100,70)],20,'ink'); rr(c,-28,112,34,38,6,'white')
        else:
            mouth(c,0,96,210,m,1,teeth=False); rr(c,-26,96-(26+m*130)*.35+8,36,34,6,'white')
def mom(c,x,y,s=1,m=0,look=(0,0),brow=0,lid=0,rot=0,coat=0,phone=1,squash=0,happy=0):
    with at(c,x,y,s*(1+squash*.5),s*(1-squash),rot):
        # плечи
        if coat: rr(c,-400,330,800,700,210,'ink'); rr(c,-380,350,760,700,200,'#7a2d5e'); rr(c,-230,300,460,120,60,'#d9c2a8'); ln(c,[(0,430),(0,900)],16,'ink'); [ell(c,50,520+i*130,22,22,'yel') for i in range(3)]
        else: rr(c,-370,350,740,700,200,'ink'); rr(c,-350,370,700,700,190,'#5a3f9c'); [ell(c,a,b,26,24,'yel') for a,b in((-220,520),(-90,600),(80,540),(210,610),(-10,470))]
        rr(c,-80,230,160,170,60,'dskin')
        # кудри
        import random; R=random.Random(3)
        cur=[(PI*(.92+1.16*i/12)) for i in range(13)]
        for a in cur: ell(c,math.cos(a)*262,-70+math.sin(a)*270,104,98,'ink')
        for a in cur: ell(c,math.cos(a)*262,-70+math.sin(a)*270,86,80,'hair')
        for sg in(-1,1): ell(c,sg*270,90,96,100,'ink'); ell(c,sg*270,90,78,82,'hair')
        ell(c,0,-190,250,170,'hair')
        for a in cur[::2]: ell(c,math.cos(a)*255-12,-82+math.sin(a)*262,34,28,'#b8592f')
        ell(c,0,30,238,264,'dskin'); ell(c,0,24,226,250,'skin')
        for i in range(5): ell(c,-180+i*90,-196+abs(i-2)*16,72,56,'hair')
        if coat:
            ell(c,20,-300,300,120,'ink'); ell(c,20,-306,280,102,'red'); ell(c,30,-412,26,26,'red'); rr(c,-228,-262,456,60,26,'dred')
        ell(c,-140,110,44,30,'#f58f86'); ell(c,140,110,44,30,'#f58f86')
        for sg in(-1,1):
            if happy>.5 and lid==0:
                ln(c,[(sg*96-44,14),(sg*96,-28),(sg*96+44,14)],22,'ink')
            else: eye(c,sg*96,-6,56,look,lid,.5,'#8fc3ff')
            c.arc(sg*96,-4,86,0,2*PI); col(c,'#e23b5a'); c.set_line_width(18); c.stroke()
            ln(c,[(sg*160,-128-brow*22),(sg*46,-128+brow*26)],22,'dhair')
        ln(c,[(-12,-8),(12,-8)],16,'#e23b5a')
        ell(c,0,70,32,24,'dskin')
        for sg in(-1,1): ell(c,sg*238,120,20,24,'yel')
        if m<.12: ln(c,[(-60,146),(0,(166 if brow<=0 else 140)),(60,146)],28,'lip')
        else: mouth(c,0,150,190,m,0,k='lip')
        if phone:
            ln(c,[(330,760),(390,420),(318,190)],96,'ink'); ln(c,[(330,760),(390,420),(318,190)],72,'#5a3f9c' if not coat else '#7a2d5e')
            c.save(); c.translate(284,90); c.rotate(.16); rr(c,-46,-190,92,350,34,'ink'); rr(c,-30,-172,60,314,22,'#39465f'); c.restore()
            ell(c,318,150,64,72,'skin'); [ell(c,268,105+i*36,30,17,'skin') for i in range(4)]
# ---------- орнаменты
M={}
M['bat']=["..11..","111111","1....1","1....1","122221","111111"]
M['bolt']=["...11.","..11..",".1111.","..11..",".11...",".1...."]
M['heart']=[".11.11.","1111111","1111111",".11111.","..111..","...1..."]
M['snow']=["1..1..1",".1.1.1.","..111..","1111111","..111..",".1.1.1.","1..1..1"]
M['fir']=["....1....","...111...","..11111..","...111...","..11111..",".1111111.","..11111..",".1111111.","111111111","....2....","....2...."]
M['pin']=[".111.","11111","12221","11111",".111.","..1.."]
M['gear']=["1.1.1",".111.","11.11",".111.","1.1.1"]
M['mom']=["...3333...","..333333..",".33333333.",".32222223.",".32722723.",".32222223.","..222422..","...2222...","..111111..",".11111111.","1111111111","1.111111.2","2.111111.5","..111111.5",".111111155",".111111155","..2....2..",".66...66.."]
def motif(c,name,cx,cy,k,n=1,flip=False):
    A=M[name]; w,h=len(A[0]),len(A)
    x0=round((cx+MX)/SW-w*n/2)*SW-MX; y0=round((cy+MY)/SH-h*n/2)*SH-MY
    for j,r in enumerate(A):
        for i,ch in enumerate(r[::-1] if flip else r):
            if ch!='.': col(c,k.get(ch,'ink')); c.rectangle(x0+i*n*SW,y0+j*n*SH,n*SW,n*SH); c.fill()
def fill(c,k): col(c,k); c.rectangle(-MX,-MY,W+2*MX,H+2*MY); c.fill()
def zig(c,y,k,h=4,p=8,ph=0):
    col(c,k)
    for i in range(-5,W//SW+6):
        a=(i+ph)%(2*p); d=(a if a<p else 2*p-a)*h//p
        c.rectangle(i*SW,y+d*SH,SW,SH*2); c.fill()
def bar(c,y,n,k): col(c,k); c.rectangle(-MX,round((y+MY)/SH)*SH-MY,W+2*MX,n*SH); c.fill()
def sweater(c,bg,dk,lt,mot,t=0,top=90,bot=1590,lice=True,row=2,step=None):
    step=step or (len(M[mot][0])+2)*row*SW; off=round(t*20/SW)*SW%step
    fill(c,bg)
    if lice:
        col(c,dk)
        for j in range(0,30):
            for i in range(-1,17): c.rectangle(i*6*SW+(j%2)*3*SW,j*7*SH-MY,SW,SH); c.fill()
    for y,s in((top,1),(bot,-1)):
        bar(c,y-70,17,dk); bar(c,y-90,1,lt); bar(c,y+110,1,lt); zig(c,y-150 if s>0 else y+140,lt)
        for i in range(-2,10): motif(c,mot,i*step+20+s*off,y+16,{'1':lt,'2':bg,'3':lt},row)
