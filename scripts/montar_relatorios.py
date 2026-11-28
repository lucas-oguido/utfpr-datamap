"""Monta dados/relatorios.json: os 10 relatórios da aba Cidade.

Cada relatório tem: pergunta, resumo didático, números em destaque (kpis), gráficos, glossário ("entenda")
e fontes. Os números vêm das fontes indicadas em cada seção (consultadas em 25/11/2026).
Principais tabelas do IBGE (API SIDRA, servicodados.ibge.gov.br/api/v3/agregados):
  9514 idade e sexo · 200 população nos censos 1970-2010 · 10295 rendimento médio e mediano
  10296 classes de rendimento · 10141 nível de instrução · 9543 alfabetização · 9517 força de trabalho
  9528 CEMPRE (pessoal ocupado por setor, 2024) · 9938 condição de ocupação · 9804 água · 10105 esgoto
  9584 entorno dos domicílios
Gráficos com "tipo": "mapa" são calculados no navegador com os dados do próprio mapa.

Rodar: python scripts/montar_relatorios.py
"""
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SERIES = ['Londrina', 'Paraná', 'Brasil']


def pct(a, b):
    return round(a / b * 100, 1)


def sidra(t):
    return {'nome': f'IBGE/SIDRA, tabela {t}', 'url': f'https://sidra.ibge.gov.br/tabela/{t}'}


CIDADES = {'nome': 'IBGE Cidades', 'url': 'https://cidades.ibge.gov.br/brasil/pr/londrina/panorama'}

# ---------------------------------------------------------------- 1. demografia (IBGE 9514, 200, 6579)
H = [15358, 17173, 17046, 17839, 20808, 21763, 20894, 20037, 20605, 17164, 16714, 15808, 13023, 10790, 7951, 5351, 3323, 1680, 668, 125, 16]
M = [14836, 16586, 16015, 17538, 21204, 22433, 21679, 21647, 22703, 19426, 19559, 19182, 16668, 14288, 10929, 7704, 4959, 2833, 1251, 340, 49]
FAIXAS = [f'{i} a {i + 4}' for i in range(0, 80, 5)] + ['80 ou mais']
h = H[:16] + [sum(H[16:])]
m = M[:16] + [sum(M[16:])]
POP22 = 555965
assert sum(H) + sum(M) == POP22, sum(H) + sum(M)
jovens_adultos = H[4] + H[5] + M[4] + M[5]

demografia = {
    'id': 'demografia', 'titulo': 'Demografia', 'icone': 'pessoas', 'ano': '2022',
    'pergunta': 'Quem mora em Londrina?',
    'resumo': '',  # montado abaixo
    'kpis': [
        {'valor': '555.965', 'rotulo': 'moradores no Censo 2022', 'comp': 'estimativa para 2026: 584.465'},
        {'valor': '+9,7%', 'rotulo': 'de crescimento de 2010 a 2022', 'comp': 'eram 506.701 em 2010'},
        {'valor': '36 anos', 'rotulo': 'idade mediana', 'comp': 'Paraná: 35 anos'},
        {'valor': '99.983', 'rotulo': 'moradores na Região Leste, onde fica o campus', 'comp': '19% da população da área urbana'},
    ],
    'graficos': [
        {'tipo': 'colunas', 'titulo': 'População de Londrina nos censos', 'como_ler': 'Cada coluna é um censo do IBGE. A última é a estimativa do IBGE para 2026.',
         'rotulos': ['1970', '1980', '1991', '2000', '2010', '2022', '2026*'], 'valores': [228101, 301696, 390100, 447065, 506701, 555965, 584465],
         'projecao': [6], 'formato': 'mil', 'nota': '* estimativa, não é censo.'},
        {'tipo': 'piramide', 'titulo': 'Pirâmide etária de Londrina (2022)', 'como_ler': 'Homens à esquerda, mulheres à direita; cada barra é uma faixa de 5 anos. A faixa marcada (20 a 29 anos) é a idade típica de quem está na faculdade.',
         'faixas': FAIXAS, 'homens': h, 'mulheres': m, 'destaque': ['20 a 24', '25 a 29']},
        {'tipo': 'barras', 'titulo': 'Moradores por região da área urbana (2022)', 'como_ler': 'A Região Leste, onde fica a UTFPR, está destacada.',
         'rotulos': ['Norte', 'Oeste', 'Leste', 'Sul', 'Centro'], 'valores': [142611, 112072, 99983, 92952, 74873], 'destaque': ['Leste'], 'formato': 'int'},
    ],
    'entenda': [
        ['Idade mediana', 'A idade que divide a população ao meio: metade é mais nova, metade é mais velha.'],
        ['Índice de envelhecimento', 'Idosos (65 anos ou mais) para cada 100 jovens (até 14 anos). Em Londrina é 74,5; no Paraná, 59,2.'],
        ['Densidade', '336 moradores por km², contando também a área rural do município.'],
    ],
    'fontes': [sidra(9514), sidra(200), sidra(9515), CIDADES,
               {'nome': 'Caderno Censitário 2022 (Prefeitura)', 'url': 'https://repositorio.londrina.pr.gov.br/index.php/menu-planejamento/72601-caderno-censitario-do-perfil-de-londrina-ano-base-2022/file'}],
}
demografia['resumo'] = (f'Londrina tem 556 mil moradores e cresceu devagar na última década: +9,7% de 2010 a 2022. '
                        f'A cidade está envelhecendo, mas a faixa de 20 a 29 anos, idade da maioria dos universitários, '
                        f'ainda soma {str(pct(jovens_adultos, POP22)).replace(".", ",")}% dos moradores.')

