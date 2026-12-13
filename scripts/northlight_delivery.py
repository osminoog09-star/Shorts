"""Checked private delivery to the primary RU channel. 'inspect' is read only.
Only data from the private studio folder with a matching digest may be submitted.
Reuse youtube_direct.py for reservation, private upload and verified scheduling.
"""
from pathlib import Path
import os,json,hashlib,datetime as dt,subprocess,re,sys,time
import requests
import youtube_direct as yt
from voice_private_io import approved,refresh_access_token,upload_file

DRIVE='https://www.googleapis.com/drive/v3/files'
root=Path(os.environ['RUNNER_TEMP'])/'nl-publish'
def require(ok,why):
    if not ok:raise SystemExit(why)
def api(path,token,**params):
    r=requests.get(path,params=params,headers={'Authorization':'Bearer '+token},timeout=50)
    require(r.ok,'Provider read failed: '+str(r.status_code)+' '+path.split('/')[-1])
    return r.json()
def get_file(parent,name,digest,max_size):
    require(re.fullmatch(r'[a-zA-Z0-9_.-]+',name) and re.fullmatch('[a-f0-9]{64}',digest),'Invalid source')
    items=api(DRIVE,dr,q=f"'{parent}' in parents and name = '{name}' and trashed=false",
              fields='files(id,shared,ownedByMe,parents,size,sha256Checksum)')['files']
    items=[x for x in items if x.get('sha256Checksum')==digest and int(x['size'])<=max_size and
           x.get('shared') is False and x.get('ownedByMe') is True and x.get('parents')==[parent]]
    require(len(items)==1,'Expected one owner-only asset with the approved digest')
    r=requests.get(DRIVE+'/'+items[0]['id'],params={'alt':'media'},headers={'Authorization':'Bearer '+dr},timeout=150)
    require(r.ok and hashlib.sha256(r.content).hexdigest()==digest,'Private asset integrity')
    return r.content
def instant(s):
    return dt.datetime.fromisoformat(s.replace('Z','+00:00')).astimezone(yt.TZ)
def page(path,**params):
    while True:
        r=api(yt.API+path,token,**params)
        yield from r.get('items',[])
        if not r.get('nextPageToken'):break
        params['pageToken']=r['nextPageToken']
def calendar(ignore=''):
    channel=api(yt.API+'/channels',token,part='contentDetails',mine='true')['items']
    uploads=next(c['contentDetails']['relatedPlaylists']['uploads'] for c in channel if c['id']==yt.RU_ID)
    ids=[v['contentDetails']['videoId'] for v in page('/playlistItems',part='contentDetails',playlistId=uploads,maxResults=50)]
    taken=set()
    count=0
    for i in range(0,len(ids),50):
        items=api(yt.API+'/videos',token,part='snippet,status',id=','.join(ids[i:i+50]))['items']
        require(len(items)==len(set(ids[i:i+50])),'Incomplete video status list')
        for v in items:
            if v['id']==ignore:continue
            require(v['snippet']['channelId']==yt.RU_ID,'Unexpected channel')
            count+=1
            require(v['snippet']['title']!=meta['title'],'Same title exists: inspect the channel before continuing')
            st=v['status']
            if st.get('publishAt'):
                taken.add(instant(st['publishAt']).date())
            if st.get('privacyStatus')=='public':
                taken.add(instant(v['snippet']['publishedAt']).date())
    for item in yt.load_json('publishing/queue.json')['items']:
        if item.get('slot') and item.get('status') in ('scheduled','published','queued') and item.get('channel','ru')=='ru':
            taken.add(instant(item['slot']).date())
    for q in yt.QUEUE.glob('*.json'):
        if q.stem==key:continue
        row=yt.load_json(q)
        if row.get('channel')=='ru' and row.get('publish_at'):taken.add(instant(row['publish_at']).date())
    for row in yt.load_json('publishing/schedule_requests.json')['requests'].values():
        if row.get('at') and row.get('channel','ru')=='ru':taken.add(instant(row['at']).date())
    today=dt.datetime.now(yt.TZ)
    slots=yt.load_json('publishing/best_times.json')['daily_best']
    start=dt.date.fromisoformat(brief['start_day'])
    for j in range(60):
        day=start+dt.timedelta(days=j)
        date=dt.datetime.combine(day,dt.time.fromisoformat(slots[day.strftime('%a').lower()]),tzinfo=yt.TZ)
        if day not in taken and date>today+dt.timedelta(minutes=50):
            return date,count
    raise SystemExit('No empty date')
