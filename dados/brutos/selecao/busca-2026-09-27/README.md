# Busca oficial de 27/09/2026

Registro do procedimento de seleção da seção 2 do `protocolo/protocolo.md`,
executado com os scripts de `scripts/selecao/`:

```
python busca.py 2026-09-27 <pasta>
python filtros.py 2026-09-27 <pasta>
python tamanho.py <repositórios da inspeção manual>
```

- **Consulta:**
  `language:Python stars:300..5000 pushed:>2026-06-27 archived:false fork:false`,
  dividida em 21 faixas de estrelas (`busca.log`).
- **Janela dos critérios 4 e 6:** commits desde 27/09/2025 (`filtros.log`).
- **Resultado por repositório:** `resultado.csv`, com o primeiro critério em que
  cada um falhou.
- **Tamanhos estimados na inspeção manual:** `tamanhos-estimados.txt`. A
  estimativa ignora linhas vazias, comentários e docstrings e ficou a 5 linhas
  do `cloc` no fsspec (13.805 contra 13.810). A medida oficial dos escolhidos é o
  `cloc` na revisão de leitura.

## Descartes nas etapas automáticas

A busca devolveu 10.367 repositórios distintos. Cada um conta uma vez, no
primeiro critério em que falhou.

| Motivo                                                   | Repositórios |
| -------------------------------------------------------- | -----------: |
| Procedimento: não é projeto empacotado                   |        3.783 |
| 1: licença ausente ou não aprovada pela OSI              |        2.358 |
| Procedimento: fora do pré-filtro de tamanho              |        2.180 |
| 2: menos de dez regras ou famílias selecionadas          |          720 |
| 2: sem configuração versionada do Ruff                   |          709 |
| Procedimento: Python é menos de 60% do código            |          253 |
| 2: `ruff check` e `ruff format` ausentes na CI           |           96 |
| 6: arquivo de instrução para agentes                     |           95 |
| 2: `ruff format` ausente na CI                           |           59 |
| 6: mais de 5% dos commits com coautoria ou autoria de IA |           28 |
| 4: menos de 30 commits humanos ou de 3 autores humanos   |           20 |
| 2: `ruff check` ausente na CI                            |            6 |
| **Seguem para a inspeção manual**                        |       **60** |

## Inspeção manual dos critérios 5, 8 e 9

### Escolhidos

| Repositório              | Perfil     | Motivo da escolha                                                                                                                                    |
| ------------------------ | ---------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| `fsspec/filesystem_spec` | biblioteca | escolhido pelo grupo em 24/09/2026, no levantamento exploratório: classe-base comum a todas as implementações e muitos autores                       |
| `saga-soft/novelWriter`  | aplicação  | escolhido pelo grupo em 24/09/2026, no levantamento exploratório: exige anotação de tipo, docstring e cabeçalho de copyright, que o fsspec não exige |

A escolha entre os elegíveis é intencional, com o motivo registrado (protocolo,
seção 2, passo 3). Os elegíveis abaixo passaram nas etapas automáticas e na
inspeção manual, mas não foram verificados localmente.

### Elegíveis não escolhidos

| Repositório                                | Perfil     | Linhas (estimativa) | Observação                                                 |
| ------------------------------------------ | ---------- | ------------------: | ---------------------------------------------------------- |
| `urwid/urwid`                              | biblioteca |              20.714 | projeto de 2010, com mais chance de estar no treino        |
| `graphql-python/graphql-core`              | biblioteca |              22.634 | porta do GraphQL.js, 5 autores no último ano               |
| `tefra/xsdata`                             | biblioteca |              12.817 |                                                            |
| `jowilf/starlette-admin`                   | biblioteca |              16.950 |                                                            |
| `litestar-org/advanced-alchemy`            | biblioteca |              23.795 |                                                            |
| `wemake-services/django-modern-rest`       | biblioteca |              21.278 | a CI de testes sobe Postgres e Redis (visto em 24/09/2026) |
| `wemake-services/wemake-python-styleguide` | biblioteca |              10.492 |                                                            |
| `has2k1/plotnine`                          | biblioteca |              27.433 |                                                            |
| `FuzzyGrim/Yamtrack`                       | aplicação  |              16.111 | segue convenções do Django, muito presentes no treino      |
| `calibrain/shelfmark`                      | aplicação  |              45.361 | em manutenção mínima, segundo o README                     |

