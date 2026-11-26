#!/usr/bin/env python3
"""calendario_tjro.py - Calendário forense do TJRO lido da página oficial enviada pelo usuário.

Fonte oficial: https://www.tjro.jus.br/feriados-locais (uma página por ano,
/feriados-locais/feriados-AAAA, com a tabela do ato da Presidência e a lista dos atos que a
alteraram). O repositório NÃO mantém cópia do calendário: feriados são incluídos ou transferidos por
atos esparsos da Presidência, e só a página oficial reflete a versão vigente.

O portal bloqueia acesso automatizado ("suspeita de robotização"), e este script não tenta
contorná-lo: não faz nenhuma consulta à rede. A página chega pelo usuário, que a abre no navegador e
envia o HTML salvo (Ctrl+S) ou o texto copiado (Ctrl+A, Ctrl+C). O script interpreta a tabela e
registra o resultado SÓ PARA A CONVERSA ATUAL (variável CLAUDE_CODE_SESSION_ID): em outra conversa o
registro é ignorado e a página deve ser enviada de novo, para que nenhuma conta use versão
desatualizada do calendário.

O que entra como dia sem expediente para a comarca (padrão: Porto Velho):
  - âmbito Nacional, Estadual, Ponto Facultativo (PJRO, TJRO, Forense) e o Recesso Forense
    (pontos facultativos do calendário são tratados como dias sem expediente, art. 216 do CPC);
  - âmbito Municipal só se o motivo menciona a comarca ("somente na respectiva comarca").
Transferências já vêm na data nova na tabela oficial.

Ano sem página registrada nesta conversa (inclusive o ano que o TJRO ainda não publicou): as datas são
PRESUMIDAS a partir do último calendário registrado (mesmo dia e mês; datas ligadas à Páscoa
recalculadas; pontes do ano anterior descartadas; transferências voltam à data de origem).

Uso:
  python scripts/calendario_tjro.py registrar --arquivo <pagina.html|pagina.txt> [--ano 2026]
      interpreta a página enviada pelo usuário e a registra para esta conversa
  python scripts/calendario_tjro.py registrar --ano 2027 --nao-publicado
      registra que o usuário conferiu o site e o ano ainda não tem calendário publicado
  python scripts/calendario_tjro.py listar 2026 [--todos] [--json]
      dias sem expediente aplicados na comarca (--todos: todas as linhas, de todas as comarcas)
  Opções gerais: --comarca "Porto Velho", --sessao <rótulo> (fora do Claude Code)
Exit: 0 = ok; 2 = erro de uso ou página não reconhecida; 3 = ano sem calendário oficial nesta conversa.
"""
import argparse
import datetime as dt
import html
import json
import os
import re
import sys
import unicodedata

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGISTRO_DIR = os.path.join(RAIZ, "data", "cache", "calendario-tjro")
URL_INDICE = "https://www.tjro.jus.br/feriados-locais"
URL_ANO = "https://www.tjro.jus.br/feriados-locais/feriados-{ano}"
MESES = {"JAN": 1, "FEV": 2, "MAR": 3, "ABR": 4, "MAI": 5, "JUN": 6,
         "JUL": 7, "AGO": 8, "SET": 9, "OUT": 10, "NOV": 11, "DEZ": 12}
SEMANA = {"2": 0, "3": 1, "4": 2, "5": 3, "6": 4, "sabado": 5, "domingo": 6}
# Datas que acompanham a Páscoa: no ano presumido, são recalculadas pela Páscoa do ano.
MOVEIS = ("carnaval", "cinzas", "santa", "paixao", "corpus christi")
# Pontes do ano anterior não se presumem para o ano seguinte.
PONTES = ("em virtude", "dia anterior", "dia posterior")
RE_FAIXA = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})\s*a\s*(\d{1,2})/(\d{1,2})/(\d{4})")
RE_TRANSF = re.compile(r"(\d{1,2})/(\d{1,2})/\d{4}\)?\s+para\s")
RE_ANO = re.compile(r"CALEND[ÁA]RIO\s+TJRO\s+(\d{4})|Pontos\s+Facultativos\s*/\s*(\d{4})", re.I)
# Linha da tabela no texto copiado: [MÊS] dia dia-da-semana [âmbito] motivo
RE_LINHA = re.compile(
    r"(?:\b(?P<mes>JAN|FEV|MAR|ABR|MAI|JUN|JUL|AGO|SET|OUT|NOV|DEZ)\s+)?"
    r"\b(?P<dia>\d{1,2})\s*[ºo°]?\s+(?P<sem>[2-6]\s*ª\s*feira|S[áa]bado|Domingo)\s+"
    r"(?P<amb>(?i:Nacional(?:\s*;?\s*Ponto\s+Facultativo)?|Estadual|Municipal?|"
    r"Ponto\s+Facultativo(?:\s*-\s*(?:PJRO|TJRO|Forense|Municipal?))?)\s+)?")