# ---------------------------------------------------------------- 2. renda (IBGE 10295, 10296)
classes = {  # % dos moradores, rendimento domiciliar per capita (salário mínimo de 2022 = R$ 1.212)
    'Sem rendimento': (2.30, 1.98, 2.86),
    'Até R$ 606 (½ SM)': (3.23 + 9.84, 3.75 + 12.07, 10.43 + 18.49),
    'R$ 606 a 1.212': (26.01, 29.48, 29.24),
    'R$ 1.212 a 2.424': (30.23, 31.42, 22.88),
    'R$ 2.424 a 3.636': (12.54, 10.31, 7.37),
    'R$ 3.636 a 6.060': (9.00, 6.68, 5.05),
    'Mais de R$ 6.060': (5.13 + 1.20 + .34 + .18, 3.33 + .63 + .19 + .16, 2.79 + .58 + .18 + .14),
}
renda = {
    'id': 'renda', 'titulo': 'Renda', 'icone': 'dinheiro', 'ano': '2022',
    'pergunta': 'Quanto ganham os moradores?',
    'resumo': 'A renda por pessoa em Londrina é maior que a do Paraná e a do Brasil. Mas a média é puxada por quem ganha muito: '
              'metade dos moradores vive com até R$ 1.500 por mês, e 4 em cada 10 com até um salário mínimo por pessoa da casa.',
    'kpis': [
        {'valor': 'R$ 2.333', 'rotulo': 'renda média por morador, por mês', 'comp': 'Paraná: R$ 1.965 · Brasil: R$ 1.638'},
        {'valor': 'R$ 1.500', 'rotulo': 'renda mediana por morador', 'comp': 'Paraná: R$ 1.275 · Brasil: R$ 1.000'},
        {'valor': 'R$ 50.362', 'rotulo': 'PIB por habitante (2023)', 'comp': 'tudo o que a cidade produz, dividido pelos moradores'},
        {'valor': '2,6 SM', 'rotulo': 'salário médio no emprego formal (2023)', 'comp': 'SM = salário mínimo'},
    ],
    'graficos': [
        {'tipo': 'grupos', 'titulo': 'Renda por morador: média e mediana (2022)', 'como_ler': 'Compare as barras de cada grupo. A distância entre média e mediana mostra a desigualdade: quanto maior, mais a média é puxada pelos mais ricos.',
         'series': SERIES, 'rotulos': ['Média', 'Mediana'], 'valores': [[2332.51, 1965.12, 1638.06], [1500, 1274.67, 1000]], 'formato': 'brl'},
        {'tipo': 'grupos', 'titulo': 'Moradores por faixa de renda por pessoa (2022)', 'como_ler': 'Renda da casa dividida pelo número de moradores. Londrina tem menos gente nas faixas mais baixas e mais nas faixas acima de R$ 2.424.',
         'series': SERIES, 'rotulos': list(classes), 'valores': [[round(v, 1) for v in t] for t in classes.values()], 'formato': 'pct'},
    ],
    'entenda': [
        ['Média x mediana', 'A média soma tudo e divide pelo número de pessoas; poucos salários altos a puxam para cima. A mediana é o valor do meio: metade ganha menos, metade ganha mais.'],
        ['Renda per capita', 'Toda a renda da casa dividida pelo número de moradores, inclusive crianças.'],
        ['Salário mínimo', 'Em 2022, ano do Censo, era R$ 1.212.'],
    ],
    'fontes': [sidra(10295), sidra(10296), CIDADES],
}

