#!/usr/bin/env python3
"""verificacoes_gabinete.py - Conferências determinísticas do gabinete para o executar_codigo do AssessorIA.

Versão AUTOCONTIDA (um só arquivo, só biblioteca padrão, sem disco e sem rede) de três scripts do
repositório, que continuam valendo no Claude Code:

  scripts/verificar_minuta_gabinete.py  -> verificar_minuta()
  scripts/pedidos.py                    -> nova_matriz(), adicionar(), marcar(), listar(), verificar_matriz()
  scripts/verificar_citacoes.py         -> verificar_citacoes()

No AssessorIA não há workspace em disco: em vez de mapa.json, processo.txt e <CNJ>-pedidos.json,
as funções recebem os dados como valores Python (texto da minuta, lista de IDs do índice do PJe,
lista de IDs lidos na conversa, matriz de pedidos como dict, textos das fontes como dict).

Uso no executar_codigo (cole o conteúdo deste arquivo e, no fim, a chamada):

    r = verificar_minuta(
        MINUTA,                       # str: texto da minuta (o que vier depois de uma linha "---" fica fora)
        ids_autos=[...],              # IDs do índice do processo_pje (confere se o ID citado existe)
        ids_lidos=[...],              # IDs cujo texto foi lido NESTA conversa (documento citado = documento lido)
        matriz=MATRIZ,                # dict da matriz de pedidos (ou None)
        final=False,                  # True na versão para assinatura: [[PENDENTE]] e itens pendentes viram ERRO
    )
    print(r["relatorio"])

    c = verificar_citacoes(MINUTA, {"ID 139947697": TEXTO_DO_DOC, "STJ, REsp ...": EMENTA})
    print(c["relatorio"])

Saída: dict com "erros", "alertas", "relatorio" (texto pronto para mostrar) e "ok" (sem erros).
Alertas não bloqueiam, mas cada um deve ser respondido ao usuário antes da entrega.

Teste local (fora do AssessorIA):
    python assessoria/recursos/verificacoes_gabinete.py minuta.md [--ids ids.txt] [--lidos lidos.txt]
        [--matriz matriz.json] [--fonte rotulo=arquivo.txt ...] [--final]
"""
import copy
import datetime as dt
import json
import re
import unicodedata

# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------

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
    """Sem acentos e em caixa baixa (para comparar sem depender de grafia)."""
    s = unicodedata.normalize("NFD", s)
    return "".join(c for c in s if unicodedata.category(c) != "Mn").casefold()


def norm_espacos(s):
    return re.sub(r"\s+", " ", norm(s)).strip()


def _so_digitos(x):
    return re.sub(r"\D", "", str(x))


def _relatorio(titulo, erros, alertas, avisos=()):
    linhas = [f"[INICIO] {titulo}"]
    linhas += [f"[AVISO] {a}" for a in avisos]
    linhas += [f"[ERRO] {e}" for e in erros]
    linhas += [f"[ALERTA] {a}" for a in alertas]
    linhas.append(f"[FIM] {len(erros)} erro(s), {len(alertas)} alerta(s)")
    return "\n".join(linhas)


# ---------------------------------------------------------------------------
# Matriz de pedidos (controle de omissão: art. 489, § 1º, IV, e art. 1.022, II, do CPC)
# ---------------------------------------------------------------------------

TIPOS = ("pedido", "preliminar", "prejudicial", "prova", "processual", "acessorio")
STATUS = ("pendente", "acolhido", "parcial", "rejeitado", "prejudicado", "postergado", "fora")


def nova_matriz(processo):
    """Matriz vazia. Guarde o dict devolvido (na conversa, no Estúdio ou em arquivo) e repasse-o."""
    return {"processo": processo, "criado_em": dt.date.today().isoformat(), "itens": []}


def adicionar(matriz, descricao, tipo="pedido", parte="", origem="", chaves="", id=None):
    """Inclui um item pendente. chaves: palavras (separadas por vírgula) que aparecerão na minuta
    quando o item for respondido. Devolve a matriz atualizada (cópia)."""
    if tipo not in TIPOS:
        raise ValueError(f"tipo inválido: {tipo} (use {', '.join(TIPOS)})")
    m = copy.deepcopy(matriz)
    ids = {i["id"] for i in m["itens"]}
    novo = id or f"P{len(m['itens']) + 1}"
    while novo in ids and not id:
        novo = f"P{int(novo[1:]) + 1}"
    if novo in ids:
        raise ValueError(f"id já existe: {novo}")
    if isinstance(chaves, str):
        chaves = [c.strip() for c in chaves.split(",") if c.strip()]
    m["itens"].append({"id": novo, "tipo": tipo, "parte": parte, "descricao": descricao,
                       "origem": origem, "chaves": list(chaves), "status": "pendente",
                       "onde": "", "obs": ""})
    m["atualizado_em"] = dt.date.today().isoformat()
    return m


