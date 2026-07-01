# Wazuh, Active Response, honeypots e acesso seguro de fonte

Esta rodada adiciona os itens descritos em `Texto colado(262).txt` ao sistema de forma defensiva e production-safe.

## 1. Fluxo de eventos para SIEM

A aplicação grava eventos normalizados em JSONL no caminho configurado por:

```env
SECURITY_SIEM_JSON_LOG_PATH=/app/data/logs/security-events.jsonl
SECURITY_WAZUH_APP_NAME=calangotube-web
```

Cada evento contém `app`, `type`, `event_type`, `client_addr`, `src_ip`, `severity`, `score`, `interpretation`, `action_taken` e `details`. O Wazuh consegue ler o arquivo montado em `docker-compose.siem.yml` em `/var/ossec/calangotube-logs/security-events.jsonl`.

## 2. Regras Wazuh incluídas

Arquivos adicionados:

- `siem/wazuh/decoders/local_decoder.xml`
- `siem/wazuh/rules/local_rules.xml`
- `siem/wazuh/manager/ossec.conf.snippet.xml`
- `siem/wazuh/active-response/bin/smart-docker-block.py`
- `siem/wazuh/tests/*.json`

As regras cobrem:

- honeypot de rota;
- bait de preço client-side;
- bait item estilo Club Penguin;
- uso inválido de chave de acesso seguro;
- uso válido de chave de acesso seguro, para conferência do SOC;
- bloqueio de IP pela aplicação.

## 3. Active Response no Docker Host

O script `smart-docker-block.py` foi desenhado para rodar no Wazuh Agent instalado no host Docker, não dentro do container da aplicação.

Instalação sugerida no host:

```bash
sudo install -o root -g wazuh -m 0750 \
  siem/wazuh/active-response/bin/smart-docker-block.py \
  /var/ossec/active-response/bin/smart-docker-block.py
```

Ele usa a chain `DOCKER-USER`, que é o ponto correto para bloquear tráfego antes de chegar aos containers Docker.

O script:

- rejeita IP privado/local/reservado;
- consulta reputação simples por país/ISP/ASN;
- bloqueia IP fora do Brasil;
- bloqueia hosting/VPN/proxy/datacenter;
- permite IP residencial brasileiro conhecido;
- bloqueia BR desconhecido por padrão, conforme política `SMART_BLOCK_UNKNOWN_BR=true`.

Variáveis úteis no host:

```bash
SMART_BLOCK_UNKNOWN_BR=true
SMART_BLOCK_DRY_RUN=false
SMART_BLOCK_IP_API='http://ip-api.com/json/{ip}?fields=status,countryCode,isp,org,as,proxy,hosting,query'
```

## 4. Acesso seguro a fonte limpa

A rota `/__source/<asset>?q=<token>` foi adicionada no Nginx e encaminhada para a API.

A aplicação valida `q` com HMAC-SHA256, TTL curto e `nonce`. Não há senha estática na URL. O token é gerado localmente pelo operador:

```bash
SOURCE_ACCESS_TOKEN_SECRET_FILE=./secrets/source_access_token_secret.txt \
PUBLIC_BASE_URL=https://seu-site.com \
python scripts/generate_secure_source_url.py web/static/js/api/client.js --subject gabriel
```

Se o token for válido, a API entrega o arquivo limpo permitido dentro de `web/static` ou `web/public`. Se o token for inválido, expirado ou adulterado, a API retorna um decoy, registra `secure_key_access` no SIEM e pode bloquear o IP automaticamente.

Configurações:

```env
SOURCE_ACCESS_ENABLED=false
SOURCE_ACCESS_TOKEN_SECRET_FILE=/run/secrets/source_access_token_secret
SOURCE_ACCESS_TOKEN_TTL_SECONDS=300
SOURCE_ACCESS_AUTO_BLOCK_FAILURES=true
```

## 5. Build seguro do frontend

O Nginx agora copia `web/dist`, não `web/static`/`web/public` diretamente. Gere `web/dist` com:

```bash
python scripts/build_secure_frontend.py
```

Esse build é conservador: remove comentários e reduz legibilidade sem quebrar módulos JS. Ele não promete segredo criptográfico no browser, porque todo código executado no navegador pode ser inspecionado por um atacante persistente.

## 6. Testes do Wazuh

No Wazuh Manager:

```bash
/var/ossec/bin/wazuh-logtest
```

Cole:

```bash
cat siem/wazuh/tests/honeypot-log.json
cat siem/wazuh/tests/secure-key-failed.json
```

Resultados esperados:

- honeypot internacional deve acionar regra `100012` quando GeoIP indicar país diferente de BR;
- bait de preço deve acionar `100013`;
- bait item deve acionar `100014`;
- chave inválida deve acionar `100020`;
- chave válida deve acionar `100021` sem Active Response automático.

## 7. Política de segurança

Honeypots de alta interação não foram colocados dentro do ambiente produtivo. Essa decisão é intencional: alta interação deve ficar isolada em rede/conta/VPC separada para evitar pivot para sistemas reais.

O sistema implementa honeypots de baixa interação, honeytokens e baits de regra de negócio dentro da aplicação, que são adequados para produção quando bem monitorados.

## 8. Revogação de chave de acesso seguro

Se o Wazuh disparar `secure_key_access` com `status=success` e ninguém da equipe reconhecer o acesso, trate a chave como comprometida:

```bash
# 1. Bloqueie o IP no host Docker se ainda não foi bloqueado
sudo iptables -I DOCKER-USER -s <IP_SUSPEITO> -j DROP

# 2. Gire a chave localmente
./scripts/rotate_source_access_secret.sh ./secrets/source_access_token_secret.txt

# 3. Recrie somente a API para recarregar o secret
docker compose up -d --no-deps api
```

A URL antiga deixa de validar assim que a API recarrega a nova chave.
