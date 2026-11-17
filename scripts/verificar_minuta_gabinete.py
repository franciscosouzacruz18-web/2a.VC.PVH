#!/usr/bin/env python3
"""verificar_minuta_gabinete.py - Gate determinístico de minuta no padrão do gabinete (TJRO).

Faz por script a parte MECÂNICA da revisão de ruídos e vícios (Passada A da skill
revisao-de-minuta-ruidos-e-vicios) e confere cada ID citado contra o mapa dos autos
gerado pela skill leitura-autos-pdf-pje. O que exige juízo (omissão, contradição,
congruência, decisão surpresa) continua com a revisão feita pelo modelo e pelo humano.

Só a MINUTA é conferida: se o arquivo trouxer o separador de entrega (linha "---"),
o que vem depois dele (comentários ao operador) fica fora do gate.

Uso:
  python scripts/verificar_minuta_gabinete.py <minuta.md> [--mapa <mapa.json>] [--final]
      --mapa   confere se cada "ID nnnnnnnnn" citado existe nos autos (mapa.json)
      --final  versão para assinatura: [[PENDENTE: ...]] passa a ser ERRO

Saída: linhas [ERRO] / [ALERTA] com o número da linha e o trecho.
Exit: 0 = sem erros (alertas não bloqueiam); 1 = há erros; 2 = erro de uso.
"""
import argparse
import json
import os
import re
import sys
import unicodedata

UNIDADES = ["zero", "um", "dois", "três", "quatro", "cinco", "seis", "sete", "oito", "nove",
            "dez", "onze", "doze", "treze", "quatorze", "quinze", "dezesseis", "dezessete",
            "dezoito", "dezenove"]
DEZENAS = ["", "", "vinte", "trinta", "quarenta", "cinquenta", "sessenta", "setenta",
           "oitenta", "noventa"]
CENTENAS = ["", "cento", "duzentos", "trezentos", "quatrocentos", "quinhentos", "seiscentos",
            "setecentos", "oitocentos", "novecentos"]


def extenso(n):
    """Número por extenso (0 a 999), como se escreve em prazos: 15 (quinze) dias."""
    if n < 20:
        return UNIDADES[n]
    if n < 100:
        d, u = divmod(n, 10)
        return DEZENAS[d] + (f" e {UNIDADES[u]}" if u else "")
    if n == 100:
        return "cem"
    c, r = divmod(n, 100)
    return CENTENAS[c] + (f" e {extenso(r)}" if r else "")


def norm(s):
    s = unicodedata.normalize("NFD", s)
    return "".join(c for c in s if unicodedata.category(c) != "Mn").casefold()


# (regex sobre a linha normalizada, mensagem, nível)
REGRAS = [
    # Comentários e bastidores da IA
    (r"peco seu retorno|aguardo (seu|o seu) (retorno|feedback)|se preferir|posso (ajustar|redigir|incluir|elaborar)"
     r"|^sugestao:|^nota:|^observacao:|aqui esta (a|o) |segue (a|abaixo a) minuta|como (uma )?ia\b"
     r"|como modelo de linguagem|premissa (maior|menor)|^parte [12] ?[-–]|\bitem 2\.\d|subsuncao e individualizacao",
     "comentário ou bastidor de IA no corpo da minuta", "ERRO"),
    # Marcadores e variáveis de modelo
    (r"\[inserir|\[nome|\{[a-z_ ]+\}|\bx{3,}\b|_{4,}|\bdoc\. x\b|\bfulan[oa]\b|\bbeltran[oa]\b|\bsicran[oa]\b",
     "marcador ou variável de modelo", "ERRO"),
    # Artefatos de cópia do PJe
    (r"num\.\s*\d{6,12}\s*-\s*pag\.|assinado eletronicamente por:|numero do documento:\s*\d|https?://\S*pje"
     r"|scanned with camscanner|consultadocumento",
     "artefato de cópia do PJe (rodapé, assinatura, URL)", "ERRO"),
    # Fórmulas vedadas pelo gabinete
    (r"vistos,? etc|mero aborrecimento|industria do dano moral|meros dissabores",
     "fórmula vedada pelo padrão do gabinete", "ERRO"),
    (r"(juiz|julgador|magistrado)[^.]{0,40}nao (esta|e) obrigad[oa] a (responder|rebater|enfrentar|analisar)",
     "fórmula genérica de dispensa de fundamentação (art. 489, § 1º, IV, do CPC)", "ERRO"),
    # Restos do perfil federal do SuperJurista
    (r"juiz(a)? federal|justica federal|secao judiciaria|\btrf ?\d\b|juizado especial federal",
     "resto de modelo federal (o ato é do TJRO)", "ERRO"),
    # Linguagem
    (r"\s[,;:](\s|$)|\bart \.\s|\d \.\d{3}", "espaço antes de pontuação (artefato de cópia)", "ALERTA"),
]
RE_LISTA = re.compile(r"^\s*([-*•▪◦]\s+|\d+[.)]\s+|#{1,6}\s|>\s?|\|)")
RE_ALINEA = re.compile(r"^\s*[a-z]\)\s")
RE_ID = re.compile(r"\bI[Dd]\.?\s*(?:n[º°o]\.?\s*)?(\d{6,12})")
RE_PRAZO = re.compile(r"\b(\d{1,3})\s*(\(([^)]*)\))?\s*(dias?|horas?|meses|m[êe]s|anos?)\b", re.I)
RE_PENDENTE = re.compile(r"\[\[PENDENTE[^\]]*\]\]")
ABERTURAS = ("despacho", "decisao", "sentenca", "poder judiciario")