# ---------------------------------------------------------------- 3. educação (IBGE 10141, 9543)
educacao = {
    'id': 'educacao', 'titulo': 'Educação', 'icone': 'livro', 'ano': '2022–2025',
    'pergunta': 'Como estão o estudo e as escolas?',
    'resumo': 'Londrina é uma cidade universitária: 3 em cada 10 adultos têm diploma de faculdade, bem acima do Brasil (menos de 2 em 10). '
              'Quase todas as crianças de 6 a 14 anos estão na escola, e a rede pública tirou 7,0 no IDEB dos anos iniciais.',
    'kpis': [
        {'valor': '30,2%', 'rotulo': 'dos adultos (25 anos ou mais) com ensino superior', 'comp': 'Paraná: 20,7% · Brasil: 18,4%'},
        {'valor': '97,2%', 'rotulo': 'das pessoas de 15 anos ou mais sabem ler e escrever', 'comp': 'Paraná: 95,7% · Brasil: 93,0%'},
        {'valor': '98,5%', 'rotulo': 'das crianças de 6 a 14 anos na escola', 'comp': '2022'},
        {'valor': '7,0', 'rotulo': 'IDEB dos anos iniciais (rede pública)', 'comp': 'anos finais: 5,8'},
    ],
    'graficos': [
        {'tipo': 'pilha', 'titulo': 'Até onde os adultos estudaram (25 anos ou mais, 2022)', 'como_ler': 'Cada barra soma 100%. O trecho mais escuro é quem terminou a faculdade.',
         'series': ['Sem instrução ou fundamental incompleto', 'Fundamental completo', 'Médio completo', 'Superior completo'],
         'rotulos': SERIES, 'valores': [[26.24, 13.76, 29.79, 30.21], [33.95, 14.13, 31.18, 20.74], [35.24, 14.02, 32.34, 18.39]], 'formato': 'pct', 'sequencial': True},
        {'tipo': 'mapa', 'fonte': 'educacao', 'titulo': 'Escolas e faculdades perto do campus', 'como_ler': 'Locais de educação do mapa (escolas, colégios, cursos e faculdades) por distância da UTFPR.'},
    ],
    'entenda': [
        ['IDEB', 'Nota de 0 a 10 do Ministério da Educação que junta aprovação dos alunos e desempenho em provas.'],
        ['Médio completo', 'Inclui quem terminou o ensino médio e quem começou a faculdade, mas não terminou.'],
    ],
    'fontes': [sidra(10141), sidra(9543), CIDADES],
}

# ---------------------------------------------------------------- 4. emprego (IBGE 9517, 9528; Caged)
setores = [('Comércio e reparação de veículos', 61610), ('Serviços administrativos', 28419), ('Indústria', 23915), ('Saúde e serviços sociais', 21258),
           ('Educação', 19121), ('Serviços profissionais e técnicos', 14807), ('Construção', 14684), ('Hotéis, bares e restaurantes', 13307),
           ('Transporte e correio', 10543), ('Informação e comunicação', 10046)]
