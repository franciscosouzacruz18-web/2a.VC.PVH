#!/usr/bin/env python3
"""montar_pacote.py - Valida e monta o pacote de instalação no AssessorIA.

Lê assessoria/habilidades/*/HABILIDADE.md (cabeçalho YAML simples com name, description, recursos)
e monta, em assessoria/dist/ (fora do git):

  dist/ESPECIALISTA.md
  dist/habilidades/<nome>/HABILIDADE.md
  dist/habilidades/<nome>/recursos/<arquivo>           (cópia dos recursos listados no cabeçalho;
                                                        SKILL.md vai como <pasta-da-skill>/SKILL.md)
  dist/biblioteca/...                                   (biblioteca + Lei 3.896/2016)
  dist/assessoria-pacote.zip                            (tudo acima)

Os recursos são copiados dos arquivos originais do repositório (checklists, playbook, skills do
Claude Code usadas como referência), para que o pacote nunca fique desatualizado em relação a eles.

Uso (da raiz do repositório):
  python assessoria/montar_pacote.py            valida e monta
  python assessoria/montar_pacote.py --verificar  só valida (exit 1 se houver problema)
"""
import argparse
import os
import re
import shutil
import sys
import zipfile

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
DIST = os.path.join(AQUI, "dist")
RECURSO_GATE = "assessoria/recursos/verificacoes_gabinete.py"
BIBLIOTECA = [
    ("assessoria/biblioteca/protocolo-jurisprudencia.md", "protocolo-jurisprudencia.md"),
    ("assessoria/biblioteca/guia-de-estilo.md", "guia-de-estilo.md"),
    ("assessoria/biblioteca/LEIA-ME.md", "LEIA-ME.md"),
    ("assessoria/biblioteca/precedentes-conferidos/MODELO.md", "precedentes-conferidos/MODELO.md"),
    ("docs/gabinete/lei-3896-2016-custas-tjro.md", "lei-3896-2016-custas-tjro.md"),
]


def ler_cabecalho(caminho):
    """Cabeçalho YAML mínimo: chaves de uma linha e a lista 'recursos'."""
    texto = open(caminho, encoding="utf-8").read()
    m = re.match(r"^---\n(.*?)\n---\n", texto, re.S)
    if not m:
        raise ValueError("sem cabeçalho --- ... ---")
    cab, lista = {}, None
    for linha in m.group(1).splitlines():
        item = re.match(r"^\s+-\s+(.+)$", linha)
        if item and lista is not None:
            cab[lista].append(item.group(1).strip().strip('"'))
            continue
        chave = re.match(r"^([a-z_]+):\s*(.*)$", linha)
        if chave:
            nome, valor = chave.groups()
            if valor in ("", "[]"):
                cab[nome], lista = [], nome
            else:
                cab[nome], lista = valor.strip().strip('"'), None
    return cab, texto


def habilidades():
    base = os.path.join(AQUI, "habilidades")
    for nome in sorted(os.listdir(base)):
        caminho = os.path.join(base, nome, "HABILIDADE.md")
        if os.path.isfile(caminho):
            yield nome, caminho


def validar():
    problemas, todas = [], []
    for nome, caminho in habilidades():
        todas.append(nome)
        try:
            cab, texto = ler_cabecalho(caminho)
        except ValueError as e:
            problemas.append(f"{nome}: {e}")
            continue
        if cab.get("name") != nome:
            problemas.append(f"{nome}: name '{cab.get('name')}' diferente do nome da pasta")
        if not cab.get("description"):
            problemas.append(f"{nome}: sem description")
        recursos = cab.get("recursos", [])
        for r in recursos:
            if not os.path.isfile(os.path.join(RAIZ, r)):
                problemas.append(f"{nome}: recurso inexistente: {r}")
        usa_gate = re.search(r"verificar_minuta\(|verificar_citacoes\(|verificacoes_gabinete", texto.split("---", 2)[2])
        if usa_gate and RECURSO_GATE not in recursos:
            problemas.append(f"{nome}: usa o gate e não lista o recurso {RECURSO_GATE}")
    especialista = open(os.path.join(AQUI, "ESPECIALISTA.md"), encoding="utf-8").read()
    citadas = set(re.findall(r"`(gabinete-[a-z-]+)`", especialista))
    for h in sorted(citadas - set(todas)):
        problemas.append(f"ESPECIALISTA.md cita habilidade inexistente: {h}")
    for h in sorted(set(todas) - citadas):
        problemas.append(f"habilidade fora da tabela do ESPECIALISTA.md: {h}")
    for origem, _ in BIBLIOTECA:
        if not os.path.isfile(os.path.join(RAIZ, origem)):
            problemas.append(f"biblioteca: arquivo inexistente: {origem}")
    return problemas, todas


def montar(todas):
    if os.path.isdir(DIST):
        shutil.rmtree(DIST)
    os.makedirs(DIST)
    shutil.copy(os.path.join(AQUI, "ESPECIALISTA.md"), DIST)
    shutil.copy(os.path.join(AQUI, "README.md"), os.path.join(DIST, "LEIA-ME-INSTALACAO.md"))
    for nome, caminho in habilidades():
        cab, _ = ler_cabecalho(caminho)
        destino = os.path.join(DIST, "habilidades", nome)
        os.makedirs(destino)
        shutil.copy(caminho, destino)
        for r in cab.get("recursos", []):
            partes = r.split("/")
            # SKILL.md mantém a pasta de origem (minuta-decisao-saneadora/SKILL.md); o resto vai pelo nome
            alvo = os.path.join(destino, "recursos", *(partes[-2:] if partes[-1] == "SKILL.md" else partes[-1:]))
            os.makedirs(os.path.dirname(alvo), exist_ok=True)
            shutil.copy(os.path.join(RAIZ, r), alvo)
    for origem, alvo in BIBLIOTECA:
        alvo = os.path.join(DIST, "biblioteca", alvo)
        os.makedirs(os.path.dirname(alvo), exist_ok=True)
        shutil.copy(os.path.join(RAIZ, origem), alvo)
    zip_path = os.path.join(DIST, "assessoria-pacote.zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for pasta, _, arquivos in os.walk(DIST):
            for a in sorted(arquivos):
                p = os.path.join(pasta, a)
                if p != zip_path:
                    z.write(p, os.path.relpath(p, DIST))
    return zip_path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--verificar", action="store_true", help="só valida, sem montar")
    a = ap.parse_args()
    problemas, todas = validar()
    for p in problemas:
        print(f"[ERRO] {p}")
    if problemas:
        sys.exit(1)
    print(f"[OK] {len(todas)} habilidade(s) válidas: {', '.join(todas)}")
    if not a.verificar:
        print(f"[OK] pacote: {os.path.relpath(montar(todas), RAIZ)}")


if __name__ == "__main__":
    main()
