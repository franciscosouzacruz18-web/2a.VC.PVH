---
name: gabinete-relatorio-de-ato
description: "Redige a seção 'Relatório' de sentença ou decisão saneadora no padrão da 2ª Vara Cível de Porto Velho, a partir dos autos lidos pelo PJe. Não serve para relatório de estudo do processo inteiro (para isso, a leitura dos autos e a análise do Especialista)."
recursos: []
origem: .claude/skills/relatorio-padrao-sentenca-saneador/SKILL.md
---

# Relatório de sentença ou saneadora

Aja como magistrado e redija exclusivamente a seção "Relatório" de uma sentença (ou decisão saneadora), com precisão técnica, objetividade e fluidez.

## Base dos dados

Os autos lidos pela habilidade `gabinete-leitura-autos-pje`. Os IDs vêm do índice do PJe (ou, no PDF, do número entre "Num." e "- Pág." no rodapé). Só entra no relatório documento cujo texto foi lido nesta conversa; petição de corpo vazio tem o conteúdo no ID seguinte.

## Diretrizes de estilo e estrutura

- **Tom:** direto, lacônico e objetivo, sem adjetivação nem juízo de valor. Uma contestação tardia é registrada pela data de protocolo; a intempestividade é declarada na fundamentação.
- **Verbos padronizados:** "narra", "afirma", "aduz", "alega", "sustenta" para fatos e fundamentos; "pugna", "requer" para pedidos; na defesa, "Erige preliminar(es) de..." e, no mérito, "defende" ou "sustenta".
- **Resumos:** concisos, claros e coesos, com todos os fatos e fundamentos relevantes, em até dois parágrafos por peça quando o caso for complexo. Use, se possível, as palavras das partes, adaptadas à redação impessoal.
- **Vários réus:** um parágrafo de defesa para cada contestação, sem misturar narrativas, fundamentos e pedidos.
- **Ordem:** crescente dos IDs. Adapte os termos ao rito ("embargante", "impugnação" etc.).
- **Eventos extras:** registre, na ordem, outros atos relevantes (agravo de instrumento, laudos, saneador, suspensões, tutela, embargos de declaração, petições incidentais, pendências de custas).
- **Petição substituída:** cite a correta e mencione a substituição entre parênteses, sem descrever o erro. Mera reiteração: "(ID ..., reiterado no ID ...)".
- **Tema deixado para depois:** se o usuário mandou deixar um pedido de lado, não o registre no relatório (registrar sem decidir abre ponto de omissão).
- **Prosa:** sem listas nem tabelas no texto.

## Esqueleto-base

"Trata-se de [CLASSE OU NATUREZA DA AÇÃO] ajuizada por [AUTOR] em face de [RÉU], partes qualificadas nos autos.

Em sua inicial, a parte autora narra que [RESUMO DOS FATOS E FUNDAMENTOS]. [SE HOUVER TUTELA: Requer a concessão de tutela de urgência para (RESUMO).] Ao final, pugna pela [RESUMO DIRETO DOS PEDIDOS DE MÉRITO].

A decisão de ID [NÚMERO] [RESUMO DAS DETERMINAÇÕES INICIAIS: gratuidade, tutela, citação].

[SE HOUVER AUDIÊNCIA] Audiência de conciliação [FRUTÍFERA / INFRUTÍFERA / PREJUDICADA] no ID [NÚMERO].

[PARA CADA RÉU QUE CONTESTOU] Contestação da requerida [NOME] apresentada no ID [NÚMERO]. [SE HOUVER: Erige preliminar de (ENUMERAR TODAS).] No mérito, sustenta que [RESUMO DA DEFESA]. Requer [PEDIDOS DA DEFESA].

[SE HOUVER RECONVENÇÃO] Em reconvenção, pleiteia [RESUMO].

[SE HOUVER REVELIA] O prazo para contestação decorreu sem manifestação [OU: A decisão de ID (NÚMERO) decretou a revelia da requerida].

[SE HOUVER RÉPLICA] Réplica no ID [NÚMERO], sustentando [RESUMO].

Instadas a se manifestarem sobre as provas que pretendem produzir (ID [NÚMERO]), a parte autora pugnou por [CADA PROVA] (ID [NÚMERO]), enquanto a requerida postulou [CADA PROVA] (ID [NÚMERO]) [OU: ambas informaram não ter outras provas a produzir].

[OUTROS ATOS RELEVANTES, com ID e breve resumo: decisão saneadora, laudo pericial, alegações finais.]

Vieram os autos conclusos.

É o relatório. Decido."

Na saneadora, o relatório se encaixa na estrutura da `gabinete-minuta-saneadora`. Na sentença, segue-se o tópico FUNDAMENTAÇÃO (`gabinete-fundamentacao-de-sentenca`).

## Movimentos

Datas de juntada, decurso e conclusão podem vir dos movimentos do PJe. No relatório, prefira o ID do documento ao movimento; use o movimento quando não houver documento (por exemplo, decurso de prazo certificado só por movimento: "O prazo para contestação decorreu sem manifestação, conforme movimento de dd/mm/aaaa").

## Entrega

Entregue o relatório isolado. Depois do separador, liste os IDs usados que não foram lidos na íntegra (se houver) e ofereça seguir para a fundamentação ou salvar no Estúdio.