def marcar(matriz, id, status, onde="", obs=""):
    """Registra a decisão de um item (acolhido, parcial, rejeitado, prejudicado, postergado, fora)."""
    if status not in STATUS:
        raise ValueError(f"status inválido: {status} (use {', '.join(STATUS)})")
    m = copy.deepcopy(matriz)
    for it in m["itens"]:
        if it["id"] == id:
            it["status"] = status
            it["onde"] = onde or it.get("onde", "")
            if obs:
                it["obs"] = obs
            m["atualizado_em"] = dt.date.today().isoformat()
            return m
    raise KeyError(f"id inexistente: {id}")


def listar(matriz):
    linhas = [f"Matriz de pedidos — {matriz.get('processo', '?')} ({len(matriz['itens'])} item(ns))"]
    for it in matriz["itens"]:
        linhas.append(f"{it['id']:>4} [{it['status']:<11}] {it['tipo']:<11} {it.get('parte') or '-':<14} "
                      f"{it['descricao'][:80]}" + (f"  → {it['onde']}" if it.get("onde") else ""))
    linhas.append(f"Pendentes: {sum(1 for i in matriz['itens'] if i['status'] == 'pendente')}")
    return "\n".join(linhas)


def _chaves_do(item):
    ch = [c.strip() for c in item.get("chaves", []) if c.strip()]
    return ch or [item["descricao"]]


def verificar_matriz(matriz, texto_minuta, final=False):
    """Devolve (erros, alertas): item pendente (erro só no final), item 'fora' (alerta de omissão)
    e item decidido sem nenhuma chave na minuta (erro)."""
    texto = norm_espacos(texto_minuta)
    erros, alertas = [], []
    for it in matriz.get("itens", []):
        rot = f"{it['id']} ({it.get('tipo', 'pedido')}, {it.get('parte') or 's/ parte'}): {it['descricao'][:70]}"
        st = it.get("status", "pendente")
        if st == "pendente":
            (erros if final else alertas).append(f"item da matriz ainda pendente — {rot}")
            continue
        if st == "fora":
            alertas.append(f"item deixado de lado por ordem do operador (risco de omissão, art. 1.022, II, "
                           f"do CPC) — {rot}")
            continue
        if not [c for c in _chaves_do(it) if norm_espacos(c) in texto]:
            erros.append(f"item marcado como '{st}', mas nenhuma chave aparece na minuta "
                         f"({', '.join(_chaves_do(it))}) — {rot}")
    return erros, alertas


# ---------------------------------------------------------------------------
# Gate da minuta (parte mecânica da revisão de ruídos e vícios)
# ---------------------------------------------------------------------------

# (regex sobre a linha normalizada, mensagem, nível) — mesmas regras de scripts/verificar_minuta_gabinete.py
REGRAS = [
    (r"peco seu retorno|aguardo (seu|o seu) (retorno|feedback)|se preferir|posso (ajustar|redigir|incluir|elaborar)"
     r"|^sugestao:|^nota:|^observacao:|aqui esta (a|o) |segue (a|abaixo a) minuta|como (uma )?ia\b"
     r"|como modelo de linguagem|premissa (maior|menor)|^parte [12] ?[-–]|\bitem 2\.\d|subsuncao e individualizacao",
     "comentário ou bastidor de IA no corpo da minuta", "ERRO"),
    (r"\[inserir|\[nome|\{[a-z_ ]+\}|\bx{3,}\b|_{4,}|\bdoc\. x\b|\bfulan[oa]\b|\bbeltran[oa]\b|\bsicran[oa]\b",
     "marcador ou variável de modelo", "ERRO"),
    (r"num\.\s*\d{6,12}\s*-\s*pag\.|assinado eletronicamente por:|numero do documento:\s*\d|https?://\S*pje"
     r"|scanned with camscanner|consultadocumento",
     "artefato de cópia do PJe (rodapé, assinatura, URL)", "ERRO"),
    (r"vistos,? etc|mero aborrecimento|industria do dano moral|meros dissabores",
     "fórmula vedada pelo padrão do gabinete", "ERRO"),
    (r"(juiz|julgador|magistrado)[^.]{0,40}nao (esta|e) obrigad[oa] a (responder|rebater|enfrentar|analisar)",
     "fórmula genérica de dispensa de fundamentação (art. 489, § 1º, IV, do CPC)", "ERRO"),
    (r"juiz(a)? federal|justica federal|secao judiciaria|\btrf ?\d\b|juizado especial federal",
     "resto de modelo federal (o ato é do TJRO)", "ERRO"),
    (r"\s[,;:](\s|$)|\bart \.\s|\d \.\d{3}", "espaço antes de pontuação (artefato de cópia)", "ALERTA"),
]
RE_LISTA = re.compile(r"^\s*([-*•▪◦]\s+|\d+[.)]\s+|#{1,6}\s|>\s?|\|)")
RE_ALINEA = re.compile(r"^\s*[a-z]\)\s")
RE_ID = re.compile(r"\bI[Dd]\.?\s*(?:n[º°o]\.?\s*)?(\d{6,12})")
RE_PRAZO = re.compile(r"\b(\d{1,3})\s*(\(([^)]*)\))?\s*(dias?|horas?|meses|m[êe]s|anos?)\b", re.I)
RE_PENDENTE = re.compile(r"\[\[PENDENTE[^\]]*\]\]")
ABERTURAS = ("despacho", "decisao", "sentenca", "poder judiciario")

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


