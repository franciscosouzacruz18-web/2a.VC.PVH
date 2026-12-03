# SuperJurista do gabinete para o AssessorIA

Versão paralela do assistente do gabinete da 2ª Vara Cível de Porto Velho para o **AssessorIA**, o
sistema de inteligência artificial do TJRO. A versão para o Claude Code (`CLAUDE.md`, `.claude/`,
`scripts/`) continua como está; esta pasta não altera nada dela.

## Por que uma versão própria

O repositório foi desenhado para três carências do Claude Code, que o AssessorIA não tem:

| Carência no Claude Code | Solução no repositório | No AssessorIA |
|---|---|---|
| Não acessa o PJe | PDF consolidado + `mapear_autos.py` (IDs do rodapé) | Interação com o processo (`processo_pje`): índice, texto por ID, movimentos, metadados |
| Não tem fonte confiável de jurisprudência | Proibição de jurisprudência por iniciativa própria | Ferramentas oficiais (TJRO, STF, STJ, precedentes qualificados, temas, súmulas) e verificador de citações |
| Não tem calendário oficial nem movimentos | Calendário em JSON com feriados presumidos; datas perguntadas ao usuário | Cálculo de prazo pelo calendário oficial do TJRO, movimentos do PJe, intimações do DJEN, tempestividade |

E o AssessorIA tem limitações que o Claude Code não tem: **sem disco persistente** (o `executar_codigo`
roda sem disco e sem rede), **sem subagentes**, e **gravação externa só com confirmação**. Por isso não
se trata de transplantar o repositório: as regras de contexto (de onde vêm autos, precedentes e datas)
foram reescritas; as regras de mérito do gabinete foram preservadas.

## Conteúdo

```
assessoria/
├── ESPECIALISTA.md                 # instruções do Especialista (o CLAUDE.md reescrito)
├── habilidades/                    # 9 habilidades, cada uma com HABILIDADE.md (cabeçalho lista os recursos)
│   ├── gabinete-leitura-autos-pje/
│   ├── gabinete-triagem-processual/
│   ├── gabinete-minuta-saneadora/
│   ├── gabinete-relatorio-de-ato/
│   ├── gabinete-fundamentacao-de-sentenca/
│   ├── gabinete-revisao-de-minuta/
│   ├── gabinete-analise-probatoria/   # funde analise-probatoria + pipelines probatórios + tribunal
│   ├── gabinete-analise-erro-medico/
│   └── gabinete-entrega/              # Estúdio, DOCX e Drive (substitui publicar-google-docs)
├── recursos/
│   └── verificacoes_gabinete.py    # gate da minuta + matriz de pedidos + citações, para o executar_codigo
├── biblioteca/                     # protocolo de jurisprudência, guia de estilo, modelo de ficha de precedente
├── testes/                         # paridade com os scripts do Claude Code + testes próprios
└── montar_pacote.py                # valida e monta assessoria/dist/ (fora do git) com o pacote de instalação
```

## Instalação no AssessorIA

1. **Montar o pacote** (na raiz do repositório):
   ```bash
   python assessoria/montar_pacote.py
   ```
   Gera `assessoria/dist/` e `assessoria/dist/assessoria-pacote.zip`, com cada habilidade e seus
   recursos já copiados dos arquivos originais.
2. **Especialista.** Criar o Especialista "Gabinete 2ª Vara Cível PVH" com o texto de
   `ESPECIALISTA.md` (a partir da linha `---`). Substituir os marcadores `<ID da pasta ...>` pelos IDs
   das pastas do Drive do gabinete. Esses IDs não ficam no repositório.
3. **Biblioteca.** Subir o conteúdo de `dist/biblioteca/` (ver `biblioteca/LEIA-ME.md`).
4. **Habilidades.** Criar as 9 habilidades com o texto de cada `HABILIDADE.md` e anexar como recurso os
   arquivos de `dist/habilidades/<nome>/recursos/`. Os nomes começam por `gabinete-` para conviver com
   as habilidades atuais (ids 622 a 632) durante o piloto.
5. **Recurso de código.** O `verificacoes_gabinete.py` é anexado às habilidades que o usam. Como o
   `executar_codigo` não tem disco, o modelo carrega o texto do recurso e chama as funções com os dados
   da conversa (ver o cabeçalho do arquivo).
6. **Depois do piloto validado:** inativar as habilidades antigas 622 a 632 (inclusive as duas de
   conversão de PDF, 624 e 631, que estão duplicadas e não têm mais função).

## Correspondência com a versão do Claude Code

