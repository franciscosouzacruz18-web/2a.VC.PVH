---
name: converter-pdf
description: Conversão auxiliar de PDF para TXT (OCR) e regras de leitura visual pendente e de documentos citados e não lidos. Nos autos do TJRO, a leitura começa sempre pela skill leitura-autos-pdf-pje.
context: fork
agent: general-purpose
allowed-tools: Bash, Read, Write
---

# Converter PDF para Texto

REGRA ABSOLUTA: Execute os scripts existentes. NAO crie codigo novo.

## Autos do TJRO (padrão deste repositório)

A leitura começa pela skill `leitura-autos-pdf-pje` (`mapear_autos.py`, mapa por ID em
`data/gabinete/<CNJ>/`, une autos em partes) e segue com:

```bash
python scripts/converter_autos.py ocr --workspace data/gabinete/<CNJ>
```

OCR por confiança e triagem visual, gravados em `docs/<ID>.txt` e `processo.txt`. As seções
abaixo ("Leitura visual pendente" e "Documentos citados e não lidos") valem para esse workspace.

## `pdf_para_txt.py` (uso restrito)

`.claude/skills/converter-pdf/scripts/pdf_para_txt.py` é o motor do agente
`super-conversor-pdf`. Ele apaga os rodapés "Num. … - Pág." e perde os IDs, por isso não serve de
base para citar documentos dos autos do TJRO. Use só para PDF avulso (laudo, parecer, documento
fora dos autos) quando o usuário pedir.

```bash
python .claude/skills/converter-pdf/scripts/pdf_para_txt.py --input CAMINHO_PDF --output DIRETORIO_SAIDA [--digital]
```

## Leitura visual pendente (antes de pipelines que dependem de prova)

A leitura visual é cara, então NÃO roda na conversão de rotina: fica pendente até um
pipeline que dependa das provas (`/pipeline-probatica`, `/skill-probatica`, `/tribunal-probatico`). Esses pipelines,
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
funciona mesmo dias depois. Pipelines que não dependem de prova (embargos, relatório)
não fazem esta etapa.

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
