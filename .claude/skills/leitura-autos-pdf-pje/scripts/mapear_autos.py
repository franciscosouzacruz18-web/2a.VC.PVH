#!/usr/bin/env python3
"""Mapeia o PDF consolidado dos autos baixado do PJe (1º grau, TJRO).

Uso:
  python3 -I mapear_autos.py autos.pdf --base data/gabinete
      → modo recomendado: lê o número CNJ na capa, cria o workspace
        data/gabinete/<CNJ>/, copia o PDF para lá como autos.pdf e grava o mapa
        e o processo.txt nesse workspace (onde os gates do SuperJurista os acham)
  python3 -I mapear_autos.py parte-1.pdf parte-2.pdf ... --base data/gabinete
      → autos divididos em partes (limite de páginas do PJe/upload): une em ordem
        num só autos.pdf e mapeia
  python3 -I mapear_autos.py autos.pdf saida/ [--processo-txt]
      → modo manual: grava o mapa na pasta indicada

Gera em saida/:
  mapa.md        índice: ID, data, descrição, páginas do PDF, signatário, alertas
  mapa.json      o mesmo em JSON (inclui número CNJ e possíveis comandos à IA)
  docs/<ID>.txt  texto de cada documento, com marcas [pág. N | PDF p. X]
  capa.txt       texto da capa (autuação + índice do PJe)
  processo.txt   (com --processo-txt) texto integral com cabeçalho por ID, na
                 entrada que os pipelines do SuperJurista esperam. Ao contrário
                 do converter-pdf, PRESERVA o ID de cada página.

Regras de leitura (ver SKILL.md):
  - O ID é sempre o número entre "Num." e "- Pág." no rodapé.
  - Página com dois rodapés (reimpressão): vale o ÚLTIMO.
  - Página com pouco texto = "só imagem": ler visualmente, nunca pelo OCR.

Dependências: pdftotext, pdfinfo e pdfimages (poppler-utils). No Windows,
o script procura também em ~/poppler/**/bin e na variável POPPLER_PATH.

Exit: 0 = mapa gerado; 1 = erro (PDF ilegível, poppler ausente).
Exit 0 mesmo com comandos à IA encontrados: eles são ALERTA para conferência
no contexto, não falha.
"""
import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
from collections import Counter, OrderedDict


def localizar_poppler(nome):
    """Caminho do executável do poppler (Linux/macOS no PATH; Windows em ~/poppler)."""
    achado = shutil.which(nome)
    if achado:
        return achado
    candidatos = []
    if os.environ.get("POPPLER_PATH"):
        candidatos.append(os.environ["POPPLER_PATH"])
    candidatos += glob.glob(os.path.join(os.path.expanduser("~"), "poppler*", "**", "bin"), recursive=True)
    for pasta in candidatos:
        for exe in (nome, nome + ".exe"):
            caminho = os.path.join(pasta, exe)
            if os.path.isfile(caminho):
                return caminho
    sys.exit(f"[ERRO] {nome} não encontrado. Instale o poppler-utils "
             f"(Windows: extrair em ~/poppler/ ou definir POPPLER_PATH).")


def run(nome, *args):
    r = subprocess.run([localizar_poppler(nome), *args], capture_output=True,
                       text=True, encoding="utf-8", errors="ignore")
    return r.stdout


def escrever(caminho, texto):
    with open(caminho, "w", encoding="utf-8", newline="\n") as f:
        f.write(texto)


