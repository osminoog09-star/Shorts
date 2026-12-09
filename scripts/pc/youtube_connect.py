#!/usr/bin/env python3
"""Подключить канал YouTube к сбору аналитики/заливке: один вход в Google на ПК Дениса.

Токен не печатается и не пишется на диск: он сразу уходит в секрет GitHub
YOUTUBE_REFRESH_TOKEN_<KEY> через `gh secret set` (stdin).

  python scripts/pc/youtube_connect.py --client "C:/M1lash/private/oauth_client.json" --key en

Ключ канала и его ID берутся из publishing/channels.json. В окне Google выбрать
именно этот канал (бренд-аккаунт). Если выбран другой канал, секрет не меняется.
"""
import argparse, http.server, json, secrets, subprocess, sys, threading, urllib.parse, webbrowser
from pathlib import Path
import requests
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass

ROOT = Path(__file__).resolve().parents[2]
SCOPES = ['https://www.googleapis.com/auth/youtube',
          'https://www.googleapis.com/auth/youtube.upload',
          'https://www.googleapis.com/auth/yt-analytics.readonly']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--client', required=True, help='JSON клиента OAuth (Desktop) из Google Cloud, хранить приватно')
    ap.add_argument('--key', required=True, help='en / lab_ru / lab_en / ru')
    ap.add_argument('--url-file', help='не открывать браузер, записать ссылку входа в файл')
    a = ap.parse_args()
    channels = json.loads((ROOT / 'publishing/channels.json').read_text(encoding='utf-8'))
    expected = channels.get(a.key)
    if not expected:
        sys.exit(f'В publishing/channels.json нет ID для «{a.key}»')
    raw = json.loads(Path(a.client).read_text(encoding='utf-8'))
    c = raw.get('installed') or raw.get('web') or raw
    cid, csec = c['client_id'], c['client_secret']

    got, state = {}, secrets.token_urlsafe(16)

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            if q.get('state', [''])[0] == state:
                got.update(code=q.get('code', [''])[0], error=q.get('error', [''])[0])
            self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.end_headers()
            self.wfile.write('Готово. Окно можно закрыть.'.encode('utf-8'))
        def log_message(self, *x): pass

    srv = http.server.HTTPServer(('127.0.0.1', 0), H)
    redirect = f'http://127.0.0.1:{srv.server_port}/'
    t = threading.Thread(target=srv.handle_request); t.start()
    url = 'https://accounts.google.com/o/oauth2/v2/auth?' + urllib.parse.urlencode(dict(
        client_id=cid, redirect_uri=redirect, response_type='code', scope=' '.join(SCOPES),
        access_type='offline', prompt='consent select_account', state=state))
    print(f'Открываю окно Google. Выбери канал {a.key} ({expected}).')
    if a.url_file:
        Path(a.url_file).write_text(url, encoding='utf-8')
    else:
        webbrowser.open(url)
    t.join(timeout=600)
    srv.server_close()
    if not got.get('code'):
        sys.exit('Вход не завершён: ' + (got.get('error') or 'нет ответа за 10 минут'))
    tok = requests.post('https://oauth2.googleapis.com/token', data=dict(
        code=got['code'], client_id=cid, client_secret=csec, redirect_uri=redirect,
        grant_type='authorization_code'), timeout=40)
    if not tok.ok:
        sys.exit(f'Google не выдал токен (HTTP {tok.status_code})')
    tok = tok.json()
    me = requests.get('https://www.googleapis.com/youtube/v3/channels', params=dict(part='snippet', mine='true'),
                      headers={'Authorization': 'Bearer ' + tok['access_token']}, timeout=40).json()
    ids = [i['id'] for i in me.get('items', [])]
    names = [i['snippet']['title'] for i in me.get('items', [])]
    print('Вошли в канал:', ', '.join(names) or '—')
    if expected not in ids:
        sys.exit(f'Это не тот канал (ждали {expected}). Секрет не изменён, запусти ещё раз и выбери нужный.')
    if not tok.get('refresh_token'):
        sys.exit('Google не дал долгий токен. Удали доступ M1lash Studio в myaccount.google.com/permissions и повтори.')
    name = 'YOUTUBE_REFRESH_TOKEN_' + a.key.upper()
    subprocess.run(['gh', 'secret', 'set', name, '--repo', 'osminoog09-star/Shorts'],
                   input=tok['refresh_token'].encode(), check=True, cwd=ROOT)
    print(f'Готово: канал {names[0]} подключён, секрет {name} сохранён в GitHub.')


if __name__ == '__main__':
    main()
