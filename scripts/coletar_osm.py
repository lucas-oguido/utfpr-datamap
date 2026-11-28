"""
Coleta os dados do OpenStreetMap (Overpass API) para o UTFPR DataMap.

Como rodar (Windows, na pasta do projeto):
    python scripts/coletar_osm.py

Usa só a biblioteca padrão do Python (não precisa instalar nada).
Gera, na pasta dados/:
    campus.geojson         contorno do campus da UTFPR
    predios.geojson        prédios do campus, com altura estimada
    locais.geojson         comércios e serviços do entorno, já classificados
    onibus_linhas.geojson  linhas de ônibus do OSM que passam perto do campus
    metadados.json         data da coleta, raio, contagens e fonte
"""

from __future__ import annotations

import json
import math
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

# ----------------------------------------------------------------------------
# Configuração
# ----------------------------------------------------------------------------
# Centro aproximado do campus. O script recalcula a partir do contorno real.
CENTRO_APROX = (-23.3076, -51.1147)  # (latitude, longitude)
RAIO_LOCAIS_M = 3000   # raio de busca: 3 km a partir do centro da UTFPR
RAIO_ONIBUS_M = 350    # linhas que passam a até essa distância do campus

SERVIDORES = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]
PASTA_DADOS = Path(__file__).resolve().parent.parent / "dados"

# Categoria do site -> lista de (chave OSM, valores aceitos)
# A mesma tabela existe no index.html (GZL.REGRAS); mantenha as duas iguais.
CATEGORIAS = {
    "restaurante": [("amenity", {"restaurant", "food_court"})],
    "lanche":      [("amenity", {"fast_food", "cafe", "ice_cream"})],
    "padaria":     [("shop", {"bakery", "pastry", "confectionery"})],
    "mercado":     [("shop", {"supermarket", "convenience", "greengrocer", "butcher"})],
    "farmacia":    [("amenity", {"pharmacy"}), ("shop", {"chemist"})],
    "saude":       [("amenity", {"hospital", "clinic", "doctors", "dentist"})],
    "academia":    [("leisure", {"fitness_centre", "sports_centre"})],
    "lazer":       [("leisure", {"park", "playground"})],
    "banco":       [("amenity", {"bank", "atm"}), ("shop", {"lottery"})],
    "bar":         [("amenity", {"bar", "pub", "biergarten"})],
    "beleza":      [("shop", {"hairdresser", "beauty"})],
    "pet":         [("shop", {"pet"}), ("amenity", {"veterinary"})],
    "oficina":     [("shop", {"car_repair", "tyres", "car_parts", "car"})],
    "construcao":  [("shop", {"paint", "building_materials", "doityourself", "hardware", "interior_decoration"})],
    "copiadora":   [("shop", {"copyshop", "stationery"})],
    "posto":       [("amenity", {"fuel"})],
    "lavanderia":  [("shop", {"laundry", "dry_cleaning"})],
    "educacao":    [("amenity", {"school", "kindergarten", "college", "university"})],
    "onibus":      [("highway", {"bus_stop"})],
}

TAGS_UTEIS = ["name", "opening_hours", "phone", "website", "addr:street",
              "addr:housenumber", "addr:suburb", "cuisine", "brand"]


# ----------------------------------------------------------------------------
# Funções de apoio
# ----------------------------------------------------------------------------
def consultar(query: str) -> dict:
    """Envia a consulta ao Overpass, tentando outro servidor se o primeiro falhar."""
    corpo = urllib.parse.urlencode({"data": query}).encode()
    ultimo_erro = None
    for url in SERVIDORES:
        for tentativa in range(2):
            try:
                req = urllib.request.Request(
                    url, data=corpo,
                    headers={"User-Agent": "UTFPRDataMap/1.0 (projeto academico UTFPR)"})
                with urllib.request.urlopen(req, timeout=120) as r:
                    return json.loads(r.read().decode("utf-8"))
            except Exception as e:  # noqa: BLE001
                ultimo_erro = e
                print(f"  aviso: {url} falhou ({e}); tentando de novo...")
                time.sleep(5)
    raise RuntimeError(f"Não foi possível consultar o Overpass: {ultimo_erro}")


