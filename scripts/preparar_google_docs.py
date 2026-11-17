#!/usr/bin/env python3
"""Prepare pipeline outputs for publication as Google Docs (deterministic, no LLM).

For each requested Markdown output it:
  1. checks the file exists and is not empty;
  2. converts it to HTML with md_para_html.convert (Drive turns that HTML into a
     native Google Doc on upload);
  3. prints one line per document with the Doc title and a Drive file reference
     ("sha256:<hex>:<absolute path>"), so the orchestrator can upload it with
     mcp__Google_Drive__create_file WITHOUT reading the content into context.

Output (stdout), one line per document, tab-separated:
    DOC<TAB><title><TAB><file reference>
plus a final line with the Drive folder id and name:
    PASTA<TAB>1Uhytvx_PQK3-eL_DPYra9H3o8TyN9CcD<TAB>SuperJurista - Respostas da IA
Exit 1 if any requested file is missing or empty (nothing is printed as DOC).

Usage:
    python scripts/preparar_google_docs.py data/sentenca/<numero> \
        --doc "sentenca.md=Sentença"
    python scripts/preparar_google_docs.py data/decisao/<numero> \
        --doc "embargos-minuta.md=Embargos - Minuta" \
        --doc "embargos-analise.md=Embargos - Análise"
"""
import argparse
import datetime as dt
import hashlib
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from md_para_html import convert  # noqa: E402

PASTA_DRIVE = "SuperJurista - Respostas da IA"
PASTA_ID = "1Uhytvx_PQK3-eL_DPYra9H3o8TyN9CcD"
NUMERO_RE = re.compile(r"\d{7}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("workspace", help="Pasta do processo (data/<tipo>/<numero>)")
    ap.add_argument("--doc", action="append", required=True, metavar="SUFIXO=ROTULO",
                    help='Sufixo do arquivo (sem o hífen inicial) e rótulo do Doc, ex.: "sentenca.md=Sentença" (repetível)')
    ap.add_argument("--numero", help="Número do processo (padrão: extraído do nome da pasta)")
    ap.add_argument("--data", default=dt.date.today().isoformat(), help="Data no título (AAAA-MM-DD); vazio = sem data (versão final)")
    args = ap.parse_args()

    ws = Path(args.workspace).resolve()
    if not ws.is_dir():
        print(f"ERRO: workspace inexistente: {ws}", file=sys.stderr)
        return 1
    numero = args.numero
    if not numero:
        m = NUMERO_RE.search(ws.name)
        if not m:
            print(f"ERRO: não achei o número CNJ no nome da pasta: {ws.name}; use --numero", file=sys.stderr)
            return 1
        numero = m.group(0)

    pending = []
    errors = []
    for spec in args.doc:
        if "=" not in spec:
            errors.append(f"--doc sem '=': {spec}")
            continue
        suffix, label = (s.strip() for s in spec.split("=", 1))
        if not suffix.startswith("-"):
            suffix = "-" + suffix
        src = ws / f"{numero}{suffix}"
        if not src.is_file() or src.stat().st_size == 0:
            errors.append(f"arquivo ausente ou vazio: {src}")
            continue
        pending.append((src, label))

    if errors:
        for e in errors:
            print(f"ERRO: {e}", file=sys.stderr)
        return 1

    for src, label in pending:
        title = f"{numero} - {label}" + (f" ({args.data})" if args.data else "")
        out = src.with_suffix(".html")
        out.write_text(convert(src.read_text(encoding="utf-8"), title), encoding="utf-8")
        digest = hashlib.sha256(out.read_bytes()).hexdigest()
        print(f"DOC\t{title}\tsha256:{digest}:{out.as_posix()}")
    print(f"PASTA\t{PASTA_ID}\t{PASTA_DRIVE}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
