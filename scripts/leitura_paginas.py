#!/usr/bin/env python3
"""leitura_paginas.py - Registro, POR CONVERSA, do modo de leitura de cada página dos autos.

Cada conversa que trabalha um processo tem o seu registro: de que forma cada página foi lida
(TEXTO, OCR, VISUAL ou ainda PENDENTE) e, para as páginas lidas como imagem, a transcrição do
trecho relevante. O registro NÃO passa de uma conversa para a outra: ele é amarrado ao
identificador da sessão (variável CLAUDE_CODE_SESSION_ID); quando o comando roda numa conversa
diferente, o registro anterior é descartado e recriado do zero. Assim nenhuma conversa herda,
como "lida", página que só foi vista em outra.

Arquivos (no workspace, fora do git): <CNJ>-leitura-sessao.json e <CNJ>-leitura-sessao.md.

Uso:
  python scripts/leitura_paginas.py iniciar --workspace data/gabinete/<CNJ>
      cria (ou recria) o registro desta conversa a partir do mapa, do OCR e da fila visual
  python scripts/leitura_paginas.py marcar --workspace W --pag 26 [--pag 30-32] [--modo visual]
        [--obs "aditivo, cl. 1ª"] [--transcricao "texto lido na imagem"]
      registra páginas (números do PDF) lidas nesta conversa
  python scripts/leitura_paginas.py listar --workspace W [--pendentes] [--id 128597228]
  python scripts/leitura_paginas.py conferir --workspace W --doc <minuta.md>
      aponta páginas citadas na minuta ("ID x, pág. y" ou "ID x") que ainda estão PENDENTES

Sem CLAUDE_CODE_SESSION_ID (ex.: execução fora do Claude Code), passe --sessao <rótulo> ou rode
"iniciar" no começo de cada conversa: "iniciar" sempre descarta o registro anterior.
Exit: 0 = ok; 1 = "conferir" achou página citada não lida; 2 = erro de uso.
"""
import argparse
import datetime as dt
import glob
import json
import os
import re
import sys

MODOS = ("TEXTO", "OCR", "VISUAL", "PENDENTE")
RE_PAG = re.compile(r"\[pág\. (\d+) \| PDF p\. (\d+)\]")
RE_OCR = re.compile(r"TEXTO POR OCR — confiança (\d+)%")
RE_CIT = re.compile(r"\bIDs?\.?\s*(?:n[º°o]\.?\s*)?(\d{6,12})(?:\s*,\s*p[áa]gs?\.\s*([\d\s,e–-]+))?", re.I)


def sessao_atual(arg=None):
    return arg or os.environ.get("CLAUDE_CODE_SESSION_ID") or ""


def caminhos(ws):
    cnj = os.path.basename(os.path.normpath(ws))
    base = os.path.join(ws, f"{cnj}-leitura-sessao")
    return cnj, base + ".json", base + ".md"


def construir(ws, sessao):
    cnj, _, _ = caminhos(ws)
    mapa = json.load(open(os.path.join(ws, "mapa.json"), encoding="utf-8"))
    fila = {}
    pv = os.path.join(ws, f"{cnj}-paginas-visuais.json")
    if os.path.isfile(pv):
        fila = {p["global"]: p for p in json.load(open(pv, encoding="utf-8")).get("paginas", [])}
    ocr = {}
    for f in glob.glob(os.path.join(ws, "docs", "*.txt")):
        atual = None
        for linha in open(f, encoding="utf-8", errors="replace"):
            m = RE_PAG.search(linha)
            if m:
                atual = int(m.group(2))
            mo = RE_OCR.search(linha)
            if mo and atual:
                ocr[atual] = int(mo.group(1))
    paginas = {}
    for d in mapa.get("documentos", []):
        for i, p in enumerate(d.get("paginas_pdf", []), 1):
            if p in fila and p not in ocr:
                modo, obs = "PENDENTE", fila[p].get("tipo", "")
                if fila[p].get("ocr_conf"):
                    obs += f", OCR {fila[p]['ocr_conf']}% insuficiente"
            elif p in ocr:
                modo, obs = "OCR", f"confiança {ocr[p]}%"
            else:
                modo, obs = "TEXTO", ""
            paginas[str(p)] = {"id": str(d["id"]), "pag": i, "modo": modo, "obs": obs, "transcricao": ""}
    return {"processo": cnj, "sessao": sessao, "criado_em": dt.datetime.now().isoformat(timespec="seconds"),
            "paginas": paginas}