def separar_minuta(texto):
    """Minuta = tudo antes da primeira linha que é só '---' (separador de entrega)."""
    linhas = texto.splitlines()
    for i, l in enumerate(linhas):
        if l.strip() in ("---", "***", "___"):
            return linhas[:i], True
    return linhas, False


def verificar(caminho, mapa=None, final=False):
    texto = open(caminho, encoding="utf-8").read()
    linhas, tem_sep = separar_minuta(texto)
    erros, alertas = [], []

    def add(nivel, n, msg, trecho=""):
        trecho = trecho.strip()
        item = f"linha {n}: {msg}" + (f" — \"{trecho[:90]}\"" if trecho else "")
        (erros if nivel == "ERRO" else alertas).append(item)

    ids_mapa = None
    if mapa:
        dados = json.load(open(mapa, encoding="utf-8"))
        ids_mapa = {str(d["id"]) for d in dados.get("documentos", [])}

    for n, linha in enumerate(linhas, 1):
        if not linha.strip():
            continue
        ln = norm(linha)
        for regex, msg, nivel in REGRAS:
            if re.search(regex, ln.strip()):
                add(nivel, n, msg, linha)
        if RE_LISTA.match(linha) and not RE_ALINEA.match(linha):
            add("ERRO", n, "lista, título Markdown ou tabela no corpo (o padrão é prosa)", linha)
        if linha.count("**") % 2:
            add("ALERTA", n, "negrito (**) aberto e não fechado na linha", linha)
        for m in RE_PENDENTE.finditer(linha):
            add("ERRO" if final else "ALERTA", n,
                "marcador pendente (remover antes da assinatura)", m.group(0))
        for m in RE_PRAZO.finditer(linha):
            num, ext = int(m.group(1)), m.group(3)
            unidade = m.group(4).lower()
            # só prazos ("15 dias", "5 (cinco) dias"); datas e valores não passam aqui
            if ext is None:
                if unidade.startswith("dia") and not re.search(r"art\.?\s*$|§\s*$", linha[:m.start()]):
                    add("ALERTA", n, f"prazo sem extenso — use \"{num} ({extenso(num)}) {unidade}\"",
                        m.group(0))
            elif num <= 999 and norm(ext.strip()) != norm(extenso(num)):
                add("ERRO", n, f"numeral e extenso divergentes — {num} é \"{extenso(num)}\"", m.group(0))
        if ids_mapa is not None:
            for m in RE_ID.finditer(linha):
                if m.group(1) not in ids_mapa:
                    add("ERRO", n, f"ID {m.group(1)} não existe no mapa dos autos", linha)

    corpo = [l for l in linhas if l.strip()]
    if not corpo:
        erros.append("minuta vazia")
    else:
        primeira = norm(corpo[0]).strip("*_ ")
        if not primeira.startswith(ABERTURAS):
            erros.append(f"linha 1: o ato deve abrir com DESPACHO, DECISÃO, SENTENÇA ou o cabeçalho "
                         f"da vara — \"{corpo[0].strip()[:60]}\"")
        cauda = norm("\n".join(corpo[-6:]))
        if "porto velho/ro, data da assinatura eletronica." not in cauda:
            erros.append("fecho: falta \"Porto Velho/RO, data da assinatura eletrônica.\"")
        if not re.search(r"ju[ií]z(a|\(a\))? de direito\W*$", cauda.strip()):
            erros.append("fecho: o ato deve terminar com o nome do juiz seguido de \"Juiz de Direito\"")
        tudo = norm("\n".join(corpo))
        if re.search(r"intime-se pessoalmente|oficie-se|intimacao pessoal|intime-se o perito"
                     r"|intimem-se as testemunhas", tudo) and "sirva a presente" not in tudo:
            alertas.append("há intimação pessoal ou ofício sem \"SIRVA A PRESENTE COMO MANDADO/OFÍCIO\"")

    print(f"[INICIO] {os.path.basename(caminho)} -> {len(linhas)} linha(s) de minuta"
          + (" (comentários após o separador --- ficaram fora do gate)" if tem_sep else ""))
    if ids_mapa is None:
        print("[AVISO] sem --mapa: os IDs citados NÃO foram conferidos contra os autos")
    for e in erros:
        print(f"[ERRO] {e}")
    for a in alertas:
        print(f"[ALERTA] {a}")
    print(f"[FIM] {len(erros)} erro(s), {len(alertas)} alerta(s)")
    return 1 if erros else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("minuta")
    ap.add_argument("--mapa", help="mapa.json gerado por mapear_autos.py")
    ap.add_argument("--final", action="store_true", help="versão para assinatura: pendências viram erro")
    a = ap.parse_args()
    if not os.path.isfile(a.minuta):
        print(f"[ERRO] minuta inexistente: {a.minuta}")
        sys.exit(2)
    if a.mapa and not os.path.isfile(a.mapa):
        print(f"[ERRO] mapa inexistente: {a.mapa}")
        sys.exit(2)
    sys.exit(verificar(a.minuta, a.mapa, a.final))


if __name__ == "__main__":
    main()
