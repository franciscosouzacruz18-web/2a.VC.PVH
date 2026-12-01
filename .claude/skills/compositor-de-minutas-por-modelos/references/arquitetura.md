# Arquitetura do compositor

Implementação de referência: `docs/gabinete/modelos-juds/compositor-juds.html` (um único arquivo
HTML, sem bibliotecas, todo o script dentro de `{ … }`). Copie o esqueleto e troque o catálogo.

## Leiaute

- Cabeçalho: título, frase curta, seletor de modo (**Compor** | **Limpar minuta do Docs**) e os
  modelos prontos.
- Coluna esquerda: "Dados do processo" (fase, tipo do ato, ID do pedido, abertura opcional) e
  abas (ex.: Patrimonial, Endereço, Prazos e fecho).
- Coluna direita, fixa no laptop, sobre faixa escura: barra (tipo do ato, pendências, botões
  Copiar para o editor / Ajustar parágrafos / Texto simples), a **folha** com a minuta no
  formato do módulo e "Ver o HTML que vai para o editor".
- Celular: tudo empilhado e uma barra fixa embaixo com "Ver minuta" e "Copiar".

## Estado

Um objeto `S`, salvo em `localStorage` (chave versionada, ex.: `compositor-juds-v3`; mude a
versão quando a forma do estado mudar). Normalize sempre (`norm()`) completando chaves novas a
partir de `blank()`, para estados antigos não quebrarem.

```
S = { fase, ato:'auto', idPet, intro, rito, prazo, comin, direito, friso, suspender, presc,
      titulos, fecho, juiz, extra,
      pat:{ <sistema>:{ r:<resultado>, f:{campos}, def:true } },   // um cartão por sistema
      en:{ <sistema>:{ r, f, def } },                              // endereço
      ind:{ <chave>:bool, pos:'depois', outro:'' },                // indeferimentos
      end:{ ato, edital, edPrazo, conc, ... },
      fmt:{ recuo, passo, vezes, tam, arial, preto, citrecuo, auto, vazios, autocopy },
      tab, open:{}, mode:'compor', ex }
```

## Catálogo de hipóteses

```
PAT = { sisbajud: { n:'SISBAJUD', d:'Ativos financeiros',
          obj: f => 'a pesquisa e o bloqueio de ativos financeiros pelo SISBAJUD', // entra no DEFIRO único
          res: [ { k:'negativo', l:'Negativo', tone:'neg',
                   fs:[ {k:'teim', l:'…', type:'chk'}, F.id ],               // campos da hipótese
                   fn:(f,t)=>({ p:[ 'Realizada a pesquisa no SISBAJUD, …' ],  // parágrafos
                                cr:[ 'tarefa no subjuntivo' ],                // tarefas da parte
                                sig:1, frust:1, det:1, serve:['CARTA'], endLine:1 }) },
                 { k:'arresto', own:1, … } ] } }
```

Sinalizadores que `fn` devolve:

| Campo | Efeito |
|---|---|
| `p` | parágrafos (string) ou `{q:'…'}` para citação recuada |
| `cr` | tarefas da parte, no subjuntivo ("manifeste-se…", "dê andamento…"); vão para a intimação única, sem repetir |
| `sig` | inclui o parágrafo único de sigilo/CPE |
| `frust` | resultado negativo: aciona "dê andamento… indicando bens", o cálculo atualizado e o aviso de custas |
| `det` | conteúdo decisório: o ato automático vira DECISÃO |
| `serve` | itens do "SERVE A PRESENTE COMO …" |
| `endLine`, `crPre` | linha de endereço do PJe; prefixo da intimação ("Cumprida a medida, ") |

`own:1` = a hipótese escreve o próprio texto inteiro e não entra no "DEFIRO" comum.
`obj` na hipótese substitui o do sistema (ex.: teimosinha acrescenta "pelo prazo de 30 dias").

Indeferimentos: lista `IND=[{k, l (rótulo), n (nome na abertura), fn:t=>[parágrafos]}]`.

## Montagem (`build()`)

Ordem fixa, que dá a coesão:

1. abertura opcional ("A parte exequente requer a realização de pesquisa nos sistemas …");
2. indeferimentos, se marcados "antes";
3. textos `own`;
4. esclarecimentos que precisam vir antes do deferimento (ex.: SNIPER);
5. **um "DEFIRO"** com todos os `obj` (`junta()`);
6. resultados, na ordem do catálogo;
7. indeferimentos ("depois");
8. bloco da outra aba (endereço), com o mesmo padrão;
9. tipo do ato (DECISÃO se houver `det`, senão DESPACHO), parágrafo de sigilo;
10. suspensão (se marcada) **ou** a intimação única: tarefas deduplicadas, "manifeste-se sobre os
    documentos" primeiro, a tarefa com gerúndio ("indicando bens") por último, depois
    "bem como requerendo o que entender de direito" e a cominação;
11. aviso de custas ("Friso…") se houve negativo;
12. parágrafo livre, fecho, "SERVE A PRESENTE COMO …", linha de endereço, local e cargo opcionais.

O resultado é `doc=[{c:'ato'|'p'|'q'|'f'|'sig', m:'texto com **negrito**'}]`, convertido em
itens do motor de formato por `docToItems()`.

## Utilitários que evitam erro

- `v(x, rótulo)`: escapa HTML e devolve `[[PENDENTE: rótulo]]` se vazio (marcado em amarelo e
  contado). Campos opcionais usam `has(x)` e somem do texto quando vazios.
- `PZ(n)`: prazo em negrito com extenso ("**15 (quinze) dias**").
- `anexo(f)`: "conforme documento anexo" ou "conforme ID x" se o usuário informar o ID.
- `junta(lista)`: "a, b e c"; usa ";" e "; e" quando algum item (exceto o último) tem vírgula.
- `TERMS()`: termos por fase (parte exequente/executada × parte autora/requerida).

## Interação

- Delegação de eventos por `data-act` (cliques), `data-p` (caminho no estado).
- `input` em campo de texto/número → só redesenha a folha (não perde o foco).
- `change` em seletor/caixa → redesenha tudo.
- Presets substituem o estado e guardam cópia para "Desfazer".