# Ponto facultativo só em parte do dia ("até as 14 horas", "o expediente será das 14 às 18 horas")
RE_PARCIAL = re.compile(r"expediente (?:sera|das|a partir|iniciara)|ate as \d+ ?h|a partir das \d+")
RE_FIM_TEXTO = re.compile(r"Acesso\s+R[áa]pido|Poder\s+Judici[áa]rio\s+do\s+Estado", re.I)


def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    return re.sub(r"\s+", " ", "".join(c for c in s if not unicodedata.combining(c))).strip().lower()


def limpa(s):
    return re.sub(r"\s+", " ", s or "").strip()


def pascoa(ano):
    """Domingo de Páscoa (algoritmo de Meeus/Jones/Butcher, calendário gregoriano)."""
    a, b, c = ano % 19, ano // 100, ano % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l_ = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l_) // 451
    mes = (h + l_ - 7 * m + 114) // 31
    dia = ((h + l_ - 7 * m + 114) % 31) + 1
    return dt.date(ano, mes, dia)


def sessao_atual(arg=None):
    return arg or os.environ.get("CLAUDE_CODE_SESSION_ID") or ""


# ---------------------------------------------------------------- interpretação da página

def _texto_html(fragmento):
    return limpa(html.unescape(re.sub(r"<[^>]+>", " ", fragmento)))


def _faixa(ini_fim, ambito, motivo):
    d1, m1, a1, d2, m2, a2 = map(int, ini_fim)
    d, fim, saida = dt.date(a1, m1, d1), dt.date(a2, m2, d2), []
    while d <= fim:
        saida.append({"data": d.isoformat(), "ambito": ambito, "motivo": motivo, "faixa": True})
        d += dt.timedelta(days=1)
    return saida


def _dia(ano, mes, dia_txt, semana_txt, ambito, motivo, avisos):
    if dia_txt.strip() in ("", "-"):
        return None
    dias = [int(x) for x in re.findall(r"\d+", dia_txt)]
    if len(dias) != 1 or mes is None:
        avisos.append(f"dia não reconhecido: {dia_txt!r} ({motivo[:60]})")
        return None
    try:
        d = dt.date(ano, mes, dias[0])
    except ValueError:
        avisos.append(f"data inválida: {dia_txt}/{mes} ({motivo[:60]})")
        return None
    sem = norm(semana_txt).replace(" ", "")
    esperado = SEMANA.get(sem[:1] if sem[:1].isdigit() else sem)
    if esperado is not None and esperado != d.weekday():
        avisos.append(f"dia da semana não confere em {d.strftime('%d/%m/%Y')} ({semana_txt}): "
                      "conferir a tabela oficial")
    return {"data": d.isoformat(), "ambito": limpa(ambito), "motivo": limpa(motivo)}


