# Origem deste repositório

SuperJurista "de fábrica": o resultado exato do comando `/instalar-superjurista` do plugin
[superjurista-dev](https://github.com/georgemarmelstein/superjurista-dev) de George Marmelstein,
commit `9887460` (23/07/2026, versão 1.3.0, licença MIT), aplicado a uma pasta vazia.
Sem os ajustes locais do repositório `superjurista`.

Correspondência com o scaffold (cópia sem alteração):

| Origem (`scaffold/`) | Destino |
| --- | --- |
| `commands/`, `agents/`, `skills/`, `mcp-servers/` | `.claude/` |
| `scripts/` | `scripts/` |
| `project-claude.md`, `project-readme.md`, `project-gitignore` | `CLAUDE.md`, `README.md`, `.gitignore` |

Únicas diferenças em relação ao que o instalador geraria:

1. **`.mcp.json` com caminhos relativos** (`.claude/mcp-servers/<nome>/server.py`). O
   instalador grava o caminho absoluto da máquina onde rodou, que quebra em qualquer outro
   lugar onde o repositório for clonado. O repositório `superjurista` usa o mesmo formato.
2. **`data/sentenca/.gitkeep` e `data/decisao/.gitkeep`**, porque o git não guarda pastas vazias.
3. **`LICENSE`** (MIT) do original e este `ORIGEM.md`.

## Camada do gabinete (acrescentada depois)

Sobre a base de fábrica foi acrescentado o perfil de trabalho do gabinete da 2ª Vara Cível de
Porto Velho (TJRO). A camada foi aditiva até 03/12/2026, quando o repositório foi enxugado (seção abaixo). Arquivos da camada:

| Arquivo | Conteúdo |
| --- | --- |
| `CLAUDE.md` (seção "Perfil de Trabalho Ativo") | Contexto de trabalho do gabinete e matriz de precedência sobre o perfil federal; ajustes nas Iron Laws 1 e 2, na estrutura e nas dependências |
| `.claude/skills/leitura-autos-pdf-pje/` | Skill de leitura + `scripts/mapear_autos.py` (mapa por ID, workspace, `processo.txt` com IDs, varredura de comandos em texto oculto e metadados) |
| `.claude/skills/triagem-processual-pje/`, `minuta-decisao-saneadora/`, `relatorio-padrao-sentenca-saneador/`, `fundamentacao-de-sentenca/`, `revisao-de-minuta-ruidos-e-vicios/` | Skills do gabinete, com texto original preservado e uma seção final de integração |
| `scripts/verificar_minuta_gabinete.py` | Gate determinístico da minuta (ruídos, IDs × mapa, prazos, matriz de pedidos; alertas de cerceamento e de sucumbência entre litisconsortes; o fecho deixou de ser conferido porque o PJe o insere) |
| `scripts/prazos.py` | Contagem de prazos em dias úteis com o calendário forense do TJRO (`docs/gabinete/calendario-forense-tjro.json`) |
| `scripts/leitura_paginas.py` | Registro, por conversa, do modo de leitura de cada página (amarrado à sessão; recriado em cada conversa); transcrições visuais entram no corpus do `verificar_citacoes.py` |
| `scripts/pedidos.py` | Matriz persistente de pedidos e questões por processo (`<CNJ>-pedidos.json`), conferida pelo gate |
| `docs/gabinete/` | Base de conhecimento (Lei 3.896/2016 compilada, calendário forense, precedentes conferidos) |
| `data/gabinete/.gitkeep` e `.gitignore` | Workspace dos processos do TJRO, fora do git; `.env` também passou a ser ignorado |


## Enxugamento para o gabinete (03/12/2026)

O repositório deixou de ser uma cópia fiel do scaffold. Saiu o que não se usa no gabinete:

| Retirado | Motivo |
| --- | --- |
| `.mcp.json` e `.claude/mcp-servers/` (BNP, CJF, TCU, TJSC, TNU); agentes `pesquisa/pesquisador-{bnp,cjf,julia,stj,tnu}` e `consolidador-pesquisa`; `/pipeline-pesquisa`; skill `jurisprudencia-eleitoral`; `scripts/merge_fontes.py` e `verificar_pesquisa.py` | Pesquisa de jurisprudência em bancos não é usada |
| Skills `capturar-sessao-pje` e `pje-download`; `/baixar-pje`, `/baixar-converter`, `/baixar-inteligente`; agentes `planejador-download` e `seletor-documentos` | Sem acesso ao PJe nem ao navegador: os autos chegam em PDF |
| `/analisar-lista` e `agents/lista-trf/` | Listas de julgamento do TRF5 |
| `agents/revisao/` (verificadores de cálculos, honorários, remessa e fontes; `analista-embargabilidade`; manual de cálculos do CJF e playbooks) | Feitos para a Fazenda Pública federal |
| `/pipeline-sentenca`, `/pipeline-sentenca-team`, `/pipeline-minutar-pdf`, `/pipeline-revisao-minuta`; `scripts/verificar_sentenca.py`, `merge_sentenca.py`, `verificar_revisao.py`, `ingerir_kanban.py` | Minuta federal automática; dependiam do que saiu acima |
| Skill e comando `fork-terminal` | Windows Terminal |
| `converter-pdf/references/` | Documentação do fluxo de download do PJe |

Ficaram, como apoio, os agentes Marmelstein, Hootly, embargos, triador, probática, tribunal
probatório, epistêmicos, `super-conversor-pdf` (com `pdf_para_txt.py`) e `redator-minuta-robustecida`,
e os comandos `/relatar-processo`, `/pipeline-embargos`, `/pipeline-probatica`, `/skill-probatica`,
`/tribunal-probatico` e `/planejamento-epistemico`.

Arquivos de fábrica alterados nesse enxugamento: `CLAUDE.md` (metade de fábrica reescrita), `README.md`,
`converter-pdf/SKILL.md` (enxugada), `/skill-probatica` (corrigido o nome do agente
`analista-confissao`, antes chamado `analista-confessional`, que não existia), `/pipeline-probatica`
(referência ao molde), `/planejamento-epistemico` (nota sobre fontes sem MCP) e as referências a
pipelines retirados nas skills `analise-probatoria`, `analisador-erro-medico`,
`fundamentacao-de-sentenca` e `revisao-de-minuta-ruidos-e-vicios`.

## Versão paralela para o AssessorIA (03/12/2026)

A pasta `assessoria/` adapta o perfil do gabinete ao AssessorIA (sistema de IA do TJRO), sem alterar a
versão para o Claude Code: Especialista (o `CLAUDE.md` reescrito), 9 habilidades `gabinete-*`,
Biblioteca (protocolo de jurisprudência, guia de estilo, ficha de precedente) e
`assessoria/recursos/verificacoes_gabinete.py`, que reúne num só arquivo, sem disco, a lógica de
`verificar_minuta_gabinete.py`, `pedidos.py` e `verificar_citacoes.py`, com teste de paridade em
`assessoria/testes/`. Detalhes em `assessoria/README.md`.
