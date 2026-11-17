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