def classificar(tags: dict) -> str | None:
    for cat, regras in CATEGORIAS.items():
        for chave, valores in regras:
            if tags.get(chave) in valores:
                return cat
    if tags.get("public_transport") == "platform" and tags.get("bus") == "yes":
        return "onibus"
    if tags.get("shop") and tags.get("shop") != "vacant":
        return "loja"  # qualquer outro comércio
    return None


def distancia_m(lat1, lon1, lat2, lon2) -> float:
    r = 6371000
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def anel(geometria: list) -> list:
    """Converte a geometria do Overpass ([{lat, lon}, ...]) num anel GeoJSON fechado."""
    pts = [[round(p["lon"], 7), round(p["lat"], 7)] for p in geometria]
    if pts and pts[0] != pts[-1]:
        pts.append(pts[0])
    return pts


def altura(tags: dict) -> float:
    """Altura do prédio: tag height, senão andares x 3,2 m, senão 6 m (estimativa)."""
    try:
        return float(str(tags["height"]).replace("m", "").strip())
    except (KeyError, ValueError):
        pass
    try:
        return round(float(tags["building:levels"]) * 3.2, 1)
    except (KeyError, ValueError):
        return 6.0


def centro_do_poligono(coords: list) -> tuple:
    xs = [c[0] for c in coords]
    ys = [c[1] for c in coords]
    return (sum(ys) / len(ys), sum(xs) / len(xs))


def fc(features: list) -> dict:
    return {"type": "FeatureCollection", "features": features}


# ----------------------------------------------------------------------------
# Conversões Overpass -> GeoJSON
# ----------------------------------------------------------------------------
def campus_e_predios(dados: dict):
    campus, predios = [], []
    for el in dados.get("elements", []):
        tags = el.get("tags", {})
        if tags.get("amenity") == "university":
            if el["type"] == "way" and "geometry" in el:
                campus.append({"type": "Feature",
                               "properties": {"nome": tags.get("name", "UTFPR"), "osm": f"way/{el['id']}"},
                               "geometry": {"type": "Polygon", "coordinates": [anel(el["geometry"])]}})
            elif el["type"] == "relation":
                aneis = [anel(m["geometry"]) for m in el.get("members", [])
                         if m.get("role") == "outer" and m.get("geometry")]
                if aneis:
                    campus.append({"type": "Feature",
                                   "properties": {"nome": tags.get("name", "UTFPR"), "osm": f"relation/{el['id']}"},
                                   "geometry": {"type": "MultiPolygon", "coordinates": [[a] for a in aneis]}})
        elif "building" in tags and el["type"] == "way" and "geometry" in el:
            predios.append({"type": "Feature", "id": el["id"],
                            "properties": {"nome": tags.get("name") or tags.get("ref") or "Prédio do campus",
                                           "alt": altura(tags),
                                           "alt_estimada": "height" not in tags,
                                           "osm": f"way/{el['id']}"},
                            "geometry": {"type": "Polygon", "coordinates": [anel(el["geometry"])]}})
    return campus, predios


def locais(dados: dict, centro: tuple) -> list:
    feats, vistos = [], set()
    for el in dados.get("elements", []):
        tags = el.get("tags", {})
        cat = classificar(tags)
        if not cat:
            continue
        if el["type"] == "node":
            lat, lon = el["lat"], el["lon"]
        elif "center" in el:
            lat, lon = el["center"]["lat"], el["center"]["lon"]
        else:
            continue
        chave = f"{el['type']}/{el['id']}"
        if chave in vistos:
            continue
        vistos.add(chave)
        props = {"cat": cat, "osm": chave,
                 "dist_m": round(distancia_m(centro[0], centro[1], lat, lon))}
        for t in TAGS_UTEIS:
            if t in tags:
                props[t.replace("addr:", "end_")] = tags[t]
        feats.append({"type": "Feature", "id": len(feats), "properties": props,
                      "geometry": {"type": "Point", "coordinates": [round(lon, 7), round(lat, 7)]}})
    return feats


