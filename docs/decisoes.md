# Decisões

Cada decisão traz o que foi descartado e o que a escolha custa. Os números vêm de [`resultados/`](../resultados) e dos testes.

## 1. De onde vêm os dados

| Alternativa | Por que não |
| --- | --- |
| Dataset público (Kaggle, UCI) | quase sempre uma tabela só, sem histórico nem chaves entre tabelas; não serve para CRM, migração, funil e churn ao mesmo tempo |
| Sintetizador treinado (SDV, CTGAN) | precisa de uma base real para aprender, e eu não tenho uma que possa publicar; o padrão que ele aprende fica opaco |
| **Regras com variáveis escondidas** (escolhida) | o interesse do lead e a saúde do cliente são sorteados e **não** vão para as tabelas; só os sinais deles aparecem (cliques, demonstração, tickets, notas) |

**Custo:** os padrões foram programados. Um modelo treinado aqui redescobre a regra, o que prova o método e não diz nada sobre o mercado. Em troca, existe **verdade conhecida**: os projetos de ML (14 e 15) sabem qual efeito deveriam achar, e o de qualidade (03) mede precisão e recall contra um gabarito.

## 2. Um gerador aleatório por tabela

| Alternativa | Por que não |
| --- | --- |
| Uma seed global, `np.random.seed(42)` | mexer em leads muda a sequência de sorteios de todas as tabelas seguintes; um ajuste pequeno vira diff gigante nos 18 projetos |
| **`default_rng([seed, n])` por tabela** (escolhida) | cada tabela tem o próprio fluxo; mexer numa não embaralha as outras |

**Custo:** os números dos fluxos são fixados à mão em cada módulo, e trocar um deles muda aquela tabela inteira.

## 3. Datas fixas, nunca "hoje"

O período vai de 2023-01-01 a 2026-11-30 por padrão. Com `date.today()`, a mesma seed geraria dados diferentes a cada dia, e o teste de reprodutibilidade (arquivos idênticos byte a byte) não existiria. **Custo:** os dados envelhecem; quem quiser "o mês atual" passa `--end`.

## 4. Cópia suja separada, com gabarito

| Alternativa | Por que não |
| --- | --- |
| Sujar as tabelas principais | todo projeto teria que limpar antes de analisar, e ninguém saberia o que era erro de propósito |
| **`clean/` + `raw/` + `quality_issues.csv`** (escolhida) | quem analisa usa `clean/`; quem pratica qualidade usa `raw/` e mede o que achou contra o gabarito |

**Custo:** o dobro de disco nos 3 cadastros sujos. As taxas de sujeira (de 2% a 15% por tipo) foram escolhidas, não medidas de um CRM real.

## 5. Como os outros projetos recebem os dados

| Alternativa | Por que não |
| --- | --- |
| Copiar os CSVs para dentro de cada repositório | 18 cópias de 7,5 MB que divergem na primeira correção |
| Publicar no PyPI | o nome `novatech` é genérico, e o pacote só faz sentido dentro do portfólio |
| **`pip install` de uma tag do GitHub, com versão fixa** (escolhida) | cada projeto escolhe quando atualizar; o mesmo comando gera os mesmos arquivos |

**Custo:** a instalação precisa de git e de rede; e um esquema que muda sem aviso quebra quem atualiza. Isso levou à decisão 7.

## 6. Formatos de saída

CSV para qualquer ferramenta; Parquet para o data lake do projeto 06, com data como `DATE` e timestamp em **milissegundos**, porque Athena e Spark antigos leem errado o nanossegundo do pandas; SQLite com 13 chaves primárias e 16 estrangeiras, para o próprio banco recusar linha órfã. **Custo:** três caminhos de gravação para manter e testar.

## 7. Contrato de esquema com versionamento semântico (revisão de 10/12/2026)

[`contrato/esquema.json`](../contrato/esquema.json) guarda as 100 colunas das 13 tabelas e os tipos. Um teste compara a saída com ele, e a release se recusa a publicar uma versão que suba menos do que a mudança exige:

| Mudança | Versão | Por quê |
| --- | --- | --- |
| coluna ou tabela removida, renomeada, tipo trocado | MAJOR | quebra quem lê |
| coluna ou tabela nova | MINOR | ninguém lê o que não existia |
| mesmo esquema, valores diferentes | PATCH | não quebra código, **mas muda os números** dos projetos que atualizarem |

| Alternativa | Por que não |
| --- | --- |
| Só a disciplina de quem publica | eu mesmo esqueceria; a release é automática na tag |
| Great Expectations ou Pandera no gerador | resolvem validação de valores, que os 58 testes já fazem; o problema aqui é a forma, e um JSON de 100 linhas resolve sem dependência |

**Custo:** colunas de data ficam registradas como `datetime`, sem a resolução. O pandas devolve 14 colunas em µs, 1 em ns e 1 em s, e isso muda entre versões. O consumidor não vê a resolução (o CSV grava texto, o Parquet sai em ms), então travar nela quebraria o teste a cada atualização do pandas sem proteger ninguém.

## 8. Relatório em HTML puro

| Alternativa | Por que não |
| --- | --- |
| Plotly, Streamlit, notebook | dependência nova e, no Streamlit, um servidor; o relatório precisa abrir com dois cliques, sem internet |
| **SVG gerado em Python, num arquivo só** (escolhida) | 0 dependência nova; o teste confere cada número contra as tabelas |

**Custo:** o código dos gráficos é meu e tem que ser mantido; interação se limita a dica ao passar o mouse.

## Desvios

Achados da revisão de 10/12/2026, depois da entrega:

1. **Entradas pequenas quebravam o gerador.** Com 1 lead, 10 leads ou um período de 2 ou 31 dias, 5 de 6 casos paravam com `KeyError` ou `TypeError` em `customers.py`: o código supunha que sempre haveria oportunidade e cancelamento. Corrigido na causa (colunas explícitas, nada a remover quando ninguém cancelou) e o relatório passou a dizer por que não foi montado. A seed 42 saiu idêntica byte a byte, então nenhum consumidor muda.
2. **A seed 42 é do lado baixo.** Em 30 outras seeds, ela fica abaixo do p5 em clientes (562 contra 588 a 687) e em ganho de novo negócio (35,8% contra 38,1% a 44,0%). Não troquei a seed: os 18 projetos publicaram números com ela, e trocar mudaria todos sem ganho de método. A faixa foi para o README.
3. **Resolução das datas misturada.** O pandas devolve 14 colunas em µs, 1 em ns e 1 em s. Não chega ao consumidor, então o contrato registra só `datetime` (decisão 7).
4. **A primeira medição de escala estava errada.** Com `tracemalloc`, o caso de 128 mil leads passou de 1 hora; sem ele, 64 mil levam 95 s. O custo era do rastreio de memória. Troquei pelo pico lido do sistema operacional e tirei o 128 mil da medição.