def _alertas_cerceamento(linhas):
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


def _alertas_sucumbencia(linhas):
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


def verificar_minuta(minuta, ids_autos=None, ids_lidos=None, matriz=None, final=False, titulo="minuta"):
    """Gate da minuta. ids_autos: IDs do índice do processo (None = não confere existência).
    ids_lidos: IDs cujo texto foi efetivamente lido nesta conversa (None = não confere leitura)."""
    linhas, tem_sep = separar_minuta(minuta)
    erros, alertas, avisos = [], [], []
    if matriz:
        e_p, a_p = verificar_matriz(matriz, "\n".join(linhas), final)
        erros.extend(f"matriz de pedidos: {e}" for e in e_p)
        alertas.extend(f"matriz de pedidos: {a}" for a in a_p)

    def add(nivel, n, msg, trecho=""):
        trecho = trecho.strip()
        item = f"linha {n}: {msg}" + (f" — \"{trecho[:90]}\"" if trecho else "")
        (erros if nivel == "ERRO" else alertas).append(item)

    autos = {_so_digitos(i) for i in ids_autos} if ids_autos is not None else None
    lidos = {_so_digitos(i) for i in ids_lidos} if ids_lidos is not None else None
    citados_nao_lidos = {}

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
            add("ERRO" if final else "ALERTA", n, "marcador pendente (remover antes da assinatura)", m.group(0))
        for m in RE_PRAZO.finditer(linha):
            num, ext = int(m.group(1)), m.group(3)
            unidade = m.group(4).lower()
            if ext is None:
                if unidade.startswith("dia") and not re.search(r"art\.?\s*$|§\s*$", linha[:m.start()]):
                    add("ALERTA", n, f"prazo sem extenso — use \"{num} ({extenso(num)}) {unidade}\"", m.group(0))
            elif num <= 999 and norm(ext.strip()) != norm(extenso(num)):
                add("ERRO", n, f"numeral e extenso divergentes — {num} é \"{extenso(num)}\"", m.group(0))
        for m in RE_ID.finditer(linha):
            ident = m.group(1)
            if autos is not None and ident not in autos:
                add("ERRO", n, f"ID {ident} não existe no índice dos autos", linha)
            elif lidos is not None and ident not in lidos:
                citados_nao_lidos.setdefault(ident, n)

    for ident, n in citados_nao_lidos.items():
        erros.append(f"linha {n}: ID {ident} citado, mas o texto dele não foi lido nesta conversa "
                     f"(documento citado é documento lido: leia pelo PJe antes de entregar)")

    corpo = [l for l in linhas if l.strip()]
    if not corpo:
        erros.append("minuta vazia")
    else:
        primeira = norm(corpo[0]).strip("*_ ")
        if not primeira.startswith(ABERTURAS):
            erros.append(f"linha 1: o ato deve abrir com DESPACHO, DECISÃO, SENTENÇA ou o cabeçalho "
                         f"da vara — \"{corpo[0].strip()[:60]}\"")
        tudo = norm("\n".join(corpo))
        alertas.extend(_alertas_cerceamento(linhas))
        alertas.extend(_alertas_sucumbencia(linhas))
        if re.search(r"intime-se pessoalmente|oficie-se|intimacao pessoal|intime-se o perito"
                     r"|intimem-se as testemunhas", tudo) and "sirva a presente" not in tudo:
            alertas.append("há intimação pessoal ou ofício sem \"SIRVA A PRESENTE COMO MANDADO/OFÍCIO\"")

    if tem_sep:
        avisos.append("comentários após o separador --- ficaram fora do gate")
    if autos is None:
        avisos.append("sem ids_autos: a existência dos IDs citados NÃO foi conferida")
    if lidos is None:
        avisos.append("sem ids_lidos: NÃO foi conferido se cada ID citado foi lido nesta conversa")
    titulo = f"{titulo} -> {len(linhas)} linha(s) de minuta"
    return {"ok": not erros, "erros": erros, "alertas": alertas, "avisos": avisos,
            "relatorio": _relatorio(titulo, erros, alertas, avisos)}


