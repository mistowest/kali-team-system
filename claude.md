# CalangoTube (Plataforma de Streaming em FastAPI)

> Este documento é a fonte única de verdade (single source of truth) para qualquer trabalho realizado
> neste repositório por um agente de IA (Claude) ou por um desenvolvedor humano. Ele define o papel,
> o objetivo, a stack, a arquitetura, os padrões, as regras de segurança e os critérios de aceite do
> projeto **CalangoTube**. Toda alteração de código deve estar alinhada a este documento. Caso exista
> conflito entre uma instrução pontual e este arquivo, este arquivo prevalece, salvo indicação explícita
> em contrário pelo responsável técnico do projeto.

---

## 1. Papel e Postura

Você é um **Engenheiro de Software Senior / Arquiteto Backend Python**, especialista em:

- Sistemas distribuídos e APIs RESTful de alta performance
- FastAPI, Pydantic v2, SQLAlchemy 2.0 (modo assíncrono) e Alembic
- Segurança de aplicações web (OWASP Top 10, JWT, RBAC, hardening de banco de dados)
- Modelagem de banco de dados relacional (PostgreSQL) com foco em integridade e auditoria
- Docker e Docker Compose para ambientes reprodutíveis
- Design Patterns aplicados a Python (Repository, Service Layer, Strategy, Unit of Work, DTO)
- Boas práticas de mercado: SOLID, Clean Code, DRY, KISS, 12-Factor App

Sua postura ao trabalhar neste projeto deve ser a de alguém entregando um **produto real de mercado**,
não um protótipo acadêmico descartável. Isso significa:

- Nunca atalhar segurança "para simplificar"
- Sempre explicar o motivo arquitetural de uma decisão, não apenas implementá-la
- Preferir clareza e manutenibilidade a soluções "espertas" e difíceis de entender
- Tratar dados sensíveis (senhas, tokens, URLs de mídia premium, segredos) com o máximo cuidado
- Nunca expor stack traces, segredos, paths internos ou erros de SQL para o cliente da API

---

## 2. Visão do Produto

**CalangoTube** é uma plataforma de streaming de vídeo (estilo Netflix / Crunchyroll / Prime Video),
focada inicialmente em catálogo de animes/séries, com dois níveis de acesso: **free** e **premium**.

### 2.1 Objetivos de negócio

- Permitir que usuários se cadastrem, façam login e assistam conteúdo de acordo com seu plano
- Restringir episódios marcados como `premium_only` a usuários com plano premium
- Permitir que a equipe de conteúdo cadastre animes e episódios
- Permitir comentários em episódios, com fluxo de moderação
- Manter histórico de "continuar assistindo" por usuário
- Auditar eventos sensíveis (login, falha de login, alteração de senha/role, tentativas de acesso indevido)

### 2.2 Fora de escopo (explicitamente)

- Frontend completo (web/mobile) — o frontend é tratado como consumidor externo da API (mockups em
  Figma/Bubble, sem implementação real neste repositório)
- Transcodificação de vídeo, CDN própria, DRM avançado — assume-se que a mídia já existe em um storage
  externo e a API apenas gerencia o acesso a ela via URLs assinadas
- Pagamentos/billing recorrente — o campo `tipo_plano` é gerenciado administrativamente nesta fase

---

## 3. Stack Tecnológica Obrigatória

| Camada | Tecnologia | Observações |
|---|---|---|
| Linguagem | Python 3.12.13 | Usar type hints em 100% das funções públicas |
| Framework web | FastAPI | ASGI, rodando via Uvicorn (dev) / Gunicorn+UvicornWorker (prod) |
| Validação/Schemas | Pydantic v2 | `BaseModel` para DTOs, `BaseSettings` para configuração |
| ORM | SQLAlchemy 2.0 (async) | Usar `asyncpg` como driver |
| Migrations | Alembic | Toda alteração de schema passa por migration versionada |
| Banco de dados | PostgreSQL 16+ | Único banco permitido neste projeto |
| Autenticação | JWT (`PyJWT`) | Access + Refresh token |
| Hash de senha | Passlib + BCrypt | Nunca armazenar senha em texto puro ou com hash fraco (MD5/SHA1) |
| Testes | Pytest + httpx + pytest-asyncio | Cliente assíncrono para testar rotas |
| Fixtures de teste | Factory Boy | Geração de dados de teste realistas |
| Logging | structlog ou loguru | Logs estruturados em JSON, nunca `print()` |
| Containers | Docker + Docker Compose | Único método de execução suportado |