def interpretar_html(pagina, ano):
    tabelas = re.findall(r"<table.*?</table>", pagina, flags=re.S | re.I)
    tabela = next((t for t in tabelas if "motivo" in norm(_texto_html(t))), None)
    if not tabela:
        raise ValueError("o HTML não traz a tabela do calendário (página errada ou layout novo)")
    fonte, entradas, avisos = [], [], []
    colunas, mes = None, None
    for tr in re.findall(r"<tr.*?</tr>", tabela, flags=re.S | re.I):
        cel = [_texto_html(c) for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, flags=re.S | re.I)]
        if not any(cel):
            continue
        if colunas is None:
            if any(norm(c) == "motivo" for c in cel):
                colunas = [norm(c) for c in cel]
            else:
                fonte.append(" ".join(cel))
            continue
        faixa = RE_FAIXA.search(cel[0])
        if faixa:
            entradas += _faixa(faixa.groups(), cel[1] if len(cel) >= 3 else "Recesso Forense", cel[-1])
            continue
        n = len(colunas)
        if len(cel) == 1 and cel[0].strip()[:3].upper() in MESES and len(cel[0].strip()) <= 4:
            mes = MESES[cel[0].strip()[:3].upper()]  # mês numa linha própria (layout de 2020)
            continue
        if all(c.strip() in ("", "-") for c in cel):
            continue
        if len(cel) == n and cel[0][:3].upper() in MESES:
            mes = MESES[cel[0][:3].upper()]
            cel = cel[1:]
        elif len(cel) < n - 1 and entradas and not entradas[-1].get("faixa"):
            # continuação: outro motivo na mesma data (células de dia e semana com rowspan)
            ant = entradas[-1]
            ambito = cel[0] if len(cel) >= 2 and "ambito" in colunas else ant["ambito"]
            entradas.append({"data": ant["data"], "ambito": limpa(ambito), "motivo": limpa(cel[-1])})
            continue
        elif len(cel) != n - 1:
            avisos.append(f"linha não reconhecida: {' | '.join(cel)[:120]}")
            continue
        e = _dia(ano, mes, cel[0], cel[1], cel[2] if "ambito" in colunas else "", cel[-1], avisos)
        if e:
            entradas.append(e)
    if colunas is None:
        raise ValueError("cabeçalho da tabela não encontrado (layout novo?)")
    return " ".join(fonte), entradas, avisos


AMBITO = (r"(?:Nacional(?:\s*;?\s*Ponto\s+Facultativo)?|Estadual|Municipal?|"
          r"Ponto\s+Facultativo(?:\s*-\s*(?:PJRO|TJRO|Forense|Municipal?))?)")
RE_AMBITO_CELULA = re.compile(rf"\s*{AMBITO}\s*", re.I)
RE_SEMANA_CELULA = re.compile(r"\s*(?:[2-6]\s*ª\s*feira|S[áa]bado|Domingo)\s*", re.I)
CONT = "\u00b6CONT\u00b6"
RE_CONT = re.compile(CONT + rf"\s*(?P<amb>{AMBITO})\s*", re.I)


def _marcar_continuacoes(texto):
    """Achata o texto copiado em células (tabulação ou quebra de linha) e marca as linhas de
    continuação: célula só com o âmbito que não vem logo depois do dia da semana é outro motivo
    na mesma data (dia e semana em rowspan na tabela original)."""
    celulas = [c for c in re.split(r"[\t\r\n]+", texto) if c.strip()]
    saida, anterior = [], ""
    for c in celulas:
        if RE_AMBITO_CELULA.fullmatch(c) and not RE_SEMANA_CELULA.fullmatch(anterior):
            saida.append(CONT)
        saida.append(c)
        anterior = c
    return limpa(" ".join(saida))


def interpretar_texto(texto, ano):
    """Texto copiado da página (Ctrl+A, Ctrl+C): células separadas por tabulação ou quebra de linha."""
    t = _marcar_continuacoes(texto)
    cab = re.search(r"m[êe]s\s+dia\s+do\s+m[êe]s\s+dia\s+da\s+semana\s+(?:[âa]mbito\s+)?motivo", t, re.I)
    if not cab:
        raise ValueError("o texto não traz o cabeçalho da tabela (MÊS / DIA DO MÊS / DIA DA SEMANA / MOTIVO)")
    ini = RE_ANO.search(t)
    fonte = limpa(t[ini.start():cab.start()]) if ini and ini.start() < cab.start() else ""
    corpo = t[cab.end():]
    fim = RE_FIM_TEXTO.search(corpo)
    corpo = corpo[:fim.start()] if fim else corpo
    marcos = ([("linha", m) for m in RE_LINHA.finditer(corpo)] + [("faixa", m) for m in RE_FAIXA.finditer(corpo)]
              + [("cont", m) for m in RE_CONT.finditer(corpo)])
    marcos.sort(key=lambda x: x[1].start())
    # uma data dentro do motivo (ex.: "de 06/04/1949") não é linha nova: só a faixa "dd/mm/aaaa a dd/mm/aaaa"
    entradas, avisos, mes = [], [], None
    if marcos and corpo[:marcos[0][1].start()].strip():
        avisos.append(f"texto antes da primeira linha ignorado: {corpo[:marcos[0][1].start()][:80]!r}")
    for i, (tipo, m) in enumerate(marcos):
        prox = marcos[i + 1][1].start() if i + 1 < len(marcos) else len(corpo)
        resto = corpo[m.end():prox].strip()
        if tipo == "cont":
            if entradas and not entradas[-1].get("faixa"):
                entradas.append({"data": entradas[-1]["data"], "ambito": limpa(m.group("amb")),
                                 "motivo": limpa(resto)})
            continue
        if tipo == "faixa":
            amb = re.match(r"(Recesso\s+Forense)\s*", resto, re.I)
            entradas += _faixa(m.groups(), "Recesso Forense", resto[amb.end():] if amb and resto[amb.end():] else resto)
            continue
        if m.group("mes"):
            mes = MESES[m.group("mes")]
        e = _dia(ano, mes, m.group("dia"), m.group("sem"), m.group("amb") or "", resto, avisos)
        if e:
            entradas.append(e)
    if not entradas:
        raise ValueError("nenhuma linha da tabela reconhecida no texto")
    return fonte, entradas, avisos


