# SuperJurista — Gabinete da 2ª Vara Cível de Porto Velho (TJRO)

Assistente de inteligência aumentada para o gabinete da 2ª Vara Cível de Porto Velho, construído
sobre o SuperJurista de George Marmelstein (licença MIT, ver `ORIGEM.md` e `LICENSE`). Ele lê os
autos, organiza as pendências e ajuda a redigir e revisar minutas no padrão do gabinete. Não
substitui o magistrado: toda minuta é proposta, revisada e ajustada antes da assinatura.

As regras completas estão no `CLAUDE.md`, seção "Perfil de Trabalho Ativo".

## Fluxo de trabalho

1. Envie o PDF consolidado dos autos baixado do PJe. Acima de 100 páginas, ponha o PDF no Google
   Drive e indique o nome ou o link, ou envie em partes de até 100 páginas. O assistente não acessa
   o PJe nem o navegador.
2. A skill `leitura-autos-pdf-pje` cria `data/gabinete/<número CNJ>/` com o mapa dos documentos por
   ID, o texto de cada documento, o OCR por confiança e o alerta de comandos dirigidos à IA.
3. Peça a tarefa: triagem (`triagem-processual-pje`), saneadora (`minuta-decisao-saneadora`),
   relatório (`relatorio-padrao-sentenca-saneador`), fundamentação tópico a tópico
   (`fundamentacao-de-sentenca`) ou revisão antes da assinatura (`revisao-de-minuta-ruidos-e-vicios`).
4. Toda minuta passa pelo gate `scripts/verificar_minuta_gabinete.py`, que confere ruídos, prazos,
   se cada ID citado existe nos autos e, com `--pedidos`, se cada item da matriz de pedidos
   (`scripts/pedidos.py`) foi respondido; também alerta risco de cerceamento de defesa e condenação
   coletiva de litisconsortes em custas ou honorários. O fecho não é conferido (o PJe o insere).
5. Prazos em dias úteis: `scripts/prazos.py`, com o calendário de `docs/gabinete/calendario-forense-tjro.json`.
6. Respostas da IA podem ser publicadas como Google Doc na pasta "SuperJurista - Respostas da IA"
   (skill `publicar-google-docs`).

A pasta `data/gabinete/` não vai para o git, porque contém dados pessoais das partes. A base de
conhecimento do gabinete (Lei estadual 3.896/2016, calendário forense e precedentes conferidos)
fica em `docs/gabinete/`.

## Versão para o AssessorIA

A pasta `assessoria/` traz a versão paralela para o AssessorIA, o sistema de IA do TJRO: Especialista,
9 habilidades, Biblioteca e o recurso de conferências para o `executar_codigo`. Lá os autos vêm do PJe,
a jurisprudência das ferramentas oficiais (sob protocolo) e os prazos do calendário oficial. Instalação,
equivalências e o roteiro do piloto estão em `assessoria/README.md`. A versão para o Claude Code,
descrita acima, não muda.

## Apoio opcional (estudo, nunca texto de minuta)

| Recurso | Para quê |
|---------|----------|
| `analise-probatoria`, `analisador-erro-medico` | Checklists por tipo de prova; responsabilidade médica |
| `/pipeline-probatica`, `/skill-probatica`, `/tribunal-probatico` | Análise probatória aprofundada (Pearl, Haack, FBD; analistas por tipo de prova; debate adversarial) |
| `/relatar-processo` | Linha do tempo e relatório no método Marmelstein |
| `/pipeline-embargos` | Análise e decisão de embargos de declaração (padrão federal, a adaptar) |
| `/planejamento-epistemico` | Pesquisa planejada na web e em diretórios locais, só a pedido |
| Agentes `analisador-marmelstein`, `fundamentador-marmelstein`, `analisador-hootly`, `redator-minuta-robustecida`, `triador-processual`, `super-conversor-pdf` | Chamados na conversa quando o usuário pedir |

## Pré-requisitos

1. **Claude Code**.
2. **Python 3.8 ou superior**, com as bibliotecas:
   ```
   pip install pdfplumber PyPDF2 pdf2image pytesseract pypdf
   ```
3. **Tesseract OCR** com o idioma português (`por`).
4. **Poppler** (`pdftotext`, `pdfinfo`, `pdfimages`, `pdftoppm`). No Windows, extraia para `~/poppler/`.