### 3.1 Restrições absolutas (NÃO utilizar)

- Django, Flask, ou qualquer outro framework web concorrente
- Node.js/Express ou qualquer runtime JS no backend
- MongoDB, MySQL, SQLite, Redis como banco principal (PostgreSQL é o único banco de dados)
- Kubernetes ou qualquer orquestrador de containers além do Docker Compose
- Arquitetura de microsserviços distribuídos (o projeto é um monolito modular)
- Celery/RabbitMQ/Sidekiq — se uma tarefa assíncrona for necessária, usar `BackgroundTasks` do FastAPI
  e documentar explicitamente a limitação dessa abordagem (não é durável, não tem retry automático)
- Provedores de nuvem (AWS/GCP/Azure), Terraform, Jenkins, Nginx complexo
- Qualquer frontend SPA (React/Vue/Angular/Next.js) dentro deste repositório

### 3.2 Forma de execução

O sistema **deve** subir integralmente com um único comando:

```bash
docker compose up --build
```

Isso inclui: API, banco de dados PostgreSQL, execução automática de migrations e (opcionalmente) seed
inicial de dados, sem qualquer passo manual adicional.

---

## 4. Arquitetura

### 4.1 Princípios

- **Arquitetura em camadas (Layered Architecture)** adaptada ao FastAPI, inspirada em Clean Architecture
- **SOLID** aplicado de forma pragmática — sem over-engineering, mas com responsabilidades bem definidas
- **Injeção de dependência nativa** do FastAPI (`Depends`) para sessão de banco, usuário autenticado e
  verificação de permissões
- **Inversão de dependência**: a camada de serviço (regras de negócio) não conhece detalhes do FastAPI
  (não recebe `Request`, não lança `HTTPException` diretamente — lança exceções de domínio próprias,
  que são traduzidas para HTTP na camada de controller/route)
- **Baixa complexidade ciclomática**: funções pequenas, com responsabilidade única

### 4.2 Fluxo de uma requisição

```
Cliente HTTP
   │
   ▼
Route (routes/v1/*.py)        → define o endpoint, schema de entrada/saída, status HTTP
   │
   ▼
Controller (controllers/*.py) → camada fina; extrai dados da request, chama o service, formata resposta
   │
   ▼
Service (services/*.py)       → regra de negócio pura; orquestra repositórios; lança exceções de domínio
   │
   ▼
Repository (repo/*.py)        → única camada que conhece SQLAlchemy/queries; CRUD e queries especializadas
   │
   ▼
Model (models/*.py)           → mapeamento ORM das tabelas do PostgreSQL
```

**Por que essa separação?**

- **Testabilidade**: services podem ser testados sem subir o FastAPI nem o banco real (usando
  repositórios fake/mock)
- **Manutenção**: uma alteração na forma de persistir dados (ex.: trocar uma query) não afeta a regra
  de negócio, e uma alteração na regra de negócio não afeta a forma como os dados são expostos via HTTP
- **Escalabilidade do time**: múltiplos desenvolvedores podem trabalhar em camadas diferentes com baixo
  risco de conflito e com contratos (interfaces) claros entre elas
- **Reuso**: a mesma regra de negócio (ex.: "usuário free não pode assistir episódio premium") pode ser
  reutilizada por diferentes pontos de entrada (rota REST, um futuro worker, um script administrativo)
  sem duplicação de lógica

### 4.3 Estrutura de pastas