outros = 250404 - sum(v for _, v in setores)
assert outros == 32694
emprego = {
    'id': 'emprego', 'titulo': 'Emprego', 'icone': 'maleta', 'ano': '2022–2025',
    'pergunta': 'Tem trabalho na cidade?',
    'resumo': 'Pouca gente procura emprego sem encontrar: 3,7% em 2022, bem abaixo do Brasil (5,7%). '
              'O comércio é o setor que mais emprega, com 1 em cada 4 vagas, e em 2025 a cidade abriu 6,5 mil empregos com carteira assinada.',
    'kpis': [
        {'valor': '3,7%', 'rotulo': 'taxa de desocupação (2022)', 'comp': 'Paraná: 3,5% · Brasil: 5,7%'},
        {'valor': '281.825', 'rotulo': 'pessoas trabalhando (2022)', 'comp': '61% das pessoas com 14 anos ou mais'},
        {'valor': '+6.528', 'rotulo': 'empregos formais criados em 2025', 'comp': 'alta de 3,78%; 2º maior saldo do Paraná'},
        {'valor': '250.404', 'rotulo': 'pessoas ocupadas em empresas e órgãos (2024)', 'comp': 'Cadastro Central de Empresas'},
    ],
    'graficos': [
        {'tipo': 'barras', 'titulo': 'Onde as pessoas trabalham: pessoal ocupado por setor (2024)', 'como_ler': 'Empregados e donos em empresas e órgãos públicos. Não inclui quem trabalha por conta própria sem CNPJ.',
         'rotulos': [s for s, _ in setores] + ['Outros setores'], 'valores': [v for _, v in setores] + [outros], 'destaque': ['Comércio e reparação de veículos'], 'formato': 'int', 'total': 250404},
        {'tipo': 'grupos', 'titulo': 'Taxa de desocupação (2022)', 'como_ler': 'De cada 100 pessoas que trabalham ou procuram trabalho, quantas estavam procurando sem encontrar.',
         'series': SERIES, 'rotulos': ['Desocupação'], 'valores': [[pct(10761, 292585), pct(208333, 5870116), pct(5328323, 94007817)]], 'formato': 'pct'},
    ],
    'entenda': [
        ['Taxa de desocupação', 'Pessoas sem trabalho que procuraram emprego, divididas por todos que trabalham ou procuram (a força de trabalho).'],
        ['Emprego formal', 'Com carteira assinada. O saldo é contratações menos demissões no ano (Novo Caged).'],
        ['Três fontes', 'Censo (todos os trabalhadores, 2022), Cadastro Central de Empresas (empresas e órgãos, 2024) e Novo Caged (carteira assinada, 2025).'],
    ],
    'fontes': [sidra(9517), sidra(9528),
               {'nome': 'Relatório de Gestão SMTER 2025 (Novo Caged)', 'url': 'https://repositorio.londrina.pr.gov.br/index.php/menu-trabalho/73650-relatorio-de-gestao-smter/file'}],
}

# ---------------------------------------------------------------- 5. habitação (IBGE 9938, 9804, 10105)
habitacao = {
    'id': 'habitacao', 'titulo': 'Habitação', 'icone': 'casa', 'ano': '2022', 'link_moradia': True,
    'pergunta': 'Como são as moradias?',
    'resumo': 'Mais gente mora de aluguel em Londrina do que no resto do Paraná (27% contra 22%), o que combina com uma cidade de estudantes. '
              'Quase todas as casas recebem água encanada da rede e estão ligadas ao esgoto.',
    'kpis': [
        {'valor': '27,5%', 'rotulo': 'dos moradores vivem de aluguel', 'comp': 'Paraná: 22,0% · Brasil: 20,9%'},
        {'valor': '209.379', 'rotulo': 'domicílios ocupados', 'comp': '2,64 moradores por domicílio'},
        {'valor': '95,0%', 'rotulo': 'dos domicílios com água da rede geral', 'comp': 'Paraná: 88,8% · Brasil: 83,9%'},
        {'valor': '92,8%', 'rotulo': 'dos domicílios ligados à rede de esgoto', 'comp': 'Paraná: 70,3% · Brasil: 64,7%'},
    ],
    'graficos': [
        {'tipo': 'pilha', 'titulo': 'Moradores por condição do imóvel (2022)', 'como_ler': 'Cada barra soma 100% dos moradores. Compare o trecho do aluguel.',
         'series': ['Próprio', 'Alugado', 'Cedido ou emprestado', 'Outra'], 'rotulos': SERIES,
         'valores': [[65.78, 27.46, 5.53, 1.23], [70.84, 22.01, 6.32, .83], [72.70, 20.86, 5.62, .82]], 'formato': 'pct'},
        {'tipo': 'grupos', 'titulo': 'Água e esgoto pela rede pública (2022)', 'como_ler': 'Percentual dos domicílios. Esgoto inclui fossa ligada à rede.',
         'series': SERIES, 'rotulos': ['Água da rede geral', 'Esgoto na rede'],
         'valores': [[95.0, 88.8, 83.9], [pct(194268, 209379), pct(2957302, 4209432), pct(46875340, 72456368)]], 'formato': 'pct'},
    ],
    'entenda': [
        ['Domicílio', 'Casa ou apartamento onde mora pelo menos uma pessoa.'],
        ['Cedido', 'Moradia emprestada por parente, patrão ou outra pessoa, sem pagar aluguel.'],
    ],
    'fontes': [sidra(9938), sidra(9804), sidra(10105),
               {'nome': 'Caderno Censitário 2022, tabela 2.7', 'url': 'https://repositorio.londrina.pr.gov.br/index.php/menu-planejamento/72329-2-7-caderno-censitario/file'}],
}

