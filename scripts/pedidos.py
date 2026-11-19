#!/usr/bin/env python3
"""pedidos.py - Matriz persistente de pedidos e questões do processo (controle de omissão).

Mantém data/gabinete/<CNJ>/<CNJ>-pedidos.json com tudo o que o ato final terá de responder:
pedidos da inicial e das emendas, preliminares (com quem arguiu), requerimentos de prova,
gratuidade, valor da causa, tutela, prioridade, sigilo, litigância de má-fé, honorários etc.
Cada item ganha um status à medida que os tópicos são aprovados, e o gate confere se a minuta
responde a todos (art. 489, § 1º, IV, e art. 1.022, II, do CPC).

Uso:
  python scripts/pedidos.py init <workspace>
  python scripts/pedidos.py add <workspace> --descricao "..." [--tipo pedido] [--parte autor]
        [--origem "ID 128597215, pág. 14"] [--chaves "multa,10%"] [--id P3]
  python scripts/pedidos.py marcar <workspace> --id P3 --status rejeitado [--onde "tópico X"] [--obs "..."]
  python scripts/pedidos.py listar <workspace>
  python scripts/pedidos.py verificar <workspace> --minuta <arquivo.md> [--final]

Tipos: pedido, preliminar, prejudicial, prova, processual, acessorio.
Status: pendente (inicial), acolhido, parcial, rejeitado, prejudicado, postergado (decidido em outro
ato), fora (o operador mandou deixar de lado — o gate avisa do risco de omissão).
Chaves: palavras ou expressões (separadas por vírgula) que devem aparecer na minuta quando o item
for respondido; a busca ignora acentos e caixa. Sem chaves, usa-se a própria descrição.

verificar: [ERRO] item pendente (no --final) ou decidido sem nenhuma chave encontrada no texto;
[ALERTA] item pendente (sem --final) ou marcado como "fora".
Exit: 0 = sem erros; 1 = há erros; 2 = erro de uso.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import unicodedata

TIPOS = ("pedido", "preliminar", "prejudicial", "prova", "processual", "acessorio")
STATUS = ("pendente", "acolhido", "parcial", "rejeitado", "prejudicado", "postergado", "fora")
DECIDIDOS = ("acolhido", "parcial", "rejeitado", "prejudicado", "postergado")


def norm(s):
    s = unicodedata.normalize("NFD", s)
    return re.sub(r"\s+", " ", "".join(c for c in s if unicodedata.category(c) != "Mn").casefold())


def caminho_matriz(workspace):
    cnj = os.path.basename(os.path.normpath(workspace))
    return os.path.join(workspace, f"{cnj}-pedidos.json"), cnj


def carregar(workspace, criar=False):
    caminho, cnj = caminho_matriz(workspace)
    if not os.path.isfile(caminho):
        if not criar:
            raise FileNotFoundError(f"matriz inexistente: {caminho} (rode 'init' antes)")
        return caminho, {"processo": cnj, "criado_em": dt.date.today().isoformat(), "itens": []}
    return caminho, json.load(open(caminho, encoding="utf-8"))


def salvar(caminho, dados):
    dados["atualizado_em"] = dt.date.today().isoformat()
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)
        f.write("\n")


def chaves_do(item):
    ch = [c.strip() for c in item.get("chaves", []) if c.strip()]
    return ch or [item["descricao"]]


def verificar(dados, texto_minuta, final=False):
    """Devolve (erros, alertas) — usado também por scripts/verificar_minuta_gabinete.py --pedidos."""
    texto = norm(texto_minuta)
    erros, alertas = [], []
    for it in dados.get("itens", []):
        rot = f"{it['id']} ({it.get('tipo', 'pedido')}, {it.get('parte') or 's/ parte'}): {it['descricao'][:70]}"
        st = it.get("status", "pendente")
        if st == "pendente":
            (erros if final else alertas).append(f"item da matriz ainda pendente — {rot}")
            continue
        if st == "fora":
            alertas.append(f"item deixado de lado por ordem do operador (risco de omissão, art. 1.022, II, "
                           f"do CPC) — {rot}")
            continue
        achou = [c for c in chaves_do(it) if norm(c) in texto]
        if not achou:
            erros.append(f"item marcado como '{st}', mas nenhuma chave aparece na minuta "
                         f"({', '.join(chaves_do(it))}) — {rot}")
    return erros, alertas


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init"); p.add_argument("workspace")
    p = sub.add_parser("add"); p.add_argument("workspace")
    p.add_argument("--descricao", required=True); p.add_argument("--tipo", default="pedido", choices=TIPOS)
    p.add_argument("--parte", default=""); p.add_argument("--origem", default="")
    p.add_argument("--chaves", default=""); p.add_argument("--id")
    p = sub.add_parser("marcar"); p.add_argument("workspace")
    p.add_argument("--id", required=True); p.add_argument("--status", required=True, choices=STATUS)
    p.add_argument("--onde", default=""); p.add_argument("--obs", default="")
    p = sub.add_parser("listar"); p.add_argument("workspace")
    p = sub.add_parser("verificar"); p.add_argument("workspace")
    p.add_argument("--minuta", required=True); p.add_argument("--final", action="store_true")
    a = ap.parse_args()

    if not os.path.isdir(a.workspace):
        print(f"[ERRO] workspace inexistente: {a.workspace}")
        sys.exit(2)
    try:
        caminho, dados = carregar(a.workspace, criar=(a.cmd == "init"))
    except FileNotFoundError as e:
        print(f"[ERRO] {e}")
        sys.exit(2)

    if a.cmd == "init":
        if not os.path.isfile(caminho):
            salvar(caminho, dados)
            print(f"[OK] matriz criada: {caminho}")
        else:
            print(f"[OK] matriz já existe: {caminho} ({len(dados['itens'])} item(ns))")
    elif a.cmd == "add":
        ids = {i["id"] for i in dados["itens"]}
        novo = a.id or f"P{len(dados['itens']) + 1}"
        while novo in ids and not a.id:
            novo = f"P{int(novo[1:]) + 1}"
        if novo in ids:
            print(f"[ERRO] id já existe: {novo}")
            sys.exit(2)
        dados["itens"].append({"id": novo, "tipo": a.tipo, "parte": a.parte, "descricao": a.descricao,
                               "origem": a.origem, "chaves": [c.strip() for c in a.chaves.split(",") if c.strip()],
                               "status": "pendente", "onde": "", "obs": ""})
        salvar(caminho, dados)
        print(f"[OK] {novo} incluído")
    elif a.cmd == "marcar":
        for it in dados["itens"]:
            if it["id"] == a.id:
                it["status"], it["onde"] = a.status, a.onde or it.get("onde", "")
                if a.obs:
                    it["obs"] = a.obs
                salvar(caminho, dados)
                print(f"[OK] {a.id} -> {a.status}")
                break
        else:
            print(f"[ERRO] id inexistente: {a.id}")
            sys.exit(2)
    elif a.cmd == "listar":
        print(f"Matriz de pedidos — {dados['processo']} ({len(dados['itens'])} item(ns))")
        for it in dados["itens"]:
            print(f"{it['id']:>4} [{it['status']:<11}] {it['tipo']:<11} {it.get('parte') or '-':<14} "
                  f"{it['descricao'][:80]}" + (f"  → {it['onde']}" if it.get("onde") else ""))
        pend = sum(1 for i in dados["itens"] if i["status"] == "pendente")
        print(f"Pendentes: {pend}")
    elif a.cmd == "verificar":
        if not os.path.isfile(a.minuta):
            print(f"[ERRO] minuta inexistente: {a.minuta}")
            sys.exit(2)
        erros, alertas = verificar(dados, open(a.minuta, encoding="utf-8").read(), a.final)
        print(f"[INICIO] matriz {os.path.basename(caminho)} × {os.path.basename(a.minuta)}")
        for e in erros:
            print(f"[ERRO] {e}")
        for al in alertas:
            print(f"[ALERTA] {al}")
        print(f"[FIM] {len(erros)} erro(s), {len(alertas)} alerta(s)")
        sys.exit(1 if erros else 0)


if __name__ == "__main__":
    main()
