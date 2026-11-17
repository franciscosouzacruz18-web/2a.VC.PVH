---
name: converter-pdf
description: Converte PDFs judiciais para TXT via OCR. Use com /baixar-converter.
context: fork
agent: general-purpose
allowed-tools: Bash, Read, Write
---

# Converter PDF para Texto

REGRA ABSOLUTA: Execute os scripts existentes. NAO crie codigo novo.

`pdf_para_txt.py` (abaixo) converte um PDF isolado. Para autos que vão alimentar um
pipeline, use o fluxo "Autos completos com revisão visual" mais adiante.

## Script

```bash
python .claude/skills/converter-pdf/scripts/pdf_para_txt.py \
  --input CAMINHO_PDF \
  --output DIRETORIO_SAIDA
```

## Argumentos

| Argumento | Obrigatorio | Descricao |
|-----------|-------------|-----------|
| `--input` | Sim | Arquivo PDF ou diretorio |
| `--output` | Nao | Diretorio de saida (padrao: ./textos) |
| `--limite` | Nao | Maximo de arquivos (0 = todos) |
| `--digital` | Nao | Usar pdfplumber ao inves de OCR |

## Exemplos

### Converter um PDF
```bash
python .claude/skills/converter-pdf/scripts/pdf_para_txt.py \
  --input data/sentenca/0807674-42.2015.4.05.8100/0807674-42.2015.4.05.8100.pdf \
  --output data/sentenca/0807674-42.2015.4.05.8100/
```

### Converter em lote
```bash
python .claude/skills/converter-pdf/scripts/pdf_para_txt.py \
  --input data/sentenca/ \
  --output data/sentenca/ \
  --limite 10
```

### PDF digital (mais rapido)
```bash
python .claude/skills/converter-pdf/scripts/pdf_para_txt.py \
  --input documento.pdf \
  --output ./textos \
  --digital
```

## Autos completos com revisão visual (PADRÃO para pipelines)

> **Processos do TJRO (perfil do gabinete, padrão deste repositório):** a leitura começa pela
> skill `leitura-autos-pdf-pje` (`mapear_autos.py`, mapa por ID em `data/gabinete/<CNJ>/`,
> une autos em partes) e segue com `python scripts/converter_autos.py ocr --workspace
> data/gabinete/<CNJ>` — mesmo OCR e triagem descritos abaixo, gravados em `docs/<ID>.txt` e
> `processo.txt`. As seções "Leitura visual pendente" e "Documentos citados e não lidos" valem
> igualmente para esse workspace. O subcomando `converter` abaixo fica para autos fora do
> padrão do gabinete (ex.: Justiça Federal).

Use este fluxo sempre que o TXT for alimentar um pipeline. Ele junta várias partes de
PDF (ex.: `..._compressed-1.pdf` a `-6.pdf`) num TXT único com marcador por página,
roda OCR nas páginas escaneadas e aponta o que só uma leitura visual resolve.

**1. Converter + triar (script, sem LLM):**
```bash
python scripts/converter_autos.py converter --workspace data/<tipo>/<NUMERO> parte-1.pdf parte-2.pdf ...
```
- Gera `<NUMERO>.txt` com `===== [Parte P, pág. X | pág. global G] =====` por página.
- Desconta o carimbo do PJe (assinatura, URL, hash): página só com carimbo = escaneada.
- Páginas escaneadas passam por OCR (Tesseract, português). OCR confiável entra no TXT
  entre `[TEXTO POR OCR — confiança N% — conferir no original]` e `[FIM DO OCR]`.
- Sinaliza para leitura visual: `OCR_FRACO` (manuscrito, foto, digitalização ruim),
  `SEM_TEXTO` (sem OCR disponível), `IMAGEM_DOMINANTE`/`IMAGEM_RELEVANTE` (fotos e prints).
- Ignora timbre de escritório, marca d'água e logos.
- Saída: `PAGINAS_VISUAIS: n` e linhas `LER: <pdf> | pages=<…>` (≤ 20 páginas cada);
  relatório em `<NUMERO>-paginas-visuais.md` e `.json`.

**2. Leitura visual (só se `PAGINAS_VISUAIS` > 0):** despachar o agente
`descritor-visual` (`.claude/agents/extracao/descritor-visual.md`) com as linhas `LER:`
e a correspondência local→global do `.json`. Até ~60 páginas por agente; acima disso,
dividir as linhas `LER:` entre agentes EM PARALELO, cada um gravando
`<NUMERO>-descricoes-visuais-<k>.md`.

