# Base de conhecimento do gabinete (2ª Vara Cível de Porto Velho — TJRO)

Esta pasta faz, no SuperJurista, o papel da "base de conhecimento do projeto" do Claude.
O `CLAUDE.md` manda consultar o que estiver aqui antes de tratar dos temas abaixo.

| Arquivo esperado | Uso | Situação |
|------------------|-----|----------|
| `lei-3896-2016-custas-tjro.md` | Lei estadual 3.896/2016 (custas do TJRO), texto compilado | **A incluir** — copiar do projeto do Claude |
| `precedentes-conferidos/*.md` | Precedentes já conferidos em fonte oficial pelo gabinete; valem como "fornecidos pelo usuário" | A incluir, um arquivo por tema |

Regras:

- Grave textos em `.md` ou `.txt` (os PDFs são ignorados pelo git).
- Na lei compilada, registre no topo a fonte e a data da compilação. Se ela estiver desatualizada,
  o assistente deve dizer isso e sugerir certidão da CPE, sem afirmar valores de memória.
- Em cada precedente conferido, registre: tribunal, classe e número, órgão, relator, data de
  julgamento e de publicação, tese ou trecho exato, link da fonte oficial e data da conferência.
- Não guarde aqui autos nem minutas de processos concretos (eles ficam em `data/gabinete/`, fora do git).
