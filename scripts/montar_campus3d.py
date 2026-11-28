"""Monta o modelo 3D do campus UTFPR Londrina a partir do OpenStreetMap.

Entrada:
  scripts/osm_campus_raw.json  -> recorte do OSM (API 0.6, consultado em 25/11/2026):
                                  gramados, mata, estacionamentos, caminhos, cercas, coberturas e árvores.
                                  Coordenadas das vias em milionésimos de grau a partir de (-51.11, -23.30).
  scripts/predios_osm.geojson  -> contorno dos prédios (OSM), como saiu do coletar_osm.py
  TAGS (abaixo)                -> etiquetas dos prédios no OSM (andares, altura, cor, telhado)

Saída:
  dados/predios.geojson   -> prédios com uso, andares, cor da fachada e tipo de telhado
  dados/campus3d.geojson  -> chão (grama, mata, estacionamento, caminhos) e detalhes 3D
                             (faixas de janelas, telhados, abóbadas, árvores, rótulos)

Rodar: python scripts/montar_campus3d.py
"""
import json
import math
import random
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
LAT0 = -23.3074
MX = 111320 * math.cos(math.radians(LAT0))  # metros por grau de longitude
MY = 110540                                  # metros por grau de latitude

# Etiquetas do OSM para cada prédio (way id). b = building, l = andares, h = altura (m),
# c = cor da fachada, rm/rs = material/forma do telhado, a = amenity.
TAGS = {
    458136012: dict(b='university', c='#FFFA99', h=5, n='Restaurante Universitário', rm='eternit', rs='flat'),
    458136013: dict(a='library', b='yes', l=1, c='#FFFA99', rm='eternit', rs='flat'),
    458137586: dict(b='roof', y=1, n='Portaria'),
    458179076: dict(b='university', l=4, c='#B89E51', h=20, n='Bloco A', rm='eternit', rs='flat'),
    458179077: dict(b='university', l=4, c='#B89E51', h=20, n='Bloco B', rm='eternit', rs='flat'),
    458179078: dict(b='university', l=4, c='#B89E51', h=18, n='Bloco E', rm='eternit', rs='flat'),
    458179079: dict(b='university', n='Anexo da Área de Convivência', g=1),  # sem nome no OSM: nome descritivo
    458179080: dict(b='university', l=4, c='#B89E51', h=20, n='Bloco K', rm='metal_sheet', rs='flat'),
    458179081: dict(b='sports_centre', l=1, c='#D75633', h=9, n='Quadra poliesportiva', rm='metal', rs='round'),
    458179082: dict(b='university', l=2, c='#FFFA99', n='Bloco S', rm='eternit', rs='flat'),
    458179084: dict(b='university', l=1, h=7, n='Bloco L - Pesquisa'),
    458179150: dict(b='roof', y=1),
    458180513: dict(a='community_centre', b='yes', n='Área de Convivência'),
    458181077: dict(b='roof'),
    458181169: dict(b='roof'),
    458342307: dict(b='roof', y=1),
    458342308: dict(b='roof', y=1),
    458344690: dict(b='university', l=2, h=10, n='Bloco T', rm='eternit', rs='flat'),
    1059885412: dict(b='university', c='#FFFA99', h=5, n='Bloco P', rm='eternit', rs='flat'),
    1059885413: dict(b='university', l=2, h=10, n='Bloco R'),
    1146473294: dict(b='university', c='#FFFA99', h=10, n='Bloco D'),
    1146473897: dict(b='greenhouse', h=5, n='Estufa', g=1, rm='plastic', rs='round'),  # sem nome no OSM: nome descritivo
    1146473898: dict(b='greenhouse', h=5, n='Casa de vegetação', rm='plastic', rs='round'),
    1474265476: dict(a='greenhouse', b='yes', h=5, n='Estufa de Resíduos', rm='plastic', rs='round'),
}