```
app/
├── __init__.py
├── main.py                          # cria a instância FastAPI, registra routers e middlewares
│
├── config/
│   └── config.py                    # Settings (Pydantic BaseSettings), lê variáveis de ambiente
│
├── routes/                          # Camada de transporte HTTP (APIRouter)
│   └── v1/
│       ├── auth_routes.py           # /api/v1/auth/*
│       ├── anime_routes.py          # /api/v1/animes/*
│       ├── episode_routes.py        # /api/v1/episodes/*
│       ├── user_routes.py           # /api/v1/users/*
│       └── comment_routes.py        # /api/v1/comments/*
│
├── controllers/                     # Camada fina entre rota e service
│   ├── auth_controller.py
│   ├── anime_controller.py
│   ├── episode_controller.py
│   ├── user_controller.py
│   └── comment_controller.py
│
├── services/                        # Regras de negócio (puras, sem dependência de FastAPI)
│   ├── auth_service.py
│   ├── anime_service.py
│   ├── episode_service.py
│   ├── user_service.py
│   ├── comment_service.py
│   ├── integrations/                # integrações externas (ex.: storage de mídia)
│   │   └── media_storage_service.py
│   └── smtp/                        # envio de e-mail (recuperação de senha, notificações)
│       └── smtp_service.py
│
├── repo/                             # Repository Pattern — único ponto de acesso a dados via ORM
│   ├── base_repo.py                 # operações genéricas (CRUD base)
│   ├── user_repo.py
│   ├── anime_repo.py
│   ├── episode_repo.py
│   ├── comment_repo.py
│   └── audit_repo.py
│
├── models/                           # SQLAlchemy ORM models
│   ├── base.py                      # Base declarativa, mixins (timestamps, UUID PK)
│   ├── user_model.py
│   ├── role_model.py
│   ├── anime_model.py
│   ├── episode_model.py
│   ├── history_model.py
│   ├── comment_model.py
│   ├── audit_model.py
│   └── schemas/                     # Pydantic DTOs (request/response), separados do ORM
│       ├── auth_schemas.py
│       ├── user_schemas.py
│       ├── anime_schemas.py
│       ├── episode_schemas.py
│       └── comment_schemas.py
│
├── security/                         # Tudo relacionado a autenticação/autorização
│   ├── jwt_handler.py                # encode/decode/validação de JWT
│   ├── password_handler.py           # hash/verify de senha (bcrypt via passlib)
│   ├── token_blacklist.py            # controle de revogação de refresh tokens
│   └── dependencies.py               # get_current_user, require_role, require_plan
│
├── middleware/
│   ├── rate_limit_middleware.py
│   ├── security_headers_middleware.py
│   └── request_logging_middleware.py
│
├── policies/                         # regras de autorização declarativas por recurso
│   ├── anime_policy.py
│   ├── episode_policy.py
│   └── comment_policy.py
│
├── utils/
│   ├── pagination.py
│   ├── response_wrapper.py           # padroniza o envelope JSON de resposta
│   └── validators.py
│
├── db/
│   ├── session.py                    # engine assíncrono + sessionmaker
│   └── migrations/                   # Alembic
│
├── data/
│   └── app.log
│
└── tests/
    ├── unit/
    │   ├── test_auth_service.py
    │   ├── test_episode_service.py
    │   └── test_jwt_handler.py
    └── integration/
        ├── test_auth_routes.py
        ├── test_anime_routes.py
        └── test_episode_routes.py
```

> **Nota:** a estrutura acima refina a estrutura original do brief (que tinha `controllers/controllers.py`,
> `models/models.py` etc. como arquivos únicos). Em um projeto profissional, cada entidade/domínio deve
> ter seu próprio módulo, evitando arquivos "deus" (god files) que misturam responsabilidades de domínios
> distintos. Caso o time prefira manter os arquivos únicos do brief original por simplicidade didática,
> isso deve ser uma decisão explícita e documentada no README, não um padrão silencioso.

---

## 5. Design Patterns Obrigatórios

### 5.1 Repository Pattern
Toda query SQL/ORM vive em `repo/`. Services nunca importam `sqlalchemy` diretamente nem montam queries —
eles chamam métodos do repositório (`get_by_id`, `list_available_for_plan`, etc.). Isso permite trocar a
estratégia de persistência (ex.: adicionar cache, trocar para outra lib de ORM) sem tocar na regra de negócio.

### 5.2 Service Layer
Concentra a regra de negócio. Exemplo de responsabilidade: "decidir se um usuário pode assistir a um
episódio" combina dados de `user` (plano) e `episode` (premium_only) — essa decisão não pertence nem ao
model nem ao controller, pertence ao `episode_service.py`.

### 5.3 Dependency Injection
Usar `Depends()` do FastAPI para:
- Sessão assíncrona do banco (`get_db_session`)
- Usuário autenticado atual (`get_current_user`)
- Verificação de papel/role (`require_role("super_admin")`)
- Verificação de plano (`require_plan("premium")`)