# ---------------------------------------------------------------- 6. segurança (IPARDES/Perfil, Sesp-PR)
seguranca = {
    'id': 'seguranca', 'titulo': 'Segurança', 'icone': 'escudo', 'ano': '2018–2025',
    'pergunta': 'A cidade é segura?',
    'resumo': 'Os homicídios oscilaram entre 47 e 73 por ano de 2018 a 2023 e caíram em 2025: foram 14 no 1º semestre, contra 23 no mesmo período de 2024. '
              'O Paraná fechou 2025 com a menor taxa de homicídios da série histórica.',
    'kpis': [
        {'valor': '73', 'rotulo': 'homicídios dolosos em 2023', 'comp': '13,1 por 100 mil moradores (cálculo do projeto)'},
        {'valor': '9,9', 'rotulo': 'homicídios por 100 mil no Paraná em 2025', 'comp': 'menor taxa da série da Sesp'},
    ],
    'variacao': [
        {'rotulo': 'Homicídios no 1º semestre', 'antes': ['2024', 23], 'depois': ['2025', 14]},
        {'rotulo': 'Feminicídios no ano', 'antes': ['2024', 5], 'depois': ['2025', 1]},
        {'rotulo': 'Roubos de janeiro a agosto', 'antes': ['2022', 965], 'depois': ['2023', 611]},
    ],
    'graficos': [
        {'tipo': 'colunas', 'titulo': 'Vítimas de homicídio doloso em Londrina', 'como_ler': 'Uma coluna por ano. Os números variam bastante de um ano para o outro; olhe a tendência, não um ano isolado.',
         'rotulos': ['2018', '2019', '2020', '2021', '2022', '2023'], 'valores': [47, 60, 73, 55, 65, 73], 'formato': 'int'},
    ],
    'falta': 'A Sesp-PR não publica as ocorrências por bairro em formato aberto; por isso este relatório não mostra a distribuição pela cidade nem a Região Leste separada.',
    'entenda': [
        ['Homicídio doloso', 'Quando alguém mata outra pessoa de propósito. Inclui feminicídios e homicídios dolosos no trânsito.'],
        ['Taxa por 100 mil', 'Número de casos dividido pela população e multiplicado por 100 mil, para comparar cidades de tamanhos diferentes.'],
    ],
    'fontes': [
        {'nome': 'IPARDES, via Perfil de Londrina 2024', 'url': 'https://repositorio.londrina.pr.gov.br/index.php/menu-planejamento/gpi/perfil-de-londrina-2024/60286-4-6-20/file'},
        {'nome': 'Prefeitura, via Bem Paraná', 'url': 'https://www.bemparana.com.br/noticias/parana/cidadesdoparana/novo-plano-de-seguranca-em-londrina-une-forcas-policiais-e-promete-reduzir-crimes/'},
        {'nome': 'Sesp-PR (AEN)', 'url': 'https://www.parana.pr.gov.br/aen/Noticia/Com-queda-de-24-nos-casos-Parana-alcanca-menor-taxa-de-homicidios-da-historia'},
        {'nome': 'Sesp-PR, roubos 2022-2023 (AEN, via Bem Paraná)', 'url': 'https://www.bemparana.com.br/noticias/parana/municipios-mais-populosos-do-parana-registram-reducao-de-criminalidade-em-2023-com-destaque-para-queda-de-homicidios/'},
        {'nome': 'Sesp-PR, feminicídios (Banda B)', 'url': 'https://www.bandab.com.br/?p=1837686'},
    ],
}

# ---------------------------------------------------------------- 7. saúde
saude = {
    'id': 'saude', 'titulo': 'Saúde', 'icone': 'cruz', 'ano': '2024–2025',
    'pergunta': 'Onde se cuidar?',
    'resumo': 'O primeiro atendimento pelo SUS é na UBS (posto de saúde) do bairro, e Londrina tem 54. '
              'Para internação, a cidade tem 30 hospitais e clínicas, com quase 2,5 mil leitos.',
    'kpis': [
        {'valor': '54', 'rotulo': 'Unidades Básicas de Saúde (UBS)', 'comp': '2024'},
        {'valor': '2.486', 'rotulo': 'leitos hospitalares', 'comp': '30 hospitais e clínicas (2024)'},
        {'valor': '4,5', 'rotulo': 'leitos por mil moradores', 'comp': 'cálculo do projeto com a população de 2022'},
        {'valor': '11,0', 'rotulo': 'mortes de bebês por mil nascidos', 'comp': 'mortalidade infantil, 2025'},
    ],
    'graficos': [
        {'tipo': 'mapa', 'fonte': 'saude', 'titulo': 'Saúde e farmácias perto do campus', 'como_ler': 'Locais do mapa por distância da UTFPR. Saúde inclui UBS, clínicas, laboratórios e hospitais.'},
    ],
    'entenda': [
        ['UBS', 'Unidade Básica de Saúde, o "postinho": consultas, vacinas e encaminhamentos pelo SUS, de graça.'],
        ['Mortalidade infantil', 'Bebês que morrem antes de completar 1 ano, para cada mil nascidos vivos.'],
    ],
    'fontes': [
        {'nome': 'Guia do Investidor 2026 (Prefeitura)', 'url': 'https://repositorio.londrina.pr.gov.br/index.php/menu-planejamento/gpi/guia-do-investidor-2026-7/73306-copia-de-apresentacao-guia-do-investidor-2026-7/file'},
        CIDADES, {'nome': 'Mapa do UTFPR DataMap (OSM e Google Maps)', 'url': '#mapa'}],
}

