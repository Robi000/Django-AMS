# Developer Environment Setup

## Backend Base URLs

Local:

```text
http://localhost:8000/api/v1
```

Schema:

```text
http://localhost:8000/api/schema/
```

Swagger:

```text
http://localhost:8000/api/docs/
```

Redoc:

```text
http://localhost:8000/api/redoc/
```

## Frontend Environment Example

```text
VITE_API_BASE_URL=http://localhost:8000/api/v1
VITE_API_SCHEMA_URL=http://localhost:8000/api/schema/
```

## Postman Environment

Import:

```text
docs/postman/Environmental_AMS.environment.json
docs/postman/Environmental_AMS.postman_collection.json
```

Set:

```text
base_url=http://localhost:8000/api/v1
access_token=<login response access>
refresh_token=<login response refresh>
```

## Authentication Header

```http
Authorization: Bearer {{access_token}}
```

## Local Backend Commands

From `backend/`:

```bash
python manage.py runserver
python manage.py migrate
python manage.py createsuperuser
python -m pytest
```

## Integration Checklist

- Confirm CORS settings for frontend origin.
- Confirm API base URL.
- Confirm JWT refresh behavior.
- Confirm file upload size limits with backend deployment settings.
- Confirm public domain used in certificate QR codes.
