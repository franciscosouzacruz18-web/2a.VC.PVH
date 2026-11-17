---
name: publicar-google-docs
description: Publica no Google Drive como Google Docs novos (1) as respostas da IA — minutas, análises e relatórios dos pipelines — na pasta "SuperJurista - Respostas da IA", e (2) a pedido, a versão final assinada de um ato, na pasta de modelos correspondente (Sentenças, Saneadoras). Usada como etapa final dos pipelines; também pode ser chamada à mão.
argument-hint: <pasta-do-processo> <sufixo.md=Rótulo> [<sufixo.md=Rótulo> ...]  |  versao-final
allowed-tools: Bash Write mcp__Google_Drive__create_file mcp__Google_Drive__get_file_metadata
---

# Publicar no Google Docs

Há dois destinos, que não se misturam:

| Destino | O que vai | Quando | Pasta |
|---|---|---|---|
| **Respostas da IA** | Minutas, análises e relatórios gerados | Automaticamente ao fim dos pipelines; ou quando o usuário pedir para publicar uma resposta | "SuperJurista - Respostas da IA" — ID `1Uhytvx_PQK3-eL_DPYra9H3o8TyN9CcD` |
| **Versão final (modelo)** | O texto que o magistrado de fato assinou, já com os ajustes dele | SÓ a pedido expresso | Sentenças `1VA8if9dg7Hc0fKDdXCwwU5NVk3ByeXEu`; Saneadoras `1SgoEf17noJ3LOTTUAcdKiCfXMGYjaaMx`; outro ato: perguntar a pasta |

As pastas de modelos alimentam a redação de atos futuros (o gabinete escolhe modelos ali).
Por isso nada gerado pela IA vai para elas sem passar pelo magistrado.

Regras comuns:
- Sempre Doc NOVO. NUNCA sobrescrever, mover, renomear ou apagar Docs existentes.
- NUNCA criar pastas.
- O conteúdo NÃO passa pelo contexto: o script converte o Markdown e entrega uma referência
  de arquivo (`sha256:<hex>:<caminho>`) que o conector do Drive envia sozinho. Use
  `base64Content` com a referência — nunca cole o HTML em `textContent`.
- Drive indisponível (conector desligado, sem autenticação, erro de permissão na pasta) →
  NÃO repetir em laço: avisar o que não foi publicado e onde estão os arquivos locais. Nos
  pipelines, a publicação não os reprova.

## 1. Respostas da IA

Etapa de I/O determinístico: o orquestrador executa, sem subagente. Só depois do gate final
do pipeline com exit 0 — nunca publicar documento reprovado.

1. **Preparar (script):**
   ```bash
   python scripts/preparar_google_docs.py "$WORKSPACE" --doc "<sufixo.md=Rótulo>" [--doc ...]
   ```
   - exit 1 → arquivo ausente/vazio: reportar a linha `ERRO:` e não publicar nada.
   - exit 0 → cada linha `DOC<TAB>título<TAB>referência` é um Doc a criar; a linha
     `PASTA<TAB>id<TAB>nome` traz o ID da pasta.
2. **Criar um Doc por linha `DOC`** (chamadas independentes podem ir no mesmo turno):
   ```
   mcp__Google_Drive__create_file
     title: <título da linha DOC>
     parentId: 1Uhytvx_PQK3-eL_DPYra9H3o8TyN9CcD
     contentMimeType: text/html
     base64Content: <referência da linha DOC, copiada exatamente>
   ```
3. **Validar:** cada resposta tem `id` e `mimeType = application/vnd.google-apps.document`.
4. **Reportar** o link de cada Doc (`https://docs.google.com/document/d/<id>/edit`).

Título: `<CNJ> - <Rótulo> (AAAA-MM-DD)` — reexecuções geram Docs lado a lado.

## 2. Versão final (modelo)

Só quando o usuário pedir expressamente para salvar a versão final / assinada / "como modelo".

1. **Conteúdo:** o texto final que o usuário fornecer (colado, arquivo enviado ou o Doc em que
   ele ajustou). Se ele disser apenas "salva a final" e houver dúvida sobre qual texto é o
   assinado, perguntar. NUNCA usar a minuta da IA sem os ajustes do magistrado.
2. **Gravar localmente** em `data/gabinete/<CNJ>/<CNJ>-<ato>-final.md` (Write), sem alterar
   uma vírgula do texto recebido (só a marcação Markdown necessária para títulos em
   `***negrito e itálico***` e comandos em `**negrito**`, se o texto veio sem formatação).
3. **Pasta:** Sentenças `1VA8if9dg7Hc0fKDdXCwwU5NVk3ByeXEu`; Saneadoras
   `1SgoEf17noJ3LOTTUAcdKiCfXMGYjaaMx`; outro ato (decisão, despacho, embargos): perguntar a
   pasta antes de publicar.
4. **Título** no padrão do gabinete: `[número] - [Tipo de ato] - [tema] - [providência principal]`
   (ex.: `7074813-81.2023.8.22.0001 - Embargos de declaração - Locação comercial - Rejeitados`).
   Confirmar o título com o usuário se tema ou providência não estiverem claros.
5. **Preparar e criar:**
   ```bash
   python scripts/preparar_google_docs.py data/gabinete/<CNJ> --doc "<ato>-final.md=<título sem o número>" --data ""
   ```
   e `mcp__Google_Drive__create_file` com `title` = título do padrão (sem a data),
   `parentId` = pasta do passo 3, `contentMimeType: text/html`, `base64Content` = referência.
6. **Reportar** o link e lembrar que o Doc passa a servir de modelo para os próximos atos.
