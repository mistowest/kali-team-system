# CalangoTube — Single Source of Truth (CLAUDE.md)

> Este documento é a **fonte única de verdade** para qualquer trabalho realizado neste repositório
> por um agente de IA (Claude) ou por um desenvolvedor humano. Ele define o papel, o objetivo,
> a stack, a arquitetura, os padrões, as regras de segurança e os critérios de aceite do projeto
> **CalangoTube**. Toda alteração de código deve estar alinhada a este documento.
>
> Caso exista conflito entre uma instrução pontual e este arquivo, **este arquivo prevalece**,
> salvo indicação explícita em contrário pelo responsável técnico do projeto.
>
> **Última revisão:** Junho 2026 — frontend migrado de Astro para **HTML, CSS e JavaScript puros**,
> mantendo (e reforçando) todas as medidas de segurança originais.

---

## 0. Overview do Repositório (Estado Atual)

> **Leia esta seção antes de qualquer trabalho.** Ela descreve o que **já existe** no repositório
> e o que **ainda precisa ser feito**, evitando reescritas desnecessárias.

### 0.1 O que já está pronto

| Camada | Status | Localização |
|---|---|---|
| Backend FastAPI (`app/`) | ✅ **Implementado** | `app/` — ver overview na seção 4 |
| Schema PostgreSQL | ✅ **Atualizado** (Jun 2026) | `db/schema.sql` — ver seção 6 |
| Honeypots de banco | ✅ Implementados | `public._server_credentials_hidden`, `public._system_parameters_hidden` |
| Docker Compose | ✅ Implementado | `docker-compose.yml` |
| Migrations Alembic | ✅ Implementadas | `app/db/migrations/` |
| Frontend HTML/CSS/JS puro (`web/`) | 🔄 **Em andamento** (migração de Astro) | `web/src/` — ver seção 5 |
| Suite de testes de segurança | ❌ **A implementar** | `app/tests/security/` — ver seção 11 |

### 0.2 O que o agente deve fazer ao iniciar uma tarefa

1. **Ler este arquivo inteiro** antes de escrever qualquer código
2. **Fazer overview do `app/`** (seção 0.3) para entender o estado atual da API
3. **Não reescrever** o que já está pronto — apenas estender, corrigir ou integrar, conforme necessário
4. **Não introduzir** nenhuma tecnologia proibida (seção 3.1)
5. **Consultar a seção de design** (seção 5.4) antes de criar qualquer componente frontend (veja também em `figma/`, há assets de design)
6. **Nunca reintroduzir Astro, React, ou qualquer framework/bundler de frontend** — a stack atual é deliberadamente HTML + CSS + JavaScript vanilla, servidos estaticamente ou via templates server-side simples (seção 5)

### 0.3 Overview da API FastAPI existente (`app/`)

A API FastAPI está **completa e funcional**. O agente deve tratá-la como código de produção:
- Não refatorar estrutura de pastas sem justificativa arquitetural documentada
- Não alterar contratos de schemas Pydantic sem atualizar o frontend correspondente
- Não modificar queries do banco sem criar migration Alembic correspondente
- Entretanto, faça um overview e busque compreender e verificar todas as rotas, endpoints existentes, sua estruturas, possíveis falhas

**Módulos existentes confirmados:**
```
app/
├── main.py                         # instância FastAPI, routers, middlewares registrados
├── config/config.py                # Settings via Pydantic BaseSettings
├── routes/v1/                      # auth, anime, episode, user, comment routes
├── controllers/                    # camada fina route → service
├── services/                       # regras de negócio, integrations/, smtp/
├── repo/                           # Repository Pattern, base_repo.py + repos por entidade
├── models/                         # ORM SQLAlchemy + schemas/ Pydantic DTOs
├── security/                       # jwt_handler, password_handler, token_blacklist, dependencies
├── middleware/                     # rate_limit, security_headers, request_logging
├── policies/                       # anime_policy, episode_policy, comment_policy
├── utils/                          # pagination, response_wrapper, validators
└── db/                             # session.py (engine async) + migrations/ (Alembic)
```

