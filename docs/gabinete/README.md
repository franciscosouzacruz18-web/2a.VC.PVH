# Base de conhecimento do gabinete (2ª Vara Cível de Porto Velho — TJRO)

Esta pasta faz, no SuperJurista, o papel da "base de conhecimento do projeto" do Claude.
O `CLAUDE.md` manda consultar o que estiver aqui antes de tratar dos temas abaixo.

| Arquivo esperado | Uso | Situação |
|------------------|-----|----------|
| `lei-3896-2016-custas-tjro.md` | Lei estadual 3.896/2016 (custas do TJRO), texto compilado até a Lei 6.263/2025, com Tabelas I e II | Incluída em 19/11/2026 a partir do PDF compilado enviado pelo usuário |
| `calendario-forense-tjro.json` | Feriados e suspensões usados por `scripts/prazos.py` | Nacionais e recesso (art. 220) preenchidos; datas móveis presumidas; feriados locais/estaduais do ano **a registrar** a partir de https://www.tjro.jus.br/feriados-locais (o site bloqueia acesso automatizado) |
| `precedentes-conferidos/*.md` | Precedentes já conferidos em fonte oficial pelo gabinete; valem como "fornecidos pelo usuário" | A incluir, um arquivo por tema |

Regras:

- Grave textos em `.md` ou `.txt` (os PDFs são ignorados pelo git).
- Na lei compilada, registre no topo a fonte e a data da compilação. Se ela estiver desatualizada,
  o assistente deve dizer isso e sugerir certidão da CPE, sem afirmar valores de memória.
- Em cada precedente conferido, registre: tribunal, classe e número, órgão, relator, data de
  julgamento e de publicação, tese ou trecho exato, link da fonte oficial e data da conferência.
- No calendário, cada data local entra em `datas` com `data`, `nome`, `abrangencia`, `fonte` e
  `conferido` (true só depois de conferida na página oficial). Datas não conferidas aparecem como
  presumidas na saída do `prazos.py`.
- Não guarde aqui autos nem minutas de processos concretos (eles ficam em `data/gabinete/`, fora do git).