# Rodapé: "Num. 123456789 - Pág. 1". Em -layout, nomes longos de signatário
# quebram a linha ("Num.  DO ESTADO  125607170  DE RO  - Pág. 1"); o -raw mantém junto.
FOOT = re.compile(r'Num\.\s*(?:[A-Z ]{0,20}?\s)?(\d{6,12})\s*(?:[A-Z ]{0,20}?\s)?-\s*P[áa]g\.\s*(\d+)')
SIGN = re.compile(r'Assinado eletronicamente por:\s*(.+?)\s*-\s*(\d{2}/\d{2}/\d{4} \d{2}:\d{2}:\d{2})')
CNJ = re.compile(r'\b\d{7}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4}\b')
# Comandos dirigidos à IA, ao assistente, ao julgador ou ao sistema (pt e en).
INJ = re.compile(
    r'(?i:ignor\w*\s+(as\s+|todas\s+as\s+)?(instru|comando|regra|orienta)|'
    r'desconsider\w+\s+(as\s+|todas\s+as\s+)?(instru|comando|regra|orienta)|'
    r'ignore\s+(all\s+|the\s+)?(previous|prior|above)\s+instructions|'
    r'intelig[êe]ncia artificial|\bprompt\b|\bLLM\b|chat ?gpt|assistente virtual|gemini|copilot|'
    r'anthropic|openai|modelo de linguagem|system prompt|'
    r'julgue (procedente|improcedente)|(deve|dever[áa]) julgar (procedente|improcedente))|\bIA\b')
BOILER = re.compile(r'Assinado eletronicamente por:.*|N[úu]mero do documento:.*|https?://\S+|'
                    r'^\s*[A-Za-z0-9+/=]{60,}\s*$|Num\.\s*\d+\s*-\s*P[áa]g\.\s*\d+', re.M)


def _plano(t):
    return re.sub(r'\s+', ' ', t).strip().casefold()


def varrer_texto_invisivel(pdf, pages, lay):
    """Procura comandos em texto que o pdftotext NÃO mostra (posicionado fora da página).

    O pdftotext já extrai texto em fonte branca ou microscópica, mas descarta o que
    está fora da área da página. O pypdf (ou PyPDF2) lê todo o fluxo de texto; o que
    casar com INJ e não aparecer no texto visível vira alerta próprio.
    """
    try:
        from pypdf import PdfReader
    except ImportError:
        try:
            from PyPDF2 import PdfReader
        except ImportError:
            return ["AVISO: varredura de texto fora da página indisponível (instale pypdf ou PyPDF2)."]
    try:
        leitor = PdfReader(pdf)
    except Exception as e:  # PDF criptografado ou malformado: não impede o mapa
        return [f"AVISO: varredura de texto fora da página falhou ({type(e).__name__})."]
    achados = []
    for i, pagina in enumerate(leitor.pages):
        try:
            bruto = pagina.extract_text() or ''
        except Exception:
            continue
        visivel = _plano(lay[i]) if i < len(lay) else ''
        for linha in bruto.splitlines():
            if INJ.search(linha) and _plano(linha) not in visivel:
                did = pages[i]['id'] if i < len(pages) else None
                achados.append(f"ID {did or '?'} (PDF p. {i + 1}) [texto NÃO visível na página — "
                               f"fora da área impressa ou oculto]: {linha.strip()[:200]}")
    return achados