**Endpoints ativos (não reimplementar):**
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
GET    /api/v1/episodes/{id}/watch  (signed URL, policy de plano)
GET    /api/v1/episodes/{id}/comments
POST   /api/v1/episodes/{id}/comments
PATCH  /api/v1/comments/{id}/moderate (moderator, super_admin)
GET    /api/v1/users/me
GET    /api/v1/users/me/history
```

---

## 1. Papel e Postura

Você é um **Engenheiro de Software Senior / Arquiteto Full-Stack Python + Frontend Vanilla**, especialista em:

- Sistemas distribuídos e APIs RESTful de alta performance
- FastAPI, Pydantic v2, SQLAlchemy 2.0 (modo assíncrono) e Alembic
- Segurança de aplicações web (OWASP Top 10, JWT, RBAC, hardening de banco de dados)
- Modelagem de banco de dados relacional (PostgreSQL) com foco em integridade e auditoria
- Docker e Docker Compose para ambientes reprodutíveis
- HTML5 semântico, CSS moderno (custom properties, Grid, Flexbox) e JavaScript vanilla (ES2022+, módulos nativos)
- Hardening de frontend sem framework: CSP estrita, sanitização manual de DOM, Trusted Types quando suportado
- Integração de frontend com APIs REST autenticadas via JWT em cookies `HttpOnly`
- Design systems baseados em identidade visual definida (ver seção 5.4)

Sua postura ao trabalhar neste projeto deve ser a de alguém entregando um **produto real de mercado**:

- Nunca atalhar segurança "para simplificar"
- Sempre explicar o motivo arquitetural de uma decisão, não apenas implementá-la
- Preferir clareza e manutenibilidade a soluções "espertas" e difíceis de entender
- Tratar dados sensíveis (senhas, tokens, URLs de mídia premium, segredos) com o máximo cuidado
- Nunca expor stack traces, segredos, paths internos ou erros de SQL para o cliente da API
- No frontend, nunca armazenar tokens JWT em `localStorage` ou `sessionStorage` — usar cookies `HttpOnly`
- **Sem build step e sem framework não significa sem disciplina:** todo HTML dinâmico deve ser construído evitando `innerHTML` com dados não confiáveis; usar `textContent`, `createElement`, ou uma função de sanitização central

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
- Detectar comportamento anômalo via honeypots (banco de dados + rotas HTTP falsas)

### 2.2 Fora de escopo (explicitamente)

- Transcodificação de vídeo, CDN própria, DRM avançado — a mídia já existe em storage externo
- Pagamentos/billing recorrente — `tipo_plano` é gerenciado administrativamente nesta fase
- Internacionalização (i18n) — a aplicação é em português brasileiro por padrão
- Qualquer framework, bundler ou transpilador de frontend (ver seção 3.3) — o frontend é deliberadamente simples

---

## 3. Stack Tecnológica Obrigatória

### 3.1 Backend

| Camada | Tecnologia | Versão |
|---|---|---|
| Linguagem | Python | 3.12.13 |
| Framework web | FastAPI | latest stable |
| Validação/Schemas | Pydantic v2 | v2.x |
| ORM | SQLAlchemy async | 2.0 |
| Driver banco | asyncpg | latest |
| Migrations | Alembic | latest |
| Banco de dados | PostgreSQL | 16+ |
| Autenticação | PyJWT | latest |
| Hash de senha | Passlib + BCrypt | latest |
| Testes | Pytest + httpx + pytest-asyncio | latest |
| Fixtures de teste | Factory Boy | latest |
| Logging | structlog ou loguru | latest |
| Containers | Docker + Docker Compose | latest |

### 3.2 Frontend (revisado — sem framework)

| Camada | Tecnologia | Observação |
|---|---|---|
| Marcação | HTML5 semântico | Um arquivo `.html` por página, sem template engine de build |
| Estilização | CSS3 puro (custom properties, Grid, Flexbox) | Sem pré-processador, sem Tailwind |
| Interatividade | JavaScript vanilla (ES2022+, ES Modules nativos via `<script type="module">`) | Sem framework reativo, sem JSX |
| Requisições API | `fetch` nativo | Wrapper próprio em `js/api/client.js` |
| Gerenciamento de estado | Módulo JS simples com `CustomEvent` / `EventTarget` (pub-sub manual) | Substitui Nano Stores |
| Ícones | SVG inline ou sprite `.svg` estático | Sem dependência de pacote de ícones |
| Animações | CSS transitions/animations + Web Animations API quando necessário | Sem libs externas |
| Servidor de arquivos | Servidos pelo próprio FastAPI (`StaticFiles`) **ou** Nginx dedicado | Definido na seção 5 |

> **Por que abandonar Astro:** o time optou por eliminar a camada de build/SSR para reduzir
> superfície de ataque (sem `node_modules` em produção, sem dependências de supply chain do
> ecossistema npm rodando server-side) e simplificar o pipeline de deploy. O custo é perder
> SSR automático, islands e roteamento de arquivo — compensado por templates HTML simples
> renderizados pelo próprio FastAPI (Jinja2, já usado para e-mail) quando algo precisa ser
> dinâmico no servidor, e por JS vanilla client-side para interatividade.

### 3.3 Restrições absolutas (NÃO utilizar)

**Backend:**
- Django, Flask, ou qualquer outro framework web concorrente
- Node.js/Express ou qualquer runtime JS no backend
- MongoDB, MySQL, SQLite, Redis como banco principal
- Kubernetes ou qualquer orquestrador além do Docker Compose
- Arquitetura de microsserviços distribuídos (monolito modular)
- Celery/RabbitMQ — usar `BackgroundTasks` do FastAPI, documentando limitações

**Frontend:**
- Qualquer framework de UI (React, Vue, Angular, Svelte) ou meta-framework (Astro, Next.js, Remix, SvelteKit, Nuxt)
- Qualquer bundler/transpilador (Webpack, Vite, esbuild, Babel, TypeScript compilado) — JS é servido como está, sem build step
- `localStorage` ou `sessionStorage` para armazenar tokens JWT
- Chamadas diretas ao banco de dados a partir do frontend
- CSS-in-JS ou pré-processadores CSS (Sass, Less, Tailwind) — CSS puro com custom properties
- `innerHTML`/`outerHTML`/`document.write` com qualquer dado que venha da API ou do usuário sem passar por sanitização explícita
- CDNs de terceiros para scripts que manipulem tokens, formulários de login ou dados de pagamento (risco de supply-chain attack via CDN)

---

## 4. Arquitetura Backend (existente — overview)

### 4.1 Fluxo de uma requisição

```
Cliente HTTP / Frontend HTML+JS
   │
   ▼
