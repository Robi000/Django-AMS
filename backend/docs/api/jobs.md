# Jobs API

Base prefix:

```text
/api/v1/jobs/
```

The job board is an association-controlled opportunity listing. It is not an applicant tracking system.

## Endpoint Summary

| Method | Endpoint | Auth | Purpose |
| --- | --- | --- | --- |
| `GET` | `/api/v1/jobs/` | Public/member scoped | List visible jobs |
| `POST` | `/api/v1/jobs/` | Committee | Create job draft |
| `GET` | `/api/v1/jobs/{id}/` | Visibility-based | Job detail |
| `PUT/PATCH` | `/api/v1/jobs/{id}/` | Committee | Update job |
| `POST` | `/api/v1/jobs/{id}/publish/` | Committee | Publish job |
| `POST` | `/api/v1/jobs/{id}/close/` | Committee | Close job |
| `POST` | `/api/v1/jobs/{id}/archive/` | Committee | Archive job |
| `POST` | `/api/v1/jobs/{id}/track-click/` | Public/member | Track external apply click |
| `GET/POST` | `/api/v1/jobs/categories/` | Read/committee write | Categories |
| `GET/POST` | `/api/v1/jobs/locations/` | Read/committee write | Locations |

## Create Job

```http
POST /api/v1/jobs/
Authorization: Bearer <committee-access>
Content-Type: application/json
```

```json
{
  "title": "Environmental Field Officer",
  "organization_name": "Green Future NGO",
  "description": "Role summary.",
  "requirements": "Degree in environmental science.",
  "responsibilities": "Field monitoring and reporting.",
  "employment_type": "full_time",
  "experience_level": "mid",
  "category": "category-uuid",
  "location": "location-uuid",
  "external_application_url": "https://example.org/apply",
  "application_email": "",
  "application_instructions": "Apply using the external link.",
  "deadline": "2026-06-30"
}
```

Normal members cannot create job posts.

## Publish, Close, Archive

```http
POST /api/v1/jobs/{id}/publish/
POST /api/v1/jobs/{id}/close/
POST /api/v1/jobs/{id}/archive/
```

Close/archive may accept:

```json
{
  "reason": "Deadline reached."
}
```

## Track Click

```http
POST /api/v1/jobs/{id}/track-click/
```

The backend records:

- job
- member if authenticated
- IP address
- user agent
- timestamp

Response includes click metadata. The frontend should then open the external application URL.

## Filtering

```http
GET /api/v1/jobs/?published_only=true
GET /api/v1/jobs/?category=<uuid>
GET /api/v1/jobs/?country=Ethiopia&city=Addis%20Ababa
GET /api/v1/jobs/?remote_allowed=true
GET /api/v1/jobs/?ordering=deadline
```

## Expiration

Expired published jobs are automatically closed by the backend task/service. Frontends should treat `closed` as non-applicable for new applications.
