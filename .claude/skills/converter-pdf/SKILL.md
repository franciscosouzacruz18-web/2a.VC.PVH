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
python scripts/converter_autos.py incorporar --workspace data/<tipo>/<NUMERO>
```
Insere cada descrição logo após o marcador da página, entre
`[DESCRIÇÃO VISUAL (IA) — pág. global G]` e `[FIM DA DESCRIÇÃO VISUAL]`. Exit 1 se
alguma página sinalizada ficou sem descrição → despachar o descritor só para ela.

**Custo:** a leitura visual consome muito mais que texto (cerca de uma página-imagem
por página). Com muitas páginas sinalizadas, informar o número ao usuário antes de
despachar quando ele não tiver pedido a conversão completa.

**Dependências:** `pdfplumber`; para OCR, Tesseract com `por` e Poppler (`pdftoppm`).
Sem eles o script avisa e manda as páginas escaneadas para leitura visual.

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
