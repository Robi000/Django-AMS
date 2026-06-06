# Filtering, Search, and Ordering

Most list endpoints support a mix of exact filters, search, and ordering.

## Search

```http
GET /api/v1/publications/?search=climate
```

Search is useful for human-entered keywords. It may search multiple related fields.

## Ordering

Ascending:

```http
GET /api/v1/jobs/?ordering=deadline
```

Descending:

```http
GET /api/v1/finance/income/?ordering=-payment_date
```

## Common Filters

| Area | Examples |
| --- | --- |
| Members | `status=active`, `membership_type=<uuid>`, `expiry_date_after=2026-01-01`, `expiry_date_before=2026-12-31` |
| Applications | `status=pending`, `membership_type=<uuid>`, submitted date ranges |
| Renewals | `payment_status=paid`, `renewal_status=completed` |
| Publications | `category=<uuid>`, `status=published`, `tags=<uuid>`, `visibility=public`, `published_only=true` |
| Jobs | `category=<uuid>`, `status=published`, `country=Ethiopia`, `city=Addis Ababa`, `remote_allowed=true`, `published_only=true` |
| Certificates | `status=active`, `user=<uuid>`, issued/expiry date ranges |
| Documents | `category=<uuid>`, `status=approved`, visibility and date ranges |
| Finance | `status=finalized`, `category=<uuid>`, bank account and date ranges |
| Reports | date range, month/year, export type |

## Examples

```http
GET /api/v1/members/?status=active&ordering=member_number
GET /api/v1/publications/?search=climate&status=published
GET /api/v1/jobs/?published_only=true&ordering=-published_at
GET /api/v1/finance/income/?ordering=-payment_date
GET /api/v1/reports/exports/csv/?export_type=membership
```

## Frontend Recommendations

- Debounce search inputs by 300-500ms.
- Reset to page `1` when filters change.
- Preserve filters in the URL query string for shareable dashboard/list views.
- Treat filter names as API contracts; do not rename client-side without mapping.
