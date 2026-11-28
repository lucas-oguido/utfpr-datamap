# UTFPR DataMap

Mapa interativo da UTFPR Londrina e do entorno, na zona leste de Londrina. Mostra comércios e serviços com um ícone para cada categoria, os prédios do campus em 3D, as linhas e os pontos de ônibus e os preços de aluguel anunciados perto do campus.

Projeto da disciplina Projeto de Extensão, da graduação em Ciência de Dados e IA da UTFPR Londrina (2026).

- **Autor:** Lucas Oguido
- **Professora:** Claudia Santos Lima
- **Site publicado:** https://lucas-oguido.github.io/utfpr-datamap/
- **Código:** https://github.com/lucas-oguido/utfpr-datamap

É um retrato da região no fim de 2026 e não se atualiza sozinho.

## Estrutura

```
utfpr-datamap/
├── index.html                  o site inteiro: visual, código e uma cópia dos dados
├── README.md                   este manual
├── dados/                      dados que o site lê quando está num servidor (GitHub Pages)
│   ├── locais.geojson              887 locais (comércios, serviços, praças, escolas e paradas)
│   ├── campus.geojson              contorno do campus
│   ├── predios.geojson             prédios do campus, com andares, cor e telhado
│   ├── campus3d.geojson            chão, árvores, janelas e rótulos do campus em 3D
│   ├── onibus_linhas.geojson       traçado das 8 linhas de ônibus
│   ├── linhas_cmtu.json            linhas, variantes e horários
│   ├── aluguel_mercado.json        anúncios de aluguel, medianas e pontos dos bairros
│   ├── relatorios.json             relatórios da cidade (10 temas)
│   ├── metadados.json              data da coleta, raio e contagens
│   ├── locais_extras.json          locais incluídos à mão (começa vazio)
│   └── deduplicacao_2026-11-25.csv registro dos locais repetidos e do que foi feito com cada um
├── scripts/
│   ├── coletar_osm.py          recomeça do zero com dados só do OpenStreetMap (ver aviso abaixo)
│   ├── montar_campus3d.py      monta o campus em 3D
│   ├── montar_onibus.py        monta as linhas e paradas de ônibus
│   ├── montar_relatorios.py    monta os relatórios da aba Cidade
│   ├── embutir_dados.py        copia a pasta dados/ para dentro do index.html
│   ├── bus2_linhas.json        dados brutos das linhas (Bus2)
│   ├── osm_campus_raw.json     recorte bruto do campus no OpenStreetMap
│   └── predios_osm.geojson     contornos brutos dos prédios
├── docs/
│   └── UTFPR-DataMap-arquitetura.pdf   resumo de 2 páginas de como o projeto funciona
└── .gitignore                  arquivos que o Git deve ignorar
```

O `index.html` funciona sozinho: dá para abrir com dois cliques, porque ele traz uma cópia dos dados.
Quando o site está no GitHub Pages, ele lê a pasta `dados/`, que tem prioridade sobre a cópia. Assim, os dados novos que o script gerar aparecem no site.

## Dados já incluídos (coleta de 25/11/2026)

| Arquivo | Conteúdo | Fonte |
|---|---|---|
| `dados/locais.geojson` | 887 locais num raio de 3 km do centro da UTFPR (comércios, serviços, escolas, praças e 171 paradas de ônibus) | OpenStreetMap + Google Maps + Bus2 (nome, endereço, tipo e situação, consultados em 25/11/2026) |
| `dados/campus.geojson`, `dados/predios.geojson` | Contorno do campus, 18 prédios (Blocos A, B, D, E, K, L, P, R, S, T, RU, Biblioteca, quadra, estufas...) e 6 coberturas, com andares, cor da fachada e telhado | OpenStreetMap |
| `dados/campus3d.geojson` | Chão do campus (gramados, mata, estacionamentos, caminhos, cercas), 220 árvores, faixas de janelas, telhados e rótulos | OpenStreetMap + `scripts/montar_campus3d.py` |
| `dados/onibus_linhas.geojson` | Traçado das 8 linhas com parada a até 1,5 km do campus (ida e volta) | Bus2, sistema oficial indicado pela CMTU (25/11/2026) |
| `dados/linhas_cmtu.json` | As 8 linhas, com variantes e resumo de horários | Bus2 (25/11/2026) |
| `dados/locais_extras.json` | Locais incluídos à mão pelo botão "Adicionar local que falta" (começa vazio) | Inclusão manual |
| `dados/aluguel_mercado.json` | 133 anúncios de aluguel com média e mediana por tipo, faixa e bairro, e o ponto aproximado de cada um dos 8 bairros (`bairros_coord`) | Chaves na Mão, OLX; pontos dos bairros: OpenStreetMap (5) e Google Maps (3: Acquaville, Jardim Pioneiros e Gleba Lindóia), 25/11/2026 |
| `dados/relatorios.json` | 10 relatórios (demografia, renda, educação, emprego, habitação, custo de vida, segurança, saúde, mobilidade, infraestrutura), cada um com resumo, números em destaque, gráficos, glossário e fontes. Gerado por `scripts/montar_relatorios.py` | IBGE (SIDRA/Censo 2022, CEMPRE 2024, Cidades), Prefeitura (Perfil de Londrina), IPARDES, Sesp-PR, CMTU, Bus2, NuPEA/UTFPR (cesta básica), imprensa |

