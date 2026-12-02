"""Put shorts into the YouTube schedule: private now, public at the given time. The person reviews them in YouTube Studio.

python publish.py queue.json            dry run: checks files, titles, dates; sends nothing
python publish.py queue.json --upload   opens the Google sign-in in the browser (the person signs in), then uploads
queue.json: [{"file": "pisa/pisa.mp4", "title": "...", "description": "...", "tags": ["..."], "publishAt": "2026-12-07T18:00:00+02:00"}]
--upload needs: pip install google-api-python-client google-auth-oauthlib, and client_secret.json (OAuth client, type Desktop)
from the person's own Google Cloud project with YouTube Data API v3 switched on. Keep it and token.json private.
"""
import argparse, json, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')


def check(q, base):
    errors, seen = [], set()
    for i, v in enumerate(q):
        f = base / v['file']
        tag = f"{i + 1}. {v['file']}"
        if not f.exists():
            errors.append(f'{tag}: no file')
            continue
        p = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height:format=duration', '-of', 'json', str(f)], capture_output=True, text=True)
        j = json.loads(p.stdout)
        w, h, d = j['streams'][0]['width'], j['streams'][0]['height'], float(j['format']['duration'])
        if h <= w:
            errors.append(f'{tag}: not vertical')
        if d > 180:
            errors.append(f'{tag}: longer than 3 minutes')
        if not 1 <= len(v['title']) <= 100 or any(c in v['title'] + v['description'] for c in '<>'):
            errors.append(f'{tag}: title must be 1-100 characters, no < >')
        when = datetime.fromisoformat(v['publishAt'])
        if when.tzinfo is None or when <= datetime.now(timezone.utc):
            errors.append(f'{tag}: publishAt needs a time zone and must be in the future')
        if v['publishAt'] in seen:
            errors.append(f'{tag}: two shorts at the same time')
        seen.add(v['publishAt'])
        print(f"{tag} {w}x{h} {d:.0f}s | {v['publishAt']} | {v['title']}")
    return errors


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('queue', type=Path)
    ap.add_argument('--upload', action='store_true')
    a = ap.parse_args()
    q = json.loads(a.queue.read_text(encoding='utf-8'))
    err = check(q, a.queue.parent)
    if err:
        print('\n'.join(err))
        sys.exit(1)
    if not a.upload:
        print(f'DRY RUN: {len(q)} ready, nothing sent')
        return
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    scope = ['https://www.googleapis.com/auth/youtube.upload']
    tok = a.queue.parent / 'token.json'
    c = Credentials.from_authorized_user_file(str(tok), scope) if tok.exists() else None
    if c and c.expired and c.refresh_token:
        c.refresh(Request())
    if not c or not c.valid:
        c = InstalledAppFlow.from_client_secrets_file(str(a.queue.parent / 'client_secret.json'), scope).run_local_server(port=0)
        tok.write_text(c.to_json())
    yt = build('youtube', 'v3', credentials=c)
    for v in q:
        body = {'snippet': {'title': v['title'], 'description': v['description'], 'tags': v.get('tags', []), 'categoryId': '27'},
                'status': {'privacyStatus': 'private', 'publishAt': v['publishAt'], 'selfDeclaredMadeForKids': False}}
        r = yt.videos().insert(part='snippet,status', body=body, media_body=MediaFileUpload(str(a.queue.parent / v['file']), resumable=True)).execute()
        s = r['status']
        print(v['file'], 'uploaded:', r['id'], s.get('privacyStatus'), s.get('publishAt'))


main()