COR_PADRAO = '#e6e0d4'      # concreto claro, quando o OSM não informa a cor
COR_VIDRO = '#4a5d72'       # faixas de janelas
COR_TELHADO = {'eternit': '#b9bcbf', 'metal_sheet': '#9fb1c1', 'metal': '#aab6c2', 'plastic': '#eef5f1', None: '#c3c3be'}
COR_COBERTURA = '#e6e9ec'
VERDES = ['#5f9e4f', '#6aa955', '#4f8f45', '#78b35e', '#58994a']


# ------------------------------------------------------------------ geometria
def para_m(p):
    return ((p[0] + 51.11) * MX, (p[1] - LAT0) * MY)


def para_grau(q):
    return [round(q[0] / MX - 51.11, 6), round(q[1] / MY + LAT0, 6)]


def area(anel):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(anel, anel[1:] + anel[:1])) / 2


def limpar(anel_graus):
    pts = [para_m(p) for p in anel_graus]
    if pts[0] == pts[-1]:
        pts = pts[:-1]
    out = []
    for p in pts:  # remove pontos repetidos
        if not out or math.dist(p, out[-1]) > 0.05:
            out.append(p)
    if len(out) > 1 and math.dist(out[0], out[-1]) < 0.05:
        out.pop()
    return out


def deslocar(pts, d):
    """Desloca o contorno d metros para fora (miter limitado)."""
    if area(pts) < 0:
        pts = pts[::-1]  # anti-horário: a normal externa fica à direita
    n = len(pts)
    novo = []
    for i in range(n):
        a, b, c = pts[i - 1], pts[i], pts[(i + 1) % n]
        e1 = (b[0] - a[0], b[1] - a[1]); e2 = (c[0] - b[0], c[1] - b[1])
        l1 = math.hypot(*e1) or 1; l2 = math.hypot(*e2) or 1
        n1 = (e1[1] / l1, -e1[0] / l1); n2 = (e2[1] / l2, -e2[0] / l2)
        m = (n1[0] + n2[0], n1[1] + n2[1]); lm = math.hypot(*m)
        if lm < 1e-6:
            m = n1; lm = 1
        m = (m[0] / lm, m[1] / lm)
        cos = m[0] * n1[0] + m[1] * n1[1]
        k = d / max(cos, 0.35)
        novo.append((b[0] + m[0] * k, b[1] + m[1] * k))
    return novo


def poligono(pts):
    anel = [para_grau(p) for p in pts]
    return {'type': 'Polygon', 'coordinates': [anel + [anel[0]]]}


def circulo(c, r, lados=10):
    return [(c[0] + r * math.cos(2 * math.pi * i / lados), c[1] + r * math.sin(2 * math.pi * i / lados)) for i in range(lados)]


def dentro(p, pts):
    x, y = p; ok = False
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            ok = not ok
    return ok


def centro(pts):
    return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))


def suavizar(cor, f=.3):
    """Mistura a cor do OSM com um cinza quente (deixa as fachadas menos saturadas)."""
    r, g, b = (int(cor[i:i + 2], 16) for i in (1, 3, 5))
    k = (0xf0, 0xea, 0xde)
    return '#%02x%02x%02x' % tuple(round(v * (1 - f) + w * f) for v, w in zip((r, g, b), k))


def retangulo(pts):
    """Retângulo de menor área (para orientar abóbadas): origem, eixo longo, eixo curto, comprimentos."""
    melhor = None
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        L = math.dist(a, b)
        if L < 0.5:
            continue
        u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L); v = (-u[1], u[0])
        su = [p[0] * u[0] + p[1] * u[1] for p in pts]; sv = [p[0] * v[0] + p[1] * v[1] for p in pts]
        ar = (max(su) - min(su)) * (max(sv) - min(sv))
        if not melhor or ar < melhor[0]:
            melhor = (ar, u, v, min(su), max(su), min(sv), max(sv))
    _, u, v, u0, u1, v0, v1 = melhor
    if u1 - u0 < v1 - v0:  # u = eixo longo
        u, v, u0, u1, v0, v1 = v, (-u[0], -u[1]), v0, v1, -u1, -u0
    return u, v, u0, u1, v0, v1


