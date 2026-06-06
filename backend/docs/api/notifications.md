# Notifications

The backend currently contains notification and async-task placeholders in domain services and signals. There is no public notification inbox API exposed in the current routing table.

Existing modules trigger placeholder hooks for future notifications:

- membership application changes
- publication submitted/approved/rejected/archived
- document created/approved/rejected/downloaded/version uploaded
- job published/closed/archived
- certificate issued/revoked
- finance submitted/approved/rejected/finalized
- report/cache tasks

## Frontend Guidance Today

Until a notification inbox API is added:

- use domain polling for pending workflow screens
- refresh dashboards on focus
- show local toast messages after successful actions
- do not assume server-pushed notification delivery exists

## Future API Shape Recommendation

When implemented, a notification API should expose:

```text
GET /api/v1/notifications/
PATCH /api/v1/notifications/{id}/read/
POST /api/v1/notifications/read-all/
```

Payloads should include:

- notification type
- title
- message
- related object reference
- read status
- created timestamp

This file intentionally documents the current absence of a notification endpoint so frontend teams do not search for one that is not yet routed.
