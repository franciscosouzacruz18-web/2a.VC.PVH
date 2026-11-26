# Base de conhecimento do gabinete (2ª Vara Cível de Porto Velho — TJRO)

Esta pasta faz, no SuperJurista, o papel da "base de conhecimento do projeto" do Claude.
O `CLAUDE.md` manda consultar o que estiver aqui antes de tratar dos temas abaixo.

| Arquivo esperado | Uso | Situação |
|------------------|-----|----------|
| `lei-3896-2016-custas-tjro.md` | Lei estadual 3.896/2016 (custas do TJRO), texto compilado até a Lei 6.263/2025, com Tabelas I e II | Incluída em 19/11/2026 a partir do PDF compilado enviado pelo usuário |
| `precedentes-conferidos/*.md` | Precedentes já conferidos em fonte oficial pelo gabinete; valem como "fornecidos pelo usuário" | A incluir, um arquivo por tema |

Regras:

- Grave textos em `.md` ou `.txt` (os PDFs são ignorados pelo git).
- Na lei compilada, registre no topo a fonte e a data da compilação. Se ela estiver desatualizada,
  o assistente deve dizer isso e sugerir certidão da CPE, sem afirmar valores de memória.
- Em cada precedente conferido, registre: tribunal, classe e número, órgão, relator, data de
  julgamento e de publicação, tese ou trecho exato, link da fonte oficial e data da conferência.
- O calendário forense **não** fica aqui: feriados mudam por atos esparsos da Presidência do TJRO. A
  página oficial do ano (https://www.tjro.jus.br/feriados-locais) é enviada pelo usuário em cada
  conversa e registrada com `scripts/calendario_tjro.py` (ver CLAUDE.md, "Prazos e cálculos").
- Não guarde aqui autos nem minutas de processos concretos (eles ficam em `data/gabinete/`, fora do git).