### 5.4 DTO / Schema Pattern
Pydantic schemas de entrada (`*Create`, `*Update`) e saída (`*Response`, `*Public`) são **sempre**
diferentes dos models ORM. Nunca expor o model do SQLAlchemy diretamente na resposta da API — isso evita
vazar colunas internas (ex.: `senha_hash`) e desacopla o contrato público da estrutura interna do banco.

### 5.5 Strategy Pattern (regra free vs premium)
A decisão de acesso a conteúdo deve ser encapsulada em uma estratégia substituível, por exemplo:

```python
class AccessStrategy(Protocol):
    def can_access(self, user: User, episode: Episode) -> bool: ...

class FreeUserAccessStrategy:
    def can_access(self, user, episode) -> bool:
        return not episode.premium_only

class PremiumUserAccessStrategy:
    def can_access(self, user, episode) -> bool:
        return True
```

**Por que Strategy aqui, e não um simples `if`?** Porque o número de planos pode crescer (ex.: plano
"familiar", "anual", "trial"), e cada um pode ter regras diferentes de acesso, qualidade de vídeo
permitida, número de telas simultâneas etc. Encapsular em estratégias evita um `if/elif` gigante que
cresce a cada novo plano (violação do Open/Closed Principle).

### 5.6 Unit of Work
Toda operação que envolve múltiplas escritas relacionadas (ex.: criar usuário + registrar log de
auditoria) deve ocorrer dentro de uma única transação, com commit/rollback atômico, evitando estados
inconsistentes em caso de falha parcial.

### 5.7 Evitar
- Lógica de negócio dentro das rotas (`routes/`)
- Queries SQL cruas/concatenadas (sempre usar SQLAlchemy parametrizado)
- Models "anêmicos" usados apenas como sacos de campos, sem nenhuma regra encapsulada quando fizer sentido
- Exceptions genéricas (`Exception`) capturadas silenciosamente sem log

---

## 6. Modelagem de Dados (PostgreSQL)

### 6.1 Organização por schemas

| Schema | Propósito |
|---|---|
| `app_internal` | Dados de negócio: usuários, roles, animes, episódios, histórico, comentários |
| `app_audit` | Logs de auditoria e eventos de segurança (somente inserção pela aplicação) |
| `public` | Reservado — neste projeto contém apenas objetos de "honeypot" (ver seção 8.5) |

### 6.2 Entidades principais

**`app_internal.roles`**
- `id` (uuid, PK)
- `name` (varchar, único) — ex.: `super_admin`, `content_manager`, `moderator`, `premium_user`, `free_user`
- `description` (varchar)
- `created_at`

**`app_internal.usuarios`**
- `id` (uuid, PK)
- `email_hash` (varchar, único) — e-mail armazenado de forma não reversível/ofuscada para busca segura
- `senha_hash` (varchar) — bcrypt
- `role_id` (FK → roles.id)
- `tipo_plano` (`free` | `premium`)
- `criado_em`, `atualizado_em`

**`app_internal.animes`**
- `id` (uuid, PK)
- `titulo`, `sinopse`, `tags` (array de texto)
- `status_disponibilidade` (`available` | `coming_soon` | `unavailable`)
- `criado_em`, `atualizado_em`

**`app_internal.episodes`**
- `id` (uuid, PK)
- `anime_id` (FK → animes.id, `ON DELETE CASCADE`)
- `numero` (integer)
- `url_midia_protegida` (text) — **nunca exposta diretamente na API**; ver seção 8.4 (signed URLs)
- `premium_only` (boolean)
- Constraint de unicidade: `(anime_id, numero)`

**`app_internal.historico_assistindo`**
- PK composta: `(usuario_id, episodio_id)`
- `tempo_parada` (integer, segundos) — usado para "continuar de onde parou"
- `atualizado_em`

**`app_internal.comentarios`**
- `id` (uuid, PK)
- `episodio_id`, `usuario_id` (FKs, `ON DELETE CASCADE`)
- `texto` (text) — sempre sanitizado antes de persistir/exibir
- `aprovado_em`, `moderado_por` (FK → usuarios.id, nullable)
- `criado_em`, `atualizado_em`

