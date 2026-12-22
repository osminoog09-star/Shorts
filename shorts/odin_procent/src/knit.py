import numpy as np, cv2, math, cairocffi as cairo
W,H=1080,1920; MX,MY=60,80; SW,SH=12,10
FW,FH=W+2*MX,H+2*MY; NC,NR=FW//SW,FH//SH
rng=np.random.default_rng(7)
def _tile():
    ss=6; ys=(np.arange(SH*ss)+.5)/ss; xs=(np.arange(SW*ss)+.5)/ss
    X,Y=np.meshgrid(xs,ys); best=np.full(X.shape,-9.); sh=np.full(X.shape,.16); od=np.zeros(X.shape,int)
    for dr in(-1,0,1,2):
        for side in(0,1):
            ax,ay=(SW*.17,-SH*.62) ; bx,by=(SW*.455,SH*.86)
            if side: ax,bx=SW-ax,SW-bx
            oy=dr*SH; px,py=X-ax,Y-oy-ay; dx,dy=bx-ax,by-ay; L=math.hypot(dx,dy); ux,uy=dx/L,dy/L
            al=px*ux+py*uy; ac=(px*-uy+py*ux); a=al/L; r=SW*.235*np.sqrt(np.clip(1-(2*a-1)**4,0,1))+1e-6
            ins=(a>0)&(a<1)&(abs(ac)<r); d=np.clip(ac/r,-1,1)
            z=np.sqrt(1-d*d); nx=d*(-uy); ny=d*ux
            lit=.50+.50*z-.20*ny-.10*nx
            lit*=.86+.14*np.sin((al*1.15+ac*(1.3 if not side else -1.3))*1.9)
            lit*=np.clip(.62+1.1*a,0,1.02)
            pr=dr+.01*side
            m=ins&(pr>best); best[m]=pr; sh[m]=lit[m]; od[m]=dr
    shade=sh.reshape(SH,ss,SW,ss).mean((1,3)); own=od.reshape(SH,ss,SW,ss)[:,ss//2,:,ss//2]
    return shade,own
S,O=_tile()
shade=np.tile(S,(NR,NC)); own=np.tile(O,(NR,NC))
yy,xx=np.mgrid[0:FH,0:FW]; ROW=np.clip(yy//SH+own,0,NR-1); COL=xx//SW; IDX=(ROW*NC+COL).astype(np.int32)
per=1+rng.normal(0,.045,(NR,NC)); shade=shade*per.ravel()[IDX]
# ворс
f=np.zeros((FH,FW),np.uint8)
for _ in range(15000):
    x,y=rng.integers(0,FW),rng.integers(0,FH); a=rng.uniform(0,6.28); l=rng.uniform(5,15); b=a+rng.uniform(-.9,.9)
    p=np.array([[x,y],[x+l*math.cos(a),y+l*math.sin(a)],[x+l*math.cos(a)+l*math.cos(b),y+l*math.sin(a)+l*math.sin(b)]],np.int32)
    cv2.polylines(f,[p],False,int(rng.integers(60,170)),1,cv2.LINE_AA)
shade=np.clip(shade*1.16+cv2.GaussianBlur(f,(0,0),.6)/255*.30,0,1.45)
SHQ=np.clip(shade*170,0,255).astype(np.uint8); SH3=cv2.merge([SHQ]*3)

def art():
    s=cairo.ImageSurface(cairo.FORMAT_ARGB32,NC,NR); c=cairo.Context(s); c.set_antialias(cairo.ANTIALIAS_NONE)
    c.scale(1/SW,1/SH); c.translate(MX,MY); return s,c
def cells(s):
    s.flush(); return np.frombuffer(bytes(s.get_data()),np.uint8).reshape(NR,s.get_stride()//4,4)[:,:NC,:3]
def cloth(cell,mask=None,back=(14,8,10)):
    img=cell.reshape(-1,3)[IDX]                       # BGR, владелец петли
    img=cv2.multiply(img,SH3,scale=1/170)
    if mask is not None:
        m=(mask.astype(np.uint8)*255).ravel()[IDX]
        q=cv2.resize(m,(FW//4,FH//4)); sh=cv2.resize(cv2.GaussianBlur(np.roll(q,(7,4),(0,1)),(0,0),6),(FW,FH))
        bg=np.empty_like(img); bg[:]=back; 
        bg=cv2.addWeighted(bg,1,bg,0,0)
        k=(m>127); img=np.where(k[...,None],img,cv2.multiply(bg,cv2.merge([255-sh//2]*3),scale=1/255))
    return img
gx,gy=np.meshgrid(np.arange(W//8+2)*8.,np.arange(H//8+2)*8.)
def lens(img,t,zoom=1,cx=540,cy=900,dx=0,dy=0,rot=0,wob=1.):
    """камера + складки ткани"""
    ph=t*.9
    a=np.sin(gx*.0042+gy*.0026+ph)+.6*np.sin(gx*-.0061+gy*.0047-ph*1.3+1)
    dxw=wob*5*np.cos(gx*.0042+gy*.0026+ph); dyw=wob*5*np.cos(gx*-.0061+gy*.0047-ph*1.3+1)
    x=(gx-cx); y=(gy-cy); cr,sr=math.cos(rot),math.sin(rot)
    mx=(x*cr+y*sr)/zoom+cx+dx+dxw+MX; my=(-x*sr+y*cr)/zoom+cy+dy+dyw+MY
    M=lambda m:cv2.resize(m.astype(np.float32),((W//8+2)*8,(H//8+2)*8),interpolation=cv2.INTER_LINEAR)[4:H+4,4:W+4]
    # поправка на центры пикселей при увеличении
    mx=M(mx)+.5/zoom; my=M(my)+.5/zoom
    out=cv2.remap(img,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
    l=1+.075*wob*np.cos(gx*.0042+gy*.0026+ph+.8)+.05*wob*np.cos(gx*-.0061+gy*.0047-ph*1.3)
    return out,l
def light(img,l):
    q=np.clip(l*128,0,255).astype(np.uint8) if l.ndim==2 else np.clip(l*128,0,255).astype(np.uint8)
    q=cv2.resize(q,((W//8+2)*8,(H//8+2)*8))[4:H+4,4:W+4]
    if q.ndim==2:q=cv2.merge([q]*3)
    return cv2.multiply(img,q,scale=1/128)
def vign():
    d=np.hypot((gx-540)/900,(gy-960)/1500); return np.clip(1.08-.45*d**2.2,0,2)
VG=vign()

def full(img):
    a=cv2.cvtColor(img,cv2.COLOR_BGR2BGRA); a=np.ascontiguousarray(a)
    s=cairo.ImageSurface(cairo.FORMAT_ARGB32,img.shape[1],img.shape[0],data=memoryview(a).cast('B')); return a,s,cairo.Context(s)
def hexc(h): h=h.lstrip('#'); return tuple(int(h[i:i+2],16)/255 for i in(0,2,4))
def yarn(c,pts,w,col):
    """нитка: тень, тело, скрутка"""
    P=np.array(pts,float); r,g,b=hexc(col)
    def path(ox=0,oy=0):
        c.move_to(P[0][0]+ox,P[0][1]+oy)
        for i in range(1,len(P)-1):
            m=(P[i]+P[i+1])/2; c.curve_to(*(P[i]*2/3+np.array(c.get_current_point())/3+np.array([ox,oy])*0),*(P[i]*2/3+m/3+[ox,oy]),m[0]+ox,m[1]+oy)
        c.line_to(P[-1][0]+ox,P[-1][1]+oy)
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    path(6,10); c.set_source_rgba(0,0,0,.45); c.set_line_width(w*1.1); c.stroke()
    path(); c.set_source_rgb(r*.5,g*.5,b*.5); c.set_line_width(w); c.stroke()
    path(); c.set_source_rgb(r,g,b); c.set_line_width(w*.78); c.stroke()
    # скрутка
    c.save(); 
    seg=np.diff(P,axis=0); L=np.hypot(*seg.T); cum=np.r_[0,np.cumsum(L)]; n=int(cum[-1]/(w*.62))
    for k in range(n):
        d=k*w*.62; i=min(np.searchsorted(cum,d,'right')-1,len(L)-1); u=seg[i]/max(L[i],1e-6); p=P[i]+u*(d-cum[i]); v=np.array([-u[1],u[0]])
        a=p-v*w*.33-u*w*.22; e=p+v*w*.33+u*w*.22
        c.move_to(*a); c.line_to(*e); c.set_source_rgba(r*.45,g*.45,b*.45,.75); c.set_line_width(w*.11); c.stroke()
        c.move_to(*(a+u*w*.16)); c.line_to(*(e+u*w*.16)); c.set_source_rgba(min(1,r*1.25+.1),min(1,g*1.25+.1),min(1,b*1.25+.1),.6); c.set_line_width(w*.1); c.stroke()
    c.restore()
