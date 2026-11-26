#!/usr/bin/env python3
"""prazos.py - Contagem de prazos processuais em dias úteis (art. 219 do CPC) no TJRO.

O calendário forense NÃO fica no repositório: vem da página oficial do TJRO
(https://www.tjro.jus.br/feriados-locais/feriados-AAAA), enviada pelo usuário nesta conversa e
registrada com scripts/calendario_tjro.py (o portal bloqueia acesso automatizado, e o script não o
contorna). Feriados são incluídos e transferidos por atos esparsos da Presidência; por isso cada
conversa usa a página que o usuário acabou de consultar, e nunca um registro de conversa anterior.

Antes de contar:
  python scripts/calendario_tjro.py registrar --arquivo <página salva (Ctrl+S) ou texto copiado>
  python scripts/calendario_tjro.py registrar --ano 2027 --nao-publicado   (ano ainda sem calendário)

Mostra a premissa da contagem, como exige o CLAUDE.md: evento, termo inicial, dias excluídos com o
motivo, termo final, o ato do TJRO que fundamentou cada ano e as datas apenas PRESUMIDAS. Os pontos
facultativos do calendário contam como dias sem expediente (art. 216 do CPC); ponto facultativo só em
parte do dia conta como útil, com aviso se for o termo inicial ou final (art. 224, § 1º).

Uso:
  python scripts/prazos.py --evento 2026-04-14 --dias 15
      prazo a partir de um evento (juntada do AR ou do mandado, intimação, audiência...)
  python scripts/prazos.py --disponibilizacao 2026-06-16 --dias 15
      intimação pelo DJe: publicação = 1º dia útil após a disponibilização (art. 224, § 2º) e
      o prazo começa no 1º dia útil após a publicação (art. 224, § 3º)
  python scripts/prazos.py --evento 2026-04-14 --dias 15 --protocolo 2026-05-19
      diz se o ato protocolado na data foi tempestivo
  Opções:
      --dobro                 prazo em dobro (arts. 180, 183, 186 e 229 do CPC)
      --feriado AAAA-MM-DD="nome"   dia sem expediente fora do calendário (suspensão por
                              indisponibilidade do PJe, portaria avulsa...), só para esta conta (repetível)
      --comarca "Porto Velho" comarca cujos feriados municipais se aplicam
      --sessao <rótulo>       identificador da conversa fora do Claude Code
      --json                  saída em JSON

O evento em si não conta (art. 224, caput): o prazo começa no primeiro dia útil seguinte.
Se o termo final cair em dia sem expediente, prorroga-se para o primeiro dia útil seguinte
(art. 224, § 1º), o que a contagem em dias úteis já faz.
Prazo processual em dias úteis só (art. 219); prazo material (prescrição, decadência) NÃO.
Exit: 0 = conta feita (e tempestivo, se --protocolo); 1 = intempestivo; 2 = erro de uso.
A conta é PROVISÓRIA (aviso na saída e "provisoria": true no JSON) se algum ano alcançado não tem a
página oficial registrada nesta conversa.
"""
import argparse
import datetime as dt
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from calendario_tjro import Calendario, URL_ANO, descrever  # noqa: E402

DIAS_SEMANA = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
ART_220 = "suspensão de prazos de 20/12 a 20/01 (art. 220 do CPC)"


def fmt(d):
    return d.strftime("%d/%m/%Y")


def recesso_art_220(d):
    return (d.month, d.day) >= (12, 20) or (d.month, d.day) <= (1, 20)


class Dias:
    """Dias úteis: sábados, domingos e art. 220 por lei; o resto, pelo calendário do TJRO."""

    def __init__(self, cal):
        self.cal = cal

    def motivo_nao_util(self, d):
        if d.weekday() >= 5:
            return (DIAS_SEMANA[d.weekday()], "lei")
        if recesso_art_220(d):
            extra = self.cal.dias(d.year).get(d)
            return (ART_220 + (f" / {extra[0]}" if extra else ""), "lei")
        return self.cal.dias(d.year).get(d)

    def proximo_util(self, d):
        d += dt.timedelta(days=1)
        while self.motivo_nao_util(d):
            d += dt.timedelta(days=1)
        return d


