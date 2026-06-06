# Environmental Association Management System Backend

Environmental AMS is a Django and Django REST Framework modular monolith. This
repository currently contains only the backend foundation: project structure,
split settings, environment loading, REST schema tooling, audit/security
packages, logging, SQLite development storage, and future-ready MySQL and
Celery configuration.

No business or domain apps are implemented yet.

## Requirements

- Python 3.12 or newer
- No Docker, Redis, PostgreSQL, or external service is required for local startup

## Local Setup

From the `backend/` directory:

```powershell
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements/dev.txt
copy .env.example .env
python manage.py migrate
python manage.py runserver
```

On macOS or Linux, use:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements/dev.txt
cp .env.example .env
python manage.py migrate
python manage.py runserver
```

The API root is available at `http://127.0.0.1:8000/`.
The versioned API root is available at `http://127.0.0.1:8000/api/v1/`.

## API Documentation

- OpenAPI schema: `http://127.0.0.1:8000/api/schema/`
- Swagger UI: `http://127.0.0.1:8000/api/docs/`
- ReDoc: `http://127.0.0.1:8000/api/redoc/`

## Authentication

JWT authentication is enabled with `djangorestframework-simplejwt`.

- Obtain token: `POST /api/v1/auth/token/`
- Refresh token: `POST /api/v1/auth/token/refresh/`
- Verify token: `POST /api/v1/auth/token/verify/`

## Environment Variables

Configuration is loaded with `django-environ` from `.env`.

- `DEBUG`: local debug mode flag
- `SECRET_KEY`: Django signing key
- `ALLOWED_HOSTS`: comma-separated host allowlist
- `DATABASE_ENGINE`: `sqlite` or `mysql`
- `DATABASE_URL`: optional SQLite database URL
- `MYSQL_DATABASE`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_HOST`, `MYSQL_PORT`:
  inactive by default, used when `DATABASE_ENGINE=mysql`
- `REDIS_URL`, `CELERY_BROKER_URL`: future Celery/Redis activation
- `CACHE_BACKEND`: `locmem` locally or `redis` when Redis is available
- `API_DEFAULT_VERSION`, `API_ALLOWED_VERSIONS`: versioned API controls
- `SIMPLE_JWT_*`: token lifetimes, signing, issuer, and rotation settings
- `MAX_UPLOAD_SIZE_BYTES`, `ALLOWED_UPLOAD_EXTENSIONS`: upload safety controls
- `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`,
  `DEFAULT_FROM_EMAIL`: email delivery settings

## SQLite Now, MySQL Later

Local development uses SQLite immediately with no external setup. MySQL support
is already represented in `config/settings/base.py`; to migrate later, install
the documented `mysqlclient` dependency, set `DATABASE_ENGINE=mysql`, provide
the `MYSQL_*` variables, and run migrations against the target database.

The foundation keeps MySQL compatibility in mind by using timezone-aware
datetimes, avoiding SQLite-only assumptions, and leaving room for UUID primary
keys, indexed access patterns, and DecimalField-based financial or measurement
data when domain apps are added.

## Celery and Redis

`config/celery.py` defines the Celery app and autodiscovery. Local Django startup
does not require Redis or a running worker because local settings enable eager
task execution. When background jobs are introduced, provide `REDIS_URL` or
`CELERY_BROKER_URL`, run Redis, and start a worker:

```bash
celery -A config worker -l info
```

## Useful Commands

```bash
python manage.py check
python manage.py migrate
python manage.py runserver
python manage.py spectacular --file schema.yml
pytest
black .
isort .
flake8 .
```
