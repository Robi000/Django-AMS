# Environmental AMS API Documentation

This directory is the developer-facing integration contract for the Environmental Association Management System backend.

The backend is a versioned Django REST Framework API for association governance, membership, approvals, publications, jobs, certificates, documents, finance, and reporting.

## Base URLs

Local development:

```text
http://localhost:8000/api/v1/
```

Production pattern:

```text
https://your-domain.example/api/v1/
```

Interactive schema and API consoles:

```text
GET /api/schema/
GET /api/docs/
GET /api/redoc/
```

Future breaking API versions should use a new prefix:

```text
/api/v2/
```

## Authentication Model

The API uses stateless JWT authentication.

Authenticated requests must include:

```http
Authorization: Bearer <access_token>
```

Access tokens are short-lived. Refresh tokens are used to obtain new access tokens. Logout blacklists the refresh token and rotates the user's security stamp.

Read the full lifecycle in [authentication.md](authentication.md).

## Response Conventions

Most DRF endpoints return raw serializer payloads or paginated DRF responses. Service-style and validation responses commonly use:

```json
{
  "detail": "Human-readable message"
}
```

Validation errors use field-keyed arrays:

```json
{
  "email": ["This field is required."]
}
```

List endpoints use page-number pagination:

```json
{
  "count": 120,
  "next": "https://your-domain.example/api/v1/members/?page=2",
  "previous": null,
  "results": []
}
```

See [errors.md](errors.md), [pagination.md](pagination.md), and [filtering.md](filtering.md).

## Governance Concepts

Many write operations are restricted by association governance rules:

- Members can manage their own profile-adjacent records, applications, documents, certificates, and publication drafts.
- Executive Committee users can review, approve, publish, archive, and govern records.
- Finance-sensitive operations are restricted to finance governance users.
- Public users can only access explicitly public endpoints such as certificate verification and public job/publication reads.

Committee positions:

- President
- Deputy President
- Secretary
- Finance
- Accountant

See [permissions.md](permissions.md).

## Major API Areas

| Area | Prefix | Main Doc |
| --- | --- | --- |
| Authentication | `/api/v1/auth/` | [authentication.md](authentication.md) |
| Members | `/api/v1/members/` | [members.md](members.md) |
| Approvals | `/api/v1/approvals/` | [approvals.md](approvals.md) |
| Publications | `/api/v1/publications/` | [publications.md](publications.md) |
| Jobs | `/api/v1/jobs/` | [jobs.md](jobs.md) |
| Certificates | `/api/v1/certificates/` | [certificates.md](certificates.md) |
| Documents | `/api/v1/documents/` | [documents.md](documents.md) |
| Finance | `/api/v1/finance/` | [finance.md](finance.md) |
| Reports | `/api/v1/reports/` | [reports.md](reports.md) |
| Dashboards | `/api/v1/reports/dashboard/` | [dashboards.md](dashboards.md) |

## Frontend Integration Philosophy

Frontend and mobile clients should treat the backend as the source of truth for:

- permissions
- workflow state
- approval results
- immutable financial/certificate/document records
- downloadable file access

Do not hardcode role conclusions solely in UI logic. Use UI role checks only to hide impossible actions; always handle `401`, `403`, and `409`-style workflow conflicts from the backend.

Recommended frontend layers:

1. API client with token injection and refresh logic.
2. Domain services for members, approvals, finance, documents, etc.
3. Query/cache layer for list pages and dashboards.
4. Route guards based on user role plus backend error fallback.

See [frontend_guidelines.md](frontend_guidelines.md), [mobile_guidelines.md](mobile_guidelines.md), and the examples directory.
