# Segurança Pública — Paraná e Telêmaco Borba

Análise de dados públicos de segurança em dois níveis:

- **Paraná** — 399 municípios, 2018–2025: mortes violentas, crimes por AISP, população, Censo 2022, PIB e IPDM.
- **Telêmaco Borba** — 141 setores censitários: perfil do Censo 2022, equipamentos urbanos e vias (OpenStreetMap).

## Perguntas do projeto

**Pergunta principal:** como evoluíram as mortes violentas e os crimes em Telêmaco Borba e na sua região (22ª AISP),
como o município se posiciona frente ao Paraná e a cidades semelhantes, e o que está associado às taxas mais altas?

| # | Pergunta | Situação | Onde |
|---|---|---|---|
| 1 | Como homicídios, roubos e furtos evoluíram nos últimos anos? | ✅ Respondida | [01](notebooks/01_serie_temporal.ipynb) |
| 2 | Existe sazonalidade? | ✅ Respondida | [01](notebooks/01_serie_temporal.ipynb) |
| 3 | Existem diferenças por mês ou dia da semana? | ◐ Parcial: por mês sim; por dia da semana não há dado público | [01](notebooks/01_serie_temporal.ipynb) |
| 4 | Existem regiões **dentro da cidade** com mais ocorrências? | ❌ Em aberto | — |
| 5 | Há relação com densidade, comércio, renda, escolas, bares, saneamento? | ◐ Parcial: entre municípios sim; dentro da cidade não | [04](notebooks/04_modelo_explicativo.ipynb) |
| 6 | Há relação com a expansão urbana? | ❌ Em aberto | — |
| 7 | Como Telêmaco Borba se compara a municípios semelhantes? | ✅ Respondida | [02](notebooks/02_comparacao_cidades_semelhantes.ipynb), [04](notebooks/04_modelo_explicativo.ipynb) |
| 8 | Existem concentrações espaciais (Moran, LISA, Gi\*)? | ◐ Parcial: no Paraná sim; dentro da cidade não | [03](notebooks/03_concentracao_espacial.ipynb) |
| 9 | Quais tipos de crime andam juntos? | ✅ Respondida | [painel](#painel) |
| 10 | Qual o perfil das vítimas (sexo)? E dos autores? | ◐ Parcial: vítimas por sexo sim (Sinesp); autores não há dado público | [painel](#painel) |

### Perguntas em aberto: falta de transparência dos dados

As perguntas 4, 5, 8 e 10 (dentro da cidade e perfil dos autores) e a 3 (dia da semana) ficam em aberto porque
**os órgãos responsáveis não publicam os dados necessários**:

- **SESP-PR / CAPE** publica furtos, roubos, ameaças e lesões apenas somados por AISP (em Telêmaco, 10 municípios
  juntos), mortes violentas apenas por município e mês, e nenhum crime por bairro, setor censitário, endereço,
  dia da semana ou horário. Curitiba é a única cidade com dados por bairro (só mortes).
- **Sinesp / MJSP** publica vítimas por sexo e faixa etária por município, mas nada sobre os autores.
- Sem ocorrências por local, não há mapa de calor, LISA ou Gi\* dentro de Telêmaco Borba, nem como cruzar os crimes
  com a base de setores e equipamentos urbanos que já está pronta (`telemaco_setores_indicadores.csv`).

A pergunta 6 depende da base do MapBiomas por município, ainda não incorporada.

**Caminho para responder:** pedido pela Lei de Acesso à Informação (Lei 12.527/2011) à SESP-PR, pedindo as
ocorrências de Telêmaco Borba por bairro, natureza, mês, dia da semana e horário, com perfil anonimizado de vítimas e
autores.

## Painel

O painel reúne as respostas em uma página: indicadores principais, evolução das mortes e dos crimes, sazonalidade,
mapa (azul-claro → vermelho-escuro), comparação com cidades semelhantes, correlação entre tipos de crime,
vítimas por sexo e as perguntas em aberto.

![Painel](dashboard/captura_painel.jpg)

Para abrir localmente (o navegador precisa de um servidor para ler os CSV):

```bash
python -m http.server          # na raiz do repositório
# abra http://localhost:8000/dashboard/
```

Com o GitHub Pages ativado na branch `main`, o painel fica em `https://dbrll01.github.io/seguranca-publica-telemaco-borba/dashboard/`.

**Principais respostas**

- Telêmaco Borba teve 28,2 mortes violentas por 100 mil hab./ano em 2021–2025: **1,8× o Paraná** e **1,76× o esperado**
  pelo seu perfil socioeconômico — 2º maior excesso entre as 38 cidades com 50 mil+ habitantes.
- O excesso é **regional**: Telêmaco, Tibagi e Ventania formavam um agrupamento de taxas altas, que se desfez em 2023–2025.
  Em 2025 a taxa de Telêmaco (9,0) ficou abaixo da do estado.
- Na 22ª AISP, roubos caíram 88% e furtos 49% (2017–2025); **lesão corporal subiu 16%** e é o único crime com
  sazonalidade clara (setembro a janeiro).
- Crimes que andam juntos entre regiões: **ameaça e lesão corporal** (ρ = 0,81), **roubos e roubos de veículos** (0,79),
  **furtos e roubos** (0,72). As mortes violentas quase não se correlacionam com os crimes patrimoniais.

## Estrutura

```
├── main.py                 roda tudo: originais -> csv -> processados
├── notebooks/              análises, uma por etapa (gráficos em notebooks/figuras/)
├── dashboard/              painel: pagina.html (fonte), index.html (gerado), dash-local.js
├── requirements.txt
├── src/
│   ├── config.py           caminhos
│   ├── utils.py            funções auxiliares
│   ├── converter_cape.py   PDFs da CAPE/SESP-PR -> CSV
│   ├── converter_ibge.py   planilhas, zips, txt e malhas do IBGE -> CSV
│   ├── converter_outros.py Ipardes (IPDM) e OpenStreetMap -> CSV
│   ├── indicadores_censo.py      indicadores do Censo (iguais para município e setor)
│   ├── montar_base_parana.py     bases do Paraná
│   ├── montar_base_telemaco.py   base de Telêmaco Borba
│   ├── estatistica.py            testes usados nos notebooks (Mann-Kendall, Sen, força sazonal, Bayes empírico)
│   ├── dados_dashboard.py        dados do painel (dados/dashboard/)
│   └── gerar_dashboard.py        monta dashboard/index.html
└── dados/
    ├── originais/          arquivos como baixados das fontes (só renomeados)
    ├── csv/                cada original convertido para CSV, sem tratamento
    ├── processados/        bases integradas, prontas para análise
    └── dashboard/          dados resumidos que o painel lê
```

## Como rodar

```bash
pip install -r requirements.txt
python main.py
```

Precisa também do `pdftotext` (pacote **poppler**: `apt install poppler-utils`, `brew install poppler`
ou, no Windows, `conda install -c conda-forge poppler`).

## Análises

| # | Notebook | Pergunta | Principal resultado |
|---|---|---|---|
| 01 | [Série temporal](notebooks/01_serie_temporal.ipynb) | Como evoluíram mortes e crimes em Telêmaco e na 22ª AISP? Há tendência e sazonalidade? | Mortes violentas em picos (até 2,6× o Paraná em 2018–2022) e no nível do estado em 2023–2025; roubos −88% e furtos −49% na região; lesão corporal em alta (+16%) |
| 02 | [Comparação com cidades semelhantes](notebooks/02_comparacao_cidades_semelhantes.ipynb) | Telêmaco tem mais mortes do que o esperado para o seu perfil? | Sim: 1,8× o Paraná e as cidades gêmeas, 2,0× as de mesmo porte (2021–2025); a renda não explica; a violência é regional (22ª AISP) |
| 03 | [Concentração espacial](notebooks/03_concentracao_espacial.ipynb) | As mortes se agrupam no Paraná? Telêmaco está num agrupamento? | Sim (Moran I = 0,26): Telêmaco, Tibagi e Ventania formavam um agrupamento alto-alto, presente em 2018–2020 e desfeito em 2023–2025 |
| 04 | [Modelo explicativo](notebooks/04_modelo_explicativo.ipynb) | Descontadas as características dos municípios, Telêmaco ainda tem mais mortes que o esperado? | Pelo perfil socioeconômico, 1,76× o esperado (2º entre 38 cidades com 50 mil+); com o histórico da vizinhança, 1,32× e sem significância: o excesso é regional |

## Bases processadas (`dados/processados/`)

| Arquivo | Unidade | Conteúdo |
|---|---|---|
| `parana_painel_municipios_2018_2025.csv` | município × ano | população, homicídios, feminicídio, latrocínio, lesão seguida de morte, MVI, taxas por 100 mil, PIB, IPDM |
| `parana_municipios_indicadores.csv` | município | taxa de MVI 2025 e média 2021–2025, indicadores do Censo 2022, PIB per capita 2023, IPDM 2022, geometria |
| `aisp_indicadores_mensal_2017_2025.csv` | AISP × mês | 21 indicadores da CAPE (furtos, roubos, ameaça, lesão corporal, drogas, local do crime...) |
| `telemaco_setores_indicadores.csv` | setor censitário | indicadores do Censo 2022, contagem de equipamentos, km de vias, distância até a polícia, geometria |
| `telemaco_equipamentos_osm.csv` | ponto | escolas, saúde, comércio, bares, lazer, templos, polícia, transporte, postos, bancos |

Chaves: `cd_mun` (código IBGE) liga município ↔ AISP; `CD_SETOR` liga setor ↔ município.
Geometrias estão em texto WKT na coluna `geometria_wkt`:

```python
import geopandas as gpd, pandas as pd
df = pd.read_csv("dados/processados/parana_municipios_indicadores.csv", dtype={"cd_mun": str})
gdf = gpd.GeoDataFrame(df, geometry=gpd.GeoSeries.from_wkt(df.geometria_wkt), crs=4674)
```

## Definições

- **homicidios** inclui feminicídio em todos os anos (em 2025 a CAPE publicou separado; os dois foram somados).
- **mvi** (mortes violentas intencionais) = homicídios + latrocínio + lesão corporal seguida de morte.
- **Taxas** por 100 mil habitantes, com população do IBGE. 2022 = Censo; **2023 = interpolada** entre 2022 e 2024
  (o IBGE não publicou estimativa municipal para 2023) — ver `populacao_fonte`.
- **taxa_mvi_100mil_2021_2025** = média anual do período. Prefira esta para comparar municípios pequenos.
- Indicadores do Censo: % 15–29 anos, % homens 15–29, % 60+, razão de sexo, alfabetização 15+, % preta ou parda,
  % água por rede geral, % esgoto por rede, % esgoto precário, % lixo coletado.

## Cuidados

1. **Quebra de método na CAPE em 2025.** As tabelas 1 a 5 por AISP (crimes contra a pessoa, patrimônio, dignidade
   sexual, administração pública e demais crimes) mudaram de método — `quebra_metodo_2025 = True`. Não compare 2025
   com anos anteriores nessas tabelas. Furtos, roubos, veículos, ameaça, lesão corporal e drogas são comparáveis.
2. **Relatório de mortes de 2023** foi publicado com a fonte embaralhada. Os números são decodificados pelas somas
   das tabelas (`converter_cape._mortes_2023`); todas as somas conferem e o total bate com o divulgado (1.756 homicídios).
3. **Séries por AISP descartadas:** 9 séries anuais (AISPs 6, 8 e 21, até 2022) não fecham a soma e ficam de fora.
4. **OpenStreetMap em Telêmaco é incompleto** — use contagens como sinal de presença, não como inventário.
5. **Setores com domicílio coletivo** (`flag_domicilio_coletivo`) distorcem densidade; exclua-os nessas análises.
6. **Censo por setor de Telêmaco:** os originais já são o recorte do município feito a partir dos arquivos nacionais
   do IBGE (de 20 a 136 MB cada). Valores `X` são sigilo do IBGE e viram vazio.
7. Associação não é causalidade, e dado de setor não descreve indivíduos (falácia ecológica).

## Licença

Código sob a licença [MIT](LICENSE). Os dados pertencem às fontes listadas abaixo e seguem as condições de uso de cada uma; os dados do OpenStreetMap estão sob a licença ODbL.

## Fontes

| Fonte | Dados |
|---|---|
| [CAPE/SESP-PR](https://www.seguranca.pr.gov.br/CAPE/Estatisticas) | relatórios de mortes violentas, estatístico criminal e drogas |
| [IBGE](https://ftp.ibge.gov.br/) | Censo 2022 (agregados por setor e município), estimativas de população, PIB dos Municípios, malhas |
| [Ipardes](https://www.ipardes.pr.gov.br/Pagina/Indice-Ipardes-de-Desempenho-Municipal) | IPDM 2010–2022 |
| [OpenStreetMap](https://www.openstreetmap.org/) | equipamentos e vias (© colaboradores do OSM, ODbL) |
| `dados/originais/referencia/` | Mapa da Segurança Pública 2026 (MJSP), só para consulta |
