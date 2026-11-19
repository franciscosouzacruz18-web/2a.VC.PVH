#!/usr/bin/env python3
"""prazos.py - Contagem de prazos processuais em dias úteis (art. 219 do CPC) no TJRO.

Usa o calendário versionado em docs/gabinete/calendario-forense-tjro.json (feriados nacionais,
datas móveis presumidas, recesso do art. 220 e as datas locais/estaduais registradas pelo usuário)
e mostra a premissa da contagem, como exige o CLAUDE.md: evento, termo inicial, dias excluídos com o
motivo, termo final e os feriados que foram apenas PRESUMIDOS.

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
      --feriado AAAA-MM-DD="nome"   acrescenta um feriado só para esta conta (repetível)
      --calendario <json>     outro arquivo de calendário
      --json                  saída em JSON

O evento em si não conta (art. 224, caput): o prazo começa no primeiro dia útil seguinte.
Se o termo final cair em dia sem expediente, prorroga-se para o primeiro dia útil seguinte
(art. 224, § 1º), o que a contagem em dias úteis já faz.
Prazo processual em dias úteis só (art. 219); prazo material (prescrição, decadência) NÃO.
Exit: 0 = conta feita (e tempestivo, se --protocolo); 1 = intempestivo; 2 = erro de uso.
"""
import argparse
import datetime as dt
import json
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAL_PADRAO = os.path.join(RAIZ, "docs", "gabinete", "calendario-forense-tjro.json")
DIAS_SEMANA = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]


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


def fmt(d):
    return d.strftime("%d/%m/%Y")


class Calendario:
    def __init__(self, caminho, extras=None):
        self.cfg = json.load(open(caminho, encoding="utf-8"))
        self.caminho = caminho
        self.extras = extras or {}
        self._cache = {}

    def feriados_do_ano(self, ano):
        """{data: (nome, situação)} — situação: 'lei', 'presumido', 'conferido', 'informado'."""
        if ano in self._cache:
            return self._cache[ano]
        f = {}
        for item in self.cfg.get("nacionais_fixos", []):
            m, d = map(int, item["mm_dd"].split("-"))
            f[dt.date(ano, m, d)] = (f"{item['nome']} ({item['fundamento']})", "lei")
        p = pascoa(ano)
        for item in self.cfg.get("moveis_presumidos", []):
            f.setdefault(p + dt.timedelta(days=item["dias_da_pascoa"]), (item["nome"], "presumido"))
        for item in self.cfg.get("datas", []):
            d = dt.date.fromisoformat(item["data"])
            if d.year == ano:
                sit = "conferido" if item.get("conferido") else "presumido"
                nome = item["nome"] + (f" ({item['fonte']})" if item.get("fonte") else "")
                f[d] = (nome, sit)
        for d, nome in self.extras.items():
            if d.year == ano:
                f[d] = (nome, "informado")
        self._cache[ano] = f
        return f

    def recesso(self, d):
        r = self.cfg.get("regras", {}).get("recesso_art_220_cpc")
        if not r:
            return False
        ini = tuple(map(int, r["inicio_mm_dd"].split("-")))
        fim = tuple(map(int, r["fim_mm_dd"].split("-")))
        return (d.month, d.day) >= ini or (d.month, d.day) <= fim

    def motivo_nao_util(self, d):
        if d.weekday() >= 5:
            return (DIAS_SEMANA[d.weekday()], "lei")
        if self.recesso(d):
            return ("suspensão de prazos de 20/12 a 20/01 (art. 220 do CPC)", "lei")
        return self.feriados_do_ano(d.year).get(d)

    def proximo_util(self, d):
        d += dt.timedelta(days=1)
        while self.motivo_nao_util(d):
            d += dt.timedelta(days=1)
        return d

    def tem_registro_local(self, ano):
        return any(dt.date.fromisoformat(i["data"]).year == ano for i in self.cfg.get("datas", []))