| Claude Code | AssessorIA | O que mudou |
|---|---|---|
| `CLAUDE.md` (perfil do gabinete) | `ESPECIALISTA.md` | Fontes (PJe, ferramentas oficiais), protocolo de jurisprudência, continuidade sem disco; regras de mérito mantidas |
| `leitura-autos-pdf-pje` + `mapear_autos.py` + `converter_autos.py` + `leitura_paginas.py` | `gabinete-leitura-autos-pje` | Índice do PJe → mapa; leitura por ID em lotes; movimentos e DJEN; documento sem texto → pedir o PDF dele; registro de leitura vira a lista `ids_lidos` |
| `triagem-processual-pje` | `gabinete-triagem-processual` (+ original como recurso) | Janela de 4 meses aplicada aos movimentos; prazos e tempestividade pela ferramenta oficial; pendências de custas; triagem agendável por caixa |
| `minuta-decisao-saneadora` | `gabinete-minuta-saneadora` (+ original como recurso) | Camada de adaptação: modelos do Módulo Gabinete, prazos oficiais, gate no `executar_codigo`; blocos e fórmulas do gabinete inalterados |
| `relatorio-padrao-sentenca-saneador` | `gabinete-relatorio-de-ato` | Só a fonte dos autos e o uso de movimentos |
| `fundamentacao-de-sentenca` | `gabinete-fundamentacao-de-sentenca` | Sugestão de 1 a 3 precedentes de fonte oficial por tópico, para aprovação; conferência de precedente invocado pela parte; continuidade no Estúdio |
| `revisao-de-minuta-ruidos-e-vicios` | `gabinete-revisao-de-minuta` | Gate e citações no `executar_codigo`; precedentes conferidos nas ferramentas oficiais |
| `analise-probatoria`, `/pipeline-probatica`, `/skill-probatica`, `/tribunal-probatico` e agentes | `gabinete-analise-probatoria` | Subagentes paralelos viram etapas sequenciais; debate adversarial a pedido; só o ramo cível |
| `analisador-erro-medico` | `gabinete-analise-erro-medico` (+ original e playbook como recursos) | Documentos pelo PJe; diretrizes médicas só de fonte consultada |
| `publicar-google-docs` + `preparar_google_docs.py` + `md_para_html.py` | `gabinete-entrega` | Estúdio como destino natural; Drive e DOCX a pedido, com confirmação e oferta de anonimização |
| `verificar_minuta_gabinete.py`, `pedidos.py`, `verificar_citacoes.py` | `recursos/verificacoes_gabinete.py` | Um arquivo, sem disco; recebe listas e dicts; acrescenta o erro "ID citado e não lido nesta conversa" |
| `prazos.py` + `calendario-forense-tjro.json` | Ferramenta oficial de prazo do TJRO | Não portado: o calendário oficial substitui o presumido |
| `converter-pdf`, `super-conversor-pdf` | — | Não portados (perdem os IDs do rodapé; no AssessorIA o PDF é lido pelo contexto anexado) |
| `/relatar-processo`, `/pipeline-embargos`, agentes Marmelstein e Hootly | — | Não portados: são padrão federal e já eram só estudo. Uma habilidade de embargos de declaração no padrão do gabinete pode vir depois |
| `/planejamento-epistemico` | — | Substituído pelas ferramentas de pesquisa do próprio AssessorIA |

As habilidades que usam o original como recurso (triagem, saneadora, erro médico) dizem expressamente
quais seções do original valem e quais ela substitui, para que a correção de um modelo do gabinete
feita no Claude Code chegue ao AssessorIA sem reescrita.

## Manutenção

- Regra alterada em `scripts/verificar_minuta_gabinete.py`, `scripts/pedidos.py` ou
  `scripts/verificar_citacoes.py` deve ser repetida em `recursos/verificacoes_gabinete.py`. O teste de
  paridade falha se os dois lados divergirem nos exemplos de `testes/exemplos/`:
  ```bash
  python -m unittest discover -s assessoria/testes -v
  ```
- Ao mudar uma habilidade, rode `python assessoria/montar_pacote.py --verificar` (nome, recursos e
  tabela do Especialista) e reinstale no AssessorIA a habilidade alterada.

## A confirmar no piloto

Pontos que dependem do comportamento real das ferramentas do AssessorIA e que não puderam ser testados
daqui. Os nomes de ferramenta usados nos textos são os funcionais; confira o nome exato no AssessorIA.

1. **ID do índice = ID do rodapé.** Em um processo já sentenciado, comparar o ID que o `processo_pje`
   devolve com o "Num. … - Pág." do PDF baixado. Se coincidirem, a regra de citação fica como está; se
   não, ajustar o item 3 do Especialista e a habilidade de leitura.
2. **Paginação do texto pela API.** Se o texto vier com marcas de página, a citação "ID x, pág. y" pode
   voltar a ser usada sem PDF.
3. **Documentos digitalizados.** Como vêm (sem texto, com OCR, com texto ruim) e se há meio de ler a
   imagem sem pedir o PDF ao usuário.
4. **Movimentos de publicação e conclusão.** Se as datas vêm completas a ponto de dispensar a pergunta
   ao usuário na contagem de prazos.
5. **Recurso de código.** Se o `executar_codigo` consegue importar o recurso anexado ou se o modelo
   precisa colar o código; o tamanho do texto de minuta e de fontes que cabe numa chamada.
6. **Verificação de segurança de contexto** sobre o texto vindo do PJe: o que ela pega e o que deixa
   passar (teste com uma petição que contenha um comando dirigido à IA).
7. **Módulo Gabinete:** se há como lançar minuta (hoje a integração só lê) e como os modelos da vara
   aparecem na busca de semelhantes.

**Roteiro do piloto:** escolher um processo de procedimento comum já sentenciado, com contestação,
réplica e especificação de provas; rodar a leitura, a triagem, o relatório e a revisão da sentença
assinada; comparar com o que o gabinete fez; registrar as diferenças e ajustar as habilidades antes de
inativar as antigas.

## Segurança do repositório

O repositório do GitHub é privado, mas o espelho no GitLab (`2vcpvh-group/2a-VC-PVH`) é público. Os IDs
das pastas do Drive do gabinete aparecem no `CLAUDE.md` e nas habilidades do Claude Code (não nesta
pasta). Recomenda-se tornar o espelho privado ou retirar esses IDs dos arquivos versionados, conforme o
compartilhamento das pastas.
