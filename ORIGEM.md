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
Porto Velho (TJRO). A camada é aditiva: nenhum agente, comando, script ou skill de fábrica foi
alterado, para que uma atualização do scaffold continue simples. Arquivos da camada:

| Arquivo | Conteúdo |
| --- | --- |
| `CLAUDE.md` (seção "Perfil de Trabalho Ativo") | Contexto de trabalho do gabinete e matriz de precedência sobre o perfil federal; ajustes nas Iron Laws 1 e 2, na estrutura e nas dependências |
| `.claude/skills/leitura-autos-pdf-pje/` | Skill de leitura + `scripts/mapear_autos.py` (mapa por ID, workspace, `processo.txt` com IDs, varredura de comandos em texto oculto e metadados) |
| `.claude/skills/triagem-processual-pje/`, `minuta-decisao-saneadora/`, `relatorio-padrao-sentenca-saneador/`, `fundamentacao-de-sentenca/`, `revisao-de-minuta-ruidos-e-vicios/` | Skills do gabinete, com texto original preservado e uma seção final de integração |
| `scripts/verificar_minuta_gabinete.py` | Gate determinístico da minuta (ruídos, IDs × mapa, prazos, matriz de pedidos; alertas de cerceamento e de sucumbência entre litisconsortes; o fecho deixou de ser conferido porque o PJe o insere) |
| `scripts/prazos.py` | Contagem de prazos em dias úteis com o calendário forense do TJRO |
| `scripts/calendario_tjro.py` | Lê a página oficial de feriados do TJRO enviada pelo usuário (HTML salvo ou texto copiado), filtra os feriados municipais da comarca e registra o resultado só para a conversa; anos não publicados ficam presumidos a partir do último calendário |
| `scripts/leitura_paginas.py` | Registro, por conversa, do modo de leitura de cada página (amarrado à sessão; recriado em cada conversa); transcrições visuais entram no corpus do `verificar_citacoes.py` |
| `scripts/pedidos.py` | Matriz persistente de pedidos e questões por processo (`<CNJ>-pedidos.json`), conferida pelo gate |
| `docs/gabinete/` | Base de conhecimento (Lei 3.896/2016 compilada, precedentes conferidos) |
| `data/gabinete/.gitkeep` e `.gitignore` | Workspace dos processos do TJRO, fora do git; `.env` também passou a ser ignorado |