Para atualizar só uma parte (campus 3D, ônibus ou relatórios), use o script daquela parte e depois `scripts/embutir_dados.py` (passo 2).

## Limitações e critérios dos dados

- **Origem dos comércios.** O Google Maps é a base dos comércios e serviços (nome, endereço, tipo e situação, consultados em 25/11/2026). O OpenStreetMap entra só para praças, saúde e escolas, ou quando o local foi confirmado no Google. Quando as duas fontes traziam o mesmo local, valeram os dados do Google. Locais marcados no Google como fechados permanentemente foram retirados.
- **Praças.** Ficaram só as praças com nome e pelo menos 2.000 m², e as áreas verdes sem nome com pelo menos 5.000 m² (12 locais). Parquinhos, canteiros e áreas verdes pequenas foram retirados.
- **Ônibus.** As linhas, os traçados, as paradas e os horários vêm do sistema oficial de horários de Londrina (Bus2, indicado no site da CMTU), consultado em 25/11/2026. Entram as 8 linhas com parada a até 1,5 km do campus; o mapa mostra a viagem principal de cada sentido. Paradas de outras linhas não aparecem.
- **Duplicados.** Em 25/11/2026 cada local que estava só no OpenStreetMap (fora praças, saúde e escolas) foi procurado no Google Maps: 23 foram confirmados e passaram a usar os dados do Google, e os que o Google não acha naquele lugar ou mostra fechados saíram. Também foram juntados 6 cadastros repetidos do próprio Google. Onde o Google tinha dois ou três cadastros no mesmo endereço (11 casos), ficou o que recebeu avaliação mais recente no Google Maps, sinal de que o lugar está funcionando; no empate, o com mais avaliações. Em 10 casos saiu um cadastro; no 11º (Av. do Café, 89) os dois pet shops têm avaliações dos últimos 3 meses e ficaram. É uma estimativa, porque os locais não foram conferidos em campo.
- **Cobertura.** A busca no Google foi feita por categoria; algum comércio pode ter ficado de fora. Quem notar um local faltando pode usar o botão "Adicionar local que falta" (passo 4).
- **Raio.** A busca cobre um raio de 3 km a partir do centro da UTFPR.
- **Tempos de deslocamento.** Saem da portaria principal da UTFPR. Sem internet, são estimativas: comparei a rota real pelas ruas com a linha reta em 128 locais da base (25/11/2026) e, pela mediana, o caminho real é 35% maior a pé, 46% de bicicleta e 57% de carro. As velocidades usadas são 4,5 km/h a pé, 13,4 km/h de bicicleta e 25 km/h de carro. A estimativa a pé erra em média uns 3 minutos, e em 1 de cada 10 locais erra mais de 9 (por exemplo, quando é preciso contornar o campus ou uma avenida sem travessia). Ao tocar num modo, o site calcula o caminho real pelo OSRM (servidor da FOSSGIS, com dados do OpenStreetMap) e desenha no mapa. A pé e de bicicleta, o tempo é o do próprio roteador. De carro, o roteador supõe ruas livres; por isso o site usa 25 km/h de média, uma suposição do projeto para semáforos e trânsito.
- **Campus em 3D.** Contornos, alturas, andares, cor da fachada e tipo de telhado vêm do OpenStreetMap (consultado em 25/11/2026). Quando o OSM não informa a altura, ela é estimada em 3,6 m por andar (e 1 andar quando nem isso existe). As faixas de janelas, os beirais e a curva das abóbadas são ilustrativos. Gramados, mata, estacionamentos, caminhos e 34 árvores estão mapeados no OSM; as árvores das fileiras e da mata são distribuídas automaticamente dentro dessas áreas, então a posição de cada uma é aproximada.
- **Aluguel no mapa.** Os anúncios não trazem endereço, só o bairro. No mapa (botão "Mostrar aluguel por bairro"), cada bairro aparece num ponto aproximado, perto do centro, e não na posição dos imóveis. Acquaville não está no OpenStreetMap: o ponto é o centro da busca pelo bairro no Google Maps.
- **Conferência em campo.** Não foi feita. Os dados vêm das fontes online citadas, sem visita aos locais. Ao longo do projeto, alguns locais foram conferidos de novo no Google Maps e corrigidos (por exemplo, o Max Atacadista Pioneiros e as Farmácias São João da Av. Robert Koch).

