# Runbook

O que fazer quando algo quebra ou precisa mudar. Este pacote é dependência de 18 projetos do portfólio, então quase toda ação aqui tem efeito lá.

## Publicar uma versão nova

1. Decida a versão pela tabela da [decisão 7](decisoes.md#7-contrato-de-esquema-com-versionamento-semântico-revisão-de-10122026): MAJOR se uma coluna sumiu, mudou de nome ou de tipo; MINOR se só entrou coisa nova; PATCH se o esquema é o mesmo.
2. Atualize `__version__` em `novatech/__init__.py`.
3. Se o esquema mudou de propósito: `python -m novatech.contrato` regrava `contrato/esquema.json`.
4. `pytest` local, commit, push, e espere o CI.
5. `git tag vX.Y.Z && git push origin vX.Y.Z`. A release roda os testes, confere a tag contra `__version__`, confere a versão contra o contrato e publica o wheel e os dados.

**A release falhou em "Versão compatível com o contrato de esquema".** A mensagem diz o que mudou e qual versão o esquema pede. Apague a tag (`git push --delete origin vX.Y.Z && git tag -d vX.Y.Z`), suba a versão certa e publique de novo. Não contorne a checagem: ela existe porque a tag é a única coisa que os 18 projetos leem.

## `test_esquema_igual_ao_contrato` falhou

| A mensagem diz | Significa | O que fazer |
| --- | --- | --- |
| `mudança que quebra consumidor: leads.x sumiu` | uma coluna saiu ou mudou de nome | se foi sem querer, desfaça; se foi de propósito, veja quem usa em `resultados/uso_das_colunas.csv`, regrave o contrato e publique MAJOR |
| `x: float64 -> object` | o tipo mudou, em geral por um valor nulo ou texto no meio de números | quase sempre é bug; ache a linha que introduziu o texto |
| `coluna nova fora do contrato` | entrou coluna nova | `python -m novatech.contrato` e versão MINOR |

## Antes de renomear ou tirar uma coluna

```bash
python experimentos/uso_das_colunas.py
```

Lê o código dos projetos clonados lado a lado em `~/` e lista quais citam cada coluna. `opportunities.closed_date` aparece em 10 projetos, `leads.lead_id` em 9: essas não se renomeiam sem versão MAJOR e sem abrir uma mudança em cada consumidor. Nomes comuns (`status`, `name`) ficam marcados como genéricos, porque a busca por texto não distingue o contexto.

## Um projeto consumidor quebrou depois de atualizar

1. Veja qual versão ele fixou em `requirements.txt` (`novatech @ git+...@vX.Y.Z`).
2. Volte para a anterior para destravar.
3. Compare os contratos das duas tags: `git diff vA vB -- contrato/esquema.json`.
4. Se o esquema não mudou e só os números mudaram (PATCH), o consumidor não quebrou: os resultados dele mudaram. Rode de novo e atualize o README dele com os números novos.

## A mesma seed deu arquivos diferentes

Há duas checagens:

- `test_same_seed_same_files` gera duas vezes na mesma máquina e compara;
- o passo **"Arquivos idênticos aos gerados no Windows"** do CI gera seed 42 com 2.000 leads no Linux, em Python 3.11, 3.12 e 3.13, e confere os 27 CSVs contra os hashes de [`contrato/sha256_seed42_2000leads.txt`](../contrato/sha256_seed42_2000leads.txt), gravados no Windows.

Se só a segunda falhar:

- confira se o `requirements.txt` fixa versão exata de pandas, numpy e Faker (o pyproject só tem piso, de propósito, para quem instala como pacote); Faker muda listas de nomes entre versões, e isso muda tudo que vem depois;
- os CSVs são gravados com `lineterminator="\n"`; um CSV com CRLF muda o hash;
- se a mudança foi de propósito (um ajuste no gerador), regrave os hashes e trate como versão PATCH, porque os números dos consumidores vão mudar.

## Gerar muito mais dados

Os tempos e a memória por tamanho estão em [`resultados/escala.csv`](../resultados/escala.csv): linear, cerca de 1,5 s e 3 MB por mil leads a partir de 32 mil; 64 mil leads em 95 s e 309 MB. Acima de 64 mil não há número medido. Tudo é gerado em memória; o caminho seria gerar em lotes por período, e o gerador não faz isso hoje.

Para medir de novo, **não** use `tracemalloc`: na primeira tentativa ele deixou o caso de 128 mil leads rodando por mais de 1 hora. `experimentos/limites.py` lê o pico de memória do sistema operacional.

## Athena ou Spark leem as datas errado

O Parquet já sai com data como `DATE` e timestamp em milissegundos (`for_parquet` em `novatech/generate.py`). Se um leitor reclamar, confira se ele está lendo o Parquet gerado por esta versão, e não um CSV convertido por outra ferramenta.
