---
name: publicar-google-docs
description: Publica saídas dos pipelines (minuta, sentença, análise) como Google Docs novos na pasta "SuperJurista - Respostas da IA" do Google Drive. Usada como etapa final dos pipelines; também pode ser chamada à mão com o caminho da pasta do processo e os arquivos a publicar.
argument-hint: <pasta-do-processo> <sufixo.md=Rótulo> [<sufixo.md=Rótulo> ...]
allowed-tools: Bash mcp__Google_Drive__search_files mcp__Google_Drive__create_file
---

# Publicar no Google Docs

Etapa de I/O DETERMINÍSTICO: quem executa é o próprio orquestrador, sem subagente.
O conteúdo NÃO passa pelo contexto: o script converte o Markdown e entrega uma
referência de arquivo (`sha256:<hex>:<caminho>`) que o conector do Drive envia sozinho.
Os `.md` locais continuam sendo a fonte canônica (gates); o Doc é a cópia de trabalho
do magistrado.

## Entrada

- `$WORKSPACE`: pasta do processo (`data/<tipo>/<numero>`)
- Lista de documentos no formato `sufixo.md=Rótulo` (sufixo SEM o hífen inicial), ex.:
  `sentenca.md=Sentença`, `embargos-minuta.md=Embargos - Minuta`

## Passos

1. **Preparar (script):**
   ```bash
   python scripts/preparar_google_docs.py "$WORKSPACE" --doc "<sufixo.md=Rótulo>" [--doc ...]
   ```
   - exit 1 → algum arquivo ausente/vazio: reportar a linha `ERRO:` e NÃO publicar nada.
   - exit 0 → cada linha `DOC<TAB>título<TAB>referência` é um Doc a criar; a linha
     `PASTA<TAB>nome` dá o nome da pasta.

2. **Localizar a pasta** (uma única busca por execução):
   ```
   mcp__Google_Drive__search_files
     query: title = 'SuperJurista - Respostas da IA' and mimeType = 'application/vnd.google-apps.folder' and trashed = false and owner = 'me'
     excludeContentSnippets: true
   ```
   - 1 resultado → `$PASTA_ID` = seu id.
   - 0 resultados → criar UMA vez e usar o id retornado:
     ```
     mcp__Google_Drive__create_file
       title: SuperJurista - Respostas da IA
       contentMimeType: application/vnd.google-apps.folder
     ```
   - 2+ resultados → usar o mais antigo (`createdTime`) e avisar o usuário da duplicidade.

3. **Criar um Doc NOVO por linha `DOC`** (chamadas independentes podem ir no mesmo turno):
   ```
   mcp__Google_Drive__create_file
     title: <título da linha DOC>
     parentId: $PASTA_ID
     contentMimeType: text/html
     base64Content: <referência da linha DOC, copiada exatamente>
   ```
   Use `base64Content` com a referência — NUNCA cole o HTML em `textContent`.

4. **Validar:** cada resposta tem `id` e `mimeType = application/vnd.google-apps.document`.

5. **Reportar** no resumo final do pipeline o link de cada Doc
   (`https://docs.google.com/document/d/<id>/edit`) e o da pasta.

## Regras

- Sempre Doc NOVO; o título leva a data (`AAAA-MM-DD`), então reexecuções geram Docs
  lado a lado. NUNCA sobrescrever, mover, renomear ou apagar Docs existentes.
- NUNCA criar pasta por processo nem subpastas.
- Conector do Drive indisponível (desligado, sem autenticação, erro) → NÃO repetir em
  laço: avisar que a publicação não ocorreu, que os `.md` locais estão prontos, e
  encerrar o pipeline normalmente (a publicação não reprova o pipeline).
- Etapa só roda depois do gate final do pipeline com exit 0 — nunca publicar documento
  reprovado.
