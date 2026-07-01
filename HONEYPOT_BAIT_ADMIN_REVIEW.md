# Honeypots contextuais, painel falso e bait anime

Esta rodada ajusta os honeypots para fazerem sentido no domínio do CalangoTube. A prioridade é baixa interação, alta telemetria e baixo risco operacional. Honeypots de alta interação continuam fora do processo produtivo da aplicação, porque podem virar ponto de pivot se compartilharem banco, rede ou host com produção.

## Painel administrativo real e painel falso

O painel/fluxo operacional real foi movido para rotas menos previsíveis no Nginx:

- `/_ops/admin-mfa`
- `/_ops/dashboard`

A proteção real continua sendo autenticação, role, recent auth, admin step-up e Strong MFA. O caminho oculto é apenas redução de superfície e não substitui autorização.

As rotas bait abaixo agora são encaminhadas para a API e geram eventos SIEM:

- `/admin`
- `/admin/login`
- `/administrator`
- `/adm`
- `/painel-admin`
- `/painel-administrativo`

`GET` retorna um painel administrativo falso. `POST` registra tentativa de login. A credencial bait `admin:admin` exibe a página de taunt solicitada com iframe do YouTube e gera `honeypot_fake_admin_login_success` com severidade crítica. Credenciais diferentes geram `honeypot_fake_admin_login_failed`.

## Anti-inspeção nos honeypots

O arquivo `/static/js/honeypot-guard.js` é carregado nas páginas bait e aplica dissuasões client-side:

- bloqueio de menu de contexto;
- bloqueio de atalhos comuns como F12, Ctrl+Shift+I/J/C, Ctrl+U e Ctrl+S;
- detecção heurística de DevTools por diferença de dimensões da janela;
- detecção de tentativa de tamper do iframe bait;
- envio de sinal para `/api/v1/security/bait/client-tamper`.

Limitação: nenhum site consegue impedir de forma garantida o DevTools, o mute da aba, extensões do navegador ou controles do sistema operacional. Essa camada é apenas dissuasão, telemetria e correlação para SIEM.

## Bait anime estilo Club Penguin

A aplicação agora possui identificadores de anime deliberadamente indisponíveis e nunca retornados pelo catálogo público. Qualquer acesso direto a eles indica enumeração, manipulação de URL, automação ou trapaça de fluxo.

IDs/slugs bait atuais:

- `00000000-0000-4000-8000-00000000ba17`
- `11111111-1111-4111-8111-11111111ba17`
- `oni-internal-premium-archive`
- `calango-staff-unreleased-cut`
- `shadow-admin-bait-ova`

Endpoints afetados:

- `GET /api/v1/animes/{bait}`
- `GET /api/v1/animes/{bait}/episodes`
- página frontend `/anime/{bait}`, que chama a API acima.

Evento gerado:

- `bait_anime_access_attempt`

A resposta ao cliente continua genérica (`404 Anime not found`) para não confirmar a isca.

## Honeypots contextuais adicionais

Foram adicionadas rotas que combinam com a aplicação e com scanners comuns:

- webhooks falsos de integrações;
- export administrativo falso;
- backup administrativo falso;
- audit download falso;
- checkout/premium/price bait;
- campos ocultos em login/cadastro (`website_url`);
- detecção de parâmetros proibidos como `role_id`, `tipo_plano`, `client_price`, `premium_price` e `bait_item`.

## Wazuh

Novas regras adicionadas em `siem/wazuh/rules/local_rules.xml`:

- `100015`: login bem-sucedido no painel admin falso;
- `100016`: visualização do painel admin falso;
- `100017`: acesso ao bait anime;
- `100018`: sinal anti-inspeção client-side;
- `100019`: tampering em campos bait no login.

O snippet `siem/wazuh/manager/ossec.conf.snippet.xml` foi atualizado para acionar Active Response nas regras de alta confiança.

## Testes manuais recomendados

Use `wazuh-logtest` com:

- `siem/wazuh/tests/fake_admin_success.json`
- `siem/wazuh/tests/bait_anime_access.json`
- `siem/wazuh/tests/client_tamper.json`

Testes de aplicação, sem DAST agressivo:

```bash
curl -i https://seu-site.com/admin
curl -i -X POST https://seu-site.com/admin -d 'username=admin&password=admin'
curl -i https://seu-site.com/api/v1/animes/oni-internal-premium-archive
```

Em produção, execute esses testes somente a partir de IP controlado e com blocklist em modo observação ou com desbloqueio administrativo preparado.
