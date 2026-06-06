# Error Handling

The API is built on Django REST Framework, so errors follow DRF conventions.

## Standard Success Shape

Some service endpoints return explicit message/detail structures:

```json
{
  "detail": "Operation completed successfully."
}
```

Many resource endpoints return the serializer object directly:

```json
{
  "id": "uuid",
  "status": "active"
}
```

List endpoints return paginated results:

```json
{
  "count": 42,
  "next": null,
  "previous": null,
  "results": []
}
```

## Validation Errors

```json
{
  "email": ["This field is required."],
  "password": ["This password is too common."]
}
```

Frontend behavior:

- Map field errors to form controls.
- Show `non_field_errors` at the form level.
- Keep the user's input intact.

## Authentication Errors

```json
{
  "detail": "Authentication credentials were not provided."
}
```

or:

```json
{
  "detail": "Given token not valid for any token type"
}
```

Frontend behavior:

- For `401`, attempt token refresh once.
- If refresh fails, clear tokens and redirect to login.

## Permission Errors

```json
{
  "detail": "You do not have permission to perform this action."
}
```

Frontend behavior:

- Do not retry automatically.
- Show an authorization message.
- Re-fetch the current user if role state may have changed.

## Workflow Errors

Governance workflows can reject invalid transitions:

```json
{
  "detail": "Finalized transactions are immutable."
}
```

or:

```json
{
  "amount": ["Expense amount exceeds available balance."]
}
```

Frontend behavior:

- Re-fetch the affected record.
- Replace optimistic UI state with backend state.
- For approval screens, refresh pending approvals after each vote.

## File Upload Errors

```json
{
  "file": ["Unsupported file extension."]
}
```

Common causes:

- file too large
- unsupported extension
- unsafe filename
- missing multipart encoding
- missing authorization header

## HTTP Status Reference

| Status | Meaning | Recommended UI handling |
| --- | --- | --- |
| `200` | Success | Update UI from response |
| `201` | Created | Navigate or show created record |
| `204` | Deleted/soft-deleted/no content | Remove from list or refetch |
| `400` | Validation/workflow error | Show field/form errors |
| `401` | Not authenticated | Refresh token or login |
| `403` | Not authorized | Show permission message |
| `404` | Not found or hidden by permissions | Show not found/private state |
| `429` | Throttled | Back off and show cooldown |
| `500` | Server error | Show generic failure and log correlation details |

## Retry Rules

Retry automatically only for transient network failures and idempotent `GET` requests.

Do not auto-retry:

- approval votes
- finance finalization
- document uploads
- receipt generation
- logout

Those actions can have side effects and must be retried only by explicit user action after the frontend checks current state.