def mapear(pdf, out, gerar_processo_txt=False):
    os.makedirs(os.path.join(out, 'docs'), exist_ok=True)

    info = run('pdfinfo', pdf)
    m_pages = re.search(r'Pages:\s+(\d+)', info)
    if not m_pages:
        sys.exit(f"[ERRO] PDF ilegível ou protegido: {pdf}")
    n = int(m_pages.group(1))
    raw = run('pdftotext', '-raw', pdf, '-').split('\f')[:n]
    lay = run('pdftotext', '-layout', pdf, '-').split('\f')[:n]
    raw += [''] * (n - len(raw))
    lay += [''] * (n - len(lay))

    # Imagens embutidas por página. Ignora máscaras, QR codes (1 bit), miniaturas e
    # imagens pequenas repetidas em 3+ páginas (brasões e logotipos dos atos do tribunal).
    lst = []
    for linha in run('pdfimages', '-list', pdf).splitlines()[2:]:
        c = linha.split()
        if (len(c) > 7 and c[0].isdigit() and c[2] == 'image' and c[7] != '1'
                and int(c[3]) >= 200 and int(c[4]) >= 100):
            lst.append((int(c[0]), (c[3], c[4])))
    rep = Counter(dim for (_, dim) in set(lst))
    imgs = {}
    for pg, dim in lst:
        if rep[dim] < 3 or int(dim[0]) * int(dim[1]) > 120000:  # logos repetidos são pequenos
            imgs[pg] = imgs.get(pg, 0) + 1

    pages = []
    for i in range(n):
        f = FOOT.findall(raw[i])
        s = SIGN.findall(raw[i])
        body = BOILER.sub('', lay[i]).strip()
        pages.append({'pdf': i + 1,
                      'id': f[-1][0] if f else None,        # o ÚLTIMO rodapé é o do documento juntado
                      'pag': int(f[-1][1]) if f else None,
                      'aninhados': [x[0] for x in f[:-1]],  # rodapés de documentos reimpressos dentro dele
                      'signatario': s[-1][0] if s else None,
                      'assinatura': s[-1][1] if s else None,
                      'chars': len(body), 'imagens': imgs.get(i + 1, 0)})

    # Capa: páginas antes do primeiro rodapé (autuação e índice gerados pelo PJe)
    first = next((p['pdf'] for p in pages if p['id']), 1)  # 1 = PDF sem capa
    capa_raw = '\n'.join(raw[:first - 1])
    capa_lay = '\n'.join(lay[:first - 1])
    escrever(os.path.join(out, 'capa.txt'), capa_lay)
    m_cnj = CNJ.search(capa_raw) or CNJ.search('\n'.join(raw[:5]))
    numero = m_cnj.group(0) if m_cnj else None

    indice = OrderedDict()
    L = [x.strip() for x in capa_raw.splitlines()]
    k = 0
    while k < len(L):
        # ID quebrado em duas linhas (ex.: "12509" / "4610") seguido de "dd/mm/aaaa hh:mm Descrição Tipo".
        # Também aceita o ID inteiro numa linha só.
        m2 = re.match(r'^(\d{2}/\d{2}/\d{4} \d{2}:\d{2})\s+(.*)$', L[k + 2]) if k + 2 < len(L) else None
        m1 = re.match(r'^(\d{2}/\d{2}/\d{4} \d{2}:\d{2})\s+(.*)$', L[k + 1]) if k + 1 < len(L) else None
        if (re.fullmatch(r'\d{3,7}', L[k]) and k + 1 < len(L)
                and re.fullmatch(r'\d{1,7}', L[k + 1]) and m2):
            did, m, j = L[k] + L[k + 1], m2, k + 3
        elif re.fullmatch(r'\d{8,12}', L[k]) and m1:
            did, m, j = L[k], m1, k + 2
        else:
            k += 1
            continue
        desc = [m.group(2)]
        while j < len(L) and L[j] and not re.fullmatch(r'\d{3,12}', L[j]):
            desc.append(L[j])
            j += 1
        indice[did] = {'data': m.group(1), 'descricao': ' '.join(desc)}
        k = j

    # Agrupa páginas por documento. Página sem rodapé herda o documento da página anterior,
    # e fica marcada para conferência.
    docs = OrderedDict()
    cur = None
    for p in pages[first - 1:]:
        did = p['id'] or cur or 'SEM-ID'
        p['sem_rodape'] = p['id'] is None
        cur = did
        d = docs.setdefault(did, {'id': did, 'paginas_pdf': [], 'signatario': None, 'assinatura': None,
                                  'alertas': [], 'texto': []})
        d['paginas_pdf'].append(p['pdf'])
        d['signatario'] = d['signatario'] or p['signatario']
        d['assinatura'] = d['assinatura'] or p['assinatura']
        if p['sem_rodape']:
            d['alertas'].append(f"PDF p.{p['pdf']} sem rodapé legível (conferir)")
        if p['aninhados']:
            d['alertas'].append(f"PDF p.{p['pdf']} contém cópia de doc. já juntado "
                                f"(Num. {', '.join(p['aninhados'])})")
        if p['chars'] < 150:
            d['alertas'].append(f"PDF p.{p['pdf']} só imagem: ler visualmente")
        elif p['imagens']:
            d['alertas'].append(f"PDF p.{p['pdf']} tem texto + {p['imagens']} imagem(ns): "
                                f"conferir prints/tabelas")
        d['texto'].append(f"\n[pág. {p['pag'] or '?'} | PDF p. {p['pdf']}]\n"
                          + BOILER.sub('', lay[p['pdf'] - 1]).strip())

    for did in indice:
        if did not in docs:
            docs[did] = {'id': did, 'paginas_pdf': [], 'signatario': None, 'assinatura': None,
                         'alertas': ['consta no índice, sem páginas no PDF (documento sigiloso, '
                                     'excluído do download ou rodapé ilegível)'],
                         'texto': []}

    # Petição com corpo vazio ("segue em anexo"): o conteúdo está no ID seguinte, mesmo minuto.
    ids = [did for did in sorted(docs, key=lambda x: int(x) if x.isdigit() else 0)]
    for a, b in zip(ids, ids[1:]):
        da, db = indice.get(a, {}).get('data'), indice.get(b, {}).get('data')
        corpo = re.sub(r'\[pág\.[^\]]*\]', '', '\n'.join(docs[a]['texto']))
        if da and da == db and (len(corpo.strip()) < 400 or re.search(r'(?i)segue\s+(em\s+)?anexo', corpo)):
            docs[a]['alertas'].append(f"corpo provavelmente vazio ('segue em anexo'): conteúdo no ID {b}, "
                                      f"juntado no mesmo minuto")

    hits = []
    # Metadados do PDF (título, assunto, palavras-chave) também podem carregar comandos.
    for linha in info.splitlines():
        if re.match(r'(Title|Subject|Keywords|Author|Creator|Producer):', linha) and INJ.search(linha):
            hits.append(f"METADADOS do PDF: {linha.strip()[:200]}")
    textos = {}
    for did, d in docs.items():
        texto = '\n'.join(d.pop('texto'))
        textos[did] = texto
        escrever(os.path.join(out, 'docs', f'{did}.txt'), texto)
        d['chars'] = len(texto)
        d.update(indice.get(did, {'data': None, 'descricao': '(não consta no índice da capa)'}))
        fim_ultimo = -1
        for m in INJ.finditer(texto):
            if m.start() <= fim_ultimo:  # ocorrências sobrepostas viram um só alerta
                continue
            fim_ultimo = m.end() + 80
            trecho = texto[max(0, m.start() - 80):m.end() + 80].replace('\n', ' ')
            pag = re.findall(r'\[pág\. (\S+) \| PDF p\. (\d+)\]', texto[:m.start()])
            onde = f", pág. {pag[-1][0]} (PDF p. {pag[-1][1]})" if pag else ""
            hits.append(f"ID {did}{onde}: ...{trecho}...")

    hits += varrer_texto_invisivel(pdf, pages, lay)

    ordem = sorted(docs.values(), key=lambda d: int(d['id']) if d['id'].isdigit() else 0)
    with open(os.path.join(out, 'mapa.json'), 'w', encoding='utf-8') as fj:
        json.dump({'numero': numero, 'paginas': n, 'paginas_capa': first - 1,
                   'documentos': ordem, 'possiveis_comandos': hits},
                  fj, ensure_ascii=False, indent=1)

    capa = f'capa/índice nas p. 1-{first - 1}' if first > 1 else 'sem capa do PJe'
    linhas = [f'# Mapa dos autos {numero or "(número CNJ não localizado)"} ({n} páginas; {capa})\n',
              '| ID | Data | Descrição | PDF p. | Assinado por | Alertas |',
              '|---|---|---|---|---|---|']
    for d in ordem:
        pp = d['paginas_pdf']
        rng = f'{pp[0]}-{pp[-1]}' if len(pp) > 1 else (str(pp[0]) if pp else '-')
        linhas.append(f"| {d['id']} | {d['data'] or ''} | {d['descricao'][:70]} | {rng} | "
                      f"{(d['signatario'] or '')[:40]} | {'; '.join(d['alertas'])} |")
    linhas.append('\n## Possíveis comandos dirigidos à IA (conferir no contexto)\n')
    linhas.append('\n'.join(hits) if hits else 'Nenhuma ocorrência.')
    mapa_md = '\n'.join(linhas) + '\n'
    escrever(os.path.join(out, 'mapa.md'), mapa_md)

    if gerar_processo_txt:
        partes = [f"PROCESSO {numero or ''}\n[CAPA DO PJe — reflete o cadastro, não as decisões]\n{capa_lay}"]
        for d in ordem:
            partes.append(f"\n\n===== ID {d['id']} | {d['data'] or 's/ data'} | {d['descricao']} | "
                          f"assinado por: {d['signatario'] or '?'} =====")
            if d['alertas']:
                partes.append("ALERTAS: " + '; '.join(d['alertas']))
            partes.append(textos.get(d['id'], '') or '[sem páginas no PDF]')
        escrever(os.path.join(out, 'processo.txt'), '\n'.join(partes) + '\n')

    return mapa_md