def save_private(record,suffix):
    f=root/(key+'_'+suffix+'.json')
    yt.atomic_json(f,record)
    upload_file(parent,f,dr)
def call(mode,*args):
    r=subprocess.run([sys.executable,'scripts/youtube_direct.py',mode,'--manifest',str(fmanifest),*args],capture_output=True,text=True)
    if r.returncode:
        reason=(r.stderr+r.stdout)
        code=re.findall(r'HTTP [0-9]{3}',reason)
        raise SystemExit('Studio operation failed: '+mode+' '+str(code)+'; verify any partial result before retry')
def guard():
    path=Path('requests/receipts')/(key+'.json')
    require(not path.exists(),'Reserved job')
    yt.atomic_json(path,{'reserved':True,'sha256':brief['source']['sha256'],'metadata_digest':req['digest']})
    for args in [['add','--sparse',str(path)],['commit','-m','Reserve exact owner-approved private upload before send'],['push','origin','HEAD:'+os.environ['GITHUB_REF']]]:
        subprocess.run(['git',*args],check=True)
def add_playlist(vid):
    lists=[p for p in page('/playlists',part='snippet',mine='true',maxResults=50) if p['snippet']['title'].strip()==brief.get('playlist') and p['snippet']['channelId']==yt.RU_ID]
    if len(lists)!=1:return 'not_matched'
    pid=lists[0]['id']
    if api(yt.API+'/playlistItems',token,part='id',playlistId=pid,videoId=vid).get('items'):return 'present'
    r=requests.post(yt.API+'/playlistItems',params={'part':'snippet'},headers={'Authorization':'Bearer '+token},
           json={'snippet':{'playlistId':pid,'resourceId':{'kind':'youtube#video','videoId':vid}}},timeout=50)
    if not r.ok:return 'not_added'
    return 'verified' if api(yt.API+'/playlistItems',token,part='id',playlistId=pid,videoId=vid).get('items') else 'unverified'
def confirm_playlist():
    raw=get_file(parent,key+'_scheduled.json',req['receipt_digest'],64000)
    saved=json.loads(raw)
    vid=saved['video_id']
    require(saved.get('source_sha256')==brief['source']['sha256'] and saved.get('channel_id')==yt.RU_ID,'Mismatch with confirmed upload')
    check=api(yt.API+'/videos',token,part='status,snippet',id=vid)['items'][0]
    require(check['snippet']['channelId']==yt.RU_ID and check['snippet']['title']==meta['title']
            and instant(check['status']['publishAt'])==instant(saved['slot']),'Schedule changed')
    lists=[p for p in page('/playlists',part='snippet',mine='true',maxResults=50)
      if p['snippet']['channelId']==yt.RU_ID and p['snippet']['title'].strip()==brief.get('playlist')]
    result='no_unique_match'
    if len(lists)==1:
        pid=lists[0]['id']
        def listed():
            return any(v.get('contentDetails',{}).get('videoId')==vid for v in page('/playlistItems',part='contentDetails',playlistId=pid,maxResults=50))
        result='present' if listed() else 'absent'
        if result=='absent' and req.get('assign_if_missing') is True:
            r=requests.post(yt.API+'/playlistItems',params={'part':'snippet'},headers={'Authorization':'Bearer '+token},
                 json={'snippet':{'playlistId':pid,'resourceId':{'kind':'youtube#video','videoId':vid}}},timeout=50)
            if r.ok:
                time.sleep(2)
                result='verified' if listed() else 'pending'
            else:result='not_added_'+str(r.status_code)
    save_private({'video_id':vid,'playlist':result,'playlist_id':lists[0]['id'] if len(lists)==1 else None,
                  'slot':saved['slot'],'privacy':check['status']['privacyStatus']},'playlist')

