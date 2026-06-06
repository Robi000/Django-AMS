# System Workflows

This file describes cross-module workflows from a frontend perspective.

## Membership Approval Workflow

1. User registers and logs in.
2. User submits membership application through `/api/v1/members/applications/`.
3. Backend creates application and related documents.
4. Committee reviews application.
5. Approval engine records immutable votes.
6. When approved, member activation occurs through service logic.
7. Frontend refreshes application/member state.

Frontend states:

- `pending`: application waiting for review
- `approved`: application accepted, member activation may follow
- `rejected`: show rejection state and next instructions
- `active`: member record is live

Polling recommendation:

```text
GET /api/v1/members/applications/?ordering=-submitted_at
```

or:

```text
GET /api/v1/approvals/history/
```

## Approval Voting Workflow

1. Committee user opens pending approvals.
2. Frontend calls `GET /api/v1/approvals/pending/`.
3. User submits one vote with `POST /api/v1/approvals/vote/`.
4. Backend prevents duplicate votes and evaluates the rule.
5. Frontend refreshes pending list and target record.

Never allow editing a submitted vote in the UI. Votes are immutable.

## Publication Workflow

1. Member creates draft publication.
2. Member submits it.
3. Backend creates approval request.
4. Committee votes.
5. If approved, publication becomes published automatically.
6. If rejected, publication remains preserved with governance history.

No direct publish endpoint exists. UI must not show a direct "Publish" button for normal publication authors.

## Job Workflow

1. Committee creates job draft.
2. Committee publishes job.
3. Public/member users view published jobs.
4. External application clicks are tracked.
5. Expired jobs are closed by scheduled task or service.

Members cannot create job posts.

## Certificate Workflow

1. Committee issues certificate.
2. Backend generates certificate code and QR token.
3. Recipient sees certificate under `/api/v1/certificates/my/`.
4. Anyone can verify QR token publicly.
5. Revoked certificates remain verifiable, but `is_valid=false`.

## Document Workflow

1. Committee creates document with first version.
2. If approval is required, document enters review.
3. Committee approval resolves status.
4. Users with access can view metadata.
5. Downloads go through `/download/`.
6. New uploads create new immutable versions.

Never expose direct file URLs.

## Finance Workflow

Income:

1. Finance user creates income.
2. Finance user verifies income.
3. Finance user finalizes income.
4. Balance increases and receipt is generated.

Expense:

1. Finance user creates draft expense.
2. Expense is submitted for approval.
3. Required committee positions vote.
4. If approved, finalization deducts balance.
5. If rejected, balance is unchanged.

Finance rule: balances only update after finalization/approval. Rejected expenses never affect balances.
