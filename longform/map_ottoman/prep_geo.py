"""Готовит компактные слои карты для фильма «Османы на карте».

python -I longform/map_ottoman/prep_geo.py <data_dir> <out_json>

data_dir: historical-basemaps world_<год>.geojson (GPL-3.0, A. Ourednik) + Natural Earth 50m (общественное достояние).
Выход: {land, lakes, rivers, years: {год: [{role, name, vassal, rings}]}, extra: {...}} в градусах (lon, lat), упрощено.
Дорисованные слои (extra) помечены approx=True и в фильме рисуются пунктиром; список — longform/map_ottoman/research.md.
"""
import json, sys
from pathlib import Path

BBOX = (-14.0, 8.0, 66.0, 58.0)  # lon0, lat0, lon1, lat1
TOL = 0.035
YEARS = [1300, 1400, 1492, 1500, 1530, 1600, 1700, 1783, 1815, 1880, 1914, 1920]

ROLES = [  # (подстрока в NAME, роль)
    ('Ottoman', 'hero'),
    ('Byzantine', 'byz'), ('Mamluk', 'mamluk'), ('Timurid', 'timur'),
    ('Safavid', 'persia'), ('Persia', 'persia'),
    ('Holy Roman', 'hre'), ('Austria', 'habsburg'), ('Imperial Hungary', 'habsburg'), ('Habsburg', 'habsburg'),
    ('Hungary', 'hungary'), ('Poland', 'poland'), ('Russia', 'russia'), ('Venice', 'venice'),
    ('Greece', 'balkan1'), ('Serbia', 'balkan2'), ('Bulgaria', 'balkan3'), ('Romania', 'balkan4'), ('Montenegro', 'balkan2'),
    ('Egypt', 'egypt'),
]


def role_of(props):
    name = props.get('NAME') or ''
    for key, role in ROLES:
        if key.lower() in name.lower():
            return role
    if 'ottoman' in (props.get('SUBJECTO') or '').lower():
        return 'hero'
    return 'other'


def dp(pts, tol):
    if len(pts) < 4:
        return pts
    if pts[0] == pts[-1]:  # замкнутый контур: делим пополам, иначе всё схлопнется в 2 точки
        m = len(pts) // 2
        return dp(pts[:m + 1], tol)[:-1] + dp(pts[m:], tol)
    keep = [False] * len(pts); keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        (x1, y1), (x2, y2) = pts[a], pts[b]
        dx, dy = x2 - x1, y2 - y1; L = (dx * dx + dy * dy) ** 0.5 or 1e-9
        best, idx = 0, None
        for i in range(a + 1, b):
            x, y = pts[i]
            d = abs(dy * x - dx * y + x2 * y1 - y2 * x1) / L
            if d > best:
                best, idx = d, i
        if idx is not None and best > tol:
            keep[idx] = True; stack += [(a, idx), (idx, b)]
    return [p for p, k in zip(pts, keep) if k]


def in_box(ring):
    xs = [p[0] for p in ring]; ys = [p[1] for p in ring]
    return not (max(xs) < BBOX[0] or min(xs) > BBOX[2] or max(ys) < BBOX[1] or min(ys) > BBOX[3])


def rings_of(geom):
    t, c = geom['type'], geom['coordinates']
    polys = [c] if t == 'Polygon' else c if t == 'MultiPolygon' else []
    out = []
    for poly in polys:
        for ring in poly:
            if len(ring) >= 4 and in_box(ring):
                r = dp([(round(x, 3), round(y, 3)) for x, y, *_ in ring], TOL)
                if len(r) >= 4:
                    out.append(r)
    return out


def lines_of(geom):
    t, c = geom['type'], geom['coordinates']
    ls = [c] if t == 'LineString' else c if t == 'MultiLineString' else []
    return [dp([(round(x, 3), round(y, 3)) for x, y, *_ in l], TOL) for l in ls if in_box(l)]


def load(p):
    return json.loads(Path(p).read_text(encoding='utf-8'))['features']


def main(data, out):
    data = Path(data)
    res = {'bbox': BBOX, 'years': {}, 'credits': ['historical-basemaps (A. Ourednik), GPL-3.0', 'Natural Earth, public domain']}
    res['land'] = [r for f in load(data / 'ne_50m_land.geojson') for r in rings_of(f['geometry'])]
    res['lakes'] = [r for f in load(data / 'ne_50m_lakes.geojson') if (f['properties'].get('scalerank') or 9) <= 3
                    for r in rings_of(f['geometry'])]
    res['rivers'] = [l for f in load(data / 'ne_50m_rivers_lake_centerlines.geojson')
                     if (f['properties'].get('name') or '') in ('Danube', 'Nile', 'Euphrates', 'Tigris', 'Dnieper', 'Don', 'Volga')
                     for l in lines_of(f['geometry'])]
    for y in YEARS:
        items = []
        for f in load(data / f'world_{y}.geojson'):
            if not f.get('geometry'):
                continue
            rs = rings_of(f['geometry'])
            if rs:
                p = f['properties']
                sub = (p.get('SUBJECTO') or '')
                items.append({'role': role_of(p), 'name': p.get('NAME') or '', 'vassal': bool(sub and sub != p.get('NAME') and 'ottoman' in sub.lower()),
                              'rings': rs})
        res['years'][str(y)] = items
    # Дорисовки (approx): бейлик Османа и Бурса, Фракия ~1369 — по тексту research.md, не по данным.
    res['extra'] = {
        'beylik_1300': {'approx': True, 'rings': [[(29.55, 40.25), (30.05, 40.45), (30.55, 40.25), (30.65, 39.85), (30.15, 39.6), (29.65, 39.75), (29.55, 40.25)]]},
        'bursa_1326': {'approx': True, 'rings': [[(28.6, 40.45), (29.4, 40.7), (30.2, 40.75), (30.9, 40.45), (31.0, 39.75), (30.2, 39.45), (29.2, 39.6), (28.6, 40.0), (28.6, 40.45)]]},
        'thrace_1369': {'approx': True, 'rings': [[(26.2, 40.1), (26.7, 40.45), (26.4, 41.0), (26.3, 41.8), (27.2, 42.1), (28.2, 41.6), (28.6, 41.2), (27.6, 40.95), (26.9, 40.55), (26.6, 40.1), (26.2, 40.1)],
                                                    [(26.4, 40.1), (27.5, 40.4), (29.4, 40.75), (30.2, 40.8), (31.3, 40.5), (31.4, 39.6), (30.2, 39.2), (28.0, 39.3), (26.6, 39.6), (26.4, 40.1)]]},
    }
    txt = json.dumps(res, ensure_ascii=False, separators=(',', ':'))
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(txt, encoding='utf-8')
    print(out, round(len(txt) / 1e6, 2), 'MB', {y: len(v) for y, v in res['years'].items()})


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