**3. Incorporar (script):**
```bash
python scripts/converter_autos.py incorporar --completo --workspace data/<tipo>/<NUMERO>
```
Insere cada descrição logo após o marcador da página, entre
`[DESCRIÇÃO VISUAL (IA) — pág. global G]` e `[FIM DA DESCRIÇÃO VISUAL]`. Exit 1 se
alguma página sinalizada ficou sem descrição → despachar o descritor só para ela.

**Custo:** a leitura visual consome muito mais que texto (cerca de uma página-imagem
por página). Com muitas páginas sinalizadas, informar o número ao usuário antes de
despachar quando ele não tiver pedido a conversão completa.

**Dependências:** `pdfplumber`; para OCR, Tesseract com `por` e Poppler (`pdftoppm`).
Sem eles o script avisa e manda as páginas escaneadas para leitura visual.

## Leitura visual pendente (antes de pipelines que dependem de prova)

A leitura visual é cara, então NÃO roda na conversão de rotina: fica pendente até um
pipeline que dependa das provas (sentença, sentença-team, probática). Esses pipelines,
na Etapa 0, rodam:

```bash
python scripts/converter_autos.py pendentes --workspace "$WORKSPACE"
```

- `VISUAIS_PENDENTES: 0 ...` → seguir normalmente.
- `VISUAIS_PENDENTES: n` (n > 0) → informar ao usuário quantas páginas serão lidas;
  despachar `descritor-visual` com as linhas `LER:` (até ~60 páginas por agente, em
  paralelo acima disso, cada um gravando `$NUMERO-descricoes-visuais-<k>.md`); depois
  `python scripts/converter_autos.py incorporar --completo --workspace "$WORKSPACE"`.
- Linha `INCORPORAR: sim` → só rodar o `incorporar`.
- Se etapas posteriores (linha do tempo, relatório...) já existiam ANTES da incorporação,
  avisar o usuário: elas foram feitas sem o conteúdo visual e podem ser regeneradas.

Os PDFs ficam copiados em `$WORKSPACE/autos-pdf/` na conversão, então a leitura visual
funciona mesmo dias depois. Pipelines que não dependem de prova (embargos, revisão de
minuta, pesquisa) não fazem esta etapa.

## Documentos citados e não lidos (TODOS os pipelines)

Regra: nenhum documento é citado sem ter sido lido. Antes de redigir a peça final (e de
novo sobre ela), o pipeline confere se algum documento gerado cita página ou Id que o
texto e o OCR não cobriram:

```bash
python scripts/converter_autos.py citadas --workspace "$WORKSPACE" --doc <arquivo gerado> [--doc ...]
```

- `CITADAS_PENDENTES: 0` → seguir.
- `CITADAS_PENDENTES: n` → despachar `descritor-visual` com as linhas `LER:` (são poucas
  páginas; pedir TRANSCRIÇÃO INTEGRAL quando forem peças/decisões/atas), gravando
  `$NUMERO-descricoes-visuais-citadas.md`; depois
  `python scripts/converter_autos.py incorporar --workspace "$WORKSPACE"` (sem
  `--completo`: incorpora o que foi lido e informa o que segue não lido).
- O conteúdo lido CONFIRMA, CORRIGE ou CONTRADIZ o que o documento afirmou? Se corrigir
  ou contradizer → regenerar a etapa que o citou com o trecho incorporado anexado
  (máx 1 vez) e avisar o usuário.
- Linha `EXTENSO: Id ...` → documento longo citado como um todo: NÃO ler
  automaticamente; informar ao usuário e ler só se ele pedir.

O Id é mapeado à página pelo carimbo do PJe ("Num. <Id> - Pág. N") presente em cada
página do TXT. Workspace sem triagem visual (TXT de outro conversor) → a checagem
retorna 0 e não bloqueia.

## Retorno Esperado

Retorne APENAS:
- Status (sucesso/erro)
- Caminho do arquivo TXT gerado
- Estatisticas resumidas (paginas, caracteres, reducao %)

NAO inclua:
- Output completo do script
- Conteudo do texto extraido

## Documentacao

Para casos de borda e detalhes tecnicos, consulte:
`references/documentacao-completa.md`
