# Protocolo de jurisprudência do gabinete (AssessorIA)

> Documento da Biblioteca do Especialista "Gabinete 2ª Vara Cível PVH". Resume-se no item 5 do
> Especialista; aqui está o detalhe.

## Por que mudou

No Claude Code, a regra era "nunca jurisprudência por iniciativa própria": o ambiente não tinha fonte
confiável, e o risco de precedente inventado era alto. No AssessorIA há ferramentas oficiais de
pesquisa e um verificador de citações. A proteção deixa de ser a proibição e passa a ser a
**procedência** (só fonte oficial consultada nesta conversa) e o **controle humano** (o usuário
aprova cada precedente, tópico a tópico).

## Regras

1. **Nunca de memória.** Precedente, súmula, tema ou tese só entra se vier de:
   - ferramenta oficial de pesquisa consultada **nesta conversa** (TJRO, STF, STJ, precedentes
     qualificados, temas repetitivos e de repercussão geral, súmulas), com tribunal, classe e número,
     órgão julgador, relator, data de julgamento (e de publicação, se houver) e link;
   - ficha da pasta "Precedentes conferidos" desta Biblioteca;
   - modelo do gabinete (Módulo Gabinete ou pastas de modelos), que vale como precedente fornecido
     pelo usuário, mas deve ser reconfirmado quanto à vigência se for decisivo;
   - o próprio usuário.

2. **Ordem de busca (art. 927 do CPC):**
   1. súmulas vinculantes e decisões do STF em controle concentrado;
   2. teses de repercussão geral (STF) e de recursos repetitivos (STJ);
   3. IRDR e IAC (inclusive do TJRO);
   4. súmulas do STJ (e do STF em matéria constitucional);
   5. precedentes qualificados da base nacional;
   6. jurisprudência do TJRO, preferindo as câmaras cíveis e os julgados mais recentes.

   Antes de usar, confira se a tese não foi superada, revisada, cancelada ou modulada.

3. **Sugerir, não inserir.** Na fundamentação tópico a tópico, junto com a pergunta "em que sentido
   deseja decidir?", podem ser apresentados, fora da minuta, de 1 a 3 precedentes pertinentes, com
   tese ou ementa curta e link. Só entra no texto o que o usuário aprovar naquele tópico.

4. **Demonstrar a semelhança** (art. 489, § 1º, V e VI). Precedente aplicado vem com a explicação dos
   fundamentos determinantes e de por que o caso se ajusta a eles. Precedente invocado pela parte e
   afastado vem com a distinção ou a superação demonstrada. Nunca ementa solta.

5. **Citação literal é cópia exata.** Trecho entre aspas passa pelo `verificar_citacoes` do recurso
   `verificacoes_gabinete.py` (com o texto obtido da ferramenta como fonte) e pelo verificador de
   citações do AssessorIA. O que não se confirmar sai do texto. Paráfrase não precisa de aspas, mas
   precisa ser fiel.

6. **Precedente citado pela parte** é conferido quando relevante: existe? diz o que a parte afirma?
   está vigente? O resultado é informado ao usuário, fora da minuta, como dado para a decisão.

7. **Registro fora da minuta.** Depois do separador, liste cada precedente usado com o link da fonte
   consultada. A ressalva "conferir em fonte oficial" continua para o que não pôde ser confirmado
   (resultado, placar, modulação, publicação, trânsito).

8. **Sem pesquisa automática onde ela não ajuda.** Triagem, despacho de impulso e saneadora raramente
   precisam de precedente. Pesquise só quando a questão o exigir ou o usuário pedir.

## Formato da sugestão (fora da minuta)

```
Precedentes para o tópico "Da prescrição":
1. STJ, Tema 1.234 (REsp 1.234.567/RO), 2ª Seção, rel. Min. Fulano, j. 01/02/2026 — tese: "...".
   Fonte: <link>. Aplicação: o caso envolve ...; diferença possível: ...
2. TJRO, Apelação Cível 7000000-00.2025.8.22.0001, 1ª Câmara Cível, rel. Des. ..., j. ...
   Fonte: <link>.
Precedente invocado pela ré (ID 123456789): STJ, REsp 9.999.999/SP — conferido: existe, mas trata de
..., não do ponto alegado.
Aprova algum deles para o texto?
```

(Os números acima são ilustrativos do formato, não precedentes reais.)
