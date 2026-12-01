# Formato do módulo Gabinete (motor do Limpador de minutas)

O usuário tem um artefato "Limpador de minutas" cujo HTML define como o texto deve chegar ao
editor do módulo Gabinete do PJe. O motor foi incorporado ao Compositor de JUDs (funções
`parseHTML`, `inlineSegs`, `classify`, `renderMod`); reaproveite-o a partir de lá.

## HTML que vai para o editor (padrões)

| Tipo | HTML |
|---|---|
| Título do ato | `<p style="text-align:center;"><span style="font-family:Arial, sans-serif;"><strong>DECISÃO</strong></span></p>` |
| Corpo | `<p style="text-align:justify;text-indent:1.5cm;"><span style="font-family:Arial, sans-serif;">…</span></p>` |
| Citação | `<blockquote><p style="margin-left:160px;text-align:justify;"><span style="font-family:Arial, sans-serif;font-size:14px;">…</span></p></blockquote>` |
| Centralizado / à direita | `text-align:center;` / `text-align:right;` |
| Lista | `<ul>/<ol>` com `<li style="text-align:justify;">` |

Inline: só `<strong>`, `<i>`, `<u>` e `<a href>`. Descartar tamanhos, cores, margens e estilos do
Docs. O recuo da citação é "passo do Aumentar recuo" (40 px) × número de recuos (4).

Opções (padrões): recuo 1,5 cm; passo 40 px; 4 recuos nas citações; fonte das citações 14 px;
fixar Arial (sim); fixar cor preta (não); recuo de 1ª linha nas citações (não); centralizar o
título do ato ao colar (sim); remover parágrafos vazios (sim); copiar sozinho ao colar (sim).
As opções ficam num painel único, usado pelos dois modos.

## Classificação ao colar do Docs

- Bloco com `blockquote` ou margem esquerda ≥ 36 pt → citação.
- Fonte menor que a dominante, começando com aspas e com mais de 60 caracteres → citação.
- Texto que é só "SENTENÇA", "DECISÃO", "DESPACHO", "ATO ORDINATÓRIO" (e variantes) → título
  centralizado em negrito.
- Na folha, cada parágrafo mostra o tipo na margem e, ao clicar, uma barra permite trocar para
  Corpo, Citação, Centralizado, À direita ou Excluir.

## Da minuta composta para o motor

`docToItems(doc)`: `ato`/`sig` → `centro`; `q` → `citacao`; demais → `corpo`. Converta `<em>` em
`<i>`. Marcas `[[PENDENTE]]` (`<mark>`) aparecem na prévia e são removidas no HTML copiado.

## Cópia

1. Primeiro, um ouvinte do evento `copy` que grava `text/html` e `text/plain` e
   `document.execCommand('copy')` dentro do clique (mais confiável no sandbox).
2. Se falhar, `navigator.clipboard.write` com `ClipboardItem`; para texto simples, `writeText`.
3. Mensagem: "Copiado. Cole no editor do módulo com Ctrl+V (normal, não Ctrl+Shift+V)." e aviso
   de pendências, se houver.
