# Membership API

Base prefix:

```text
/api/v1/members/
```

## Endpoint Summary

| Method | Endpoint | Auth | Purpose |
| --- | --- | --- | --- |
| `GET` | `/api/v1/members/` | Bearer | List visible member records |
| `GET` | `/api/v1/members/{id}/` | Bearer | Member detail |
| `GET/POST` | `/api/v1/members/types/` | Read mostly public/auth, write super-admin | Membership type catalogue |
| `GET/POST` | `/api/v1/members/applications/` | Bearer | List/create membership applications |
| `GET/PATCH/PUT/DELETE` | `/api/v1/members/applications/{id}/` | Bearer | Manage visible applications |
| `GET/POST` | `/api/v1/members/documents/` | Bearer | Member/application document metadata/uploads |
| `GET/POST` | `/api/v1/members/renewals/` | Bearer | Renewal records |

## Visibility Rules

- Members see their own applications, member record, renewals, and documents.
- Committee and super admins can view all membership records.
- Anonymous users cannot access private membership records.

## Membership Application Flow

1. User registers and logs in.
2. Client loads membership types.
3. User submits an application.
4. Backend stores application and documents.
5. Committee reviews through governance workflows.
6. User polls application/member status.

Create application:

```http
POST /api/v1/members/applications/
Authorization: Bearer <access>
Content-Type: application/json
```

```json
{
  "membership_type": "membership-type-uuid",
  "professional_background": "Environmental consultant with 5 years experience."
}
```

Typical application response:

```json
{
  "id": "application-uuid",
  "applicant": {
    "id": "user-uuid",
    "email": "user@example.com"
  },
  "membership_type": "membership-type-uuid",
  "status": "pending",
  "submitted_at": "2026-05-23T10:30:00Z",
  "documents": []
}
```

## Member Statuses

Common member-facing statuses:

- `pending`
- `active`
- `suspended`
- `expired`
- `rejected`

Common application statuses:

- applied/pending
- under review
- approved
- rejected

The exact enum values are returned by the API. Frontend labels should be mapped from API values rather than guessed.

## Filtering and Search

```http
GET /api/v1/members/?status=active
GET /api/v1/members/?membership_type=<uuid>
GET /api/v1/members/?expiry_date_after=2026-01-01&expiry_date_before=2026-12-31
GET /api/v1/members/?search=amina
GET /api/v1/members/applications/?status=pending
GET /api/v1/members/renewals/?payment_status=paid
```

## Renewal Flow

```http
POST /api/v1/members/renewals/
Authorization: Bearer <access>
Content-Type: application/json
```

```json
{
  "member": "member-uuid",
  "payment_status": "paid"
}
```

Frontend should refresh:

- member detail
- renewal list
- dashboard summaries if shown

## Approval Delay Expectations

Membership approval is not synchronous. After submission, show a pending state and poll:

```http
GET /api/v1/members/applications/?ordering=-submitted_at
GET /api/v1/approvals/history/
```

Use modest polling intervals such as 15-30 seconds only while the user is viewing the status screen.




Here are **ALL your Member module API URLs (clean list only)**:

---

# 🧑 MEMBERS

```
GET    http://127.0.0.1:8000/api/v1/members/
GET    http://127.0.0.1:8000/api/v1/members/{id}/
GET    http://127.0.0.1:8000/api/v1/members/?search={query}
GET    http://127.0.0.1:8000/api/v1/members/?ordering=created_at
GET    http://127.0.0.1:8000/api/v1/members/?ordering=-created_at
GET    http://127.0.0.1:8000/api/v1/members/?ordering=member_number
GET    http://127.0.0.1:8000/api/v1/members/?ordering=expiry_date
GET    http://127.0.0.1:8000/api/v1/members/?search={query}&ordering=-created_at
```

---

# 🏷️ MEMBERSHIP TYPES

```
GET    http://127.0.0.1:8000/api/v1/members/types/
POST   http://127.0.0.1:8000/api/v1/members/types/
GET    http://127.0.0.1:8000/api/v1/members/types/{id}/
PUT    http://127.0.0.1:8000/api/v1/members/types/{id}/
PATCH  http://127.0.0.1:8000/api/v1/members/types/{id}/
DELETE http://127.0.0.1:8000/api/v1/members/types/{id}/
```

---

# 📝 MEMBERSHIP APPLICATIONS

```
GET    http://127.0.0.1:8000/api/v1/members/applications/
POST   http://127.0.0.1:8000/api/v1/members/applications/
GET    http://127.0.0.1:8000/api/v1/members/applications/{id}/
PUT    http://127.0.0.1:8000/api/v1/members/applications/{id}/
PATCH  http://127.0.0.1:8000/api/v1/members/applications/{id}/
DELETE http://127.0.0.1:8000/api/v1/members/applications/{id}/
```

---

# 📄 MEMBER DOCUMENTS

```
GET    http://127.0.0.1:8000/api/v1/members/documents/
POST   http://127.0.0.1:8000/api/v1/members/documents/
GET    http://127.0.0.1:8000/api/v1/members/documents/{id}/
PUT    http://127.0.0.1:8000/api/v1/members/documents/{id}/
PATCH  http://127.0.0.1:8000/api/v1/members/documents/{id}/
DELETE http://127.0.0.1:8000/api/v1/members/documents/{id}/
```

---

# 🔄 MEMBERSHIP RENEWALS

```
GET    http://127.0.0.1:8000/api/v1/members/renewals/
POST   http://127.0.0.1:8000/api/v1/members/renewals/
GET    http://127.0.0.1:8000/api/v1/members/renewals/{id}/
PUT    http://127.0.0.1:8000/api/v1/members/renewals/{id}/
PATCH  http://127.0.0.1:8000/api/v1/members/renewals/{id}/
DELETE http://127.0.0.1:8000/api/v1/members/renewals/{id}/
```
