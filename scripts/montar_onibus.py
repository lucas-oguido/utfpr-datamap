"""Monta as camadas de ônibus a partir do sistema oficial de horários (Bus2, indicado pela CMTU).

Entrada: scripts/bus2_linhas.json, exportado de https://bus2.info/2you/#/2fvn7 em 25/11/2026
         (uma viagem principal por sentido, traçado em polyline codificada, paradas a até 3 km da UTFPR).
Saída:   dados/onibus_linhas.geojson  (uma feição por linha, com os dois sentidos)
         dados/linhas_cmtu.json        (lista das linhas, horários resumidos e fonte)
         dados/locais.geojson          (troca os pontos de ônibus do OSM pelas paradas oficiais)

Só usa a biblioteca padrão do Python.
"""
import json
import math
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ENTRADA = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / 'bus2_linhas.json'
CENTRO = (-51.11398, -23.30761)
DATA = '2026-11-25'
CORES = {'113': '#e03131', '096': '#7048e8', '112': '#1971c2', '100': '#2f9e44',
         '103': '#f08c00', '104': '#0c8599', '106': '#c2255c', '913': '#5c940d'}


def decodificar(s):
    """Decodifica uma polyline do Google (precisão 5) em [[lon, lat], ...]."""
    i = lat = lng = 0
    pts = []
    while i < len(s):
        for k in (0, 1):
            r = sh = 0
            while True:
                b = ord(s[i]) - 63
                i += 1
                r |= (b & 31) << sh
                sh += 5
                if b < 32:
                    break
            d = ~(r >> 1) if r & 1 else r >> 1
            if k:
                lng += d
            else:
                lat += d
        pts.append([round(lng / 1e5, 5), round(lat / 1e5, 5)])
    return pts


def distancia(a, b):
    """Distância em metros entre dois pontos [lon, lat] (haversine)."""
    R = 6371000
    f1, f2 = math.radians(a[1]), math.radians(b[1])
    df, dl = f2 - f1, math.radians(b[0] - a[0])
    h = math.sin(df / 2) ** 2 + math.cos(f1) * math.cos(f2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


rotas = json.loads(ENTRADA.read_text(encoding='utf-8'))
feicoes, lista, paradas = [], [], {}
for r in sorted(rotas, key=lambda x: min(v['dmin'] for v in x['v'])):
    linhas_geo = [decodificar(v['shape']) for v in r['v']]
    dmin = min(v['dmin'] for v in r['v'])
    feicoes.append({'type': 'Feature', 'id': r['id'], 'properties': {
        'ref': r['ref'], 'nome': r['nome'], 'cor': CORES.get(r['ref'], '#495057'), 'dmin': dmin,
        'sentidos': ' / '.join(v['nome'] for v in r['v']), 'fonte': 'Bus2 (sistema oficial de horários de Londrina)',
        'routeId': r['id']},
        'geometry': {'type': 'MultiLineString', 'coordinates': linhas_geo}})
    lista.append({'numero': r['ref'], 'nome': r['nome'], 'obs': r['desc'], 'dmin_m': dmin,
                  'variantes': r['variantes'],
                  'horarios': [{'sentido': s.strip(), 'servicos': [{'dias': d, 'partidas': n, 'primeira': a, 'ultima': b}
                                                                   for d, n, a, b in serv]} for s, serv in r['hor']]})
    for v in r['v']:
        for sid, lat, lon, nome in v['st']:
            p = paradas.setdefault(sid, {'nome': nome, 'pos': [lon, lat], 'linhas': []})
            if r['ref'] not in p['linhas']:
                p['linhas'].append(r['ref'])

geo = {'type': 'FeatureCollection', 'features': feicoes}
(RAIZ / 'dados' / 'onibus_linhas.geojson').write_text(json.dumps(geo, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
(RAIZ / 'dados' / 'linhas_cmtu.json').write_text(json.dumps({
    'data_coleta': DATA,
    'fonte': 'Bus2 – sistema oficial de horários e itinerários do transporte coletivo de Londrina (link no site da CMTU)',
    'url': 'https://bus2.info/2you/#/2fvn7',
    'criterio': 'Linhas com parada a até 1,5 km do centro da UTFPR',
    'linhas': lista}, ensure_ascii=False, indent=1), encoding='utf-8')

# Paradas oficiais entram no lugar dos pontos de ônibus do OSM
loc_path = RAIZ / 'dados' / 'locais.geojson'
loc = json.loads(loc_path.read_text(encoding='utf-8'))
antes = sum(1 for f in loc['features'] if f['properties']['cat'] == 'onibus')
loc['features'] = [f for f in loc['features'] if f['properties']['cat'] != 'onibus']
prox = max(f['id'] for f in loc['features']) + 1
for sid, p in sorted(paradas.items(), key=lambda kv: distancia(CENTRO, kv[1]['pos'])):
    ordem = sorted(p['linhas'], key=lambda x: [l['numero'] for l in lista].index(x))
    loc['features'].append({'type': 'Feature', 'id': prox, 'properties': {
        'cat': 'onibus', 'name': 'Parada ' + p['nome'], 'end_full': p['nome'], 'linhas': ', '.join(ordem),
        'dist_m': round(distancia(CENTRO, p['pos'])), 'fonte': 'bus2', 'stop_id': sid},
        'geometry': {'type': 'Point', 'coordinates': p['pos']}})
    prox += 1
loc['features'].sort(key=lambda f: f['properties']['dist_m'])
loc_path.write_text(json.dumps(loc, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
print(f'{len(feicoes)} linhas; paradas: {antes} do OSM -> {len(paradas)} oficiais')
