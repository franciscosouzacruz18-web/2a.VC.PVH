# Módulo de download do PJe (desativado)

Desativado em 17/11/2026 por decisão do usuário: os autos são baixados manualmente
no PJe e colocados em `data/sentenca/<numero>/` ou `data/decisao/<numero>/`.

Conteúdo: skills `pje-download` e `capturar-sessao-pje`, comandos `/baixar-pje`,
`/baixar-inteligente` e `/baixar-converter`, e o agente `planejador-download`.
Os scripts já estavam adaptados ao PJe do TJRO (configuração no `.env`).

Para reativar, mova cada pasta/arquivo de volta para o lugar equivalente em `.claude/`.