# ---------------------------------------------------------------- 8. mobilidade (Bus2, CMTU, IBGE 9584)
mobilidade = {
    'id': 'mobilidade', 'titulo': 'Mobilidade', 'icone': 'onibus', 'ano': '2024–2026',
    'pergunta': 'Como se locomover?',
    'resumo': 'O ônibus custa R$ 6,25 e a rede tem 142 linhas. Perto do campus passam 8 linhas. '
              'Londrina tem o dobro da média do Paraná de casas com ponto de ônibus na própria quadra.',
    'kpis': [
        {'valor': 'R$ 6,25', 'rotulo': 'tarifa do ônibus desde janeiro de 2026', 'comp': 'reajuste de 8,67%'},
        {'valor': '142', 'rotulo': 'linhas de ônibus na cidade', 'comp': '382 ônibus (TCGL 244, Londrisul 138)'},
        {'valor': '2,34 mi', 'rotulo': 'passageiros por mês', 'comp': 'média de 2024'},
        {'valor': '244.220', 'rotulo': 'automóveis registrados', 'comp': '2024'},
    ],
    'graficos': [
        {'tipo': 'mapa', 'fonte': 'onibus', 'titulo': 'Linhas que passam perto do campus', 'como_ler': 'Paradas de cada linha que aparecem no mapa, a até 3 km da UTFPR (dados oficiais do Bus2). Uma parada pode atender mais de uma linha. Veja o trajeto na aba Ônibus.'},
        {'tipo': 'grupos', 'titulo': 'Domicílios com ponto de ônibus na própria quadra (2022)', 'como_ler': 'Percentual dos domicílios urbanos pesquisados que têm um ponto de ônibus ou van na face da quadra.',
         'series': SERIES, 'rotulos': ['Ponto de ônibus na quadra'], 'valores': [[pct(40553, 204251), pct(389556, 3729182), pct(5901172, 63104296)]], 'formato': 'pct'},
    ],
    'entenda': [
        ['Face da quadra', 'O lado do quarteirão onde fica a casa, da esquina até a outra esquina.'],
        ['Terminal Central', 'Onde quase todas as linhas se encontram; dá para trocar de ônibus sem pagar outra passagem.'],
    ],
    'fontes': [
        {'nome': 'Bus2 (sistema oficial indicado pela CMTU)', 'url': 'https://www.bus2.info/'},
        {'nome': 'Diário do Transporte (tarifa)', 'url': 'https://diariodotransporte.com.br/2026/01/18/valor-da-passagem-de-onibus-em-londrina-pr-sobe-para-r-625-a-partir-desta-segunda-feira-19/'},
        {'nome': 'Perfil de Londrina 2026 (CMTU)', 'url': 'https://repositorio.londrina.pr.gov.br/index.php/menu-planejamento/diretoria-de-planejamento/gpi/perfil-de-londrina-2026/75710-3-3-8-6/file'},
        {'nome': 'Perfil de Londrina 2025 (veículos)', 'url': 'https://repositorio.londrina.pr.gov.br/index.php/menu-planejamento/gpi/perfil-de-londrina-2025/68705-3-3-1-5/file'},
        sidra(9584)],
}

