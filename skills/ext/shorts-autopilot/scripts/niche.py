"""Measure shorts channels by public numbers: python niche.py https://www.youtube.com/@name ...
Prints subscribers, how many shorts, the usual short (median), the best one, how many are over a million and the median of the last ten.
Needs: yt-dlp."""
import json, statistics as st, subprocess, sys
sys.stdout.reconfigure(encoding='utf-8')
rows = []
for url in sys.argv[1:]:
    r = subprocess.run(['yt-dlp', '-J', '--no-warnings', '--flat-playlist', '--playlist-end', '150', url.rstrip('/') + '/shorts'], capture_output=True, text=True, encoding='utf-8')
    try:
        j = json.loads(r.stdout)
        assert isinstance(j, dict)
    except Exception:
        print('cannot read', url)
        continue
    v = [e['view_count'] for e in j.get('entries') or [] if e.get('view_count') is not None]
    if len(v) < 8:
        print('too few shorts', url)
        continue
    rows.append((st.median(v[:10]) / max(1, st.median(v)), j.get('channel'), j.get('channel_follower_count'), len(v), int(st.median(v)), max(v), sum(x > 1e6 for x in v), int(st.median(v[:10]))))
print('channel | subs | shorts | usual | best | over 1M | last 10 | last10/usual')
for g, n, s, c, m, b, k, l in sorted(rows, reverse=True):
    print(f'{n} | {s} | {c} | {m} | {b} | {k} | {l} | x{g:.1f}')