### Descartados na inspeção manual

| Repositório                              | Critério | Motivo                                                 |
| ---------------------------------------- | -------- | ------------------------------------------------------ |
| `tox-dev/filelock`                       | 5        | ~6.367 linhas                                          |
| `maldoinc/wireup`                        | 5        | ~3.018 linhas                                          |
| `dj-stripe/dj-stripe`                    | 5        | ~8.291 linhas                                          |
| `Diaoul/subliminal`                      | 5        | ~7.744 linhas                                          |
| `scrapinghub/spidermon`                  | 5        | ~4.971 linhas                                          |
| `djlint/djLint`                          | 5        | ~9.923 linhas                                          |
| `airspeed-velocity/asv`                  | 5        | ~8.433 linhas                                          |
| `wntrblm/nox`                            | 5        | ~4.965 linhas                                          |
| `datnguye/dbterd`                        | 5        | ~3.278 linhas                                          |
| `Flexget/Flexget`                        | 5        | ~60.311 linhas                                         |
| `zhenxun-org/zhenxun_bot`                | 5        | ~75.070 linhas                                         |
| `ihmily/StreamCap`                       | 3        | nenhum arquivo de teste                                |
| `Cyberdrop-DL/cyberdrop-dl`              | 8        | tarefas dependeriam de sites de hospedagem específicos |
| `TwitchIO/TwitchIO`                      | 8        | cliente de uma API específica (Twitch)                 |
| `MarshalX/atproto`                       | 8        | SDK de um protocolo específico (AT Protocol)           |
| `aws/aws-sdk-pandas`                     | 8        | depende de serviços da AWS                             |
| `xai-org/xai-sdk-python`                 | 8        | SDK de uma API de IA                                   |
| `typeddjango/django-stubs`               | 8        | arquivos de tipos (`.pyi`), não código executável      |
| `aligfellow/xyzrender`                   | 8        | química                                                |
| `MLCIL/scikit-fingerprints`              | 8        | quimioinformática                                      |
| `amazon-braket/amazon-braket-sdk-python` | 8        | computação quântica                                    |
| `tqec/tqec`                              | 8        | correção de erros quânticos                            |
| `tenpy/tenpy`                            | 8        | física quântica                                        |
| `scikit-hep/pyhf`                        | 8        | física de partículas                                   |
| `fatiando/harmonica`                     | 8        | geofísica                                              |
| `GenericMappingTools/pygmt`              | 8        | mapas geográficos                                      |
| `pyproj4/pyproj`                         | 8        | projeções cartográficas                                |
| `shapely/shapely`                        | 8        | geometria computacional                                |
| `c2g-dev/city2graph`                     | 8        | redes geoespaciais para aprendizado de máquina         |
| `scverse/anndata`                        | 8        | bioinformática                                         |
| `scverse/scanpy`                         | 8        | bioinformática                                         |
| `scverse/gget`                           | 8        | bioinformática                                         |
| `nf-core/tools`                          | 8        | pipelines de bioinformática                            |
| `mesa/mesa`                              | 8        | simulação baseada em agentes                           |
| `mhostetter/galois`                      | 8        | álgebra de corpos finitos                              |
| `optimagic-dev/optimagic`                | 8        | otimização numérica                                    |
| `UCSBarchlab/PyRTL`                      | 8        | projeto de hardware                                    |
| `junzis/pyModeS`                         | 8        | sinais de aviação                                      |
| `libtcod/python-tcod`                    | 8        | jogos roguelike sobre biblioteca nativa                |
| `onekey-sec/unblob`                      | 8        | extração de firmware                                   |
| `bitcart/bitcart`                        | 8        | pagamentos em criptomoedas                             |
| `frenck/spook`                           | 8        | Home Assistant                                         |
| `rabits/ha-ef-ble`                       | 8        | Home Assistant                                         |
| `theroyallab/tabbyAPI`                   | 8        | servidor de inferência de modelos de linguagem         |
| `docling-project/docling-graph`          | 8        | extração de conhecimento com IA                        |
| `KRLabsOrg/LettuceDetect`                | 8        | verificação de saídas de IA                            |
| `torch-uncertainty/torch-uncertainty`    | 8        | aprendizado profundo                                   |
| `thousandbrainsproject/tbp.monty`        | 8        | neurociência computacional                             |
