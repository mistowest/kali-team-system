# CalangoTube Docker/API rescue

This package was generated from the uploaded `kali.zip` and focuses on making the project boot cleanly under Docker Compose.

## Main fixes applied

- Fixed Python syntax error in `app/repo/comment_repo.py`.
- Added missing imports in SQLAlchemy models, controllers and utilities.
- Added missing `MediaStorageService` implementation.
- Added missing `RoleRepository` implementation.
- Added missing service methods referenced by controllers:
  - `EpisodeService.get_episodes`
  - `UserService.get_users_by_plan`
  - `AnimeService.get_episodes_by_anime`
- Fixed FastAPI router issue caused by empty path operations.
- Replaced placeholder watch endpoint behavior with `EpisodeService.get_watch_url`.
- Updated JWT handling to use `python-jose` consistently.
- Fixed role/plan dependency handling when controllers pass lists.
- Added `get_current_user_or_redirect` required by web routes.
- Added Pydantic v2 `from_attributes` compatibility to response schemas.
- Added UUID response field compatibility for SQLAlchemy UUID columns.
- Added SQLAlchemy metadata bootstrap in `app/db/init_db.py` because the project did not include Alembic version files.
- Updated `entrypoint.sh` to initialize tables and default roles before starting Uvicorn.
- Added `.dockerignore` and removed obsolete Compose `version` field.
- Made Uvicorn worker count configurable via `UVICORN_WORKERS`, defaulting to 1 for cleaner debugging.

## Validation performed

- `python3 -m compileall -q app` passed.
- `import app.main` passed locally with dependency stubs for unavailable packages.
- `create_app().openapi()` generated successfully.
- All non-test `app.*` modules imported successfully in local static validation.

## Run locally

```bash
docker-compose down -v
docker-compose build --no-cache
docker-compose up
```

Then open:

```text
http://localhost:8000/docs
http://localhost:4321
```

## Notes

- The real `.env` file was intentionally not included in the fixed package.
- If needed, copy `.env.example` to `.env` and adjust values locally.

## 2026-06-24 follow-up fix

- Fixed SQLAlchemy `AmbiguousForeignKeysError` in `app/models/comment_model.py` by declaring explicit `foreign_keys` for `Comment.usuario`, `Comment.moderador`, and `Comment.episodio` relationships.
- Added `Jinja2==3.1.4` to `requirements.txt` because `app/routes/web.py` uses `Jinja2Templates`.


## v4
- Mounted `/static` in FastAPI so pages opened directly through `http://localhost:8000` load CSS and JavaScript.
- Fixed malformed closing tag in `web/templates/pages/index.html`.


## v5

- Relaxed FastAPI Content-Security-Policy so same-origin CSS/JS under `/static` can load.
- Updated Nginx CSP and hidden upstream backend CSP for proxied HTML responses.
- Added localhost/API origins to `connect-src` for local Docker testing.