def detectar_ano(conteudo):
    m = RE_ANO.search(limpa(_texto_html(conteudo) if "<" in conteudo else conteudo))
    return int(m.group(1) or m.group(2)) if m else None


def interpretar(conteudo, ano=None):
    if re.search(r"404|p[áa]gina\s+n[ãa]o\s+encontrada", conteudo[:5000], re.I) and "motivo" not in norm(conteudo):
        raise ValueError("a página é o erro 404 do portal: o calendário desse ano não existe no site. "
                         "Se o ano ainda não foi publicado, use: registrar --ano AAAA --nao-publicado")
    achado = detectar_ano(conteudo)
    if ano and achado and ano != achado:
        raise ValueError(f"a página é do calendário de {achado}, não de {ano}")
    ano = ano or achado
    if not ano:
        raise ValueError("não achei o ano na página: informe --ano")
    if re.search(r"robotiza", conteudo, re.I) and "motivo" not in norm(conteudo):
        raise ValueError("a página salva é o aviso de bloqueio do portal, não o calendário")
    if re.search(r"<table", conteudo, re.I):
        fonte, entradas, avisos = interpretar_html(conteudo, ano)
    else:
        fonte, entradas, avisos = interpretar_texto(conteudo, ano)
    return ano, fonte, entradas, avisos


# ---------------------------------------------------------------- registro por conversa

def _registro_path(ano):
    return os.path.join(REGISTRO_DIR, f"{ano}.json")