# ---------------------------------------------------------------- 9. infraestrutura (IBGE 9584)
L, P, B = 204251, 3729182, 63104296
ent = [
    ('Iluminação pública', 202124, 3669407, 61591239),
    ('Rua pavimentada', 200623, 3444958, 56352323),
    ('Calçada', 198883, 3311115, 53570529),
    ('Árvore na rua', 15369 + 29281 + 153896, 646319 + 588726 + 1862424, 12718904 + 8524388 + 20756799),
    ('Bueiro ou boca de lobo', 191510, 3129989, 34719280),
    ('Rampa para cadeirante', 90673, 1436338, 10281066),
]
infra = {
    'id': 'infraestrutura', 'titulo': 'Infraestrutura', 'icone': 'poste', 'ano': '2022',
    'pergunta': 'Como são as ruas?',
    'resumo': 'Quase todas as ruas de Londrina têm asfalto, iluminação, calçada e árvores, acima da média do Paraná e do Brasil. '
              'O ponto fraco é a acessibilidade: menos da metade das casas tem rampa para cadeirante na quadra.',
    'kpis': [
        {'valor': f'{pct(ent[1][1], L)}%'.replace('.', ','), 'rotulo': 'dos domicílios em rua pavimentada', 'comp': f'Paraná: {pct(ent[1][2], P)}% · Brasil: {pct(ent[1][3], B)}%'.replace('.', ',')},
        {'valor': f'{pct(ent[3][1], L)}%'.replace('.', ','), 'rotulo': 'com árvore na rua', 'comp': f'Paraná: {pct(ent[3][2], P)}% · Brasil: {pct(ent[3][3], B)}%'.replace('.', ',')},
        {'valor': f'{pct(ent[5][1], L)}%'.replace('.', ','), 'rotulo': 'com rampa para cadeirante na quadra', 'comp': f'Paraná: {pct(ent[5][2], P)}% · Brasil: {pct(ent[5][3], B)}%'.replace('.', ',')},
        {'valor': '128 km²', 'rotulo': 'de área urbanizada', 'comp': '8% do município'},
    ],
    'graficos': [
        {'tipo': 'grupos', 'titulo': 'O que existe na rua de casa (2022)', 'como_ler': 'Percentual dos domicílios que têm cada item na face da quadra. Barras mais longas = melhor.',
         'series': SERIES, 'rotulos': [e[0] for e in ent], 'valores': [[pct(e[1], L), pct(e[2], P), pct(e[3], B)] for e in ent], 'formato': 'pct'},
    ],
    'entenda': [
        ['Pesquisa do Entorno', 'No Censo 2022, o IBGE percorreu as quadras das áreas urbanas e anotou o que existe em frente a cada casa.'],
        ['Bueiro', 'Abertura que recolhe a água da chuva; ajuda a evitar alagamentos.'],
    ],
    'fontes': [sidra(9584), CIDADES],
}