## Passo a passo

### 1. Ver o site no seu computador

É só dar dois cliques no `index.html`. Você precisa de internet, porque o mapa e as ruas carregam da web.

Se você rodou os scripts e quer ver os dados novos da pasta `dados/` antes de publicar, use um servidor local:

```
cd caminho\para\utfpr-datamap
python -m http.server 8000
```

Depois abra `http://localhost:8000` no navegador. Para parar o servidor, use Ctrl+C.

### No celular

O site se adapta à tela do celular: o mapa fica em cima e o painel embaixo; as abas ficam fixas no topo ao rolar. No mapa, um dedo arrasta e dois dedos dão zoom; para rolar a página, toque no painel abaixo do mapa.

O jeito confiável de abrir no celular é pelo **link publicado** (GitHub Pages, passo 5). Abrir o arquivo `index.html` direto no celular muitas vezes não funciona: visualizadores de arquivo (do WhatsApp, do Drive ou do gerenciador de arquivos) não rodam o site, e alguns navegadores bloqueiam o mapa em arquivos locais. Nesses casos a página avisa que o mapa não abriu e as abas Ônibus, Moradia, Cidade e Sobre continuam funcionando.

### 2. Atualizar os dados

Cada parte tem o seu script. Todos usam só o Python padrão, sem instalar nada. Rode o da parte que mudou e, no fim, sempre o `embutir_dados.py`, que copia a pasta `dados/` para dentro do `index.html`:

```
python scripts/montar_campus3d.py     # campus em 3D (prédios, chão, árvores)
python scripts/montar_onibus.py       # linhas, paradas e horários (passo 3)
python scripts/montar_relatorios.py   # relatórios da aba Cidade
python scripts/embutir_dados.py       # atualiza a cópia dos dados no index.html
```

**Atenção: não rode o `coletar_osm.py` para atualizar.** Ele recomeça do zero só com o OpenStreetMap e reescreve `locais.geojson`, `predios.geojson`, `campus.geojson`, `onibus_linhas.geojson` e `metadados.json`. Com isso se perdem os comércios do Google Maps, a limpeza dos repetidos, as paradas oficiais do Bus2 e os detalhes do 3D. Use-o só se quiser refazer o projeto desde o começo; depois dele seria preciso refazer a busca no Google Maps, que não tem script.

Os comércios do Google Maps e os anúncios de aluguel não têm script: foram coletados e tratados em 25/11/2026 e salvos direto em `dados/locais.geojson` e `dados/aluguel_mercado.json`. Para atualizar esses dados, a coleta precisa ser refeita.

Se a página não achar a pasta `dados/` nem a cópia interna, ela consulta o OpenStreetMap na hora em que abre. Se isso também falhar, mostra dados de exemplo e avisa no topo do mapa.

### 3. Linhas de ônibus oficiais

Os dados de ônibus vêm do **Bus2**, o sistema oficial de horários e itinerários de Londrina (link na página "Horário de Ônibus" da CMTU): https://bus2.info/2you/#/2fvn7. A coleta de 25/11/2026 percorreu as 141 linhas da cidade e guardou as 8 que têm parada a até 1,5 km do campus (113, 096, 112, 100, 103, 104, 106 e 913).

Para atualizar:
1. Exporte de novo as linhas para `scripts/bus2_linhas.json` (traçado em polyline codificada, paradas e horários de cada linha).
2. Rode `python scripts/montar_onibus.py`. O script gera `dados/onibus_linhas.geojson` e `dados/linhas_cmtu.json`, e troca as paradas em `dados/locais.geojson`.
3. Rode `python scripts/embutir_dados.py`.

Horários e itinerários mudam: em julho de 2026 a CMTU alterou 38 linhas.

### 4. Incluir locais que faltam

