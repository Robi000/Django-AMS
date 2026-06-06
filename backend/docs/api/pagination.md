# Pagination

List endpoints use page-number pagination.

Example:

```http
GET /api/v1/members/?page=2&page_size=20
Authorization: Bearer <access>
```

Response:

```json
{
  "count": 120,
  "next": "https://your-domain.example/api/v1/members/?page=3&page_size=20",
  "previous": "https://your-domain.example/api/v1/members/?page=1&page_size=20",
  "results": []
}
```

## Query Parameters

| Parameter | Purpose |
| --- | --- |
| `page` | Page number, starting at `1` |
| `page_size` | Requested number of results per page |
| `ordering` | Sort order where supported |
| `search` | Full-text-ish search where supported |

The backend enforces configured page-size limits. If a frontend requests too many records, the response may be capped.

## Traditional Pagination UI

Use:

- `count` for total items
- `page_size` for total pages
- `next` and `previous` for navigation availability

## Infinite Scroll UI

Use `next` as the next page URL. Stop fetching when `next` is `null`.

Do not build the next URL manually if `next` is present. The backend already includes active filters and ordering.

## Cache Keys

Client cache keys should include:

- endpoint path
- page
- page_size
- filters
- search
- ordering
- authenticated user/role where data is permission-scoped
