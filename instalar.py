"""
Prepara o SuperJurista neste computador, depois de clonar o repositório.

Uso (na pasta do projeto):
    python instalar.py

O que faz:
  1. Instala os pacotes Python (com mcp < 2: os servidores MCP usam a API 1.x).
  2. Gera o .mcp.json com o caminho absoluto deste computador.
  3. Cria as pastas data/sentenca e data/decisao.

Pode rodar de novo quando quiser: não apaga nada.
"""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

PACKAGES = [
    "mcp<2", "httpx", "pydantic", "tenacity", "requests", "beautifulsoup4",
    "pdfplumber", "PyPDF2", "pdf2image", "pytesseract",
]
MCP_SERVERS = ["bnp-api", "cjf-jurisprudencia", "tcu-jurisprudencia", "tjsc-eproc", "tnu-eproc"]


def install_packages() -> None:
    print("[1/3] Instalando pacotes Python...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "--quiet", *PACKAGES])
    print("      ok")


def write_mcp_json() -> None:
    print("[2/3] Registrando servidores MCP no .mcp.json...")
    path = ROOT / ".mcp.json"
    config = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    servers = config.setdefault("mcpServers", {})
    for name in MCP_SERVERS:
        script = ROOT / ".claude" / "mcp-servers" / name / "server.py"
        servers[name] = {"command": "python", "args": [str(script)]}
    path.write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"      ok ({len(MCP_SERVERS)} servidores, caminho {ROOT})")


def create_data_dirs() -> None:
    print("[3/3] Criando pastas de dados...")
    for sub in ("sentenca", "decisao"):
        (ROOT / "data" / sub).mkdir(parents=True, exist_ok=True)
    print("      ok")


if __name__ == "__main__":
    install_packages()
    write_mcp_json()
    create_data_dirs()
    print("\nPronto. Abra uma sessão NOVA do Claude Code nesta pasta e aprove os servidores MCP.")