def salvar(ws, reg):
    _, cj, cm = caminhos(ws)
    json.dump(reg, open(cj, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    cont = {m: 0 for m in MODOS}
    for v in reg["paginas"].values():
        cont[v["modo"]] += 1
    linhas = [f"# Registro de leitura desta conversa — {reg['processo']}", "",
              f"Sessão: `{reg['sessao'] or '(sem identificador)'}` · criado em {reg['criado_em']}. "
              "Vale só para esta conversa; a próxima recria o registro do zero.", "",
              "Resumo: " + ", ".join(f"{m}: {n}" for m, n in cont.items()), "",
              "| PDF p. | ID, pág. | Modo | Observação |", "|---|---|---|---|"]
    for p in sorted(reg["paginas"], key=int):
        v = reg["paginas"][p]
        linhas.append(f"| {p} | {v['id']}, pág. {v['pag']} | {v['modo']} | {v['obs']} |")
    open(cm, "w", encoding="utf-8").write("\n".join(linhas) + "\n")
    return cont


def carregar(ws, sessao, criar_se_preciso=True):
    """Devolve o registro DESTA conversa; descarta o de outra conversa."""
    _, cj, _ = caminhos(ws)
    if os.path.isfile(cj):
        reg = json.load(open(cj, encoding="utf-8"))
        if sessao and reg.get("sessao") != sessao:
            print(f"[INFO] registro de outra conversa (sessão {reg.get('sessao') or '?'}) descartado; "
                  "criando o desta conversa")
        else:
            return reg
    if not criar_se_preciso:
        return None
    reg = construir(ws, sessao)
    salvar(ws, reg)
    return reg


def paginas_arg(valores):
    out = []
    for v in valores:
        for parte in v.split(","):
            parte = parte.strip()
            if "-" in parte:
                a, b = map(int, parte.split("-"))
                out.extend(range(a, b + 1))
            elif parte:
                out.append(int(parte))
    return out


def pags_citadas(texto):
    """[(id, pag_ou_None)] a partir de 'ID x, pág. y', 'ID x, págs. 2 e 3', 'IDs x' etc."""
    out = []
    for m in RE_CIT.finditer(texto):
        ident, pags = m.group(1), m.group(2)
        if pags:
            for n in re.findall(r"\d+", pags):
                out.append((ident, int(n)))
        else:
            out.append((ident, None))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for nome in ("iniciar", "marcar", "listar", "conferir"):
        p = sub.add_parser(nome)
        p.add_argument("--workspace", required=True)
        p.add_argument("--sessao", help="rótulo da conversa quando não há CLAUDE_CODE_SESSION_ID")
        if nome == "marcar":
            p.add_argument("--pag", action="append", required=True, help="páginas do PDF: 26 | 30-32 | 5,9")
            p.add_argument("--modo", default="VISUAL", type=str.upper, choices=MODOS)
            p.add_argument("--obs", default="")
            p.add_argument("--transcricao", default="")
        if nome == "listar":
            p.add_argument("--pendentes", action="store_true")
            p.add_argument("--id")
        if nome == "conferir":
            p.add_argument("--doc", required=True)
    a = ap.parse_args()
    ws = a.workspace
    if not os.path.isfile(os.path.join(ws, "mapa.json")):
        print(f"[ERRO] sem mapa.json em {ws} (rode antes a skill leitura-autos-pdf-pje)")
        sys.exit(2)
    sessao = sessao_atual(a.sessao)

    if a.cmd == "iniciar":
        reg = construir(ws, sessao)
        cont = salvar(ws, reg)
        _, _, cm = caminhos(ws)
        print(f"[OK] registro desta conversa criado: {cm}")
        print("Resumo: " + ", ".join(f"{m}: {n}" for m, n in cont.items()))
        return
    reg = carregar(ws, sessao)
    pags = reg["paginas"]

    if a.cmd == "marcar":
        feitas = []
        for p in paginas_arg(a.pag):
            if str(p) not in pags:
                print(f"[ERRO] PDF p. {p} não pertence a nenhum documento do mapa")
                sys.exit(2)
            v = pags[str(p)]
            v["modo"] = a.modo
            v["obs"] = a.obs or v["obs"]
            if a.transcricao:
                v["transcricao"] = a.transcricao
            v["lida_em"] = dt.datetime.now().isoformat(timespec="seconds")
            feitas.append(f"{p} (ID {v['id']}, pág. {v['pag']})")
        salvar(ws, reg)
        print(f"[OK] {a.modo}: " + "; ".join(feitas))
    elif a.cmd == "listar":
        for p in sorted(pags, key=int):
            v = pags[p]
            if a.pendentes and v["modo"] != "PENDENTE":
                continue
            if a.id and v["id"] != a.id:
                continue
            print(f"PDF p. {p:>4} | ID {v['id']}, pág. {v['pag']:>3} | {v['modo']:<8} | {v['obs']}")
    elif a.cmd == "conferir":
        if not os.path.isfile(a.doc):
            print(f"[ERRO] documento inexistente: {a.doc}")
            sys.exit(2)
        por_id = {}
        for p, v in pags.items():
            por_id.setdefault(v["id"], []).append((v["pag"], int(p), v["modo"]))
        problemas = []
        for ident, pag in pags_citadas(open(a.doc, encoding="utf-8").read()):
            alvo = [x for x in por_id.get(ident, []) if pag is None or x[0] == pag]
            pend = [x for x in alvo if x[2] == "PENDENTE"]
            if not pend:
                continue
            if pag is None and len(pend) < len(alvo):
                continue  # citação genérica do documento, com parte dele já lida
            for pg, pdf, _ in pend:
                problemas.append(f"ID {ident}, pág. {pg} (PDF p. {pdf}) citada e ainda PENDENTE")
        problemas = sorted(set(problemas))
        for pr in problemas:
            print(f"[PENDENTE] {pr}")
        print(f"[FIM] {len(problemas)} página(s) citada(s) sem leitura nesta conversa"
              + (" — leia visualmente e registre com 'marcar' antes de entregar" if problemas else ""))
        sys.exit(1 if problemas else 0)


if __name__ == "__main__":
    main()
