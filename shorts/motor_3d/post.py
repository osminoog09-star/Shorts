"""segments (silent path-traced) + overlay PNGs → graded 1080x1920 body. usage: post.py N out.mp4 [only frames…]"""
import cv2,numpy as np,subprocess,sys,json,glob
N=int(sys.argv[1]); out=sys.argv[2]; only=[int(x) for x in sys.argv[3:]]
ch=json.load(open('chunks.json')); wp=json.load(open('web/warp.json')); W,H=1080,1920; rg=np.random.default_rng(1)
tau=lambda t: float(np.interp(t,wp['n'],wp['o']))
yy,xx=np.mgrid[0:H,0:W].astype(np.float32); d=np.sqrt(((xx-W/2)/W)**2+((yy-H*.48)/H*1.25)**2); vig=np.clip(1.06-np.clip(d-.38,0,1)*.62,0,1.02)[...,None]
G=[cv2.merge([rg.normal(0,2.0,(H,W)).astype(np.float32)]*3) for _ in range(6)]
def grade(im,t):
    im=cv2.resize(im,(W,H),interpolation=cv2.INTER_LANCZOS4).astype(np.float32); bl=cv2.GaussianBlur(im,(0,0),1.6); im=np.clip(im+(im-bl)*.55,0,255)
    sm=cv2.resize(im,(W//4,H//4),interpolation=cv2.INTER_AREA); hot=np.clip(sm.max(2,keepdims=True)-168,0,90)/90*sm; g=cv2.GaussianBlur(hot,(0,0),9)*.34+cv2.GaussianBlur(hot,(0,0),34)*.40; im=255-(255-im)*(255-np.clip(cv2.resize(g,(W,H)),0,255))/255
    l=im@np.array([.114,.587,.299],np.float32); im=l[...,None]+(im-l[...,None])*1.20; x=np.clip(im,0,255)/255; x=x+.10*(x-.42)*x*(1-x)*4; im=x*255*vig
    if 26.73<t<28.2:   # blast: warm light spreading from the chamber, not a grey wash
        u=t-26.73; f=np.exp(-u*3.2); R_=420+900*u; q=np.exp(-(((xx-W/2)**2+(yy-1015)**2)/(2*R_*R_)))[...,None]*f
        add=q*np.array([60,150,255],np.float32)*.95; im=255-(255-np.clip(im,0,255))*(255-np.clip(add,0,255))/255; im=im+max(0,.06-u)*8*90
    return im
def comp(im,i):
    o=cv2.imread(f'ov/{i:05d}.png',cv2.IMREAD_UNCHANGED).astype(np.float32); a=o[...,3:]/255; im=im+G[i%6]; return np.clip(im*(1-a)+o[...,:3]*a,0,255).astype(np.uint8)
if only:
    for i in only:
        n=next(k for k,(a,b) in enumerate(ch) if a<=i<b); c=cv2.VideoCapture(f'seg/c{n}.mp4'); c.set(cv2.CAP_PROP_POS_FRAMES,i-ch[n][0]); im=c.read()[1]; cv2.imwrite(f'pv_{i}.jpg',comp(grade(im,tau(i/30)),i)) 
    sys.exit()
dup=set(json.load(open('dup.json')))   # frames whose shutter crosses a camera cut: hold the previous clean frame
ff=subprocess.Popen(f'ffmpeg -y -v error -f rawvideo -pix_fmt bgr24 -s {W}x{H} -r 30 -i - -c:v libx264 -crf 20 -maxrate 12M -bufsize 24M -preset fast -pix_fmt yuv420p -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc bt709 {out}'.split(),stdin=subprocess.PIPE); i=0
for n,(a,b) in enumerate(ch):
    c=cv2.VideoCapture(f'seg/c{n}.mp4'); assert i==a
    while i<b:
        ok,im=c.read(); assert ok,(n,i); im=last if i in dup else im; last=im; ff.stdin.write(comp(grade(im,tau(i/30)),i).tobytes()); i+=1
assert i==N; ff.stdin.close(); assert ff.wait()==0; print('ok',i)
