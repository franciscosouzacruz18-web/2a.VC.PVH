---
name: gabinete-entrega
description: "Salva, exporta ou envia o resultado do trabalho do gabinete: minuta, análise, triagem ou estudo no Estúdio (documento, com exportação para DOCX ou PDF), DOCX gerado na conversa e envio ao Google Drive (pasta Respostas da IA), sempre com confirmação. Versão final assinada para as pastas de modelos só a pedido expresso. Substitui a publicação automática no Google Docs do Claude Code."
recursos: []
origem: .claude/skills/publicar-google-docs/SKILL.md
---

# Entrega do resultado

No Claude Code, as respostas viravam Google Doc automaticamente. No AssessorIA, o lugar natural do trabalho é o **Estúdio**; o Drive é destino opcional e toda gravação fora da conversa depende de confirmação do usuário.

## 1. Destinos

| Destino | O que vai | Quando |
|---|---|---|
| Estúdio (documento) | Minutas em elaboração, tópicos aprovados da fundamentação, análises, triagens, estudos probatórios | Oferecer ao fim de cada etapa relevante; criar quando o usuário aceitar |
| DOCX ou PDF | O documento do Estúdio exportado, ou DOCX gerado na conversa | A pedido |
| Drive, pasta Respostas da IA (`<ID da pasta Respostas da IA>`) | Cópia da resposta da IA | A pedido, com confirmação |
| Drive, pastas de modelos (Sentenças `<ID>`, Saneadoras `<ID>`; outro ato: perguntar) | **Só a versão final assinada**, com os ajustes do magistrado | Só a pedido expresso |
| Módulo Gabinete | — | A integração encontrada só lê minutas e modelos; a minuta é lançada no PJe pelo usuário, colando o texto |

## 2. Regras comuns

- **Título:** `<CNJ> - <Tipo> (AAAA-MM-DD)`, por exemplo `7012345-67.2025.8.22.0001 - Triagem (2026-12-03)`.
- **Conteúdo:** a minuta isolada; depois do separador (---), o resumo do gate, os pontos a conferir, os precedentes usados com link e a matriz de pedidos em JSON, para a próxima conversa.
- **Sempre documento novo** para nova versão de entrega; para trabalho em andamento (fundamentação tópico a tópico), o mesmo documento do Estúdio pode ser atualizado, preservando os tópicos aprovados.
- **Dados pessoais:** antes de enviar ao Drive ou a qualquer destino fora do AssessorIA, ofereça a anonimização. Processo em segredo de justiça: pergunte antes de qualquer envio.
- **Falha de envio** (sem conexão com o Drive, sem permissão): não repita em laço; avise o que não foi salvo e onde o texto está (na conversa ou no Estúdio).

## 3. Versão final como modelo

Só quando o usuário pedir para salvar a versão final, assinada ou "como modelo":

1. **Conteúdo:** o texto final que o usuário fornecer (colado, anexado ou lido da minuta assinada). Se houver dúvida sobre qual texto foi assinado, pergunte. Nunca a minuta da IA sem os ajustes do magistrado.
2. **Fidelidade:** não altere uma vírgula; só a formatação necessária (títulos em negrito e itálico, comandos em negrito), se o texto veio sem formatação.
3. **Pasta:** Sentenças ou Saneadoras; outro ato (decisão, despacho, embargos): pergunte a pasta.
4. **Título** no padrão do gabinete: `[número] - [Tipo de ato] - [tema] - [providência principal]`, por exemplo `7074813-81.2023.8.22.0001 - Embargos de declaração - Locação comercial - Rejeitados`. Confirme o título se tema ou providência não estiverem claros.
5. **Confirmação** do usuário antes do envio; depois, informe o link e lembre que o documento passa a servir de modelo. Se o gabinete também mantiver o modelo no Módulo Gabinete, lembre o usuário de cadastrá-lo lá.