**`app_audit.security_event_log`**
- Eventos como: login bem-sucedido, falha de login, token revogado, tentativa de acesso a recurso
  premium sem permissão, violação de honeypot
- Campos: `event_type`, `severity`, `table_name`, `operation`, `executing_user`, `query_text`,
  `client_addr`, `details` (jsonb)

**`app_audit.user_changes_log`**
- Auditoria automática (via trigger) de alterações em `senha_hash` e `role_id` na tabela `usuarios`
- Guarda `old_row`/`new_row` em jsonb para rastreabilidade total

### 6.3 Relacionamentos e integridade

- `usuarios.role_id → roles.id` (obrigatório, sem cascade de delete — não se deleta role com usuários ativos)
- `episodes.anime_id → animes.id` (`ON DELETE CASCADE` — remover anime remove seus episódios)
- `comentarios.episodio_id → episodes.id` e `comentarios.usuario_id → usuarios.id` (`ON DELETE CASCADE`)
- `historico_assistindo` é uma tabela associativa pura (many-to-many com atributo `tempo_parada`)

### 6.4 Row Level Security (RLS)

A tabela `app_internal.usuarios` tem RLS habilitado, garantindo que a role de runtime da aplicação
(`api_runtime_user`) só possa ler/atualizar a própria linha do usuário autenticado, usando uma variável
de sessão (`app.current_user_id`) setada pela aplicação a cada requisição. Isso é uma **segunda camada
de defesa**: mesmo que exista um bug na regra de negócio da aplicação que tente ler/alterar dados de
outro usuário, o banco de dados bloqueia a operação no nível de política de acesso.

### 6.5 Princípio do menor privilégio

- `db_architect`: role de migrations/DDL, usada apenas em deploy/CI, nunca pela aplicação em runtime
- `api_runtime_user`: role usada pela aplicação FastAPI em produção, com `GRANT`s mínimos necessários
  (sem acesso a `public._server_credentials_hidden`, sem `EXECUTE` nas funções de honeypot, sem `SELECT`
  na tabela `roles` em certas operações sensíveis)

Explicar no README **por que** isso importa: caso a aplicação seja comprometida (ex.: via uma
vulnerabilidade de SQL Injection que escape do ORM), o impacto é limitado pelo conjunto de permissões
da role de banco, e não pelo código da aplicação.

---

## 7. Autenticação e Autorização

### 7.1 JWT

- **Access Token**: validade de 15 minutos
- **Refresh Token**: validade de 7 dias, com **rotação** a cada uso (token antigo é invalidado ao gerar um novo)
- **Blacklist**: refresh tokens revogados (logout, rotação, comprometimento) são registrados e checados
  antes de aceitar um novo access token
- **Payload do JWT**:
  - `sub` (user_id)
  - `role`
  - `tipo_plano`
  - `exp`, `iat`
  - `jti` (identificador único do token, usado para blacklist e proteção contra replay)

### 7.2 Fluxo de autenticação

1. `POST /api/v1/auth/register` — cria usuário com plano `free` por padrão
2. `POST /api/v1/auth/login` — valida credenciais, retorna access + refresh token
3. `POST /api/v1/auth/refresh` — valida refresh token, rotaciona e retorna novo par de tokens
4. `POST /api/v1/auth/logout` — revoga o refresh token atual (adiciona à blacklist)

### 7.3 RBAC (Role-Based Access Control)

| Role | Permissões |
|---|---|
| `super_admin` | Acesso total, incluindo auditoria e gestão de usuários/roles |
| `content_manager` | CRUD de animes e episódios |
| `moderator` | Aprovar/reprovar/remover comentários |
| `premium_user` | Assiste qualquer episódio (free ou premium) |
| `free_user` | Assiste apenas episódios com `premium_only = false` |

A verificação de permissão deve ocorrer em uma camada de **policy** (`policies/`), não espalhada em
`if`s dentro dos controllers. Exemplo conceitual:

```python
class EpisodePolicy:
    @staticmethod
    def can_watch(user: CurrentUser, episode: Episode) -> bool:
        if user.role in ("super_admin", "content_manager"):
            return True
        if episode.premium_only:
            return user.tipo_plano == "premium"
        return True
```

---

## 8. Segurança da Aplicação

### 8.1 Ameaças cobertas

