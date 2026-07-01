# Remediação dos 18 achados da revisão SAST

Escopo: correções estáticas aplicadas sem DAST e sem execução da aplicação como alvo HTTP.

## Correções aplicadas

1. `X-Forwarded-For` agora é sobrescrito pelo Nginx com `$remote_addr`; a API rejeita cadeias com vírgula e não confia no primeiro IP controlável pelo cliente.
2. A migration `20260630_fix_review_findings` deixou de recriar colunas/índice já presentes no baseline.
3. O bootstrap Postgres agora cria usuário de migration separado e usuário runtime sem ownership do banco nem `CREATE` no schema `public`.
4. A imagem de produção instala `requirements.prod.lock`, sem dependências de teste/desenvolvimento, e `.dockerignore` exclui testes do runtime.
5. Compose/Dockerfiles não possuem fallback tag-only para imagens base; os argumentos de imagem exigem refs digest-pinned via `@sha256:`.
6. Replay de refresh token dentro de pequena janela de concorrência legítima é rejeitado sem revogação global por `session_version`; expirados também não derrubam sessões.
7. `Range` aberto, múltiplo ou sem fim explícito é rejeitado; somente `bytes=start-end` dentro de `MEDIA_MAX_RANGE_BYTES` é aceito.
8. Segmentos HLS agora precisam existir na allowlist derivada da playlist validada.
9. Tags HLS com `URI=` são rejeitadas até haver suporte seguro de reescrita autenticada.
10. Atualização de número de episódio valida o estado final: número novo mais mídia persistida ou nova mídia.
11. Contas `deleted` não podem ser reativadas pelo endpoint genérico de status.
12. Alterações de status exigem motivo explícito e registram `old_status`, `new_status` e razão.
13. Redis não recebe mais senha como argumento direto do processo `redis-server`; a configuração é escrita em arquivo temporário restrito e o healthcheck usa `REDISCLI_AUTH`.
14. `DATABASE_URL` prioriza `POSTGRES_APP_USER` e `POSTGRES_APP_PASSWORD` quando definidos, reduzindo divergência fora do Compose.
15. Edição de comentário pelo usuário usa lock pessimista e incrementa `moderation_version`, evitando corrida com moderação.
16. Limite de comentário foi unificado em 500 caracteres no frontend e backend.
17. `anime-card` aceita apenas URLs de imagem da mesma origem.
18. Frontend de comentários não depende mais de `usuario_id` em DTO público.

## Validação estática realizada

- `python -m compileall -q app`
- Parse YAML de `docker-compose.yml`
- Instanciação de `Settings` em modo produção com variáveis hardened e imagens digest-pinned sintéticas
- `scripts/verify_supply_chain.py` com refs `@sha256:` sintéticas
- Greps de regressão para padrões antigos críticos: `proxy_add_x_forwarded_for`, duplicidade de migration, grants indevidos para app runtime, dependências dev no lock de produção e ranges abertos.

## Observações operacionais

- Os digests reais das imagens devem ser preenchidos no `.env`/CI com valores aprovados pelo pipeline.
- O usuário de migration deve rodar `alembic upgrade head`; a API deve usar apenas o usuário runtime.
- A política HLS atual é propositalmente restritiva: playlists com `URI=` em tags serão rejeitadas até a implementação de reescrita autenticada segura para essas tags.