def contar(dias_uteis, dias, evento=None, disponibilizacao=None, dobro=False):
    n = dias * 2 if dobro else dias
    passos = []
    if disponibilizacao:
        publicacao = dias_uteis.proximo_util(disponibilizacao)
        passos.append(f"disponibilização no DJe em {fmt(disponibilizacao)}; publicação considerada em "
                      f"{fmt(publicacao)} (art. 224, § 2º, do CPC)")
        base = publicacao
    else:
        base = evento
        passos.append(f"evento em {fmt(evento)} (não se computa o dia do começo, art. 224 do CPC)")
    inicio = dias_uteis.proximo_util(base)
    excluidos, d, cont = [], base, 0
    while cont < n:
        d += dt.timedelta(days=1)
        motivo = dias_uteis.motivo_nao_util(d)
        if motivo:
            if d.weekday() < 5:
                excluidos.append((d, *motivo))
            continue
        cont += 1
    return {"prazo_dias_uteis": n, "dobro": dobro, "passos": passos, "termo_inicial": inicio,
            "termo_final": d, "excluidos": excluidos}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--evento", help="data do evento que deflagra o prazo (AAAA-MM-DD)")
    g.add_argument("--disponibilizacao", help="data de disponibilização no DJe (AAAA-MM-DD)")
    ap.add_argument("--dias", type=int, required=True, help="prazo em dias úteis")
    ap.add_argument("--dobro", action="store_true")
    ap.add_argument("--protocolo", help="data do protocolo do ato, para dizer se foi tempestivo")
    ap.add_argument("--feriado", action="append", default=[], help='AAAA-MM-DD="nome" (repetível)')
    ap.add_argument("--comarca", default="Porto Velho")
    ap.add_argument("--sessao")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    try:
        extras = {}
        for f in a.feriado:
            data, _, nome = f.partition("=")
            extras[dt.date.fromisoformat(data.strip())] = (nome.strip().strip('"') or "dia sem expediente") \
                + " (informado nesta conta)"
        ev = dt.date.fromisoformat(a.evento) if a.evento else None
        disp = dt.date.fromisoformat(a.disponibilizacao) if a.disponibilizacao else None
        prot = dt.date.fromisoformat(a.protocolo) if a.protocolo else None
    except ValueError as e:
        print(f"[ERRO] {e}")
        sys.exit(2)
    if a.dias <= 0:
        print("[ERRO] --dias deve ser positivo")
        sys.exit(2)

    cal = Calendario(a.comarca, a.sessao, extras)
    r = contar(Dias(cal), a.dias, ev, disp, a.dobro)
    inicio_ano = (ev or disp).year
    anos = list(range(inicio_ano, r["termo_final"].year + 1))
    for ano in anos:
        cal.dias(ano)
    infos = [cal.relatorio[ano] for ano in anos]
    fontes = [descrever(i) for i in infos]
    provisorios = [i for i in infos if i["situacao"] != "oficial"]
    presumidos = [(d, m) for d, m, s in r["excluidos"] if s == "presumido"]

    avisos = []
    for i in provisorios:
        url = URL_ANO.format(ano=i["ano"])
        if i["situacao"] == "não publicado":
            avisos.append(f"CONTA PROVISÓRIA: o calendário {i['ano']} do TJRO ainda não foi publicado; as datas "
                          "desse ano são presunções. Refazer a conta quando sair o ato da Presidência")
        else:
            avisos.append(f"CONTA PROVISÓRIA: a página do calendário {i['ano']} não foi enviada nesta conversa. "
                          f"Abra {url} no navegador e envie a página salva (Ctrl+S) ou o texto copiado "
                          "(Ctrl+A, Ctrl+C); se o site disser que não existe, o ano ainda não foi publicado")
    for marco in ("termo_inicial", "termo_final"):
        d = r[marco]
        if d in cal.parciais:
            avisos.append(f"o {marco.replace('_', ' ')} ({fmt(d)}) tem expediente só em parte do dia "
                          f"({cal.parciais[d][0][:120]}): se o expediente começou mais tarde ou terminou "
                          "mais cedo, o prazo se prorroga (art. 224, § 1º, do CPC)")
    for i in infos:
        for av in i.get("avisos") or []:
            avisos.append(f"leitura da página de {i['ano']}: {av}")
    tempestivo = prot <= r["termo_final"] if prot else None
    premissa_pf = ("pontos facultativos do calendário do TJRO contados como dias sem expediente "
                   "(art. 216 do CPC)")

    if a.json:
        print(json.dumps({
            "prazo_dias_uteis": r["prazo_dias_uteis"], "dobro": r["dobro"],
            "premissas": r["passos"] + [premissa_pf], "comarca": a.comarca,
            "termo_inicial": r["termo_inicial"].isoformat(), "termo_final": r["termo_final"].isoformat(),
            "dias_uteis_excluidos": [{"data": d.isoformat(), "motivo": m, "situacao": s} for d, m, s in r["excluidos"]],
            "presumidos": [{"data": d.isoformat(), "motivo": m} for d, m in presumidos],
            "calendarios": infos, "provisoria": bool(provisorios), "avisos": avisos,
            "protocolo": prot.isoformat() if prot else None, "tempestivo": tempestivo},
            ensure_ascii=False, indent=2))
    else:
        print(f"Prazo: {r['prazo_dias_uteis']} dias úteis" + (" (em dobro)" if a.dobro else "") + " — art. 219 do CPC")
        for p in r["passos"] + [premissa_pf]:
            print(f"Premissa: {p}")
        for fnt in fontes:
            print(f"Fonte: {fnt}")
        print(f"Termo inicial: {fmt(r['termo_inicial'])} ({DIAS_SEMANA[r['termo_inicial'].weekday()]})")
        if r["excluidos"]:
            print("Dias de semana excluídos da contagem:")
            for d, m, s in r["excluidos"]:
                print(f"  - {fmt(d)} ({DIAS_SEMANA[d.weekday()]}): {m}" + ("  [PRESUMIDO]" if s == "presumido" else ""))
        else:
            print("Dias de semana excluídos da contagem: nenhum")
        print(f"Termo final: {fmt(r['termo_final'])} ({DIAS_SEMANA[r['termo_final'].weekday()]})"
              + ("  [PROVISÓRIO]" if provisorios else ""))
        for av in avisos:
            print(f"[AVISO] {av}")
        if prot:
            print(f"Protocolo em {fmt(prot)}: " + ("TEMPESTIVO" if tempestivo else
                  f"INTEMPESTIVO ({(prot - r['termo_final']).days} dia(s) corrido(s) após o termo final)"))
    sys.exit(1 if tempestivo is False else 0)


if __name__ == "__main__":
    main()
