"""Copia os dados da pasta dados/ para dentro do index.html.

O index.html guarda uma cópia de todos os dados (window.GZL_EMBUTIDO) para abrir
com dois cliques, sem servidor. Depois de rodar qualquer outro script, rode este
para que a cópia fique igual aos arquivos de dados/.

Uso: python scripts/embutir_dados.py
Usa só o Python padrão.
"""
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DADOS = RAIZ / 'dados'
PAGINA = RAIZ / 'index.html'

# chave usada no index.html -> arquivo em dados/
ARQUIVOS = {
    'meta': 'metadados.json',
    'campus': 'campus.geojson',
    'predios': 'predios.geojson',
    'locais': 'locais.geojson',
    'linhas': 'onibus_linhas.geojson',
    'linhasCMTU': 'linhas_cmtu.json',
    'mercado': 'aluguel_mercado.json',
    'cidade': 'relatorios.json',
    'extras': 'locais_extras.json',
    'campus3d': 'campus3d.geojson',
}
MARCA = 'window.GZL_EMBUTIDO = '


def main():
    html = PAGINA.read_text(encoding='utf-8')
    inicio = html.find(MARCA)
    if inicio < 0:
        raise SystemExit('Não achei "window.GZL_EMBUTIDO" no index.html.')
    inicio += len(MARCA)
    antigo, tamanho = json.JSONDecoder().raw_decode(html[inicio:])

    novo = {}
    for chave, nome in ARQUIVOS.items():
        caminho = DADOS / nome
        if caminho.exists():
            novo[chave] = json.loads(caminho.read_text(encoding='utf-8'))
        elif chave in antigo:
            novo[chave] = antigo[chave]
            print(f'  aviso: dados/{nome} não existe; mantida a cópia antiga')
    for chave in antigo:
        if chave not in novo:
            novo[chave] = antigo[chave]

    texto = json.dumps(novo, ensure_ascii=False, separators=(',', ':'))
    PAGINA.write_text(html[:inicio] + texto + html[inicio + tamanho:], encoding='utf-8')
    mudou = [c for c in novo if novo[c] != antigo.get(c)]
    print('index.html atualizado.', 'Mudou: ' + ', '.join(mudou) if mudou else 'Nada mudou.')


if __name__ == '__main__':
    main()
