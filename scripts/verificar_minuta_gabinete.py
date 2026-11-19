#!/usr/bin/env python3
"""verificar_minuta_gabinete.py - Gate determinístico de minuta no padrão do gabinete (TJRO).

Faz por script a parte MECÂNICA da revisão de ruídos e vícios (Passada A da skill
revisao-de-minuta-ruidos-e-vicios) e confere cada ID citado contra o mapa dos autos
gerado pela skill leitura-autos-pdf-pje. O que exige juízo (omissão, contradição,
congruência, decisão surpresa) continua com a revisão feita pelo modelo e pelo humano.

Só a MINUTA é conferida: se o arquivo trouxer o separador de entrega (linha "---"),
o que vem depois dele (comentários ao operador) fica fora do gate.

O fecho (local, data, nome e cargo do magistrado) não é conferido: o módulo do PJe o insere
automaticamente ao lançar a minuta.

Alertas de juízo (não bloqueiam, mas devem ser respondidos antes de entregar):
  - cerceamento: a minuta indefere provas e, em outro ponto, conclui por falta de prova;
  - sucumbência: condenação coletiva "dos requeridos" em custas/honorários (art. 87 do CPC).

Uso:
  python scripts/verificar_minuta_gabinete.py <minuta.md> [--mapa <mapa.json>] [--pedidos <json>] [--final]
      --mapa     confere se cada "ID nnnnnnnnn" citado existe nos autos (mapa.json)
      --pedidos  confere a matriz <CNJ>-pedidos.json (scripts/pedidos.py) contra a minuta
      --final    versão para assinatura: [[PENDENTE: ...]] e itens pendentes da matriz passam a ser ERRO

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


# Cerceamento de defesa: prova indeferida × pedido rejeitado por falta de prova (arts. 370 e 373 do CPC)
RE_INDEFERE_PROVA = re.compile(
    r"(indefiro|indeferid[oa]s?|dispenso|desnecessari[oa]s?|irrelevante)[^.]{0,160}"
    r"(prova|depoiment|testemunh|oitiva|pericia|inspecao|exibicao)"
    r"|(prova|depoiment|testemunh|oitiva|pericia)[^.]{0,80}(indeferid|desnecessari|dispensavel|irrelevante)")
RE_FALTA_PROVA = re.compile(
    r"nao (ficou |restou |foi |esta |estao |foram )?(demonstrad|comprovad|provad)"
    r"|(ausen(te|cia)|falta|carencia|insuficien(te|cia)|mingua) (de |da |do )?(prova|demonstracao|comprovacao)"
    r"|sem prova (do|da|de)|nao ha (nos autos )?(prova|comprovante|documento|recibo)"
    r"|nao se desincumbiu|onus (que )?(lhe|ao autor|a parte autora) (cabia|competia)[^.]{0,40}nao"
    r"|prova segura|nao (se )?comprovou|nao comprovaram|nao demonstrou|nao demonstraram")

# Sucumbência entre litisconsortes (art. 87 do CPC)
RE_INICIO_DISPOSITIVO = re.compile(r"^\W*(dispositivo|diante do exposto|ante o exposto|isso posto|pelo exposto)")
RE_CONDENA_COLETIVO = re.compile(
    r"conden\w*[^.]{0,40}\b(os|as) (requerid[oa]s|reus|res|executad[oa]s|embargad[oa]s|demandad[oa]s)\b"
    r"[^.]{0,120}(custas|honorario|despesas)"
    r"|\b(os|as) (requerid[oa]s|reus|res|executad[oa]s|embargad[oa]s) (ao|a|no) pagamento"
    r"|(custas|honorario)[^.]{0,80}\b(dos|das|aos|as|pelos|pelas) (requerid[oa]s|reus|res)\b"
    r"|(patrono|advogad[oa]|procurador)e?s? d(os|as) (requerid[oa]s|reus|res)\b")
RE_REJEITA_EM_FACE = re.compile(
    r"(rejeito|julgo improcedente|improcedente|extingo|exclu\w*)[^.]{0,120}em (face|desfavor|relacao) "
    r"(d[oa]s? )?(requerid[oa]|reu|re)\b ([a-z]+)")


def alertas_cerceamento(linhas):
    indef = [(n, l) for n, l in enumerate(linhas, 1) if RE_INDEFERE_PROVA.search(norm(l))]
    falta = [(n, l) for n, l in enumerate(linhas, 1) if RE_FALTA_PROVA.search(norm(l))]
    if not indef or not falta:
        return []
    li = ", ".join(str(n) for n, _ in indef[:6])
    lf = ", ".join(str(n) for n, _ in falta[:15]) + (" ..." if len(falta) > 15 else "")
    return [f"cerceamento de defesa: a minuta indefere provas (linha(s) {li}) e conclui por falta de prova "
            f"em outro(s) ponto(s) (linha(s) {lf}). Para cada conclusão desfavorável a quem pediu a prova "
            f"indeferida, confira se essa prova poderia suprir o ponto; se puder, fundamente pela "
            f"interpretação do contrato, pela necessidade de documento (art. 443, II, do CPC) ou explique "
            f"por que a prova indeferida não supriria a falta — primeira ocorrência: "
            f"\"{falta[0][1].strip()[:90]}\""]


def alertas_sucumbencia(linhas):
    out, no_disp, rejeitados = [], False, set()
    for n, l in enumerate(linhas, 1):
        ln = norm(l).strip(" *_")
        if RE_INICIO_DISPOSITIVO.match(ln):
            no_disp = True
        for m in RE_REJEITA_EM_FACE.finditer(ln):
            rejeitados.add(m.group(5))
        if no_disp and RE_CONDENA_COLETIVO.search(ln):
            msg = (f"linha {n}: condenação coletiva em custas/honorários ou referência genérica ao "
                   f"advogado do polo — confira o resultado de cada litisconsorte (art. 87 do CPC): "
                   f"quem venceu integralmente não paga; honorários só a quem tem advogado constituído; "
                   f"vedada a compensação (art. 85, § 14)")
            if rejeitados:
                msg += (" — ATENÇÃO: a minuta rejeita pedido(s) em face de requerido(s) específico(s) ("
                        + ", ".join(sorted(rejeitados)) + ")")
            out.append(msg + f" — \"{l.strip()[:90]}\"")
    return out


def separar_minuta(texto):
    """Minuta = tudo antes da primeira linha que é só '---' (separador de entrega)."""
    linhas = texto.splitlines()
    for i, l in enumerate(linhas):
        if l.strip() in ("---", "***", "___"):
            return linhas[:i], True
    return linhas, False


def carregar_pedidos_mod():
    """Importa scripts/pedidos.py pelo caminho (funciona também com python -I)."""
    import importlib.util
    caminho = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pedidos.py")
    spec = importlib.util.spec_from_file_location("pedidos_gabinete", caminho)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def verificar(caminho, mapa=None, final=False, pedidos=None):
    texto = open(caminho, encoding="utf-8").read()
    linhas, tem_sep = separar_minuta(texto)
    erros, alertas = [], []
    if pedidos:
        mod = carregar_pedidos_mod()
        e_p, a_p = mod.verificar(json.load(open(pedidos, encoding="utf-8")), "\n".join(linhas), final)
        erros.extend(f"matriz de pedidos: {e}" for e in e_p)
        alertas.extend(f"matriz de pedidos: {a}" for a in a_p)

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
        # Fecho (local, data, nome e cargo do magistrado) NÃO é conferido: o módulo do PJe o
        # acrescenta automaticamente ao lançar a minuta.
        tudo = norm("\n".join(corpo))
        alertas.extend(alertas_cerceamento(linhas))
        alertas.extend(alertas_sucumbencia(linhas))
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
    ap.add_argument("--pedidos", help="<CNJ>-pedidos.json (scripts/pedidos.py): confere se a minuta responde a cada item")
    a = ap.parse_args()
    if not os.path.isfile(a.minuta):
        print(f"[ERRO] minuta inexistente: {a.minuta}")
        sys.exit(2)
    for rotulo, arq in (("mapa", a.mapa), ("matriz de pedidos", a.pedidos)):
        if arq and not os.path.isfile(arq):
            print(f"[ERRO] {rotulo} inexistente: {arq}")
            sys.exit(2)
    sys.exit(verificar(a.minuta, a.mapa, a.final, a.pedidos))


if __name__ == "__main__":
    main()
