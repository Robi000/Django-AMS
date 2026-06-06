# Approval Engine API

Base prefix:

```text
/api/v1/approvals/
```

The approval engine is generic. A request can target membership applications, publications, documents, finance transactions, certificates, or future governed objects.

## Endpoint Summary

| Method | Endpoint | Auth | Purpose |
| --- | --- | --- | --- |
| `GET` | `/api/v1/approvals/pending/` | Bearer | Pending approvals visible to current user |
| `POST` | `/api/v1/approvals/vote/` | Committee | Submit immutable vote |
| `GET` | `/api/v1/approvals/history/` | Bearer | Approval request history |
| `GET` | `/api/v1/approvals/audit/` | Governance | Immutable approval audit logs |

## Approval Request Lifecycle

```text
pending -> approved
pending -> rejected
```

Votes are immutable. A user can vote only once per request.

## Pending Approvals

```http
GET /api/v1/approvals/pending/
Authorization: Bearer <access>
```

Response includes rule and vote summary fields:

```json
{
  "count": 1,
  "results": [
    {
      "id": "approval-request-uuid",
      "action_type": "publication_approval",
      "status": "pending",
      "rule_type": "majority",
      "current_vote_count": 2,
      "requested_by": {
        "email": "member@example.com"
      },
      "created_at": "2026-05-23T10:00:00Z"
    }
  ]
}
```

## Vote

```http
POST /api/v1/approvals/vote/
Authorization: Bearer <committee-access>
Content-Type: application/json
```

```json
{
  "approval_request": "approval-request-uuid",
  "decision": "approve",
  "comments": "Meets association criteria."
}
```

Allowed vote decisions:

- `approve`
- `reject`
- `abstain`

Response:

```json
{
  "id": "vote-uuid",
  "approval_request": "approval-request-uuid",
  "voter": {
    "email": "secretary@example.com"
  },
  "decision": "approve",
  "committee_position": "secretary",
  "comments": "Meets association criteria.",
  "timestamp": "2026-05-23T10:05:00Z"
}
```

## Governance Rules

Typical configured rules:

- Membership approval: 3 of 5 committee majority.
- Publication approval: 3 of 5 committee majority.
- Finance approval: required finance governance positions.
- Document approval: configurable, triggered by document workflow.

## Frontend UI Expectations

Approval screens should show:

- request type/action
- target object summary if available
- requested by
- rule type
- current vote count
- user's vote state
- final status when resolved

After submitting a vote:

1. Disable the vote controls.
2. Refresh pending approvals.
3. Refresh the target record detail.
4. Show final outcome if the request resolved.

## Error Cases

Duplicate vote:

```json
{
  "detail": "You have already voted on this request."
}
```

Voting after resolution:

```json
{
  "detail": "Approval request is already resolved."
}
```

Non-committee user:

```json
{
  "detail": "You do not have permission to perform this action."
}
```
