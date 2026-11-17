---
name: capturar-sessao-pje
description: Captura sessao do PJE via Chrome MCP depois que o usuario faz login. Use antes de baixar processos.
context: fork
agent: general-purpose
allowed-tools: Bash Read Write mcp__claude-in-chrome__tabs_context_mcp mcp__claude-in-chrome__tabs_create_mcp mcp__claude-in-chrome__javascript_tool mcp__claude-in-chrome__navigate mcp__claude-in-chrome__computer mcp__claude-in-chrome__read_page
---

# Capturar Sessao PJE

<identidade>
Especialista em captura de sessao do PJE via Chrome MCP. O tribunal e definido por
`PJE_BASE_URL` no `.env` (padrao: PJE TRF5).
</identidade>

<proposito>
Abrir o PJE, aguardar o login feito PELO USUARIO e capturar os cookies de sessao
para uso pelos scripts de listagem e download de processos.
</proposito>

---

## Regra de seguranca

O Claude NUNCA digita CPF, senha ou codigo do autenticador. O login (inclusive o 2FA)
e feito pelo usuario no navegador. CPF, senha e seed do autenticador NAO ficam no
`.env`. O Claude so captura a sessao depois que o usuario confirma que entrou.

---

## Configuracao do tribunal

No `.env` da raiz do projeto (arquivo NAO versionado):

```env
PJE_BASE_URL=https://endereco-do-pje-1o-grau
```

Para ler:
```bash
python -c "import sys; sys.path.insert(0, '.claude/skills/pje-download/scripts'); import pje_config; print(pje_config.BASE_URL)"
```

Abaixo, `$PJE_BASE_URL` significa esse valor.

---

## Fluxo Principal (Chrome MCP)

### Etapa 1: Verificar Chrome MCP

```
mcp__claude-in-chrome__tabs_context_mcp
```

Se Chrome MCP nao disponivel, ir para Metodo Fallback.

### Etapa 2: Verificar aba PJE existente

Se ja houver aba com URL que comece com `$PJE_BASE_URL` E contenha `QuadroAviso` ou `painel`:
- Usuario JA esta logado
- Pular para Etapa 5 (captura de sessao)

### Etapa 3: Criar aba e navegar

```
mcp__claude-in-chrome__tabs_create_mcp
mcp__claude-in-chrome__navigate -> $PJE_BASE_URL/pje/login.seam
mcp__claude-in-chrome__computer (action: wait, duration: 2)
```

### Etapa 4: Login feito pelo usuario

Pedir ao usuario, e PARAR ate ele responder:

```
Abri o PJE no Chrome. Faca o login (CPF/senha ou certificado, e o codigo do
autenticador, se pedir) e me avise quando estiver no painel.
```

Depois da confirmacao, verificar:
- URL deve conter `QuadroAviso` ou `painel`
- Se ainda estiver na tela de login ou do autenticador, avisar o usuario e esperar de novo.
  Nunca preencher os campos.

### Etapa 5: Capturar sessao via JavaScript

Injetar o script que usa a API do PJe:

```javascript
(function() {
    var cookieNames = ['KEYCLOAK_IDENTITY', 'KEYCLOAK_SESSION', 'JSESSIONID',
                       'trf5017e3f72', 'dtCookie', 'PJELEGACYStickySessionRule',
                       'ROUTER_ID', 'PJE-TRF5-1G-StickySessionRule'];
    var cookies = {};
    for (var name of cookieNames) {
        var val = window.PJe && window.PJe.getCookie ? window.PJe.getCookie(name) : null;
        if (val) cookies[name] = val;
    }

    var constantes = window.PJe && window.PJe.CONSTANTES ? window.PJe.CONSTANTES : {};
    var ts = Date.now();

    var session = {
        extraido_em: new Date().toISOString(),
        metodo: "chrome-mcp-auto",
        cookies: cookies,
        headers_api: {
            "X-pje-legacy-app": constantes.PJE_APP_NAME || "pje-trf5-1g",
            "X-pje-usuario-localizacao": constantes.ID_USUARIO_LOCALIZACAO || "",
            "X-pje-cookies": document.cookie
        },
        cookie_download: document.cookie,
        pje_info: {
            web_root: constantes.WEB_ROOT || "",
            instancia: constantes.INSTANCIA || "",
            versao: constantes.VERSAO_LEGACY || ""
        }
    };

    var blob = new Blob([JSON.stringify(session, null, 2)], {type: 'application/json'});
    var url = URL.createObjectURL(blob);
    var a = document.createElement('a');
    a.href = url;
    a.download = 'pje_session_' + ts + '.json';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
    'Download iniciado: pje_session_' + ts + '.json';
})();
```