As fontes online não têm todos os comércios. Para incluir um que falta:
1. No mapa, clique em **+ Adicionar local que falta** e depois no ponto exato do local.
2. Preencha o nome e a categoria e salve. O local aparece na hora, com a marca "Adicionado por você".
3. Os locais ficam salvos só no seu navegador. Para que entrem no site publicado, clique em **Copiar lista para o projeto**, cole o conteúdo em `dados/locais_extras.json` e rode `python scripts/embutir_dados.py`.

Se puder, cadastre o local também no OpenStreetMap (openstreetmap.org, botão "Editar"). Assim ele entra na próxima coleta e ajuda todo mundo. A UTFPR Londrina tem um grupo de mapeamento voluntário, o YouthMappers.

### 5. Publicar no GitHub Pages

O projeto já está publicado em https://lucas-oguido.github.io/utfpr-datamap/ (repositório https://github.com/lucas-oguido/utfpr-datamap). Para atualizar, envie os arquivos alterados pelo site do GitHub ("Add file > Upload files", dentro da pasta certa) ou pelo terminal; o site muda em um ou dois minutos.

Para publicar uma cópia em outra conta: nos comandos e endereços abaixo, troque `SEU-USUARIO` pelo seu nome de usuário do GitHub.

1. Crie um repositório público no GitHub (ex.: `utfpr-datamap`).
2. Envie todos os arquivos da pasta. Pelo site, use "Add file > Upload files". Pelo terminal:
   ```
   git init
   git add .
   git commit -m "Primeira versão do UTFPR DataMap"
   git branch -M main
   git remote add origin https://github.com/SEU-USUARIO/utfpr-datamap.git
   git push -u origin main
   ```
3. No repositório, vá em Settings > Pages > Source: "Deploy from a branch", branch `main`, pasta `/ (root)`.
4. Em um ou dois minutos, o site fica no ar em `https://SEU-USUARIO.github.io/utfpr-datamap/`.
5. Abra o `index.html`, procure com Ctrl+F a linha `const REPO_URL = ` e coloque o endereço do repositório entre as aspas, por exemplo `const REPO_URL = 'https://github.com/SEU-USUARIO/utfpr-datamap';`. Envie o arquivo de novo. A aba Sobre passa a mostrar o link "Código, metodologia e limitações". Enquanto o endereço estiver vazio, esse link não aparece.

## Categorias

O site tem 19 categorias. Os comércios vêm do Google Maps, pela busca de cada categoria; a tabela mostra também as etiquetas que o OpenStreetMap usa para cada uma (usadas por `scripts/coletar_osm.py` e pela consulta de reserva do site).

| Categoria | Etiquetas no OpenStreetMap |
|---|---|
| Restaurantes | amenity=restaurant, food_court |
| Lanches e cafés | amenity=fast_food, cafe, ice_cream |
| Padarias | shop=bakery, pastry, confectionery |
| Mercados | shop=supermarket, convenience, greengrocer, butcher |
| Farmácias | amenity=pharmacy, shop=chemist |
| Saúde | amenity=hospital, clinic, doctors, dentist |
| Academias | leisure=fitness_centre, sports_centre |
| Parques e praças | leisure=park, playground |
| Bares | amenity=bar, pub, biergarten |
| Salões e barbearias | shop=hairdresser, beauty |
| Pet shops e veterinários | shop=pet, amenity=veterinary |
| Oficinas e autopeças | shop=car_repair, tyres, car_parts, car |
| Materiais de construção | shop=paint, building_materials, doityourself, hardware, interior_decoration |
| Bancos, caixas e lotéricas | amenity=bank, atm, shop=lottery |
| Papelaria e cópias | shop=copyshop, stationery |
| Postos de combustível | amenity=fuel |
| Lavanderias | shop=laundry, dry_cleaning |
| Escolas e faculdades | amenity=school, kindergarten, college, university |
| Outras lojas | qualquer outro shop= |
| Pontos de ônibus | paradas oficiais do Bus2 (no lugar das do OSM) |

Para criar uma categoria, inclua a regra em `scripts/coletar_osm.py` e no `index.html` (`GZL.REGRAS` e `GZL.CATS`, este com o ícone), além do filtro correspondente na consulta (`q_locais`).

Se encontrar um local faltando ou errado, corrija também no OpenStreetMap (openstreetmap.org, botão "Editar"). Assim a correção ajuda outras pessoas.

## Uso de inteligência artificial

Este projeto foi desenvolvido com a ajuda de assistentes de inteligência artificial: o **Claude** (Anthropic) e o **ChatGPT** (OpenAI). Eles foram usados como apoio no código, na coleta e no tratamento dos dados e nos textos. As decisões sobre o projeto (o que mostrar, quais fontes usar, o que corrigir ou retirar) foram do autor.

