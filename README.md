# CalangoTube - Plataforma de Streaming

Plataforma de streaming de vídeo focada em animes/séries com níveis de acesso free e premium, construída com arquitetura segura e aderente às melhores práticas de engenharia de software.

## 📋 Visão Geral

O CalangoTube é uma plataforma de streaming que permite:
- Cadastro e autenticação de usuários
- Acesso ao conteúdo baseado em plano (free/premium)
- Cadastro de animes e episódios pela equipe de conteúdo
- Sistema de comentários com moderação
- Histórico de "continuar assistindo"
- Auditoria de eventos de segurança
- Detecção de comportamentos anômalos através de honeypots

## 🛠️ Stack Tecnológica

### Backend
- **Linguagem**: Python 3.12.13
- **Framework**: FastAPI
- **ORM**: SQLAlchemy 2.0 (assíncrono)
- **Banco de Dados**: PostgreSQL 16+
- **Migrações**: Alembic
- **Autenticação**: JWT (PyJWT) com refresh token rotation
- **Hash de Senha**: Passlib + BCrypt
- **Testes**: Pytest + httpx + pytest-asyncio + Factory Boy
- **Logging**: structlog (JSON)
- **Containerização**: Docker + Docker Compose

### Frontend (Vanilla - Sem Framework)
- **Marcação**: HTML5 semântico
- **Estilização**: CSS3 puro (custom properties, Grid, Flexbox)
- **Interatividade**: JavaScript vanilla (ES2022+, ES Modules nativos)
- **Requisições API**: `fetch` nativo com refresh automático de token
- **Gerenciamento de Estado**: Módulo JS simples com CustomEvent/EventTarget (pub-sub manual)
- **Componentes**: Web Components nativos (Custom Elements)
- **Segurança**: CSP estrita, sanitização manual de DOM, cookies `HttpOnly; Secure; SameSite=Strict` para tokens JWT

## 🏗️ Arquitetura