# ---------------------------------------------------------------- Custo de vida
# Cesta básica: pesquisa mensal do NuPEA (UTFPR Londrina), 13 alimentos para um adulto, média de 11 supermercados.
# Valores de 2026 conferidos entre si: cada mês bate com a variação publicada sobre o mês anterior.
# Fevereiro a abril não foram encontrados com valor exato nas fontes abertas.
CESTA = [('jan', 636.10), ('mai', 721.31), ('jun', 731.47), ('jul', 649.73), ('ago', 674.59), ('set', 716.68), ('out', 734.81)]
TARIFA = 6.25                      # passagem de ônibus desde 19/01/2026 (CMTU)
VIAGENS = 44                       # ida e volta em 22 dias úteis
_alug = json.loads((RAIZ / 'dados' / 'aluguel_mercado.json').read_text(encoding='utf-8'))
_kit = next(t for t in _alug['tipos'] if t['id'] == 'kitnet')
KITNET, N_KIT = _kit['mediana'], _kit['n']
cesta_out = CESTA[-1][1]
onibus_mes = TARIFA * VIAGENS
total_mes = KITNET + cesta_out + onibus_mes
brl = lambda v: 'R$ ' + f'{v:,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')
brl0 = lambda v: 'R$ ' + f'{round(v):,}'.replace(',', '.')
custo = {
    'id': 'custo', 'titulo': 'Custo de vida', 'icone': 'carrinho', 'ano': '2026', 'link_moradia': True,
    'pergunta': 'Quanto custa viver aqui?',
    'resumo': f'A cesta básica para um adulto custou {brl(cesta_out)} em outubro de 2026, o maior valor do ano, segundo a pesquisa do NuPEA, da própria UTFPR Londrina. '
              f'Somando aluguel de kitnet, comida e ônibus, um estudante gasta perto de {brl0(total_mes)} por mês só com o básico.',
    'kpis': [
        {'valor': brl(cesta_out), 'rotulo': 'cesta básica para um adulto (out/2026)', 'comp': 'alta de 2,53% no mês e de 15,5% desde janeiro'},
        {'valor': brl(cesta_out * 3), 'rotulo': 'cesta para uma família de 2 adultos e 2 crianças', 'comp': 'cálculo do projeto: 3 vezes a cesta de um adulto, como faz o NuPEA'},
        {'valor': 'R$ 561,46', 'rotulo': 'a mesma cesta comprando sempre o item mais barato', 'comp': 'economia de 23,6% (out/2026)'},
        {'valor': brl(TARIFA), 'rotulo': 'passagem de ônibus', 'comp': f'ida e volta em 22 dias: {brl0(onibus_mes)} por mês'},
    ],
    'graficos': [
        {'tipo': 'colunas', 'titulo': 'Cesta básica para um adulto em Londrina (2026)',
         'como_ler': 'Valor médio em 11 supermercados no fim de cada mês. Fevereiro a abril não aparecem porque não achamos o valor exato publicado.',
         'rotulos': [m for m, _ in CESTA], 'valores': [v for _, v in CESTA], 'formato': 'brl'},
        {'tipo': 'barras', 'titulo': 'Gasto básico de um estudante por mês',
         'como_ler': f'Soma de {brl0(total_mes)}. Aluguel = mediana das kitnets anunciadas perto do campus; ônibus = 44 passagens inteiras. Não inclui condomínio, energia, água, internet e gás.',
         'rotulos': ['Aluguel de kitnet', 'Cesta básica (1 adulto)', 'Ônibus (44 passagens)'], 'valores': [KITNET, round(cesta_out, 2), onibus_mes],
         'formato': 'brl', 'destaque': ['Aluguel de kitnet']},
    ],
    'falta': f'O aluguel de kitnet vem de só {N_KIT} anúncios, então é uma indicação. Energia, água, gás e internet não entraram: não há pesquisa aberta e atual desses gastos em Londrina.',
    'entenda': [
        ['Cesta básica', 'Os 13 alimentos definidos em lei (carne, leite, feijão, arroz, pão, café, tomate e outros) na quantidade que um adulto consome em um mês.'],
        ['NuPEA', 'Núcleo de Pesquisas Econômicas Aplicadas da UTFPR Londrina. Pesquisa os preços da cesta em 11 supermercados da cidade todo mês.'],
        ['Mediana', 'O valor do meio: metade dos anúncios custa menos e metade custa mais.'],
    ],
    'fontes': [
        {'nome': 'NuPEA/UTFPR: Inflação da Cesta Básica em Londrina', 'url': 'https://www.nupea.org/infla%C3%A7%C3%A3o-da-cesta-b%C3%A1sica/infla%C3%A7%C3%A3o-da-cesta-b%C3%A1sica-em-londrina'},
        {'nome': 'Folha de Londrina: cesta de outubro de 2026', 'url': 'https://www.folhadelondrina.com.br/economia/cesta-basica-sobe-253-em-outubro-e-atinge-maior-valor-no-ano-3329073e.html'},
        {'nome': 'Paiquerê FM: alta de 15,5% em 2026', 'url': 'https://paiquerefm.com.br/cesta-basica-acumula-alta-de-155-em-londrina-e-pesa-no-orcamento-das-familias/'},
        {'nome': 'Tudo Ibiporã: cesta de setembro de 2026', 'url': 'https://tudoibipora.com.br/cesta-basica-de-londrina-sobe-624-e-chega-a-r-71668/'},
        {'nome': 'Folha de Londrina: cesta de julho e de janeiro de 2026', 'url': 'https://www.folhadelondrina.com.br/opiniao/alivio-para-as-compras-do-mes-3316433e.html'},
        {'nome': 'Folha de Londrina: cestas de maio e junho (página do NuPEA)', 'url': 'https://www.folhadelondrina.com.br/tags/nupea'},
        {'nome': 'Diário do Transporte (tarifa)', 'url': 'https://diariodotransporte.com.br/2026/01/18/valor-da-passagem-de-onibus-em-londrina-pr-sobe-para-r-625-a-partir-desta-segunda-feira-19/'},
    ],
}

saida = {
    'data_coleta': '2026-11-25', 'versao': 2,
    'titulo': 'Relatórios: Londrina e a Região Leste',
    'secoes': [demografia, renda, educacao, emprego, habitacao, custo, seguranca, saude, mobilidade, infra],
}
(RAIZ / 'dados' / 'relatorios.json').write_text(json.dumps(saida, ensure_ascii=False, indent=1), encoding='utf-8')
for s in saida['secoes']:
    print(s['id'], '|', len(s['kpis']), 'kpis |', [g['tipo'] for g in s['graficos']])
