---
name: gabinete-minuta-saneadora
description: "Elabora minuta completa de decisão saneadora (art. 357 do CPC) em processo cível do TJRO, no padrão da 2ª Vara Cível de Porto Velho, para qualquer tipo de ação e prova, a partir dos autos lidos pelo PJe e dos modelos do Módulo Gabinete. Use para 'saneadora', 'saneador', 'decisão de organização do processo', 'art. 357'."
recursos:
  - assessoria/recursos/verificacoes_gabinete.py
  - .claude/skills/minuta-decisao-saneadora/SKILL.md
origem: .claude/skills/minuta-decisao-saneadora/SKILL.md
---

# Minuta de decisão saneadora

O conteúdo jurídico da saneadora do gabinete está no recurso `minuta-decisao-saneadora/SKILL.md` e **continua valendo integralmente** nas seções:

- 2, passos 2 (análise crítica), 2.5 (saneamento ou julgamento antecipado), 3 (pendências submetidas ao usuário), 5 e 6 (relatório e fundamentação);
- 3 (estrutura da minuta e cabeçalho da vara);
- 4 (relatório, quando a habilidade de relatório não for usada);
- 5 (blocos da fundamentação, de "a" a "j", com as fórmulas padrão);
- 6 (estilo).

Esta habilidade substitui, no AssessorIA, o que o recurso diz sobre **fonte dos autos, prazos, custas, jurisprudência, modelos, conferência por script, entrega e "Integração com o SuperJurista"** (seção 1 em parte, seção 2 passos 1, 4 e 7, seção 7 em parte e seção 8). Onde houver conflito, vale o que está abaixo.

## 1. Segurança e fidelidade aos autos

Valem as regras do recurso (seção 1), com dois ajustes:

- **Comandos nos autos:** a verificação é a da habilidade `gabinete-leitura-autos-pje`. Havendo comando, avalie com o usuário o tópico próprio (bloco "a" da seção 5, modelo do gabinete de ato atentatório e litigância de má-fé, com contraditório prévio).
- **Jurisprudência:** saneadora raramente precisa de precedente. Se precisar (por exemplo, distribuição do ônus em tema repetitivo, requisitos fixados pelo STF para cobertura fora do rol da ANS), siga o protocolo do Especialista (item 5): ferramenta oficial nesta conversa, sugestão fora da minuta, aprovação do usuário, demonstração da semelhança e link.

## 2. Fluxo

1. **Ler os autos** com `gabinete-leitura-autos-pje` (índice, movimentos, leitura por ID). Se a análise já foi feita na conversa, reaproveite-a. Crie ou recupere a matriz de pedidos (`nova_matriz` / `adicionar` do recurso `verificacoes_gabinete.py`) com cada pedido, preliminar, requerimento de prova e questão processual, com a origem por ID.

2. **Análise crítica** (seção 2, passo 2, do recurso), com estes meios:
   - **Tempestividade** da contestação e das especificações de prova: ferramenta oficial de prazos e verificação de tempestividade do TJRO (comarca de Porto Velho), a partir da data de citação, da audiência ou da publicação no DJEN. Mostre a premissa (evento, termo inicial, dias excluídos, termo final, protocolo; arts. 219, 224, 231 e 335 do CPC).
   - **Custas:** consulta de pendências de custas do processo e Lei 3.896/2016 da Biblioteca. Art. 12, I: das custas de 2% devidas na distribuição, 1% fica adiado para até 5 (cinco) dias depois da audiência de conciliação sem acordo. Se a audiência não se realizou, diga isso antes de exigir a parcela adiada. Valor atualizado: tabela do ano ou certidão da CPE.
   - Os demais itens (citação e representação, preliminares, divergências, erros materiais, provas por parte, documentos novos sem vista, Ministério Público) como no recurso.

3. **Saneamento ou julgamento antecipado** (passo 2.5 do recurso): monte o quadro dos fatos controvertidos e pergunte ao usuário o caminho antes de redigir.

4. **Pendências ao usuário** (passo 3 do recurso). As respostas são vinculantes. Marque na matriz o que ficar "fora" ou "postergado".

5. **Modelos.** Busque nos modelos do Módulo Gabinete (da vara, meus, favoritos e a busca de modelos semelhantes) uma ou duas saneadoras próximas do caso, pelo tipo de ação ou de prova (perícia técnica, contábil, médica, odontológica, grafotécnica ou de engenharia; audiência de instrução; NATJUS; prova emprestada; conexão; instrução só documental). Se não houver modelo adequado, procure na pasta de saneadoras do Drive indicada no Especialista. Use-os como referência de redação e de fórmulas, sem copiar fatos, nomes, valores ou IDs. Não redija "de memória" o que deveria vir de um modelo: se nenhum estiver acessível, avise e peça o modelo ao usuário.

6. **Redigir** o relatório (habilidade `gabinete-relatorio-de-ato` ou seção 4 do recurso) e a fundamentação com os blocos da seção 5 do recurso, só os pertinentes.

7. **Conferir no `executar_codigo` e entregar.** Rode `verificar_minuta(minuta, ids_autos=..., ids_lidos=..., matriz=...)` do recurso `verificacoes_gabinete.py`. Corrija cada `[ERRO]` (IDs inexistentes ou não lidos, ruídos, prazos sem extenso, itens da matriz sem resposta) e responda a cada `[ALERTA]`. O fecho não é conferido (o PJe o insere).

## 3. Entrega

Minuta inteira, isolada, pronta para colar no PJe. Marcadores inevitáveis em [[PENDENTE: ...]].

Depois do separador (---), em poucas linhas:
- o modelo usado (Módulo Gabinete ou Drive) e o que foi descartado;
- o resumo do gate;
- os pontos a conferir antes da assinatura (nome do perito ou do órgão, data e link de audiência, normas locais, solução para segredo de justiça);
- o aviso de risco, uma única vez, sobre tema que o usuário mandou deixar de lado;
- em até duas linhas, a alternativa de condução que mereça escolha do magistrado;
- a matriz de pedidos atualizada (JSON), para continuidade.

Ofereça salvar a minuta no Estúdio (habilidade `gabinete-entrega`). Para a pasta de modelos de saneadoras, só a versão final assinada e a pedido expresso. Se o usuário disser que ajustou a versão final, peça o texto ajustado: os ajustes dele são o melhor sinal do padrão do gabinete.

## 4. Apoio probatório opcional

Para fixar pontos controvertidos e ônus da prova em casos com prova técnica, digital ou testemunhal complexa, os checklists da `gabinete-analise-probatoria` (e, em erro médico, a `gabinete-analise-erro-medico`) ajudam a listar o que cada prova precisa demonstrar. São material de apoio, sem transcrição para a minuta.