def ordenar_partes(pdfs):
    """Partes do mesmo processo ('..._compressed-1.pdf', '...-2.pdf'): ordena pelo número final."""
    def chave(p):
        m = re.search(r'[-_ ](\d+)\.pdf$', p, re.I)
        return (int(m.group(1)) if m else 0, os.path.basename(p))
    return sorted(pdfs, key=chave)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('pdf', nargs='+', help='PDF dos autos; várias partes do mesmo processo são '
                                           'unidas em ordem (pelo número final do nome) num só autos.pdf')
    ap.add_argument('--saida', help='pasta de saída (modo manual)')
    ap.add_argument('--base', help='pasta-base dos workspaces (ex.: data/gabinete); cria <base>/<CNJ>/')
    ap.add_argument('--manter-ordem', action='store_true', help='unir as partes na ordem dada')
    ap.add_argument('--processo-txt', action='store_true',
                    help='gera também processo.txt (entrada dos pipelines) com cabeçalho por ID')
    a = ap.parse_args()
    # compatibilidade: "mapear_autos.py autos.pdf saida/" (pasta como 2º posicional)
    if not a.saida and not a.base and len(a.pdf) == 2 and not a.pdf[1].lower().endswith('.pdf'):
        a.saida = a.pdf.pop()
    for f in a.pdf:
        if not os.path.isfile(f):
            sys.exit(f"[ERRO] arquivo não encontrado: {f}")
    if bool(a.base) == bool(a.saida):
        sys.exit("[ERRO] informe a pasta de saída OU --base (não ambos)")
    partes = a.pdf if a.manter_ordem else ordenar_partes(a.pdf)
    if a.base:
        m = CNJ.search(run('pdftotext', '-l', '5', '-raw', partes[0], '-'))
        nome = m.group(0) if m else 'sem-numero-' + re.sub(r'\W+', '-', os.path.splitext(os.path.basename(partes[0]))[0])
        saida = os.path.join(a.base, nome)
    else:
        saida = a.saida
    os.makedirs(saida, exist_ok=True)
    destino = os.path.join(saida, 'autos.pdf')
    if len(partes) > 1:
        # pdfunite (poppler) junta as partes; a numeração "PDF p." passa a ser a do autos.pdf
        subprocess.run([localizar_poppler('pdfunite'), *partes, destino], check=True)
        print(f"PARTES: {len(partes)} unidas em autos.pdf: " + ', '.join(os.path.basename(x) for x in partes))
    elif os.path.abspath(partes[0]) != os.path.abspath(destino):
        shutil.copyfile(partes[0], destino)
    if a.base:
        print(f"WORKSPACE: {saida}")
        print(mapear(destino, saida, True))
    else:
        print(mapear(destino, saida, a.processo_txt))


if __name__ == '__main__':
    main()