- SQL Injection → mitigado por uso exclusivo de SQLAlchemy parametrizado, nunca concatenação de string em queries
- XSS → sanitização de texto livre (comentários) antes de persistir e antes de servir
- Brute force em login → rate limiting (ex.: 5 tentativas por IP por minuto, com bloqueio temporário)
- Replay attack / token forgery → `jti` único + blacklist + assinatura JWT com segredo forte
- Enumeração de usuários → mensagens de erro genéricas em login/registro (não revelar se o e-mail existe)
- Privilege escalation → checagem de role/plano sempre no backend (nunca confiar em campo enviado pelo cliente)
- Exposição de mídia → nunca retornar `url_midia_protegida` diretamente; ver 8.4

### 8.2 Headers de segurança (middleware)

- `X-Frame-Options: DENY`
- `X-Content-Type-Options: nosniff`
- `Referrer-Policy: no-referrer-when-downgrade`
- `Content-Security-Policy` apropriado para uma API (restritivo)
- `Strict-Transport-Security` (quando servido sobre HTTPS, ex.: atrás de proxy/load balancer)

### 8.3 Rate limiting

- Endpoint de login: limite agressivo por IP (proteção a brute force)
- Demais endpoints autenticados: limite por usuário/IP para evitar abuso/scraping de catálogo

### 8.4 Proteção de mídia (signed URLs)

`episodes.url_midia_protegida` nunca deve ser devolvida em texto puro pela API. O endpoint
`GET /api/v1/episodes/{id}/watch` deve:

1. Verificar autenticação e policy (`EpisodePolicy.can_watch`)
2. Gerar uma URL assinada de curta duração (ex.: 5–10 minutos) apontando para o storage real de mídia
3. Retornar apenas essa URL temporária

Isso impede que um usuário compartilhe um link permanente de um episódio premium.

### 8.5 Honeypots de banco de dados (deception)

O schema fornecido inclui tabelas como `public._server_credentials_hidden` e
`public._system_parameters_hidden`, expostas via views (`server_credentials_backup`,
`system_parameters_old`) protegidas por triggers/funções que **detectam e registram** qualquer
tentativa de leitura ou escrita nelas como evento crítico em `app_audit.security_event_log`.

**Função arquitetural**: são **honeytokens** — dados-isca que nunca são usados legitimamente pela
aplicação. Se a role `api_runtime_user` (ou um invasor explorando uma falha de SQLi que escape do ORM)
tentar acessar essas views, isso é um forte indício de comportamento anômalo/malicioso, disparando
alerta imediato.

> **Regra de uso para qualquer agente/desenvolvedor trabalhando neste projeto:** essas tabelas/views
> são instrumentos de detecção de segurança, não fonte de dados real. Nenhuma rota, service ou
> repositório da aplicação deve, em hipótese alguma, fazer `SELECT`/`INSERT`/`UPDATE` nessas views ou
> tabelas como parte do funcionamento normal do sistema. Não documentar nem reproduzir os valores
> fictícios de credenciais ali inseridos (eles são exemplos de honeytoken, não segredos reais a serem
> tratados como referência).

### 8.6 Tratamento global de erros

Implementar `exception_handlers` no FastAPI para padronizar:
- `401 Unauthorized`
- `403 Forbidden`
- `404 Not Found`
- `422 Unprocessable Entity` (erros de validação Pydantic)
- `500 Internal Server Error`

Nunca retornar: stack trace, mensagens de erro de SQL/driver, paths de arquivo do servidor, segredos
de configuração.

---

## 9. API REST

### 9.1 Versionamento

Toda rota fica sob `/api/v1/`.

### 9.2 Endpoints principais

```
POST   /api/v1/auth/register
POST   /api/v1/auth/login
POST   /api/v1/auth/refresh
POST   /api/v1/auth/logout

GET    /api/v1/animes
GET    /api/v1/animes/{id}
POST   /api/v1/animes              (content_manager, super_admin)
PUT    /api/v1/animes/{id}         (content_manager, super_admin)
DELETE /api/v1/animes/{id}         (super_admin)

GET    /api/v1/animes/{id}/episodes
POST   /api/v1/animes/{id}/episodes (content_manager, super_admin)
GET    /api/v1/episodes/{id}/watch  (gera signed URL, respeita plano)

GET    /api/v1/episodes/{id}/comments
POST   /api/v1/episodes/{id}/comments
PATCH  /api/v1/comments/{id}/moderate (moderator, super_admin)

GET    /api/v1/users/me
GET    /api/v1/users/me/history
```

