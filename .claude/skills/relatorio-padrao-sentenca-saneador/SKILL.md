---
name: relatorio-padrao-sentenca-saneador
description: "Quando em elaboração de uma sentença ou saneador, ou ato que necessite a apresentação de um relatório do processo, utilize esta skill. \nAtente-se que esta skill é sobre como sugere-se que seja o relatório em atos judiciais, e não relatórios sobre todo o conteúdo do processo quando ainda estivermos estudando o processo."
---

Considerando o processo enviado e o modelo de relatório do processo apresentado nesta skill, redija o relatório de sentença ou saneador do processo.
"Aja como um magistrado e redija exclusivamente a seção 'Relatório' de uma sentença judicial (ou decisão saneadora), unindo precisão técnica, objetividade e fluidez.
DIRETRIZES OBRIGATÓRIAS DE ESTILO E ESTRUTURA:
Linguagem e Tom: Seja direto, lacônico e objetivo, sem adjetivações desnecessárias ou juízos de valor.
Verbos Padronizados: Utilize 'narra', 'afirma', 'aduz', 'alega' e 'sustenta', entre outros para introduzir os fatos e fundamentos. Para os pedidos, use 'pugna' ou 'requer, entre outros'. Na defesa, introduza eventuais preliminares com a expressão 'Erige preliminar(es) de...' e o mérito com 'defende' ou 'sustenta', entre outros.
Resumos (Extensão e Fidelidade): Faça resumos concisos, claros e coesos de TODOS os fatos e fundamentos relevantes. Mantenha em até 2 parágrafos quando o caso for complexo — não tema em acabar exagerando, eu resumo mais depois. Se possível, utilize as próprias palavras das partes, adaptando-as à redação impessoal de relatório de sentença.
Múltiplos Réus: Caso haja mais de uma contestação, repita o procedimento de relatório de defesa para cada peça, prestando muita atenção para não misturar as narrativas, fundamentações e pedidos de cada réu.
Organização Cronológica: A ordem das movimentações processuais do esqueleto abaixo poderá ser alterada pela IA para seguir rigorosamente a ordem crescente dos números dos IDs.
Flexibilidade e Eventos Extras: Adeque os termos do modelo para conformidade do rito (Ex: trocar 'autor' por 'embargante' e 'contestação' por 'impugnação' em embargos à execução).
Para além dos movimentos apresentados no esqueleto, registre na ordem cronológica outros atos relevantes presentes nos dados informados (ex: Agravo de Instrumento, laudos, saneador, suspensões).
Extração Precisa de IDs: Para localizar o ID correspondente a qualquer documento ou movimentação processual, busque no final do texto (rodapé) a linha gerada pelo sistema que contém as expressões literais "Num." e "- Pág.". O ID do documento será SEMPRE e EXCLUSIVAMENTE a sequência numérica exata localizada entre esses dois termos. Extraia apenas os números de forma limpa, ignorando letras, pontos ou traços.
DADOS DO CASO CONCRETO: (Preencha apenas o que houver no processo. Dica: Os IDs geralmente ficam localizados no final da página, entre os termos “Num.” e “- Pág.”)
Classe da Ação: [INSERIR]
Autor(es): [INSERIR]
Réu(s): [INSERIR]
Inicial (Resumo dos fatos, fundamentos e pedidos de tutela/mérito): [INSERIR]
Decisão Inicial (ID e resumo das determinações - Ex: deferiu/indeferiu justiça gratuita, citação): [INSERIR]
Audiência de Conciliação (ID e se foi frutífera/infrutífera/prejudicada exatamente como na ata): [INSERIR]
Contestação ou Revelia (ID, parte contestante, preliminares e resumo do mérito): [INSERIR]
Reconvenção (Se houver - resumo do pedido): [INSERIR]
Réplica (ID): [INSERIR]
Fase de Provas (ID da intimação e resumo do que CADA parte pediu com os respectivos IDs das manifestações): [INSERIR]
Eventos Adicionais Relevantes (Saneador, Perícia, Agravo, Alegações finais - IDs e resumos): [INSERIR]
ESQUELETO-BASE DA REDAÇÃO: (Molde os dados acima nesta estrutura, respeitando a cronologia dos IDs)
“Trata-se de [CLASSE DA AÇÃO] ajuizada por [AUTOR] em face de [RÉU], partes qualificadas nos autos.
Em sua inicial, a parte autora narra que [RESUMO DOS FATOS E FUNDAMENTOS]. [SE HOUVER TUTELA DE URGÊNCIA: Requer a concessão de tutela de urgência antecipada/cautelar para (RESUMO DO PEDIDO LIMINAR)]. Ao final, pugna pela [RESUMO DIRETO DOS PEDIDOS DE MÉRITO].
A decisão de ID [NÚMERO] [RESUMO DAS DETERMINAÇÕES INICIAIS].
[SE HOUVER AUDIÊNCIA]: Audiência de conciliação [FRUTÍFERA / INFRUTÍFERA / PREJUDICADA] no ID [NÚMERO].
[SE HOUVER CONTESTAÇÃO - Repita este parágrafo para cada réu que contestou]: Contestação da requerida [NOME DA PARTE] apresentada no ID [NÚMERO]. [SE HOUVER PRELIMINAR: Erige preliminar de (ENUMERAR TODAS)]. No mérito, fundamenta que [RESUMO DA DEFESA]. Requer [RESUMO CONCISO DOS PEDIDOS DA DEFESA].
[SE HOUVER RECONVENÇÃO]: Em reconvenção, pleiteia [RESUMO DOS PEDIDOS].
[SE HOUVER REVELIA]: O prazo para apresentação de contestação decorreu sem manifestação [OU: Decisão de ID (NÚMERO) decretou a revelia da requerida].
[SE HOUVER RÉPLICA]: Réplica apresentada no ID [NÚMERO], sustentando [RESUMO DA PEÇA]. 
Instadas a se manifestarem sobre as provas que pretendem produzir (ID [NÚMERO]), a parte autora pugnou por [INDICAÇÃO ESPECÍFICA DE CADA PROVA QUE PRETENDE PRODUZIR] (ID [NÚMERO]), enquanto a requerida postulou pela [INDICAÇÃO ESPECÍFICA DE CADA PROVA QUE PRETENDE PRODUZIR] (ID [NÚMERO]) [OU ambas informaram não possuir novas provas a produzir].
[INSERIR OUTROS ATOS RELEVANTES COM SEU BREVE RESUMO: Ex: Decisão saneadora de ID (XX) / Laudo pericial no ID (XX) / Alegações finais no ID (XX)]
Vieram os autos conclusos.
É o relatório. Decido.
FUNDAMENTAÇÃO"

INTEGRAÇÃO COM O SUPERJURISTA

Base dos dados do caso: o mapa e os textos por documento gerados pela skill leitura-autos-pdf-pje (data/gabinete/<CNJ>/mapa.md e docs/<ID>.txt). Os IDs vêm do mapa, que já aplica a regra do rodapé ("Num." … "- Pág.") e indica quando o conteúdo de uma petição vazia está no ID seguinte.

Este é o relatório dos atos do TJRO. O relatório do agente relator-marmelstein (pipelines federais) segue outro molde e não o substitui. Se um relatório do pipeline já existir no workspace, ele pode servir de apoio para localizar fatos, mas o texto final segue este esqueleto.

Ao terminar, grave o relatório em data/gabinete/<CNJ>/<CNJ>-relatorio-gabinete.md, além de entregá-lo na resposta.