def abobada(pts, base, flecha, cor, partes=9, beiral=0.4):
    """Telhado em arco: faixas paralelas ao eixo longo, mais altas no meio."""
    u, v, u0, u1, v0, v1 = retangulo(pts)
    u0 -= beiral; u1 += beiral; v0 -= beiral; v1 += beiral
    feats = []
    for i in range(partes):
        t0 = v0 + (v1 - v0) * i / partes; t1 = v0 + (v1 - v0) * (i + 1) / partes
        tm = ((i + .5) / partes) * 2 - 1
        topo = base + 0.35 + flecha * math.sqrt(max(0, 1 - tm * tm))
        q = [(a * u[0] + b * v[0], a * u[1] + b * v[1]) for a, b in ((u0, t0), (u1, t0), (u1, t1), (u0, t1))]
        feats.append(det(poligono(q), 'telhado', cor, base, round(topo, 2)))
    return feats


def det(geom, tipo, cor, base, topo):
    return {'type': 'Feature', 'properties': {'k': tipo, 'cor': cor, 'base': round(base, 2), 'topo': round(topo, 2)}, 'geometry': geom}


# ------------------------------------------------------------------ prédios
def montar_predios(predios_fc, raw):
    predios, detalhes, rotulos = [], [], []
    for f in predios_fc['features']:
        fid = f['id'] if 'id' in f else int(f['properties']['osm'].split('/')[1])
        t = TAGS.get(fid, {})
        pts = limpar(f['geometry']['coordinates'][0])
        if t.get('b') == 'roof':
            nome = t.get('n') or 'Cobertura (passarela coberta)'
            base = 3.4 if nome == 'Portaria' else 2.9
            predios.append({'type': 'Feature', 'id': fid, 'geometry': f['geometry'], 'properties': {
                'nome': nome, 'uso': 'Cobertura', 'alt': base + .4, 'base': base, 'alt_estimada': True,
                'cor': COR_COBERTURA, 'osm': f'way/{fid}'}})
            continue
        if t.get('b') == 'greenhouse' or t.get('a') == 'greenhouse':
            uso, nome = 'Estufa', t.get('n') or 'Estufa'
        elif t.get('b') == 'sports_centre':
            uso, nome = 'Esporte', t['n']
        elif t.get('a') == 'library':
            uso, nome = 'Biblioteca', 'Biblioteca'
        elif t.get('a') == 'community_centre':
            uso, nome = 'Convivência', t['n']
        elif 'Restaurante' in t.get('n', ''):
            uso, nome = 'Alimentação', t['n']
        else:
            uso, nome = 'Ensino e laboratórios', t.get('n') or 'Prédio do campus'
        est = 'h' not in t
        niveis = t.get('l') or (max(1, round(t['h'] / 4.5)) if 'h' in t else 1)
        alt = t.get('h') or round(3.6 * niveis + 0.9, 1)
        cor = suavizar(t['c']) if t.get('c') else COR_PADRAO
        teto = t.get('rm')
        redondo = t.get('rs') == 'round'
        parede = round(alt * .72, 1) if redondo else alt
        props = {'nome': nome, 'uso': uso, 'alt': alt, 'parede': parede, 'base': 0, 'alt_estimada': est,
                 'niveis': niveis, 'niveis_estimados': 'l' not in t, 'cor': cor, 'telhado': teto, 'osm': f'way/{fid}',
                 'cor_osm': bool(t.get('c'))}
        predios.append({'type': 'Feature', 'id': fid, 'geometry': f['geometry'], 'properties': props})

        # Telhado: laje com beiral ou abóbada
        if redondo:
            detalhes += abobada(pts, parede, alt - parede, COR_TELHADO.get(teto, COR_TELHADO[None]), partes=9 if uso == 'Esporte' else 5)
        else:
            detalhes.append(det(poligono(deslocar(pts, .45)), 'telhado', COR_TELHADO.get(teto, COR_TELHADO[None]), alt, alt + .55))
            detalhes.append(det(poligono(deslocar(pts, -.9)), 'telhado', '#a7aaad' if teto != 'metal_sheet' else '#8b9cab', alt + .55, alt + .75))
        # Faixas de janelas (uma por andar), um pouco para fora da parede
        if uso not in ('Estufa', 'Esporte') and alt >= 4:
            fora = poligono(deslocar(pts, .22))
            h = alt / niveis
            for i in range(niveis):
                b = i * h + min(1.0, h * .28)
                detalhes.append(det(fora, 'janela', COR_VIDRO, b, b + min(1.5, h * .38)))
        if uso == 'Esporte':  # portões
            detalhes.append(det(poligono(deslocar(pts, .2)), 'janela', '#8f3a24', .0, 3.2))
        if not t.get('g') and nome not in ('Prédio do campus', 'Estufa'):  # nomes descritivos (g) não ganham rótulo no mapa
            c = centro(pts)
            rotulos.append({'type': 'Feature', 'properties': {'k': 'rotulo', 'nome': nome.replace(' - Pesquisa', ''), 'ordem': -alt},
                            'geometry': {'type': 'Point', 'coordinates': para_grau(c)}})

    # Coberturas que não estavam na lista de prédios (passarelas e estacionamento)
    n = 0
    for w in raw['w']:
        if w['t'].get('building') != 'roof' or w['t'].get('name') == 'Portaria':
            continue
        anel = [[x / 1e6 - 51.11, y / 1e6 - 23.30] for x, y in w['c']]
        pm = limpar(anel)
        if any(abs(abs(area(pm)) / max(1, abs(area(limpar(f['geometry']['coordinates'][0])))) - 1) < .2 and math.dist(centro(pm), centro(limpar(f['geometry']['coordinates'][0]))) < 3 for f in predios_fc['features']):
            continue
        n += 1
        predios.append({'type': 'Feature', 'id': 9000000 + n, 'geometry': {'type': 'Polygon', 'coordinates': [anel]}, 'properties': {
            'nome': 'Cobertura (passarela coberta)', 'uso': 'Cobertura',
            'alt': 3.3, 'base': 2.9, 'alt_estimada': True, 'cor': COR_COBERTURA, 'osm': ''}})
    # Coberturas dentro de um estacionamento do OSM viram "cobertura do estacionamento"
    estac = [limpar([[x / 1e6 - 51.11, y / 1e6 - 23.30] for x, y in w['c']]) for w in raw['w'] if w['t'].get('amenity') == 'parking']
    for f in predios:
        if f['properties']['uso'] == 'Cobertura' and f['properties']['nome'] != 'Portaria':
            c = centro(limpar(f['geometry']['coordinates'][0]))
            if any(dentro(c, e) for e in estac):
                f['properties']['nome'] = 'Cobertura do estacionamento'
    return predios, detalhes, rotulos