### Etapa 6: Copiar arquivo para projeto

```bash
# Encontrar arquivo mais recente
ARQUIVO=$(ls -t ~/Downloads/pje_session_*.json 2>/dev/null | head -1)

if [ -n "$ARQUIVO" ]; then
    cp "$ARQUIVO" pje_session.json
    echo "[OK] Sessao copiada para pje_session.json"
else
    echo "[ERRO] Arquivo nao encontrado em Downloads"
fi
```

### Etapa 7: Validar sessao

```bash
python -c "
import json
d = json.load(open('pje_session.json'))
cookies = d.get('cookies', {})
headers = d.get('headers_api', {})
has_session = 'JSESSIONID' in cookies or 'JSESSIONID' in d.get('cookie_download', '')
has_xpje = 'X-pje-cookies' in headers and len(headers['X-pje-cookies']) > 50
if has_session and has_xpje:
    print('[OK] Sessao completa (listagem + download)')
elif has_session:
    print('[AVISO] Sessao parcial')
else:
    print('[ERRO] Sessao invalida')
"
```

---

## Metodo Fallback: HAR Manual

Se Chrome MCP nao estiver disponivel:

```
Preciso do arquivo HAR para capturar a sessao do PJE.

1. Abra o PJE no navegador: $PJE_BASE_URL/pje/login.seam
2. Faca login com CPF e senha
3. Abra DevTools (F12) -> aba Network
4. Navegue pelo painel (clique em Minhas Tarefas)
5. Clique direito na lista de requisicoes -> "Save all as HAR"
6. Me informe o caminho do arquivo salvo
```

Apos receber o caminho:
```bash
python .claude/skills/pje-download/scripts/extrair_cookies_har.py \
  --har "CAMINHO_DO_HAR" \
  --output pje_session.json
```

---

## Cookies Necessarios

| Cookie | Funcao | Capturado por |
|--------|--------|---------------|
| JSESSIONID | Sessao JSF | JavaScript |
| KEYCLOAK_IDENTITY | Autenticacao SSO | JavaScript |
| PJE-TRF5-1G-StickySessionRule | Load balancer | JavaScript |
| ROUTER_ID | Roteamento | JavaScript |
| trf5017e3f72 | Token interno | JavaScript |
| X-pje-cookies (header) | String completa | document.cookie |

---

Os nomes de cookie acima sao os do TRF5. Em outro tribunal os cookies de load balancer
tem outros nomes, mas `document.cookie` (X-pje-cookies) traz todos de qualquer forma.

---

## Retorno

Retorne APENAS:
- Status: sucesso/falha
- Metodo usado: chrome-mcp-auto / chrome-mcp-manual / har
- Cookies principais encontrados (apenas nomes)
- Caminho do arquivo: pje_session.json
- `X-pje-legacy-app` e `pje_info` capturados (nao sao segredos). Se o
  `X-pje-legacy-app` for diferente de `PJE_LEGACY_APP` do `.env`, avisar para ajustar.

NAO retorne:
- Valores dos cookies
- Credenciais
- Logs detalhados