### Backend (Camadas)
```
Cliente HTTP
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

### Frontend (HTML/CSS/JS Puro)
- Templates Jinja2 servidos pelo FastAPI para páginas que necessitam de verificação de sessão antes do render (SSR mínimo)
- Arquivos estáticos (HTML, CSS, JS) servidos via Nginx ou FastAPI StaticFiles
- Comunicação com API via `fetch` com cookies HttpOnly
- Sanitização obrigatória de dados antes de renderização no DOM
- Nenhum uso de frameworks, bundlers ou transpiladores

## 🔒 Segurança

### Proteções Implementadas
- **SQL Injection**: Prevenido através do uso exclusivo do SQLAlchemy parametrizado
- **XSS**: Sanitização de dados e uso de `textContent`/`createElement` no frontend
- **CSRF**: Cookies `SameSite=Strict` + verificação de origem
- **Replay Attack**: JTI único + blacklist de tokens
- **Token Hijacking**: Cookies `HttpOnly` (inacessíveis a JavaScript)
- **Enumeração de Usuários**: Mensagens de erro genéricas em login/registro
- **Escalada de Privilégios**: Verificação de role/plano sempre no backend
- **Exposição de Mídia**: URLs assinadas temporárias (5-10 minutos)
- **Scanners Automatizados**: Honeypots HTTP e de banco de dados
- **Path Traversal**: Validação estrita de parâmetros
- **Supply-chain**: Sem `node_modules` em produção, sem dependências de terceiros via CDN
- **Clickjacking**: `X-Frame-Options: DENY` + CSP `frame-ancestors 'none'`
- **Injeção via DOM**: CSP estrita que proíbe `unsafe-inline`/`unsafe-eval`

### Headers de Segurança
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

## 📁 Estrutura do Projeto

```
CalangoTube/
├── app/                         # Backend FastAPI
│   ├── __init__.py
│   ├── main.py                  # Instância FastAPI
│   ├── config/
│   │   └── config.py            # Configurações via Pydantic BaseSettings
│   ├── routes/
│   │   └── v1/                  # Rotas de API versionada
│   │       ├── auth_routes.py
│   │       ├── anime_routes.py
│   │       ├── episode_routes.py
│   │       ├── user_routes.py
│   │       └── comment_routes.py
│   ├── controllers/             # Camada fina entre rotas e serviços
│   ├── services/                # Regras de negócio puras
│   ├── repo/                    # Repository Pattern
│   ├── models/                  # Models SQLAlchemy + schemas Pydantic
│   ├── security/                # Autenticação e autorização
│   ├── middleware/              # Middlewares customizados
│   ├── policies/                # Políticas de autorização
│   ├── utils/                   # Utilitários comuns
│   ├── db/                      # Configuração do banco e migrações
│   └── tests/                   # Testes unitários e de integração
├── web/                         # Frontend (HTML/CSS/JS puro)
│   ├── public/                  # Assets estáticos (favicon, fontes, imagens)
│   ├── static/                  # CSS e JavaScript
│   │   ├── css/
│   │   │   ├── tokens.css       # Design System tokens
│   │   │   ├── base.css         # Reset e estilos base
│   │   │   ├── components.css   # Componentes reutilizáveis
│   │   │   └── pages/           # CSS específico por página
│   │   └── js/
│   │       ├── api/             # Funções de API com refresh de token
│   │       ├── state/           # Gerenciamento de estado (EventTarget)
│   │       ├── utils/           # Sanitização, cookies, DOM
│   │       ├── components/      # Web Components nativos
│   │       ├── pages/           # Lógica específica de páginas
│   │       └── player/          # Controles do vídeo player
│   └── templates/               # Templates Jinja2 para SSR mínimo
│       ├── partials/            # Partes reutilizáveis (header, footer)
│       ├── pages/               # Páginas completas
│       └── honeypots/           # Páginas isca para detecção de intrusos
├── docker-compose.yml           # Orquestração de containers
├── Dockerfile                   # Configuração da imagem Docker
├── entrypoint.sh                # Script de inicialização
├── .env.example                 # Exemplo de variáveis de ambiente
├── requirements.txt             # Dependências Python
└── claude.md                    # Fonte única de verdade para o projeto
```

## ▶️ Como Executar

### Pré-requisitos
- Docker e Docker Compose instalados

### Passo a Passo
1. Clone o repositório
2. Copie `.env.example` para `.env` e preencha com valores reais
3. Execute:
   ```bash
   docker compose up --build
   ```

### Acesso
- API: http://localhost:8000
- Documentação da API: http://localhost:8000/docs
- Frontend: http://localhost:80 (via Nginx) ou http://localhost:8000 (via FastAPI)

## 🧪 Testes

### Executando Todos os Testes
```bash
docker compose exec api pytest app/tests/ -v
```

### Apenas Testes de Segurança
```bash
docker compose exec api pytest app/tests/security/ -v --tb=short
```

### Com Cobertura
```bash
docker compose exec api pytest app/tests/ --cov=app --cov-report=html
```

## 📝 Critérios de Aceite

Toda entrega deve:
1. Seguir a estrutura de camadas (backend) ou estrutura de pastas (frontend)
2. Não introduzir tecnologias proibidas (nenhum framework/bundler de frontend)
3. Backend: ter schema Pydantic de entrada e saída
4. Ter verificação de RBAC/policy quando aplicável
5. Ter ao menos um teste de segurança cobrindo o caminho feliz e um relevante
6. Não expor segredos, stack traces ou dados de outras camadas no response de erro
7. Frontend: seguir tokens de design (cores, fontes, espaçamento)
8. Frontend: tokens JWT armazenados exclusivamente em cookies HttpOnly
9. Frontend: nenhum uso de `innerHTML`/`insertAdjacentHTML`/`document.write` com dados não sanitizados
10. Frontend: nenhum script inline, nenhum atributo `on*="..."` inline, compatível com CSP estrita
11. Subir corretamente via `docker compose up --build` sem passos manuais adicionais
12. Documentar o "porquê" das decisões não óbvias

## 📚 Documentação Adicional

Consulte o arquivo [CLAUDE.md](claude.md) para:
- Papel e postura esperada dos desenvolvedores
- Visão detalhada do produto
- Stack tecnológica obrigatória
- Arquitetura backend e frontend
- Modelagem de dados (PostgreSQL)
- Autenticação e autorização
- Detalhes de segurança
- Diretrizes para testes
- Configuração do Docker
- Critérios de aceite
- Variáveis de ambiente

## 👥 Contribuindo

1. Leia o [CLAUDE.md](claude.md) antes de qualquer trabalho
2. Siga a estrutura existente do código
3. Não introduza tecnologias proibidas
4. Escreva testes de segurança para novas funcionalidades
5. Mantenha commits claros e descritivos
6. Documente decisões arquiteturais não óbvias

## ⚠️ Licença

Este projeto é para fins educacionais e demonstrativos. Consulte o arquivo de licença para detalhes de uso.

---

**Última atualização**: Junho 2026  
**Status**: Frontend em migração de Astro para HTML/CSS/JS puro  
**Versão API**: v1.0.0