def deliver():
    require(req.get('action')=='schedule_reviewed' and date.isoformat()==req.get('expected_slot') and req.get('sha256')==brief['source']['sha256'],'Mismatch with exact release request')
    require(not yt.receipt_path(fmanifest).exists() and not fmanifest.exists(),'A previous manifest already exists')
    require(not yt.load_json('publishing/queue.json').get('paused',True),'Publication paused')
    name=brief['source']['name']
    require(name.endswith('.mp4'),'MP4 expected')
    blob=get_file(parent,name,req['sha256'],100*1024*1024)
    video=Path('videos')/(key+'.mp4')
    require(not video.exists(),'Refusing to overwrite an existing file')
    video.parent.mkdir(exist_ok=True)
    video.write_bytes(blob)
    data={'channel':'ru','source':{'type':'repo','path':str(video),'sha256':req['sha256']},'metadata':meta}
    yt.validate_queue(fmanifest,{**data,'publish_at':date.isoformat()},channels)
    yt.atomic_json(fmanifest,data)
    call('check')
    call('preflight','--video-file',str(video))
    call('reserve')
    guard()
    call('send','--video-file',str(video))
    private=yt.load_json(yt.receipt_path(fmanifest))
    vid=private['video_id']
    save_private({**private,'source_sha256':req['sha256']},'private')
    print('PRIVATE confirmed and stored',flush=True)
    for i in range(28):
        time.sleep(6)
        result=api(yt.API+'/videos',token,part='snippet,status,processingDetails,contentDetails',id=vid)['items']
        if not result:continue
        v=result[0]
        require(v['snippet']['channelId']==yt.RU_ID and v['status']['privacyStatus']=='private' and not v['status'].get('publishAt'),'Review state changed')
        require(v['status']['uploadStatus'] not in ('failed','rejected','deleted'),'Rejected during processing')
        if v['status']['uploadStatus']=='processed':break
    else: raise SystemExit('Processing pending. Resume this upload only.')
    require(calendar(vid)[0]==date,'Calendar changed; retained private copy')
    data['source']={'type':'uploaded','video_id':vid,'sha256':req['sha256']}
    data['publish_at']=date.isoformat()
    yt.atomic_json(fmanifest,data)
    yt.atomic_json(yt.receipt_path(fmanifest),{**private,'source_sha256':req['sha256']})
    call('schedule','--expected-publish-at',date.isoformat())
    print('Schedule readback confirmed',flush=True)
    try:playlist=add_playlist(vid)
    except Exception:playlist='unverified'
    readback=api(yt.API+'/videos',token,part='status,snippet,contentDetails',id=vid)['items'][0]
    require(readback['status']['privacyStatus']=='private' and instant(readback['status']['publishAt'])==date
       and readback['snippet']['title']==meta['title'] and readback['snippet']['channelId']==yt.RU_ID,'Review readback manually')
    save_private({**yt.load_json(yt.receipt_path(fmanifest)),'duration':readback['contentDetails']['duration'],
                  'playlist':playlist,'channel_id':yt.RU_ID,'slot':date.isoformat(),'manifest':data},'scheduled')
    print('Receipt saved privately',flush=True)

if __name__=='__main__':
    root.mkdir(exist_ok=True)
    req=yt.load_json(os.environ['NL_REQUEST'])
    key=req['key']
    require(re.fullmatch(r'nl_[a-z0-9_]{3,48}',key),'Invalid key')
    channels=yt.load_json(yt.CHANNELS)
    require(channels['ru']==yt.RU_ID,'Wrong target')
    dr=refresh_access_token(os.environ)
    parent=api(DRIVE+'/'+approved()['voice_out_folder_id'],dr,fields='parents')['parents'][0]
    brief=json.loads(get_file(parent,key+'.json',req['digest'],64000))
    meta=brief['metadata']
    require(brief['id']==key and brief['channel']=='ru' and brief['qa']=='PASS' and brief['approval']=='owner_reviewed_schedule_next_free','Not owner reviewed')
    require(brief['valid_until']>=dt.datetime.now(yt.TZ).date().isoformat(),'Approval expired')
    token=yt.token_for('ru')
    yt.verify_channel(token,yt.RU_ID)
    fmanifest=yt.QUEUE/(key+'.json')
    if req['action']=='confirm_playlist':
        confirm_playlist()
        sys.exit(0)
    date,count=calendar()
    if req['action']=='inspect':
        save_private(dict(first=date.isoformat(),checked=count,channel=yt.RU_ID),'inspection')
        print('Calendar checked privately')
    else:
        deliver()