## Tecnologias

- HTML, CSS e JavaScript: o site, num único arquivo
- [MapLibre GL JS](https://maplibre.org) 4.7.1: mapa 2D e prédios em 3D
- [OpenStreetMap](https://www.openstreetmap.org) pela Overpass API: dados (licença ODbL)
- OpenFreeMap (estilo Positron): mapa de fundo, gratuito e sem chave de API
- Python 3 (só a biblioteca padrão): coleta e tratamento
- OSRM (servidor da FOSSGIS): rotas e tempos de deslocamento
- GitHub Pages: hospedagem

## Próximos passos

- Mapa de acessibilidade (calçadas, rampas)
- Canal para a comunidade sugerir locais

## Como os relatórios são montados

`scripts/montar_relatorios.py` guarda os números de cada relatório, com a tabela do IBGE ou o documento de onde vieram, e gera `dados/relatorios.json`. No site, cada relatório tem:

- **Pergunta e resumo**, em linguagem simples.
- **Números em destaque**, quase sempre comparados com o Paraná e o Brasil.
- **Gráficos** desenhados em SVG, sem biblioteca. Ao passar o mouse aparece uma dica, e "Ver os números" abre a tabela com os dados. As cores seguem uma paleta testada para daltonismo.
- **Gráficos do próprio mapa** (escolas, saúde e linhas de ônibus perto do campus), calculados na hora com os dados do mapa.
- **Glossário e fontes.**

Taxas calculadas pelo projeto (por exemplo, homicídios e leitos por habitante, e a cesta básica de uma família) estão marcadas como "cálculo do projeto". No relatório de custo de vida, a cesta básica vem do NuPEA (UTFPR Londrina); fevereiro a abril de 2026 ficaram de fora porque o valor exato não foi encontrado em fonte aberta.

## Como o campus em 3D é montado

`scripts/montar_campus3d.py` lê o recorte do OpenStreetMap (`scripts/osm_campus_raw.json`, API 0.6, 25/11/2026) e os contornos em `scripts/predios_osm.geojson`, e gera `dados/predios.geojson` e `dados/campus3d.geojson`.

- **Do OSM (dado real):** contorno, altura, número de andares, cor da fachada, material e forma do telhado, uso (biblioteca, quadra, estufa, cobertura), gramados, mata, estacionamentos, caminhos, cercas e 34 árvores mapeadas uma a uma.
- **Estimado:** altura quando o OSM não informa (3,6 m por andar); altura das coberturas (cerca de 3,3 m).
- **Ilustrativo:** uma faixa de janelas por andar, beiral de 45 cm nos telhados, curva das abóbadas (quadra e estufas) e as árvores das fileiras e da mata, distribuídas por sorteio fixo dentro das áreas do OSM.
- As cores da fachada do OSM são misturadas 30% com um bege claro, para não ficarem saturadas demais.
- No site, o botão com o cubo aproxima a câmera do campus; cada novo toque gira 90°.

Rodar de novo: `python scripts/montar_campus3d.py` e depois `python scripts/embutir_dados.py`.

## Como o site calcula os tempos de deslocamento

A origem é a portaria principal da UTFPR. Para cada local há dois tempos possíveis:

1. **Estimativa (sempre disponível, inclusive sem internet).** Distância em linha reta × fator de desvio ÷ velocidade.

   | Modo | Fator (rota real ÷ linha reta) | Velocidade |
   |---|---|---|
   | A pé | 1,35 | 4,5 km/h (75 m/min) |
   | Bicicleta | 1,46 | 13,4 km/h (223 m/min) |
   | Carro | 1,57 | 25 km/h (417 m/min) |

   Os fatores são a mediana de 128 locais da base, sorteados por faixa de distância, comparando a linha reta com a rota real do OSRM (25/11/2026). A velocidade do carro é uma suposição do projeto: o roteador considera ruas livres (cerca de 43 km/h) e ignora semáforos e trânsito.
2. **Caminho real.** Ao tocar em "A pé", "Bicicleta" ou "Carro" na ficha do local, o site consulta o OSRM (`routing.openstreetmap.de`, mantido pela FOSSGIS com dados do OpenStreetMap), desenha a rota no mapa e mostra a distância e o tempo reais. Isso precisa de internet e não funciona em ambientes que bloqueiam conexões externas. O servidor é gratuito e serve para uso leve; se o site ganhar muitos acessos, o certo é usar um servidor próprio ou um serviço pago.