def linhas_onibus(dados: dict) -> list:
    feats = []
    for el in dados.get("elements", []):
        if el["type"] != "relation":
            continue
        tags = el.get("tags", {})
        trechos = [[[round(p["lon"], 6), round(p["lat"], 6)] for p in m["geometry"]]
                   for m in el.get("members", []) if m.get("type") == "way" and m.get("geometry")]
        if not trechos:
            continue
        feats.append({"type": "Feature", "id": el["id"],
                      "properties": {"nome": tags.get("name", "Linha de ônibus"),
                                     "ref": tags.get("ref", ""),
                                     "operador": tags.get("operator", ""),
                                     "cor": tags.get("colour", ""),
                                     "osm": f"relation/{el['id']}"},
                      "geometry": {"type": "MultiLineString", "coordinates": trechos}})
    return feats


# ----------------------------------------------------------------------------
# Consultas
# ----------------------------------------------------------------------------
def q_campus(lat, lon, com_nome=True):
    filtro = '["name"~"UTFPR|Tecnol",i]' if com_nome else ""
    return f"""[out:json][timeout:90];
(way["amenity"="university"]{filtro}(around:2500,{lat},{lon});
 relation["amenity"="university"]{filtro}(around:2500,{lat},{lon}););
out geom;
map_to_area->.a;
way["building"](area.a);
out geom tags;"""


def q_locais(lat, lon, raio):
    a = f"(around:{raio},{lat},{lon})"
    return f"""[out:json][timeout:120];
(
 nwr["amenity"~"^(restaurant|food_court|fast_food|cafe|ice_cream|pharmacy|hospital|clinic|doctors|dentist|bank|atm|fuel|school|kindergarten|college|university|bar|pub|biergarten|veterinary)$"]{a};
 nwr["shop"]{a};
 nwr["leisure"~"^(fitness_centre|sports_centre|park|playground)$"]{a};
 node["highway"="bus_stop"]{a};
 node["public_transport"="platform"]["bus"="yes"]{a};
);
out center tags;"""


def q_onibus(lat, lon, raio):
    return f"""[out:json][timeout:120];
relation["route"="bus"](around:{raio},{lat},{lon});
out geom tags;"""


# ----------------------------------------------------------------------------
def salvar(nome, obj):
    caminho = PASTA_DADOS / nome
    caminho.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"  salvo: dados/{nome}")


def main():
    PASTA_DADOS.mkdir(exist_ok=True)
    lat, lon = CENTRO_APROX

    print("1/3 Campus e prédios da UTFPR...")
    campus, predios = campus_e_predios(consultar(q_campus(lat, lon)))
    if not campus:
        print("  aviso: nenhum campus com nome UTFPR; tentando sem o filtro de nome (confira o resultado).")
        campus, predios = campus_e_predios(consultar(q_campus(lat, lon, com_nome=False)))
    if campus:
        g = campus[0]["geometry"]
        coords = g["coordinates"][0] if g["type"] == "Polygon" else g["coordinates"][0][0]
        lat, lon = centro_do_poligono(coords)
        print(f"  campus encontrado; centro em {lat:.5f}, {lon:.5f}; {len(predios)} prédios")
    else:
        print("  aviso: campus não encontrado no OSM; usando o centro aproximado.")

    print("2/3 Comércios, serviços e pontos de ônibus...")
    feats = locais(consultar(q_locais(lat, lon, RAIO_LOCAIS_M)), (lat, lon))
    print(f"  {len(feats)} locais")

    print("3/3 Linhas de ônibus que passam perto do campus...")
    linhas = linhas_onibus(consultar(q_onibus(lat, lon, RAIO_ONIBUS_M)))
    print(f"  {len(linhas)} linhas")

    contagem = {}
    for f in feats:
        contagem[f["properties"]["cat"]] = contagem.get(f["properties"]["cat"], 0) + 1

    salvar("campus.geojson", fc(campus))
    salvar("predios.geojson", fc(predios))
    salvar("locais.geojson", fc(feats))
    salvar("onibus_linhas.geojson", fc(linhas))
    salvar("metadados.json", {
        "data_coleta": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "fonte": "OpenStreetMap via Overpass API",
        "licenca": "ODbL - © colaboradores do OpenStreetMap",
        "centro": [round(lon, 6), round(lat, 6)],
        "raio_locais_m": RAIO_LOCAIS_M,
        "raio_onibus_m": RAIO_ONIBUS_M,
        "contagem": contagem,
        "predios": len(predios),
        "linhas": len(linhas),
    })
    print("Pronto. Abra o site para ver os dados novos.")


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as e:
        print(f"ERRO: {e}")
        sys.exit(1)