def contar(cal, dias, evento=None, disponibilizacao=None, dobro=False):
    n = dias * 2 if dobro else dias
    passos = []
    if disponibilizacao:
        publicacao = cal.proximo_util(disponibilizacao)
        passos.append(f"disponibilização no DJe em {fmt(disponibilizacao)}; publicação considerada em "
                      f"{fmt(publicacao)} (art. 224, § 2º, do CPC)")
        base = publicacao
    else:
        base = evento
        passos.append(f"evento em {fmt(evento)} (não se computa o dia do começo, art. 224 do CPC)")
    inicio = cal.proximo_util(base)
    excluidos, d, cont = [], base, 0
    while cont < n:
        d += dt.timedelta(days=1)
        motivo = cal.motivo_nao_util(d)
        if motivo:
            if d.weekday() < 5:
                excluidos.append((d, *motivo))
            continue
        cont += 1
    fim = d
    return {"prazo_dias_uteis": n, "dobro": dobro, "passos": passos, "termo_inicial": inicio,
            "termo_final": fim, "excluidos": excluidos}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--evento", help="data do evento que deflagra o prazo (AAAA-MM-DD)")
    g.add_argument("--disponibilizacao", help="data de disponibilização no DJe (AAAA-MM-DD)")
    ap.add_argument("--dias", type=int, required=True, help="prazo em dias úteis")
    ap.add_argument("--dobro", action="store_true")
    ap.add_argument("--protocolo", help="data do protocolo do ato, para dizer se foi tempestivo")
    ap.add_argument("--feriado", action="append", default=[], help='AAAA-MM-DD="nome" (repetível)')
    ap.add_argument("--calendario", default=CAL_PADRAO)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    try:
        extras = {}
        for f in a.feriado:
            data, _, nome = f.partition("=")
            extras[dt.date.fromisoformat(data.strip())] = nome.strip().strip('"') or "feriado informado"
        cal = Calendario(a.calendario, extras)
        ev = dt.date.fromisoformat(a.evento) if a.evento else None
        disp = dt.date.fromisoformat(a.disponibilizacao) if a.disponibilizacao else None
        prot = dt.date.fromisoformat(a.protocolo) if a.protocolo else None
    except (ValueError, OSError) as e:
        print(f"[ERRO] {e}")
        sys.exit(2)
    if a.dias <= 0:
        print("[ERRO] --dias deve ser positivo")
        sys.exit(2)

    r = contar(cal, a.dias, ev, disp, a.dobro)
    anos = sorted({r["termo_inicial"].year, r["termo_final"].year} | ({ev.year} if ev else {disp.year}))
    presumidos = [(d, nome) for d, nome, sit in r["excluidos"] if sit == "presumido"]
    sem_local = [ano for ano in anos if not cal.tem_registro_local(ano)]
    avisos = []
    if sem_local:
        avisos.append("não há feriados estaduais, municipais ou pontos facultativos do TJRO registrados para "
                      + ", ".join(map(str, sem_local)) + " no calendário: confira https://www.tjro.jus.br/feriados-locais "
                      "(um feriado local não registrado tornaria o termo final real POSTERIOR ao calculado)")
    cinzas = {pascoa(ano) - dt.timedelta(days=46) for ano in anos}
    for marco in ("termo_inicial", "termo_final"):
        if r[marco] in cinzas:
            avisos.append(f"o {marco.replace('_', ' ')} cai na Quarta-feira de Cinzas: se o expediente começou "
                          "mais tarde, o prazo se prorroga (art. 224, § 1º, do CPC)")
    tempestivo = None
    if prot:
        tempestivo = prot <= r["termo_final"]

    if a.json:
        print(json.dumps({
            "prazo_dias_uteis": r["prazo_dias_uteis"], "dobro": r["dobro"], "premissas": r["passos"],
            "termo_inicial": r["termo_inicial"].isoformat(), "termo_final": r["termo_final"].isoformat(),
            "dias_uteis_excluidos": [{"data": d.isoformat(), "motivo": m, "situacao": s} for d, m, s in r["excluidos"]],
            "presumidos": [{"data": d.isoformat(), "nome": n} for d, n in presumidos],
            "avisos": avisos, "protocolo": prot.isoformat() if prot else None, "tempestivo": tempestivo,
            "calendario": os.path.relpath(cal.caminho, RAIZ)}, ensure_ascii=False, indent=2))
    else:
        print(f"Prazo: {r['prazo_dias_uteis']} dias úteis" + (" (em dobro)" if a.dobro else "") + " — art. 219 do CPC")
        for p in r["passos"]:
            print(f"Premissa: {p}")
        print(f"Termo inicial: {fmt(r['termo_inicial'])} ({DIAS_SEMANA[r['termo_inicial'].weekday()]})")
        if r["excluidos"]:
            print("Dias de semana excluídos da contagem:")
            for d, m, s in r["excluidos"]:
                print(f"  - {fmt(d)} ({DIAS_SEMANA[d.weekday()]}): {m}" + ("  [PRESUMIDO]" if s == "presumido" else ""))
        else:
            print("Dias de semana excluídos da contagem: nenhum")
        print(f"Termo final: {fmt(r['termo_final'])} ({DIAS_SEMANA[r['termo_final'].weekday()]})")
        if presumidos:
            print("Feriados PRESUMIDOS (conferir no calendário do TJRO): "
                  + "; ".join(f"{fmt(d)} {n}" for d, n in presumidos))
        for av in avisos:
            print(f"[AVISO] {av}")
        if prot:
            print(f"Protocolo em {fmt(prot)}: " + ("TEMPESTIVO" if tempestivo else
                  f"INTEMPESTIVO ({(prot - r['termo_final']).days} dia(s) corrido(s) após o termo final)"))
    sys.exit(1 if tempestivo is False else 0)


if __name__ == "__main__":
    main()