# ---------------------------------------------------------------------------
# Citações entre aspas = cópia exata de uma fonte lida (autos ou precedente de ferramenta oficial)
# ---------------------------------------------------------------------------

LIMIAR_CITACAO = 60
RE_ASPAS = re.compile(r'"([^"]+)"|“([^”]+)”', re.DOTALL)
RE_CORTE = re.compile(r"\(\s*\.\.\.\s*\)|\[\s*\.\.\.\s*\]|\(\s*…\s*\)|\[\s*…\s*\]|…|\.\.\.")


def verificar_citacoes(texto, fontes, limiar=LIMIAR_CITACAO):
    """Cada trecho entre aspas com >= limiar caracteres (normalizados) deve ser cópia exata de alguma
    fonte. fontes: dict rótulo -> texto (ex.: {"ID 139947697": texto, "STJ, REsp 1.234.567/RO": ementa}).
    Trechos com corte interno ("(...)", "[...]", "…") são divididos e cada fragmento longo é conferido.
    Devolve dict com "conferidas" [(trecho, rótulo)], "erros", "alertas", "relatorio", "ok"."""
    linhas, _ = separar_minuta(texto)
    corpo = "\n".join(linhas)
    base = {rot: norm_espacos(t or "") for rot, t in fontes.items()}
    conferidas, erros, n_regime = [], [], 0
    for m in RE_ASPAS.finditer(corpo):
        bruto = m.group(1) or m.group(2)
        relevantes = [f for f in RE_CORTE.split(bruto) if len(norm_espacos(f)) >= limiar]
        if not relevantes:
            continue
        n_regime += 1
        origem = None
        for frag in relevantes:
            alvo = norm_espacos(frag)
            achou = [rot for rot, t in base.items() if alvo in t]
            if not achou:
                origem = None
                erros.append(f"citação sem lastro nas fontes lidas: \"{re.sub(chr(10), ' ', frag).strip()[:120]}...\"")
                break
            origem = origem or achou[0]
        if origem:
            conferidas.append((bruto.strip()[:80], origem))
    avisos = [] if base else ["nenhuma fonte informada: todas as citações longas serão apontadas"]
    rel = _relatorio(f"citações entre aspas no regime verbatim: {n_regime}", erros, [], avisos)
    rel += "\n" + "\n".join(f"[OK] \"{t}...\" ← {o}" for t, o in conferidas) if conferidas else ""
    return {"ok": not erros, "conferidas": conferidas, "erros": erros, "alertas": [],
            "relatorio": rel}


# ---------------------------------------------------------------------------
# Teste local
# ---------------------------------------------------------------------------

def _main():
    import argparse
    import sys
    ap = argparse.ArgumentParser(description="Teste local das conferências do gabinete (AssessorIA).")
    ap.add_argument("minuta")
    ap.add_argument("--ids", help="arquivo com os IDs do índice, um por linha")
    ap.add_argument("--lidos", help="arquivo com os IDs lidos na conversa, um por linha")
    ap.add_argument("--matriz", help="matriz de pedidos em JSON")
    ap.add_argument("--fonte", action="append", default=[], help="rotulo=arquivo.txt (repetível)")
    ap.add_argument("--final", action="store_true")
    a = ap.parse_args()

    def ler_ids(p):
        return [l.strip() for l in open(p, encoding="utf-8") if l.strip()] if p else None

    texto = open(a.minuta, encoding="utf-8").read()
    matriz = json.load(open(a.matriz, encoding="utf-8")) if a.matriz else None
    r = verificar_minuta(texto, ler_ids(a.ids), ler_ids(a.lidos), matriz, a.final, titulo=a.minuta)
    print(r["relatorio"])
    ok = r["ok"]
    if a.fonte:
        fontes = {}
        for item in a.fonte:
            rot, _, arq = item.partition("=")
            fontes[rot] = open(arq, encoding="utf-8").read()
        c = verificar_citacoes(texto, fontes)
        print(c["relatorio"])
        ok = ok and c["ok"]
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    _main()
