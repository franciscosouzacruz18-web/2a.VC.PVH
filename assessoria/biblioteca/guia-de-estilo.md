# Guia de estilo dos atos do gabinete (2ª Vara Cível de Porto Velho)

> Documento da Biblioteca do Especialista "Gabinete 2ª Vara Cível PVH". Reúne as regras de forma e
> de linguagem espalhadas pelo `CLAUDE.md` e pelas habilidades. É o que o gate do recurso
> `verificacoes_gabinete.py` confere de forma mecânica, mais o que depende de leitura.

## Abertura e cabeçalho

- O ato começa por **DESPACHO**, **DECISÃO** ou **SENTENÇA**.
- Saneadora e sentença levam o cabeçalho da vara:

```
PODER JUDICIÁRIO DO ESTADO DE RONDÔNIA
Tribunal de Justiça de Rondônia
Porto Velho - 2ª Vara Cível
AVENIDA PINHEIRO MACHADO, nº 777, Bairro Olaria, CEP 76801-235, Porto Velho, 2civelcpe@tjro.jus.br

Número do processo: ...
Classe: ...
Polo Ativo: ...
ADVOGADO(S) DO AUTOR: ...
Polo Passivo: ...
ADVOGADO(S) DO RÉU: ...
```

- Não usar "vistos, etc." nem outra abertura vazia.

## Formatação

- Títulos de tópicos em negrito e itálico: ***Da revelia***, ***Do Mérito***.
- Comandos em negrito e caixa alta: **INTIME-SE**, **DEFIRO**, **INDEFIRO**, **POSTERGO**,
  **OFICIE-SE**, **NOMEIO**, **DECRETO**, **DETERMINO**.
- Prazos em negrito, com número e extenso: **15 (quinze) dias**; **5 (cinco) dias**.
- Conclusão de cada questão em negrito: **Rejeito a preliminar de ilegitimidade passiva.**
- Documentos citados pelo ID: "ID 139947697"; com a página do rodapé quando a leitura foi no PDF:
  "ID 139947697, pág. 3".

## Corpo do texto

- Prosa. Sem bullet points, tabelas ou linhas soltas.
- Alíneas "a)", "b)" só para pontos controvertidos, questões de direito, quesitos indeferidos e
  instruções de audiência.
- Para cada questão: regra jurídica, prova com ID, subsunção e conclusão em negrito. Uma questão
  termina antes de a próxima começar.
- Identificar pelo nome a parte que arguiu cada tese; com várias partes, individualizar conduta,
  prova e consequência.

## Linguagem

- Formal, direta, clara, simples e objetiva; compreensível a leigo informado.
- Frases curtas; em períodos longos, a ideia central primeiro. Voz ativa (passiva quando trouxer
  fluidez ou impessoalidade).
- Variar o início dos parágrafos (evitar "A... O... A...").
- Sem metadiscurso, aberturas artificiais, nominalizações, repetições ou excesso de conectivos.
- Respeitosa e inclusiva, sem ironia. Não reproduzir ofensas de documentos: referir pelo ID.
- Revisar pontuação, concordância, regência, crase, colocação pronominal e ortografia.

## Fórmulas vedadas

- "mero aborrecimento", "meros dissabores", "indústria do dano moral" (em dano moral, analisar
  gravidade, repercussão, nexo e proporcionalidade);
- "o juiz não está obrigado a responder todas as alegações das partes" e outras dispensas genéricas
  de fundamentação (art. 489, § 1º, IV, do CPC);
- restos de modelo federal: "Juiz Federal", "Justiça Federal", "Seção Judiciária", "TRF".

## Fecho

- Despacho e decisão: "Intime-se. Cumpra-se." Saneadora: o fecho padrão da habilidade
  (esclarecimentos em **5 (cinco) dias**, art. 357, § 1º; **DECLARO O FEITO SANEADO E ORGANIZADO.**).
- "Porto Velho/RO, data da assinatura eletrônica."
- Nome do juiz que vem assinando os atos, seguido de "Juiz de Direito" (o módulo do PJe insere local,
  data, nome e cargo ao lançar a minuta).
- "**SIRVA A PRESENTE COMO MANDADO/OFÍCIO.**" quando houver intimação pessoal ou comunicação a
  terceiro ou órgão.

## Entrega

- A minuta vem isolada, pronta para colar no PJe. Comentários, alternativas, resumo do gate,
  precedentes sugeridos, matriz de pedidos e pedidos de retorno ficam depois de um separador (---).
- Marcadores inevitáveis em [[PENDENTE: ...]], listados depois da minuta.
