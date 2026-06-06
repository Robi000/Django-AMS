# Publications API

Base prefix:

```text
/api/v1/publications/
```

The publication system is a governance-controlled knowledge archive, not a blogging platform.

## Endpoint Summary

| Method | Endpoint | Auth | Purpose |
| --- | --- | --- | --- |
| `GET` | `/api/v1/publications/` | Public/member scoped | List visible publications |
| `POST` | `/api/v1/publications/` | Member | Create draft publication |
| `GET` | `/api/v1/publications/{id}/` | Visibility-based | Publication detail |
| `PUT/PATCH` | `/api/v1/publications/{id}/` | Owner draft/committee | Update draft |
| `POST` | `/api/v1/publications/{id}/submit/` | Owner | Submit for approval |
| `POST` | `/api/v1/publications/{id}/request-revision/` | Committee | Request revision |
| `POST` | `/api/v1/publications/{id}/archive/` | Committee | Archive publication |
| `POST` | `/api/v1/publications/{id}/react/` | Member | React once |
| `GET/POST` | `/api/v1/publications/categories/` | Read/committee write | Category taxonomy |
| `GET/POST` | `/api/v1/publications/tags/` | Read/committee write | Tag taxonomy |
| `GET/POST` | `/api/v1/publications/reactions/` | Member/governance | Reaction records |

## Statuses

- `draft`
- `submitted`
- `under_review`
- `revision_requested`
- `published`
- `rejected`
- `archived`

## Create Draft

```http
POST /api/v1/publications/
Authorization: Bearer <member-access>
Content-Type: application/json
```

```json
{
  "title": "Urban Wetland Restoration Practices",
  "abstract": "A short summary for listing pages.",
  "content": "Full publication content.",
  "category": "category-uuid",
  "tags": ["tag-uuid"],
  "visibility": "members",
  "allow_public_access": false
}
```

## Submit for Approval

```http
POST /api/v1/publications/{id}/submit/
Authorization: Bearer <owner-access>
```

After submission, the backend creates an approval request. Publication cannot become published directly from the frontend.

## Request Revision

```http
POST /api/v1/publications/{id}/request-revision/
Authorization: Bearer <committee-access>
Content-Type: application/json
```

```json
{
  "notes": "Please add references for the water quality section."
}
```

## React

```http
POST /api/v1/publications/{id}/react/
Authorization: Bearer <member-access>
Content-Type: application/json
```

```json
{
  "reaction_type": "insightful"
}
```

Each member can react once per publication.

## Filtering

```http
GET /api/v1/publications/?status=published
GET /api/v1/publications/?category=<uuid>
GET /api/v1/publications/?tags=<uuid>
GET /api/v1/publications/?search=climate
GET /api/v1/publications/?published_only=true
```

## Frontend Workflow

- Draft editor saves with `POST`/`PATCH`.
- Submit button calls `/submit/`.
- After submit, show pending approval state.
- Committee users vote through approval API, not the publication endpoint.
- Published state appears after approval engine resolves.
