"""coverage.py "key|query" ... — how many Russian Shorts already cover a topic (YouTube search, filter <4 min)."""
import json,subprocess,sys,re,urllib.parse
sys.stdout.reconfigure(encoding='utf-8')
cyr=re.compile('[а-яё]',re.I)
for arg in sys.argv[1:]:
    key,q=arg.split('|',1)
    url='https://www.youtube.com/results?search_query='+urllib.parse.quote(q)+'&sp=EgIYAQ%253D%253D'
    r=subprocess.run(['yt-dlp','--flat-playlist','-J','--no-warnings','--playlist-end','25',url],capture_output=True,text=True,encoding='utf-8')
    try: es=json.loads(r.stdout).get('entries') or []
    except Exception: print(key,'| fail'); continue
    words=[w for w in q.lower().split() if len(w)>3][:2]
    hit=[e for e in es if cyr.search(e.get('title') or '') and any(w[:5] in (e.get('title') or '').lower() for w in words)]
    v=sorted([e.get('view_count') or 0 for e in hit],reverse=True)
    top=hit[0]['title'][:60] if hit else ''
    print(f"{key:18} | ru-видео {len(hit):2} | сумма {sum(v):>10} | макс {v[0] if v else 0:>9} | {top}")
