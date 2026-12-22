import sys,json,subprocess,multiprocessing as mp
from scenes import *
N=round(DUR*30); K=2
def go(k):
    import cv2; cv2.setNumThreads(1); a,b=N*k//K,N*(k+1)//K
    p=subprocess.Popen(f'ffmpeg -v error -y -f rawvideo -pix_fmt bgr24 -s 1080x1920 -r 30 -i - -c:v libx264 -crf 19 -preset medium -maxrate 11M -bufsize 16M -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -g 60 -threads 1 seg{k}.tmp.mp4'.split(),stdin=subprocess.PIPE)
    for i in range(a,b): p.stdin.write(np.ascontiguousarray(frame(i/30+1e-4)).tobytes())
    p.stdin.close(); assert p.wait()==0; subprocess.run(['mv',f'seg{k}.tmp.mp4',f'seg{k}.mp4'],check=True)
if __name__=='__main__':
    if len(sys.argv)>1: go(int(sys.argv[1])); sys.exit()
    P_=[subprocess.Popen(['python3','render.py',str(k)]) for k in range(K)]; assert all(p.wait()==0 for p in P_)
    open('l.txt','w').write(''.join(f"file 'seg{k}.mp4'\n" for k in range(K))); subprocess.run('ffmpeg -v error -y -f concat -i l.txt -c copy -movflags +faststart body.mp4'.split(),check=True)
