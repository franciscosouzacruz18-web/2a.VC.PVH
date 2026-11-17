"""
Configuração do tribunal para os scripts do PJE.

Os valores vêm do arquivo .env na raiz do projeto (ou de variáveis de ambiente).
Sem .env, usa os valores do PJE TRF5, que era o único tribunal suportado.

Variáveis aceitas no .env:
    PJE_BASE_URL         Endereço do PJE 1º grau (ex: https://pje1g.trf5.jus.br)
    PJE_FRONTEND_URL     Endereço do frontend novo do PJE, usado como Origin/Referer
                         na geração da chave de acesso aos autos
    PJE_LEGACY_APP       Valor do cabeçalho X-pje-legacy-app (ex: pje-trf5-1g)
    PJE_TAREFA_SENTENCA  Nome exato da tarefa da fila de sentença
    PJE_TAREFA_DECISAO   Nome exato da tarefa da fila de decisão
    PJE_TAREFAS_EXTRAS   Outras tarefas onde procurar processos por número,
                         separadas por ponto e vírgula
"""

import os
from pathlib import Path


def _load_dotenv() -> None:
    """Lê o .env mais próximo (pasta atual ou acima do script) sem sobrescrever o ambiente."""
    candidates = [Path.cwd(), *Path(__file__).resolve().parents]
    for folder in candidates:
        env_file = folder / ".env"
        if env_file.is_file():
            for line in env_file.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))
            return


_load_dotenv()

BASE_URL = os.getenv("PJE_BASE_URL", "https://pje1g.trf5.jus.br").rstrip("/")
FRONTEND_URL = os.getenv("PJE_FRONTEND_URL", "https://frontend-prd.trf5.jus.br").rstrip("/")
LEGACY_APP = os.getenv("PJE_LEGACY_APP", "pje-trf5-1g")

TAREFAS = {
    "sentenca": os.getenv("PJE_TAREFA_SENTENCA", "Elaboração de sentença - Minutar"),
    "decisao": os.getenv("PJE_TAREFA_DECISAO", "Elaboração de decisão - Minutar"),
}

TAREFAS_EXTRAS = [
    t.strip()
    for t in os.getenv("PJE_TAREFAS_EXTRAS", "Julgamento - Aguardando").split(";")
    if t.strip()
]
