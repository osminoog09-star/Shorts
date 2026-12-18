"""Read the public Content Rewards catalogue and campaign pages. No session or private API."""
import re,datetime as dt,urllib.parse as url

import requests
from bs4 import BeautifulSoup
SITE="https://contentrewards.com"
INDEX=SITE+"/c/discover/clipping"
KEY=r"[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}"
def stamp():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')
def parse(data):
    s=BeautifulSoup(data,'html.parser')
    for el in s.select('script,style,noscript,template,nav,footer'): el.decompose()
    return s
def campaign_id(link):
    x=url.urlsplit(url.urljoin(SITE,link))
    if x.scheme!="https" or x.netloc!="contentrewards.com":return
    m=re.fullmatch(r"/c/campaigns/("+KEY+r")/?",x.path)
    if m:return m[1]
def discover(s):
    out={}
    for a in s.select('a[href]'):
        key=campaign_id(a['href'])
        if not key: continue
        label=a.get('aria-label','')
        name=re.sub(r'^(Preview|View) ','',label)
        if not name or not label.startswith(('Preview ','View ')):continue
        out[key]={'key':key,'title':name[:220],'card':a.get_text(' ',strip=True)[:500]}
    return list(out.values())
def detail(key,s):
    h=s.find('h1')
    if not h: raise ValueError('Title missing')
    title=h.get_text(' ',strip=True)
    text=list(s.stripped_strings)
    summary=next((x for x in text if 'Platforms:' in x and 'Status:' in x),'')
    if not summary or title not in text: raise ValueError('Unrecognised campaign page')
    platforms=summary.split('Platforms:')[1].split('.')[0].strip()
    status=summary.split('Status:')[-1].strip().rstrip('.')
    info=text[text.index(title)+1:]
    if 'Top clippers' in info:info=info[:info.index('Top clippers')]
    lines=[x for x in info if x not in ('Show more','Join Campaign','Show less','Apply now')]
    youtube=''
    for i,x in enumerate(lines):
        if x=='YouTube' and i+1<len(lines) and ('Per ' in lines[i+1] or 'per ' in lines[i+1].lower()):
            end=next((j for j in range(i+2,len(lines)) if lines[j] in ['Instagram','TikTok','X','Pay by country','Budget','Reference materials','YouTube']),i+10)
            youtube=' '.join(lines[i:min(end,i+12)])[:280];break
    links=[]
    for a in s.select('a[href]'):
        u=a.get('href','')
        if u.startswith('https://') and url.urlsplit(u).hostname not in {'contentrewards.com','whop.com'} and u not in links:
            links.append(u[:1800])
    return dict(key=key,title=title[:220],summary=summary[:850],youtube=youtube,platforms=platforms,status=status,
        rules=(summary+'\n\n'+'\n'.join(lines))[:24000],links=links[:25],locked=any('unlock' in x.lower() or 'visible once' in x.lower() for x in lines),checked=stamp())
class Blocked(Exception):pass
def fetch(session,address):
    session.cookies.clear()
    r=session.get(address,timeout=(6,15),allow_redirects=False,stream=True)
    with r:
        if r.status_code in (401,403,429) :raise Blocked('Access limited')
        r.raise_for_status()
        data=bytearray()
        for part in r.iter_content(65536):
            data.extend(part)
            if len(data)>6_000_000:raise ValueError('Oversized')
        return parse(data.decode('utf8','replace'))