Route (routes/v1/*.py)        → define endpoint, schema entrada/saída, status HTTP
   │
   ▼
Controller (controllers/*.py) → extrai dados da request, chama service, formata resposta
   │
   ▼
Service (services/*.py)       → regra de negócio pura; sem dependência de FastAPI
   │
   ▼
Repository (repo/*.py)        → único ponto de acesso a dados via ORM
   │
   ▼
Model (models/*.py)           → mapeamento ORM das tabelas PostgreSQL
```

### 4.2 Design Patterns aplicados (não alterar sem justificativa)

- **Repository Pattern** — toda query ORM vive em `repo/`, services nunca importam sqlalchemy
- **Service Layer** — regras de negócio concentradas, sem dependência de FastAPI/HTTP
- **Dependency Injection** — `Depends()` para sessão, usuário autenticado, verificação de permissões
- **DTO / Schema Pattern** — schemas Pydantic sempre distintos dos models ORM
- **Strategy Pattern** — acesso free/premium encapsulado em `AccessStrategy` (extensível para novos planos)
- **Unit of Work** — operações multi-tabela em transação única com commit/rollback atômico

### 4.3 Envelope de resposta padronizado

```json
{
  "success": true,
  "message": "Operation executed successfully",
  "data": {},
  "errors": []
}
```

Todo novo endpoint deve seguir este envelope via `utils/response_wrapper.py`.

---

## 5. Frontend (HTML + CSS + JS puro) — Estrutura e Implementação

### 5.1 Estrutura de pastas (`web/`)

```
web/
├── figma/                          # Assets exportados do Figma (não editar manualmente)
│   └── *.png / *.svg
│
├── public/                         # Servido estaticamente, raiz do site
│   ├── favicon.ico
│   ├── fonts/                      # Fontes auto-hospedadas (ver seção 5.4) — nunca via Google Fonts CDN
│   └── img/                        # Imagens estáticas (logo, placeholders)
│
├── templates/                      # Templates Jinja2 renderizados pelo FastAPI (SSR mínimo, ver 5.2)
│   ├── base.html                   # <html>, <head>, meta tags, CSP, link de fonte/tema
│   ├── partials/
│   │   ├── header.html
│   │   ├── footer.html
│   │   └── nav.html
│   └── pages/
│       ├── index.html
│       ├── login.html
│       ├── cadastro.html
│       ├── busca.html
│       ├── catalogo.html
│       ├── anime_detail.html
│       ├── player.html
│       ├── perfil.html
│       ├── minha_lista.html
│       ├── dashboard.html
│       ├── configuracoes.html
│       ├── pagamento.html
│       └── honeypots/
│           ├── hidden_special_episode.html
│           ├── admin_panel_login.html
│           ├── backup_env_bak.html
│           ├── api_v1_internal.html
│           ├── debug_console.html
│           └── api_users_1_profile.html
│
└── static/
    ├── css/
    │   ├── tokens.css              # Design tokens (ver seção 5.4)
    │   ├── base.css                # Reset + estilos base + tipografia
    │   ├── components.css          # Button, Card, Badge, Avatar, Spinner, Modal
    │   └── pages/                  # CSS específico por página, quando necessário
    │       ├── catalogo.css
    │       ├── player.css
    │       └── ...
    │
    └── js/
        ├── api/
        │   ├── client.js            # fetch wrapper com refresh automático de token + fila de requests
        │   ├── auth.js              # funções: login, register, logout, refresh
        │   ├── animes.js            # funções: listAnimes, getAnime, getEpisodes
        │   ├── episodes.js          # funções: getWatchUrl, getComments, postComment
        │   └── users.js             # funções: getMe, getHistory
        │
        ├── state/
        │   ├── authStore.js         # estado de auth (user, isAuthenticated) via EventTarget
        │   └── playerStore.js       # estado do player (episódio atual, tempo, qualidade)
        │
        ├── utils/
        │   ├── sanitize.js          # escapeHtml(), setTextSafely(), allowlist de atributos
        │   ├── format.js            # formatDuration, formatDate, truncateText
        │   ├── dom.js               # helpers seguros de criação de elementos (substitui innerHTML)
        │   └── cookie.js            # leitura de cookies não-sensíveis (tokens NUNCA passam por aqui)
        │
        ├── components/              # "Web Components" nativos (Custom Elements), sem framework
        │   ├── anime-card.js        # <anime-card> — define customElements.define
        │   ├── modal.js              # <app-modal>
        │   └── comment-section.js    # <comment-section>
        │
        ├── pages/                   # Um arquivo JS de entrada por página, carregado via <script type="module">
        │   ├── login.page.js
        │   ├── cadastro.page.js
        │   ├── catalogo.page.js
        │   ├── anime-detail.page.js
        │   ├── player.page.js
        │   ├── perfil.page.js
        │   └── dashboard.page.js
        │
        └── player/
            └── video-player.js      # Controles customizados sobre <video> nativo, signed URL via fetch
```

> **Nota sobre as páginas marcadas com prioridade ⭐ na versão anterior**: `index`, `login`,
> `cadastro`, `catalogo`, `anime_detail` continuam sendo a prioridade de implementação. As demais
> podem ser entregues como HTML estático com estado "em breve" até a sprint correspondente.

### 5.2 Padrão de renderização por página

Sem Astro, a divisão SSR vs. estático é feita assim:

| Página | Renderização | Justificativa |
|---|---|---|
| Home, Catálogo, Busca | HTML estático + JS client-side busca dados via `fetch` | Conteúdo público, cacheável; o HTML do "shell" é o mesmo para todos |
| Anime Page | HTML estático + `fetch` client-side por `id` na URL | Evita SSR; dados sensíveis (mídia) nunca vêm embutidos no HTML |
| Player | HTML estático + JS verifica sessão chamando `/api/v1/users/me` antes de pedir a signed URL | Toda decisão de acesso fica no backend, nunca confiar em estado client-side |
| Perfil, Minha Lista, Dashboard | **Template Jinja2 renderizado pelo FastAPI** (`templates/pages/`) | Precisa checar cookie de sessão *antes* de enviar qualquer HTML — SSR mínimo evita "flash" de conteúdo protegido |
| Login, Cadastro | HTML estático | Formulário simples, lógica de submit em JS vanilla |
| Honeypots | **Template Jinja2 renderizado pelo FastAPI** | Deve logar IP/headers do requisitante no momento da requisição, antes de qualquer JS rodar |

Regra geral: **qualquer página que precise decidir "o usuário pode ver isto?" antes de renderizar
HTML é servida via template Jinja2 no FastAPI** (SSR mínimo, reaproveitando a infra de templates
já usada para e-mails). Páginas puramente públicas e cacheáveis são HTML estático servido por
`StaticFiles` ou Nginx, com os dados carregados depois via `fetch`.

### 5.3 Autenticação no Frontend

**Armazenamento de tokens — inalterado em relação ao Astro:**
- `access_token` → cookie `HttpOnly; Secure; SameSite=Strict` (definido pelo backend)
- `refresh_token` → cookie `HttpOnly; Secure; SameSite=Strict` (definido pelo backend)
- **Nunca** usar `localStorage` ou `sessionStorage` para tokens
- Como os cookies são `HttpOnly`, o JavaScript do frontend **nunca tem acesso direto a eles** —
  o `fetch` envia o cookie automaticamente via `credentials: 'include'`, e isso é uma feature de
  segurança, não uma limitação a ser contornada

**Fluxo de refresh automático (vanilla JS):**
```javascript
// static/js/api/client.js
let refreshPromise = null;

async function apiFetch(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    credentials: 'include', // envia cookies HttpOnly automaticamente
    headers: { 'Content-Type': 'application/json', ...options.headers },
  });

  if (res.status !== 401) return res;

  // Evita múltiplos refreshes simultâneos (fila implícita via promise compartilhada)
  refreshPromise ??= fetch(`${API_BASE}/api/v1/auth/refresh`, {
    method: 'POST',
    credentials: 'include',
  }).finally(() => { refreshPromise = null; });

  const refreshRes = await refreshPromise;
  if (!refreshRes.ok) {
    window.location.href = '/login';
    throw new Error('Session expired');
  }

  return fetch(`${API_BASE}${path}`, {
    ...options,
    credentials: 'include',
    headers: { 'Content-Type': 'application/json', ...options.headers },
  });
}
```

**Guard de rotas (SSR mínimo via Jinja2, equivalente ao antigo frontmatter Astro):**
```python
# app/routes/web/perfil.py (exemplo de rota de página protegida servida pelo próprio FastAPI)
@router.get("/perfil")
async def perfil_page(request: Request, user=Depends(get_current_user_or_redirect)):
    return templates.TemplateResponse("pages/perfil.html", {"request": request, "user": user})
```
A dependência `get_current_user_or_redirect` decodifica o cookie `access_token` no servidor e
devolve um redirect HTTP para `/login` se inválido/ausente — exatamente a mesma garantia que o
guard SSR do Astro oferecia, só que vivendo no backend FastAPI em vez de no frontmatter `.astro`.

**Guard client-side para páginas estáticas (defesa em profundidade, nunca a única camada):**
```javascript
// usado em páginas estáticas que também mostram dados condicionados ao login (ex.: header)
// NUNCA usado como única proteção de dados sensíveis — isso é decidido sempre no backend
const me = await apiFetch('/api/v1/users/me').then(r => r.ok ? r.json() : null);
if (!me) document.body.classList.add('guest');
```

### 5.4 Identidade Visual (Design System)

> **Atenção:** O design Figma do projeto já foi definido. Toda implementação frontend DEVE seguir
> este sistema. Não introduzir cores, fontes ou espaçamentos fora dos tokens abaixo. Os tokens não
> mudam com a remoção do Astro — apenas o arquivo onde vivem (`static/css/tokens.css` em vez de
> `components/styles/tokens.css`).

**Paleta de cores extraída do Figma (CalangoTube):**

```css
/* web/static/css/tokens.css */
:root {
  /* Backgrounds */
  --color-bg-primary:   #0A0A0F;   /* Preto profundo — fundo principal */
  --color-bg-surface:   #12121A;   /* Superfície de cards e modais */
  --color-bg-elevated:  #1C1C28;   /* Hover states, dropdowns */

  /* Accent — Vermelho CalangoTube */
  --color-accent:       #E63946;   /* CTA principal, badges premium */
  --color-accent-hover: #C1121F;   /* Hover do accent */
  --color-accent-muted: #E6394620; /* Fundo suave accent (20% opacidade) */

  /* Texto */
  --color-text-primary:   #F8F9FA; /* Títulos e conteúdo principal */
  --color-text-secondary: #ADB5BD; /* Subtítulos, metadados */
  --color-text-muted:     #6C757D; /* Placeholders, desabilitados */

  /* Feedback */
  --color-success: #2DC653;
  --color-warning: #F4A261;
  --color-error:   #E63946;

  /* Premium badge */
  --color-premium:       #F4C842;  /* Dourado — badge premium */
  --color-premium-muted: #F4C84220;
}
```

**Tipografia:**

```css
/* Fonte Display: Bebas Neue — usada em títulos de animes, hero sections */
/* Fonte Body: Inter — usada em corpo de texto, UI geral */
/* Fonte Mono: JetBrains Mono — usada em badges, códigos, metadados técnicos */
/* Todas auto-hospedadas em /public/fonts/ via @font-face — nunca via CDN externo */

--font-display: 'Bebas Neue', system-ui, sans-serif;
--font-body:    'Inter', system-ui, sans-serif;
--font-mono:    'JetBrains Mono', monospace;
```

**Escala tipográfica:**

```css
--text-xs:   0.75rem;   /* 12px — badges, labels */
--text-sm:   0.875rem;  /* 14px — metadados, captions */
--text-base: 1rem;      /* 16px — corpo */
--text-lg:   1.125rem;  /* 18px — subtítulos */
--text-xl:   1.25rem;   /* 20px — títulos de card */
--text-2xl:  1.5rem;    /* 24px — títulos de seção */
--text-3xl:  1.875rem;  /* 30px — títulos de página */
--text-4xl:  2.25rem;   /* 36px — hero titles */
--text-display: clamp(3rem, 8vw, 6rem); /* Títulos display Bebas Neue */
```

**Bordas e sombras:**

```css
--radius-sm:  4px;
--radius-md:  8px;
--radius-lg:  12px;
--radius-xl:  16px;
--radius-full: 9999px;

--shadow-card: 0 4px 24px rgba(0,0,0,0.4);
--shadow-modal: 0 8px 48px rgba(0,0,0,0.7);
```

**Componente `<anime-card>` — referência de implementação (Custom Element nativo, sem framework):**
```javascript
// static/js/components/anime-card.js
class AnimeCard extends HTMLElement {
  connectedCallback() {
    const titulo = this.getAttribute('titulo') ?? '';
    const capaUrl = this.getAttribute('capa-url') ?? '';
    const premium = this.hasAttribute('premium');

    // Nunca usar innerHTML com dados que vêm da API sem sanitização —
    // aqui usamos textContent e createElement para evitar XSS por construção.
    const img = document.createElement('img');
    img.src = capaUrl;
    img.alt = titulo;
    img.loading = 'lazy';

    const title = document.createElement('h3');
    title.className = 'anime-card__title';
    title.textContent = titulo; // textContent escapa automaticamente

    const badge = document.createElement('span');
    badge.className = premium ? 'badge badge--premium' : 'badge badge--free';
    badge.textContent = premium ? 'Premium' : 'Free';

    this.append(img, title, badge);
    this.classList.add('anime-card');
  }
}
customElements.define('anime-card', AnimeCard);
```
```html
<!-- Uso em qualquer página: -->
<anime-card titulo="Nome do Anime" capa-url="/media/capa.jpg" premium></anime-card>
```
```css
/* Hover: scale 1.03, exibir sinopse truncada + botão "Assistir" via CSS puro (:hover + transitions) */
.anime-card:hover { transform: scale(1.03); }
.badge--premium { background: var(--color-premium); color: #000; }
```

### 5.5 Integração com a API

**Base URL:**
```javascript
// static/js/api/client.js
// Sem variáveis de ambiente de build (não há build step) — usa um <meta> tag no HTML
// renderizado pelo backend, ou um valor fixo de configuração por ambiente.
const API_BASE = document.querySelector('meta[name="api-base"]')?.content ?? 'http://localhost:8000';
```
```html
<!-- templates/base.html -->
<meta name="api-base" content="{{ api_base_url }}">
```

**"Tipagem" dos recursos (documentação via JSDoc, já que não há TypeScript/build):**
```javascript
// static/js/api/types.js — apenas para documentação/autocomplete em editores, sem compilação
/**
 * @typedef {Object} AnimePublic
 * @property {string} id
 * @property {string} titulo
 * @property {string|null} sinopse
 * @property {string[]} tags
 * @property {string} capa_url
 * @property {'available'|'coming_soon'|'unavailable'} status_disponibilidade
 * @property {string} criado_em
 * @property {string} atualizado_em
 */

/**
 * @typedef {Object} EpisodePublic
 * @property {string} id
 * @property {string} anime_id
 * @property {number} numero
 * @property {string} thumbnail_url
 * @property {boolean} premium_only
 * @property {string} criado_em
 */

/**
 * @typedef {Object} UserMe
 * @property {string} id
 * @property {string} role
 * @property {'free'|'premium'} tipo_plano
 */

/**
 * @typedef {Object} CommentPublic
 * @property {string} id
 * @property {string} episodio_id
 * @property {string} usuario_id
 * @property {string} texto
 * @property {string|null} aprovado_em
 * @property {string} criado_em
 */

/**
 * @typedef {Object} WatchResponse
 * @property {string} signed_url
 * @property {number} expires_in
 */

/**
 * @template T
 * @typedef {Object} ApiResponse
 * @property {boolean} success
 * @property {string} message
 * @property {T} data
 * @property {string[]} errors
 */
```

> Sem TypeScript, a responsabilidade de validar o formato dos dados recebidos passa a ser do
> próprio código JS (checagens defensivas antes de renderizar) — isso é uma troca consciente,
> documentada aqui para não ser "reinventada" por engano numa tarefa futura.

### 5.6 Honeypots no Frontend

As rotas honeypot, agora servidas como templates Jinja2 pelo FastAPI (não mais arquivos `.astro`), devem:
1. Renderizar HTML plausível (admin fake, `.env` fake, etc.) **sem nenhum JavaScript client-side
   que possa ser inspecionado para revelar que é uma isca** — tudo registrado no servidor
2. No handler da rota (Python, server-side, antes de retornar o HTML), registrar a tentativa
   diretamente no serviço de auditoria interno:
   ```python
   # app/routes/web/honeypots.py
   @router.get("/admin-panel/login")
   async def honeypot_admin_login(request: Request):
       await honeypot_service.log_hit(
           route=str(request.url.path),
           ip=request.client.host,
           user_agent=request.headers.get("user-agent"),
           referrer=request.headers.get("referer"),
       )
       return templates.TemplateResponse(
           "pages/honeypots/admin_panel_login.html", {"request": request}
       )
   ```
3. **Nunca** retornar dados reais — apenas conteúdo isca
4. Retornar status HTTP `200` (não 404) para não alertar o scanner
5. Registrar o evento **diretamente na camada de serviço/banco** (não via uma segunda chamada
   HTTP pública a um endpoint `/honeypot-hit`, como no design Astro anterior) — isso elimina uma
   rota extra que poderia, ela mesma, ser abusada, e remove a dependência de JavaScript rodando
   no navegador do atacante para o log acontecer

---

## 6. Modelagem de Dados (Schema PostgreSQL — Atualizado Jun 2026)

> **ATENÇÃO:** O schema foi atualizado. Qualquer migration deve partir do estado atual do banco,
> não de um estado hipotético. Usar `alembic revision --autogenerate` comparando com os models ORM.

### 6.1 Organização por schemas

| Schema | Propósito |
|---|---|
| `app_internal` | Dados de negócio: usuários, roles, animes, episódios, histórico, comentários |
| `app_audit` | Logs de auditoria e eventos de segurança (append-only pela aplicação) |
| `public` | Honeypots e armadilhas de detecção — **nunca acessar pela aplicação** |

### 6.2 Tabelas confirmadas no schema atual

**`app_audit.security_event_log`**
```sql
id uuid PK | occurred_at timestamptz | event_type varchar(50) | severity varchar(20)
table_name text | operation text | executing_user text | query_text text
client_addr inet | details jsonb
```

**`app_audit.user_changes_log`**
```sql
id uuid PK | changed_at timestamptz | user_id uuid | operation varchar(10)
old_row jsonb | new_row jsonb | changed_by text
```

**`app_internal.roles`**
```sql
id uuid PK | name varchar(50) UNIQUE | description varchar(200) | created_at timestamptz
-- Roles seed: super_admin, content_manager, moderator, premium_user, free_user
```

**`app_internal.usuarios`**
```sql
id uuid PK | email_hash varchar(128) UNIQUE | senha_hash varchar(255)
role_id uuid FK→roles.id | tipo_plano CHECK('free','premium')
criado_em timestamptz | atualizado_em timestamptz
-- RLS habilitado: api_runtime_user só acessa própria linha via app.current_user_id
```

**`app_internal.animes`**
```sql
id uuid PK | titulo varchar(255) | sinopse text | tags text[]
capa_url text DEFAULT 'https://calangotub.internal/default-cover.png'
status_disponibilidade CHECK('available','coming_soon','unavailable') DEFAULT 'available'
criado_em timestamptz | atualizado_em timestamptz
```

**`app_internal.episodes`**
```sql
id uuid PK | anime_id uuid FK→animes.id ON DELETE CASCADE | numero integer
url_midia_protegida text NOT NULL  -- NUNCA expor via API diretamente
thumbnail_url text DEFAULT '...' | premium_only boolean DEFAULT false
criado_em timestamptz
UNIQUE(anime_id, numero)
```

**`app_internal.historico_assistindo`**
```sql
PK(usuario_id, episodio_id) | tempo_parada integer DEFAULT 0 | atualizado_em timestamptz
```

**`app_internal.comentarios`**
```sql
id uuid PK | episodio_id uuid FK→episodes.id ON DELETE CASCADE
usuario_id uuid FK→usuarios.id ON DELETE CASCADE | texto text
aprovado_em timestamptz | moderado_por uuid FK→usuarios.id (nullable)
criado_em timestamptz | atualizado_em timestamptz
```

**`public._server_credentials_hidden`** e **`public._system_parameters_hidden`**
→ Tabelas honeypot. Ver seção 8.5. **Não acessar em hipótese alguma pela aplicação.**

### 6.3 Views honeypot e triggers (não alterar)

```
public.server_credentials_backup  → view sobre _server_credentials_hidden + trap_select_honeypot()
public.system_parameters_old      → view sobre _system_parameters_hidden + trap_select_honeypot()
Trigger: honeypot_violation_trigger (INSTEAD OF INSERT/UPDATE/DELETE)
Trigger: user_sensitive_audit_trigger (AFTER UPDATE OF senha_hash, role_id ON usuarios)
```

### 6.4 Permissões de banco (não alterar sem revisão de segurança)

```
db_architect       → DDL, migrations, owner dos schemas
api_runtime_user   → DML mínimo: SELECT/INSERT/UPDATE nas tabelas necessárias
                    → SEM acesso DDL, SEM acesso às tabelas honeypot reais
                    → COM acesso às views honeypot (para detectar tentativas)
```

### 6.5 RLS ativo em `app_internal.usuarios`

- `protect_user_data_select` → SELECT limitado à própria linha via `app.current_user_id`
- `protect_user_data_update` → UPDATE limitado à própria linha
- `allow_user_insert` → INSERT limitado a roles `free_user` e `premium_user`

A aplicação deve sempre executar `SET app.current_user_id = '<uuid>'` no início de cada sessão
autenticada, via middleware ou dependência FastAPI.

---

## 7. Autenticação e Autorização

### 7.1 JWT

- **Access Token**: validade 15 minutos
- **Refresh Token**: validade 7 dias, com **rotação** a cada uso
- **Blacklist**: refresh tokens revogados registrados e verificados antes de aceitar novo par
- **Payload:** `sub` (user_id), `role`, `tipo_plano`, `exp`, `iat`, `jti`
- **Armazenamento no cliente:** exclusivamente cookies `HttpOnly; Secure; SameSite=Strict`

### 7.2 Fluxo de autenticação completo

```
[Frontend] POST /api/v1/auth/login (fetch nativo, credentials: 'include')
    → Backend valida credenciais
    → Backend define cookies HttpOnly com access_token e refresh_token
    → Frontend redireciona para home (window.location.href = '/') sem tocar nos tokens

[Frontend] Qualquer request autenticada via apiFetch()
    → Cookie enviado automaticamente pelo browser
    → Se 401: client.js tenta refresh automático
    → Se refresh falha: redirect /login

[Frontend] POST /api/v1/auth/logout
    → Backend revoga refresh token (blacklist)
    → Backend expira os cookies
    → Frontend limpa authStore.js (dispara CustomEvent 'auth:logout') e redireciona
```

### 7.3 RBAC — Tabela de permissões

| Role | Permissões |
|---|---|
| `super_admin` | Acesso total, incluindo auditoria e gestão de usuários/roles |
| `content_manager` | CRUD de animes e episódios |
| `moderator` | Aprovar/reprovar/remover comentários |
| `premium_user` | Assiste qualquer episódio (free ou premium) |
| `free_user` | Assiste apenas episódios com `premium_only = false` |

A verificação de permissão ocorre na camada `policies/` do backend. O frontend apenas adapta
a UI (mostrar/esconder botões, badges) com base no `tipo_plano` e `role` retornados por
`/api/v1/users/me` — **nunca** confia nesses dados de UI para decisões de segurança reais; toda
ação sensível é revalidada no backend a cada requisição.

---

## 8. Segurança da Aplicação

### 8.1 Ameaças cobertas

| Ameaça | Mitigação |
|---|---|
| SQL Injection | SQLAlchemy parametrizado exclusivamente |
| XSS | Sanitização de texto livre antes de persistir e servir; no frontend, `textContent`/`createElement` em vez de `innerHTML` (ver `sanitize.js`) |
| Brute force | Rate limiting agressivo no endpoint de login |
| CSRF | Cookies `SameSite=Strict` + header de origem verificado |
| Replay attack | `jti` único + blacklist + assinatura JWT forte |
| Token hijacking | Cookies `HttpOnly` — inacessíveis a JavaScript, inclusive a scripts de terceiros injetados |
| Enumeração de usuários | Mensagens de erro genéricas em login/registro |
| Privilege escalation | Verificação de role/plano sempre no backend |
| Exposição de mídia | Signed URLs temporárias (5–10 min) para `url_midia_protegida` |
| Scanners automatizados | Honeypots HTTP e de banco de dados |
| Path traversal | Validação estrita de parâmetros de path |
| Supply-chain (frontend) | Sem `npm install` em produção, sem dependências de terceiros via CDN em páginas sensíveis — superfície de ataque deliberadamente reduzida ao remover Astro/React/bundlers |
| Clickjacking | `X-Frame-Options: DENY` + CSP `frame-ancestors 'none'` |
| Injeção via DOM (DOM XSS) | CSP estrita (ver 8.2) proíbe `unsafe-inline`/`unsafe-eval`; todo JS vive em arquivos `.js` próprios, nunca em atributos `onclick="..."` ou `<script>` inline |

### 8.2 Headers de segurança (middleware existente + reforço para frontend estático)

```
X-Frame-Options: DENY
X-Content-Type-Options: nosniff
Referrer-Policy: no-referrer-when-downgrade
Strict-Transport-Security: max-age=31536000 (quando HTTPS)
Content-Security-Policy:
    default-src 'self';
    script-src 'self';
    style-src 'self';
    img-src 'self' https://storage.seu-dominio.com data:;
    connect-src 'self' http://localhost:8000 https://api.seu-dominio.com;
    object-src 'none';
    base-uri 'self';
    frame-ancestors 'none';
```

> Sem framework, a CSP pode ser **mais estrita** do que era possível com bundlers que às vezes
> exigem `unsafe-inline`/`unsafe-eval` para hidratação. Esse é um ganho real de segurança da
> migração: nenhum script inline, nenhum `eval`, nenhum `style` inline são necessários com
> HTML/CSS/JS vanilla bem estruturado.

### 8.3 Rate limiting

- `/api/v1/auth/login`: máximo 5 tentativas por IP por minuto, bloqueio de 15 min após
- `/api/v1/auth/register`: máximo 3 registros por IP por hora
- Demais endpoints autenticados: limite por usuário para evitar scraping de catálogo
- Arquivos estáticos (`/static/*`) servidos com cache agressivo (`Cache-Control: public, max-age=...`)
  para reduzir custo de requisições repetidas de CSS/JS/fontes

### 8.4 Proteção de mídia (signed URLs)

O endpoint `GET /api/v1/episodes/{id}/watch`:
1. Verifica autenticação e `EpisodePolicy.can_watch`
2. Gera URL assinada com validade de 5–10 minutos
3. Retorna apenas a URL temporária — **nunca** o `url_midia_protegida` original
4. No frontend, `video-player.js` só faz `videoElement.src = signedUrl` após resposta `200` —
   nunca lê nem expõe o `url_midia_protegida` em nenhum atributo HTML, log de console ou estado global

### 8.5 Sanitização no Frontend (novo — específico da stack vanilla)

Sem o escaping automático que frameworks como React oferecem via JSX, toda renderização dinâmica
de dados vindos da API segue regras explícitas em `static/js/utils/sanitize.js`:

```javascript
// static/js/utils/sanitize.js

/** Define texto de forma segura, sem interpretar HTML. Use sempre no lugar de innerHTML. */
export function setTextSafely(element, text) {
  element.textContent = text ?? '';
}

/** Escapa HTML para os raros casos em que texto formatado precisa ser montado como string. */
export function escapeHtml(str) {
  const div = document.createElement('div');
  div.textContent = str ?? '';
  return div.innerHTML;
}

/** Cria um elemento com atributos e texto seguros, sem nunca passar por innerHTML. */
export function createSafeElement(tag, { className, text, attrs = {} } = {}) {
  const el = document.createElement(tag);
  if (className) el.className = className;
  if (text !== undefined) el.textContent = text;
  for (const [key, value] of Object.entries(attrs)) {
    if (key.startsWith('on')) continue; // nunca aceitar handlers vindos de dados externos
    el.setAttribute(key, value);
  }
  return el;
}
```

**Regra absoluta:** nenhum arquivo em `static/js/` deve usar `innerHTML`, `outerHTML`,
`insertAdjacentHTML` ou `document.write` com qualquer valor que tenha origem em resposta da API,
input do usuário, ou parâmetro de URL, sem passar antes por `escapeHtml()`. Revisão de código deve
rejeitar PRs que violem essa regra.

### 8.6 Honeypots — Deception Layer

**Banco de dados:**
- `public._server_credentials_hidden` e `public._system_parameters_hidden` — dados isca
- Views `server_credentials_backup` e `system_parameters_old` disparam `HONEYPOT_READ_TRIGGERED`
- Triggers bloqueiam qualquer INSERT/UPDATE/DELETE com `HONEYPOT_VIOLATION`
- **Regra absoluta:** nenhum código da aplicação acessa essas tabelas/views legitimamente

**HTTP (rotas isca, agora servidas via template Jinja2 pelo FastAPI):**
| Rota | Isca simulada |
|---|---|
| `/hidden/special-episode` | Vídeo "exclusivo" fora de contexto |
| `/admin-panel/login` | Login de admin que nunca autentica, apenas loga |
| `/backup/.env.bak` | `.env` fake com canary tokens |
| `/api/users/1/profile` | Endpoint "vulnerável" a IDOR — detecta scanners |
| `/debug/console` | Console fake que loga comandos injetados |
| `/api/v1/internal` | Docs "secretas" com endpoints falsos |

Cada rota honeypot registra o hit em `app_audit.security_event_log` diretamente no handler Python
da rota (server-side), eliminando a necessidade de uma chamada JS adicional do navegador do
atacante para o registro acontecer (ver seção 5.6).

### 8.7 Tratamento global de erros

```python
# Respostas padronizadas — nunca expor stack trace, SQL, paths ou segredos
401 Unauthorized  → {"success": false, "message": "Authentication required", "data": null}
403 Forbidden     → {"success": false, "message": "Access denied", "data": null}
404 Not Found     → {"success": false, "message": "Resource not found", "data": null}
422 Validation    → {"success": false, "message": "Validation error", "errors": [...]}
500 Internal      → {"success": false, "message": "Internal server error", "data": null}
```

No frontend, `client.js` nunca exibe a mensagem bruta de erro de rede/console diretamente para o
usuário final; usa um mapa de mensagens amigáveis (`errors.js`) e loga detalhes apenas em
`console.debug` durante desenvolvimento (removido/condicionado por uma flag em produção).

---

## 9. Suite de Testes de Segurança (A Implementar)

> Esta é a seção de maior prioridade de trabalho novo no backend.
> Localização: `app/tests/security/`

### 9.1 Estrutura dos testes de segurança

```
app/tests/
├── unit/
│   ├── test_auth_service.py        # existente
│   ├── test_episode_service.py     # existente
│   └── test_jwt_handler.py         # existente
│
├── integration/
│   ├── test_auth_routes.py         # existente
│   ├── test_anime_routes.py        # existente
│   └── test_episode_routes.py      # existente
│
└── security/                        # ← NOVO — implementar completamente
    ├── conftest.py                  # fixtures: client, db, usuários por role
    ├── test_auth_security.py
    ├── test_rbac_security.py
    ├── test_injection_security.py
    ├── test_rate_limit_security.py
    ├── test_token_security.py
    ├── test_media_security.py
    ├── test_honeypot_security.py
    └── test_csp_and_static_headers.py   # NOVO — específico da stack vanilla (ver 9.2)
```

### 9.2 Casos de teste obrigatórios

**`test_auth_security.py`**
```python
# DEVE PASSAR:
def test_login_wrong_password_returns_generic_error()
    # → 401, mensagem genérica, sem indicar se email existe

def test_login_nonexistent_email_same_response_as_wrong_password()
    # → 401, MESMA mensagem de senha errada (anti-enumeração)

def test_login_valid_credentials_sets_httponly_cookies()
    # → 200, cookies access_token e refresh_token presentes e HttpOnly

def test_register_password_not_returned_in_response()
    # → 201, senha_hash ausente do response body

def test_register_same_email_twice_generic_error()
    # → 409 ou 400, sem revelar que email já existe

def test_logout_invalidates_refresh_token()
    # → usar refresh token após logout retorna 401
```

**`test_rbac_security.py`**
```python
def test_free_user_cannot_watch_premium_episode()
    # → 403

def test_premium_user_can_watch_premium_episode()
    # → 200 com signed_url

def test_free_user_cannot_create_anime()
    # → 403

def test_content_manager_can_create_anime()
    # → 201

def test_moderator_can_approve_comment()
    # → 200

def test_free_user_cannot_approve_comment()
    # → 403

def test_super_admin_can_delete_anime()
    # → 200

def test_content_manager_cannot_delete_anime()
    # → 403

def test_user_cannot_access_other_user_profile()
    # → 403 (RLS + policy)

def test_cannot_escalate_privilege_via_request_body()
    # → enviar role=super_admin no body de register → ignorado, usuário criado como free_user
```

**`test_injection_security.py`**
```python
def test_sql_injection_in_login_email_field()
    # → payload: "admin'--", "' OR '1'='1", "'; DROP TABLE usuarios;--"
    # → resultado: 401 genérico, nenhuma query executa fora do ORM

def test_sql_injection_in_search_params()
    # → payload em ?titulo=', ?tags[]='; DROP TABLE--
    # → resultado: 400 ou resultado vazio, sem erro SQL exposto

def test_xss_in_comment_text()
    # → payload: "<script>alert(1)</script>", "<img onerror=alert(1) src=x>"
    # → resultado: texto sanitizado no banco e na resposta da API

def test_xss_payload_rendered_as_text_not_markup_on_frontend()
    # → NOVO: teste end-to-end (ex.: Playwright) garantindo que o JS do frontend
    #   exibe o payload de comentário como texto literal (via textContent),
    #   nunca executando como script, mesmo que a API por algum motivo retorne cru

def test_path_traversal_in_episode_id()
    # → payload: "../../../etc/passwd", "..%2F..%2Fetc%2Fpasswd"
    # → resultado: 422 (validação Pydantic UUID)

def test_oversized_payload_rejected()
    # → body > limite configurado → 413
```

**`test_rate_limit_security.py`**
```python
def test_login_rate_limit_triggers_after_5_attempts()
    # → 5 tentativas com senha errada → 6ª retorna 429

def test_rate_limit_resets_after_window()
    # → após janela de tempo, contador reseta

def test_register_rate_limit()
    # → 3 registros/hora por IP → 4ª tentativa retorna 429

def test_rate_limit_by_ip_not_global()
    # → IP A atingiu limite, IP B ainda pode fazer requisições
```

**`test_token_security.py`**
```python
def test_expired_access_token_rejected()
    # → token com exp no passado → 401

def test_tampered_jwt_signature_rejected()
    # → alterar payload e manter assinatura → 401

def test_refresh_token_rotation_invalidates_old_token()
    # → usar refresh token → obter novo par → tentar usar token antigo → 401

def test_jti_replay_attack_blocked()
    # → registrar jti na blacklist → tentar reusar → 401

def test_access_token_not_accepted_as_refresh_token()
    # → enviar access_token no endpoint de refresh → 401
```

**`test_media_security.py`**
```python
def test_watch_endpoint_returns_signed_url_not_raw_url()
    # → response não contém url_midia_protegida original
    # → response contém signed_url com expiração

def test_signed_url_expires()
    # → simular expiração → URL não mais válida (mock do storage)

def test_free_user_watch_premium_episode_no_signed_url()
    # → 403, sem geração de URL
```

**`test_honeypot_security.py`**
```python
def test_honeypot_route_returns_200_not_404()
    # → GET /admin-panel/login → 200 (não alertar scanner)

def test_honeypot_access_logged_in_audit_table()
    # → acessar rota honeypot → verificar registro em security_event_log

def test_db_honeypot_view_access_triggers_critical_event()
    # → tentar SELECT via view honeypot → HONEYPOT_READ_TRIGGERED em audit log

def test_normal_app_code_never_queries_honeypot_tables()
    # → rodar toda suite de testes → verificar que nenhuma query tocou nas tabelas honeypot
```

**`test_csp_and_static_headers.py`** (novo, específico da migração para vanilla)
```python
def test_html_pages_include_strict_csp_header()
    # → toda página HTML (estática ou Jinja2) inclui o header Content-Security-Policy da seção 8.2

def test_csp_has_no_unsafe_inline_or_unsafe_eval()
    # → garante que script-src/style-src nunca incluem 'unsafe-inline' ou 'unsafe-eval'

def test_static_assets_served_with_correct_content_type()
    # → .js → application/javascript, .css → text/css (evita sniffing incorreto)

def test_static_directory_does_not_expose_dotfiles_or_source_maps()
    # → /static/.env, /static/*.map → 404 (sem mapas de origem/restos de build em produção)
```

### 9.3 Configuração pytest para segurança

```python
# app/tests/security/conftest.py
import pytest
from httpx import AsyncClient
from app.main import app
from app.db.session import get_db_session

@pytest.fixture
async def client():
    async with AsyncClient(app=app, base_url="http://test") as c:
        yield c

@pytest.fixture
async def free_user_client(client, db_session):
    # registrar usuário free, fazer login, retornar client com cookies setados
    ...

@pytest.fixture
async def premium_user_client(client, db_session):
    # promover usuário para premium, retornar client autenticado
    ...

@pytest.fixture
async def super_admin_client(client, db_session):
    # criar super_admin via fixture direta no banco (não via API)
    ...
```

---

## 10. Docker

### 10.1 Arquivos obrigatórios (já existentes — não recriar)

- `Dockerfile` — python:3.12-slim, multi-stage, usuário não-root
- `docker-compose.yml` — serviços: `api`, `db` (PostgreSQL), `web` (estático)
- `.dockerignore`
- `entrypoint.sh` — healthcheck banco → `alembic upgrade head` → Uvicorn
- `.env.example` — todas as variáveis necessárias sem valores reais

### 10.2 Serviço web no Docker Compose (revisado — sem Node.js)

Como o frontend agora é HTML/CSS/JS puro, **não há build step nem runtime Node.js em produção**.
Duas opções equivalentes, escolha uma e documente a razão no PR:

**Opção A — Nginx servindo estático (recomendada para separar responsabilidades):**
```yaml
web:
  image: nginx:1.27-alpine
  volumes:
    - ./web/public:/usr/share/nginx/html/public:ro
    - ./web/static:/usr/share/nginx/html/static:ro
    - ./web/nginx.conf:/etc/nginx/conf.d/default.conf:ro
  ports:
    - "4321:80"
  depends_on:
    - api
```
```nginx
# web/nginx.conf
server {
    listen 80;
    root /usr/share/nginx/html;

    add_header X-Frame-Options "DENY" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header Content-Security-Policy "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self' http://api:8000; object-src 'none'; base-uri 'self'; frame-ancestors 'none';" always;

    location /static/ { try_files $uri =404; }
    location /public/  { try_files $uri =404; }
    location / { try_files $uri $uri.html =404; }
}
```

**Opção B — O próprio FastAPI serve tudo (mais simples, um único serviço):**
```python
# app/main.py
from fastapi.staticfiles import StaticFiles
app.mount("/static", StaticFiles(directory="web/static"), name="static")
app.mount("/public", StaticFiles(directory="web/public"), name="public")
# Páginas que precisam de SSR mínimo (seção 5.2) continuam como rotas Jinja2 normais
```
Nesse caso o serviço `web` é removido do `docker-compose.yml` e a porta `8000` passa a servir
tanto a API quanto o site.

> **Decisão a documentar no PR:** qual opção foi escolhida e por quê (Opção A separa
> responsabilidades e permite trocar o backend sem afetar o frontend; Opção B reduz operação ao
> custo de acoplar os dois). Nenhuma das duas reintroduz Node.js, bundler ou build step — esse é
> o ponto inegociável da migração.

### 10.3 Execução

```bash
docker compose up --build
# API disponível em: http://localhost:8000
# Frontend disponível em: http://localhost:4321 (Opção A) ou http://localhost:8000 (Opção B)
# Docs API: http://localhost:8000/docs
```

---

## 11. Testes Gerais

### 11.1 Casos obrigatórios (além dos de segurança)

- Login com credenciais corretas/incorretas
- Free user não consegue assistir episódio premium (403)
- Premium user consegue assistir episódio premium (200 + signed URL)
- Rotação de refresh token invalida token anterior
- Moderador consegue aprovar comentário; usuário comum não consegue
- Rate limit após N tentativas de login
- Paginação de listagem de animes
- Criação de anime com e sem permissão de content_manager
- (Frontend) Páginas estáticas carregam sem erros de CSP no console do navegador
- (Frontend) Componentes Custom Elements (`<anime-card>`, `<comment-section>`) renderizam dados de teste sem interpretar HTML malicioso

### 11.2 Execução dos testes

```bash
# Dentro do container api:
docker compose exec api pytest app/tests/ -v

# Apenas testes de segurança:
docker compose exec api pytest app/tests/security/ -v --tb=short

# Com cobertura:
docker compose exec api pytest app/tests/ --cov=app --cov-report=html
```

---

## 12. Observabilidade

- Logging estruturado (JSON) com `request_id` correlacionando todos os logs de uma requisição
- Registrar em `app_audit.security_event_log`: login, falha de login, token revogado,
  acesso indevido a episódio premium, violação de honeypot
- **Nunca logar:** senha em texto puro, token JWT completo, dados pessoais sensíveis
- Logs de acesso aos honeypots HTTP devem incluir: IP, User-Agent, Referrer, timestamp, rota
- (Frontend) Erros JS client-side podem ser opcionalmente reportados a um endpoint interno
  (`/api/v1/internal/client-error`) **sem incluir dados sensíveis** (sem cookies, sem tokens, sem
  payloads de formulário) — apenas stack de erro genérica e URL da página

---

## 13. Critérios de Aceite

Toda entrega (código backend, migration, componente frontend, teste) deve, antes de ser considerada concluída:

1. Seguir a estrutura de camadas da seção 4 (backend) ou estrutura de pastas da seção 5.1 (frontend)
2. Não introduzir nenhuma tecnologia proibida (seção 3.3) — em especial, nenhum framework/bundler de frontend
3. Backend: ter schema Pydantic de entrada e saída (nunca expor model ORM diretamente)
4. Ter verificação de RBAC/policy quando aplicável
5. Ter ao menos um teste de segurança cobrindo o caminho feliz e um caminho de ataque relevante
6. Não expor segredos, stack traces ou dados de outras camadas no response de erro
7. Frontend: seguir os tokens de design da seção 5.4 (cores, fontes, espaçamento)
8. Frontend: tokens JWT armazenados exclusivamente em cookies HttpOnly
9. Frontend: nenhum uso de `innerHTML`/`insertAdjacentHTML`/`document.write` com dados não sanitizados (seção 8.5)
10. Frontend: nenhum script inline, nenhum atributo `on*="..."` inline, compatível com a CSP estrita da seção 8.2
11. Subir corretamente via `docker compose up --build` sem passos manuais adicionais (sem `npm install`/build)
12. Documentar (docstring ou comentário) o "porquê" das decisões não óbvias

---

## 14. Variáveis de Ambiente

```bash
# .env.example — copiar para .env e preencher com valores reais

# Backend
DATABASE_URL=postgresql+asyncpg://api_runtime_user:SENHA@db:5432/calangotube
SECRET_KEY=TROCAR_POR_SEGREDO_FORTE_256_BITS
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=7
MEDIA_SIGNING_SECRET=TROCAR_POR_SEGREDO_FORTE
MEDIA_BASE_URL=https://storage.seu-dominio.com

# PostgreSQL
POSTGRES_DB=calangotube
POSTGRES_USER=db_architect
POSTGRES_PASSWORD=TROCAR_POR_SENHA_FORTE

# Frontend (sem variáveis de build — injetadas via <meta> renderizado pelo Jinja2, ver 5.5)
PUBLIC_API_URL=http://localhost:8000

# Logging
LOG_LEVEL=INFO
LOG_FORMAT=json
```

---

## 15. Tom Esperado nas Explicações

Sempre que uma decisão arquitetural relevante for tomada (nova camada, novo padrão, nova tabela,
nova regra de segurança, novo componente), explicar:

- O motivo da escolha
- A alternativa mais simples que foi descartada, e por quê
- O impacto esperado em manutenção e escalabilidade futura

No caso específico da remoção do Astro, qualquer revisão futura que considere reintroduzir um
framework de frontend deve justificar explicitamente por que a redução de superfície de ataque e
a simplicidade operacional ganhas com HTML/CSS/JS puro deixaram de valer a troca.

O objetivo final é que este repositório sirva tanto como um produto demonstrável quanto como uma
referência de boas práticas de engenharia para quem o ler depois.