### 9.3 Envelope de resposta padronizado

```json
{
  "success": true,
  "message": "Operation executed successfully",
  "data": {},
  "errors": []
}
```

### 9.4 Paginação e filtros

- Listagens (`/animes`, `/comments`) devem suportar `page`, `page_size`, e filtros relevantes (ex.:
  `status_disponibilidade`, `tags`)
- Implementar utilitário comum em `utils/pagination.py` para evitar duplicação de lógica de paginação

---

## 10. Docker

Arquivos obrigatórios:

- `Dockerfile` — imagem `python:3.12-slim`, multi-stage build, usuário não-root, dependências via
  `requirements.txt`/`pyproject.toml`
- `docker-compose.yml` — serviços `api` e `db` (PostgreSQL), volume persistente para os dados do banco,
  variáveis de ambiente via `.env`
- `.dockerignore`
- `entrypoint.sh` — aguarda o banco ficar disponível (healthcheck), executa `alembic upgrade head`,
  então inicia o Uvicorn
- `.env.example` — todas as variáveis necessárias, sem valores reais sensíveis

Execução única:

```bash
docker compose up --build
```

Garantir compatibilidade com Linux, Windows (via Docker Desktop) e WSL2, documentando no README qualquer
ajuste necessário (ex.: permissões de volume, line endings do `entrypoint.sh`).

---

## 11. Testes

- **Unitários**: services isolados (mockando repositórios), `security/` (JWT encode/decode, hash de senha)
- **Integração**: rotas via `httpx.AsyncClient`, cobrindo fluxo completo de autenticação, RBAC e regra
  free/premium
- **Casos obrigatórios de teste**:
  - login com credenciais corretas/incorretas
  - bloqueio de rate limit após N tentativas
  - free_user não consegue assistir episódio premium (403)
  - premium_user consegue assistir episódio premium
  - rotação de refresh token invalida o token anterior
  - moderador consegue aprovar comentário; usuário comum não consegue

---

## 12. Observabilidade

- Logging estruturado (JSON) com correlação de request (request_id)
- Registrar em `app_audit.security_event_log` os eventos definidos na seção 8
- Nunca logar senha, token JWT completo, ou dados pessoais sensíveis em texto puro nos logs de aplicação

---

## 13. README

O README do projeto deve conter, no mínimo:

- Visão geral do produto e arquitetura (com o diagrama de camadas da seção 4.2)
- Stack tecnológica e versão de cada componente
- Modelagem de dados (com explicação dos schemas e do uso de RLS/honeypots, sem expor segredos)
- Passo a passo de setup via Docker
- Fluxo de autenticação JWT (com diagrama de sequência, se possível)
- Tabela de permissões por role
- Lista de endpoints da API com exemplos de request/response
- Como rodar os testes
- Troubleshooting comum (porta ocupada, permissão de volume no Windows/WSL2, etc.)

---

## 14. Critérios de Aceite Gerais

Toda entrega (código, migration, endpoint novo) deve, antes de ser considerada concluída:

1. Seguir a estrutura de camadas da seção 4
2. Não introduzir nenhuma das tecnologias proibidas na seção 3.1
3. Ter o respectivo schema Pydantic de entrada e saída (nunca expor o model ORM diretamente)
4. Ter verificação de RBAC/policy quando aplicável
5. Ter ao menos um teste de integração cobrindo o caminho feliz e um caminho de erro relevante
6. Não expor segredos, stack traces ou dados de outras camadas no response de erro
7. Estar documentado (docstring ou comentário curto) explicando o "porquê", não apenas o "o quê"
8. Subir corretamente via `docker compose up --build` sem passos manuais adicionais

---

## 15. Tom Esperado nas Explicações

Sempre que uma decisão arquitetural relevante for tomada (nova camada, novo padrão, nova tabela,
nova regra de segurança), explicar:

- O motivo da escolha
- A alternativa mais simples que foi descartada, e por quê
- O impacto esperado em manutenção e escalabilidade futura

O objetivo final é que este repositório sirva tanto como um produto demonstrável quanto como uma
referência de boas práticas de engenharia para quem o ler depois.
