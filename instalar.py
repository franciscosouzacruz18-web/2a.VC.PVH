"""
Prepara o SuperJurista neste computador, depois de clonar o repositório.

Uso (na pasta do projeto):
    python instalar.py

O que faz:
  1. Instala os pacotes Python de requirements.txt (com mcp < 2).
  2. Cria as pastas data/sentenca e data/decisao.

O .mcp.json já vem no repositório com caminhos relativos e vale em qualquer
computador (e nas sessões na nuvem). Pode rodar de novo quando quiser.
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def install_packages() -> None:
    print("[1/2] Instalando pacotes Python...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "--quiet",
                           "-r", str(ROOT / "requirements.txt")])
    print("      ok")


def create_data_dirs() -> None:
    print("[2/2] Criando pastas de dados...")
    for sub in ("sentenca", "decisao"):
        (ROOT / "data" / sub).mkdir(parents=True, exist_ok=True)
    print("      ok")


if __name__ == "__main__":
    install_packages()
    create_data_dirs()
    print("\nPronto. Abra uma sessão NOVA do Claude Code nesta pasta.")
