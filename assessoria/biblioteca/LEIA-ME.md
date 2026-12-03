# Biblioteca do Especialista

Arquivos a subir na Biblioteca do Especialista "Gabinete 2ª Vara Cível PVH" no AssessorIA:

| Arquivo | Origem no repositório | Para quê |
|---|---|---|
| `protocolo-jurisprudencia.md` | `assessoria/biblioteca/` | Detalhe do item 5 do Especialista |
| `guia-de-estilo.md` | `assessoria/biblioteca/` | Forma e linguagem dos atos |
| `lei-3896-2016-custas-tjro.md` | `docs/gabinete/` | Custas do TJRO (texto compilado até a Lei 6.263/2025, com trechos revogados marcados) |
| `precedentes-conferidos/*.md` | `assessoria/biblioteca/precedentes-conferidos/` e `docs/gabinete/precedentes-conferidos/` | Fichas de precedentes já conferidos pelo gabinete (pasta ainda vazia; use o `MODELO.md`) |
| Modelos-chave, se não estiverem no Módulo Gabinete | Drive do gabinete | Por exemplo, o tópico de ato atentatório e litigância de má-fé do processo 7058851-47.2025 |

O `montar_pacote.py` (em `assessoria/`) já copia esses arquivos para `assessoria/dist/biblioteca/`.

Não vão para a Biblioteca:

- `docs/gabinete/calendario-forense-tjro.json`: no AssessorIA, prazos usam o calendário oficial do
  TJRO pela ferramenta de cálculo de prazo. O JSON continua servindo ao `scripts/prazos.py` do Claude
  Code e pode ser anexado à conversa, como conferência, se a ferramenta oficial estiver fora do ar.
- autos, minutas e dados de processos concretos.
