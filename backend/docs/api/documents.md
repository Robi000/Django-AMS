# Documents API

Base prefix:

```text
/api/v1/documents/
```

The document system is a governance-grade secure file control system. Documents are logical containers; files live in immutable versions.

## Endpoint Summary

| Method | Endpoint | Auth | Purpose |
| --- | --- | --- | --- |
| `GET` | `/api/v1/documents/` | Visibility-based | List visible documents |
| `POST` | `/api/v1/documents/` | Committee | Create document and first version |
| `GET` | `/api/v1/documents/{id}/` | Visibility-based | Document metadata |
| `PUT/PATCH` | `/api/v1/documents/{id}/` | Committee/owner rules | Update metadata |
| `DELETE` | `/api/v1/documents/{id}/` | Committee | Soft delete document |
| `GET` | `/api/v1/documents/{id}/versions/` | Access-rule based | Version history |
| `POST` | `/api/v1/documents/{id}/versions/` | Committee/owner rules | Upload new version |
| `GET` | `/api/v1/documents/{id}/download/` | Access-rule based | Stream current file |
| `POST` | `/api/v1/documents/{id}/submit-approval/` | Owner/committee | Submit document for approval |
| `GET/PUT/PATCH` | `/api/v1/documents/{id}/access/` | Committee | Read/update access rule |
| `GET/POST` | `/api/v1/documents/categories/` | Committee | Document categories |
| `GET/POST` | `/api/v1/documents/department-tags/` | Committee | Department tags |

## Secure File Rule

Never expose raw media URLs for protected documents. Download through:

```http
GET /api/v1/documents/{id}/download/
Authorization: Bearer <access>
```

Use `blob` handling in browsers.

## Create Document

```http
POST /api/v1/documents/
Authorization: Bearer <committee-access>
Content-Type: multipart/form-data
```

Fields:

```text
title=Governance Policy
description=Document summary
category=<uuid>
department_tags=<uuid>
file=<binary>
change_summary=Initial version
requires_approval=true
visibility_level=committee_only
allow_download=true
allow_version_history=true
```

## Upload New Version

```http
POST /api/v1/documents/{id}/versions/
Authorization: Bearer <access>
Content-Type: multipart/form-data
```

```text
file=<binary>
change_summary=Updated clauses after committee feedback
```

Version rules:

- old versions are preserved
- previous active version becomes inactive
- new version becomes current
- approval may reset if the document requires approval

## Access Rule

```http
PATCH /api/v1/documents/{id}/access/
Authorization: Bearer <committee-access>
Content-Type: application/json
```

```json
{
  "visibility_level": "members_only",
  "allow_download": true,
  "allow_version_history": false
}
```

Visibility levels include:

- `public`
- `members_only`
- `committee_only`
- `finance_only`
- `custom_rule`

## Frontend Download Handling

```ts
const response = await api.get(`/documents/${id}/download/`, {
  responseType: "blob"
});
```

Do not render protected documents with direct `<a href="/media/...">`.

## Approval

```http
POST /api/v1/documents/{id}/submit-approval/
Authorization: Bearer <access>
```

Response:

```json
{
  "approval_request_id": "approval-request-uuid",
  "status": "pending"
}
```

Committee voting happens through `/api/v1/approvals/vote/`.