def ler_registro(ano, sessao):
    """Registro do ano feito NESTA conversa, ou None (registro de outra conversa é ignorado)."""
    try:
        r = json.load(open(_registro_path(ano), encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return r if r.get("sessao", "") == sessao else None


def gravar_registro(dados):
    os.makedirs(REGISTRO_DIR, exist_ok=True)
    with open(_registro_path(dados["ano"]), "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=1)


def _aplica(ambito, motivo, comarca):
    a, m, c = norm(ambito), norm(motivo), norm(comarca)
    municipal = "municipa" in a if a else ("munic" in m or "somente" in m)
    return (c in m) if municipal else True


def _presumir(base, ano_alvo):
    """Deduz as datas de ano_alvo a partir do calendário registrado de base['ano']."""
    ano_base = base["ano"]
    p_base, p_alvo = pascoa(ano_base), pascoa(ano_alvo)
    vistos, saida = set(), []
    for e in base["entradas"]:
        d = dt.date.fromisoformat(e["data"])
        if d.year != ano_base:
            continue  # transbordo do recesso para o ano seguinte já é oficial
        m = norm(e["motivo"])
        if any(p in m for p in PONTES):
            continue
        if any(k in m for k in MOVEIS) and not e.get("faixa"):
            nova = p_alvo + (d - p_base)
        else:
            t = RE_TRANSF.search(e["motivo"]) if "transfer" in m else None
            dia, mes = (int(t.group(1)), int(t.group(2))) if t else (d.day, d.month)
            try:
                nova = dt.date(ano_alvo, mes, dia)
            except ValueError:
                continue
        if (nova, e["motivo"]) in vistos:
            continue
        vistos.add((nova, e["motivo"]))
        saida.append(dict(e, data=nova.isoformat(), base=ano_base))
    return saida


class Calendario:
    """Dias sem expediente forense de uma comarca, a partir das páginas registradas nesta conversa."""

    def __init__(self, comarca="Porto Velho", sessao=None, extras=None):
        self.comarca = comarca
        self.sessao = sessao_atual(sessao)
        self.extras = extras or {}
        self._anos = {}
        self.relatorio = {}
        self.parciais = {}  # {data: (motivo, situação)} dias com expediente só em parte do dia

    def _registro(self, ano):
        return ler_registro(ano, self.sessao)

    def dias(self, ano):
        """{data: (motivo, situação)} — situação 'oficial', 'presumido' ou 'informado'."""
        if ano in self._anos:
            return self._anos[ano]
        f, info = {}, {"ano": ano, "url": URL_ANO.format(ano=ano)}
        reg = self._registro(ano)
        if reg and reg.get("publicado"):
            info.update(situacao="oficial", fonte=reg["fonte"], registrado_em=reg["registrado_em"],
                        arquivo=reg.get("arquivo"), avisos=reg.get("avisos", []))
            self._aplicar(f, reg["entradas"], ano, "oficial")
        else:
            if reg:
                info.update(situacao="não publicado", registrado_em=reg["registrado_em"])
            else:
                info.update(situacao="não enviado")
            base = None
            for delta in list(range(1, 4)) + list(range(-1, -4, -1)):
                c = self._registro(ano - delta)
                if c and c.get("publicado"):
                    base = c
                    break
            if base:
                info.update(base_presuncao=base["ano"], fonte_base=base["fonte"])
                self._aplicar(f, _presumir(base, ano), ano, "presumido")
        ant = self._registro(ano - 1)  # transbordo oficial do recesso (20/12 a 06/01)
        if ant and ant.get("publicado"):
            self._aplicar(f, [e for e in ant["entradas"] if e["data"].startswith(f"{ano}-")], ano,
                          "oficial", sobrescrever=True)
        for d, nome in self.extras.items():
            if d.year == ano:
                f[d] = (nome, "informado")
        self.relatorio[ano] = info
        self._anos[ano] = f
        return f

    def _aplicar(self, f, entradas, ano, situacao, sobrescrever=False):
        for e in entradas:
            d = dt.date.fromisoformat(e["data"])
            if d.year != ano or not _aplica(e["ambito"], e["motivo"], self.comarca):
                continue
            rotulo = (f"{e['ambito']}: " if e["ambito"] else "") + e["motivo"]
            if e.get("base"):
                rotulo += f" (conforme o calendário de {e['base']})"
            if RE_PARCIAL.search(norm(e["motivo"])):
                # há expediente em parte do dia: o dia conta como útil; se for o termo inicial ou
                # final, o prazo pode prorrogar (art. 224, § 1º, do CPC) — prazos.py avisa
                self.parciais[d] = (rotulo, situacao)
                continue
            if d in f and sobrescrever:
                f[d] = (f[d][0] + " / " + rotulo, situacao)  # recesso oficial vence a presunção
            elif d in f and f[d][1] == situacao:
                f[d] = (f[d][0] + " / " + rotulo, situacao)
            elif d not in f or f[d][1] == "presumido":
                f[d] = (rotulo, situacao)


def descrever(info):
    """Uma linha com a fonte do calendário de um ano, para a premissa da contagem."""
    ano, s = info["ano"], info["situacao"]
    if s == "oficial":
        quando = dt.datetime.fromisoformat(info["registrado_em"]).strftime("%d/%m/%Y %H:%M")
        return (f"Calendário TJRO {ano}: {info['fonte'] or '(ato não identificado na página)'} — página "
                f"oficial enviada pelo usuário e registrada nesta conversa em {quando}")
    base = (f"; datas PRESUMIDAS a partir do calendário de {info['base_presuncao']} ({info['fonte_base']})"
            if info.get("base_presuncao") else
            "; NENHUM calendário registrado nesta conversa: só sábados, domingos e o art. 220 foram excluídos")
    if s == "não publicado":
        quando = dt.datetime.fromisoformat(info["registrado_em"]).strftime("%d/%m/%Y")
        return f"Calendário TJRO {ano}: ainda não publicado (conferido pelo usuário em {quando}){base}"
    return f"Calendário TJRO {ano}: página não enviada nesta conversa ({info['url']}){base}"


# ---------------------------------------------------------------- linha de comando

def cmd_registrar(a):
    sessao = sessao_atual(a.sessao)
    agora = dt.datetime.now().replace(microsecond=0).isoformat()
    if a.nao_publicado:
        if not a.ano:
            print("[ERRO] --nao-publicado exige --ano")
            return 2
        gravar_registro({"ano": a.ano, "publicado": False, "sessao": sessao, "registrado_em": agora,
                         "fonte": "", "entradas": [], "avisos": []})
        print(f"Registrado: calendário TJRO {a.ano} ainda não publicado (conferido pelo usuário). "
              "As contas que alcançarem esse ano usarão datas PRESUMIDAS.")
        return 0
    if not a.arquivo:
        print("[ERRO] informe --arquivo (página salva ou texto copiado) ou --nao-publicado")
        return 2
    try:
        conteudo = open(a.arquivo, encoding="utf-8", errors="replace").read()
        ano, fonte, entradas, avisos = interpretar(conteudo, a.ano)
    except (OSError, ValueError) as e:
        print(f"[ERRO] {e}")
        return 2
    gravar_registro({"ano": ano, "publicado": True, "sessao": sessao, "registrado_em": agora,
                     "arquivo": os.path.basename(a.arquivo), "fonte": fonte, "entradas": entradas,
                     "avisos": avisos})
    aplicadas = [e for e in entradas if _aplica(e["ambito"], e["motivo"], a.comarca)]
    print(f"Calendário TJRO {ano} registrado para esta conversa: {fonte or '(ato não identificado)'}")
    print(f"{len(entradas)} datas na tabela; {len(aplicadas)} aplicáveis à comarca de {a.comarca}.")
    if not sessao:
        print("[AVISO] sem identificador de conversa (CLAUDE_CODE_SESSION_ID/--sessao): o registro vale "
              "para qualquer execução sem identificador")
    for av in avisos:
        print(f"[AVISO] {av}")
    return 0


def cmd_listar(a):
    cal = Calendario(a.comarca, a.sessao)
    if a.todos:
        reg = ler_registro(a.ano, cal.sessao)
        if not reg or not reg.get("publicado"):
            print(f"Calendário {a.ano} não registrado nesta conversa.")
            return 3
        if a.json:
            print(json.dumps(reg, ensure_ascii=False, indent=2))
        else:
            print(reg["fonte"])
            for e in reg["entradas"]:
                marca = "*" if _aplica(e["ambito"], e["motivo"], a.comarca) else " "
                print(f"{marca} {e['data']}  {e['ambito'] or '-'}: {e['motivo']}")
            print(f"(* = aplicado na comarca de {a.comarca})")
        return 0
    dias = cal.dias(a.ano)
    info = cal.relatorio[a.ano]
    if a.json:
        print(json.dumps({"comarca": a.comarca, "calendario": info,
                          "dias": [{"data": d.isoformat(), "motivo": m, "situacao": s}
                                   for d, (m, s) in sorted(dias.items())]}, ensure_ascii=False, indent=2))
    else:
        print(descrever(info))
        for d, (m, s) in sorted(dias.items()):
            print(f"  {d.strftime('%d/%m/%Y')}  {m}" + ("  [PRESUMIDO]" if s == "presumido" else ""))
    return 0 if info["situacao"] == "oficial" else 3


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("registrar")
    r.add_argument("--arquivo")
    r.add_argument("--ano", type=int)
    r.add_argument("--nao-publicado", action="store_true")
    li = sub.add_parser("listar")
    li.add_argument("ano", type=int)
    li.add_argument("--todos", action="store_true")
    li.add_argument("--json", action="store_true")
    for p in (r, li):
        p.add_argument("--comarca", default="Porto Velho")
        p.add_argument("--sessao")
    a = ap.parse_args()
    sys.exit(cmd_registrar(a) if a.cmd == "registrar" else cmd_listar(a))


if __name__ == "__main__":
    main()