# ------------------------------------------------------------------ chão e árvores
def montar_chao(raw, predios):
    chao, arvores = [], []
    rnd = random.Random(26112026)
    obst = [limpar(f['geometry']['coordinates'][0]) for f in predios]
    estac = []

    def livre(p, folga=1.5):
        return not any(dentro(p, o) or min(math.dist(p, q) for q in o) < folga for o in obst) and not any(dentro(p, e) for e in estac)

    for w in raw['w']:
        t = w['t']
        coords = [[x / 1e6 - 51.11, y / 1e6 - 23.30] for x, y in w['c']]
        k = None
        if t.get('landuse') == 'grass' or t.get('leisure') == 'park':
            k = 'grama'
        elif t.get('landuse') == 'forest':
            k = 'mata'
        elif t.get('amenity') == 'parking':
            k = 'estacionamento'; estac.append(limpar(coords))
        if k:
            chao.append({'type': 'Feature', 'properties': {'k': k}, 'geometry': {'type': 'Polygon', 'coordinates': [coords]}})
            continue
        hw = t.get('highway')
        if hw in ('footway', 'path', 'steps') and t.get('footway') not in ('sidewalk', 'crossing'):
            k = 'escada' if hw == 'steps' else 'caminho'
        elif hw == 'service':
            k = 'servico'
        elif t.get('barrier') == 'fence':
            k = 'cerca'
        if k:
            chao.append({'type': 'Feature', 'properties': {'k': k, 'piso': t.get('surface', '')}, 'geometry': {'type': 'LineString', 'coordinates': coords}})

    def arvore(c, r=None, h=None, fonte='osm'):
        r = r or rnd.uniform(2.2, 3.3); h = h or rnd.uniform(6.5, 9.5)
        arvores.append({'type': 'Feature', 'properties': {'k': 'arvore', 'r': round(r, 1), 'h': round(h, 1),
                        'tr': round(2.2 + rnd.uniform(0, .8), 1), 'cor': rnd.choice(VERDES)},
                        'geometry': {'type': 'Point', 'coordinates': para_grau(c)}})

    # 1) árvores mapeadas uma a uma no OSM
    for n in raw['n']:
        if n['t'] == 'tree':
            arvore(para_m(n['c']))
    pontos_osm = len(arvores)
    # 2) fileiras de árvores (tree_row): uma a cada 7 m
    for w in raw['w']:
        if w['t'].get('natural') != 'tree_row':
            continue
        pts = [para_m([x / 1e6 - 51.11, y / 1e6 - 23.30]) for x, y in w['c']]
        for a, b in zip(pts, pts[1:]):
            L = math.dist(a, b)
            for i in range(int(L // 7) + 1):
                s = min(1, (i * 7 + 2) / L)
                p = (a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s)
                if livre(p):
                    arvore(p)
    # 3) mata (landuse=forest): árvores espalhadas a cada ~6 m, com sorteio fixo
    for w in raw['w']:
        if w['t'].get('landuse') != 'forest':
            continue
        pts = limpar([[x / 1e6 - 51.11, y / 1e6 - 23.30] for x, y in w['c']])
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        y = min(ys) + 2
        while y < max(ys):
            x = min(xs) + 2 + rnd.uniform(0, 2)
            while x < max(xs):
                p = (x + rnd.uniform(-1.6, 1.6), y + rnd.uniform(-1.6, 1.6))
                if dentro(p, pts) and livre(p, 1):
                    arvore(p, r=rnd.uniform(2.6, 3.8), h=rnd.uniform(8, 12))
                x += 6.2
            y += 5.6
    return chao, arvores, pontos_osm


def main():
    raw = json.loads((RAIZ / 'scripts' / 'osm_campus_raw.json').read_text(encoding='utf-8'))
    pfc = json.loads((RAIZ / 'scripts' / 'predios_osm.geojson').read_text(encoding='utf-8'))
    predios, detalhes, rotulos = montar_predios(pfc, raw)
    chao, arvores, n_osm = montar_chao(raw, predios)
    (RAIZ / 'dados' / 'predios.geojson').write_text(json.dumps({'type': 'FeatureCollection', 'features': predios}, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    c3d = {'type': 'FeatureCollection', 'properties': {
        'fonte': 'OpenStreetMap (API 0.6), consultado em 25/11/2026',
        'arvores_osm': n_osm, 'arvores_total': len(arvores),
        'obs': 'As copas são desenhadas no navegador a partir dos pontos (k=arvore). Árvores de fileiras e matas são posicionadas por sorteio fixo dentro das áreas do OSM; faixas de janelas e telhados são ilustrativos.'},
        'features': chao + detalhes + arvores + rotulos}
    (RAIZ / 'dados' / 'campus3d.geojson').write_text(json.dumps(c3d, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    usos = {}
    for f in predios:
        usos[f['properties']['uso']] = usos.get(f['properties']['uso'], 0) + 1
    print('prédios:', len(predios), usos)
    print('chão:', len(chao), '| detalhes:', len(detalhes), '| árvores:', len(arvores), f'({n_osm} do OSM)', '| rótulos:', len(rotulos))
    print('tamanho campus3d:', (RAIZ / 'dados' / 'campus3d.geojson').stat().st_size // 1024, 'KB')


if __name__ == '__main__':
    main()
