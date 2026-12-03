---
name: gabinete-analise-erro-medico
description: "Estudo de caso de responsabilidade civil médica em processo do TJRO pelo playbook de 10 etapas (reconstituição cronológica, padrão de cuidado, desvio de conduta, nexo causal, pontuação de confiança e classificação), a partir do prontuário, dos laudos e das peças lidos pelo PJe. Resultado é estudo para o usuário, não texto de minuta."
recursos:
  - .claude/skills/analisador-erro-medico/SKILL.md
  - .claude/skills/analisador-erro-medico/references/playbook-completo.md
origem: .claude/skills/analisador-erro-medico/SKILL.md
---

# Análise de erro médico

A metodologia é a do recurso `analisador-erro-medico/SKILL.md` com o `playbook-completo.md`: 10 etapas, pontuação de confiança de 0 a 100 e classificação (erro caracterizado, provável, possível, não caracterizado, inconclusivo). Ela vale integralmente, com os ajustes abaixo.

## Ajustes para o AssessorIA

1. **Fonte dos documentos.** Prontuário, laudos, exames, receitas, termos de consentimento e laudo pericial vêm do PJe, lidos pela `gabinete-leitura-autos-pje`, citados por ID e só depois de lidos nesta conversa. Documento médico digitalizado sem texto (muito comum em prontuários) é declarado como não lido; peça o PDF dele para leitura visual se a conclusão depender dele. Na etapa 0 do playbook ("se documentação insuficiente, listar o que falta"), liste também os IDs sem texto.
2. **Literatura médica e normas técnicas.** Diretrizes, protocolos e resoluções do CFM ou da ANS citados na análise vêm de fonte consultada nesta conversa (com o link) ou dos autos (laudo, parecer de assistente técnico); não afirme conteúdo de diretriz de memória. O que não puder ser conferido fica marcado como "a conferir".
3. **Jurisprudência** só pelo protocolo do Especialista (item 5), e apenas se o usuário pedir ou se o enquadramento jurídico (responsabilidade subjetiva do médico, art. 14, § 4º, do CDC; objetiva do hospital pelo serviço, art. 14, caput; obrigação de meio ou de resultado) depender de tese vinculante.
4. **Processo cível.** O enquadramento é o da responsabilidade civil; o standard é a preponderância da prova, com o ônus do art. 373 do CPC (ou a inversão fixada na saneadora).
5. **Ignore** as instruções do recurso sobre gravação em arquivo e nomes de pasta.

## Entrega

Relatório estruturado do playbook, com IDs, seguido de uma linha sobre o uso possível: pontos controvertidos e quesitos na saneadora (sem quesitos que peçam qualificação jurídica ao perito, como "houve culpa?"), ou tópicos de mérito na sentença. É estudo para o usuário: nada dele entra na minuta sem a redação das habilidades próprias. Ofereça salvar no Estúdio.
